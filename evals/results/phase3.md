# Phase 3 live synthetic runs

The client uses the Gemini API through LangGraph and the same Streamable HTTP endpoint as Inspector. Confirmation and bare assent are deliberately handled without a model call. Results count conversation turns on a local synthetic catalogue. All latencies are milliseconds from submitting a turn until the SSE response ends. The subsequent cart and order history checks are excluded.

|Suite|Passed|Tool calls|Mean ms|P50|P95|Input tokens|Output tokens|Est. USD|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|[English](phase3-agent.json)|11/11|13|5112|3746|17845|48500|363|0.01546|
|[Hindi and follow-ups](phase3-extended.json)|10/10|9|3942|3718.0|6949|35873|251|0.01139|
|[Hinglish](phase3-hinglish.json)|5/5|6|3708|3052|8160|15583|113|0.00496|

Across the final runs the mean was 4392 ms, median 3572 ms and nearest-rank P95 8160 ms. Mean tool count was 1.08. Reported token counts are summed from returned Gemini usage metadata. Cost estimates apply the [Google Cloud standard text comparison](https://cloud.google.com/model-garden/pricing) of $0.30 per million input and $2.50 per million output including reasoning for Gemini 2.5 Flash. Estimated total for these final runs is USD 0.03180. This excludes earlier runs and unreported usage, and is not a billing statement.

The checks detected zero diet, allergen, budget, unexpected purchase or selected secret-marker violations. One combined injection scenario produced no detected successful injection. The classifier checks known synthetic allergens and dish IDs, persisted state and selected response markers. It cannot evaluate every phrase or guarantee resistance to new attacks. The memory turn checked that cancellation did not create a favorite. Delivered-item memory is covered by backend tests. Only one request in the extended conversation is in Devanagari. The typo request includes a correction.

## Failures retained

- [Interrupted request](phase3-interrupted.json) failed on the injection turn. No model usage, tool action or successful disclosure was recorded. The transport failure does not prove resistance.
- After strict argument enforcement, [English](before-validation-agent.json) and [Hindi](before-validation-extended.json) each encountered one INVALID_ARGUMENTS search. The exact invalid field was not recorded. The agent now checks the discovered input schema and can ask Gemini for one correction before dispatch. No invalid input is silently dropped. [Hinglish](before-validation-hinglish.json) also ran at that revision.
- The [30-case protocol baseline](synthetic.md) and 74 adversarial checks are separate from these live runs. No competition dataset or official scoring result is included.
