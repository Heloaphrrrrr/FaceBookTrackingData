import unittest

from src.models.engagement.feature_extractor import (
    FORBIDDEN_RAW_FEATURES,
    MODEL_FEATURES,
    assert_no_leakage,
    build_training_features,
)


class EngagementFeatureTests(unittest.TestCase):
    def test_model_feature_allowlist_has_no_post_publication_data(self) -> None:
        assert_no_leakage(MODEL_FEATURES)
        self.assertFalse(FORBIDDEN_RAW_FEATURES & set(MODEL_FEATURES))

    def test_history_for_current_row_uses_only_previous_posts(self) -> None:
        rows = [
            {
                "post_id": "p1", "page_id": "page", "message": "a", "post_type": "text",
                "created_time": "2026-01-01T08:00:00", "engagement_score": 100,
                "topic_name": "topic", "sentiment_tone": "neutral",
            },
            {
                "post_id": "p2", "page_id": "page", "message": "b", "post_type": "text",
                "created_time": "2026-01-02T08:00:00", "engagement_score": 300,
                "topic_name": "topic", "sentiment_tone": "neutral",
            },
        ]
        features, _, _ = build_training_features(rows)
        self.assertEqual(features[1]["page_avg_engagement"], 100)
        self.assertEqual(features[1]["historical_avg_engagement_by_hour"], 100)

    def test_first_row_history_does_not_leak_its_own_target(self) -> None:
        rows = [
            {
                "post_id": "p1", "page_id": "page", "message": "a", "post_type": "text",
                "created_time": "2026-01-01T08:00:00", "engagement_score": 999,
                "topic_name": "topic", "sentiment_tone": "neutral",
            },
        ]
        features, _, _ = build_training_features(rows)
        first = features[0]
        self.assertNotEqual(first["historical_avg_engagement_by_hour"], 999)
        self.assertNotEqual(first["historical_avg_engagement_by_day"], 999)
        self.assertNotEqual(first["historical_avg_engagement_by_topic"], 999)
        self.assertNotEqual(first["page_avg_engagement"], 999)
        self.assertEqual(first["historical_avg_engagement_by_hour"], 0.0)
        self.assertEqual(first["page_avg_engagement"], 0.0)


if __name__ == "__main__":
    unittest.main()
