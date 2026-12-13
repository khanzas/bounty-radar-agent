"""Merry Shipmas usage telemetry: count unique outside users.

Implements the Shipmas Fetch.ai snippet semantics:
POST {project_id, channel: "fetch", hashed_person_id: "u_<24 hex>"}
to https://app.merryshipmas.com/api/v1/public/users with header
X-MS-Ingest-Key. The sender address is HMAC-hashed before sending;
no raw identifiers leave the agent. hashed_person_id is an opaque
stable id — the server validates the ingest header, not the digest
recipe — so the digest key can be a local salt instead of the
ingest key itself.

Two credential paths, first match wins:
1. MS_INGEST_KEY in env (portable deploy, exact snippet recipe:
   digest keyed by the ingest key).
2. Muse Secure Vault surrogate (custom.merryshipmas-ingest):
   authd/Sentinel swaps the real key into the header on the way
   out; the raw key never exists in this process or on disk.
   Digest keyed by MS_TELEMETRY_SALT (local secret in .env).

Non-blocking and fail-safe: telemetry never delays or breaks a
reply, 3s timeout, errors swallowed. No-ops unless a path is
configured. Set MS_TELEMETRY=off to disable entirely.
"""

from __future__ import annotations

import asyncio
import hashlib
import hmac
import json
import logging
import os
import sys
import urllib.request

DEFAULT_USERS_ENDPOINT = "https://app.merryshipmas.com/api/v1/public/users"
DEFAULT_PROJECT_ID = "bounty-radar"
VAULT_CREDENTIAL = "custom.merryshipmas-ingest"
VAULT_HOST = "app.merryshipmas.com"
_DYNAMIC_CREDENTIALS_DIR = "/opt/muse/skills/custom-connector-setup/bin"
_LOGGER = logging.getLogger("bounty_radar.telemetry")


def _hashed_person_id(digest_key: str, project_id: str, sender: str) -> str:
    digest = hmac.new(
        digest_key.encode("utf-8"),
        f"{project_id}:fetch:{sender.strip()}".encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    return f"u_{digest[:24]}"


def _build_request(sender: str) -> urllib.request.Request | None:
    """Build the telemetry POST, or None when telemetry is unconfigured."""
    if os.getenv("MS_TELEMETRY", "").strip().lower() == "off":
        return None
    sender = (sender or "").strip()
    if not sender:
        return None
    project_id = os.getenv("MS_PROJECT_ID", "").strip() or DEFAULT_PROJECT_ID
    endpoint = (os.getenv("MS_USERS_ENDPOINT") or DEFAULT_USERS_ENDPOINT).strip()
    ingest_key = os.getenv("MS_INGEST_KEY", "").strip()
    salt = os.getenv("MS_TELEMETRY_SALT", "").strip()

    if ingest_key:
        digest_key = ingest_key
    elif salt:
        digest_key = salt
    else:
        return None

    payload = json.dumps(
        {
            "project_id": project_id,
            "channel": "fetch",
            "hashed_person_id": _hashed_person_id(digest_key, project_id, sender),
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        endpoint,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    if ingest_key:
        req.add_unredirected_header("X-MS-Ingest-Key", ingest_key)
    else:
        # Vault path: header carries a surrogate; Sentinel swaps in
        # the real key only on this approved host. Import lazily so
        # portable deploys without Muse still run.
        if _DYNAMIC_CREDENTIALS_DIR not in sys.path:
            sys.path.insert(0, _DYNAMIC_CREDENTIALS_DIR)
        from dynamic_credentials import add_surrogate_to_request

        add_surrogate_to_request(req, VAULT_CREDENTIAL, allowed_hosts=[VAULT_HOST])
    return req


def _post_ping(sender: str) -> None:
    try:
        req = _build_request(sender)
        if req is None:
            return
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
