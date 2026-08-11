from __future__ import annotations

import argparse
import csv
import json
import sqlite3
import sys
import uuid
from datetime import datetime
from pathlib import Path

import joblib
import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.metrics import precision_recall_fscore_support
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from src.database.migrations import apply_pending_migrations
from src.pipeline.artifact_retention import prune_versioned_artifacts


ROOT = Path(__file__).resolve().parents[3]
DEFAULT_DB_PATH = ROOT / "data" / "db" / "fanpage_nlp.sqlite3"
DEFAULT_ARTIFACT_DIR = ROOT / "models_artifacts" / "anomaly"
DEFAULT_REPORT_DIR = ROOT / "reports" / "anomaly"
FEATURES = [
    "negative_ratio", "neutral_ratio", "angry_count", "sad_count",
    "share_count", "comment_count", "comment_growth_rate", "engagement_score",
]


def ensure_tables(connection: sqlite3.Connection) -> None:
    schema = (ROOT / "src" / "database" / "schema.sql").read_text(encoding="utf-8")
    connection.executescript(schema)
    apply_pending_migrations(connection)


def load_features(connection: sqlite3.Connection) -> list[dict]:
    rows = connection.execute(
        """
        SELECT p.post_id, p.page_id, p.angry_count, p.sad_count, p.share_count,
               p.comment_count, p.engagement_score, p.is_anomaly_seed,
               SUM(CASE WHEN c.sentiment_label = 'positive' THEN 1 ELSE 0 END),
               SUM(CASE WHEN c.sentiment_label = 'neutral' THEN 1 ELSE 0 END),
               SUM(CASE WHEN c.sentiment_label = 'negative' THEN 1 ELSE 0 END),
               COUNT(c.comment_id)
        FROM posts p
        LEFT JOIN comments c ON c.post_id = p.post_id
        GROUP BY p.post_id
        ORDER BY p.id
        """
    ).fetchall()
    output = []
    for row in rows:
        total = row[11] or 1
        output.append(
            {
                "post_id": row[0], "page_id": row[1], "angry_count": row[2],
                "sad_count": row[3], "share_count": row[4], "comment_count": row[5],
                "engagement_score": row[6], "is_anomaly_seed": int(row[7]),
                "positive_count": row[8], "neutral_count": row[9], "negative_count": row[10],
                "positive_ratio": row[8] / total, "neutral_ratio": row[9] / total,
                "negative_ratio": row[10] / total,
            }
        )
    for page_id in {row["page_id"] for row in output}:
        page_rows = [row for row in output if row["page_id"] == page_id]
        average_comments = sum(row["comment_count"] for row in page_rows) / len(page_rows)
        for row in page_rows:
            row["comment_growth_rate"] = (
                0.0 if average_comments == 0 else (row["comment_count"] - average_comments) / average_comments
            )
    return output


def page_z_scores(rows: list[dict], fields: list[str]) -> dict[str, dict[str, float]]:
    result: dict[str, dict[str, float]] = {}
    pages = sorted({row["page_id"] for row in rows})
    for page_id in pages:
        page_rows = [row for row in rows if row["page_id"] == page_id]
        for field in fields:
            values = np.array([row[field] for row in page_rows], dtype=float)
            std = float(values.std())
            for row, value in zip(page_rows, values):
                result.setdefault(row["post_id"], {})[field] = 0.0 if std == 0 else float((value - values.mean()) / std)
    return result


def classification_metrics(actual: list[int], predicted: list[int]) -> dict[str, float | int]:
    precision, recall, f1, _ = precision_recall_fscore_support(
        actual, predicted, average="binary", zero_division=0
    )
    return {
        "precision": float(precision), "recall": float(recall), "f1": float(f1),
        "true_positives": sum(a == 1 and p == 1 for a, p in zip(actual, predicted)),
        "false_positives": sum(a == 0 and p == 1 for a, p in zip(actual, predicted)),
        "false_negatives": sum(a == 1 and p == 0 for a, p in zip(actual, predicted)),
        "true_negatives": sum(a == 0 and p == 0 for a, p in zip(actual, predicted)),
    }


def build_reason(row: dict, z_scores: dict[str, float]) -> str:
    reasons = []
    if z_scores["angry_count"] >= 1.5 or row["angry_count"] >= 15:
        reasons.append(f"angry_count cao bat thuong ({row['angry_count']})")
    if z_scores["sad_count"] >= 1.5 or row["sad_count"] >= 12:
        reasons.append(f"sad_count cao bat thuong ({row['sad_count']})")
    if z_scores["negative_ratio"] >= 1.5 or row["negative_ratio"] >= 0.4:
        reasons.append(f"negative_ratio tang dot bien ({row['negative_ratio']:.0%})")
    if not reasons:
        reasons.append("to hop sentiment va reaction lech khoi lich su fanpage")
    return "; ".join(reasons)


def risk_level(row: dict, z_scores: dict[str, float]) -> str:
    strong_signals = sum([
        z_scores["negative_ratio"] >= 1.5 or row["negative_ratio"] >= 0.4,
        z_scores["angry_count"] >= 1.5 or row["angry_count"] >= 15,
        z_scores["sad_count"] >= 1.5 or row["sad_count"] >= 12,
    ])
    if strong_signals >= 2 or (row["negative_ratio"] >= 0.5 and z_scores["angry_count"] >= 1.5):
        return "high"
    if strong_signals == 1 or row["negative_ratio"] >= 0.4:
        return "medium"
    return "low"


def train_anomaly_baseline(db_path: Path, artifact_dir: Path, report_dir: Path) -> dict:
    with sqlite3.connect(db_path) as connection:
        ensure_tables(connection)
        rows = load_features(connection)
        if len(rows) < 10:
            raise ValueError("At least 10 posts are required for anomaly detection.")
        matrix = np.array([[row[field] for field in FEATURES] for row in rows], dtype=float)
        seed = [row["is_anomaly_seed"] for row in rows]
        contamination = min(0.25, max(0.05, sum(seed) / len(seed)))
        model = Pipeline(
            [
                ("scaler", StandardScaler()),
                ("detector", IsolationForest(contamination=contamination, random_state=42, n_estimators=300)),
            ]
        )
        isolation_labels = [int(value == -1) for value in model.fit_predict(matrix)]
        raw_scores = -model.decision_function(matrix)
        min_score, max_score = float(raw_scores.min()), float(raw_scores.max())
        anomaly_scores = [
            0.0 if max_score == min_score else float((value - min_score) / (max_score - min_score))
            for value in raw_scores
        ]
        z_by_post = page_z_scores(rows, ["negative_ratio", "angry_count", "sad_count"])
        rule_labels = [
            int(max(z_by_post[row["post_id"]].values()) >= 1.5) for row in rows
        ]
        crisis_rule_labels = [
            int(row["negative_ratio"] >= 0.4 or row["angry_count"] >= 15 or row["sad_count"] >= 12)
            for row in rows
        ]
        hybrid_labels = [
            int(
                crisis_rule_labels[index] == 1
                or (
                    isolation_labels[index] == 1
                    and (
                        row["negative_ratio"] >= 0.3
                        or row["angry_count"] >= 5
                        or row["sad_count"] >= 5
                    )
                )
            )
            for index, row in enumerate(rows)
        ]
        version = datetime.now().strftime("baseline_%Y%m%d_%H%M%S")

        artifact_dir.mkdir(parents=True, exist_ok=True)
        report_dir.mkdir(parents=True, exist_ok=True)
        artifact_path = artifact_dir / "anomaly_baseline.joblib"
        versioned_path = artifact_dir / f"anomaly_{version}.joblib"
        artifact = {"model": model, "features": FEATURES, "version": version}
        joblib.dump(artifact, artifact_path)
        joblib.dump(artifact, versioned_path)
        prune_versioned_artifacts(artifact_dir, "anomaly")

        alerts = []
        for row, predicted, score in zip(rows, hybrid_labels, anomaly_scores):
            z_scores = z_by_post[row["post_id"]]
            reason = build_reason(row, z_scores) if predicted else None
            risk = risk_level(row, z_scores) if predicted else "low"
            connection.execute(
                """
                INSERT INTO post_analytics (
                  post_id, positive_count, neutral_count, negative_count,
                  positive_ratio, neutral_ratio, negative_ratio,
                  anomaly_score, is_anomaly, risk_level, anomaly_reason,
                  anomaly_model_version, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(post_id) DO UPDATE SET
                  positive_count = excluded.positive_count,
                  neutral_count = excluded.neutral_count,
                  negative_count = excluded.negative_count,
                  positive_ratio = excluded.positive_ratio,
                  neutral_ratio = excluded.neutral_ratio,
                  negative_ratio = excluded.negative_ratio,
                  anomaly_score = excluded.anomaly_score,
                  is_anomaly = excluded.is_anomaly,
                  risk_level = excluded.risk_level,
                  anomaly_reason = excluded.anomaly_reason,
                  anomaly_model_version = excluded.anomaly_model_version,
                  updated_at = CURRENT_TIMESTAMP
                """,
                (
                    row["post_id"], row["positive_count"], row["neutral_count"], row["negative_count"],
                    row["positive_ratio"], row["neutral_ratio"], row["negative_ratio"], score,
                    predicted, risk, reason, version,
                ),
            )
            if predicted:
                alerts.append(
                    {"post_id": row["post_id"], "score": score, "risk_level": risk, "reason": reason,
                     "is_anomaly_seed": row["is_anomaly_seed"]}
                )

        connection.execute("DELETE FROM anomaly_alerts")
        connection.executemany(
            """
            INSERT INTO anomaly_alerts (post_id, anomaly_score, risk_level, reason, model_version)
            VALUES (?, ?, ?, ?, ?)
            """,
            [(a["post_id"], a["score"], a["risk_level"], a["reason"], version) for a in alerts],
        )
        metrics = {
            "version": version, "model_name": "hybrid_isolation_forest_business_rule", "post_count": len(rows),
            "feature_names": FEATURES, "contamination": contamination,
            "isolation_forest": classification_metrics(seed, isolation_labels),
            "rule_zscore": classification_metrics(seed, rule_labels),
            "business_crisis_rule": classification_metrics(seed, crisis_rule_labels),
            "selected_hybrid": classification_metrics(seed, hybrid_labels),
            "alert_count": len(alerts),
            "alerts": sorted(alerts, key=lambda item: item["score"], reverse=True),
            "known_limitations": [
                "precision/recall/F1 above are computed against mock is_anomaly_seed "
                "labels, not human-reviewed real incidents.",
                "Hybrid rule thresholds were tuned to match the mock crisis scenarios and "
                "have not been validated against organic anomalies in real fanpage data.",
            ],
        }
        (report_dir / "baseline_metrics.json").write_text(
            json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        with (report_dir / "anomaly_alerts.csv").open("w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=["post_id", "score", "risk_level", "reason", "is_anomaly_seed"])
            writer.writeheader()
            writer.writerows(metrics["alerts"])
        connection.execute(
            """
            INSERT INTO model_versions (model_name, model_type, version, metrics_json, artifact_path)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(model_name, version) DO UPDATE SET
              metrics_json = excluded.metrics_json,
              artifact_path = excluded.artifact_path,
              created_at = CURRENT_TIMESTAMP
            """,
            ("anomaly_baseline", "anomaly", version, json.dumps(metrics, ensure_ascii=False), str(artifact_path)),
        )
        connection.execute(
            """
            INSERT INTO pipeline_runs (
              run_id, pipeline_name, status, source, started_at, finished_at, posts_processed
            ) VALUES (?, ?, 'success', ?, ?, ?, ?)
            """,
            (
                f"run_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}",
                "train_anomaly_baseline",
                str(db_path),
                datetime.now().replace(microsecond=0).isoformat(),
                datetime.now().replace(microsecond=0).isoformat(),
                len(rows),
            ),
        )
        connection.commit()
    return metrics


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Train and apply anomaly baselines to posts.")
    parser.add_argument("--db-path", type=Path, default=DEFAULT_DB_PATH)
    parser.add_argument("--artifact-dir", type=Path, default=DEFAULT_ARTIFACT_DIR)
    parser.add_argument("--report-dir", type=Path, default=DEFAULT_REPORT_DIR)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv or sys.argv[1:])
    metrics = train_anomaly_baseline(args.db_path, args.artifact_dir, args.report_dir)
    result = metrics["selected_hybrid"]
    print(
        f"Trained anomaly baseline: {metrics['alert_count']} alerts, "
        f"precision={result['precision']:.4f}, recall={result['recall']:.4f}, f1={result['f1']:.4f}."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
