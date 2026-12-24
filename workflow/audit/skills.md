# Which pstack procedures can Orchestra run?

**Only Arena has a dedicated workflow, and only for plans.** Of the 60 main skills, 59 supply instructions to one role at a time. Three more files are guides for the dormant Benny automation. An agent can read them. Orchestra rejects them as selections. The 22 Poteto playbooks, two agent profiles and bundled scripts are supporting files. None registers a new command by being read.

[Lauren Tan’s router in Notes](http://127.0.0.1:4327/app/notes.html#pstack/router) · [Barry Zhang and Mahesh Murag on loading skills](http://127.0.0.1:4327/app/notes.html#skills/discovery) · [Skills decision](../decisions.md#skills-and-handoffs) · [Runbook](../implementation.md#choose-a-skill) · [Pinned package](../../vendor/pstack.lock.json)

## What was checked

Run `node workflow/audit/skills.mjs` from this checkout. This [offline check](skills.mjs) compares the inventory below to pstack 0.15.51 at `200f83121db39557df1aaed3bd11738d6b4f2eff`. It checks all 643 locked files, reassembles all 636 readable texts, verifies that seven images are rejected as text, and resolves 329 relative Markdown link targets in the package.

The check uses Orchestra’s actual lookup and routing functions with a fake client and no target skills. It tests discovery with no selection, each of 59 guidance files in three roles, all five Arena prompts, Benny rejection and Research tool isolation. No external tools, vendor scripts, models or benchmarks run. This establishes availability and routing. Following an instruction correctly requires separate evidence.

The [Cursor manifest](../../vendor/pstack/.cursor-plugin/plugin.json) registers `skills/` and `agents/`. The [Claude Code adapter](../../vendor/pstack/docs/harness/claude-code.md) maps names, tools, model choices, paths and skipped operations for another runtime. Orchestra uses neither plugin runtime. Comparing local file hashes with the lock does not independently authenticate the upstream repository, file permissions or external dependencies.

## How instructions reach a role

- [CLI](../../orchestra.mjs) · `node orchestra.mjs skills` lists the catalog. `node orchestra.mjs skills NAME` prints one file offline. Only `/arena` is a top-level slash command. A request beginning with a main skill name after a slash selects one procedure. `/tdd` selects build, `/interrogate` verification and the others planning. Unknown slash words are ordinary request text. Explicit unknown names under `brief.skills` fail. Later mentions and project files cannot dispatch an adapter. Raw request text still travels to other roles.
- [Lookup](../../orchestra/skills.mjs) · Explicit `skills.plan`, `skills.build` and `skills.verify` lists are merged with the leading request selection and deduplicated within each stage. Every ordinary selection inserts its complete file in the role’s instructions. Other procedures can be looked up by keyword or folder prefix, then read by exact pinned path. Tool descriptions show up to 128 characters of each result. File pages use 12,000 UTF-16 units. Only `setup-pstack` lacks the source’s manual flag. Orchestra has no automatic model setup. An instruction to follow a referenced skill does not dispatch another job.
- [Role tools](../../orchestra/agents.mjs) · Framing has no tools. [Research](../research.md) receives the agreed assignment, a project index and read-only project tools. Only the lead can delegate one to three read-only jobs per call. The [index](../../orchestra/notes.mjs) reads the target’s root `AGENTS.md` and at most 60 target `SKILL.md` descriptors. Target files use `read_file`. The lead and helpers have no vendor lookup tools. This remains a [research adaptation](../decisions.md#research), with no native Swarm coordinator.
- [Planning, building and verification](../../orchestra/tools.mjs) · Every planning session, builder, repair worker and verifier has `list_skills` and `read_skill` regardless of the target. Planning is read-only. Builders can edit assigned files and run assigned checks. Verification can inspect originals and repeat approved checks. [The controller](../../orchestra/run.mjs) requires a changed patch for delivery. A request for an explanation, prompt rewrite or status alone conflicts with that outcome.
- [Execution boundary](../../orchestra/checks.mjs) · No role receives an unrestricted shell, browser, outside accounts, Git history or a general agent launcher. Approved commands can run candidate code, including edited tests, in a temporary checkout. Use trusted, secret-free projects and inspect changed checks. A procedure can neither grant further permissions nor waive owner confirmation, scope or the repair budget. In particular, Poteto’s external-action advice does not authorize messages, deployments or spending.
- [Evidence](../../orchestra/records.mjs) · The brief in `state.json` records the request. A worker event with `selected`, `dependencies` and `packRevision` records which files went into its instructions. A successful `read_skill` proves a text response. Neither proves full reading, use, delegated work or execution. Match each check ID to its command in the brief, revision and result in the log, then compare the verifier’s case evidence to the observed behavior. There is no general machine check that every conditional dependency was used or every skipped step disclosed.

## Which Arena phases run

[Source phases A–F](../../vendor/pstack/skills/arena/SKILL.md#L9-L48) · [Orchestra adapter](../../orchestra/arena.mjs) · [Offline tests](../../orchestra/arena.test.mjs) · [CS Dojo’s Best of N](http://127.0.0.1:4327/app/notes.html#patterns/best-of-n)

| Source requirement | Orchestra implementation and limit |
|---|---|
| Frame and fan out | The host records six phases. A fresh session privately sets three to six distinct criteria. Two Codex candidates see the same task and provide separate in-memory drafts with rationales. Their roles receive the shared-state leaf and other selected planning guidance. No Cursor model rule, cloud runners, worktrees or implementation bakeoff. |
| Judge | The comparison records the skipped cross-vendor judge. One empty reply leaves a single candidate. Two empty replies, a blocked draft or a malformed plan stop selection. A transport error is distinct from a dropout. |
| Pick and graft | The picker receives complete drafts, the rubric, the source’s D–E section, and the laziness and redesign leaves. It chooses a base, scores every surviving draft, and explains convergence, grafts and rejections. The host validates the structure and source labels. The reasoning still needs review. |
| Verify | An independent Codex session receives the synthesized plan and the proof principle. It must supply a verdict and evidence. Divergence or failed review can stop the run. The native return to framing or grafting is not automatic. Code verification follows separately after implementation. |

## Skill inventory

Every row links to the original file. The middle column identifies the closest use within a confirmed patch or the boundary that stops it. Only the row marked **Adapter** starts its own workflow. The other main rows are guidance even when the source calls for actions. Conditions in the right column describe when the source requires another procedure or tool. The runner does not recursively activate those procedures.

### Planning, implementation and evidence

| Source | Fit | Required evidence or missing dependency |
|---|---|---|
| [architect](../../vendor/pstack/skills/architect/SKILL.md) | Plan shape and ownership | Trace consumers and compare two shapes. Large or contested designs call Arena. Selecting Architect alone leaves one planner. |
| [arena](../../vendor/pstack/skills/arena/SKILL.md) | **Adapter** for plans | The source names Poteto for models and four leaves for isolation, tie-breaking, redesign and proof. See phase limits above. |
| [benchmark-checklist](../../vendor/pstack/skills/benchmark-checklist/SKILL.md) | Verify measured claims | Needs repeated alternating trials, a profile, counts and end-to-end evidence. An ordinary test exit cannot establish a speedup. |
| [blast-radius](../../vendor/pstack/skills/blast-radius/SKILL.md) | Build or verify collateral effects | Needs a runnable probe of the decisive assumption. A wide change calls for multi-model Arena analysis beyond this adapter. |
| [correct](../../vendor/pstack/skills/correct/SKILL.md) | Partial build guidance | Needs two historical mistakes, review and revert history, failing controls, local and CI proof and separate commits. The snapshot alone lacks this record. |
| [create-formal-verification-skill](../../vendor/pstack/skills/create-formal-verification-skill/SKILL.md) | Conditional build | Needs a project skill, a reproducible checker, a deliberate break and a clean rerun. TLA+ outputs route to statechart. A generated skill stays in the candidate. |
| [create-verification-skill](../../vendor/pstack/skills/create-verification-skill/SKILL.md) | Conditional build | Needs a project driver, a feature map, launch, diagnosis, real interaction, evidence and cleanup. The [map examples](../../vendor/pstack/skills/create-verification-skill/references/feature-map-example/README.md) are templates. A self-contained approved check must supply runtime access. |
| [figure-it-out](../../vendor/pstack/skills/figure-it-out/SKILL.md) | Partial planning | Requires Poteto principles, a task list, a benchmark or baseline, a judge, and show-me-your-work. One-way designs call Architect, which may need Arena. No automatic iteration or audit reviewer. |
| [interrogate](../../vendor/pstack/skills/interrogate/SKILL.md) | Partial verification | Requires in-your-own-words, Arena A3–4, B and F, isolated adversaries, repro commands and reruns. One verifier can repeat approved checks. It cannot spawn adversaries. C–E are intentionally omitted upstream. |
| [maintain-formal-verification-skill](../../vendor/pstack/skills/maintain-formal-verification-skill/SKILL.md) | Partial build guidance | Needs the existing verify procedure, its last sync commit, change history, checker reruns and counterexample review. Without one, the source points to create-formal-verification-skill. |
| [maintain-verification-skill](../../vendor/pstack/skills/maintain-verification-skill/SKILL.md) | Partial build guidance | Needs an existing app driver and feature map, a reader per feature, one live coordinator and a PR if corrected. Creation is a separate route. |
| [no-comments](../../vendor/pstack/skills/no-comments/SKILL.md) | No native review | Needs [Comment Sicko](../../vendor/pstack/agents/comment-sicko.md), a separate diff audit, why on ambiguous constraints, Architect for reshaping, root-cause and redesign leaves, and approvals for encodings. Never infer permission to remove safeguards. |
| [no-prose](../../vendor/pstack/skills/no-prose/SKILL.md) | No blinded evaluation | Requires encode-lessons-in-structure, the Eval playbook, three isolated replicates per condition, transcript inspection, an outside judge and a predeclared deletion rule. No benchmark or pruning follows from lookup. |
| [poteto-mode](../../vendor/pstack/skills/poteto-mode/SKILL.md) | Read the router | Requires one of 22 playbooks or figure-it-out, a task list, applicable leaves, [worker.md](../../vendor/pstack/skills/poteto-mode/worker.md), [Poteto Agent](../../vendor/pstack/agents/poteto-agent.md) and model rules. No persistent mode or automatic dispatch. |
| [show-me-your-work](../../vendor/pstack/skills/show-me-your-work/SKILL.md) | Partial evidence guidance | Needs an append-only TSV, unslop, encode-lessons-in-structure, actual transcript and a reviewer from a different vendor via Poteto. Orchestra events do not satisfy that review. |
| [statechart](../../vendor/pstack/skills/statechart/SKILL.md) | External checker | Requires the bundled executable, a model or proof, its toolchain and output files. Rendering may require Pele. See scripts below. |
| [swarm](../../vendor/pstack/skills/swarm/SKILL.md) | No native fan-out | Requires Poteto model settings, a declared partition or race, Task workers, output isolation, revision and method checks, one retry for missing fields and gap accounting. Neither a helper batch nor a build group implements that contract. |
| [tdd](../../vendor/pstack/skills/tdd/SKILL.md) | Build with test access | Needs assigned test and production files and a command that runs the new test before and after the fix. A baseline taken before the test exists is insufficient. Check both intermediate revisions or record why no suitable test was available. |
| [technical-writing](../../vendor/pstack/skills/technical-writing/SKILL.md) | Build documentation | Calls unslop on every document. Match claims to real symbols and commands. There is no automatic style check. |
| [typescript-best-practices](../../vendor/pstack/skills/typescript-best-practices/SKILL.md) | Build or verify TypeScript | Apply type-system-discipline first, consult boundary-discipline and [patterns](../../vendor/pstack/skills/typescript-best-practices/references/patterns.md). Type-system-discipline links back for syntax. This is a reference cycle, not a reason to recurse. |
| [unslop](../../vendor/pstack/skills/unslop/SKILL.md) | Edit assigned prose | Use the numbered patterns without changing facts, evidence or mandated output fields. |

### Conversation, setup and automation

| Source | Fit | Required evidence or missing dependency |
|---|---|---|
| [automate-me](../../vendor/pstack/skills/automate-me/SKILL.md) | Outside the patch workflow | Needs current-workspace transcripts, parallel readers via Poteto, AskQuestion, Cursor create-skill, unslop and owner feedback. No session history access. |
| [bro](../../vendor/pstack/skills/bro/SKILL.md) | Conversation | Rephrases the previous assistant reply. Isolated jobs lack that exchange. |
| [how](../../vendor/pstack/skills/how/SKILL.md) | Explanation only | Calls a fresh read-only generalPurpose worker and presents its walkthrough. A planner cannot spawn this worker. |
| [in-your-own-words](../../vendor/pstack/skills/in-your-own-words/SKILL.md) | Framing analogue | The separate frame command restates the goal and asks for confirmation. Selecting this name in a run targets planning. |
| [ketchup](../../vendor/pstack/skills/ketchup/SKILL.md) | Status only | Uses bro’s voice, prior messages, live PR and CI status, agent reports and existing visuals. A run’s status file has narrower coverage. |
| [ketchup-video](../../vendor/pstack/skills/ketchup-video/SKILL.md) | External rendering | Requires ketchup, then the underlying work artifacts, video rendering outside the repository and frame checks. The runner returns a patch. |
| [make-bot-ui](../../vendor/pstack/skills/make-bot-ui/SKILL.md) | External service | Requires Cursor routines, a secure sender-key request, local server, webhook verification and network setup such as Tailscale. No keys, installation or exposure belong in a run. |
| [poteto-help](../../vendor/pstack/skills/poteto-help/SKILL.md) | Reference | Read [prompting](../../vendor/pstack/skills/poteto-help/references/prompting.md) and [recipes](../../vendor/pstack/skills/poteto-help/references/recipes.md) as needed. The source redirects a work request to Poteto and setup to setup-pstack. Neither action follows automatically. |
| [recall](../../vendor/pstack/skills/recall/SKILL.md) | Outside the snapshot | Needs scoped chat history, parallel investigators, shared records, Git and forge verification, then unslop. Session pickup and automate-me are alternative routes. |
| [reflect](../../vendor/pstack/skills/reflect/SKILL.md) | Outside the snapshot | Requires the full conversation, prior skill use, edit approval and a copy outside the plugin cache. The pinned library is read-only to role tools. |
| [reframe](../../vendor/pstack/skills/reframe/SKILL.md) | Conversation and external evidence | Needs the original material and opened links for every term. No web lookup is available. |
| [setup-pstack](../../vendor/pstack/skills/setup-pstack/SKILL.md) | External configuration | Needs model discovery, owner budget choices, Arena family rules and a persistent Cursor rule. Optional offers lead to the two verification creators. Orchestra uses the brief’s model and effort. |
| [sharpen](../../vendor/pstack/skills/sharpen/SKILL.md) | Prompt rewrite | Requires a rewritten task with objective evidence and experiments. A rewrite alone cannot satisfy the patch contract. |
| [teach](../../vendor/pstack/skills/teach/SKILL.md) | Explanation only | Routes to how, why and unslop. A subsystem needs parallel investigators, historical evidence, and sometimes image generation. |
| [why](../../vendor/pstack/skills/why/SKILL.md) | Missing historical evidence | Requires introducing and later commits, PR discussions and attribution. Snapshot contents alone cannot demonstrate the authors’ intent. |

### All 24 principle files

| Source | Fit | Required evidence or missing dependency |
|---|---|---|
| [principle-attack-the-premise](../../vendor/pstack/skills/principle-attack-the-premise/SKILL.md) | Repair | After two failed fixes, test the common assumption. Repair workers receive a finding and check output, with no guaranteed history of both attempts. |
| [principle-boundary-discipline](../../vendor/pstack/skills/principle-boundary-discipline/SKILL.md) | Plan or build | Validate at boundaries. Compare bad external input with a valid internal call. |
| [principle-build-the-lever](../../vendor/pstack/skills/principle-build-the-lever/SKILL.md) | Build | Needs an assigned, reusable tool or check file. Demonstrate the result on the initial example and rerun it. |
| [principle-encode-lessons-in-structure](../../vendor/pstack/skills/principle-encode-lessons-in-structure/SKILL.md) | Build | Show a real violation that the new check catches. Judgment-only rules require an example. |
| [principle-exhaust-the-design-space](../../vendor/pstack/skills/principle-exhaust-the-design-space/SKILL.md) | Partial planning | The source needs two or three working prototypes. Two proposed plans alone do not test an interaction. |
| [principle-experience-first](../../vendor/pstack/skills/principle-experience-first/SKILL.md) | Plan or verify | Check behavior as a user would. A visual or interactive prototype needs a matching driver. |
| [principle-explain-the-number](../../vendor/pstack/skills/principle-explain-the-number/SKILL.md) | Verify | Record decision, noise, sample count and limiter. Performance claims require benchmark-checklist. |
| [principle-fix-root-causes](../../vendor/pstack/skills/principle-fix-root-causes/SKILL.md) | Repair | Confirm the cause by reproduction or instrumentation. Escalate any needed edits outside the file assignment. |
| [principle-foundational-thinking](../../vendor/pstack/skills/principle-foundational-thinking/SKILL.md) | Plan | Trace access paths and shared state, then schedule shared types and test infrastructure before consumers. |
| [principle-guard-the-context-window](../../vendor/pstack/skills/principle-guard-the-context-window/SKILL.md) | Partial support | The Research lead can delegate bulk reads. Other stages cannot create general helpers. No fixed context threshold is set. |
| [principle-laziness-protocol](../../vendor/pstack/skills/principle-laziness-protocol/SKILL.md) | Plan and Arena tie-break | Compare equally valid designs by boundary, API and duplication. Verify the smaller one still meets each case. |
| [principle-make-operations-idempotent](../../vendor/pstack/skills/principle-make-operations-idempotent/SKILL.md) | Build or verify | Repeat and interrupt operations at each meaningful boundary. Requires a controlled replay check. |
| [principle-migrate-callers-then-delete-legacy-apis](../../vendor/pstack/skills/principle-migrate-callers-then-delete-legacy-apis/SKILL.md) | Conditional build | Prove all callers are coordinated and external compatibility is unnecessary. Respect public contracts. |
| [principle-minimize-reader-load](../../vendor/pstack/skills/principle-minimize-reader-load/SKILL.md) | Plan or review | Trace the source and writers of state, then compare forwarding layers and mutable scope. |
| [principle-model-the-domain](../../vendor/pstack/skills/principle-model-the-domain/SKILL.md) | Plan or build | Identify an impossible state or duplicated branch the new shape removes. Do not infer that a larger model is better. |
| [principle-never-block-on-the-human](../../vendor/pstack/skills/principle-never-block-on-the-human/SKILL.md) | Limited to approved scope | Reversible technical choices may proceed. Product decisions, outside actions and missing access still stop work. |
| [principle-outcome-oriented-execution](../../vendor/pstack/skills/principle-outcome-oriented-execution/SKILL.md) | Plan | Define explicit verification boundaries. Intermediate work can be incomplete. Final checks must still pass. |
| [principle-prove-it-works](../../vendor/pstack/skills/principle-prove-it-works/SKILL.md) | Arena review and verification | Use the actual artifact. A plan review establishes no product behavior. A real check must exercise the relevant case. |
| [principle-redesign-from-first-principles](../../vendor/pstack/skills/principle-redesign-from-first-principles/SKILL.md) | Arena picker and design | Reconcile grafts with ownership, then trace every affected reference within scope. |
| [principle-separate-before-serializing-shared-state](../../vendor/pstack/skills/principle-separate-before-serializing-shared-state/SKILL.md) | Arena drafts and planning | Separate outputs and disjoint file owners are concrete controls. Logical conflicts can still cross file boundaries. |
| [principle-sequence-verifiable-units](../../vendor/pstack/skills/principle-sequence-verifiable-units/SKILL.md) | Partial build support | The native rule requires green units before advancing and ordered commits. Local results are recorded, while integrated checks decide delivery. |
| [principle-subtract-before-you-add](../../vendor/pstack/skills/principle-subtract-before-you-add/SKILL.md) | Build | Check references and behavior before removing a path. Assigned edits cannot remove arbitrary files. |
| [principle-test-behavior-not-implementation](../../vendor/pstack/skills/principle-test-behavior-not-implementation/SKILL.md) | Build or verify | A behavioral break should fail the test and an internal refactor should pass. No automatic mutation test runs. |
| [principle-type-system-discipline](../../vendor/pstack/skills/principle-type-system-discipline/SKILL.md) | Build | Check parsing, invalid states and exhaustive variants with the project’s compiler. TypeScript syntax refers back to typescript-best-practices. |

### Benny guides

| Source | Fit | Required evidence or missing dependency |
|---|---|---|
| [setup-benny](../../vendor/pstack/automations/benny/skills/setup-benny/SKILL.md) | Reference only | Requires a separate setup from [FOR_AGENTS](../../vendor/pstack/automations/benny/FOR_AGENTS.md), project installation, nine shared skills, configured integrations and the Cursor automate editor. The source explicitly excludes these files from slash skills. |
| [triage-issue-reports](../../vendor/pstack/automations/benny/skills/triage-issue-reports/SKILL.md) | Reference only | Needs Slack trigger coordinates, tracker and routing adapters, deduplication, compensation on post failure and a thread reply. Uses shared-state isolation, reader load, unslop and conditional why. |
| [reproduce-and-fix-issues](../../vendor/pstack/automations/benny/skills/reproduce-and-fix-issues/SKILL.md) | Reference only | Needs trusted triage, app control, repeated recordings, an optional draft PR and Slack. Uses context guard, sequence, root causes, proof, why, conditional tdd and unslop. |

## All 22 Poteto playbooks

[The router](../../vendor/pstack/skills/poteto-mode/SKILL.md#L106-L110) names these files. No playbook is a slash skill or an independently implemented Orchestra stage. The dependencies below follow repeated calls through related playbooks. For example, Feature can reach Opening a PR, which requires an external skill and an authenticated forge. Merely loading Feature cannot complete that chain.

| Playbook | Required steps beyond opening the file |
|---|---|
| [authoring-a-skill](../../vendor/pstack/skills/poteto-mode/playbooks/authoring-a-skill.md) | Cursor create-skill, metadata and cross-link validation, then Opening a PR. |
| [autonomous-run](../../vendor/pstack/skills/poteto-mode/playbooks/autonomous-run.md) | Cursor /loop, event watchers, verifiable units, commits, a predicate and show-me-your-work. A bounded repair budget takes precedence. |
| [autopilot-full](../../vendor/pstack/skills/poteto-mode/playbooks/autopilot-full.md) | Authorized queue, persistent cloud owners, Opening a PR, Babysit, deslop, no-comments, show-me-your-work, Swarm, live controls, CI, Shipping, /loop and ketchup. |
| [autopilot-stack](../../vendor/pstack/skills/poteto-mode/playbooks/autopilot-stack.md) | Inherits Autopilot-full with dependent PR bases and a stop before merging. The same push and verification prerequisites remain. |
| [babysit](../../vendor/pstack/skills/poteto-mode/playbooks/babysit.md) | GitHub watch-pr or Origin checks, bugbot-triage, PR threads, CI and possible pushes. The source grants no merge. |
| [bug-fix](../../vendor/pstack/skills/poteto-mode/playbooks/bug-fix.md) | Matching control driver, why, runtime evidence, delegated fix, conditional Architect, Interrogate and tdd, ordered commits and Opening a PR. |
| [eval](../../vendor/pstack/skills/poteto-mode/playbooks/eval.md) | Preregistered controls, blinded environments, Arena B and conditional C, transcript audit and independent grading. No study runs here. |
| [feature](../../vendor/pstack/skills/poteto-mode/playbooks/feature.md) | Architect, shared-state isolation, domain model, delegated owners, implementation Arena for multiple valid shapes, real-surface checks, verifiable units, contested-design Interrogate and Opening a PR. |
| [hillclimb](../../vendor/pstack/skills/poteto-mode/playbooks/hillclimb.md) | Prove-it-works, build-the-lever, benchmark-checklist, decision log, isolated workers, Perf issue ordering, measurable keep or revert, commits and Opening a PR. |
| [investigation](../../vendor/pstack/skills/poteto-mode/playbooks/investigation.md) | Read-only explanation, why for motivation and unslop. A requested change hands off to Bug fix or Feature. |
| [multi-phase-plan](../../vendor/pstack/skills/poteto-mode/playbooks/multi-phase-plan.md) | Prototype unresolved choices. Write a dependency plan with unit, live and performance checks, then stop for approval. |
| [opening-a-pr](../../vendor/pstack/skills/poteto-mode/playbooks/opening-a-pr.md) | Worktree, ordered commits, cursor-team-kit deslop and an authenticated forge tool. This is a recurring dependency of write playbooks. |
| [pause-safely](../../vendor/pstack/skills/poteto-mode/playbooks/pause-safely.md) | Explicit stop, subagent cancellation, a work-in-progress commit and resume note. Orchestra keeps completed groups without committing. |
| [perf-issue](../../vendor/pstack/skills/poteto-mode/playbooks/perf-issue.md) | Matching control, benchmark-checklist, traces, conditional Architect, delegated fix, paired analysis, verifiable units and Opening a PR. |
| [prototype](../../vendor/pstack/skills/poteto-mode/playbooks/prototype.md) | Disposable workspace, alternative designs, observations or screenshots through a control driver. Feature follows a direction choice. |
| [refactoring](../../vendor/pstack/skills/poteto-mode/playbooks/refactoring.md) | Characterization or equivalence tests, domain and foundational design, subtraction and caller migration, conditional Architect, delegation, reader-load comparison and Opening a PR. Large work routes to figure-it-out. |
| [runtime-forensics](../../vendor/pstack/skills/poteto-mode/playbooks/runtime-forensics.md) | Live process control, instrumentation and bulk analysis under the context guard. A diagnosis can route to Bug fix or Perf issue. |
| [session-pickup](../../vendor/pstack/skills/poteto-mode/playbooks/session-pickup.md) | Scoped transcript, cloud link or pushed branch, Git history, context guard, verification of inherited claims and another playbook. |
| [shipping](../../vendor/pstack/skills/poteto-mode/playbooks/shipping.md) | Independent cloud verification, control driver, Git patch comparison, authorized forge merges and queue monitoring via watch-pr or Origin. |
| [trace-forensics](../../vendor/pstack/skills/poteto-mode/playbooks/trace-forensics.md) | Captured profile or heap data, parser, queryable records, source symbols and delegated reduction. Diagnosis alone produces no patch. |
| [visual-parity](../../vendor/pstack/skills/poteto-mode/playbooks/visual-parity.md) | Independent baselines and worktrees, screenshot control, exact image diff, /loop and Opening a PR. |
| [worktree-cleanup](../../vendor/pstack/skills/poteto-mode/playbooks/worktree-cleanup.md) | Worktree audit, pinned-chat checks, transcript access and separately authorized deletion. Includes simulator and cache cleanup outside the project. |

## Bundled scripts and missing capabilities

The package contains 513 files under three `scripts/` trees. Most are Statechart sources, fixtures and expected outputs, including a [Java test helper](../../vendor/pstack/skills/statechart/scripts/test/java.ts). Four utilities support the skill procedures.

| File | Dependencies and effects if deliberately run outside Orchestra |
|---|---|
| [watch-pr](../../vendor/pstack/skills/poteto-mode/scripts/watch-pr/watch-pr) | Bun, [Commander 14](../../vendor/pstack/skills/poteto-mode/scripts/package.json), Git and authenticated GitHub CLI. The [bootstrap](../../vendor/pstack/skills/poteto-mode/scripts/bootstrap.ts) can install dependencies with Bun’s frozen lock and write local state. Origin is a separate playbook route. |
| [worktree-audit.sh](../../vendor/pstack/skills/poteto-mode/scripts/worktree-audit.sh) | Bash, Git, system utilities, jq, ripgrep, scoped Cursor transcripts and optional forge queries. It can fetch remote refs. Its classification does not authorize deleting files. |
| [log.sh](../../vendor/pstack/skills/show-me-your-work/scripts/log.sh) | Bash, date, dirname and tr. Creates directories and appends a sanitized row using the [decision log format](../../vendor/pstack/skills/show-me-your-work/references/decision-log-template.tsv). It performs neither transcript validation nor independent review. |
| [statechart](../../vendor/pstack/skills/statechart/scripts/statechart) | The launcher uses Node, Bun or Deno. Native Windows uses [statechart.ts](../../vendor/pstack/skills/statechart/scripts/statechart.ts) directly with a compatible Node. [TLA+](../../vendor/pstack/skills/statechart/scripts/run.ts) needs TLC and Java, with a possible network install via mise. Lean needs 4.34.1, plus Lake for applicable projects. [SVG rendering](../../vendor/pstack/skills/statechart/references/render.md) requests Pele 1.9.0. Package code and custom views can run. |

[The package lists missing components](../../vendor/pstack/README.md#not-shipped-here). `deslop`, `control-cli` and `control-ui` belong to cursor-team-kit. Cursor supplies `create-skill`, `/loop` and related runtime features. Benny additionally needs `automate`, configured app and tracker adapters and Slack permissions. The two local agent profiles describe roles. Orchestra does not register those roles. A script or its dependencies being on the host does not expose it as a model tool.

## What still needs proof

A useful test of a particular selection records the actual effect that justified it. For TDD, inspect the two check outputs and show that the new test failed for the intended reason before the production fix. For Arena, compare the reported choice with the rubric, the independent plan verdict and the eventual product checks. For a nested instruction such as Interrogate’s adversary pool, the current tool set cannot produce the required dispatch or independent repros. Treat that step as unavailable even if the final patch passes. No inference about the value of native pstack or multi-vendor review follows from the [previous counting fixture](../decisions.md#skills-and-handoffs).
