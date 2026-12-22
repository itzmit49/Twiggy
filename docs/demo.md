# Five-minute judge walkthrough

1. **0:00-1:00** Open a guest profile for Bangalore with veg and peanuts. Ask Genie to find spicy vegetarian food under INR 300 arriving within 30 minutes. Show the actual search event, INR 299 ceiling, estimated travel and catalogue limitations.
2. **1:00-2:00** Add Chilli Paneer Dosa. Say "Make it two" and then "Replace the paneer with Jain Coconut Rice, keep the quantity at two". Verify INR 230 including delivery. Show Plan for two without mutating the cart.
3. **2:00-3:00** Show the SDK test for groundnut rejection and the PostgreSQL tests for stale prices, concurrent placement and high-value approval. Open MCP Inspector with a disposable evaluator token and list tools.
4. **3:00-4:00** Review the order and demonstrate that only explicit confirmation places it. Watch simulated acceptance. Cancel before preparation or wait for delivery and check My usual.
5. **4:00-5:00** Demonstrate a fresh conversation with "Bhai kuch spicy veg dikhao 300 ke andar." Show the editable microphone transcript only on a supported browser. Open the English, Hinglish and deterministic reports. Disclose that official data and public hosting are pending.

## Judge questions

**Can the model force a purchase?** Placement is absent from its tool list. The built-in client submits a pending ID only after an affirmative turn. External clients are responsible for user consent.

**What happens after a restart?** The next tracking read computes elapsed stages and persists missing events. The database enforces unique status rows.

**What do 30 passes establish?** The named synthetic MCP cases succeeded locally. They make no prediction about hidden intents, model quality or production scale.

**How are allergy conflicts handled?** The service checks the stored profile before ranking, during edits and at checkout. It rejects unknown metadata for allergic users. Catalogue information cannot rule out cross-contact.


**How does optimization work?** Each kitchen has a cost frontier for every portion count. A state dominated by a cheaper, equally satisfying state cannot improve a later combination. The planner includes fees and applies hard filters before scoring.

**What happens on a provider outage?** Cart changes are committed by the tool and checkpointed. The client bounds inference retries and never retries a purchase automatically. The user can inspect the live cart and orders before continuing.

**How trustworthy are the metrics?** Synthetic MCP cases test deterministic tool behavior. Live agent runs check observable events and cart/order state. They sample a small set of prompts. They do not certify hidden-test success or complete injection resistance.
