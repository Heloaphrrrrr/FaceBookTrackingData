from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sqlite3
import sys
import uuid
from datetime import datetime, timedelta
from pathlib import Path

import joblib
import pandas as pd

from src.database.migrations import apply_pending_migrations
from src.models.engagement.feature_extractor import build_draft_feature


ROOT = Path(__file__).resolve().parents[3]
DEFAULT_DB_PATH = ROOT / "data" / "db" / "fanpage_nlp.sqlite3"
DEFAULT_MODEL_PATH = ROOT / "models_artifacts" / "engagement" / "engagement_baseline.joblib"
DEFAULT_REPORT_DIR = ROOT / "reports" / "recommendation"
DAY_NAMES = ["Thu 2", "Thu 3", "Thu 4", "Thu 5", "Thu 6", "Thu 7", "Chu nhat"]


def generate_candidate_slots(start_date: datetime) -> list[datetime]:
    first_day = (start_date + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
    return [first_day + timedelta(days=day_offset, hours=hour) for day_offset in range(7) for hour in range(6, 24)]


def historical_slot_score(feature: dict) -> float:
    return (
        0.35 * feature["historical_avg_engagement_by_hour"]
        + 0.30 * feature["historical_avg_engagement_by_day"]
        + 0.20 * feature["historical_avg_engagement_by_topic"]
        + 0.15 * feature["page_avg_engagement"]
    )


def recommend_posting_times(
    *,
    db_path: Path,
    model_path: Path,
    report_dir: Path,
    page_id: str,
    message: str,
    post_type: str,
    topic_name: str,
    sentiment_tone: str,
    top_k: int = 5,
) -> dict:
    artifact = joblib.load(model_path)
    model = artifact["model"]
    history = artifact["history"]
    version = artifact["version"]
    metrics = artifact["metrics"]
    eligible = bool(metrics.get("recommendation_model_eligible", False))

    with sqlite3.connect(db_path) as connection:
        schema = (ROOT / "src" / "database" / "schema.sql").read_text(encoding="utf-8")
        connection.executescript(schema)
        apply_pending_migrations(connection)
        latest_time = connection.execute("SELECT MAX(created_time) FROM posts").fetchone()[0]
        start_date = datetime.fromisoformat(latest_time) if latest_time else datetime.now()
        slots = generate_candidate_slots(start_date)
        features = [
            build_draft_feature(
                message=message,
                post_type=post_type,
                topic_name=topic_name,
                sentiment_tone=sentiment_tone,
                page_id=page_id,
                slot_time=slot,
                history=history,
            )
            for slot in slots
        ]
        model_scores = [float(value) for value in model.predict(pd.DataFrame(features))]
        historical_scores = [historical_slot_score(feature) for feature in features]
        strategy = "engagement_model_blend" if eligible else "historical_fallback"
        selected_scores = (
            [0.8 * model_score + 0.2 * historical_score for model_score, historical_score in zip(model_scores, historical_scores)]
            if eligible
            else historical_scores
        )
        confidence = "high" if eligible else "medium"
        ranked = sorted(
            [
                {
                    "slot_time": slot.isoformat(),
                    "day_of_week": slot.weekday(),
                    "day_name": DAY_NAMES[slot.weekday()],
                    "hour_of_day": slot.hour,
                    "predicted_engagement": score,
                    "model_prediction": model_score,
                    "historical_score": historical_score,
                }
                for slot, score, model_score, historical_score in zip(
                    slots, selected_scores, model_scores, historical_scores
                )
            ],
            key=lambda item: item["predicted_engagement"],
            reverse=True,
        )
        draft_key = hashlib.sha1(
            f"{page_id}|{message}|{post_type}|{topic_name}|{sentiment_tone}".encode("utf-8")
        ).hexdigest()[:12]
        reason = (
            "Model engagement la tin hieu chinh, ket hop 20% trung binh lich su de pha cac diem dong hang."
            if eligible
            else "Model validation chua du manh; dung trung binh lich su theo gio, ngay, topic va page."
        )
        top_slots = ranked[:top_k]
        connection.execute(
            "DELETE FROM posting_recommendations WHERE page_id = ? AND draft_key = ?",
            (page_id, draft_key),
        )
        connection.executemany(
            """
            INSERT INTO posting_recommendations (
              page_id, draft_key, rank, slot_time, day_of_week, hour_of_day,
              predicted_engagement, confidence_level, strategy, reason, model_version
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    page_id, draft_key, rank, item["slot_time"], item["day_of_week"],
                    item["hour_of_day"], item["predicted_engagement"], confidence,
                    strategy, reason, version,
                )
                for rank, item in enumerate(top_slots, start=1)
            ],
        )
        now = datetime.now().replace(microsecond=0).isoformat()
        connection.execute(
            """
            INSERT INTO pipeline_runs (
              run_id, pipeline_name, status, source, started_at, finished_at, posts_processed
            ) VALUES (?, 'posting_time_recommendation', 'success', ?, ?, ?, 1)
            """,
            (f"run_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}", str(model_path), now, now),
        )
        connection.commit()

    report_dir.mkdir(parents=True, exist_ok=True)
    output = {
        "version": version,
        "page_id": page_id,
        "draft_key": draft_key,
        "strategy": strategy,
        "confidence_level": confidence,
        "reason": reason,
        "candidate_count": len(ranked),
        "top_slots": top_slots,
    }
    (report_dir / "latest_recommendations.json").write_text(
        json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    with (report_dir / "posting_time_heatmap.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=[
                "slot_time", "day_of_week", "day_name", "hour_of_day",
                "predicted_engagement", "model_prediction", "historical_score",
            ],
        )
        writer.writeheader()
        writer.writerows(ranked)
    return output


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Recommend posting slots for a draft post.")
    parser.add_argument("--db-path", type=Path, default=DEFAULT_DB_PATH)
    parser.add_argument("--model-path", type=Path, default=DEFAULT_MODEL_PATH)
    parser.add_argument("--report-dir", type=Path, default=DEFAULT_REPORT_DIR)
    parser.add_argument("--page-id", default="page_001")
    parser.add_argument("--message", default="Gioi thieu san pham moi voi uu dai cho khach hang")
    parser.add_argument("--post-type", choices=["text", "image", "video", "link"], default="image")
    parser.add_argument("--topic-name", default="san_pham_moi")
    parser.add_argument("--sentiment-tone", choices=["positive", "neutral", "negative"], default="positive")
    parser.add_argument("--top-k", type=int, default=5)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv or sys.argv[1:])
    output = recommend_posting_times(
        db_path=args.db_path,
        model_path=args.model_path,
        report_dir=args.report_dir,
        page_id=args.page_id,
        message=args.message,
        post_type=args.post_type,
        topic_name=args.topic_name,
        sentiment_tone=args.sentiment_tone,
        top_k=args.top_k,
    )
    first = output["top_slots"][0]
    print(
        f"Generated {len(output['top_slots'])} recommendations using {output['strategy']}. "
        f"Best={first['day_name']} {first['hour_of_day']:02d}:00, score={first['predicted_engagement']:.2f}."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
