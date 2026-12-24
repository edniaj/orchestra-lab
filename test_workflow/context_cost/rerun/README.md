# Three matched missions

On 24 December 2026 the owner requested the three missions with the largest absolute difference in total tokens between original Orchestra and native pstack. Those were F04 (cycle counting), F01 (stock assignments) and F03 (project billing), in descending order. [Selection data](../../full_stack/results/scorecard.csv) · [Diagnosis](../diagnosis.md) · [Claude review](../../../workflow/audit/opus-cost-full.json)

Use the original plain Codex and native pstack as fixed controls. Compare the new Orchestra to each and to its original first attempt. The separate [one-off stock trial](../comparison.csv) is excluded. On the three selected missions, the original Orchestra caught 44 of 49 faults and passed all three missions. The individual targets are 13/17, 16/16 and 15/16. Check both pass and fault counts for each mission before recommending a change. Lower token use with a lost pass or fewer faults caught on a mission needs further investigation. Check the identities of the faults as well. The F04 control illustrates why both numbers matter. Its native pstack run caught 13 faults yet failed delivery.

## Execution

The original controls each used one attempt per mission. Only Orchestra was run again. The owner approved parallel execution. Three isolated Codex transports started at 23:41:46 UTC+8. Each had three worker seats and a waiting research lead. The public checks and grading jobs shared one queue with the original capacity of eight. No slots were added. Each mission has its own snapshot, event trace, ledger, checks and grade. Model effort, compaction, brief, fixtures and grading match the original Orchestra runs.

The changes since the stock trial clarify the existing helper limit and permit short grouped reads by builders, repair workers and reviewers. The merged revision still requires independent reads. The frozen Research prompt is unchanged. Offline preflight passed 139 workflow tests with two opt-in historical regrades skipped, 22 cost and reporting tests, and the original 18-slot archive audit. Each trial has archived sources under its own snapshot folder.

## Interpretation

Selection favors unusually large historical gaps. A new run can be closer to average by chance. This is a targeted retest with one new observation per mission. It does not estimate an average effect on all six missions or isolate the contribution of any one edit. Native pstack ran on Claude Opus 5.6. The other workflows used GPT-6.3 Astra. Providers report tokens differently. No Claude credit conversion is assumed. Time includes queues, machine load and host conditions, and plays no role in the score.

## Capacity

The [local replay](../capacity.mjs) checked the same 27 public tests on the original F04 submission for a warmup and 62 timed runs. The [two sweeps](../capacity-1798126789998/rounds.jsonl) ran in opposite orders. [Summary](../capacity-1798126789998/summary.json) shows 18.58 completed suites per minute for six submitted jobs, 21.53 for eight and 15.05 for ten. A batch of ten placed the last two behind the same eight-slot limit. The resulting tail includes queue time. The second sweep overlapped the start of the model sessions. No live mission had begun its checks at the end of the sweep. These are batch rates for public suites, not steady-state rates for all grade types. The fastest setting measured was eight. Higher active capacity was not tested.
