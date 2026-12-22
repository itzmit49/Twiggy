# Competition audit and evidence

These identifiers follow the supplied brief. No official weight table, unlock timestamp, dataset, intents or external score was available. Local passes apply to the named scenarios only.

| Area | Evidence | Remaining risk |
|---|---|---|
| M1 | POST /api/eval/token, isolated accounts, Argon2, JWT expiry and logout checks in test_auth and test_chat | Per-process limits, account retention and shared throttling |
| M2 | Search, single-restaurant carts, quantity and swaps, preview, placement, cancellation, simulated delivery, PostgreSQL foreign keys | Whole-rupee catalogue and fixed delivery fee. No payment or live logistics |
| M3 | SDK initialized and exercised all eight required tools. Inspector CLI listed 15 tools and called view_cart. Per-tool structured output models and authenticated sessions | Inspector GUI, public headers and proxy timeouts unverified |
| M4 | Real Gemini, LangGraph, MCP, English and Hinglish traces, provider usage and safe checkout | Model variance, limited ambiguity and prompt coverage |
| M5 | Profile filters, unknown labels, closed-after-preview, quantity bounds, version, price, expiry, high-value approval, cross-user denial, atomic replay and concurrent placement tests | External client consent, real-world food cross-contact, distributed load |
| M6 | Separate deterministic and live reports with failures retained | Official grading blocked on supplied data |
| G1 | SSE chat events, tracking, real activity display and live cart | Network loss and multi-tab reconciliation need more testing |
| G2 | Delivered frequency, cuisine and restaurant counts, median spend, heat, explicit preferences, reset and safe recommendations | Similarity uses cuisine. No weekend inference |
| G3 | Persisted stage timeline, elapsed-time recovery, pool disposal and browser status transition | Stages materialize on reads. Full machine restart and concurrent workers were not exercised |
| Extras | Time-of-day ranking, authorized group contributions, Hinglish, editable dictation and synthesis controls | Browser test supplied a synthetic recognition event. Physical microphone and speakers unverified |

## Findings and changes

The original SDK worked over HTTP. The prior generic output schema was insufficient for field discovery. The agent serialized recent history but could repeat operations and broaden spice constraints. Explicit time limits could be misread as money. The new agent preserves heat and ETA in search, distinguishes minute units, and prevents repeating an identical tool invocation during one turn. It uses no canned catalogue responses. The offline notice, deterministic confirmation messages and simulated delivery remain intentional.

The initial desktop displayed tool commands as conversation messages, lacked clear empty states and did not manage mobile drawer focus. The updated browser uses role-aware messages, actual tool activity, original dish illustrations, keyboard focus management, explicit warning states, timestamped order data and shared-order controls. See the desktop, mobile and review screenshots.

The importer now rejects invalid rows by record number and preserves transaction rollback. The official mapping remains provisional. The optimizer chooses an exact serving count in one restaurant and honors delivery cost. When no solution exists it reports an infeasible combination and invites the user to choose a different quantity or budget. It never applies that relaxation on its own.

