# Twiggy Genie — Your Food, Your AI, Your Rules

Order Indian food conversationally while the same authenticated MCP tools enforce dietary limits, budget and checkout consent for Genie and external clients.

**Submission status** — Deployed on Vercel and Render. Evaluation results use synthetic data. No official score is available.

| Destination | Status |
|---|---|
| Public GitHub | [itzmit49/Twiggy](https://github.com/itzmit49/Twiggy) |
| Live application | [Open Twiggy Genie](https://twiggy-genie-puce-eight.vercel.app/) · [Local application](http://localhost:5173) |
| Backend | [Render base URL](https://twiggy-backend-pajm.onrender.com) returned HTTP 404 at the root. The [readiness check](https://twiggy-backend-pajm.onrender.com/ready) returned HTTP 200. |
| API documentation | [Swagger UI](https://twiggy-backend-pajm.onrender.com/docs) |
| MCP | [Production Streamable HTTP](https://twiggy-backend-pajm.onrender.com/mcp) returned HTTP 401 without authentication. Local Streamable HTTP at `http://127.0.0.1:8000/mcp` |
| Evaluator | POST `/api/eval/token` on the backend, no preexisting account required |

[Desktop](docs/final-desktop.png) · [Tablet](docs/final-tablet.png) · [Phone](docs/final-mobile.png) · [Inspector](docs/inspector.png)

## Evidence for judges

The [audit matrix](docs/phase3.md) maps M1 authentication, M2 commerce, M3 MCP, M4 orchestration, M5 guardrails, M6 evaluation and the G1–G3 streaming, memory and delivery features. Official weights and intents were unavailable.

- 30 backend tests passed on each of SQLite and PostgreSQL 19. All 74 adversarial contract checks, 30 synthetic MCP cases and 10 browser tests passed.
- The [live evaluation](evals/results/phase3.md) passed 26/26 turns across three synthetic runs, with 28 MCP calls. The final checks detected no dietary, allergen, budget, unauthorized-order or secret-marker violations. Earlier failed turns are preserved.
- Bonus demonstrations include Hinglish, editable voice input, speech playback, individual group reservations and Bangalore meal suggestions. Hardware speech testing is outstanding.
- Delivery is simulated. The catalogue is synthetic. No real restaurant, payment or operational delivery service is connected.

## Demonstration

Follow [setup and token instructions](README.md), then the [five-minute walkthrough](docs/demo.md). Use a guest with a vegetarian diet, peanut allergy, Bangalore and ₹500 budget. Ask for spicy food under ₹300. Edit quantities and swap, demonstrate a blocked allergen and stale token, then explicitly confirm the reviewed order. Track it and show the Inspector client. A bare yes cannot place the order.

The public app page, GitHub repository and API documentation returned HTTP 200. End-to-end ordering and authenticated MCP calls remain unverified in production. See the [deployment steps](docs/deployment.md) for hosting details.
