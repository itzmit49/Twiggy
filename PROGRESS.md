# Twiggy Genie deployment progress

## 2026-12-25 · Local review complete, hosting unverified

- Parsed the Render Blueprint and checked the production entry point, environment settings and Alembic history at f1053d2. GitHub origin is configured for itzmit49/Twiggy.
- Applied migrations through 6dc3d664a26b and ran the synthetic seed twice on in-memory SQLite. Both runs reported 3 restaurants and 10 dishes. The readiness handler passed.
- Imported the production app with a dummy PostgreSQL URL and temporary signing key. SQLAlchemy selected psycopg and retained sslmode=require. This did not connect to Neon.
- Verification is blocked here by missing database access, provider credentials and confirmed public URLs. No hosted build failure has been established. Check Render settings and logs, confirm Neon revision and catalogue, then test public API, frontend and MCP using the [deployment checklist](docs/deployment.md).

## Phase 3 · 2026-12-23
The final local release passed 30 backend tests per database on SQLite and PostgreSQL 19, 74 isolated protocol scenarios, 30 synthetic baseline cases, 10 Chromium tests and 26 live synthetic turns. The Vite production build passed. The graphical Inspector connected and validated a cart. The Inspector CLI and Python SDK exercised all eight required tools. See [audit](docs/phase3.md) and [measurements](evals/results/phase3.md) for methodology, earlier failures and gaps.

Changes include strict MCP input validation before coercion, explicit purchase consent, corrected invalid menu lookup, schema feedback for model calls, smaller history, Jain flag validation, accessible voice fallback and cross-device browser checks.

The local app uses ports 5173 and 8000, with the isolated evaluation API on 8100. The PostgreSQL lab runs on loopback port 55433. At this checkpoint hosting was unverified and the saved Vercel login had failed. Run official intents on a separate database when supplied. Real microphone and playback hardware remain untested. No official results are claimed.

## Historical baseline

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

