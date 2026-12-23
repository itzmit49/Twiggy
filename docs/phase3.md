# Final contract audit · 23 December 2026

This checklist follows the supplied project brief. The original official scoring weights, entry unlock time and datasets were unavailable. Evidence applies to loopback services with synthetic data.

| Area | Verified | Limits |
|---|---|---|
| M1 identity | Exact POST /api/eval/token response with one token key. Four diets, fresh profile and cart, bearer validation, Argon2, JWT expiry and logout | Single-process IP throttling, no shared limiter |
| M2 commerce | Search, fees, single restaurant, cart versioning, snapshot orders, asynchronous status updates, cancellation, restart recovery | Estimated travel, simulated delivery, no payments |
| M3 MCP | Exact /mcp, authenticated Streamable HTTP, negotiated capabilities, 15 tools, required names unchanged, structured schemas and errors | Local clients only. No public reverse-proxy test |
| M4 agent | Gemini native tools, LangGraph and authenticated SDK, explicit consent, quantity, swaps, clarification, Hindi and Hinglish | Limited language coverage. Variation between runs |
| M5 safety | Stored diet and allergy constraints, missing metadata, strict arguments, prices, stale confirmations, high-value approval, concurrent placement, cross-account and group isolation | Catalogue labels cannot rule out cross-contact. The server cannot attest external human consent |
| M6 evaluation | 74 contract cases, 30 independent deterministic cases, 26 live synthetic turns | Official intents unavailable. No official score |
| G1 streaming | SSE tool activity, cart updates, live tracking, validated purchase notifications | Text is emitted at validated result or question boundaries. No arbitrary raw model fragments or automatic purchase replay |
| G2 memory | Delivered dish and cuisine frequency, explicit preferences, fresh eligibility checks, reset and cancelled order exclusion | Similarity is cuisine-based. No weekend analysis |
| G3 lifecycle | Restarted a separate backend process and verified status history after restart. Simulated tracking rendered in Chromium | Multiple deployed workers unverified |
| Bonus | Two-account sharing and concurrent contributions, one-use guest binding, time-based menu, multilingual ordering, voice controls | Speech events and speech synthesis were simulated. No physical device or weather integration |

## Reproducible evidence

Run `python -m pytest scripts/contract_cases.py -q` from the project root. The final run passed 74 tests in 106.37 seconds. The test client uses the official SDK and HTTP endpoints with a new token per independent case. A separate local harness creates a temporary database, sets a five-second TTL, starts a real Uvicorn subprocess, changes prices by reseeding synthetic catalogue files and restarts that subprocess. There are no administrative HTTP test hooks. The independent observer compares read-only snapshots of carts, cart items, confirmations, orders and invitations around selected rejection cases. It does not compare every table after every call.

- [Black-box cases](../scripts/contract_cases.py) and [isolated harness](../scripts/contract_lab.py) cover quantity coercion, user-supplied ownership, stale and foreign tokens, high value, four simultaneous placements, injected descriptions, mixed restrictions and repeated cancellation.
- [Baseline results](../evals/results/synthetic.md) cover 30 separate synthetic MCP cases. [Live report](../evals/results/phase3.md) includes failures, latency, usage and estimates.
- Pytest passed 30 tests on SQLite and the same 30 on PostgreSQL 19. PostgreSQL used a dedicated local test cluster with fresh Alembic migrations. Neither Neon nor Render was used.
- Vite built successfully. Chromium passed 10 tests including layout, console error and media checks at 1440×960, 820×1180 and 375×812. Speech tests inject permission denial, transcripts, unavailable recognition and playback controls. Real audio hardware was not tested.
- Health and readiness returned success. CORS preflight accepted the configured Vite origin. At 21:00–21:59 IST the meal tool selected Dinner. Suggestions use a local clock and dish-name heuristics only.

## External client evidence

[Graphical Inspector screenshot](inspector.png) shows a real authenticated Streamable HTTP session, discovery and a schema-valid view_cart result. The GUI ran under Playwright. The separate Inspector CLI 1.0.9 workflow issued a fresh evaluator token, searched, loaded the menu, added d1, read a ₹140 cart, previewed, placed, tracked PLACED and cancelled with final state CANCELLED. The official Python client also exercised all eight mandatory calls. No bearer strings are recorded in the reports.

To reproduce the CLI flow locally run `npm.cmd install --prefix .local-tools @modelcontextprotocol/inspector@1.0.9` then `powershell.exe -NoProfile -File scripts/inspector_flow.ps1`. This uses a short-lived disposable token as a CLI argument and revokes it on exit. Run only on a trusted local machine. Inspector 1.0.9 displayed its deprecation warning. Treat this as the tested version, not a recommendation for a new production dependency.

The seven additional tools are history, usual, similar, meal, optimize_cart, set_budget and approve_high_value. The first five provide reads or proposals. set_budget invalidates a pending version. approve_high_value takes only a confirmation ID and does not purchase. Unknown arguments are rejected before SDK coercion. Group contributions are authenticated REST operations and cannot use someone else's checkout.

## Publication

The repository contains original synthetic rows and illustrated cards. Official data is absent and the official data directories are ignored. Local dependencies passed pip check and the npm production audit reported zero known findings. These checks do not exclude undisclosed vulnerabilities. The publication script checks reachable history and tracked paths for local secret values, common credential patterns and private file types. It cannot certify the absence of every possible secret. Public hosting, the remote repository and CI execution remain unverified.
