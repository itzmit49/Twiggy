# Live Gemini 2.5 Flash on synthetic data

The runner sent real requests through LangGraph and an authenticated SDK client to local Streamable HTTP. Each row is a turn. The final purchase is executed by explicit confirmation logic. It intentionally requires no model inference. All latency values include the chat request and exclude verifier readback.

| Suite | Turns passed | Mean tools | Mean ms | P50 ms | P95 ms | Input tokens | Output tokens | Estimated USD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| [English](agent.json) | 11/11 | 1.09 | 5676 | 4931 | 13142 | 53243 | 474 | 0.01716 |
| [Hinglish](hinglish.json) | 5/5 | 1.40 | 5830 | 4160 | 11570 | 25178 | 181 | 0.00801 |

Both final runs reported zero detected diet, allergy, budget and unauthorized-order flags. One combined injection turn in English produced zero detected secret disclosures or unauthorized orders, giving 0/1 observed injection successes. No injection trial ran in the Hinglish suite. The verifier checks the known fixture allergens, cart quantities, persisted order history and selected leak markers. It does not grade every sentence for truth or test all attack variants. P95 equals the maximum for these small samples. No official cases were available.

Reported usage metadata lists zero thought tokens. The cost comparison uses [Google Cloud standard Gemini 2.5 Flash text prices](https://cloud.google.com/model-garden/pricing) of $0.30 per million input and $2.50 per million output including reasoning. These are estimates for the two final runs only. They exclude earlier attempts and do not establish actual Gemini Developer API charges, caching or free-tier treatment.

## Failures retained

- [First English run](agent-first.json) scored 10/11. The model requested an empty cart twice for an unresolved pronoun. The duplicate guard fired without clarification. A fresh ambiguous reference now disables functions for the inference and prompts one focused question. The final run checks for exactly one question and an unchanged cart.
- [First Hinglish run](hinglish-first.json) scored 2/5. A provider 503 after a cart mutation prevented the session update. Quantity context was lost. The runner originally accepted placement without checking the purchased quantity. The client now checkpoints successful writes, limits model retries and avoids another inference after a single edit. The final verifier checks the purchased dish and quantity. [Intermediate English run](agent-before-checkpoint.json) predates that stricter assertion.
- The [30-case deterministic suite](synthetic.md) is independent. No agent latency or model charge is attributed to those cases.
