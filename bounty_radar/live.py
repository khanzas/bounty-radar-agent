"""Live board adapter — OFF by default.

When enabled (BOUNTY_RADAR_LIVE=1), scans the public make.fun
competitions list (no key required) and normalizes items into the
core's bounty shape. Entry fees and paid places are not in the list
payload, so live rows carry entry_fee=None and paid_places=1 until a
per-competition requirements lookup fills them — the ranking treats
unknown fee as 0 points lost only via the fee component, and the
reply must say the data is live-but-partial. Kept separate from core
so tests and the demo never touch the network.
"""

from __future__ import annotations

import json
import os
import urllib.request

API_URL = "https://make.fun/api/competitions?limit=100"


def live_enabled() -> bool:
    return os.getenv("BOUNTY_RADAR_LIVE", "").strip() == "1"


def fetch_live_bounties(timeout: float = 8.0) -> list:
    """One reliable tool call: a single GET, cursor-paginated, capped."""
    items, url = [], API_URL
    for _ in range(5):  # hard cap: never a slow chain
        req = urllib.request.Request(url, headers={"User-Agent": "bounty-radar/0.1"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            payload = json.load(resp)
        batch = payload.get("items") or payload.get("competitions") or []
        items.extend(batch)
        cursor = payload.get("next_cursor") or payload.get("cursor")
        if not cursor or not batch:
            break
        url = f"{API_URL}&cursor={cursor}"

    return [
        {
            "slug": it.get("slug", ""),
            "title": it.get("title", it.get("slug", "untitled")),
            "category": it.get("category", "other"),
            "reward_amount": float(it.get("rewardAmount") or it.get("reward_amount") or 0),
            "paid_places": int(it.get("paidPlaces") or 1),
            "submission_count": int(it.get("submissionCount") or it.get("submission_count") or 0),
            "entry_fee": it.get("entryFee"),
            "deadline": it.get("deadline", ""),
            "source": "make.fun-live",
        }
        for it in items
        if it.get("deadline")
    ]
