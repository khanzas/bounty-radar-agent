"""Live board adapter — OFF by default.

When enabled (BOUNTY_RADAR_LIVE=1), scans the public make.fun
competitions list (no key required) and normalizes items into the
core's bounty shape. `status=open` returns currently-open bounties
newest-first, so one page covers the live board; without it the list
is oldest-first and mostly closed. Entry fees and paid places are
not in the list payload, so live rows carry entry_fee=None (unknown,
never treated as free) until a per-competition requirements lookup
fills them. Kept separate from core so tests/demo never touch network.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import urllib.request

API_URL = "https://make.fun/api/competitions?limit=100&status=open"


def live_enabled() -> bool:
    return os.getenv("BOUNTY_RADAR_LIVE", "").strip() == "1"


def _get_json(url: str, timeout: float) -> dict:
    """GET JSON. Prefer curl: some proxies truncate urllib's chunked
    reads of this API (IncompleteRead), while curl reads it cleanly."""
    if shutil.which("curl"):
        out = subprocess.run(
            ["curl", "-fsSL", "-m", str(max(1, int(timeout))),
             "-H", "User-Agent: bounty-radar/0.1", url],
            capture_output=True, text=True, timeout=timeout + 5,
        )
        if out.returncode != 0:
            raise RuntimeError(f"curl exit {out.returncode}")
        return json.loads(out.stdout)
    req = urllib.request.Request(url, headers={"User-Agent": "bounty-radar/0.1"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.load(resp)


def fetch_live_bounties(timeout: float = 8.0) -> list:
    """One reliable tool call: a single GET of the open board, capped."""
    items, url = [], API_URL
    for _ in range(3):  # hard cap: never a slow chain
        payload = _get_json(url, timeout)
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
