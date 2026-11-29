import unittest
from datetime import UTC, datetime, timedelta
from unittest.mock import patch

from radar.analysis import analyse, deduplicate, trending_terms
from radar.report import render
from radar.sources import HN_AI_TITLE, Story, clean_url, collect_feeds


class RadarTests(unittest.TestCase):
    def test_hn_keyword_matching_filters_prefix_noise(self):
        self.assertIsNone(HN_AI_TITLE.search("Air traffic recordings"))
        self.assertIsNotNone(HN_AI_TITLE.search("AI agent releases were announced"))

    def test_week_over_week_rate_accounts_for_sample_size(self):
        rows = trending_terms(
            [{"agents", "stable"}, {"agents", "stable"}, {"agents"}, set()],
            [{"stable"}, set()],
        )
        row = next(item for item in rows if item["term"] == "agents")
        self.assertEqual(row["current"], 3)
        self.assertEqual(row["rate_change_pp"], 75.0)
        self.assertFalse(any(item["term"] == "stable" for item in rows))

    def test_cross_source_duplicates_preserve_discussion(self):
        now = datetime(2026, 11, 29, tzinfo=UTC)
        url = clean_url("https://example.com/report/?utm_campaign=x")
        rows = deduplicate([
            Story("A report on coding agents", url, now - timedelta(hours=2), "GDELT"),
            Story("A report on coding agents", url, now - timedelta(hours=1), "Hacker News",
                  "https://news.ycombinator.com/item?id=42"),
        ])
        self.assertEqual(len(rows), 1)
        self.assertIn(("https://news.ycombinator.com/item?id=42", "Hacker News discussion"), rows[0]["links"])

    def test_topic_and_html_report(self):
        now = datetime(2026, 11, 29, tzinfo=UTC)
        data = [
            Story("Compiler tools add parallel builds", "https://old.test/compiler", now - timedelta(days=8), "GDELT"),
            Story("Coding agents gain sandbox controls <script>", "https://one.test/a", now - timedelta(days=2), "GDELT"),
            Story("Coding agents gain stronger sandbox controls", "https://two.test/a", now - timedelta(days=1), "GDELT"),
        ]
        report = analyse(data, [], now)
        self.assertEqual((report["current_count"], report["previous_count"]), (2, 1))
        self.assertIn("coding agents", {row["term"] for row in report["trending_words"]})
        self.assertEqual(report["topics"][0]["size"], 2)
        self.assertEqual(report["weekly_topic"]["topic_id"], report["topics"][0]["id"])
        self.assertEqual(report["weekly_topic"]["publisher_count"], 2)
        self.assertEqual(len(report["weekly_topic"]["evidence"]), 2)
        self.assertIn("&lt;script&gt;", render(report))
        self.assertNotIn("<script>", render(report))


    def test_short_feed_enriches_topics_without_biasing_term_comparison(self):
        now = datetime(2026, 11, 29, tzinfo=UTC)
        current = Story("Coding agents add sandbox controls", "https://news.test/agents", now - timedelta(days=2), "Publisher")
        with patch("radar.sources.NEWS_FEEDS", {"Publisher": "https://news.test/feed"}), patch(
            "radar.sources.read_rss", return_value=[current]
        ):
            stories, coverage = collect_feeds(now - timedelta(days=14), now - timedelta(days=7), now)
        self.assertFalse(coverage[0]["comparison"])
        stories.append(Story("Coding agents add stronger sandbox controls", "https://other.test/agents",
                             now - timedelta(days=1), "GDELT"))
        report = analyse(stories, coverage, now)
        self.assertEqual(report["current_count"], 1)
        self.assertEqual(report["weekly_topic"]["headline_count"], 2)


if __name__ == "__main__":
    unittest.main()
