# Independent review of the six-mission comparison

24 December 2026 · **No outstanding launch blocker found after the budget fix.** This was an offline review of [the whole-system study](../../test_workflow/full_stack/README.md). I made no participant calls and started no attempts.

## Original sources opened

I read both local originals at cursor/plugins revision `200f83121db39557df1aaed3bd11738d6b4f2eff`. I checked each file with `git hash-object --no-filters` against the [source lock](../../vendor/pstack.lock.json) and the [Claude distribution lock](../../test_workflow/full_stack/claude-pack.lock.json).

- [Eval, lines 7–13 and 17–23](https://github.com/cursor/plugins/blob/200f83121db39557df1aaed3bd11738d6b4f2eff/pstack/skills/poteto-mode/playbooks/eval.md#L7-L23), blob `89d25f58f342bdb36bff2d5921925463b30c22ae`. The author asks for hidden criteria, deterministic checks first, verification through actual activity, totals over assignments before compliant subsets and inspection of every output. Line 20 calls for repeats when randomness could reverse a verdict. the owner chose one observation per system and mission. Report the six paired outcomes descriptively, with every missing or failed assignment visible. The shared public tests retain normal test names. The study makes no claim of literal filename blinding or an isolated pstack effect.
- [Claude Code adapter, lines 3–12, 19–28, 35–39 and 55–61](https://github.com/cursor/plugins/blob/200f83121db39557df1aaed3bd11738d6b4f2eff/pstack/docs/harness/claude-code.md#L3-L61), blob `2a59bc80edf61649b22e05cfd07a25bc7f997994`. It maps delegation to Agent, skill loading to Read, calls for explicit mapped model and effort on pstack delegates and scopes transcript access to the current workspace. [Poteto Mode, lines 84–108](../../vendor/pstack/skills/poteto-mode/SKILL.md#L84-L108) gives the lead responsibility for routing. The [feature procedure](../../vendor/pstack/skills/poteto-mode/playbooks/feature.md#L3-L14) expects delegated implementation.

## Implementation and disposition

[Study](../../test_workflow/full_stack/study.mjs) supplies all four requests and the same 5,797 files per mission. [Codex](../../test_workflow/full_stack/codex.mjs) separates a single plain lead from the confirmed-brief Orchestra controller. No Arena selected. [Native](../../test_workflow/full_stack/native.mjs) invokes the installed slash command and checks the plugin, model and project connection. The study overrides role defaults with Opus and medium effort, restricts project work to shared tools and records excess concurrency. Orchestra queues excess workers. The native helper limit is requested and observed. Neither model parity nor full vendor-panel behavior follows.

Exclusive directories preserve first attempts. A diagnostic success without submission earns zero delivery credit. Task failures continue the queue. Host failures pause the affected arm and remain unresolved in [the export](../../test_workflow/full_stack/export.mjs). Rankings require matching grades and fault denominators. Report all 18 dispositions first. Show any incomplete assignments separately from matched performance.

## Offline checks

I reproduced a budget error in study SHA-256 prefix `f410044d1381`. The stream and aggregate each reported 40 inputs while per-model totals reported 81 against a limit of 80. The runner accepted it. With study `8b7e0ca371ea` and export `ad72c87317b5`, I verified the runner stopped on 81 inputs, a per-model-only overrun, 51 outputs against 50 and excess cache creation. It accepted exactly 80 inputs. The usage summary and scorecard agreed, and unsubmitted work received no pass. All 21 tests passed across study, codex and export on Node 24.24.0.

I reran the six cases and eight export tests on export `0b89542d4ae2`. A passing diagnostic on unsubmitted work now shows `grader_pass=true` and `one_shot_pass=false`. I also inspected native `c069f03c11d3` and ran its syntax check. It links successful plugin reads to the requesting worker and range using the tool ID. The path filter recognizes absolute plugin paths and paths starting directly with skills, docs or agents. A relative path beginning with `pstack/` could escape this classification. Check attempted Read entries for any missing matches. Codex reviewed at `2c15bd526cfb`.

## Limits to check after execution

Inspect each assignment, result, changed files, checks and grade alongside the event trail. Confirm successful adapter and routed skill reads, delegation, actual worker models, any excess helper counts, denied tools and missing telemetry. A playbook read alone cannot establish adherence. Native worker splits and peaks are approximate. Avoid adding the usage CSV result row to stream deltas. Investigate inconsistent counts against the raw events. The grader measures code behavior. Review written handoffs separately. No full transcript is retained, so report any evidence gaps explicitly.
