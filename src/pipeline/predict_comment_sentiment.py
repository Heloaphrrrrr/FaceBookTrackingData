from __future__ import annotations

import argparse
import json
import sqlite3
import sys
import uuid
from datetime import datetime
from pathlib import Path

import joblib

from src.preprocessing.text_cleaner import clean_text


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DB_PATH = ROOT / "data" / "db" / "fanpage_nlp.sqlite3"
DEFAULT_MODEL_PATH = ROOT / "models_artifacts" / "sentiment" / "sentiment_baseline.joblib"
DEFAULT_METRICS_PATH = ROOT / "reports" / "sentiment" / "baseline_metrics.json"


def now_iso() -> str:
    return datetime.now().replace(microsecond=0).isoformat()


def ensure_comment_sentiment_columns(connection: sqlite3.Connection) -> None:
    columns = {row[1] for row in connection.execute("PRAGMA table_info(comments)").fetchall()}
    if "sentiment_model_version" not in columns:
        connection.execute("ALTER TABLE comments ADD COLUMN sentiment_model_version TEXT")
    if "needs_manual_review" not in columns:
        connection.execute("ALTER TABLE comments ADD COLUMN needs_manual_review INTEGER DEFAULT 0")
    connection.commit()


def load_model_version(metrics_path: Path) -> str:
    if not metrics_path.exists():
        return "unknown"
    metrics = json.loads(metrics_path.read_text(encoding="utf-8"))
    return str(metrics.get("version", "unknown"))


def predict_with_confidence(model, texts: list[str]) -> tuple[list[str], list[float]]:
    labels = list(model.predict(texts))
    if hasattr(model, "predict_proba"):
        probabilities = model.predict_proba(texts)
        confidences = [float(max(row)) for row in probabilities]
    else:
        confidences = [0.0 for _ in labels]
    return labels, confidences


def predict_comment_sentiment(
    db_path: Path,
    model_path: Path,
    metrics_path: Path,
    review_threshold: float = 0.45,
) -> int:
    model = joblib.load(model_path)
    model_version = load_model_version(metrics_path)
    run_id = f"run_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}"

    with sqlite3.connect(db_path) as connection:
        ensure_comment_sentiment_columns(connection)
        connection.execute(
            """
            INSERT INTO pipeline_runs (run_id, pipeline_name, status, source, started_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (run_id, "predict_comment_sentiment", "running", str(model_path), now_iso()),
        )
        connection.commit()

        try:
            rows = connection.execute(
                """
                SELECT comment_id, message, clean_text
                FROM comments
                ORDER BY id
                """
            ).fetchall()
            comment_ids = [row[0] for row in rows]
            texts = [
                row[2] if row[2] else clean_text(row[1], mode="tfidf")
                for row in rows
            ]
            labels, confidences = predict_with_confidence(model, texts)
            prepared = [
                (
                    label,
                    confidence,
                    model_version,
                    int(confidence < review_threshold),
                    comment_id,
                )
                for comment_id, label, confidence in zip(comment_ids, labels, confidences)
            ]
            connection.executemany(
                """
                UPDATE comments
                SET sentiment_label = ?,
                    sentiment_score = ?,
                    sentiment_model_version = ?,
                    needs_manual_review = ?
                WHERE comment_id = ?
                """,
                prepared,
            )
            connection.execute(
                """
                UPDATE pipeline_runs
                SET status = ?,
                    finished_at = ?,
                    comments_processed = ?
                WHERE run_id = ?
                """,
                ("success", now_iso(), len(prepared), run_id),
            )
            connection.commit()
            return len(prepared)
        except Exception as exc:
            connection.rollback()
            connection.execute(
                """
                UPDATE pipeline_runs
                SET status = ?,
                    finished_at = ?,
                    error_message = ?
                WHERE run_id = ?
                """,
                ("failed", now_iso(), str(exc), run_id),
            )
            connection.commit()
            raise


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Predict sentiment labels for comments in SQLite.")
    parser.add_argument("--db-path", type=Path, default=DEFAULT_DB_PATH)
    parser.add_argument("--model-path", type=Path, default=DEFAULT_MODEL_PATH)
    parser.add_argument("--metrics-path", type=Path, default=DEFAULT_METRICS_PATH)
    parser.add_argument("--review-threshold", type=float, default=0.45)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv or sys.argv[1:])
    count = predict_comment_sentiment(
        args.db_path,
        args.model_path,
        args.metrics_path,
        args.review_threshold,
    )
    print(f"Predicted sentiment for {count} comments. DB: {args.db_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
