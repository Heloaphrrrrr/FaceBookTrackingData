import unittest

from src.models.anomaly.train_baseline import build_reason, classification_metrics, risk_level


class AnomalyDetectionTests(unittest.TestCase):
    def test_metrics_are_correct(self) -> None:
        metrics = classification_metrics([1, 1, 0, 0], [1, 0, 1, 0])
        self.assertEqual(metrics["true_positives"], 1)
        self.assertEqual(metrics["false_positives"], 1)
        self.assertAlmostEqual(metrics["f1"], 0.5)

    def test_high_risk_has_explainable_reason(self) -> None:
        row = {"angry_count": 30, "sad_count": 20, "negative_ratio": 0.6}
        z_scores = {"angry_count": 2.1, "sad_count": 1.8, "negative_ratio": 1.7}
        self.assertEqual(risk_level(row, z_scores), "high")
        reason = build_reason(row, z_scores)
        self.assertIn("angry_count", reason)
        self.assertIn("negative_ratio", reason)


if __name__ == "__main__":
    unittest.main()
