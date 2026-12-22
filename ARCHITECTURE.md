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

