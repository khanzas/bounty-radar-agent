"""Offline tests: success, changed input, failure/alternate. No network."""

import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from bounty_radar.core import Criteria, parse_criteria, rank_bounties
from bounty_radar.data import sample_bounties

NOW = datetime(2026, 12, 12, 16, 0, tzinfo=timezone.utc)


class TestParse(unittest.TestCase):
    def test_example_prompt(self):
        c = parse_criteria("Find free bounties over $50 with under 1000 entries, top 5")
        self.assertEqual(c.min_prize, 50)
        self.assertTrue(c.free_only)
        self.assertEqual(c.max_submissions, 1000)
        self.assertEqual(c.limit, 5)

    def test_category_and_fees_ok(self):
        c = parse_criteria("game bounties, fees ok, at least $100")
        self.assertEqual(c.category, "game")
        self.assertFalse(c.free_only)
        self.assertEqual(c.min_prize, 100)


class TestRank(unittest.TestCase):
    def setUp(self):
        self.board = sample_bounties(NOW)

    def test_success_shortlist_ranked_and_filtered(self):
        result = rank_bounties(
            self.board, Criteria(min_prize=50, free_only=True, max_submissions=1000), NOW
        )
        self.assertGreaterEqual(len(result["matches"]), 2)
        scores = [s.score for s in result["matches"]]
        self.assertEqual(scores, sorted(scores, reverse=True))
        for s in result["matches"]:
            self.assertEqual(s.failed, [])
            self.assertGreaterEqual(s.bounty["reward_amount"], 50)
            self.assertFalse(s.bounty["entry_fee"])
            self.assertLessEqual(s.bounty["submission_count"], 1000)
        # Deterministic: same input, same order.
        again = rank_bounties(
            self.board, Criteria(min_prize=50, free_only=True, max_submissions=1000), NOW
        )
        self.assertEqual(
            [s.bounty["slug"] for s in result["matches"]],
            [s.bounty["slug"] for s in again["matches"]],
        )

    def test_changed_input_changes_result(self):
        games = rank_bounties(self.board, Criteria(min_prize=10, category="game"), NOW)
        self.assertTrue(games["matches"])
        self.assertTrue(all(s.bounty["category"] == "game" for s in games["matches"]))
        rich = rank_bounties(self.board, Criteria(min_prize=1000, free_only=True), NOW)
        self.assertEqual([s.bounty["slug"] for s in rich["matches"]], ["token-radar-01"])

    def test_failure_no_match_returns_alternate(self):
        result = rank_bounties(
            self.board, Criteria(min_prize=5000, free_only=True, category="video"), NOW
        )
        self.assertEqual(result["matches"], [])
        self.assertIsNotNone(result["alternate"])
        self.assertTrue(result["alternate"].failed)

    def test_closed_bounty_never_matches(self):
        result = rank_bounties(self.board, Criteria(min_prize=0, free_only=False), NOW)
        slugs = [s.bounty["slug"] for s in result["matches"]]
        self.assertNotIn("flight-game-01", slugs)  # deadline already passed


if __name__ == "__main__":
    unittest.main()
