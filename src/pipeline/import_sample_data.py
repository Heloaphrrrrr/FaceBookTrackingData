from __future__ import annotations

import argparse
import csv
import sqlite3
import sys
import uuid
from datetime import datetime
from pathlib import Path
from typing import Iterable

from src.database.migrations import apply_pending_migrations


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DB_PATH = ROOT / "data" / "db" / "fanpage_nlp.sqlite3"
DEFAULT_SAMPLE_DIR = ROOT / "data" / "sample"
SCHEMA_PATH = ROOT / "src" / "database" / "schema.sql"


def now_iso() -> str:
    return datetime.now().replace(microsecond=0).isoformat()


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def to_int(value: str | None, default: int = 0) -> int:
    if value is None or value == "":
        return default
    return int(value)


def to_float(value: str | None, default: float = 0.0) -> float:
    if value is None or value == "":
        return default
    return float(value)


def init_db(connection: sqlite3.Connection) -> None:
    schema = SCHEMA_PATH.read_text(encoding="utf-8")
    connection.executescript(schema)
    apply_pending_migrations(connection)
    connection.commit()


def upsert_pages(connection: sqlite3.Connection, rows: Iterable[dict[str, str]]) -> int:
    prepared = [
        (
            row["page_id"],
            row["page_name"],
            row.get("category", ""),
            to_int(row.get("fan_count")),
            row.get("created_at", ""),
            row.get("last_synced_at", ""),
        )
        for row in rows
    ]
    connection.executemany(
        """
        INSERT INTO pages (page_id, page_name, category, fan_count, created_at, last_synced_at)
        VALUES (?, ?, ?, ?, ?, ?)
        ON CONFLICT(page_id) DO UPDATE SET
          page_name = excluded.page_name,
          category = excluded.category,
          fan_count = excluded.fan_count,
          created_at = excluded.created_at,
          last_synced_at = excluded.last_synced_at
        """,
        prepared,
    )
    return len(prepared)


def upsert_posts(connection: sqlite3.Connection, rows: Iterable[dict[str, str]]) -> int:
    prepared = [
        (
            row["post_id"],
            row["page_id"],
            row.get("message", ""),
            row.get("post_type", ""),
            row.get("created_time", ""),
            to_int(row.get("like_count")),
            to_int(row.get("love_count")),
            to_int(row.get("haha_count")),
            to_int(row.get("wow_count")),
            to_int(row.get("sad_count")),
            to_int(row.get("angry_count")),
            to_int(row.get("comment_count")),
            to_int(row.get("share_count")),
            row.get("permalink_url", ""),
            to_float(row.get("engagement_score")),
            row.get("sentiment_seed", ""),
            row.get("topic_seed", ""),
            to_int(row.get("is_anomaly_seed")),
        )
        for row in rows
    ]
    connection.executemany(
        """
        INSERT INTO posts (
          post_id, page_id, message, post_type, created_time,
          like_count, love_count, haha_count, wow_count, sad_count, angry_count,
          comment_count, share_count, permalink_url, engagement_score,
          sentiment_seed, topic_seed, is_anomaly_seed
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(post_id) DO UPDATE SET
          page_id = excluded.page_id,
          message = excluded.message,
          post_type = excluded.post_type,
          created_time = excluded.created_time,
          like_count = excluded.like_count,
          love_count = excluded.love_count,
          haha_count = excluded.haha_count,
          wow_count = excluded.wow_count,
          sad_count = excluded.sad_count,
          angry_count = excluded.angry_count,
          comment_count = excluded.comment_count,
          share_count = excluded.share_count,
          permalink_url = excluded.permalink_url,
          engagement_score = excluded.engagement_score,
          sentiment_seed = excluded.sentiment_seed,
          topic_seed = excluded.topic_seed,
          is_anomaly_seed = excluded.is_anomaly_seed
        """,
        prepared,
    )
    return len(prepared)


def upsert_comments(connection: sqlite3.Connection, rows: Iterable[dict[str, str]]) -> int:
    prepared = [
        (
            row["comment_id"],
            row["post_id"],
            row.get("message", ""),
            row.get("created_time", ""),
            to_int(row.get("like_count")),
            row.get("parent_comment_id", ""),
            to_int(row.get("is_reply")),
            row.get("sentiment_seed", ""),
            row.get("topic_seed", ""),
            to_int(row.get("is_anomaly_seed")),
        )
        for row in rows
    ]
    connection.executemany(
        """
        INSERT INTO comments (
          comment_id, post_id, message, created_time, like_count,
          parent_comment_id, is_reply, sentiment_seed, topic_seed, is_anomaly_seed
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(comment_id) DO UPDATE SET
          post_id = excluded.post_id,
          message = excluded.message,
          created_time = excluded.created_time,
          like_count = excluded.like_count,
          parent_comment_id = excluded.parent_comment_id,
          is_reply = excluded.is_reply,
          sentiment_seed = excluded.sentiment_seed,
          topic_seed = excluded.topic_seed,
          is_anomaly_seed = excluded.is_anomaly_seed
        """,
        prepared,
    )
    return len(prepared)


def create_run(connection: sqlite3.Connection, run_id: str, started_at: str) -> None:
    connection.execute(
        """
        INSERT INTO pipeline_runs (run_id, pipeline_name, status, source, started_at)
        VALUES (?, ?, ?, ?, ?)
        """,
        (run_id, "csv_sample_import", "running", "data/sample", started_at),
    )
    connection.commit()


def finish_run(
    connection: sqlite3.Connection,
    run_id: str,
    status: str,
    pages_count: int = 0,
    posts_count: int = 0,
    comments_count: int = 0,
    error_message: str | None = None,
) -> None:
    connection.execute(
        """
        UPDATE pipeline_runs
        SET status = ?,
            finished_at = ?,
            pages_fetched = ?,
            posts_fetched = ?,
            comments_fetched = ?,
            pages_processed = ?,
            posts_processed = ?,
            comments_processed = ?,
            error_message = ?
        WHERE run_id = ?
        """,
        (
            status,
            now_iso(),
            pages_count,
            posts_count,
            comments_count,
            pages_count,
            posts_count,
            comments_count,
            error_message,
            run_id,
        ),
    )
    connection.commit()


def import_sample_data(db_path: Path, sample_dir: Path) -> dict[str, int | str]:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    run_id = f"run_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}"
    started_at = now_iso()

    with sqlite3.connect(db_path) as connection:
        connection.execute("PRAGMA foreign_keys = ON")
        init_db(connection)
        create_run(connection, run_id, started_at)

        try:
            pages = read_csv(sample_dir / "pages.csv")
            posts = read_csv(sample_dir / "posts.csv")
            comments = read_csv(sample_dir / "comments.csv")

            pages_count = upsert_pages(connection, pages)
            posts_count = upsert_posts(connection, posts)
            comments_count = upsert_comments(connection, comments)
            connection.commit()

            finish_run(connection, run_id, "success", pages_count, posts_count, comments_count)
            return {
                "run_id": run_id,
                "status": "success",
                "pages": pages_count,
                "posts": posts_count,
                "comments": comments_count,
                "db_path": str(db_path),
            }
        except Exception as exc:
            connection.rollback()
            finish_run(connection, run_id, "failed", error_message=str(exc))
            raise


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Import sample fanpage CSV files into SQLite.")
    parser.add_argument("--db-path", type=Path, default=DEFAULT_DB_PATH)
    parser.add_argument("--sample-dir", type=Path, default=DEFAULT_SAMPLE_DIR)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv or sys.argv[1:])
    result = import_sample_data(args.db_path, args.sample_dir)
    print(
        "Imported sample data: "
        f"{result['pages']} pages, {result['posts']} posts, {result['comments']} comments. "
        f"DB: {result['db_path']}. Run: {result['run_id']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
