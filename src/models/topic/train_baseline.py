from __future__ import annotations

import argparse
import csv
import json
import sqlite3
import sys
import unicodedata
import uuid
from collections import Counter
from datetime import datetime
from itertools import permutations
from pathlib import Path

import joblib
from sklearn.decomposition import NMF
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import adjusted_rand_score

from src.database.migrations import apply_pending_migrations
from src.pipeline.artifact_retention import prune_versioned_artifacts
from src.preprocessing.text_cleaner import clean_text


ROOT = Path(__file__).resolve().parents[3]
DEFAULT_DB_PATH = ROOT / "data" / "db" / "fanpage_nlp.sqlite3"
DEFAULT_ARTIFACT_DIR = ROOT / "models_artifacts" / "topic"
DEFAULT_REPORT_DIR = ROOT / "reports" / "topic"
DEFAULT_TOPIC_COUNT = 5

STOP_WORDS = {
    "a", "ai", "bi", "cho", "co", "cua", "da", "dang", "de", "den", "di",
    "do", "duoc", "gi", "giup", "hang", "hay", "khi", "khong", "la", "lai",
    "lam", "minh", "mot", "nay", "nha", "nhan", "nhieu", "nhung", "oi", "qua",
    "rat", "roi", "se", "shop", "thi", "thay", "the", "trong", "tu", "van", "voi",
}

TOPIC_LEXICONS = {
    "khuyen_mai": {"sale", "giam", "gia", "ma", "khuyen", "mai", "flash", "299k"},
    "giao_hang": {"giao", "lich", "noi", "thanh", "24h", "khu", "vuc", "shipper"},
    "san_pham_moi": {"moi", "chat", "lieu", "mau", "bo", "suu", "tap", "xinh"},
    "doi_tra": {"doi", "tra", "loi", "chinh", "sach", "bao", "hanh", "phan", "hoi"},
    "giao_hang_cham": {"cham", "qua", "tai", "van", "chuyen", "xin", "loi", "don"},
}


def ensure_tables(connection: sqlite3.Connection) -> None:
    schema = (ROOT / "src" / "database" / "schema.sql").read_text(encoding="utf-8")
    connection.executescript(schema)
    apply_pending_migrations(connection)


def load_post_documents(connection: sqlite3.Connection) -> list[dict]:
    posts = connection.execute(
        "SELECT post_id, message, topic_seed FROM posts ORDER BY id"
    ).fetchall()
    output = []
    for post_id, message, topic_seed in posts:
        comments = connection.execute(
            "SELECT COALESCE(clean_text, message) FROM comments WHERE post_id = ? ORDER BY id",
            (post_id,),
        ).fetchall()
        post_text = clean_text(message or "", mode="tfidf")
        comment_text = " ".join(row[0] or "" for row in comments)
        output.append(
            {
                "post_id": post_id,
                "text": " ".join([post_text] * 4 + [comment_text]),
                "topic_seed": topic_seed,
            }
        )
    return output


def predict_topic_for_message(message: str, artifact: dict) -> tuple[str, float]:
    """Predict a post's topic from its own message only, before any comments exist.

    Applies the already-fitted vectorizer/NMF to the post text alone, so the result
    is safe to use as a pre-publication feature (e.g. engagement prediction). This is
    distinct from post_analytics.topic_name, which is assigned from post text combined
    with all of the post's eventual comments and therefore leaks post-publication
    information if used to predict engagement for an unpublished draft.
    """
    vectorizer = artifact["vectorizer"]
    model = artifact["model"]
    topic_names = artifact["topic_names"]
    text = clean_text(message or "", mode="tfidf")
    weights = model.transform(vectorizer.transform([text]))[0]
    total = float(weights.sum())
    topic_id = int(weights.argmax())
    confidence = float(weights.max() / total) if total else 0.0
    return topic_names[topic_id], confidence


def top_terms(components, feature_names, limit: int = 10) -> list[list[str]]:
    return [
        [feature_names[index] for index in component.argsort()[-limit:][::-1]]
        for component in components
    ]


def fold_vietnamese(text: str) -> str:
    decomposed = unicodedata.normalize("NFD", text.lower()).replace("đ", "d")
    return "".join(character for character in decomposed if unicodedata.category(character) != "Mn")


def assign_topic_names(keywords_by_topic: list[list[str]]) -> list[str]:
    names = list(TOPIC_LEXICONS)
    folded_terms = [
        {term for keyword in keywords for term in fold_vietnamese(keyword).split()}
        for keywords in keywords_by_topic
    ]
    scores = [[len(terms & TOPIC_LEXICONS[name]) for name in names] for terms in folded_terms]
    best_order = max(
        permutations(range(len(names)), len(keywords_by_topic)),
        key=lambda order: sum(scores[index][name_index] for index, name_index in enumerate(order)),
    )
    return [names[name_index] for name_index in best_order]


def register_model(
    connection: sqlite3.Connection,
    version: str,
    metrics: dict,
    artifact_path: Path,
) -> None:
    connection.execute(
        """
        INSERT INTO model_versions (model_name, model_type, version, metrics_json, artifact_path)
        VALUES (?, ?, ?, ?, ?)
        ON CONFLICT(model_name, version) DO UPDATE SET
          metrics_json = excluded.metrics_json,
          artifact_path = excluded.artifact_path,
          created_at = CURRENT_TIMESTAMP
        """,
        ("topic_baseline", "topic", version, json.dumps(metrics, ensure_ascii=False), str(artifact_path)),
    )


def train_topic_baseline(
    db_path: Path,
    artifact_dir: Path,
    report_dir: Path,
    topic_count: int = DEFAULT_TOPIC_COUNT,
) -> dict:
    with sqlite3.connect(db_path) as connection:
        ensure_tables(connection)
        documents = load_post_documents(connection)
        if len(documents) < topic_count:
            raise ValueError("The number of posts must be at least the requested topic count.")

        vectorizer = TfidfVectorizer(
            ngram_range=(1, 2),
            min_df=2,
            max_df=0.95,
            max_features=3000,
            stop_words=sorted(STOP_WORDS),
            sublinear_tf=True,
        )
        matrix = vectorizer.fit_transform(item["text"] for item in documents)
        model = NMF(n_components=topic_count, init="nndsvda", random_state=42, max_iter=500)
        topic_weights = model.fit_transform(matrix)
        assignments = topic_weights.argmax(axis=1)
        confidences = [float(row.max() / row.sum()) if row.sum() else 0.0 for row in topic_weights]
        keywords_by_topic = top_terms(model.components_, vectorizer.get_feature_names_out())
        topic_names = assign_topic_names(keywords_by_topic)
        version = datetime.now().strftime("baseline_%Y%m%d_%H%M%S")
        counts = Counter(int(value) for value in assignments)

        artifact_dir.mkdir(parents=True, exist_ok=True)
        report_dir.mkdir(parents=True, exist_ok=True)
        artifact_path = artifact_dir / "topic_baseline.joblib"
        versioned_path = artifact_dir / f"topic_{version}.joblib"
        artifact = {
            "vectorizer": vectorizer,
            "model": model,
            "topic_names": topic_names,
            "topic_keywords": keywords_by_topic,
            "version": version,
        }
        joblib.dump(artifact, artifact_path)
        joblib.dump(artifact, versioned_path)
        prune_versioned_artifacts(artifact_dir, "topic")

        seed_labels = [item["topic_seed"] for item in documents]
        metrics = {
            "version": version,
            "model_name": "tfidf_nmf",
            "topic_count": topic_count,
            "document_count": len(documents),
            "adjusted_rand_index_seed": float(adjusted_rand_score(seed_labels, assignments)),
            "mean_topic_confidence": sum(confidences) / len(confidences),
            "topics": [
                {
                    "topic_id": topic_id,
                    "topic_name": topic_names[topic_id],
                    "keywords": keywords_by_topic[topic_id],
                    "document_count": counts[topic_id],
                }
                for topic_id in range(topic_count)
            ],
            "known_limitations": [
                "adjusted_rand_index_seed and mean_topic_confidence are computed against "
                "mock topic_seed labels generated from a clear per-page template, so they "
                "overstate topic coherence on real, noisier fanpage text.",
                "Topic count (5) and topic names are fixed a priori rather than learned; "
                "requires manual coherence review once real fanpage text is used.",
            ],
        }
        (report_dir / "baseline_metrics.json").write_text(
            json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        with (report_dir / "topic_keywords.csv").open("w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow(["topic_id", "topic_name", "document_count", "keywords"])
            for topic in metrics["topics"]:
                writer.writerow(
                    [topic["topic_id"], topic["topic_name"], topic["document_count"], ", ".join(topic["keywords"])]
                )

        connection.execute("DELETE FROM topics WHERE model_version = ?", (version,))
        connection.executemany(
            """
            INSERT INTO topics (topic_id, topic_name, keywords, document_count, model_version)
            VALUES (?, ?, ?, ?, ?)
            """,
            [
                (topic["topic_id"], topic["topic_name"], json.dumps(topic["keywords"], ensure_ascii=False), topic["document_count"], version)
                for topic in metrics["topics"]
            ],
        )
        for item, topic_id, confidence in zip(documents, assignments, confidences):
            topic_id = int(topic_id)
            connection.execute(
                """
                INSERT INTO post_analytics (
                  post_id, main_topic_id, topic_name, topic_keywords, topic_score,
                  topic_model_version, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(post_id) DO UPDATE SET
                  main_topic_id = excluded.main_topic_id,
                  topic_name = excluded.topic_name,
                  topic_keywords = excluded.topic_keywords,
                  topic_score = excluded.topic_score,
                  topic_model_version = excluded.topic_model_version,
                  updated_at = CURRENT_TIMESTAMP
                """,
                (
                    item["post_id"], topic_id, topic_names[topic_id],
                    json.dumps(keywords_by_topic[topic_id], ensure_ascii=False), confidence, version,
                ),
            )
            connection.execute(
                "UPDATE comments SET topic_id = ? WHERE post_id = ?",
                (topic_id, item["post_id"]),
            )
        register_model(connection, version, metrics, artifact_path)
        connection.execute(
            """
            INSERT INTO pipeline_runs (
              run_id, pipeline_name, status, source, started_at, finished_at, posts_processed
            ) VALUES (?, ?, 'success', ?, ?, ?, ?)
            """,
            (
                f"run_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}",
                "train_topic_baseline",
                str(db_path),
                datetime.now().replace(microsecond=0).isoformat(),
                datetime.now().replace(microsecond=0).isoformat(),
                len(documents),
            ),
        )
        connection.commit()

    return metrics


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Train and apply a TF-IDF + NMF topic baseline.")
    parser.add_argument("--db-path", type=Path, default=DEFAULT_DB_PATH)
    parser.add_argument("--artifact-dir", type=Path, default=DEFAULT_ARTIFACT_DIR)
    parser.add_argument("--report-dir", type=Path, default=DEFAULT_REPORT_DIR)
    parser.add_argument("--topic-count", type=int, default=DEFAULT_TOPIC_COUNT)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv or sys.argv[1:])
    metrics = train_topic_baseline(args.db_path, args.artifact_dir, args.report_dir, args.topic_count)
    print(
        f"Trained topic baseline: {metrics['topic_count']} topics, "
        f"{metrics['document_count']} posts, ARI={metrics['adjusted_rand_index_seed']:.4f}."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
