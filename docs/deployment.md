# Synthetic demo deployment · 2026-12-25

## Verified locally

GitHub origin is itzmit49/Twiggy. Use the existing main branch. Parsed render.yaml for the twiggy-genie Python web service at repository root. Compare the live settings against Python 3.13.5, health check /ready and build command `pip install -r backend/requirements.txt`. The configured start command is

```sh
python -m alembic upgrade head && python -m scripts.seed && export MCP_URL=http://127.0.0.1:$PORT/mcp && exec python -m uvicorn backend.app.main:app --host 0.0.0.0 --port $PORT
```

Every start migrates and seeds the tracked synthetic CSVs before serving. Either failure prevents Uvicorn from starting. Render supplies PORT and the command sets MCP_URL for internal calls.

Alembic shares the app engine. History runs from 31db0d774960 (initial) to 6dc3d664a26b (invitations, sole head). Two upgrade and seed cycles on in-memory SQLite each reported 3 restaurants and 10 dishes. The readiness handler passed. Production import with a dummy postgresql:// URL selected psycopg 3 and retained sslmode=require without connecting to Neon.

## Environment and verification blockers

The ignored local .env has nonempty JWT_SECRET, GEMINI_API_KEY, GEMINI_MODEL, WEB_ORIGIN and MCP_URL entries. TWIGGY_PRODUCTION and DATABASE_URL were absent locally. No Render or Neon API credentials were found in the checked environment or .env, and no confirmed public URLs were available. Hosted configuration, Linux build, startup and Neon connectivity remain unverified. No provider failure is confirmed.

| Render setting | Required check |
| --- | --- |
| TWIGGY_PRODUCTION | Blueprint sets 1. Production import rejects SQLite and signing keys shorter than 32 characters. |
| JWT_SECRET | Blueprint generates it. Keep it private and stable across restarts. |
| DATABASE_URL | Supply manually. Without it the engine defaults to SQLite. |
| GEMINI_API_KEY | Supply manually on the server. Test a chat turn with the configured GEMINI_MODEL of gemini-2.5-flash. |
| WEB_ORIGIN | Supply the exact frontend HTTPS origin manually for CORS. |

## Pending hosted checks
1. Create a dedicated Neon development branch and empty database. Store its direct TLS connection URL (sslmode=require) in the Render DATABASE_URL secret. The engine accepts postgresql:// and uses psycopg 3. Run migrations against a direct connection. Never place a connection URL in the browser.
2. Deploy render.yaml as a Blueprint. It applies migrations and seeds the synthetic catalogue at each startup. Set WEB_ORIGIN to the exact Vercel HTTPS origin without a trailing slash. Keep GEMINI_API_KEY server-side. Render's external hostname is included in the MCP Host allowlist. For a custom domain set MCP_PUBLIC_HOST to its hostname. Keep the public /mcp endpoint and /api/eval/token reachable.
3. Import frontend as Vercel project root. Set VITE_API_URL to the Render HTTPS origin without a trailing slash. Browser requests go directly to the API. Do not buffer SSE. Check first-event timing through the public reverse proxy.
4. Check the deployed commit, build and startup logs. Run `python -m alembic current` in the Render service environment and confirm 6dc3d664a26b on the intended branch. Verify catalogue contents. Keep official data in a separate database and service.
5. Renew the previously rejected Vercel login if needed. Deploy the frontend, confirm WEB_ORIGIN and redeploy the API if it changed. Replace both placeholders below. Expect frontend HTTP 200, ok=true from /health and ready=true from /ready. Readiness queries dishes and returns 503 for an empty catalogue.
```powershell
$api = 'https://your-service.onrender.com'
$web = 'https://your-app.vercel.app'
Invoke-RestMethod "$api/health"
Invoke-RestMethod "$api/ready"
(Invoke-WebRequest $web -UseBasicParsing).StatusCode
$profile = '{"diet":"veg","allergens":["peanuts"],"city":"Bangalore","budget":500}'
$token = (Invoke-RestMethod "$api/api/eval/token" -Method Post -ContentType application/json -Body $profile).token
npx.cmd @modelcontextprotocol/inspector@1.0.9 --cli --transport http "$api/mcp" --header "Authorization: Bearer $token" --method tools/list
Invoke-RestMethod "$api/api/logout" -Method Post -Headers @{Authorization="Bearer $token"}
```

Repeat the demo in the hosted browser and Inspector. Check CORS, incremental SSE, expiry, replay, server restart and order persistence before adding verified URLs to SUBMISSION.md and README.md.
