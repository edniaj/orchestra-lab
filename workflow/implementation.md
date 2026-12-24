# Run Orchestra

Orchestra takes a confirmed request and a local Git checkout. It returns a reviewed patch or explains where work stopped. It leaves the working tree and Git index alone. Codex runs the jobs. The Codex and Opus committees helped design the workflow. They do not run on each ticket.

## First run

See the audit of [each Notes principle](audit/principles.md) and [each pstack procedure](audit/skills.md) for prerequisites, available tools and limits.

Use Node 24.4 or later, Git and the signed-in native Codex CLI. The CLI must support isolated dynamic tools and `codex sandbox`. Run these commands from this Orchestra checkout. Keep the brief outside the source project. A relative `repo` is resolved from the brief.

Start with a request, an available model and its effort. `frame` reads the request and corrections only. It prints a proposed understanding. Confirm or correct it in the brief before running. If you already agreed on the behavior, go straight to `run` with a confirmed brief.

```json
{
  "repo": "./my-project",
  "model": "gpt-6.3-astra",
  "effort": "medium",
  "request": "Fix the item count. Keep the public count function and all existing tests.",
  "corrections": ["Count duplicates separately."],
  "cases": ["An empty list shows 0.", "The list [1,1,2] shows 3."],
  "checks": [["node", "check.mjs"]],
  "retries": 0,
  "confirmed": false
}
```

```sh
node orchestra.mjs frame /path/to/brief.json
# After confirming the brief, set confirmed to true.
node orchestra.mjs run /path/to/brief.json
```

Supply real commands for the target. The example assumes the project already has `check.mjs`. Each inner array names an executable and its arguments, with no shell. Use an explicit interpreter and include a check that exercises the combined behavior. Set `retries` to the number of specific repairs you authorize. Zero means report the first failed verification. Each model turn uses the existing signed-in Codex account. This is a development tool for **trusted, secret-free projects and checks**.

## Adaptive reasoning

Tell your Codex chat **"Use Orchestra with adaptive effort"**. The chat should set `"effort": "adaptive"` in the brief. No extra settings or planning call are required. The runner keeps the model in the brief. A fixed value (`low`, `medium`, `high` or `xhigh`) still applies to every worker. The original benchmark used fixed `medium`.

| Work | Who chooses | Codex effort |
|---|---|---|
| Framing | Runner | Medium |
| Research lead and independent verifier | Runner | High |
| Planner and Arena picker | Runner | XHigh |
| Arena rubric, candidates and plan verifier | Runner | High |
| Research assignment | Research lead | By difficulty |
| Implementation assignment | Planner or Arena picker | By difficulty |
| Repair | Verifier, independent of the initial task | By difficulty |

For delegated work the assigning agent labels each job `routine` (Medium), `standard` (High) or `hard` (XHigh). A mechanical label change and a subtle rounding fix can run in parallel at different levels. Effort is set when a worker starts and stays fixed for its turn. The runner validates the ratings, sends each level to Codex and checks the thread's acknowledged effort. A mismatch stops the run. Use a model that supports all three levels. Orchestra opens at most one Codex connection per level as needed. Each assignment still has its own thread.

Open the run's private `events.jsonl` to compare the role event's `effort` and optional `difficulty` with the isolation event's `data.reasoning_effort` for the same session and worker. On resume the saved plan and any pending repair retain their ratings. An interrupted research lead can assign fresh jobs. Fixed-effort checkpoints remain fixed.

This is a Codex adaptation of [Lauren Tan's per-job reasoning guidance](../vendor/pstack/skills/poteto-mode/SKILL.md#L84-L96). The mapping is local to Orchestra. It can use more credits than fixed Medium. Adaptive mode has separate offline tests and has not been benchmarked.

## Choose a skill

Lauren Tan’s [pstack 0.15.51](../vendor/pstack/README.md) is installed inside this checkout. The [package inventory](../vendor/pstack.lock.json) pins all 643 files to [the source revision](https://github.com/cursor/plugins/tree/200f83121db39557df1aaed3bd11738d6b4f2eff/pstack). The original [MIT license](../vendor/pstack/LICENSE) and instructions are intact. No global plugin or external automation is installed.

```sh
node orchestra.mjs skills
node orchestra.mjs skills arena
node orchestra.mjs /arena /path/to/confirmed-brief.json
```

The first two commands are offline. The last runs the confirmed job with **Arena planning**. You can also start the brief's request with `/arena`. Two isolated Codex candidates propose plans in parallel. The picker compares their plans against a private rubric, keeps the strongest parts and submits one plan to a fresh reviewer. The ordinary build and check stages follow. The status report records the reasoning and discloses that the cross-vendor judge was skipped in this single-model runner. The architecture comparison in an ordinary `run` uses a single planner.

For other procedures, use the optional brief field below. Select only the stages you need.

```json
{ "skills": { "plan": ["architect"], "build": ["tdd"], "verify": ["interrogate"] } }
```

The runner reads the selected instructions from pinned files. The project may have no skills of its own. Planning, building and verification agents can search descriptions and open additional references via `list_skills` and `read_skill`. An explicit leading `/tdd` selects build, `/interrogate` selects verification and other recognized leading names select planning. Research retains its original assignment. Mentions inside project files cannot select Arena.

**Targeted reading.** A blank skill lookup lists paths, restrictions and short descriptions. Use a keyword to filter it or a folder to find supporting files. Builders open the files they need in their own project copy. The verifier reads the merged files and originals independently.

**Scope.** There are 60 main skills and three separate Benny automation guides. Only Arena has a dedicated multi-agent adapter here. Other selections supply the original procedure to the assigned agent within its existing tools. For example, a verifier reading Interrogate can repeat approved checks but cannot launch pstack's native adversary pool. Bundled scripts, external accounts, Cursor-specific tools and automations do not start just because a skill was read. These commands belong to Orchestra's CLI.

The CLI marks each entry as `guidance`, `arena-planning` or `reference-only`. It rejects the three Benny guides as commands. Arena loads the pinned isolation principle for candidates, Laziness Protocol and Redesign from First Principles for the picker, and Prove It Works for the plan reviewer. It does not automatically invoke other roles mentioned in a skill. The Research lead and its helpers see the target project's skill descriptions and can open those files. Vendor lookup starts in Planning.

## When work must stop

- A builder or repairer must return a structured completion or blocker. One blocked or unreadable reply stops its entire group before merging. Other completed groups remain in the run record.
- Approval requires the independent verifier to open the changed lines on both sides of each edit. Additions require the new file and deletions the original. For a pure insertion or deletion the other side supplies an adjacent line when available. Searches, pages past EOF and truncated lines cannot count. An observed read cannot prove understanding. A single line longer than the tool page can therefore prevent approval.
- A worker, integrated or reviewer check that fails on a given revision stays failed for those exact bytes, even across interruption and a later green check. Check failures on partial copies with different contents stay in the evidence. An interrupted reviewer check blocks approval. A changed candidate needs a complete new check and review. Start a fresh run for checkpoints created before these safeguards.
- The original project index stays fixed for the whole run. A changed `AGENTS.md` or `SKILL.md` is evidence for the verifier to inspect, never a new instruction for that reviewer.

Run `node workflow/audit/check.mjs` from this checkout for the offline suite. It checks the registered sources, both plugin trees, mock handoffs, interruption recovery, the real file and patch operations, scoring and the original public fixtures on the Windows benchmark host. It excludes paid model calls. Two longer archived grading checks use a separate opt-in. See [the audit record](audit/README.md).

## Read the result

The CLI prints a run directory under `~/.orchestra/runs`. Use the printed path in these commands.

```sh
node orchestra.mjs status /path/to/run
node orchestra.mjs resume /path/to/run
```

- **Delivered** means the patch replayed, all combined checks passed, the verifier supplied evidence for every case and the source still matched. Review `changes.patch`. Only apply it to the matching source. From the target checkout use `git -c core.autocrlf=false apply --check /path/to/run/changes.patch` first. Drop `--check` to apply after review. Git attributes and custom filters can affect line endings.
- **Blocked** means no approved patch. Read `reason` and `review`. For an unresolved product decision, add the answer to `corrections` and update the cases, then start a new run. The runner never chooses a business rule for you. A failed check or a missing case cannot pass on the strength of a model's opinion.
- **Interrupted** runs can resume from the last complete stage or worker group. The runner rechecks the base and candidate digests and repeats unfinished work in fresh sessions. A changed source needs a new run. Only resume your own trusted, unedited records. A hard kill can leave `active` behind. Check that its process has ended before removing that file. If an interruption left a patch without a delivery record, recovery moves it to `unconfirmed-<id>.patch`. Never apply an unconfirmed patch. A blocked or delivered run is finished.

`state.json` contains the brief, Notes references, research handoff, plan, completed work, changed bytes, repair history and last recorded verification. `checks.jsonl` keeps bounded command output with check index, stage, exit code and revision. `events.jsonl` connects stages to model sessions, tool names, observed usage and compactions. Keep all three private. The runner does not save raw model conversations. Exit codes are 0 for a delivered run, 2 for blocked and 1 for an error.

## How the stages fit together

1. [Framing](http://127.0.0.1:4327/app/notes.html#framing/index) stays in conversation. Use the [agreed confirmation step](decisions.md#problem-framing). The request and latest corrections travel intact, separately from assignments.
2. [Research](research.md) uses the tested pstack assignment verbatim. The read-only lead can call up to three helpers per batch on one revision. The project index and skill descriptions are available separately. A helper receives the task and its scope, then reports evidence and gaps. The lead checks claims before handing off.
3. [Planning](http://127.0.0.1:4327/app/notes.html#architecture/index) identifies the owner of shared state and the public interface. For an actual design choice, compare two designs. Resolve assumptions that would change several consumers. Return open intent to the owner. A simple change can have one builder. Independent work gets separate file sets. A dependency must finish before its consumers start.
4. [Implementation](http://127.0.0.1:4327/app/notes.html#execution/index) checks the starting version. Each builder gets the agreed cases and its own copy. The host checks each assignment, merges a complete group and runs all checks against the combined result. A local result can be incomplete while a sibling is still working.
5. [Verification](http://127.0.0.1:4327/app/notes.html#quality/index) starts fresh with the request, corrections, cases, actual source and results. Builder explanations stay out. A concrete defect goes back to its owner within the agreed budget. After an edit, run the full combined checks and a fresh review again.
6. [Context and skills](http://127.0.0.1:4327/app/notes.html#support/index) support those stages. Codex manages context automatically. The runner records completed stages and builder groups for recovery. Check output is logged per run. A new agent can reopen decisive files in its snapshot. This is an agent decision. The host checks the complete source digest again on resume and before delivery. The [fresh-session check](fresh-session.md) is separate maintenance when guidance changes or a rule is missed.

[Decisions and primary passages](decisions.md#committee-decisions) · [Shared Notes registry](../app/workflow-principles.js) · [Role instructions](../orchestra/agents.mjs) · [Controller](../orchestra/run.mjs) · [Validation](../orchestra/contract.mjs)

## Practical limits

The [snapshot](../orchestra/snapshot.mjs) takes regular tracked and non-ignored untracked files, including local edits. Unignored secrets would be visible to project tools. Links, submodules, unresolved conflicts and nonportable paths are unsupported. The digest covers paths and bytes, excluding modes. Builders edit UTF-8 files. The in-memory copies and disposable check trees are an implementation of the isolation principle, without actual Git branches.

[Checks](../orchestra/checks.mjs) get file contents in a fresh directory, without Git metadata, ignored dependencies, retained build outputs, network access or inherited credentials. Use a self-contained check. The local Windows sandbox denied file creation during validation. Commands that require writes, installs, a live database or a browser may need a different environment. This sandbox is not a guarantee against host reads by untrusted code. Checks time out after two minutes each and capture up to 64 KiB. A human still needs to judge whether the acceptance criteria cover the right behavior.

## Developer verification

`node --test orchestra/*.test.mjs verify/research.test.mjs verify/board-server.test.mjs` exercises the controller, isolated files, Git replay and sandbox. The model-driven fixture is opt-in. In PowerShell use `$env:ORCHESTRA_LIVE='1'` in a separate shell with `node --test orchestra/live.test.mjs`. It sends only a disposable counting example to Codex. It does not run a benchmark.
