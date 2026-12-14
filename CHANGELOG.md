# Changelog — visible iteration (Shipmas progress points)

## 2026-12-14 — v2, answering tester feedback (@alen, @danvers)
- @alen: "only starter is 'Tell me what you were created to do', no
  sample ranked list to verify prizes/deadlines/links." Fixed: five
  concrete starter prompts on the Agentverse profile + README, a
  greeting/sample reply with starters and output format, and
  SAMPLE.md generated from the real live board with source links and
  deadlines on every row (also added to every shortlist reply).
- Deadline-window parsing: "Python dev, 5 hrs/week, under 2 weeks"
  now means code bounties closing within 14 days, not a 2-entry cap.
- @danvers: "it not working" (agent process alive, mailbox dead).
  Fixed: healthcheck.sh (pid + port + mailbox-failure log tail) and
  watchdog restart after 2 consecutive failures, not just on death.
- Tests 19/19 (6 new v2 tests).

## 2026-12-13 — Shipmas telemetry connected
- Ingest key stored in Secure Vault (`custom.merryshipmas-ingest`);
  agent sends the users ping with a vault surrogate header swapped in
  on the approved host — raw key never on disk or in process.
- Sender HMAC-hashed with local salt; opaque stable `u_…` id,
  fire-and-forget, never blocks replies. Mock-verified locally
  (no fake user ping sent). Outside-user counting is now armed.

## 2026-12-13 — go-live on Agentverse + ASI:One
- Agent claimed into owner Agentverse account (identity challenge +
  registration), handle `bounty-radar`, mailbox mode, manifest
  published, Almanac API registration active.
- Live scan fixed and on: `status=open` board (161 open bounties),
  curl transport (proxies truncate urllib chunked reads), unknown
  entry fee labelled unverified, never claimed free.
- Go-live bugs fixed: .env now loaded; aiohttp sessions trust proxy
  env so mailbox TLS works behind an egress proxy.
- Verified via mailbox end-to-end: ack 2.2s, reply 4.7s with live
  ranked shortlist. Tests 13/13.
- Public link saved to Merry Shipmas project. Next: outside-user
  ping, telemetry ingest keys, feedback gate, video demo.

## 2026-12-12 — v0.1.0, sprint day 1
- Deterministic core: criteria parsing from a one-line prompt, 0-100
  explainable ranking (prize/density/urgency/fee), alternate pick with
  the missed criterion named.
- Simulated board shaped like the make.fun competitions API; live
  adapter stubbed behind BOUNTY_RADAR_LIVE=1 with honest fallback.
- Browser demo (stdlib server, editable criteria, ranked cards).
- ASI:One agent adapter: ChatAck-first Agent Chat Protocol handler,
  offline-testable, uagents imported lazily.
- 9 offline tests green (success / changed input / failure-alternate).
- Next: live fee+places lookup per competition, Agentverse
  registration, watch mode (alert on new matches), real-user outreach.
