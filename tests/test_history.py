import unittest
from datetime import UTC, datetime

from radar.history import add_snapshot, term_history


def report(day, hits, total=10):
    timestamp = f"2026-11-{day:02}T03:17:00+00:00"
    return {"generated_at": timestamp, "current_start": f"2026-11-{day - 7:02}T03:17:00+00:00",
            "current_count": total, "coverage": [{"source": "Hacker News", "included": True}],
            "term_counts": {"ai agents": hits}}


class HistoryTests(unittest.TestCase):
    def test_same_week_keeps_latest_snapshot(self):
        archive = add_snapshot({}, report(23, 2))
        archive = add_snapshot(archive, report(25, 4))
        archive = add_snapshot(archive, report(24, 1))
        points = term_history(archive, " AI   agents ", 2, datetime(2026, 11, 29, tzinfo=UTC))["weeks"]
        self.assertEqual(len(archive), 1)
        self.assertEqual(points[0]["status"], "missing")
        self.assertIsNone(points[0]["count"])
        self.assertEqual(points[1]["count"], 4)
        self.assertEqual(points[1]["share_percent"], 40.0)
        self.assertTrue(points[1]["coverage"][0]["included"])

    def test_empty_sample_and_observed_zero_are_distinct(self):
        archive = add_snapshot({}, report(18, 0, 0))
        archive = add_snapshot(archive, report(25, 0))
        points = term_history(archive, "AI agents", 2, datetime(2026, 11, 29, tzinfo=UTC))["weeks"]
        self.assertEqual((points[0]["status"], points[0]["count"]), ("empty", None))
        self.assertEqual((points[1]["status"], points[1]["count"]), ("observed", 0))
