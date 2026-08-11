import sqlite3
import tempfile
import unittest
from pathlib import Path

from src.database.migrations import apply_pending_migrations
from src.pipeline.artifact_retention import prune_versioned_artifacts


class ArtifactRetentionTests(unittest.TestCase):
    def test_prune_keeps_only_the_newest_versions_and_the_pointer_file(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            artifact_dir = Path(directory)
            (artifact_dir / "engagement_baseline.joblib").write_bytes(b"pointer")
            timestamps = [
                "20260101_010101",
                "20260102_020202",
                "20260103_030303",
                "20260104_040404",
                "20260105_050505",
            ]
            for stamp in timestamps:
                (artifact_dir / f"engagement_baseline_{stamp}.joblib").write_bytes(b"x")

            deleted = prune_versioned_artifacts(artifact_dir, "engagement", keep=3)

            self.assertEqual(len(deleted), 2)
            remaining = sorted(path.name for path in artifact_dir.glob("*.joblib"))
            self.assertEqual(
                remaining,
                [
                    "engagement_baseline.joblib",
                    "engagement_baseline_20260103_030303.joblib",
                    "engagement_baseline_20260104_040404.joblib",
                    "engagement_baseline_20260105_050505.joblib",
                ],
            )

    def test_prune_is_a_no_op_when_within_the_retention_limit(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            artifact_dir = Path(directory)
            (artifact_dir / "topic_baseline.joblib").write_bytes(b"pointer")
            (artifact_dir / "topic_baseline_20260101_010101.joblib").write_bytes(b"x")

            deleted = prune_versioned_artifacts(artifact_dir, "topic", keep=3)

            self.assertEqual(deleted, [])
            self.assertEqual(len(list(artifact_dir.glob("*.joblib"))), 2)


class SchemaMigrationTests(unittest.TestCase):
    def test_adds_split_column_to_a_pre_existing_engagement_predictions_table(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            db_path = Path(directory) / "legacy.sqlite3"
            connection = sqlite3.connect(db_path)
            try:
                connection.execute(
                    """
                    CREATE TABLE engagement_predictions (
                      id INTEGER PRIMARY KEY AUTOINCREMENT,
                      post_id TEXT UNIQUE NOT NULL,
                      actual_engagement REAL,
                      predicted_engagement REAL NOT NULL,
                      residual REAL,
                      model_version TEXT NOT NULL,
                      predicted_at TEXT DEFAULT CURRENT_TIMESTAMP
                    )
                    """
                )
                connection.execute(
                    "INSERT INTO engagement_predictions (post_id, predicted_engagement, model_version) "
                    "VALUES ('p1', 1.0, 'v1')"
                )
                connection.commit()

                apply_pending_migrations(connection)

                columns = {row[1] for row in connection.execute("PRAGMA table_info(engagement_predictions)")}
                self.assertIn("split", columns)
                value = connection.execute(
                    "SELECT split FROM engagement_predictions WHERE post_id = 'p1'"
                ).fetchone()[0]
                self.assertEqual(value, "unknown")
            finally:
                connection.close()

    def test_is_idempotent_when_the_column_already_exists(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            db_path = Path(directory) / "current.sqlite3"
            connection = sqlite3.connect(db_path)
            try:
                connection.execute(
                    """
                    CREATE TABLE engagement_predictions (
                      id INTEGER PRIMARY KEY AUTOINCREMENT,
                      post_id TEXT UNIQUE NOT NULL,
                      predicted_engagement REAL NOT NULL,
                      model_version TEXT NOT NULL,
                      split TEXT NOT NULL DEFAULT 'unknown'
                    )
                    """
                )
                connection.commit()
                apply_pending_migrations(connection)
                apply_pending_migrations(connection)
                columns = [row[1] for row in connection.execute("PRAGMA table_info(engagement_predictions)")]
                self.assertEqual(columns.count("split"), 1)
            finally:
                connection.close()


if __name__ == "__main__":
    unittest.main()
