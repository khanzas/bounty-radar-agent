"""Agent handler tests with no network, no keys, no uagents installed."""

import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from bounty_radar.agent import EXAMPLE_PROMPT, handle_query


class TestHandleQuery(unittest.TestCase):
    def setUp(self):
        os.environ.pop("BOUNTY_RADAR_LIVE", None)  # simulated path

    def test_example_prompt_returns_structured_shortlist(self):
        reply = handle_query(EXAMPLE_PROMPT)
        self.assertIn("Bounty Radar shortlist", reply)
        self.assertIn("score", reply)
        self.assertIn("simulated", reply)  # honest data label
        self.assertIn("status: completed", reply)

    def test_impossible_filter_still_answers_with_alternate(self):
        reply = handle_query("video bounties over $5000, free only")
        self.assertIn("No bounty matches", reply)
        self.assertIn("Alternate pick", reply)

    def test_live_failure_falls_back_to_sample(self):
        with patch.dict(os.environ, {"BOUNTY_RADAR_LIVE": "1"}), patch(
            "bounty_radar.agent.fetch_live_bounties", side_effect=OSError("board down")
        ):
            reply = handle_query(EXAMPLE_PROMPT)
        self.assertIn("Bounty Radar shortlist", reply)
        self.assertIn("simulated", reply)


if __name__ == "__main__":
    unittest.main()
