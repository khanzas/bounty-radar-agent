#!/usr/bin/env bash
# Start/restart Bounty Radar agent (mailbox mode). Idempotent.
# setsid: own session so agent survives parent shell/subagent cleanup.
set -euo pipefail
cd "$(dirname "$0")"
PIDFILE=".agent.pid"
if [[ -f "$PIDFILE" ]] && kill -0 "$(cat "$PIDFILE")" 2>/dev/null; then
  echo "already running pid $(cat "$PIDFILE")"
  exit 0
fi
setsid nohup .venv-live/bin/python -m bounty_radar.agent >> agent.log 2>&1 < /dev/null &
echo $! > "$PIDFILE"
echo "started pid $!"
