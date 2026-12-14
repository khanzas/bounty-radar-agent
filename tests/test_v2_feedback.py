"""v2: answering tester feedback (starters, sample, deadline windows)."""
import unittest
from datetime import datetime, timedelta, timezone

from bounty_radar.agent import handle_query
from bounty_radar.core import STARTER_PROMPTS, greeting_reply, parse_criteria, rank_bounties


class TestStarters(unittest.TestCase):
    def test_five_concrete_starters(self):
        self.assertEqual(len(STARTER_PROMPTS), 5)
        self.assertIn("Python dev with 5 hrs/week", STARTER_PROMPTS[0])

    def test_greeting_shows_starters_and_sample_format(self):
        for prompt in ("hi", "Tell me what you were created to do", "Show me a sample ranked list"):
            reply = handle_query(prompt)
            self.assertIn("Python dev with 5 hrs/week", reply)
            self.assertIn("Sample output format", reply)
            self.assertIn("SAMPLE.md", reply)

    def test_greeting_reply_lists_all_starters(self):
        reply = greeting_reply()
        for p in STARTER_PROMPTS:
            self.assertIn(p, reply)


class TestDeadlineWindowParsing(unittest.TestCase):
    def test_python_dev_under_2_weeks(self):
        c = parse_criteria("I'm a Python dev with 5 hrs/week, find bounties under 2 weeks")
        self.assertEqual(c.category, "code")
        self.assertEqual(c.max_days, 14.0)
        self.assertIsNone(c.max_submissions)  # not an entry cap of 2

    def test_entries_cap_still_parses(self):
        c = parse_criteria("Find free bounties over $50 with under 1000 entries, top 5")
        self.assertEqual(c.max_submissions, 1000)
        self.assertIsNone(c.max_days)

    def test_max_days_filters_far_deadlines(self):
        now = datetime.now(timezone.utc)
        soon = {"slug": "a", "title": "Soon", "category": "code", "reward_amount": 100,
                "paid_places": 10, "submission_count": 10, "entry_fee": 0,
                "deadline": (now + timedelta(days=3)).isoformat()}
        far = dict(soon, slug="b", title="Far",
                   deadline=(now + timedelta(days=30)).isoformat())
        result = rank_bounties([soon, far], parse_criteria("code bounties under 2 weeks"), now=now)
        self.assertEqual([s.bounty["slug"] for s in result["matches"]], ["a"])


if __name__ == "__main__":
    unittest.main()
