from __future__ import annotations

import sqlite3
import uuid
from datetime import datetime
from pathlib import Path

from src.database.migrations import apply_pending_migrations


ROOT = Path(__file__).resolve().parents[2]
SCHEMA_PATH = ROOT / "src" / "database" / "schema.sql"


def now_iso() -> str:
    return datetime.now().replace(microsecond=0).isoformat()


def ensure_database(db_path: Path) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(db_path)
    try:
        connection.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
        apply_pending_migrations(connection)
        connection.commit()
    finally:
        connection.close()


def start_pipeline_run(db_path: Path, pipeline_name: str, source: str) -> str:
    ensure_database(db_path)
    run_id = f"run_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}"
    connection = sqlite3.connect(db_path)
    try:
        connection.execute(
            """
            INSERT INTO pipeline_runs (run_id, pipeline_name, status, source, started_at)
            VALUES (?, ?, 'running', ?, ?)
            """,
            (run_id, pipeline_name, source, now_iso()),
        )
        connection.commit()
    finally:
        connection.close()
    return run_id


def finish_pipeline_run(
    db_path: Path,
    run_id: str,
    *,
    status: str,
    pages_processed: int = 0,
    posts_processed: int = 0,
    comments_processed: int = 0,
    error_message: str | None = None,
) -> None:
    if status not in {"success", "failed"}:
        raise ValueError(f"Unsupported terminal pipeline status: {status}")
    connection = sqlite3.connect(db_path)
    try:
        connection.execute(
            """
            UPDATE pipeline_runs
            SET status = ?, finished_at = ?, pages_processed = ?, posts_processed = ?,
                comments_processed = ?, error_message = ?
            WHERE run_id = ?
            """,
            (
                status,
                now_iso(),
                pages_processed,
                posts_processed,
                comments_processed,
                error_message,
                run_id,
            ),
        )
        connection.commit()
    finally:
        connection.close()
