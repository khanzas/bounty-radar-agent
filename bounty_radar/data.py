"""Sample bounty dataset — SIMULATED, for demo/tests only.

Shape mirrors the make.fun competitions API items (slug, title,
reward_amount, deadline, submission_count) plus the fields the radar
needs (paid_places, entry_fee, category). Deadlines are offsets from
load time so the demo always shows a realistic board. Titles are
invented; any resemblance to a live board is the point of the shape,
not the data.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

# slug, title, category, pool USD, paid places, entries, fee USD, hours to deadline
_ROWS = [
    ("best-roguelike-deckbuilder-01", "Make the best roguelike deckbuilder game", "game", 100, 50, 125, 0.25, 30),
    ("best-space-exploration-01", "Best space exploration game", "game", 175, 50, 4200, 0, 96),
    ("tiny-spreadsheet-01", "Tiny spreadsheet engine in 8 KB", "code", 150, 50, 3100, 0, 240),
    ("desk-spec-rego-01", "Rego in JavaScript — desk round", "code", 250, 50, 38, 0, 150),
    ("token-radar-01", "Token Radar: rank protocols by implied value", "trading", 1325, 10, 640, 0, 60),
    ("btc-ledger-01", "BTC Ledger: trade 14 assets, keep the most", "trading", 50, 10, 210, 0, 18),
    ("news-image-daily-01", "Daily news image, judged head-to-head", "image", 60, 25, 9800, 0, 9),
    ("gta-cover-art-01", "Cover art for a city game", "image", 200, 50, 11798, 0, 200),
    ("best-soccer-game-01", "Make the best soccer game", "game", 100, 50, 18713, 0, 44),
    ("tiny-checkers-01", "Tiny checkers engine, Elo ladder", "code", 250, 10, 20352, 0, 400),
    ("pinball-physics-01", "Pinball with real physics", "game", 175, 25, 12, 1.00, 70),
    ("farming-sim-01", "Cozy farming sim in the browser", "game", 100, 25, 4, 1.00, 120),
    ("one-line-review-01", "One-line review that sells the product", "writing", 10.35, 5, 300, 1.00, 26),
    ("undervisited-radar-01", "Undervisited Radar: rank the next breakout", "code", 500, 15, 11069, 0, 8),
    ("flight-game-01", "Best flight game, keyboard only", "game", 80, 50, 8877, 0, -5),
    ("word-game-01", "Build a word game people want to replay", "game", 100, 10, 11993, 0, 130),
]


def sample_bounties(now: datetime | None = None) -> list:
    now = now or datetime.now(timezone.utc)
    return [
        {
            "slug": slug,
            "title": title,
            "category": category,
            "reward_amount": pool,
            "paid_places": places,
            "submission_count": entries,
            "entry_fee": fee,
            "deadline": (now + timedelta(hours=hours)).isoformat(),
            "source": "simulated",
        }
        for slug, title, category, pool, places, entries, fee, hours in _ROWS
    ]
