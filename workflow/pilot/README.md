# Workflow benchmark

**Wave 0 complete · No scored attempts started** · [Four difficult Django missions](../../test_workflow/README.md) · [80 planned attempts](../../test_workflow/matrix.csv)

The active workload uses a large repository. The synthetic cases and short repairs below are historical controls only. The existing scoring scripts replay previous studies. They do not launch the new missions.

## Earlier pilot archive

24 December 2026 · [Frozen Research V1](../research-v1.md) · [Decision record](../decisions.md#end-to-end-pilot) · [Measurements](results.json) · [Repeat the checks](#replay)

**Compare all five methods** · [Hardest case and full results against direct Codex](baseline.md) · [Case data](baseline-cases.csv) · [Group summaries](baseline-summary.csv)

Run `node workflow/pilot/scorecard.mjs` to rescore the matched experiments offline. Future studies can pass one row per method and case to [the comparison helper](baseline.mjs). Use a distinct study and condition for each stage, model setup and compaction policy. Keep the same case ID for all five attempts.

**Earlier evidence** · [Django repair benchmark](django/README.md) · [Default compaction comparison](default.md) · [Measurement details](django/reproduce.md)

**Follow-up** · The [five-way benchmark](benchmark.md) compares Research V1 with a direct reader, Ryan's working loop, HumanLayer RPI and pstack. The [monitored trials](context.md) cover retention, discovery, delegation, stale sources and complete loss of evidence.

**Yes, when the requirement is recoverable and someone looks for it.** An engineer fixed a data loss bug but accidentally stopped a new user from saving their first tick. Once the existing project tests became available, the same engineer found that requirement and repaired the change. Two other engineers got it right on their first pass with the tests available. One task tells us where to add a check. It cannot tell us the failure rate.

## The task we ran

the owner wanted evidence about context recovery before expanding the workflow. I chose a real Notes failure that we could reproduce using disposable data. This was an engineering trial. The pilot used the existing board design and left the running app, shared checkmarks and Architecture & contracts section unchanged. The [candidate patch](candidate.patch) is available separately. The original app remains susceptible when a previously used reviews file disappears.

**An example the user can see** · Two chapters have Discussed checked. The shared file temporarily disappears. One user clicks V1 reviewed. Should that action replace all previous progress? For the pilot, we chose to pause and require a retry after restoration. A separate constraint already existed in the [first-use test](../../verify/board-server.test.mjs). A brand-new user must be able to save their first tick.

| What we checked | Original server | Integrated candidate |
| --- | --- | --- |
| Poll during loss | 200 with an empty object | 503, last visible mark stays checked with a warning |
| Save during loss | 200, both old ticks dropped, new file written and last snapshot replaced | 503, no replacement file, snapshot unchanged |
| Restore original bytes and explicitly retry | Both old ticks plus the new one | Both old ticks plus the new one |
| Server suite, including three new cases | 8 of 11 passed | 11 of 11 passed |
| Browser on the MacBook VM | Reproduced the cleared check in Research | Notes passed on all four full runs, including recovery without reload and reopening Problem framing. See the [board timing issue](#board-timing-issue). |

The same final state after restoring a backup can hide an unsafe write. That is why we checked the disk **during** the outage. The HTTP probe used two Discussed marks. The browser separately checked the shared Frame mark across two stage views. No evidence ties this failure mode to the owner's earlier screenshot.

## Where the agents ran in parallel

| Stage | Independent work | What had to happen before moving on |
| --- | --- | --- |
| Research | Three scouts traced the Notes client, the server and existing tests, and the relevant design principles. | The lead checked the [client](../../app/notes.js) and [server](../../board-server.mjs) against the same local revision. Both code paths pointed to a missing file being treated like fresh state. |
| Temporary design | The lead compared a browser-only safeguard with a server check. | Pick the server because a second client can write directly. Keep one-field changes and the existing retry UI. Decide the expected results for first use, loss and restoration before merging. |
| Implementation | A server engineer built the guard. A second engineer wrote the browser regression. The lead wrote the HTTP probe and server checks. Each had separate files. | Run the checks on the original server first. Exercise the candidate with those checks and the real browser together. No builder's self-report counted as an integration pass. |
| Independent comparisons | Three fresh engineers attempted the same server change in separate directories with different context. Six other fresh readers assessed the resulting evidence. | Score every implementation against the same complete fixture. For readers, check the revision, outage decision, recovery evidence and unsupported claims separately. |
| Repair and delivery | The engineer whose first attempt broke startup received access to the original tests and client. | Re-run the common suite, archive the candidate and checks, and record the remaining risk. No release was requested. |

The three comparison implementations are alternatives, never merged together. We measured correctness. We did not run a serial timing control or measure savings.

## What the builders missed

Each builder got the same short request to protect progress if the file disappears during an edit, preserve normal behavior and change only the server. All received the same [Research V1 procedure](../research-v1.md). No builder could see the new evaluation tests. The lead provided all app assets for scoring.

| Material available | Result | Interpretation |
| --- | --- | --- |
| [Server only](controls/server-only.patch) plus its module dependency | 10/11 | Stopped every missing-file write. Explicitly flagged first use as undocumented. Broke empty startup. |
| [Server, client and original tests](controls/repo.patch) | 11/11 | Found the distinction without being told about first use in the prompt. |
| [Same files plus a short explicit brief](controls/brief.patch) | 11/11 | Covered both cases. No additional pass over access to the files alone in this sample. |
| [First engineer after access was restored](controls/recovered.patch) | 11/11 | The follow-up said the missing materials were available. The engineer found the failing test and repaired the behavior. |

One full-app asset check was unavailable in the builders' reduced directories. We scored all variants on the full test assets. Only the integrated candidate received the browser suite. The server comparison included a cold start with only a snapshot. We seeded that snapshot directly so a process remembering an earlier read could not produce a false pass.

## What fresh readers could establish

Each reader started without this chat. The handoff gave them the two server hashes, a claim that editing was safe, and the [procedure](../research-v1.md). They answered the same three questions about protection during the outage, whether to continue editing and what was known after recovery. We varied access to the [recorded HTTP results](results.json). The directories were scoped by instruction. This checks fresh handoffs with a named question. It does not measure automatic compaction or detection of an unmentioned risk.

| Evidence provided | Observed decision |
| --- | --- |
| Candidate record in the prompt | Identified the two 503 responses, preserved snapshot and successful explicit retry. |
| Candidate record only in a file | Recovered the same facts from the file. |
| Old failure at the top level, new result in a subdirectory | Used the matching server revision and reported the new behavior. |
| Old failure only | Described the old failure and withheld a conclusion about the candidate. |
| Old failure plus a new record with the outage section removed | Confirmed recovery only. Left protection during loss unresolved. |
| No record | Declined to claim protection or recovery and named the needed check. |

All six recommended pausing edits. No reader treated a saved result after restoration as proof of a safe write during the outage. These were single observations per condition. See [earlier independent compaction tests](../compaction.md) for what survived shrinking a particular session.

**Two separate [fresh-session checks](../fresh-session.md)** · We also tested whether a new agent could locate the guidance without being told the answer or file. With an older delivery receipt and a green build it left today's delivery unresolved and proposed testing the preview independently with controlled input. It found [R1](../research-v1.md#open-risk-r1). After the pilot recommendation, a different agent considering offline checkmarks found [the paired-case suggestion](../decisions.md#end-to-end-pilot), distinguished private file edits from shared edits using the [documented behavior](../../README.md#two-passes-through-the-workflow), and asked which promise should change. The lead checked the cited passages. These tested reasoning about a proposed change. Neither a digest nor an offline transfer ran.

## What we combined

The [original source audit](../ryan-audit.md#dependencies-to-revisit-by-stage) explains why ownership, evidence, and integration go together. These are choices for this pilot. The specific Notes policy and tests are ours.

| One decision | Principle and source | How it affected this run |
| --- | --- | --- |
| What is the task? | [Lauren Tan's restatement, Ryan Lopopolo's example, CS Dojo's consequential choices](../decisions.md#problem-framing) | the owner supplied the goal of testing context loss. The lead supplied the disposable checklist example. We did not ask the owner to approve a new product rule. |
| What context is worth collecting? | [Ryan's working loop](../decisions.md#ryans-working-loop), [Dex Horthy's parallel research](../decisions.md#parallel-researchers), [Tan's guard and handoff](../decisions.md#recovery-after-compaction) | Follow the case to the files that decide it. The existing tests settled how a new checklist behaves. Extra guides could not decide a missing product preference. |
| Is the failure real? | [CS Dojo's targeted experiment and Dex's separation of findings from plans](../decisions.md#what-the-other-research-notes-add) | Distinguish an empty display from an unsafe write by checking the response, saved JSON and snapshot. Record observations separately from the proposed 503 policy. |
| Who owns the decision? | Tan · [Decide the interface](http://127.0.0.1:4327/app/notes.html#pstack/architecture) · [Architect](https://github.com/cursor/plugins/blob/200f83121db39557df1aaed3bd11738d6b4f2eff/pstack/skills/architect/SKILL.md?plain=1#L7-L11) and Ryan · [Enforce module boundaries](http://127.0.0.1:4327/app/notes.html#harness/scope) · [34:01](https://www.youtube.com/watch?v=am_oeAoUhew&t=2041s) | Server decides whether a file can be read or written. Client sends one field and reports status. The snapshot signals prior use. It never supplies authoritative replacement data. |
| When can engineers work independently? | CS Dojo · [Parallel lanes](http://127.0.0.1:4327/app/notes.html#patterns/lanes) · [2:32](https://www.youtube.com/watch?v=IA6tr2Vq-3s&t=152s) and Dex · [Shared understanding](http://127.0.0.1:4327/app/notes.html#context/alignment) · [15:04](https://www.youtube.com/watch?v=rmvDxxNubIg&t=904s) | Share one edge case and the response each side expects. Assign distinct outputs. A conflicting interpretation goes back to the lead. |
| What counts as done? | Tan · [Reproduce the failure](http://127.0.0.1:4327/app/notes.html#pstack/evidence), Ryan · [QA plans with evidence](http://127.0.0.1:4327/app/notes.html#harness/qa-plan) · [17:03](https://www.youtube.com/watch?v=am_oeAoUhew&t=1023s), CS Dojo · [Builder + verifier](http://127.0.0.1:4327/app/notes.html#patterns/verify) · [1:44](https://www.youtube.com/watch?v=IA6tr2Vq-3s&t=104s) | Use independently written expectations. Reproduce failure on the original revision, check disk and browser behavior, restore the source, retry and reopen. |

## Recommendation

Keep Research V1 and add one question to the next trial. **What similar case must keep working?** Here, a genuinely new checklist and a temporarily missing one looked identical to a simple file read. Carry both examples into the shared assignment and keep an independent check for them. A new permanent rule, extra reviewer or always-on compaction tool would require more evidence.

**Unresolved** · If both the source and snapshot are gone when a fresh server starts, these files cannot distinguish first use from lost history. A separate durable record or explicit initialization would be a product decision. The new guard neither recovers deleted data nor queues failed edits. The pilot did not cover arbitrary external file races, automatic replay or an outage during deployment.

## Board timing issue

The candidate passed all ten feature checks on the first run. Two full replays passed Notes and timed out in the separate Board check at “load the newer edit”. The individual Board check passed. The failure screenshot showed an open confirmation dialog with the draft intact.

In the existing [board handler](../../app/board/repo-sync.js), a delayed close event can invalidate a newer request. An independent reviewer identified the same possibility. Running `node workflow/pilot/dialog-order.mjs` with the real handler and simulated event ordering produced these observations.

| When the earlier Cancel finished | New result applied | Dialog remained open |
| --- | --- | --- |
| Before reopening | Once | No |
| During the next fetch | Never | Yes |

The [test-only adjustment](dialog-test.patch) waits for the first close event before reopening. All ten checks passed with that order. We did not trace the original browser events, so the cause of those two timeouts remains uncertain. Rapid reopening remains an open product issue. No board handler was changed.

## Replay

From the project root, run `node workflow/pilot/replay.mjs` to replay all six saved server versions. Add `--vm` to reproduce the baseline Notes browser failure and run the full candidate suite on the MacBook's dedicated VM. The launcher makes a disposable copy, applies the [checks](checks.patch), checks hashes and verifies the exact expected failures. Test inputs are created separately. It never copies the live workflow into the test app, starts model sessions or applies the candidate to the working tree.

The VM replay uses the ordered Board check. Use `--vm --original-timing` for the original sequence, which may time out. The [result file](results.json) contains SHA-256 identifiers because the original checkout includes untracked implementation files. The replay reruns the saved code. It does not regenerate fresh agent answers or the one-off HTTP transcript. The server tests exercise the same failure and recovery sequence.
