"""Live-mode honesty: unknown fee (None) must never read as free,
and .env loading must not crash when python-dotenv is absent."""

import unittest
from datetime import datetime, timedelta, timezone

from bounty_radar.agent import _load_env_file
from bounty_radar.core import format_reply, parse_criteria, rank_bounties, score_bounty

NOW = datetime.now(timezone.utc)


def _bounty(entry_fee):
    return {
        "slug": "x-1",
        "title": "X Bounty",
        "category": "game",
        "reward_amount": 100,
        "paid_places": 50,
        "submission_count": 10,
        "entry_fee": entry_fee,
        "deadline": (NOW + timedelta(days=2)).isoformat(),
    }


class UnknownFeeTest(unittest.TestCase):
    def test_unknown_fee_scores_neutral_not_free(self):
        _, unknown = score_bounty(_bounty(None), NOW)
        _, free = score_bounty(_bounty(0), NOW)
        self.assertEqual(unknown["fee"], 5.0)
        self.assertEqual(free["fee"], 10.0)

    def test_unknown_fee_labelled_unverified_in_reply(self):
        result = rank_bounties([_bounty(None)], parse_criteria("free bounties over $50"), now=NOW)
        reply = format_reply(result, simulated=False)
        self.assertIn("fee unverified", reply)
        self.assertNotIn(", free,", reply)

    def test_known_free_still_labelled_free(self):
        result = rank_bounties([_bounty(0)], parse_criteria("free bounties over $50"), now=NOW)
        self.assertIn(", free,", format_reply(result, simulated=False))


class EnvLoadTest(unittest.TestCase):
    def test_load_env_file_never_crashes(self):
        _load_env_file()  # no .env / no dotenv: must be a silent no-op


if __name__ == "__main__":
    unittest.main()
