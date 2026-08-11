from __future__ import annotations

import sqlite3


def _existing_columns(connection: sqlite3.Connection, table: str) -> set[str]:
    return {row[1] for row in connection.execute(f"PRAGMA table_info({table})")}


def _add_column_if_missing(
    connection: sqlite3.Connection, table: str, column: str, definition: str
) -> None:
    if column not in _existing_columns(connection, table):
        connection.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")


def apply_pending_migrations(connection: sqlite3.Connection) -> None:
    """Bring an existing database created from an older schema.sql up to date.

    schema.sql only uses CREATE TABLE IF NOT EXISTS, so it cannot add columns
    to tables that already exist on disk. Call this right after executing
    schema.sql so both fresh and pre-existing databases end up with the same
    columns.
    """
    _add_column_if_missing(
        connection,
        "engagement_predictions",
        "split",
        "TEXT NOT NULL DEFAULT 'unknown'",
    )
    connection.commit()
