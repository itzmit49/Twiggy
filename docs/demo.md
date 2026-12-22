# Five-minute local demonstration

1. **0–1 min** Open Explore as guest. Keep veg and peanuts. Choose Spicy under ₹300 and add Chilli Paneer Dosa. Its ₹120 price plus ₹20 delivery totals ₹140. Show heat 3 and the estimated ETA.
2. **1–2 min** Increase to two, set an order limit of ₹250 and show blocked review. Reduce quantity and swap to Jain Coconut Rice. Explain the single-restaurant rule.
3. **2–3 min** Review and explicitly confirm. Watch simulated acceptance, then cancel while eligible. Choose My orders.
4. **3–4 min** Show the SDK test and the synthetic evaluation report. Use an isolated token and call add_to_cart with d3 to trigger ALLERGEN_CONFLICT. Restaurant r2 contains an adversarial description excluded from tool responses.
5. **4–5 min** Run the confirmation tests. Highlight replay, stale cart, high value and cross-user rejection. Show the actual evaluation traces. Disclose missing official data, untested Gemini and the local deployment.

## Judge questions

**Can the model force a purchase?** Placement is absent from its tool list. The built-in client submits a pending ID only after an affirmative turn. External clients are responsible for user consent.

**What happens after a restart?** The next tracking read computes elapsed stages and persists missing events. The database enforces unique status rows.

**What do 30 passes establish?** The named synthetic MCP cases succeeded locally. They make no prediction about hidden intents, model quality or production scale.

**How are allergy conflicts handled?** The service checks the stored profile before ranking, during edits and at checkout. It rejects unknown metadata for allergic users. Catalogue information cannot rule out cross-contact.

