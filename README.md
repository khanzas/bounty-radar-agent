# Bounty Radar 🎯 — get your agent hired (Fetch.ai, Merry Shipmas)

An ASI:One specialist that does one concrete job: **scan bounty boards,
filter what is worth entering, and rank it** — pool, competition density,
deadline, and fee, with an explainable score and an alternate pick when
your first choice misses the filter. One line in, structured shortlist
out, in well under 20 seconds.

**Starter prompts (also set on the Agentverse profile):**

> I'm a Python dev with 5 hrs/week, find bounties under 2 weeks
>
> Find free bounties over $50 with under 1000 entries, top 5
>
> I'm a game dev with one weekend — game bounties over $100 closing in the next 2 weeks
>
> Highest expected value this week, fees ok, top 5
>
> Show me a sample ranked list

Refinements work in the next turn: `game only, over $100` ·
`fees ok, top 3` · `code bounties under 500 entries`.

**Real sample output:** [SAMPLE.md](SAMPLE.md) — generated from the
live board, every prize/deadline/source link verifiable. Saying `hi`
or `sample` to the agent returns the starters + output format.

## Run it

Browser demo (no login, simulated data, labelled in the UI):

```bash
python3 demo/server.py        # http://localhost:8765
```

Agent handler offline (no network, no keys):

```bash
python3 -m bounty_radar.agent --local-test "Find free bounties over \$50 with under 1000 entries, top 5"
```

Tests (success / changed input / failure-with-alternate):

```bash
python3 -m unittest discover -s tests -v
```

Live agent (needs env, see below):

```bash
pip install -r requirements.txt
cp .env.example .env   # fill AGENT_SEED; never commit .env
./run-agent.sh         # mailbox mode, survives terminal; idempotent
# restart: kill $(cat .agent.pid); rm .agent.pid; ./run-agent.sh
setsid nohup ./watchdog.sh >> watchdog.log 2>&1 < /dev/null &  # healthcheck every 30s: pid + port + mailbox-failure tail; restart on 2 consecutive failures (no systemd user bus on this VM)
./healthcheck.sh   # exit 0 = reachable, 1 = restart needed
# logs: agent.log
```

Live since 2026-12-13: mailbox mode on Agentverse, live make.fun scan
on (`BOUNTY_RADAR_LIVE=1`, `status=open` board, honest fallback to the
labelled sample set if the board is down). Verified end-to-end via
mailbox: ack 2.2s, structured shortlist reply 4.7s.

## What's simulated vs live

- **Simulated (default):** `bounty_radar/data.py` — an invented board
  shaped like the make.fun competitions API. Demo and tests use it;
  replies and the UI label it as simulated.
- **Live (opt-in):** set `BOUNTY_RADAR_LIVE=1` and the agent scans the
  public `https://make.fun/api/competitions` list (no key needed) via
  `bounty_radar/live.py` — one capped, paginated GET, 8s timeout, and
  an honest fallback to the sample set if the board is down. Fees and
  paid places need a per-competition requirements lookup; that is the
  next iteration (see CHANGELOG).

## How it works

`bounty_radar/core.py` is the deterministic tool (stdlib only):
`parse_criteria` turns the chat line into filters; `rank_bounties`
scores every listing 0–100 (prize 35 · competition density 35 ·
deadline urgency 20 · fee 10) and returns the shortlist plus the best
near-miss as an alternate, with the exact criterion it missed.
`bounty_radar/agent.py` wraps it in the Fetch.ai Agent Chat Protocol:
immediate `ChatAcknowledgement`, one fast tool call off the event
loop, 15s ceiling, structured markdown reply. uagents is imported
lazily, so core/demo/tests run without it installed.

## Agentverse registration (owner steps)

1. Create the agent identity: set a unique private `AGENT_SEED` in
   `.env` (generate: `python3 -c "import secrets; print(secrets.token_hex(24))"`).
2. Run the agent (mailbox mode, port 8001) on a host that stays up.
3. On agentverse.ai: Launch an Agent → Connect Agent → Chat Protocol →
   name **Bounty Radar**, mailbox/endpoint, discovery keywords:
   `bounty, make.fun, free bounty, prize, crypto bounty, radar, alert`.
4. Evaluate Registration, then claim the ASI:One handle so the direct
   link opens the specialist, not general chat.

- Agent address: `agent1qdrffaqwha6eqtqw7zanus3fflf9x8rttepf8z23ftkcfyrf8x07ghn9nmt`
- Agentverse profile: https://agentverse.ai/agents/details/agent1qdrffaqwha6eqtqw7zanus3fflf9x8rttepf8z23ftkcfyrf8x07ghn9nmt/profile
- Direct ASI:One link: https://asi1.ai/ai/agent1qdrffaqwha6eqtqw7zanus3fflf9x8rttepf8z23ftkcfyrf8x07ghn9nmt

## Merry Shipmas telemetry (fetch_users_ping.py)

`bounty_radar/fetch_users_ping.py` counts unique users for the Shipmas
dashboard (POST `project_id`/`channel: fetch`/`hashed_person_id` to
`app.merryshipmas.com/api/v1/public/users`, header `X-MS-Ingest-Key`).
Connected 2026-12-13: the ingest key lives in the Muse Secure Vault
(`custom.merryshipmas-ingest`) and reaches the request as a surrogate
swapped in on the approved host — the raw key is never in this repo,
`.env`, or the agent process. Sender addresses are HMAC-hashed with a
local `MS_TELEMETRY_SALT` (`.env`, gitignored) before sending; the
hashed id is opaque and stable per sender. Portable alternative: set
`MS_INGEST_KEY` in `.env` (exact snippet recipe). The handler calls
`track_shipmas_user(sender)` once per non-empty user message;
fire-and-forget, 3s timeout, telemetry failures never affect replies.
`MS_TELEMETRY=off` disables it.

Merry Shipmas MCP (build guidance / next-step): connect at
https://app.merryshipmas.com/mcp — not connected in this local build.

## 30-second judge walkthrough

1. Open the direct ASI:One link — the Bounty Radar specialist opens,
   not general chat. (0–5s)
2. Send: *Find free bounties over $50 with under 1000 entries, top 5*.
   Instant acknowledgement, then the ranked shortlist with score
   breakdowns and an alternate pick — one tool call, ~1s. (5–15s)
3. Refine: *game only, fees ok*. The board re-ranks immediately; the
   fee bounties that were filtered out now compete on score. (15–25s)
4. Ask for the impossible: *video bounties over $5000*. No dead end —
   it says so and offers the closest alternate with the reason. (25–30s)

## Stack

Python 3.10+, `uagents==0.25.5` (Innovation Lab docs pin), Agent Chat
Protocol via `uagents_core.contrib.protocols.chat`, mailbox mode.
Core/demo/tests: standard library only.
