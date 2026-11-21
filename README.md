# Suspense Account Detector

Built by [VisionQuantech](https://visionquantech.com) — AI agents, apps & tools for small businesses.

Enter journal/ledger entries — detects entries parked in suspense (unmatched, unclassified, round-figure, aged over 90 days), ages them, quantifies total suspense exposure, and produces a clearance action list (match to account / write off with approval note — never auto-writes-off).

## Run

```bash
python3 app.py            # http://localhost:8000
PORT=9001 python3 app.py  # custom port
```

Stdlib only. No keys, no sign-in, nothing uploaded.

## Tests

```bash
python3 test_sim.py    # engine tests, no server
python3 test_live.py   # live-server HTTP tests
```

## Detection rules

- Flagged if: account name contains "suspense", OR status is unmatched / unclassified / suspense.
- Round-figure flag: amount >= Rs 10,000 and an exact multiple of Rs 1,000 — only for entries not already matched (a matched round payment such as rent is normal).
- Ageing buckets: 0–30, 31–60, 61–90, over 90 days from the as-of date; over 90 days = high priority.
- Total suspense exposure = sum of all flagged amounts.
- Clearance actions are a list only — this tool never writes anything off. A write-off needs a written approval note.
- All figures come from the user's own inputs.

## Design generations

Method: main-researcher-system — Divergence → Convergence → Validation, with the
10-framework Pattern Library (Scientific Method, Design Thinking, TRIZ, First
Principles, Stage-Gate, Lean Startup, Biomimicry, Open Innovation, Osborn-Parnes
CPS, Heilmeier's Catechism). Dual-track evaluation: Sourced track (write code, run
tests, score objectively) for anything testable; Moonshot track (Heilmeier gate)
where no benchmark exists. No gut-feel architecture picks.

- **Generation 1 (divergence):** three candidate architectures — (A) server-rendered
  app + SQLite store, (B) static single page + localStorage, (C) pure CLI script.
  TRIZ contradiction: rich interactivity vs ₹0 hosting with zero backend. First
  Principles: the app is deterministic maths over user inputs — no server state is
  fundamentally required.
- **Generation 2 (convergence):** hybrid of (B)+(C), matching the existing U-STACK
  reference apps — stdlib-only Python HTTP server + pure-logic engine module +
  fully standalone client-side JS (same maths in both), localStorage + JSON file
  persistence. Stage-Gate pass: ₹0, no dependencies, deployable as a static Cloudflare
  Pages site, testable without a server.
- **Generation 3 (validation):** hardened variant — security headers (nosniff,
  SAMEORIGIN, CSP), strict input validation, all user-rendered output escaped,
  body-size cap, no secrets, no external CDN. Sourced-track validation: sim tests
  (real maths) + live-server HTTP tests, both run and passing; production-readiness
  audit applied (safe-coding-practices, code-review by hand, production-readiness
  gate: P0 = 0). Heilmeier gate: what it does, how it is done today (spreadsheets/
  manual), what is new (instant flags + exports), who cares (small-business owners),
  risks (wrong inputs → wrong outputs; mitigated by showing inputs back), cost ₹0.

### App-specific generations
- **Gen 1:** keyword match on account name ("suspense") only.
- **Gen 2:** + status-based detection (unmatched/unclassified) and ageing buckets.
- **Gen 3 (chosen):** Gen 2 + round-figure flag + total exposure quantification + prioritised clearance action list. Write-off is deliberately NOT automated (approval-note gate). Validated by sim tests (exposure 92500, over-90 amount 32500, 90-vs-91-day boundary).