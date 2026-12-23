# Twiggy Genie architecture

```mermaid
flowchart LR
  Browser -->|Bearer JSON| API[FastAPI]
  API -->|SSE| Browser
  API --> Graph[LangGraph]
  Graph -->|tool selection| Gemini
  Graph -->|authenticated Streamable HTTP| MCP[FastMCP]
  External --> MCP
  MCP --> Commerce
  API --> Commerce
  Commerce --> SQL[(SQLite or PostgreSQL)]
```

The browser reads profile and cart over REST. Buttons and chat submit a turn to POST /api/chat. LangGraph executes direct actions or asks Gemini to select a tool. It loops with a recursion limit of seven and a 65-second overall timeout. SSE carries observable activity, deltas and results. Session JSON retains recent structured context and pending checkout, with user and assistant messages stored separately. A missing model key leaves direct actions usable. The model has no placement or high-value approval function.

JWT middleware authenticates each MCP request before SDK dispatch. A request-scoped context variable supplies the owner. Both adapters invoke the same application transaction. Users have profiles and single-restaurant carts. Cart items refer to dishes and restaurants. Confirmations reference carts and users. A unique order per confirmation stores a JSON snapshot including each price and quantity. Events are unique by order and status. Preferences store a reset timestamp. Allergen arrays are embedded in JSON. Database migrations are in backend/migrations.

## Placement

```mermaid
sequenceDiagram
 participant U as User
 participant G as Genie
 participant M as MCP
 participant D as Database
 U->>G: Review
 G->>M: preview_order
 M->>D: Validate and store expiring digest
 M-->>U: Summary and opaque ID
 opt Above INR 2000
 U->>G: Approve high value
 G->>M: approve_high_value
 end
 U->>G: Confirm order
 G->>M: place_order
 M->>D: Lock cart, revalidate and consume in one commit
 M-->>U: Order ID
```

SQLite uses BEGIN IMMEDIATE. PostgreSQL locks the cart row and holds shared catalogue locks during validation. A consumed confirmation can return its original order for a matching nonempty idempotency key. Stale versions and changed summaries fail. Cancellation is available only through ACCEPTED. The simulator derives due events from the purchase timestamp on read, with authenticated tracking polling every two seconds server-side. Missed transitions materialize on the next read after a restart.

```mermaid
stateDiagram-v2
 PLACED --> ACCEPTED
 ACCEPTED --> PREPARING
 PREPARING --> OUT_FOR_DELIVERY
 OUT_FOR_DELIVERY --> DELIVERED
 PLACED --> CANCELLED
 ACCEPTED --> CANCELLED
```

The local deployment runs Vite and Uvicorn separately. Compose adds Postgres. Catalogue scans and SQLite write serialization favor a small local demo. Replace scans with indexed candidate queries for large catalogues. Readiness evaluates catalogue presence. No background worker is required.


## Recommendation and consistency updates

```mermaid
flowchart LR
  Search[Catalogue and safety filters] --> Eligible
  Delivered[Delivered orders since reset] --> Preferences
  Explicit[Explicit preferences] --> Preferences
  Eligible --> Kitchen[Partition by restaurant]
  Kitchen --> DP[Cost and quantity states]
  Preferences --> DP
  DP --> Proposal[Read-only meal proposal]
  Proposal --> Edit[Explicit cart edit]
  Edit --> Recheck[Revalidate and increment version]
```

The planner considers 1 to 20 portions including repeated dishes. Each state stores cost, score and IDs. At a fixed quantity within one restaurant, a cheaper combination with at least the same score dominates a costlier one. Each transition adds one eligible portion with fixed additive utility. Delivery is charged once. This computes an exact optimum for that score. It does not account for diversity or batch preparation. Plans are standalone recommendations. Existing cart contents remain unchanged. meal ranks current eligible dishes by a Bangalore time-of-day heuristic. similar matches the last delivered cuisine. Preference resets use a cutoff and retain purchase history.

Gemini receives tool schemas from discovery. Explicit checkout consent bypasses model inference and calls the authenticated MCP endpoint. The client limits model retries to three attempts for transient errors. A successful cart write is checkpointed before additional model output. No tool mutation is blindly retried. Conversations can still race across tabs. Cart versions and placement ownership remain authoritative.

Group links are hashed in invitations. A contribution binds a guest, stores the guest's reserved quantity by dish and calls the normal cart transaction under the host cart lock. The host's restrictions and each contributor's safety profile apply to every line. Personal contribution subtotals and the host's total are checked separately. The host closes the group to release guest reservations. Placement consumes links. After link expiry existing contributions remain reserved until removal or checkout.

## Final contract boundaries

The server checks the original MCP argument object against the Pydantic model before FastMCP conversion. This preserves strict quantity types and rejects unknown arguments such as an owner or override flag. Gemini uses schemas discovered over authenticated HTTP. The graph validates model calls against these schemas, allows one pre-dispatch correction and limits the historical context to ten entries with up to eight dishes per entry. A proposed meal never modifies a cart.

SSE reports real calls, results, usage and validated text. The client receives status events at tool boundaries. A placement success message requires a successful place_order response with an order identifier and status. Casual assent keeps a pending review visible without purchasing. A dictated message is flagged separately by the browser. Session state is invalidated on dismissal. The database independently rechecks the signed-in owner's confirmation inside the cart transaction.

The deployment target is Vercel for the SPA, Render for the single FastAPI and MCP service and Neon for PostgreSQL. Public routing and proxy behavior have not been tested.
