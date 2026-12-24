# What the 31 Notes lessons change in Orchestra

24 December 2026 · [Stage index](../../app/workflow-principles.js) · [Decision record and primary passages](../decisions.md#committee-decisions) · [Runbook](../implementation.md)

The index contains 36 entries for 31 distinct chapters. Each chapter appears once below, with both stages named where it recurs. [Notes](../../orchestra/notes.mjs) supplies excerpts to the [role prompts](../../orchestra/agents.mjs) for framing, planning, building and verification. Research has one separately loaded assignment. Support describes behavior across stages. [Run records](../../orchestra/records.mjs) save all six lists even when a step is optional.

**Automatic** means the host performs the stated action or checks a condition. **Guidance** leaves the judgment to the agent. **Conditional** identifies the trigger. The last column gives ways to expose missed behavior, including proposed checks. These findings do not change [V1 review marks](../reviews.json).

## Framing and Research

[Framing decision](../decisions.md#problem-framing) · [CLI](../../orchestra.mjs) · [Brief validation](../../orchestra/contract.mjs) · [Research assignment](../research.md) · [Prompt test](../../verify/research.test.mjs)

| Notes and author | Where it applies | Dependency and failure check |
| --- | --- | --- |
| [pstack/restate](http://127.0.0.1:4327/app/notes.html#pstack/restate) · Lauren Tan | **Conditional** · `frame` asks for the goal, motivation and constraints using only request and corrections. **Automatic** · `run` requires confirmation. | A confirmed brief can skip `frame`. Check that the owner recognized the intended goal. A flag alone cannot prove agreement. |
| [pstack/frame](http://127.0.0.1:4327/app/notes.html#pstack/frame) · Lauren Tan | **Guidance** · Framing keeps only Phase A’s observable definition of done. | Compare the proposed result with what the user should see. The other four source checks are retired from this workflow. |
| [harness/sequence](http://127.0.0.1:4327/app/notes.html#harness/sequence) · Ryan Lopopolo | **Automatic** · At least one case before investigation. **Guidance** · Agree on a testable outcome before design. | A vague case passes text validation. Ask what changes after a duplicate refund request and count actual credits. |
| [vibe/architecture](http://127.0.0.1:4327/app/notes.html#vibe/architecture) · CS Dojo / YK | **Guidance** · Framing and planning surface decisions shared by several callers. | Compare one example where competing business rules disagree, such as a recurring appointment over a clock change. The owner settles intent. |
| [context/judgment](http://127.0.0.1:4327/app/notes.html#context/judgment) · Dex Horthy | **Guidance** · Mark assumptions in framing and name evidence that would change the plan. **Automatic** · A reported owner decision blocks progress. | The agent must recognize ambiguity. Check for a dependency that defeats the plan. There is no mandatory human design review. |
| [pstack/guard](http://127.0.0.1:4327/app/notes.html#pstack/guard) · Lauren Tan | **Automatic** · Research uses `buildResearchPrompt` and hands the lead reply to planning. Support keeps helper chats separate. **Conditional** · The lead may delegate up to three read-only jobs per batch on one snapshot. | Check scope, method, location, revision and contradictions in the findings. The host tags revision and shortens long replies. The lead judges coverage and can miss an exception. |

## Architecture, contracts and assignments

[Architecture passages](../decisions.md#architecture--contracts) · [Ryan’s dependency audit](../ryan-audit.md#dependencies-to-revisit-by-stage) · [Plan validation](../../orchestra/contract.mjs) · [Arena](../../orchestra/arena.mjs)

| Notes and author | Where it applies | Dependency and failure check |
| --- | --- | --- |
| [harness/scope](http://127.0.0.1:4327/app/notes.html#harness/scope) · Ryan Lopopolo | **Guidance** · The planner names an authoritative owner and public operation. | Trace both consumers to that operation. Only a project import check or review can detect callers reaching private code. |
| [poteto/architecture](http://127.0.0.1:4327/app/notes.html#poteto/architecture) · Lauren Tan | **Conditional** · Where processes already exist, share message definitions and keep private implementation with its owner. | Check the actual imports on each side. File ownership alone cannot enforce a process boundary. |
| [patterns/lanes](http://127.0.0.1:4327/app/notes.html#patterns/lanes) · CS Dojo / YK | **Automatic** · `validatePlan` checks distinct write paths, cases, check indices and acyclic dependencies. Ready tasks run together. | The planner must declare actual dependencies. Run a shared example through both consumers to expose incompatible meanings or missing order. |
| [context/leverage](http://127.0.0.1:4327/app/notes.html#context/leverage) · Dex Horthy | **Guidance** · Check the assumption with the greatest downstream impact before splitting. | A nonempty assumption passes validation. Trace a counterexample such as a permission change while a write waits. |
| [pstack/architecture](http://127.0.0.1:4327/app/notes.html#pstack/architecture) · Lauren Tan | **Conditional** · Compare ownership and caller burden for a design choice. **Automatic** · Accept two options or an empty list. | Inspect alternatives against a shared input and exact result. The planner can overlook a choice and return an empty list. |
| [patterns/choose](http://127.0.0.1:4327/app/notes.html#patterns/choose) · CS Dojo / YK | **Guidance** · Keep simple work together. **Conditional** · Owner-selected Arena compares candidate plans. | Inspect whether a split adds independent work. Check dropouts and the skipped cross-vendor judge in Arena. Competing implementations do not run. |
| [parallel/planning](http://127.0.0.1:4327/app/notes.html#parallel/planning) · Boris Cherny | **Automatic** · Validate a common plan before building. **Conditional** · Arena adds a fresh plan reviewer. | Ordinary validation checks structure. Compare caller and producer expectations for an empty result. A mismatch can survive validation. |
| [patterns/verbatim](http://127.0.0.1:4327/app/notes.html#patterns/verbatim) · CS Dojo / YK | **Automatic** · Planning and building use `owner` and `delivery`. Each assignment follows the preserved request, corrections, cases and checks. Helpers and verification also receive them. | Compare prompts against the brief, including a late exception. Conversation omitted from the brief cannot be recovered here. |

## Building and integration

[Controller](../../orchestra/run.mjs) · [File tools](../../orchestra/tools.mjs) · [Check launcher](../../orchestra/checks.mjs) · [Controller tests](../../orchestra/run.test.mjs)

| Notes and author | Where it applies | Dependency and failure check |
| --- | --- | --- |
| [parallel/worktrees](http://127.0.0.1:4327/app/notes.html#parallel/worktrees) · Boris Cherny | **Automatic** · Private in-memory copies, assigned writes and disposable check directories. A blocked builder withholds the group. | Compare sibling reads and verify merged behavior. No Git branches are created. External resources such as shared databases need separate isolation. |
| [parallel/run](http://127.0.0.1:4327/app/notes.html#parallel/run) · Boris Cherny | **Automatic** · The host checks completed assignments and runs every approved command on the combined candidate. | A worker failure can depend on unfinished siblings. Inspect integrated output from the real entry point. Parser tests alone miss packaging errors. |
| [poteto/driver](http://127.0.0.1:4327/app/notes.html#poteto/driver) · Lauren Tan | **Automatic** · `runCheck` replays owner-supplied commands in fresh trees. Agents can request reruns. | The project must provide a self-contained driver. Check its observations, dependencies and exit status. There is no automatic browser driver. |
| [pstack/evidence](http://127.0.0.1:4327/app/notes.html#pstack/evidence) · Lauren Tan | **Conditional guidance** · For a small reproducible defect, establish why it fails before the fix. | Compare the failing assertion and repaired result. Setup failures count for little. A new test needs an explicit before-fix run. Features need no failing baseline. |
| [harness/qa-plan](http://127.0.0.1:4327/app/notes.html#harness/qa-plan) · Ryan Lopopolo | **Guidance** · Builders and verifiers tie observations to outcomes. **Automatic** · Verification requires evidence text for each case. | Check identity and persistence after reopening. A visible image alone misses lost data. Evidence quality depends on the reviewer and approved checks. |
| [manual/baseline](http://127.0.0.1:4327/app/notes.html#manual/baseline) · Simon Willison | **Automatic** · After planning, run every approved command on the original snapshot before edits. | Compare failing test names before and after. Equal counts can hide swapped failures. A pre-existing failure still blocks delivery if it persists. |

## Verification, repair and delivery

[Verification instructions](../../orchestra/agents.mjs) · [Verdict](../../orchestra/contract.mjs) · [Repair loop](../../orchestra/run.mjs) · [Snapshot and patch replay](../../orchestra/snapshot.mjs)

| Notes and author | Where it applies | Dependency and failure check |
| --- | --- | --- |
| [patterns/verify](http://127.0.0.1:4327/app/notes.html#patterns/verify) · CS Dojo / YK | **Automatic** · A fresh read-only verifier gets the brief, owners, changes and results. Approval requires a read of each existing side of every changed file. Builder explanations stay separate. | The host rejects missing reads and reads past the end. A valid range can still miss the changed assertion. Compare the relevant lines in both versions. |
| [patterns/team](http://127.0.0.1:4327/app/notes.html#patterns/team) · CS Dojo / YK | **Conditional** · A finding, valid owner and remaining retry budget permit repair. A changed candidate gets full checks and fresh verification. | Inspect review history for the same failure recurring. The host blocks unchanged repairs and exhausted budgets. It cannot infer that intent needs revisiting. |
| [poteto/contract](http://127.0.0.1:4327/app/notes.html#poteto/contract) · Local discussion | **Automatic** · Confirm cases up front, assign every case in planning and require ordered verdicts. The planner also receives this verification excerpt. | Compare expected behavior on both allowed and forbidden paths. Missing product cases and weakened assertions can escape structural checks. |
| [poteto/regression](http://127.0.0.1:4327/app/notes.html#poteto/regression) · Local discussion | **Automatic** · Rerun the approved suite on every integrated revision. A recorded integrated or reviewer failure persists for those bytes across resume. | Compare check IDs and revisions. A lost reviewer check blocks delivery. Future briefs must still include the regression command. |
| [poteto/handoff](http://127.0.0.1:4327/app/notes.html#poteto/handoff) · Local discussion | **Automatic** · Bind checks to a content digest, replay the patch, check source drift and record the delivered patch checksum. | Match paths and bytes again at application time. File modes and ignored inputs fall outside the digest. Delivery ends at a patch. |
| [poteto/runtime](http://127.0.0.1:4327/app/notes.html#poteto/runtime) · Lauren Tan | **Conditional** · Runtime verification depends on approved commands exercising the actual application. | Check a target action and a neighboring case that must remain unchanged. If the environment cannot expose either result, the reviewer should report the gap. |

## Support across stages

[Transport](../../test_workflow/runner/transport.mjs) · [Skills](../../orchestra/skills.mjs) · [Records](../../orchestra/records.mjs) · [Context decision](../decisions.md#skills-and-handoffs)

| Notes and author | Where it applies | Dependency and failure check |
| --- | --- | --- |
| [context/isolation](http://127.0.0.1:4327/app/notes.html#context/isolation) · Dex Horthy | **Automatic** · Separate ephemeral threads receive scoped handoffs. Helpers run only when requested. | Reopen the cited source if a short answer omits a decisive branch. Isolation still consumes helper input. |
| [context/budget](http://127.0.0.1:4327/app/notes.html#context/budget) · Dex Horthy | **Automatic** · Bound tool output and record usage when available. Codex manages compaction. | Inspect truncation markers, usage and meter issues. The 40% example triggers nothing. Checkpoints support restart and cannot demonstrate retention through compaction. |
| [skills/discovery](http://127.0.0.1:4327/app/notes.html#skills/discovery) · Barry Zhang and Mahesh Murag | **Automatic** · Project descriptions come from the base snapshot. **Conditional** · Planning, building and verification can request pinned references. Selected guidance and Arena’s role-specific dependencies load directly. | Check paths, revision and available tools. The index is capped. Benny guides are reference-only. Reading a procedure cannot authorize actions or demonstrate execution. |
| [evals/trace](http://127.0.0.1:4327/app/notes.html#evals/trace) · Hamel Husain and Shreya Shankar | **Automatic** · `state.json`, `events.jsonl` and `checks.jsonl` connect brief, stages, workers, revisions, bounded results and verdict. | Match session, worker and revision after restarts. Tool metadata omits full responses. Truncated evidence may be unrecoverable. |
| [poteto/tokens](http://127.0.0.1:4327/app/notes.html#poteto/tokens) · Lauren Tan | **Automatic** · Reserve a distinct verification session and rerun checks after repairs. | Review usage and which faults were caught. There is no token quota, fixed percentage or guarantee of enough account capacity. |

## Remaining gaps

1. **A passing report can overstate coverage.** The host checks file reads, case records and command results. A weak command or changed assertion can still leave the user’s outcome untested. Compare a known bad output with the claimed evidence for that case.
2. **The plan can be internally consistent and wrong.** A valid graph can omit a dependency. Compare both sides of an interface using one example that distinguishes the two interpretations. The ordinary planner owns that judgment.
3. **Some evidence cannot be reconstructed.** Helper summaries and bounded logs can lose decisive details. Check the cited source at the same revision. If the observation is gone, the claim remains open.

The [recorded integration fixtures](../decisions.md#committee-decisions) demonstrate small runs. The [Research comparison](../decisions.md#research) covers a different harness. Neither establishes the effect of an individual lesson or the reliability of the whole runner at scale.
