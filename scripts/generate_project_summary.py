from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DB_PATH = ROOT / "data" / "db" / "fanpage_nlp.sqlite3"
DEFAULT_OUTPUT_PATH = ROOT / "reports" / "final" / "project_summary.json"


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def generate_summary(db_path: Path, output_path: Path) -> dict:
    with sqlite3.connect(db_path) as connection:
        counts = {
            table: int(connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0])
            for table in (
                "pages",
                "posts",
                "comments",
                "post_analytics",
                "anomaly_alerts",
                "engagement_predictions",
                "posting_recommendations",
                "pipeline_runs",
                "model_versions",
            )
        }
        sentiment_distribution = dict(
            connection.execute(
                "SELECT sentiment_label, COUNT(*) FROM comments GROUP BY sentiment_label"
            ).fetchall()
        )
        latest_pipeline_runs = [
            {
                "pipeline_name": row[0],
                "status": row[1],
                "started_at": row[2],
                "finished_at": row[3],
                "posts_processed": row[4],
                "comments_processed": row[5],
            }
            for row in connection.execute(
                """
                SELECT pipeline_name, status, started_at, finished_at,
                       posts_processed, comments_processed
                FROM pipeline_runs
                ORDER BY id DESC LIMIT 10
                """
            ).fetchall()
        ]

    sentiment = read_json(ROOT / "reports" / "sentiment" / "baseline_metrics.json")
    topic = read_json(ROOT / "reports" / "topic" / "baseline_metrics.json")
    anomaly = read_json(ROOT / "reports" / "anomaly" / "baseline_metrics.json")
    engagement = read_json(ROOT / "reports" / "engagement" / "baseline_metrics.json")
    recommendation = read_json(
        ROOT / "reports" / "recommendation" / "latest_recommendations.json"
    )
    output = {
        "project": "Facebook Fanpage NLP - Mini Social Listening Dashboard",
        "dataset": counts,
        "sentiment_distribution": sentiment_distribution,
        "metrics": {
            "sentiment": sentiment["best_metrics"],
            "topic": {
                "adjusted_rand_index_seed": topic["adjusted_rand_index_seed"],
                "mean_topic_confidence": topic["mean_topic_confidence"],
                "topic_count": topic["topic_count"],
            },
            "anomaly_isolation_forest": anomaly["isolation_forest"],
            "anomaly_hybrid": anomaly["selected_hybrid"],
            "engagement": engagement["best_metrics"],
        },
        "recommendation": recommendation,
        "latest_pipeline_runs": latest_pipeline_runs,
        "known_limitations": [
            "Mock fanpage data and seed labels can make evaluation easier than real Facebook data.",
            "Engagement topic feature is predicted from the post message alone (pre-publication); it no longer uses the post-plus-comment topic assignment.",
            "Historical average features use a causal expanding window over strictly earlier posts; evaluation uses a fixed chronological 80/20 holdout (see feature_temporality/evaluation_protocol in reports/engagement/baseline_metrics.json).",
            "engagement_predictions stores the holdout-only evaluation model's predictions labeled by split (train/test); the production model (fit on 100% of history) is used only for the saved artifact and post_analytics.predicted_engagement, not for headline metrics.",
        ],
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")
    return output


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate a final project metrics snapshot.")
    parser.add_argument("--db-path", type=Path, default=DEFAULT_DB_PATH)
    parser.add_argument("--output-path", type=Path, default=DEFAULT_OUTPUT_PATH)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv or sys.argv[1:])
    output = generate_summary(args.db_path, args.output_path)
    print(f"Generated project summary: {args.output_path} ({output['dataset']['posts']} posts).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
