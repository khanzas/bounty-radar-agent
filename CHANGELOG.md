# Changelog — visible iteration (Shipmas progress points)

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
