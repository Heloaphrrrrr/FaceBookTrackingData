import unittest
from datetime import datetime

from src.models.recommendation.posting_time import generate_candidate_slots


class PostingTimeTests(unittest.TestCase):
    def test_candidate_grid_has_seven_days_and_eighteen_hours(self) -> None:
        slots = generate_candidate_slots(datetime(2026, 7, 11, 12, 0))
        self.assertEqual(len(slots), 126)
        self.assertEqual({slot.hour for slot in slots}, set(range(6, 24)))
        self.assertEqual(len({slot.date() for slot in slots}), 7)


if __name__ == "__main__":
    unittest.main()
