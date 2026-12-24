# Twiggy Genie — Your Food, Your AI, Your Rules

Twiggy Genie takes natural-language food orders in English, Hindi and Hinglish. Its MCP server applies stored dietary restrictions and delivery-inclusive budgets, plans combinations from one kitchen and requires an explicit checkout decision.

**Public app and MCP URLs are pending.** [Local app](http://localhost:5173) · [API docs](http://127.0.0.1:8000/docs) · Local Streamable HTTP at `http://127.0.0.1:8000/mcp`

[Submission](SUBMISSION.md) · [Audit matrix](docs/phase3.md) · [Architecture](ARCHITECTURE.md) · [Security](SECURITY.md) · [Demo](docs/demo.md) · [Deployment](docs/deployment.md)

![Desktop menu in Chromium](docs/final-desktop.png)

[Tablet](docs/final-tablet.png) · [Mobile](docs/final-mobile.png) · [Checkout](docs/review.png) · [Graphical Inspector](docs/inspector.png)

## Architecture and results

React and Vite consume FastAPI JSON and SSE. LangGraph sends authenticated calls to the same official MCP server used by external assistants. SQLAlchemy transactions validate the menu, profile, fees, cart version and confirmation before creating a single order. Gemini selects tools. The server owns prices and purchase decisions.

All data is synthetic. Delivery is simulated. No payment or dispatch occurs. Unknown allergen metadata blocks dishes for allergic profiles, but catalogue labels cannot guarantee absence of cross-contact. The service cannot prove that an external client obtained human consent. No official results are available.

The [live synthetic evaluation](evals/results/phase3.md) passed 26/26 turns. The [contract suite](docs/phase3.md) passed 74/74 scenarios including a process restart and changed prices. Earlier failures are preserved.

## Run on Windows

Use Python 3.13 and Node 22. From the repository root in PowerShell, create a virtual environment if needed.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m scripts.seed
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --port 8000
```

In another terminal run the following.

```powershell
Set-Location frontend
npm.cmd ci
npm.cmd run dev
```

Select Explore as guest. Use Browse all, Add, Review order and Confirm order. Each guest receives an isolated account. Register for return visits. If restarting the backend without a fixed signing key, sign in again.

SQLite persists in twiggy.db by default. Copy .env.example to .env only on a fresh installation. Set a random JWT_SECRET and a URL-safe POSTGRES_PASSWORD. For PostgreSQL use DATABASE_URL with the postgresql+psycopg driver or start the whole stack using docker compose up --build with a running engine. Use a fresh development database for synthetic seed data. The container startup seeds the fixture.

GEMINI_API_KEY enables optional native model tool selection and streaming. GEMINI_MODEL selects a Gemini model. The explicit buttons work without credentials. MCP_URL must resolve to the same backend from the server process. Set WEB_ORIGIN to the browser origin. VITE_API_URL can be set at frontend build time, otherwise Vite proxies /api. Set STEP_SECONDS for the simulated stage duration, CONFIRM_SECONDS for checkout validity and SPEED_KMH for travel. ETA adds preparation to Haversine travel at 20 km/h by default and falls back to 4 km. No live traffic.

## Catalogue

See [field mapping](docs/mapping.md). Use python -m scripts.seed --folder path/to/data --mapping path/to/map.json. Supply restaurants and dishes as CSV or arrays of JSON objects. JSON takes precedence. The optional map has the form `{"dishes":{"cost":"price"},"restaurants":{"title":"name"}}`. IDs are source strings. The importer upserts matching keys and retains unrelated records. Use an empty database to replace development fixtures. Reconcile units, labels, licensing and geographic coverage before importing official data.

## Authentication and MCP

```bash
BASE_URL=http://127.0.0.1:8000
curl -X POST "$BASE_URL/api/eval/token" \
  -H "Content-Type: application/json" \
  -d '{"diet":"veg","allergens":["peanuts"],"city":"Bangalore","budget":500}'
```

Use the returned token as `Authorization: Bearer TOKEN` on each request to `$BASE_URL/mcp`. Choose Streamable HTTP in Inspector, enter the full endpoint and the bearer header, initialize, then list tools. Inspector 1.0.9 discovered 15 tools locally. The GUI validated view_cart and the CLI completed all eight required calls. The official Python client in scripts/run_evals.py uses this exact transport on loopback. The API mirrors tool names at POST /api/{name} with JSON bodies. Use {} for no arguments. See /docs and list_tools for exact input types. Domain failures have an error code in structuredContent.error.

| Tool | Input |
|---|---|
| search_restaurants | Optional query, dish_name, city, cuisine, diet, allergens, jain, min_price, max_price, spice, max_spice, min_rating, max_eta, available, budget |
| get_menu | restaurant_id plus search filters |
| add_to_cart | dish_id, quantity 1–99, action add/set/remove/swap/clear, replace_id for swap |
| view_cart | {} |
| preview_order | {} |
| place_order | confirmation_id and optional idempotency_key |
| track_order | order_id |
| cancel_order | order_id and optional reason |
| set_budget | budget in whole rupees |
| approve_high_value | confirmation_id |
| history | {} |
| usual, similar, meal | Optional search filters |
| optimize_cart | quantity from 1 to 20 plus optional search filters |

Search returns eligible dishes with restaurant metadata. One restaurant per cart, ₹20 delivery, no taxes. Cart totals include fees. Budget reductions may leave a blocked cart that can be edited. Preview binds the version, snapshot, user, address and final amount for five minutes by default. After explicit review submit place_order. Above ₹2,000 first call approve_high_value with the same ID. Retry only with the original idempotency key. Cancel before preparation.

## Test Logins and Demo Access

There are no fixed, seeded email/password test credentials documented for public use. For the interactive demo, start the local services using [Run on Windows](#run-on-windows), open the app and select **Explore as guest**. Each use creates a separate guest account and cart; no password is needed.

Evaluators can request a fresh bearer token from the local API with a synthetic profile:

```bash
BASE_URL=http://127.0.0.1:8000
curl -X POST "$BASE_URL/api/eval/token" \
  -H "Content-Type: application/json" \
  -d '{"diet":"veg","allergens":["peanuts"],"city":"Bangalore","budget":500}'
```

The response contains a `token` field. Send it as `Authorization: Bearer TOKEN` to `$BASE_URL/mcp` or the authenticated API. The token expires after one hour. This evaluation flow creates a fresh isolated account; it is not a reusable test login. Do not publish or commit issued tokens.

## Feature Status

Status reflects recorded project evidence. Local tests and a synthetic Gemini evaluation do not establish production readiness.

| Status | Feature | Verification and limits |
|---|---|---|
| [x] Implemented and verified locally | Guest access, authenticated MCP, 15 tools, guarded cart and explicit checkout | Inspector and SDK workflows plus the local contract suite; no public MCP verification |
| [x] Implemented and verified locally | Backend behavior on SQLite and PostgreSQL; browser layouts and production frontend build | 30 backend tests per database, 74 contract scenarios, 10 Chromium tests and a successful Vite build, all local |
| [x] Implemented and evaluated with synthetic data | Gemini/LangGraph tool selection for English, Hindi follow-ups and Hinglish | 26/26 synthetic turns across recorded runs; limited language coverage and results can vary. Gemini is an optional runtime dependency |
| [~] Partially implemented | Voice input and playback | Browser behavior was tested with simulated speech; physical microphone and speaker behavior is unverified |
| [~] Simulated | Delivery estimates and order progress | Synthetic catalogue and simulated status transitions; no live traffic, restaurant operations, payment or dispatch |
| [~] Prepared but not production-verified | Render/Vercel deployment configuration | Configuration exists, but no public deployment, reverse-proxy check or unauthenticated incognito run has been verified |
| [ ] Pending | Official competition dataset and official evaluation | Only synthetic data and results are available; no official score is claimed |
| [ ] Pending | Public application and MCP URLs | Public hosting and production routing remain unverified |

## AI Usage Log

### Development assistance and provenance

The repository does not retain a reliable, task-by-task record of which development activities were performed with AI assistance. Git history and project reports describe work and test outcomes, but do not attribute earlier planning, code changes or reviews to a particular assistant. To avoid inventing development history, the entries below separate recorded evidence from unverified AI attribution.

| Activity | What project records support | AI attribution |
|---|---|---|
| Architecture planning | Architecture diagrams, data model and engineering trade-offs are documented in [ARCHITECTURE.md](ARCHITECTURE.md) | Earlier AI involvement is not recorded |
| Implementation and debugging | Git history records iterative feature, contract and UI changes | Which changes were AI-assisted is not recorded |
| Testing | Test suites, local test counts and synthetic Gemini evaluation results are recorded in [Verification](#verification), [phase3.md](docs/phase3.md) and [phase3 results](evals/results/phase3.md) | The records do not identify who authored or ran each test |
| Security auditing | Security boundaries and limitations are documented in [SECURITY.md](SECURITY.md); adversarial checks and a publication preflight are recorded | Earlier AI involvement and independent reviewer sign-off are not recorded |
| Documentation | Project documentation and submission evidence are present in the repository | Earlier AI authorship is not recorded |
| This README update | Prepared with an AI coding assistant using the existing project files and recorded evidence | AI-assisted; this does not establish AI authorship of prior project work |

### Runtime AI is separate

At runtime, the optional Gemini integration selects tools through LangGraph; the server remains authoritative for prices, restrictions and order placement. Checkout still requires the explicit confirmation flow. The recorded live Gemini runs used synthetic data; they are runtime evaluation, not evidence of which AI tools assisted development. Project records contain test results, but do not identify a human reviewer for every change, so those results should not be read as independent human approval.

## Verification

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe scripts/run_evals.py
Set-Location frontend
npm.cmd run build
npx.cmd playwright install chromium
npx.cmd playwright test --workers=1
```

Pytest uses a temporary database. Browser and evaluation runs require the local servers and create development accounts and simulated orders. Use STEP_SECONDS=15. [Synthetic results](evals/results/synthetic.md) cover 30 isolated MCP cases with deterministic checks, including history readback. The live English and Hinglish evaluations use real Gemini calls and separate reports. No official scores are available. See PROGRESS.md for verified test counts and gaps.

## Final verification

From the root with the virtual environment active run `python -m pytest scripts/contract_cases.py -q` for the temporary HTTP lab. Run `python scripts/publication_check.py` before release. The final backend suite passed 30 tests on each database. Chromium passed 10 tests, the production build passed and 30/30 deterministic MCP cases passed. See [results](evals/results/phase3.md) for the English, extended and Hinglish live runs.

For PostgreSQL tests set TWIGGY_TEST_PG=1 and PGPASSWORD for a dedicated local test role twiggy at 127.0.0.1:55433 with database creation permission. The suite creates a new database per run.

Run scripts/agent_eval.py against a running development server with EVAL_BASE=http://127.0.0.1:8000 and a configured Gemini key. Use EVAL_LANGUAGE=english, extended or hinglish. Each invocation replaces its corresponding phase3 report. The default is a second isolated server at port 8100, which requires its own MCP_URL ending in /mcp. Each run creates synthetic accounts and can incur API charges. The client only accepts loopback targets. To reproduce Inspector discovery after obtaining a short-lived token, run the following in Bash. Replace tools/list with tools/call --tool-name view_cart to inspect the current cart.

```bash
npx @modelcontextprotocol/inspector@1.0.9 --cli --transport http "$BASE_URL/mcp" --header "Authorization: Bearer $TOKEN" --method tools/list
```

Use Plan for two for a read-only combination. Taste preferences supports cuisine and heat. Group order generates a one-guest link for 15 minutes. Guests use Share on a dish and the host refreshes the group cart. End group removes contributions. The speech button appears only where the browser supports dictation. Use the review controls to authorize purchase. The dish illustrations are original and illustrative.

## Deployment

See [hosting checklist](docs/deployment.md), render.yaml and frontend/vercel.json. The public repository and externally verified HTTPS URLs are pending.
