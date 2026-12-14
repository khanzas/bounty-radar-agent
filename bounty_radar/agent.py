"""ASI:One specialist adapter: Bounty Radar on Fetch.ai uAgents.

Pattern follows the Merry Shipmas fetch-agent starter: immediate
ChatAcknowledgement, then one fast deterministic tool call, then a
structured reply — all well under the 20s judge bar. The query
handler (`handle_query`) is pure and offline-testable; uagents is
imported lazily inside create_agent() so core/tests/demo run without
it installed. No real credentials anywhere: seed/keys come from env.
"""

from __future__ import annotations

import argparse
import asyncio
import logging
import os
import time
from datetime import datetime, timezone
from uuid import uuid4

from .core import STARTER_PROMPTS, format_reply, greeting_reply, parse_criteria, rank_bounties
from .data import sample_bounties
from .live import fetch_live_bounties, live_enabled

LOGGER = logging.getLogger("bounty_radar.agent")
EXAMPLE_PROMPT = STARTER_PROMPTS[1]

_GREETINGS = (
    "hi", "hello", "hey", "help", "start", "sample", "example",
    "what can you do", "what do you do", "tell me what you were created to do",
    "who are you", "show me a sample",
)


def _is_greeting(text: str) -> bool:
    t = (text or "").strip().lower().rstrip("!.?")
    return t in _GREETINGS or t.startswith(("show me a sample", "what can you do"))


def handle_query(user_text: str) -> str:
    """One-line prompt -> ranked shortlist + alternate. Offline-safe."""
    started = time.perf_counter()
    if _is_greeting(user_text):
        latency_ms = int((time.perf_counter() - started) * 1000)
        return greeting_reply() + f"\n`status: completed | latency: {latency_ms} ms`"
    criteria = parse_criteria(user_text)
    simulated = not live_enabled()
    if simulated:
        bounties = sample_bounties()
    else:
        try:
            bounties = fetch_live_bounties()
        except Exception as exc:  # live board down -> honest fallback
            LOGGER.warning("live scan failed (%s); using sample set", type(exc).__name__)
            bounties, simulated = sample_bounties(), True
    result = rank_bounties(bounties, criteria)
    reply = format_reply(result, simulated=simulated)
    latency_ms = int((time.perf_counter() - started) * 1000)
    return reply + f"\n`status: completed | latency: {latency_ms} ms`"


def create_agent():
    """Build the uAgents Agent with the Agent Chat Protocol handler."""
    from uagents import Agent, Context, Protocol
    from uagents_core.contrib.protocols.chat import (
        ChatAcknowledgement,
        ChatMessage,
        TextContent,
        chat_protocol_spec,
    )

    from .fetch_users_ping import track_shipmas_user

    seed = os.getenv("AGENT_SEED", "").strip()
    if not seed:
        raise ValueError(
            "Set AGENT_SEED in .env (unique, private). Generate: "
            'python3 -c "import secrets; print(secrets.token_hex(24))"'
        )
    agent = Agent(
        name=os.getenv("AGENT_NAME", "bounty-radar"),
        seed=seed,
        port=int(os.getenv("AGENT_PORT", "8001")),
        mailbox=os.getenv("AGENT_MAILBOX", "true").lower() == "true",
        publish_agent_details=True,
    )
    chat = Protocol(spec=chat_protocol_spec)

    @chat.on_message(ChatMessage)
    async def on_chat(ctx: Context, sender: str, msg: ChatMessage):
        # 1. Acknowledge immediately — ASI:One sees the agent is alive.
        await ctx.send(
            sender,
            ChatAcknowledgement(
                timestamp=datetime.now(timezone.utc), acknowledged_msg_id=msg.msg_id
            ),
        )
        text = "\n".join(
            item.text.strip()
            for item in msg.content
            if getattr(item, "type", "") == "text" and getattr(item, "text", "").strip()
        ).strip()
        if not text:
            return
        track_shipmas_user(sender)
        # 2. One fast tool call, off the event loop, hard 15s ceiling.
        try:
            reply = await asyncio.wait_for(asyncio.to_thread(handle_query, text), timeout=15)
        except asyncio.TimeoutError:
            reply = (
                "### Bounty Radar\n\nThe board scan ran long, so I stopped early "
                "instead of hanging. Try again, or narrow the filter "
                "(e.g. 'free game bounties over $50')."
            )
        await ctx.send(
            sender,
            ChatMessage(
                timestamp=datetime.now(timezone.utc),
                msg_id=uuid4(),
                content=[TextContent(type="text", text=reply)],
            ),
        )

    @chat.on_message(ChatAcknowledgement)
    async def on_ack(ctx: Context, sender: str, msg: ChatAcknowledgement):
        ctx.logger.debug("ack for %s", msg.acknowledged_msg_id)

    agent.include(chat, publish_manifest=True)
    return agent


def _load_env_file() -> None:
    """Load .env if python-dotenv is installed (README's cp .env step).

    Without this, AGENT_SEED / BOUNTY_RADAR_LIVE / MS_* set in .env are
    silently ignored and create_agent() fails on an empty seed.
    """
    try:
        from dotenv import load_dotenv
    except ImportError:
        return
    load_dotenv()


def _trust_proxy_env() -> None:
    """Behind an egress proxy, aiohttp must read HTTPS_PROXY (trust_env)
    or mailbox TLS fails with WRONG_VERSION_NUMBER. No-op without proxy."""
    if not (os.getenv("HTTPS_PROXY") or os.getenv("https_proxy")):
        return
    try:
        import aiohttp
    except ImportError:
        return
    orig = aiohttp.ClientSession

    class _Session(orig):
        def __init__(self, *args, **kwargs):
            kwargs.setdefault("trust_env", True)
            super().__init__(*args, **kwargs)

    aiohttp.ClientSession = _Session


def main() -> None:
    _load_env_file()
    _trust_proxy_env()
    parser = argparse.ArgumentParser(description="Bounty Radar ASI:One agent")
    parser.add_argument("--local-test", metavar="PROMPT",
                        help="run one query offline and print the reply")
    args = parser.parse_args()
    if args.local_test is not None:
        print(handle_query(args.local_test))
        return
    agent = create_agent()
    print(f"Starting {agent.name}")
    print(f"Agentverse address: {agent.address}")
    print(f"Profile: https://agentverse.ai/agents/details/{agent.address}/profile")
    agent.run()


if __name__ == "__main__":
    main()
