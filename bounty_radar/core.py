"""Bounty Radar core: deterministic filtering + ranking of bounty listings.

Stdlib only. No network, no keys. The same code powers the browser demo,
the ASI:One agent adapter, and the offline tests.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone

CATEGORIES = ("game", "code", "image", "video", "trading", "writing", "other")

# Concrete first messages (v2, answering tester feedback that the ASI:One
# page only offered "Tell me what you were created to do"). These are also
# set as Agentverse starter_prompts and listed in the README.
STARTER_PROMPTS = (
    "I'm a Python dev with 5 hrs/week, find bounties under 2 weeks",
    "Find free bounties over $50 with under 1000 entries, top 5",
    "I'm a game dev with one weekend — game bounties over $100 closing in the next 2 weeks",
    "Highest expected value this week, fees ok, top 5",
    "Show me a sample ranked list",
)


@dataclass
class Criteria:
    min_prize: float = 10.0        # USD pool floor
    free_only: bool = True         # entry fee must be zero
    category: str | None = None    # one of CATEGORIES, or None for any
    max_submissions: int | None = None  # competition ceiling
    max_days: float | None = None  # deadline must fall within this many days
    limit: int = 5                 # shortlist size


@dataclass
class ScoredBounty:
    bounty: dict
    score: float
    breakdown: dict = field(default_factory=dict)
    failed: list = field(default_factory=list)  # criteria this bounty misses


def parse_criteria(text: str) -> Criteria:
    """Turn a one-line chat prompt into Criteria.

    Examples:
      "find free bounties over $50"            -> min_prize=50, free_only
      "game bounties under 200 entries"        -> category=game, max_submissions=200
      "any bounty, fees ok, at least $100"     -> free_only=False, min_prize=100
    """
    t = (text or "").lower()
    c = Criteria()

    m = re.search(r"\$\s?(\d+(?:\.\d+)?)", t)
    if m:
        c.min_prize = float(m.group(1))

    if re.search(r"\b(fees? ok|paid ok|any fee|include paid)\b", t):
        c.free_only = False
    elif "free" in t:
        c.free_only = True

    for cat in CATEGORIES:
        if re.search(rf"\b{cat}s?\b", t):
            c.category = cat
            break
    if c.category is None and re.search(
        r"\b(python|javascript|typescript|rust|golang|developer|dev|programming|coding)\b", t
    ):
        c.category = "code"

    # "under 2 weeks" is a deadline window, not an entry cap.
    m = re.search(r"(?:under|within|next|closing in(?: the next)?)\s+(\d+(?:\.\d+)?)\s*(weeks?|days?)", t)
    if m:
        c.max_days = float(m.group(1)) * (7.0 if m.group(2).startswith("week") else 1.0)

    m = re.search(
        r"(?:under|below|max|less than)\s+(\d+)\s*(?:entries|submissions|entrants)?"
        r"(?!\s*(?:weeks?|days?|hours?|hrs?)\b)",
        t,
    )
    if m:
        c.max_submissions = int(m.group(1))

    m = re.search(r"\btop\s+(\d+)\b", t)
    if m:
        c.limit = max(1, min(10, int(m.group(1))))

    return c


def _hours_left(bounty: dict, now: datetime) -> float:
    deadline = bounty["deadline"]
    if isinstance(deadline, str):
        deadline = datetime.fromisoformat(deadline.replace("Z", "+00:00"))
    return (deadline - now).total_seconds() / 3600.0


def score_bounty(bounty: dict, now: datetime) -> tuple[float, dict]:
    """Score 0-100 with an explainable breakdown.

    Components (max points): prize pool 35, competition density 35,
    deadline urgency 20, fee 10. Deterministic for a given `now`.
    """
    prize = float(bounty.get("reward_amount", 0))
    subs = int(bounty.get("submission_count", 0))
    places = max(1, int(bounty.get("paid_places", 1)))
    fee = float(bounty.get("entry_fee") or 0)
    hours = _hours_left(bounty, now)

    # Prize: log scale, $10 -> ~12, $100 -> ~23, $1000 -> 35 (cap).
    prize_pts = min(35.0, 35.0 * math.log10(max(prize, 1.0)) / 3.0)

    # Density: expected value per entrant vs paid places. Fewer rivals per
    # paid place is better; a fresh board (0 subs) is best.
    rivals_per_place = subs / places
    density_pts = 35.0 / (1.0 + rivals_per_place / 25.0)

    # Urgency: sweet spot 12h-7d left. Too late = rushed, too far = stale.
    if hours <= 0:
        urgency_pts = 0.0
    elif hours < 6:
        urgency_pts = 6.0
    elif hours < 12:
        urgency_pts = 14.0
    elif hours <= 24 * 7:
        urgency_pts = 20.0
    elif hours <= 24 * 14:
        urgency_pts = 14.0
    else:
        urgency_pts = 8.0

    # entry_fee=None means the live board did not publish it: unknown is
    # not free, so it earns neutral points, never the full free bonus.
    if bounty.get("entry_fee") is None:
        fee_pts = 5.0
    else:
        fee_pts = 10.0 if fee == 0 else max(0.0, 10.0 - fee * 4.0)

    breakdown = {
        "prize": round(prize_pts, 1),
        "density": round(density_pts, 1),
        "urgency": round(urgency_pts, 1),
        "fee": round(fee_pts, 1),
        "hours_left": round(hours, 1),
        "rivals_per_paid_place": round(rivals_per_place, 1),
    }
    return round(prize_pts + density_pts + urgency_pts + fee_pts, 1), breakdown


def _failures(bounty: dict, c: Criteria, now: datetime) -> list:
    failed = []
    if _hours_left(bounty, now) <= 0:
        failed.append("already closed")
    if float(bounty.get("reward_amount", 0)) < c.min_prize:
        failed.append(f"pool under ${c.min_prize:g}")
    if c.free_only and float(bounty.get("entry_fee") or 0) > 0:
        failed.append(f"entry fee ${float(bounty['entry_fee']):g}")
    if c.category and bounty.get("category") != c.category:
        failed.append(f"category is {bounty.get('category')}, not {c.category}")
    if c.max_submissions is not None and int(bounty.get("submission_count", 0)) > c.max_submissions:
        failed.append(f"{bounty['submission_count']} entries over your {c.max_submissions} cap")
    if c.max_days is not None and _hours_left(bounty, now) > c.max_days * 24:
        failed.append(f"closes in over {c.max_days:g} days")
    return failed


def rank_bounties(bounties: list, criteria: Criteria, now: datetime | None = None) -> dict:
    """Filter + rank. Always returns a shortlist (possibly empty) and,
    when the top pick is missing or weak, one alternate with the reason
    it missed — so the user still gets an actionable answer."""
    now = now or datetime.now(timezone.utc)
    scored = []
    for b in bounties:
        score, breakdown = score_bounty(b, now)
        scored.append(ScoredBounty(b, score, breakdown, _failures(b, criteria, now)))

    matches = sorted((s for s in scored if not s.failed), key=lambda s: -s.score)
    misses = sorted((s for s in scored if s.failed), key=lambda s: -s.score)

    alternate = None
    if misses and (not matches or len(matches) < criteria.limit):
        # Best near-miss: prefer one that fails a single, fixable criterion.
        one_miss = [s for s in misses if len(s.failed) == 1 and "already closed" not in s.failed]
        alternate = (one_miss or misses)[0]

    return {
        "criteria": criteria,
        "matches": matches[: criteria.limit],
        "total_matches": len(matches),
        "alternate": alternate,
        "scanned": len(bounties),
    }


def _fmt_deadline(hours: float) -> str:
    if hours < 24:
        return f"{hours:.0f}h left"
    return f"{hours / 24:.1f}d left"


def format_reply(result: dict, *, simulated: bool) -> str:
    """Structured markdown reply for ASI:One chat (scannable in 1 turn)."""
    c: Criteria = result["criteria"]
    lines = ["### Bounty Radar shortlist", ""]
    crit = [f"pool ≥ ${c.min_prize:g}"]
    if c.free_only:
        crit.append("free entry")
    if c.category:
        crit.append(c.category)
    if c.max_submissions:
        crit.append(f"≤ {c.max_submissions} entries")
    if c.max_days:
        crit.append(f"closes ≤ {c.max_days:g}d")
    lines.append(f"Scanned {result['scanned']} bounties · filter: {', '.join(crit)}")
    lines.append("")

    if result["matches"]:
        for i, s in enumerate(result["matches"], 1):
            b, bd = s.bounty, s.breakdown
            if b.get("entry_fee") is None:
                fee = "fee unverified (board does not publish it — check before entering)"
            elif not b.get("entry_fee"):
                fee = "free"
            else:
                fee = f"${b['entry_fee']:g} fee"
            lines.append(
                f"{i}. **{b['title']}** — ${b['reward_amount']:g} pool, "
                f"{b['paid_places']} paid places, {b['submission_count']} entries, "
                f"{fee}, {_fmt_deadline(bd['hours_left'])}"
            )
            lines.append(
                f"   score {s.score}/100 (prize {bd['prize']} · density {bd['density']} · "
                f"urgency {bd['urgency']} · fee {bd['fee']})"
            )
            if b.get("slug"):
                deadline = str(b.get("deadline", ""))[:10]
                lines.append(
                    f"   source: https://make.fun/bounty/{b['slug']}"
                    + (f" · deadline {deadline}" if deadline else "")
                )
    else:
        lines.append("No bounty matches every filter right now.")

    alt = result["alternate"]
    if alt is not None:
        b = alt.bounty
        lines += [
            "",
            f"**Alternate pick:** {b['title']} — ${b['reward_amount']:g} pool, "
            f"{b['submission_count']} entries, score {alt.score}/100. "
            f"It misses your filter: {'; '.join(alt.failed)}. "
            "Say the word and I'll include it.",
        ]

    lines += ["", "Reply with a tweak (e.g. 'game only, over $50') and I'll re-rank instantly."]
    if simulated:
        lines.append("`data: simulated sample set — live board scan not enabled in this build`")
    return "\n".join(lines)


def greeting_reply() -> str:
    """First-contact reply: what to type + the exact output shape.

    Answering v1 tester feedback: no usable starter and no sample
    ranked list to verify prizes/deadlines/source links against.
    """
    starters = "\n".join(f"- {p}" for p in STARTER_PROMPTS)
    return (
        "### Bounty Radar 🎯\n\n"
        "I scan the live make.fun board and rank open bounties by prize, "
        "competition density, deadline and fee — explainable score, "
        "alternate pick, source link on every row.\n\n"
        "**Try one of these:**\n"
        f"{starters}\n\n"
        "**Sample output format** (live numbers come from your query):\n"
        "1. **Make the best fishing game** — $100 pool, 50 paid places, "
        "12345 entries, fee unverified, 1.2d left\n"
        "   score 61.4/100 (prize 23.3 · density 8.1 · urgency 20.0 · fee 5.0)\n"
        "   source: https://make.fun/bounty/best-fishing-game-20261213-1200 · deadline 2026-12-14\n\n"
        "Full real sample: https://github.com/khanzas/bounty-radar-agent/blob/main/SAMPLE.md"
    )
