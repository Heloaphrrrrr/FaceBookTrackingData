import sqlite3
import tempfile
import unittest
from pathlib import Path

from src.pipeline.daily_update import load_pipeline_config
from src.pipeline.run_logging import finish_pipeline_run, start_pipeline_run
from src.pipeline.scheduler import parse_clock


class PipelineAutomationTests(unittest.TestCase):
    def test_default_config_is_valid(self) -> None:
        config = load_pipeline_config()
        self.assertEqual(config["timezone"], "Asia/Ho_Chi_Minh")
        self.assertEqual(config["recommendation"]["top_k"], 5)

    def test_parse_clock(self) -> None:
        parsed = parse_clock("06:30")
        self.assertEqual((parsed.hour, parsed.minute), (6, 30))
        with self.assertRaises(ValueError):
            parse_clock("25:00")

    def test_top_level_run_can_record_failure(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            db_path = Path(directory) / "pipeline.sqlite3"
            run_id = start_pipeline_run(db_path, "test_pipeline", "unit_test")
            finish_pipeline_run(db_path, run_id, status="failed", error_message="step=test: expected")
            connection = sqlite3.connect(db_path)
            try:
                row = connection.execute(
                    "SELECT status, error_message, finished_at FROM pipeline_runs WHERE run_id = ?",
                    (run_id,),
                ).fetchone()
            finally:
                connection.close()
            self.assertEqual(row[0], "failed")
            self.assertIn("step=test", row[1])
            self.assertIsNotNone(row[2])


if __name__ == "__main__":
    unittest.main()
