# Twiggy Genie progress

Local development snapshot, 2026-12-22. Synthetic data only. No public deployment or official result.

| Area | Verified locally | Remaining |
|---|---|---|
| M1 | SQLite persistence, signup/login/logout, fresh JWT profiles, double seeding of 3 restaurants and 10 dishes, fresh Alembic upgrade and schema check | PostgreSQL runtime, official field mapping |
| M2 and M5 | Cart and fee totals, diet, allergy and availability checks, swap rollback, order ownership, version and price changes, expiry, high value, retry and simultaneous placement | Comprehensive official adversarial tests, free-text constraint coverage |
| M3 | Official Python SDK discovery and eight required calls over Streamable HTTP, live loopback evaluations | Inspector, public HTTPS, stronger per-tool output schemas |
| M4 | Authenticated LangGraph direct actions through MCP, stored sessions, explicit review and confirmation, no-key path | GEMINI_API_KEY absent. Native provider selection and live multi-turn reasoning unverified |
| G1 and G3 | Authenticated SSE chat actions, desktop placement, simulated tracking transition and overdue stage recovery | Robust reconnect under network failures |
| G2 | Delivered-item frequency with eligibility recheck | Rich cuisine, spice, price and weekend summaries |
| M6 | 30/30 synthetic MCP cases on loopback. See evals/results/synthetic.md and CSV | Official cases unavailable. No official score, model usage, safety rates or latency estimates for model turns |
| Delivery | Vite production build and docker compose config --quiet passed. CI definition authored | Docker engine unavailable. No hosted database, public repository, deployed URLs or CI run |

## Latest local checks

- python -m pytest -q passed 12 tests using temporary SQLite.
- npx playwright test --workers=1 passed 2 Chromium tests in 22.1 seconds. Desktop covered checkout and live acceptance. Mobile covered a ₹140 cart with a ₹130 ceiling.
- python scripts/run_evals.py passed all 30 synthetic cases. Mean 271.5 ms, P50 266 ms, P95 403 ms, mean 2.90 MCP calls. Plain synthetic tool evaluation without model calls.
- python -m alembic check detected no pending operations. Fresh development seed succeeded.
- npm run build passed. docs/review.png was captured from the local UI.

## Defects found during verification

- A checkout passed while a tracking request returned 404. Added the authenticated route and made the browser wait for a real lifecycle change.
- A backdated test changed the order start without moving the initial status timestamp. Adjusted both to test recovery consistently.
- A second ASGI startup reused the SDK session manager and failed. Recreate the manager per lifespan. Both chat and protocol tests now run in one suite.
- Mobile testing failed while looking for Order limit. The cart omitted the form. Added it and verified that a reduced limit blocks review.

## Resume

Read README.md for commands. Keep local .env and database files untracked. Configure a Gemini key for a real model evaluation, then verify PostgreSQL concurrency and production host controls. Import official data into an isolated database after mapping labels. Keep official reports separate from evals/results/synthetic.*. Bonus voice and group ordering deferred.

