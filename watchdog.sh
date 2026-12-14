#!/usr/bin/env bash
# Watchdog: keep Bounty Radar actually reachable, not just running.
# Every 30s run healthcheck.sh (pid + port + mailbox-failure tail).
# Restart after 2 consecutive failures (~60s) so a transient proxy
# blip does not bounce a healthy agent; a dead process restarts at once.
# Run detached:
#   setsid nohup ./watchdog.sh >> watchdog.log 2>&1 < /dev/null &
set -u
cd "$(dirname "$0")"
echo $$ > .watchdog.pid
fails=0
while true; do
  if ./healthcheck.sh; then
    fails=0
  else
    fails=$((fails + 1))
    pid_alive=0
    [[ -f .agent.pid ]] && kill -0 "$(cat .agent.pid)" 2>/dev/null && pid_alive=1
    if [[ "$pid_alive" -eq 0 || "$fails" -ge 2 ]]; then
      echo "$(date -u +%FT%TZ) unhealthy (fails=$fails pid_alive=$pid_alive), restarting" >> watchdog.log
      if [[ "$pid_alive" -eq 1 ]]; then
        kill "$(cat .agent.pid)" 2>/dev/null || true
        sleep 2
        kill -9 "$(cat .agent.pid)" 2>/dev/null || true
      fi
      rm -f .agent.pid
      ./run-agent.sh >> watchdog.log 2>&1 || true
      fails=0
      sleep 20  # let registration/manifest land before next check
    fi
  fi
  sleep 30
done
