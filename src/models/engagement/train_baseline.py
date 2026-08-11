from __future__ import annotations

import argparse
import csv
import json
import math
import sqlite3
import sys
import uuid
from datetime import datetime
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from src.database.migrations import apply_pending_migrations
from src.models.engagement.feature_extractor import (
    CATEGORICAL_FEATURES,
    MODEL_FEATURES,
    NUMERIC_FEATURES,
    build_training_features,
)
from src.models.topic.train_baseline import predict_topic_for_message
from src.pipeline.artifact_retention import prune_versioned_artifacts
from src.preprocessing.text_cleaner import clean_text


ROOT = Path(__file__).resolve().parents[3]
DEFAULT_DB_PATH = ROOT / "data" / "db" / "fanpage_nlp.sqlite3"
DEFAULT_SENTIMENT_MODEL = ROOT / "models_artifacts" / "sentiment" / "sentiment_baseline.joblib"
DEFAULT_TOPIC_MODEL = ROOT / "models_artifacts" / "topic" / "topic_baseline.joblib"
DEFAULT_ARTIFACT_DIR = ROOT / "models_artifacts" / "engagement"
DEFAULT_REPORT_DIR = ROOT / "reports" / "engagement"


def ensure_tables(connection: sqlite3.Connection) -> None:
    connection.executescript((ROOT / "src" / "database" / "schema.sql").read_text(encoding="utf-8"))
    apply_pending_migrations(connection)


def load_rows(
    connection: sqlite3.Connection, sentiment_model_path: Path, topic_model_path: Path
) -> list[dict]:
    records = connection.execute(
        """
        SELECT p.post_id, p.page_id, p.message, p.post_type, p.created_time, p.engagement_score
        FROM posts p
        ORDER BY p.created_time, p.post_id
        """
    ).fetchall()
    messages = [record[2] or "" for record in records]
    if sentiment_model_path.exists():
        sentiment_model = joblib.load(sentiment_model_path)
        tones = list(sentiment_model.predict([clean_text(message, mode="tfidf") for message in messages]))
    else:
        tones = ["neutral"] * len(records)
    if topic_model_path.exists():
        # Pre-publication topic proxy: the topic model applied to the post message alone.
        # post_analytics.topic_name is derived from post text + all of its comments, which
        # would leak post-publication information into an engagement feature.
        topic_artifact = joblib.load(topic_model_path)
        topics = [predict_topic_for_message(message, topic_artifact)[0] for message in messages]
    else:
        topics = ["unknown"] * len(records)
    return [
        {
            "post_id": record[0],
            "page_id": record[1],
            "message": record[2] or "",
            "post_type": record[3] or "text",
            "created_time": record[4],
            "engagement_score": float(record[5]),
            "topic_name": topic_name,
            "sentiment_tone": tone,
        }
        for record, tone, topic_name in zip(records, tones, topics)
    ]


def rank_values(values: list[float]) -> np.ndarray:
    order = np.argsort(values, kind="mergesort")
    ranks = np.empty(len(values), dtype=float)
    index = 0
    while index < len(values):
        end = index
        while end + 1 < len(values) and values[order[end + 1]] == values[order[index]]:
            end += 1
        average_rank = (index + end) / 2.0
        ranks[order[index : end + 1]] = average_rank
        index = end + 1
    return ranks


def spearman_correlation(actual: list[float], predicted: list[float]) -> float:
    actual_rank = rank_values(actual)
    predicted_rank = rank_values(predicted)
    if np.std(actual_rank) == 0 or np.std(predicted_rank) == 0:
        return 0.0
    return float(np.corrcoef(actual_rank, predicted_rank)[0, 1])


def build_pipeline(regressor) -> Pipeline:
    preprocessor = ColumnTransformer(
        [
            ("numeric", StandardScaler(), NUMERIC_FEATURES),
            ("categorical", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CATEGORICAL_FEATURES),
        ]
    )
    return Pipeline([("preprocessor", preprocessor), ("regressor", regressor)])


def evaluate(name: str, model: Pipeline, x_test: list[dict], y_test: list[float]) -> dict:
    predictions = [float(value) for value in model.predict(pd.DataFrame(x_test))]
    return {
        "model_name": name,
        "mae": float(mean_absolute_error(y_test, predictions)),
        "rmse": math.sqrt(float(mean_squared_error(y_test, predictions))),
        "r2": float(r2_score(y_test, predictions)),
        "spearman": spearman_correlation(y_test, predictions),
        "actual": y_test,
        "predicted": predictions,
    }


def train_engagement_baseline(
    db_path: Path,
    sentiment_model_path: Path,
    artifact_dir: Path,
    report_dir: Path,
    topic_model_path: Path = DEFAULT_TOPIC_MODEL,
) -> dict:
    with sqlite3.connect(db_path) as connection:
        ensure_tables(connection)
        rows = load_rows(connection, sentiment_model_path, topic_model_path)
        features, targets, history = build_training_features(rows)
        split_index = max(1, int(len(features) * 0.8))
        x_train, x_test = features[:split_index], features[split_index:]
        y_train, y_test = targets[:split_index], targets[split_index:]
        candidates = {
            "random_forest": RandomForestRegressor(
                n_estimators=400, min_samples_leaf=2, random_state=42, n_jobs=-1
            ),
            "gradient_boosting": GradientBoostingRegressor(
                n_estimators=200, learning_rate=0.04, max_depth=2, random_state=42, loss="huber"
            ),
        }
        results = []
        fitted = {}
        for name, regressor in candidates.items():
            model = build_pipeline(regressor)
            model.fit(pd.DataFrame(x_train), y_train)
            fitted[name] = model
            results.append(evaluate(name, model, x_test, y_test))
        best_metrics = min(results, key=lambda item: (item["rmse"], -item["spearman"]))
        best_name = best_metrics["model_name"]

        # Evaluation model: fit ONLY on the chronological train slice. Used both for the
        # reported holdout metrics (best_metrics, from `results` above) and for the
        # engagement_predictions rows stored below, so the dashboard never shows a
        # production model's in-sample fit as if it were holdout accuracy.
        evaluation_model = fitted[best_name]

        # Production model: refit on 100% of history. This is what gets saved as the
        # artifact used by posting-time recommendation, and what post_analytics.predicted_engagement
        # reflects. It is intentionally kept separate from the evaluation metrics above.
        production_model = clone(evaluation_model)
        production_model.fit(pd.DataFrame(features), targets)
        production_predictions = [float(value) for value in production_model.predict(pd.DataFrame(features))]
        version = datetime.now().strftime("baseline_%Y%m%d_%H%M%S")

        transformed_names = list(production_model.named_steps["preprocessor"].get_feature_names_out())
        importances = list(production_model.named_steps["regressor"].feature_importances_)
        feature_importance = sorted(
            [
                {"feature": name.replace("numeric__", "").replace("categorical__", ""), "importance": float(value)}
                for name, value in zip(transformed_names, importances)
            ],
            key=lambda item: item["importance"],
            reverse=True,
        )
        output = {
            "version": version,
            "best_model": best_name,
            "train_size": len(x_train),
            "test_size": len(x_test),
            "split_strategy": "chronological_80_20",
            "topic_feature_source": "post_message_pre_publication_topic_model",
            "feature_temporality": (
                "causal_expanding_window: each row's historical_avg_* features are computed only "
                "from posts strictly earlier by created_time, so no row's features see its own or "
                "any later post's engagement outcome."
            ),
            "evaluation_protocol": (
                "Fixed chronological holdout. best_metrics/results above come from a model fit only "
                "on the first 80% of posts by time (x_train) and scored on the untouched last 20% "
                "(x_test). engagement_predictions stores that same holdout-only model's predictions "
                "for every post, labeled split='train' or split='test', so dashboard charts can show "
                "true out-of-sample accuracy instead of an optimistic in-sample fit."
            ),
            "production_model_note": (
                "The saved artifact and post_analytics.predicted_engagement come from a separate "
                "production model refit on 100% of history for use in future draft recommendations; "
                "its in-sample fit is not used for the reported accuracy metrics."
            ),
            "model_features": MODEL_FEATURES,
            "results": results,
            "best_metrics": best_metrics,
            "feature_importance": feature_importance,
            "recommendation_model_eligible": bool(best_metrics["r2"] >= 0.2 and best_metrics["spearman"] >= 0.3),
        }
        artifact_dir.mkdir(parents=True, exist_ok=True)
        report_dir.mkdir(parents=True, exist_ok=True)
        artifact_path = artifact_dir / "engagement_baseline.joblib"
        versioned_path = artifact_dir / f"engagement_{version}.joblib"
        artifact = {"model": production_model, "history": history, "version": version, "metrics": output}
        joblib.dump(artifact, artifact_path)
        joblib.dump(artifact, versioned_path)
        prune_versioned_artifacts(artifact_dir, "engagement")
        (report_dir / "baseline_metrics.json").write_text(
            json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        with (report_dir / "feature_importance.csv").open("w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=["feature", "importance"])
            writer.writeheader()
            writer.writerows(feature_importance)

        train_predictions = [float(value) for value in evaluation_model.predict(pd.DataFrame(x_train))]
        eval_predictions = train_predictions + list(best_metrics["predicted"])
        eval_split_labels = ["train"] * len(x_train) + ["test"] * len(x_test)

        connection.execute("DELETE FROM engagement_predictions")
        for row, actual, eval_predicted, split_label, production_predicted in zip(
            rows, targets, eval_predictions, eval_split_labels, production_predictions
        ):
            connection.execute(
                """
                INSERT INTO engagement_predictions (
                  post_id, actual_engagement, predicted_engagement, residual, model_version, split
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (row["post_id"], actual, eval_predicted, actual - eval_predicted, version, split_label),
            )
            connection.execute(
                "UPDATE post_analytics SET predicted_engagement = ?, updated_at = CURRENT_TIMESTAMP WHERE post_id = ?",
                (production_predicted, row["post_id"]),
            )
        connection.execute(
            """
            INSERT INTO model_versions (model_name, model_type, version, metrics_json, artifact_path)
            VALUES (?, 'engagement', ?, ?, ?)
            ON CONFLICT(model_name, version) DO UPDATE SET
              metrics_json = excluded.metrics_json,
              artifact_path = excluded.artifact_path,
              created_at = CURRENT_TIMESTAMP
            """,
            ("engagement_baseline", version, json.dumps(output, ensure_ascii=False), str(artifact_path)),
        )
        now = datetime.now().replace(microsecond=0).isoformat()
        connection.execute(
            """
            INSERT INTO pipeline_runs (
              run_id, pipeline_name, status, source, started_at, finished_at, posts_processed
            ) VALUES (?, 'train_engagement_baseline', 'success', ?, ?, ?, ?)
            """,
            (f"run_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}", str(db_path), now, now, len(rows)),
        )
        connection.commit()
    return output


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Train leakage-safe engagement regression baselines.")
    parser.add_argument("--db-path", type=Path, default=DEFAULT_DB_PATH)
    parser.add_argument("--sentiment-model-path", type=Path, default=DEFAULT_SENTIMENT_MODEL)
    parser.add_argument("--topic-model-path", type=Path, default=DEFAULT_TOPIC_MODEL)
    parser.add_argument("--artifact-dir", type=Path, default=DEFAULT_ARTIFACT_DIR)
    parser.add_argument("--report-dir", type=Path, default=DEFAULT_REPORT_DIR)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv or sys.argv[1:])
    output = train_engagement_baseline(
        args.db_path,
        args.sentiment_model_path,
        args.artifact_dir,
        args.report_dir,
        topic_model_path=args.topic_model_path,
    )
    metrics = output["best_metrics"]
    print(
        f"Trained engagement baseline: best={output['best_model']}, MAE={metrics['mae']:.2f}, "
        f"RMSE={metrics['rmse']:.2f}, R2={metrics['r2']:.4f}, Spearman={metrics['spearman']:.4f}."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
