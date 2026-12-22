# Twiggy Genie — Your Food, Your AI, Your Rules

Local food ordering with authenticated MCP tools, catalogue constraints and explicit checkout. All restaurants and dishes are original synthetic development fixtures. Live Gemini ordering has been tested locally. Delivery is simulated. There is no real payment, official dataset or verified public deployment.

[Local app](http://localhost:5173) · [API docs](http://127.0.0.1:8000/docs) · [Architecture](ARCHITECTURE.md) · [Security](SECURITY.md) · [Demo](docs/demo.md) · [Progress](PROGRESS.md)

[Desktop menu](docs/menu.png) | [Mobile menu](docs/mobile.png) | [Phase 2 checks](docs/phase2.md) | [Live agent measurements](evals/results/live.md)

![Reviewing a synthetic order in Chromium](docs/review.png)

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

Use the returned token as `Authorization: Bearer TOKEN` on each request to `$BASE_URL/mcp`. Choose Streamable HTTP in Inspector, enter the full endpoint and the bearer header, initialize, then list tools. Inspector CLI 1.0.9 discovered 15 tools and executed view_cart locally. The graphical client was not tested. The official Python client in scripts/run_evals.py uses this exact transport on loopback. The API mirrors tool names at POST /api/{name} with JSON bodies. Use {} for no arguments. See /docs and list_tools for exact input types. Domain failures have an error code in structuredContent.error.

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

## Phase 2 verification

The final run passed 29 tests on SQLite and the same 29 on PostgreSQL 19. Five Chromium scenarios and 30 synthetic MCP cases passed. Live Gemini passed 11 English and 5 Hinglish **turns**. See [measurements and limitations](evals/results/live.md). For PostgreSQL tests set TWIGGY_TEST_PG=1 and PGPASSWORD for a dedicated local test role twiggy at 127.0.0.1:55433 with database creation permission. The suite creates a new database per run.

Run scripts/agent_eval.py against a running development server with EVAL_BASE=http://127.0.0.1:8000 and a configured Gemini key. Set EVAL_LANGUAGE=hinglish for the mixed-language case. The default is a second isolated server at port 8100, which requires its own MCP_URL ending in /mcp. Each run creates synthetic accounts and can incur API charges. The client only accepts loopback targets. To reproduce Inspector discovery after obtaining a short-lived token, run the following in Bash. Replace tools/list with tools/call --tool-name view_cart to inspect the current cart.

```bash
npx @modelcontextprotocol/inspector@1.0.9 --cli --transport http "$BASE_URL/mcp" --header "Authorization: Bearer $TOKEN" --method tools/list
```

Use Plan for two for a read-only combination. Taste preferences supports cuisine and heat. Group order generates a one-guest link for 15 minutes. Guests use Share on a dish and the host refreshes the group cart. End group removes contributions. The speech button appears only where the browser supports dictation. Use the review controls to authorize purchase. The dish illustrations are original and illustrative.

## Deployment

See [hosting checklist](docs/deployment.md), render.yaml and frontend/vercel.json. The public repository and externally verified HTTPS URLs are pending.
