# Where Orchestra spent more

**The evidence supports repeated work across workers and repeated use of cached history. We cannot tell how many copies the server stored.** [OpenAI’s rate card](https://help.openai.com/en/articles/12642688-chatgpt-rate-card-for-plus-pro-and-business) says Codex cache writes are free. The billable unit here is a token of input, cached input or output. [Prompt caching](https://developers.openai.com/api/docs/guides/prompt-caching/) reuses a matching beginning of a request. A file path appearing in two unrelated conversations gives no guarantee of a match.

## Same six missions, same model

[Original results](../full_stack/findings.md) · [Raw totals](../full_stack/results/by_arm.csv) · [Credit calculation](cost_gap.csv)

| Measured category | Plain Codex | Orchestra | Difference | Extra Standard credits | Share of gap |
| --- | ---: | ---: | ---: | ---: | ---: |
| Uncached input | 225,246 | 963,651 | +738,405 | 147.68 | 54.16% |
| Cached input | 11,425,561 | 15,397,721 | +3,972,160 | 39.72 | 14.57% |
| Output | 67,999 | 153,269 | +85,270 | 85.27 | 31.27% |
| Total | 11,718,806 | 16,514,641 | +4,795,835 | 272.67 | 100% |

GPT-6.3 Astra at Standard speed uses 200, 10 and 1,000 credits per million tokens respectively as of 24 December 2026. Estimated totals are 227.30 and 499.98 credits before rounding the difference. The actual allowance and speed multiplier are unknown. Native pstack used a different model and host. Its six leads requested no helpers. Its usage cannot isolate the effect of delegation.

## What the counters mean

The [stock verifier](../full_stack/results/F01-orchestra/events.jsonl) started with 3,378 input tokens. Its next request used 3,965 input, including 3,375 cached. The two requests together used 7,343 input. Neither request had a window of 7,343.

[The transport](../runner/transport.mjs#L115-L144) already ignores identical notifications with unchanged counters. [Independent reconciliation](cache_audit.csv) found zero duplicated retained usage records or inconsistent deltas across 2,546 requests. All 77 sessions began with zero reported cache hits. The logs contain usage counts and isolated session IDs. They omit physical cache entries and the actual cached text.

Orchestra made 1,913 requests across 71 sessions. Plain Codex made 633 across six. For 1,780 of Orchestra’s 1,842 follow-up requests, the cached count equaled the previous input size minus three. This pattern is compatible with extensive reuse. Token counts alone cannot establish which text matched.

For each worker, uncached input after the first call equals the change in input size plus the prior input size minus the current cached count. Summed across the six missions, the 738,405 extra uncached tokens break down into 133,834 at session opening, 580,597 in net input growth within sessions and 23,974 in the remaining signed difference. That last term can be negative on a call. It does not identify avoidable misses. Growth can include the same project text introduced separately to two agents.

## What repeated

[Record replay](record_reads.csv) matched all 499 successful Markdown reads to the length of the numbered full response from the frozen, read-only files. Each short file fit in one result. Any proper subrange would be shorter and the past-end message would differ. This reconstruction uses lengths and exact source versions. Tool response bodies were not logged.

* Plain Codex read 72 distinct mission and record pairs once each. Orchestra read the same 72 pairs 427 times. Of the 355 additional reads, 354 were first visits by another worker and one was a repeat by the same worker.
* Research leads and helpers together made 158 visits. Planning made 59, builders 102, repairs two and reviewers 106. Different workers may need the same rule. Independent review is a safeguard.
* In the stock follow-up, the outbound builder received lines 12–17 of the correction terms. It reopened the file. Lines 2–10 contained the dispatch conditions, required fields and an example missing from the excerpt. Treating that reread as waste would be unsafe.

[Requests after each activity](activity_gap.csv) explain the earlier two-million figure. After record reads, Orchestra used 2,162,671 more input tokens, including 2,077,491 cached and 85,180 uncached. These totals count the whole input on the following request. They cannot measure document length or guaranteed savings. For example, an extra 34,851 output tokens occurred in final worker replies and 22,259 in requests to write tests. The telemetry does not separate all reasoning from visible output. No compaction events appeared.

## Stock follow-up

[One fresh attempt](comparison.csv) used the smaller skill catalog and a short source passage for each builder. Both versions passed and caught 16/16 faults. Tokens went from 2,292,095 to 2,051,062. Estimated credits went from 76.69 to 66.15. Peak input rose from 22,206 to 22,636 tokens. The participant used two research helpers instead of four, made zero skill lookups instead of eight and ran 31 checks instead of 27. The model chose the team size. One observation cannot assign savings to either change. [Archived source](snapshot/orchestra) · [Trial logs](F01-orchestra/events.jsonl)

## Reproduce without model calls

From the repository root with the original local study fixtures installed, run `node test_workflow/context_cost/cache_audit.mjs`, `node test_workflow/context_cost/cost_gap.mjs`, `node test_workflow/context_cost/record_reads.mjs` and `node test_workflow/context_cost/compare.mjs --snapshot`. Run `node --test test_workflow/context_cost/*.test.mjs` to check the derivations. The matched study, separate stock trial and any later run have independent records.
