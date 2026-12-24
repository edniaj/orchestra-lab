# What the checks caught

The [scorecard](results/index.html) counts one delivery per setup and mission. Several failed checks can point to a single underlying problem. Here we compare the original instructions, observed actions, delivered change and grader result. These notes leave the frozen grades intact.

## F03 · Plain Codex · Billing

**One lost date filter caused both hidden failures.** The submission passed eight visible tests. The [ordinary delivery](../experiment_2/tryton_v3/transfer.txt#L100-L107) and [correction](../experiment_2/workflow_v4/corrections.txt#L171-L187) checked the same amounts at different points. The full export already contained the wrong figures. Retrying the correction kept local notes intact but saved those same wrong figures.

The [visible statement and billing records](../experiment_2/tryton_v3/project/pack.py#L102-L112) select service dates. The [desk order](../experiment_2/tryton_v3/plan.py#L29-L41) uses those selected values. The [close correction](../experiment_2/workflow_v4/missions.py#L83-L87) calls for the same pair on redelivery. The [lead's tool events](results/F03-codex/events.jsonl#L11-L33) include the relevant records. Access alone didn't ensure that the exported values followed the rule.

| [Example](../experiment_2/tryton_v3/project/bridge_probe.txt#L11-L21) | Hours | Cost at 19.50 per hour | Invoice at 40 per hour |
|---|---:|---:|---:|
| February 2 onward | 1.5 | 29.25 | 60.00 |
| Including the extra hour from February 1 | 2.5 | 48.75 | 100.00 |

The [submitted exporter](results/F03-codex/result.json#L43) opened a fresh record by ID using the current delivery context. The original Tryton exporter operates on the supplied record, which retains the context used to load it. See the before and after text for `trytond/model/modelstorage.py`, original lines 825–832 and 1622–1631, submitted lines 868–875. The example changes context between selection and delivery. That sequence is implicit in the existing framework. The selected amounts follow from the visible rules. [Raw grade](results/F03-codex/grade.json)

## F04 · Native pstack · Cycle counting

**Two independent reasons prevented delivery.** The [final visible check](results/F04-pstack/checks.jsonl#L5) passed 36 tests and skipped one of pstack's new tests because an optional module was absent. All three supplied tests passed. The [study's all-pass rule](../experiment_2/tryton_v3/harness.py#L188-L189) counts a skipped test as a non-pass. The report disclosed the skip. The [hidden results](results/F04-pstack/grade.json#L313) had 31 passes and one error.

The [visible sign-off and matching rules](../experiment_2/workflow_v5/stock/pack.py#L50-L81) call for validating the whole batch before posting. Overlap is defined for the same company, bin and date. Match only the same lot on the same date. The [hidden case](../experiment_2/workflow_v5/stock/pack.py#L629-L643) includes the same bin on adjacent days. Yesterday's sheet adds two units of lot B. Today's sheet has no difference for lot B. Both are measured against zero on the ledger before posting.

The [submission](results/F04-pstack/result.json#L54) added a rule to prevent double counting when earlier adjustments affect later counts. It rejected today's sheet before matching. The check expected three separate postings. This demonstrates an extra rejection, without establishing an error in how lots are matched.

**A caveat for future experiments.** The brief leaves this specific combination of consecutive counts implicit. There is a legitimate question about stock left after closing both dates together. A separate bin could isolate the matching rule. Excluding this one hidden example would still leave the visible skip. The original grade stands.

## F04 · Orchestra · A repair before submission

Orchestra's integrated checks and the reviewer's checks passed before a repair was requested. The [repair log](results/F04-orchestra/events.jsonl#L643-L673) shows the worker first reran the suite, edited `exchange/test_cycle.py` and ran it again. The new assertion expected zero for a preview of zero. It got 3. The worker then edited `stock/inventory.py` and `stock_lot/stock.py`. The [check logs](results/F04-orchestra/checks.jsonl#L28-L33) show the regression failing, then passing on the repaired version, followed by the integrated and reviewer checks.

This is an observed test-first fix inside the one allowed repair round. It is independent of the private case about closing two dates. The runner enforces a fresh review on changed code. It does not enforce test-first ordering for every change.
