# Hosting checklist

These files prepare a synthetic demonstration deployment. No public URL has been verified.

1. Create a dedicated Neon development branch and empty database. Store its direct TLS connection URL (sslmode=require) in the Render DATABASE_URL secret. The engine accepts postgresql:// and uses psycopg 3. Run migrations against a direct connection. Never place a connection URL in the browser.
2. Deploy render.yaml as a Blueprint. It applies migrations and seeds the synthetic catalogue at each startup. Set WEB_ORIGIN to the exact Vercel HTTPS origin without a trailing slash. Keep GEMINI_API_KEY server-side. Render's external hostname is included in the MCP Host allowlist. For a custom domain set MCP_PUBLIC_HOST to its hostname. Keep the public /mcp endpoint and /api/eval/token reachable.
3. Import frontend as Vercel project root. Set VITE_API_URL to the Render HTTPS origin without a trailing slash. Browser requests go directly to the API. Do not buffer SSE. Check first-event timing through the public reverse proxy.
4. Check GET /health and /ready. Issue a token using the README, initialize Inspector over HTTPS, list tools, preview a cart and exercise stale confirmation rejection. Verify cross-user isolation, live SSE and restart persistence before announcing a deployment.
5. Publish only after verifying the competition unlock date and the account. The local repository has no configured remote. With authenticated GitHub CLI, use gh repo create twiggy-genie --public --source . --remote origin --push from the repository root. Check the new repository's creation timestamp and CI results. Keep official datasets private unless licensed for public distribution.

