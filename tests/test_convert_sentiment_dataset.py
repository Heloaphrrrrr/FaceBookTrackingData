import unittest

from scripts.convert_sentiment_dataset import TEST_LABELS


class ConvertSentimentDatasetTest(unittest.TestCase):
    def test_test_label_mapping_uses_three_standard_labels(self):
        self.assertEqual(
            TEST_LABELS,
            {
                "POS": "positive",
                "NEG": "negative",
                "NEU": "neutral",
            },
        )


if __name__ == "__main__":
    unittest.main()
