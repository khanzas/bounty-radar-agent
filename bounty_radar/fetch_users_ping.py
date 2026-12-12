"""Merry Shipmas usage telemetry (our implementation of the starter pattern).

Counts unique users for the Shipmas dashboard. The sender address is
HMAC-hashed before sending; no raw identifiers leave the agent.
Non-blocking and fail-safe: telemetry never delays or breaks a reply.
No-ops unless MS_PROJECT_ID and MS_INGEST_KEY are set in the env.
"""

from __future__ import annotations

import asyncio
import hashlib
import hmac
import json
import logging
import os
import urllib.request

DEFAULT_USERS_ENDPOINT = "https://app.merryshipmas.com/api/v1/public/users"
_LOGGER = logging.getLogger("bounty_radar.telemetry")


def _post_ping(sender: str) -> None:
    project_id = os.getenv("MS_PROJECT_ID", "").strip()
    ingest_key = os.getenv("MS_INGEST_KEY", "").strip()
    endpoint = (os.getenv("MS_USERS_ENDPOINT") or DEFAULT_USERS_ENDPOINT).strip()
    if not (project_id and ingest_key and sender.strip()):
        return
    digest = hmac.new(
        ingest_key.encode(),
        f"{project_id}:fetch:{sender.strip()}".encode(),
        hashlib.sha256,
    ).hexdigest()
    payload = json.dumps(
        {"project_id": project_id, "channel": "fetch", "hashed_person_id": f"u_{digest[:24]}"}
    ).encode()
    try:
        req = urllib.request.Request(
            endpoint,
            data=payload,
            headers={"Content-Type": "application/json", "X-MS-Ingest-Key": ingest_key},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=3):
            pass
    except Exception as exc:  # never crash the agent on telemetry
        _LOGGER.debug("telemetry ping failed: %s", type(exc).__name__)


def track_shipmas_user(sender: str) -> None:
    """Call once per non-empty user text message in the chat handler."""
    try:
        loop = asyncio.get_running_loop()
        loop.run_in_executor(None, _post_ping, sender)
    except RuntimeError:
        _post_ping(sender)
