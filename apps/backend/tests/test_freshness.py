import unittest
from datetime import datetime, timedelta, timezone

from app.modules.locations.freshness import as_utc, classify_freshness


class FreshnessTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 13, 6, 0, tzinfo=timezone.utc)

    def test_naive_observation_is_interpreted_as_utc(self):
        observed = datetime(2026, 12, 13, 5, 30)
        self.assertEqual(as_utc(observed).tzinfo, timezone.utc)
        self.assertEqual(classify_freshness(observed, self.now), "fresh")

    def test_fresh_boundary(self):
        self.assertEqual(classify_freshness(self.now - timedelta(minutes=60), self.now), "fresh")

    def test_stale_window(self):
        self.assertEqual(classify_freshness(self.now - timedelta(minutes=61), self.now), "stale")
        self.assertEqual(classify_freshness(self.now - timedelta(minutes=360), self.now), "stale")

    def test_old_reading_is_unavailable(self):
        self.assertIsNone(classify_freshness(self.now - timedelta(minutes=361), self.now))

    def test_future_timestamp_is_not_stale(self):
        self.assertEqual(classify_freshness(self.now + timedelta(minutes=10), self.now), "fresh")


if __name__ == "__main__":
    unittest.main()
