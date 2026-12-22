# Twiggy Genie • Phase 2

Local verification on 2026-12-22. All data is synthetic. The active application uses persistent SQLite on port 8000 and Vite on port 5173. The separate audit service uses phase2.db on port 8100. A dedicated PostgreSQL 19 test server was provisioned under ignored .local-tools because Docker was offline.

## Latest evidence

- 29/29 Pytest tests passed on temporary SQLite and 29/29 on a fresh PostgreSQL database. PostgreSQL migrations ran before tests. Foreign keys, rollback, engine reconnect, confirmation reuse, concurrent placement, group ownership and elapsed status recovery were exercised.
- Vite production build passed. 5/5 Chromium tests passed in 25.4 seconds. Screenshots are in docs. Speech recognition was simulated in the safety test.
- Official Python SDK tested all eight required tools. Inspector CLI 1.0.9 listed 15 tools and returned a cart. GUI and public URLs are unverified.
- [Synthetic MCP](evals/results/synthetic.md) passed 30/30. [Live Gemini](evals/results/live.md) passed 11/11 English and 5/5 Hinglish turns. The first failed runs and reasons are retained. No official score is available.
- Render and Vercel configuration parsed locally. There was no remote deployment. A GitHub creation tool, authenticated gh CLI, deployment account access and official unlock date were unavailable.

## Resume

Use the [audit checklist](docs/phase2.md), [demo](docs/demo.md) and [hosting instructions](docs/deployment.md). Verify the official unlock time and repository eligibility, obtain authorized hosting accounts and official files, map and validate the data in a separate database, run official intents separately, then verify public HTTPS endpoints. Test an actual microphone and speakers, Inspector GUI, reconnection and concurrent workers before promising production readiness.

