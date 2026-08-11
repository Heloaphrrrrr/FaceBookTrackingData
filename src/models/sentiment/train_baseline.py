from __future__ import annotations

import argparse
import csv
import json
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.pipeline import Pipeline
from sklearn.svm import LinearSVC

from src.pipeline.artifact_retention import prune_versioned_artifacts


ROOT = Path(__file__).resolve().parents[3]
DEFAULT_DATASET_PATH = ROOT / "data" / "labeled" / "sentiment_reviews.csv"
DEFAULT_ARTIFACT_DIR = ROOT / "models_artifacts" / "sentiment"
DEFAULT_REPORT_DIR = ROOT / "reports" / "sentiment"
DEFAULT_DB_PATH = ROOT / "data" / "db" / "fanpage_nlp.sqlite3"
LABELS = ["positive", "neutral", "negative"]


def load_dataset(path: Path) -> tuple[list[str], list[str], list[str], list[str]]:
    train_texts: list[str] = []
    train_labels: list[str] = []
    test_texts: list[str] = []
    test_labels: list[str] = []

    with path.open("r", newline="", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            text = row["clean_text"] or row["text"]
            label = row["label"]
            if row["split"] == "train":
                train_texts.append(text)
                train_labels.append(label)
            elif row["split"] == "test":
                test_texts.append(text)
                test_labels.append(label)
            else:
                raise ValueError(f"Unknown split: {row['split']}")

    return train_texts, train_labels, test_texts, test_labels


def build_models() -> dict[str, Pipeline]:
    return {
        "tfidf_logistic_regression": Pipeline(
            [
                (
                    "tfidf",
                    TfidfVectorizer(
                        ngram_range=(1, 2),
                        min_df=2,
                        max_df=0.95,
                        sublinear_tf=True,
                    ),
                ),
                (
                    "classifier",
                    LogisticRegression(
                        max_iter=1000,
                        class_weight="balanced",
                        random_state=42,
                    ),
                ),
            ]
        ),
        "tfidf_linear_svm": Pipeline(
            [
                (
                    "tfidf",
                    TfidfVectorizer(
                        ngram_range=(1, 2),
                        min_df=2,
                        max_df=0.95,
                        sublinear_tf=True,
                    ),
                ),
                (
                    "classifier",
                    LinearSVC(
                        class_weight="balanced",
                        random_state=42,
                    ),
                ),
            ]
        ),
    }


def evaluate_model(name: str, model: Pipeline, test_texts: list[str], test_labels: list[str]) -> dict:
    predictions = model.predict(test_texts)
    report = classification_report(
        test_labels,
        predictions,
        labels=LABELS,
        output_dict=True,
        zero_division=0,
    )
    matrix = confusion_matrix(test_labels, predictions, labels=LABELS).tolist()

    return {
        "model_name": name,
        "accuracy": accuracy_score(test_labels, predictions),
        "macro_precision": precision_score(test_labels, predictions, average="macro", zero_division=0),
        "macro_recall": recall_score(test_labels, predictions, average="macro", zero_division=0),
        "macro_f1": f1_score(test_labels, predictions, average="macro", zero_division=0),
        "weighted_f1": f1_score(test_labels, predictions, average="weighted", zero_division=0),
        "negative_recall": report["negative"]["recall"],
        "classification_report": report,
        "confusion_matrix": {
            "labels": LABELS,
            "matrix": matrix,
        },
    }


def save_confusion_matrix(metrics: dict, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    labels = metrics["confusion_matrix"]["labels"]
    matrix = metrics["confusion_matrix"]["matrix"]

    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["actual\\predicted", *labels])
        for label, row in zip(labels, matrix):
            writer.writerow([label, *row])


def register_model_version(
    db_path: Path,
    model_name: str,
    version: str,
    metrics: dict,
    artifact_path: Path,
) -> None:
    with sqlite3.connect(db_path) as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS model_versions (
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              model_name TEXT NOT NULL,
              model_type TEXT NOT NULL,
              version TEXT NOT NULL,
              metrics_json TEXT,
              artifact_path TEXT,
              created_at TEXT DEFAULT CURRENT_TIMESTAMP,
              UNIQUE(model_name, version)
            )
            """
        )
        connection.execute(
            """
            INSERT INTO model_versions (model_name, model_type, version, metrics_json, artifact_path)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(model_name, version) DO UPDATE SET
              metrics_json = excluded.metrics_json,
              artifact_path = excluded.artifact_path,
              created_at = CURRENT_TIMESTAMP
            """,
            (
                model_name,
                "sentiment",
                version,
                json.dumps(metrics, ensure_ascii=False, indent=2),
                str(artifact_path),
            ),
        )
        connection.commit()


def train_baselines(
    dataset_path: Path,
    artifact_dir: Path,
    report_dir: Path,
    db_path: Path,
) -> dict:
    train_texts, train_labels, test_texts, test_labels = load_dataset(dataset_path)
    models = build_models()
    results: list[dict] = []
    fitted_models: dict[str, Pipeline] = {}

    for name, model in models.items():
        model.fit(train_texts, train_labels)
        fitted_models[name] = model
        results.append(evaluate_model(name, model, test_texts, test_labels))

    best_metrics = max(results, key=lambda item: (item["macro_f1"], item["negative_recall"]))
    best_model = fitted_models[best_metrics["model_name"]]
    version = datetime.now().strftime("baseline_%Y%m%d_%H%M%S")

    artifact_dir.mkdir(parents=True, exist_ok=True)
    report_dir.mkdir(parents=True, exist_ok=True)
    artifact_path = artifact_dir / "sentiment_baseline.joblib"
    versioned_artifact_path = artifact_dir / f"sentiment_{version}.joblib"
    metrics_path = report_dir / "baseline_metrics.json"
    confusion_matrix_path = report_dir / "baseline_confusion_matrix.csv"

    joblib.dump(best_model, artifact_path)
    joblib.dump(best_model, versioned_artifact_path)
    prune_versioned_artifacts(artifact_dir, "sentiment")

    output = {
        "version": version,
        "dataset_path": str(dataset_path),
        "artifact_path": str(artifact_path),
        "versioned_artifact_path": str(versioned_artifact_path),
        "train_size": len(train_texts),
        "test_size": len(test_texts),
        "labels": LABELS,
        "results": results,
        "best_model": best_metrics["model_name"],
        "best_metrics": best_metrics,
        "known_limitations": [
            "Trained and evaluated on the local product-review sentiment dataset "
            "(Vietnamese-Sentiment-Analysis), not on real fanpage comments; domain shift "
            "to fanpage-style text (shorter, more emoji/teencode, sarcasm) is expected.",
            "TF-IDF bag-of-words baseline does not model sarcasm, long context, or slang "
            "unseen at training time.",
            "accuracy/macro_f1/negative_recall above measure generalization on held-out "
            "product reviews, not on any fanpage-specific holdout.",
        ],
    }

    metrics_path.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")
    save_confusion_matrix(best_metrics, confusion_matrix_path)
    register_model_version(db_path, "sentiment_baseline", version, best_metrics, artifact_path)

    return output


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Train baseline Vietnamese sentiment models.")
    parser.add_argument("--dataset-path", type=Path, default=DEFAULT_DATASET_PATH)
    parser.add_argument("--artifact-dir", type=Path, default=DEFAULT_ARTIFACT_DIR)
    parser.add_argument("--report-dir", type=Path, default=DEFAULT_REPORT_DIR)
    parser.add_argument("--db-path", type=Path, default=DEFAULT_DB_PATH)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv or sys.argv[1:])
    output = train_baselines(args.dataset_path, args.artifact_dir, args.report_dir, args.db_path)
    best = output["best_metrics"]
    print(
        "Trained sentiment baselines. "
        f"Best={output['best_model']}, "
        f"accuracy={best['accuracy']:.4f}, "
        f"macro_f1={best['macro_f1']:.4f}, "
        f"negative_recall={best['negative_recall']:.4f}"
    )
    print(f"Artifact: {output['artifact_path']}")
    print(f"Metrics: {args.report_dir / 'baseline_metrics.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
