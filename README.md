# Twiggy Genie — Your Food, Your AI, Your Rules

Local food ordering with authenticated MCP tools, catalogue constraints and explicit checkout. All restaurants and dishes are original synthetic development fixtures. No real delivery, payment, official dataset, public deployment or verified live Gemini run.

[Local app](http://localhost:5173) · [API docs](http://127.0.0.1:8000/docs) · [Architecture](ARCHITECTURE.md) · [Security](SECURITY.md) · [Demo](docs/demo.md) · [Progress](PROGRESS.md)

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

Use the returned token as `Authorization: Bearer TOKEN` on each request to `$BASE_URL/mcp`. Choose Streamable HTTP in Inspector, enter the full endpoint and the bearer header, initialize, then list tools. Inspector has not been exercised. The official Python client in scripts/run_evals.py uses this exact transport on loopback. The API mirrors tool names at POST /api/{name} with JSON bodies. Use {} for no arguments. See /docs and list_tools for exact input types. Domain failures have an error code in structuredContent.error.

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
| history, usual | {} |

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

Pytest uses a temporary database. Browser and evaluation runs require the local servers and create development accounts and simulated orders. Use STEP_SECONDS=15. [Synthetic results](evals/results/synthetic.md) cover 30 isolated MCP cases with deterministic checks, including history readback. No official scores or Gemini usage metrics are available. See PROGRESS.md for verified test counts and gaps.

## Deployment checklist

Use a new PostgreSQL database and run Alembic from the backend environment. For Render set the root working directory to the repository, build with pip install -r backend/requirements.txt and start with uvicorn backend.app.main:app --host 0.0.0.0 --port $PORT. Configure a persistent signing key and internal MCP_URL with the runtime port. Configure the SDK host and origin allowlist for the chosen public HTTPS domain before exposing MCP. Keep reverse-proxy buffering off for both SSE and MCP. On Vercel use frontend as root, npm run build and dist as output. Set VITE_API_URL to the HTTPS API origin and WEB_ORIGIN on the API to the browser origin. Verify health, ready, token issuance, authenticated discovery, checkout and event streaming on the final domains. These steps remain unverified.

