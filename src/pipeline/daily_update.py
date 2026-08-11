from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from pathlib import Path

from scripts.convert_sentiment_dataset import convert_dataset
from src.models.anomaly.train_baseline import train_anomaly_baseline
from src.models.engagement.train_baseline import train_engagement_baseline
from src.models.recommendation.posting_time import recommend_posting_times
from src.models.sentiment.train_baseline import train_baselines
from src.models.topic.train_baseline import train_topic_baseline
from src.pipeline.import_sample_data import import_sample_data
from src.pipeline.predict_comment_sentiment import predict_comment_sentiment
from src.pipeline.preprocess_comments import preprocess_comments
from src.pipeline.run_logging import finish_pipeline_run, start_pipeline_run


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG_PATH = ROOT / "configs" / "pipeline.json"


def load_pipeline_config(config_path: Path = DEFAULT_CONFIG_PATH) -> dict:
    config = json.loads(config_path.read_text(encoding="utf-8"))
    required = {
        "database_path",
        "sample_data_dir",
        "sentiment_source_dir",
        "sentiment_dataset_path",
        "recommendation",
    }
    missing = required - set(config)
    if missing:
        raise ValueError(f"Missing pipeline config keys: {sorted(missing)}")
    return config


def project_path(value: str) -> Path:
    path = Path(value)
    return path if path.is_absolute() else ROOT / path


def database_counts(db_path: Path) -> dict[str, int]:
    with sqlite3.connect(db_path) as connection:
        return {
            table: int(connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0])
            for table in ("pages", "posts", "comments")
        }


def execute_pipeline(
    *,
    config_path: Path = DEFAULT_CONFIG_PATH,
    pipeline_name: str = "daily_pipeline",
    retrain_sentiment: bool = False,
) -> dict:
    config = load_pipeline_config(config_path)
    db_path = project_path(config["database_path"])
    run_id = start_pipeline_run(db_path, pipeline_name, str(config_path))
    current_step = "initialize"
    steps: dict[str, object] = {}

    try:
        if retrain_sentiment:
            current_step = "convert_sentiment_dataset"
            sentiment_dataset = project_path(config["sentiment_dataset_path"])
            steps[current_step] = convert_dataset(
                project_path(config["sentiment_source_dir"]), sentiment_dataset
            )

            current_step = "train_sentiment_baseline"
            sentiment_output = train_baselines(
                sentiment_dataset,
                ROOT / "models_artifacts" / "sentiment",
                ROOT / "reports" / "sentiment",
                db_path,
            )
            steps[current_step] = {
                "best_model": sentiment_output["best_model"],
                "version": sentiment_output["version"],
            }

        current_step = "import_sample_data"
        steps[current_step] = import_sample_data(db_path, project_path(config["sample_data_dir"]))

        current_step = "preprocess_comments"
        steps[current_step] = preprocess_comments(db_path)

        current_step = "predict_comment_sentiment"
        steps[current_step] = predict_comment_sentiment(
            db_path,
            ROOT / "models_artifacts" / "sentiment" / "sentiment_baseline.joblib",
            ROOT / "reports" / "sentiment" / "baseline_metrics.json",
        )

        current_step = "train_topic_baseline"
        topic_output = train_topic_baseline(
            db_path,
            ROOT / "models_artifacts" / "topic",
            ROOT / "reports" / "topic",
        )
        steps[current_step] = {
            "version": topic_output["version"],
            "topic_count": topic_output["topic_count"],
        }

        current_step = "train_anomaly_baseline"
        anomaly_output = train_anomaly_baseline(
            db_path,
            ROOT / "models_artifacts" / "anomaly",
            ROOT / "reports" / "anomaly",
        )
        steps[current_step] = {
            "version": anomaly_output["version"],
            "alert_count": anomaly_output["alert_count"],
        }

        current_step = "train_engagement_baseline"
        engagement_output = train_engagement_baseline(
            db_path,
            ROOT / "models_artifacts" / "sentiment" / "sentiment_baseline.joblib",
            ROOT / "models_artifacts" / "engagement",
            ROOT / "reports" / "engagement",
        )
        steps[current_step] = {
            "version": engagement_output["version"],
            "best_model": engagement_output["best_model"],
        }

        current_step = "posting_time_recommendation"
        recommendation_config = config["recommendation"]
        with sqlite3.connect(db_path) as connection:
            page_ids = [row[0] for row in connection.execute("SELECT page_id FROM pages ORDER BY page_id")]
        recommendation_outputs = []
        for index, page_id in enumerate(page_ids):
            report_dir = ROOT / "reports" / "recommendation"
            if index > 0:
                report_dir = report_dir / page_id
            recommendation_outputs.append(
                recommend_posting_times(
                    db_path=db_path,
                    model_path=ROOT / "models_artifacts" / "engagement" / "engagement_baseline.joblib",
                    report_dir=report_dir,
                    page_id=page_id,
                    message=recommendation_config["message"],
                    post_type=recommendation_config["post_type"],
                    topic_name=recommendation_config["topic_name"],
                    sentiment_tone=recommendation_config["sentiment_tone"],
                    top_k=int(recommendation_config.get("top_k", 5)),
                )
            )
        steps[current_step] = {
            "pages": len(recommendation_outputs),
            "strategy": recommendation_outputs[0]["strategy"] if recommendation_outputs else "none",
        }

        counts = database_counts(db_path)
        finish_pipeline_run(
            db_path,
            run_id,
            status="success",
            pages_processed=counts["pages"],
            posts_processed=counts["posts"],
            comments_processed=counts["comments"],
        )
        return {"run_id": run_id, "status": "success", "counts": counts, "steps": steps}
    except Exception as exc:
        counts = database_counts(db_path)
        finish_pipeline_run(
            db_path,
            run_id,
            status="failed",
            pages_processed=counts["pages"],
            posts_processed=counts["posts"],
            comments_processed=counts["comments"],
            error_message=f"step={current_step}: {exc}",
        )
        raise


def run_daily_pipeline(config_path: Path = DEFAULT_CONFIG_PATH) -> dict:
    return execute_pipeline(config_path=config_path, pipeline_name="daily_pipeline")


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the complete daily fanpage NLP pipeline.")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG_PATH)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv or sys.argv[1:])
    output = run_daily_pipeline(args.config)
    print(
        f"Daily pipeline completed. Run={output['run_id']}, "
        f"posts={output['counts']['posts']}, comments={output['counts']['comments']}."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
