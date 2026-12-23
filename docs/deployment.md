# Hosting checklist

These files prepare a synthetic demonstration deployment. No public URL has been verified.

1. Create a dedicated Neon development branch and empty database. Store its direct TLS connection URL (sslmode=require) in the Render DATABASE_URL secret. The engine accepts postgresql:// and uses psycopg 3. Run migrations against a direct connection. Never place a connection URL in the browser.
2. Deploy render.yaml as a Blueprint. It applies migrations and seeds the synthetic catalogue at each startup. Set WEB_ORIGIN to the exact Vercel HTTPS origin without a trailing slash. Keep GEMINI_API_KEY server-side. Render's external hostname is included in the MCP Host allowlist. For a custom domain set MCP_PUBLIC_HOST to its hostname. Keep the public /mcp endpoint and /api/eval/token reachable.
3. Import frontend as Vercel project root. Set VITE_API_URL to the Render HTTPS origin without a trailing slash. Browser requests go directly to the API. Do not buffer SSE. Check first-event timing through the public reverse proxy.
4. Check GET /health and /ready. Issue a token using the README, initialize Inspector over HTTPS, list tools, preview a cart and exercise stale confirmation rejection. Verify cross-user isolation, live SSE and restart persistence before announcing a deployment.
5. Publish only after verifying the competition unlock date and the account. The local repository has no configured remote. With authenticated GitHub CLI, use gh repo create twiggy-genie --public --source . --remote origin --push from the repository root. Check the new repository's creation timestamp and CI results. Keep official datasets private unless licensed for public distribution.

## Account actions and final checks

No authorized Neon or Render project was available. Vercel rejected its saved login. Do not paste account secrets into chat.

1. Confirm the competition unlock timestamp and target GitHub owner. The connected GitHub tools cannot create repositories. Install GitHub CLI if needed and use the following from the root for a new public repository after the unlock.

```powershell
gh auth login --web
python scripts/publication_check.py
gh repo create twiggy-genie --public --source . --remote origin --push --description "Conversational Indian food ordering with authenticated MCP, deterministic dietary checks and explicit checkout"
gh repo view --json url,createdAt,visibility
```

2. Create an empty Neon project for the synthetic demonstration and copy the direct connection string into Render's DATABASE_URL secret. Authorize the repository for Render. In New > Blueprint select the project and render.yaml. Set the Gemini key and exact Vercel origin. Use a generated signing key. Use a distinct service and database before switching to official data. The current Blueprint seeds synthetic fixtures.
3. Run `vercel.cmd login` and authorize the intended team. From the frontend directory use `vercel.cmd link`, `vercel.cmd env add VITE_API_URL production` and `vercel.cmd --prod`. Enter only the public backend HTTPS origin for VITE_API_URL. Update WEB_ORIGIN on Render to the actual frontend origin and redeploy the API.
4. Check the actual URLs in PowerShell after replacing the two example hostnames.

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
