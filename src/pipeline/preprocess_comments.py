from __future__ import annotations

import argparse
import sqlite3
import sys
import uuid
from datetime import datetime
from pathlib import Path

from src.preprocessing.text_cleaner import clean_text


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DB_PATH = ROOT / "data" / "db" / "fanpage_nlp.sqlite3"


def now_iso() -> str:
    return datetime.now().replace(microsecond=0).isoformat()


def preprocess_comments(db_path: Path, mode: str = "tfidf") -> int:
    with sqlite3.connect(db_path) as connection:
        run_id = f"run_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}"
        connection.execute(
            """
            INSERT INTO pipeline_runs (run_id, pipeline_name, status, source, started_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (run_id, "preprocess_comments", "running", "comments.message", now_iso()),
        )
        connection.commit()

        try:
            rows = connection.execute("SELECT comment_id, message FROM comments").fetchall()
            prepared = [(clean_text(message, mode=mode), comment_id) for comment_id, message in rows]
            connection.executemany(
                "UPDATE comments SET clean_text = ? WHERE comment_id = ?",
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
    parser = argparse.ArgumentParser(description="Clean raw comment text and update comments.clean_text.")
    parser.add_argument("--db-path", type=Path, default=DEFAULT_DB_PATH)
    parser.add_argument("--mode", choices=["tfidf", "transformer"], default="tfidf")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv or sys.argv[1:])
    count = preprocess_comments(args.db_path, args.mode)
    print(f"Preprocessed {count} comments using mode={args.mode}. DB: {args.db_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
