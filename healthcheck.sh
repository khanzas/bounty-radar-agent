#!/usr/bin/env bash
# Bounty Radar health check. Exit 0 = healthy, 1 = restart needed.
# Healthy means ALL of: pid alive, local HTTP port answering, and no
# mailbox-connection failure in the log tail after the last successful
# registration/manifest line (the "it not working" failure mode: process
# alive, mailbox dead, nobody home).
set -u
cd "$(dirname "$0")"
PORT="${AGENT_PORT:-8001}"

[[ -f .agent.pid ]] || exit 1
PID="$(cat .agent.pid)"
kill -0 "$PID" 2>/dev/null || exit 1

# Port answering at all (404 on / is fine — server is up).
curl -s -o /dev/null -m 3 "http://127.0.0.1:${PORT}/" || exit 1

if [[ -f agent.log ]]; then
  TAIL="$(tail -n 40 agent.log)"
  LAST_FAIL="$(printf '%s\n' "$TAIL" | grep -n "Failed to connect to mailbox" | tail -1 | cut -d: -f1)"
  LAST_OK="$(printf '%s\n' "$TAIL" | grep -nE "Registration on Almanac API successful|Manifest published successfully" | tail -1 | cut -d: -f1)"
  if [[ -n "${LAST_FAIL:-}" && "${LAST_FAIL}" -gt "${LAST_OK:-0}" ]]; then
    exit 1
  fi
fi
exit 0
