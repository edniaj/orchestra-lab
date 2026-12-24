# Orchestra audit · 24 December 2026

**The first review found release blockers. The repaired runner and study passed the checks below.** The last decision to proceed belongs to the lead. Claude's review records capture issues at the revisions it saw. No blanket approval is implied.

**Order of events, local time (UTC+8).** The last pre-launch edits to the controller, file inspection and run records were at 22:06:15. The offline suite finished at 22:06:49. The [study protocol](../../test_workflow/full_stack/results/protocol.json) recorded the hashes at 22:07:02 before the first assignment. The [record verifier](../../test_workflow/full_stack/verify_records.mjs) compares the checkout to those hashes. Failures of a submitted solution remain in this comparison.

[Runbook](../implementation.md) · [Decisions](../decisions.md#independent-implementation-audit) · [Original principles](http://127.0.0.1:4327/app/board.html#orchestra-og) · [Working flow](http://127.0.0.1:4327/app/board.html#orchestra) · [Separate live study](../../test_workflow/full_stack/README.md)

## What was reviewed

The first round examined our implementation. A second set of reviewers opened first-party material, checked prerequisites and separated direct implementations from local adaptations. The [crosswalk](principles.md) covers 36 stage references to 31 distinct Notes chapters. The original author is credited only for the work the source actually supports.

| Source review | Evidence and scope |
|---|---|
| [Lauren Tan](upstream-lauren.md) | Five pstack procedures, four talk examples and three ideas from the local discussion. The latter three are ours. Compare the Cursor and official Claude builds separately. |
| [Ryan Lopopolo](upstream-ryan.md) | Observable behavior, module boundaries, QA evidence and the fresh-session check. No new Ryan research routine. |
| [CS Dojo and Boris Cherny](upstream-parallel.md) | Original talks and published descriptions of parallel work. Private implementations were unavailable. |
| [Dex Horthy](upstream-dex.md) | Original commands, handoffs and design review. Codex handles compaction. |
| [Simon Willison, Barry Zhang and Mahesh Murag, Hamel Husain and Shreya Shankar](upstream-support.md) | Personal tool use, skill discovery and evaluation evidence. |

**Claude participation.** The [first panel](opus.json) and [recheck](opus-recheck.json) raised implementation and measurement issues. Five isolated Opus 5.6 Max reviews then each read two original files as well as local evidence. See [Arena](opus-source-arena.json), [context](opus-source-context.json), [guidance](opus-source-guidance.json), [recovery](opus-source-post-recovery.json) and [study controls](opus-source-post-controls.json). Their source URLs, hashes, read records and findings are preserved. The verified field refers to source access. Independent [runner](post-runner.md) and [study](post-bench.md) reviewers reproduced specific failures and retested repairs. Those write-ups identify the revisions they checked. Later edits went through the offline suite.

## Findings and disposition

| Risk observed | Resolution and evidence |
|---|---|
| A builder could ask for a decision, a sibling could crash and a restart could lose the blocker. Conflicting JSON keys could hide a failure. | [Save the blocker](../../orchestra/run.mjs) before the group finishes. [Reject duplicate or incomplete decisions](../../orchestra/contract.mjs). [Handoff cases](../../orchestra/handoff.test.mjs) include a failed combined result despite separate green checks. |
| A plan could omit a test owner. An unrelated example could become a requirement. A verifier might receive too little context. | [Role instructions](../../orchestra/agents.mjs) align with the accepted option formats, request owners for tests and include the contract, assumption and file owners in review. Unresolved intent stops work. A confirmed brief can proceed without repeated owner approval. |
| A verifier could claim success without opening edited lines. A retry or restart could conceal a failure. | [Check actual read coverage](../../orchestra/inspection.mjs) on both sides when available. Keep nonzero results for that entire snapshot, including timeouts. An interrupted reviewer check blocks delivery. After repair, recheck all cases and identify prior nonpassing case IDs. Unreadable bytes and uninspectable long lines block approval. |
| A patch might differ from tested files or outlive an interrupted delivery. | [Replay and compare](../../orchestra/snapshot.mjs) the generated patch. [Isolate unconfirmed patch files](../../orchestra/records.mjs) during recovery. Only a delivered state counts. Preserve the single-writer lock after a hard kill until an operator verifies the process is gone. |
| Optional skill dependencies could be missing or only reach one candidate. | [Inventory and routing](skills.md) cover all 60 main skills, 22 playbooks and two profiles. Arena gets a dedicated planning path. Its roles receive dependencies and selected plan guidance. The other 59 skills supply instructions. The three Benny guides are reference-only. Reading instructions grants no tools. |
| A fresh answer could be credited to guidance without evidence. | [Trial procedure](../fresh-session.md) separates a correct decision, observed retrieval and a causal comparison. See the [actual trial and its limits](../decisions.md#what-the-source-reviewers-changed). |
| A discarded submission, an outage or a fourth helper could change the score unfairly. | [Study controller](../../test_workflow/full_stack/study.mjs) preserves complete submissions through cleanup, retries a result write once, separates infrastructure problems and requires submission for credit. Requested effort is medium. [Native host](../../test_workflow/full_stack/native.mjs) records deviations. Failures stay in the study. |
| Partial usage and delayed reporting could hide budget overruns. | Check stream and final per-model totals including caches. [Export](../../test_workflow/full_stack/export.mjs) keeps diagnostic passes separate and compares matched missions. Native worker estimates can disagree with the final totals. No full transcripts are retained, which limits behavioral review. |

## Reproduce the checks

Run `node workflow/audit/check.mjs` in the project root with Node 24 on the development PC. The offline suite excludes live agents. The pre-launch run recorded **129 passed, 0 failed, 2 opt-in archive checks skipped**. Both archive checks also passed separately with replay enabled, covering the stock fixture's 16 seeded faults and rejection of missing regression evidence on cycle counting. The [inventory check](skills.mjs) verified 643 locked files and 329 local Markdown targets. It exercised 177 role selections and five Arena prompts with a fake client. The official [Claude package](../../test_workflow/full_stack/claude-pack.mjs) was also checked against its pinned Git tree.

The [recovery test](../../orchestra/recovery.test.mjs) adapts the comparison in [Noodle's recovery suite](https://github.com/poteto/noodle/blob/82d2921c52370f23f29086de81ccfb600939c037/internal/integration/resilience_test.go#L54-L95). It compares nine saved interruption points with an uninterrupted run, including final state, patch, dispatches and checks. Eight unfinished states must resume. The completed ninth must reject a duplicate delivery. The [record tests](../../orchestra/records.test.mjs) include a process exiting with a lock. These tests use real files and scripted agent replies. They cannot prove recovery at every instant.

For Lauren's own components, six unchanged [pstack statechart suites](https://github.com/cursor/plugins/tree/200f83121db39557df1aaed3bd11738d6b4f2eff/pstack/skills/statechart/scripts/test) passed 101 of 101 tests on the MacBook. Windows passed 100 of 101 because a path assertion expects forward slashes. We left the upstream fixture unchanged. Noodle is a separate project. We used its test design without treating either project's tests as proof of Orchestra's behavior.

A separate live [disposable fixture](../../orchestra/live.test.mjs) went through two-candidate Arena planning, repair of a counting error, independent checks and patch replay. The source checkout stayed intact. Local record `~/.orchestra/runs/run-SYPnBR`. Later edge-case repairs were checked offline. The six-mission comparison uses ordinary planning without Arena. It checks performance under its own constraints.

The two editable sheets also passed a fit and clipping check on the dedicated Mac VM. All ten checks in `node verify.mjs all` passed after a Notes header spacing fix. No sequential V1 review was recorded.
