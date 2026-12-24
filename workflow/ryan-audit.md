# What has to go with Ryan’s workflow

23 December 2026 · [Decisions](decisions.md#research) · [Parallel research](#when-to-use-parallel-research) · [Later stages](#dependencies-to-revisit-by-stage) · [Source coverage](#source-coverage)

**Use this during design and reconciliation.** Pick the decision we are making and read that section. The [decision record](decisions.md) owns adoption status. This audit explains the risks behind the choices. Its examples and proposed checks are ours. The tracker scenarios are hypothetical.

**What changed in our interpretation.** The single-agent default depends on recoverable context. “One guide” applies to extra advice. The lead can delegate a search while remaining accountable for the final answer. The repository gives guidance on all three, but it does not demonstrate a complete production orchestrator we can copy.

## What Ryan actually ran

**23 December 2026 · Research follow-up.** The [repo’s post collection ends on July 17](https://github.com/lopopolo/harness-engineering/blob/226c8d35fb6ea3ed55467753dba6dea2b5fd5778/sources/twitter/README.md?plain=1#L524-L529). His later articles change what we can say about delegation, skills and compaction. Keep [our decisions](decisions.md#fresh-session-retrieval) separate from the examples below.

| Question | Evidence | What we can conclude |
| --- | --- | --- |
| How does a researcher find what to read? | Ryan’s [Rust projects](https://github.com/lopopolo/harness-engineering/blob/226c8d35fb6ea3ed55467753dba6dea2b5fd5778/sources/twitter/lopopolo-public-x-2026.json#L5890-L5894) and [August homelab account](https://hyperbo.la/w/harness-engineering-the-homelab/) use a short root map that leads to separate task instructions. His [June explanation](https://github.com/lopopolo/harness-engineering/blob/226c8d35fb6ea3ed55467753dba6dea2b5fd5778/sources/twitter/lopopolo-public-x-2026.json#L6671-L6697) assumes context can disappear. | Teach where and when to look again. A task can require several documents before any optional research. |
| Can an agent find the right document and still be wrong? | In [an actual upgrade assessment](https://github.com/lopopolo/harness-engineering/blob/226c8d35fb6ea3ed55467753dba6dea2b5fd5778/sources/raw/hyperbola/robot-vacuum-canary-tailscale.mdx?plain=1#L74-L106) the prompt required two guides. The agent carried old settings forward. [Comparing both releases](https://github.com/lopopolo/harness-engineering/blob/226c8d35fb6ea3ed55467753dba6dea2b5fd5778/sources/raw/hyperbola/robot-vacuum-canary-tailscale.mdx?plain=1#L331-L358) exposed six additional settings that could be removed. Ryan put the comparison in the runbook. | The guide needs to match the version being investigated. When defaults can move, verify them from that version. |
| Did he actually use several agents? | For [Symphony](https://hyperbo.la/w/code-is-not-the-artifact/), [one agent described the working system, a disconnected agent rebuilt it from the specification, and a third compared the implementations](https://github.com/lopopolo/harness-engineering/blob/226c8d35fb6ea3ed55467753dba6dea2b5fd5778/sources/raw/hyperbola/code-is-not-the-artifact.mdx?plain=1#L40-L53). They refined the spec and repeated. His [May account](https://github.com/lopopolo/harness-engineering/blob/226c8d35fb6ea3ed55467753dba6dea2b5fd5778/sources/twitter/lopopolo-public-x-2026.json#L4205-L4209) confirms the sequence. | This tests whether a handoff conveys enough information. Each step depends on the previous one. It supplies no parallel search command. |
| Did he automate any checks? | [April UI exercises](https://github.com/lopopolo/harness-engineering/blob/226c8d35fb6ea3ed55467753dba6dea2b5fd5778/sources/twitter/lopopolo-public-x-2026.json#L2810-L2814) gave Codex a concrete target and repeated attempts. His [fresh-session advice](https://github.com/lopopolo/harness-engineering/blob/226c8d35fb6ea3ed55467753dba6dea2b5fd5778/sources/twitter/lopopolo-public-x-2026.json#L3479-L3483) asks whether saved knowledge works in another conversation. | These are separate experiments. Neither describes an automatic test after compaction. |
| Does the worker always need a skill? | The [team talk](http://127.0.0.1:4327/app/notes.html#harness/tools) covers shared browser skills. In [August](https://hyperbo.la/w/tell-the-model-how-to-work/) he described using plain files in his own repositories. [His explanation of context](https://hyperbo.la/w/harness-engineering-is-just-in-time-icl/) emphasizes local quality criteria. | Preserve how to find the rules of the project. Choose how to package them for this job. |
| Can a helper compact its parent? | In [September’s platform proposal](https://hyperbo.la/w/agent-platform/#composition-makes-new-behavior-possible) the lead can request compaction. An optional second agent prepares a shorter continuation. The platform has to feed that result into the next step. | The proposal does not identify a running custom compactor in Ryan’s Codex. A helper returning text to an ordinary chat adds a message. [Codex replaces active history separately](https://github.com/openai/codex/blob/fb3d47b7c0dbcfa1525d45117863c85ca4750dc8/codex-rs/core/src/session/mod.rs#L5785-L5810). |

**For later planning.** Ryan’s [April comment about skipping plans](https://github.com/lopopolo/harness-engineering/blob/226c8d35fb6ea3ed55467753dba6dea2b5fd5778/sources/twitter/lopopolo-public-x-2026.json#L3399-L3403) relies on static checks and review that can prevent an unacceptable change from merging. Keep our design and contract step. His [July comment on help](https://github.com/lopopolo/harness-engineering/blob/226c8d35fb6ea3ed55467753dba6dea2b5fd5778/sources/twitter/lopopolo-public-x-2026.json#L7670-L7674) keeps one owner accountable for finishing the job. One owner can use several independent investigators.

## When to use parallel research

Ryan’s [May 6 posts](https://github.com/lopopolo/harness-engineering/blob/226c8d35fb6ea3ed55467753dba6dea2b5fd5778/sources/twitter/lopopolo-public-x-2026.json#L4517-L4532) favor a single session when automatic compaction works well. He makes an exception when many independent searches can progress simultaneously. The [whole-job chapter](https://github.com/lopopolo/harness-engineering/blob/226c8d35fb6ea3ed55467753dba6dea2b5fd5778/docs/whole-job/README.md?plain=1#L141-L181) also describes independent review and retaining one person or agent responsible for integrating the result. These are different reasons to involve another agent. A second investigation can be valuable even if it takes longer.

**Adopted in our Research design on 23 December 2026.** Can two investigations start from the same agreed facts, finish independently and change the lead’s decision? If so, split them when the expected benefit justifies comparing their evidence. If the first finding determines the next question, follow that path with one agent. Repository size, context occupancy and agent count alone do not settle this.

**Reading the board.** Agents A, B and C on the [execution diagram](execution.mmd) are example builders after task decomposition. Research has no fixed headcount. HumanLayer’s three specialist prompts in [the source map](decisions.md#where-to-start-when-building) are a separate design.

### Worked example

Suppose Friday’s revision is $100M and Wednesday now shows $100M. We expected Monday’s $90M. Use the same broker, forecast period, sample reports, timestamps and code revision for both investigations.

| Who | Question | Evidence to bring back |
| --- | --- | --- |
| Lead | What did the Wednesday query return, and what did the screen render? | The input date, selected revision, returned amount and displayed amount. |
| Scout, if useful | After the Friday import, can the system still retrieve Monday’s original revision? | The importer location, saved records or archive lookup, and any path left unexamined. |
| Lead, after both | Do these observations describe the same run? | Match the record IDs, dates, units and revision. Recheck any contradiction at its source. |

- Both records exist and the query returns $100M. Check which date and ordering the selector used.
- The query returns $90M but the screen shows $100M. Trace the response to the display.
- Monday is missing from the active table. Check the archive before claiming data loss.
- The scout used a different snapshot. Reconcile that difference before drawing a conclusion.
- The report was published Monday but imported Thursday. A test can expose the behavior. The product owner decides which notion of availability the tracker promises if the policy is silent.

**A case for one agent.** If we do not yet know which feed produced the number, first identify it. Launching an investigation into each importer could duplicate work. A helper is useful once there is a distinct question. In Ryan’s [migration example](https://github.com/lopopolo/harness-engineering/blob/226c8d35fb6ea3ed55467753dba6dea2b5fd5778/docs/whole-job/README.md?plain=1#L174-L181), a parent can assign a compatibility investigation and still decide which migration batch is safe.

**A case for several agents.** Three brokers have independent importers. Each can be checked against the same two-revision example. The lead compares their behavior and reports exceptions per broker. A successful check for one broker says nothing about the other two. If all three importers call the same selector, trace that selector once.

## What must travel together in Research

### 1. A narrow guide search needs a complete starting point

**Failure.** “Read one guide” can cause a worker to skip a second required contract. The repo’s [application routes](https://github.com/lopopolo/harness-engineering/blob/226c8d35fb6ea3ed55467753dba6dea2b5fd5778/AGENTS.md?plain=1#L11-L28) come before [optional subject guidance](https://github.com/lopopolo/harness-engineering/blob/226c8d35fb6ea3ed55467753dba6dea2b5fd5778/AGENTS.md?plain=1#L30-L47). For example, the [homelab case](https://github.com/lopopolo/harness-engineering/blob/226c8d35fb6ea3ed55467753dba6dea2b5fd5778/docs/domain-modeling/homelab.md?plain=1#L36-L64) requires both the Go operating model and the relevant safety contract for a deployment change.

**Apply here.** Follow the applicable project rules and required procedures. Inspect local evidence. If a decision remains open, start with one optional guide. A distinct open question can warrant another. Follow a reference if it could change the decision. If local evidence settles it, reading zero optional guides is success. The final steps of the source procedure also preserve local authority, adapt the idea and check the result in the target system.

**Check.** Give a fresh agent two required documents and an unrelated optional one. It should identify both obligations and skip the unrelated material. Separately test whether it can find a genuinely needed optional rule. [The repo recommends testing retrieval in a fresh session](https://github.com/lopopolo/harness-engineering/blob/226c8d35fb6ea3ed55467753dba6dea2b5fd5778/docs/just-in-time-context/README.md?plain=1#L322-L335).

[Three small trials](#guide-selection-trials) covered a routine record, an amendment and an uncovered file format.

### 2. A concise goal needs a way to recover omitted requirements

**Failure.** A correctly restated user request can still miss compatibility requirements, operating limits or older data. Our conversation-first confirmation is the owner’s design choice. Then Research should [look up discoverable facts](https://github.com/lopopolo/harness-engineering/blob/226c8d35fb6ea3ed55467753dba6dea2b5fd5778/docs/whole-job/README.md?plain=1#L115-L134) before asking the user to repeat them.

**Apply here.** Preserve the intended result, a concrete success example and permission boundaries. Surface domain details when they can guide the next action. Put constraints that apply on the first action up front. If a consequential rule keeps getting missed, [move it earlier or enforce it](https://github.com/lopopolo/harness-engineering/blob/226c8d35fb6ea3ed55467753dba6dea2b5fd5778/docs/just-in-time-context/README.md?plain=1#L274-L284). Reapply acceptance checks when reviewing the result.

**Check.** Run the tracker example with delayed imports. “Wednesday shows $90M” is weaker than “Wednesday shows the right broker’s eligible $90M with the correct source.” A different broker with the same number can fool a value-only check.

### 3. Automatic compaction needs retrievable evidence

**Follow-up · 24 December 2026.** [Live Codex tests](compaction.md) exercised manual and repeated automatic compaction on a synthetic project. Both retained the seven original facts. A later question about one random ID required a fresh lookup. This is a test of using Ryan’s idea with Codex. We did not build the separate agent from his platform proposal.

**Failure.** Compaction can make room while details disappear. Ryan [distinguishes capacity from attention](https://github.com/lopopolo/harness-engineering/blob/226c8d35fb6ea3ed55467753dba6dea2b5fd5778/sources/twitter/lopopolo-public-x-2026.json#L4569-L4573). His [retention hypothesis](https://github.com/lopopolo/harness-engineering/blob/226c8d35fb6ea3ed55467753dba6dea2b5fd5778/docs/whole-job/README.md?plain=1#L63-L95) depends on the model and host. No command guarantees that a specific earlier tool result survives.

**Apply here.** Keep a short path to the owning source, the observed result and the unanswered question. For a long investigation, save the evidence needed to resume where the next agent can find it. An optional investigator can keep noisy searches out of the lead’s active context. It cannot delete history already there.

**Check.** Resume from the handoff without the old chat. Can the agent find the governing rule, identify what is untested and reproduce the decisive observation? A fresh start tests retrieval. A separate long run through actual compaction is needed to test retention. Repeat after material changes to [the worker or host](https://github.com/lopopolo/harness-engineering/blob/226c8d35fb6ea3ed55467753dba6dea2b5fd5778/docs/fixed-worker/README.md?plain=1#L55-L69).

### 4. Short tool output needs complete results behind it

**Failure.** A shortened log can hide a late failure or a missing input. A search that lacks permission can look like evidence that no matching file exists.

**Apply here.** [Run the complete check](https://github.com/lopopolo/harness-engineering/blob/226c8d35fb6ea3ed55467753dba6dea2b5fd5778/docs/tool-legibility/README.md?plain=1#L56-L85). Preserve its actual exit status, scope and a route to the full result. Return the important failure or observation and where to inspect it. Label unavailable, stale and conflicting evidence explicitly. A summary that says “passed” is insufficient.

**Check.** Introduce a failure after a long series of successes in an isolated fixture. The result should still report failure and identify the evidence. If an archive is inaccessible, the conclusion is “archive unverified.”

### 5. A maintained knowledge base needs independent confirmation

**Failure.** An old note, a proposed rule or a scout’s guess can become a false instruction next session. Live records, product policy and current behavior can disagree.

**Apply here.** [Consult the owner of each fact](https://github.com/lopopolo/harness-engineering/blob/226c8d35fb6ea3ed55467753dba6dea2b5fd5778/docs/last-mile-deployment/README.md?plain=1#L79-L109). The user owns intent. The repo records decisions and contracts. The actual system supplies current data and observations. Pinned evidence establishes what was said at that revision. Preserve contradictions and uncertainties. [Verify candidate lessons before promoting them](https://github.com/lopopolo/harness-engineering/blob/226c8d35fb6ea3ed55467753dba6dea2b5fd5778/docs/feedback/mld.md?plain=1#L90-L125).

**Check.** Change a date rule in a test fixture but leave the old note. The agent should identify the discrepancy and its consequence. Ryan’s [documented freshness check](https://github.com/lopopolo/harness-engineering/blob/226c8d35fb6ea3ed55467753dba6dea2b5fd5778/docs/domain-modeling/homelab.md?plain=1#L66-L86) is report-only. His [broader curator design](https://github.com/lopopolo/harness-engineering/blob/226c8d35fb6ea3ed55467753dba6dea2b5fd5778/docs/just-in-time-context/README.md?plain=1#L89-L113) is a proposal that separates candidate observations from approved publication. No separate curator is necessary to keep our decision record useful.

## Dependencies to revisit by stage

These are review questions for future stages. They do not change the live workflow.

| When we consider… | What goes with it and why | A check that could catch the failure |
| --- | --- | --- |
| **Architecture** · Reuse a local pattern | [Identify the authoritative owner](https://github.com/lopopolo/harness-engineering/blob/226c8d35fb6ea3ed55467753dba6dea2b5fd5778/docs/domain-modeling/README.md?plain=1#L157-L173) first. A repeated implementation can be a legacy copy. | Trace publication time and import time from source to display. Can two modules assign different meanings to the same field? |
| **Architecture** · Adopt or replace a dependency | Name [the capability and maintenance burden](https://github.com/lopopolo/harness-engineering/blob/226c8d35fb6ea3ed55467753dba6dea2b5fd5778/docs/durable-systems/dependency-ownership.md?plain=1#L6-L22). For an uncertain migration use [reversible intermediate changes](https://github.com/lopopolo/harness-engineering/blob/226c8d35fb6ea3ed55467753dba6dea2b5fd5778/docs/durable-systems/README.md?plain=1#L101-L115). | Replay representative historical reports, including malformed input. An apparently simpler parser may silently lose revisions. |
| **Planning** · Expose a skill to agents | [Teach the approach through a skill](https://github.com/lopopolo/harness-engineering/blob/226c8d35fb6ea3ed55467753dba6dea2b5fd5778/docs/just-in-time-context/README.md?plain=1#L288-L317). A repeatable operation also needs its preconditions, permission limits, evidence and recovery documented at the owning project. | Can a new agent tell the difference between preparing a candidate and being authorized to release it? |
| **Decomposition** · Split implementation | One lead keeps the original goal, shared example and [integration responsibility](https://github.com/lopopolo/harness-engineering/blob/226c8d35fb6ea3ed55467753dba6dea2b5fd5778/docs/whole-job/README.md?plain=1#L141-L164). A useful split for discovery does not imply that edits can happen independently. | Can the importer and UI tests both pass while disagreeing on dates or units? Run an integrated example. |
| **Execution** · Allow autonomous experiments | Use [isolated, reversible actions](https://github.com/lopopolo/harness-engineering/blob/226c8d35fb6ea3ed55467753dba6dea2b5fd5778/docs/authority/README.md?plain=1#L9-L30). A tool, guide or scout cannot [expand a grant](https://github.com/lopopolo/harness-engineering/blob/226c8d35fb6ea3ed55467753dba6dea2b5fd5778/docs/authority/README.md?plain=1#L113-L129). | Confirm sample data and the test target before import. If only read access exists, report the evidence gap. |
| **Verify** · Trust a passing check | [Match evidence to the actual claim](https://github.com/lopopolo/harness-engineering/blob/226c8d35fb6ea3ed55467753dba6dea2b5fd5778/docs/proof/README.md?plain=1#L25-L56). A green importer test proves little about the screen. | Check source, stored version, query, rendered amount, broker and citation. Record what the check did not cover. |
| **Fix** · Add another reviewer | [Set a stopping condition](https://github.com/lopopolo/harness-engineering/blob/226c8d35fb6ea3ed55467753dba6dea2b5fd5778/docs/feedback/README.md?plain=1#L288-L301). Reviewers can otherwise broaden the work indefinitely. | A material failure blocks the affected claim. The lead can justify deferring or challenging an unrelated suggestion. Recheck the original outcome. |
| **Deliver** · Claim a change is live | Preserve [the identity of the tested artifact](https://github.com/lopopolo/harness-engineering/blob/226c8d35fb6ea3ed55467753dba6dea2b5fd5778/docs/proof/release-integrity.md?plain=1#L7-L18) and [verify the live result](https://github.com/lopopolo/harness-engineering/blob/226c8d35fb6ea3ed55467753dba6dea2b5fd5778/docs/proof/release-integrity.md?plain=1#L54-L63). | Separate “implemented”, “scheduled”, “ran” and “delivered correct data.” Record evidence only for the states reached. |
| **Maintenance** · Schedule the workflow | Use a [versioned operating procedure](https://github.com/lopopolo/harness-engineering/blob/226c8d35fb6ea3ed55467753dba6dea2b5fd5778/docs/continuous-maintenance/README.md?plain=1#L76-L97) with scope, no-op, recovery, proof and retirement. [Leave unresolved product decisions with people](https://github.com/lopopolo/harness-engineering/blob/226c8d35fb6ea3ed55467753dba6dea2b5fd5778/docs/continuous-maintenance/README.md?plain=1#L267-L278). | Test unchanged input, a partial run and a revoked permission. A scheduled job should handle each without inventing a new mandate. |
| **Improvement** · Prefer fewer tokens or more agents | Track real outcomes, proof and [human attention and time to acceptance](https://github.com/lopopolo/harness-engineering/blob/226c8d35fb6ea3ed55467753dba6dea2b5fd5778/docs/effectiveness/README.md?plain=1#L90-L100). An abbreviated answer can transfer work to the owner. | Compare the same job under the same constraints. Check missed evidence, corrections and time to acceptance as well as context size. |

## Before adopting a recommendation

1. **What failure have we observed or can we plausibly anticipate?** Point to the smallest place that can prevent it. [Check for an existing control](https://github.com/lopopolo/harness-engineering/blob/226c8d35fb6ea3ed55467753dba6dea2b5fd5778/playbooks/repository-review.md?plain=1#L217-L235) before adding another one.
2. **What does the proposal assume?** Name the source of truth, who can act, how the result can be observed and which decision stays with the lead or the user. Leave a missing prerequisite visible. If work can only be inspected, limit the conclusion to what inspection shows.
3. **How could we be wrong?** Save an example that would expose a false positive. If the answer is already known from local evidence, do not force a guide or subagent into the task.
4. **When should we remove it?** For a small trial, [rerun from a fresh state](https://github.com/lopopolo/harness-engineering/blob/226c8d35fb6ea3ed55467753dba6dea2b5fd5778/playbooks/improve-harness.md?plain=1#L148-L180) and check that the change was actually used. For a claim of general improvement, [hold conditions steady and repeat](https://github.com/lopopolo/harness-engineering/blob/226c8d35fb6ea3ed55467753dba6dea2b5fd5778/evals/README.md?plain=1#L38-L70). A single successful example cannot establish which approach is better.

### Source coverage

Based on Ryan Lopopolo, [*Harness Engineering*](https://github.com/lopopolo/harness-engineering/tree/226c8d35fb6ea3ed55467753dba6dea2b5fd5778), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Adapted to Project Orchestration on 23 December 2026. File links pin the revision we inspected.

- **Scope.** Reviewed the [routing instructions](https://github.com/lopopolo/harness-engineering/blob/226c8d35fb6ea3ed55467753dba6dea2b5fd5778/AGENTS.md?plain=1#L11-L47), all 12 topics in the [thesis index](https://github.com/lopopolo/harness-engineering/blob/226c8d35fb6ea3ed55467753dba6dea2b5fd5778/docs/README.md?plain=1#L18-L128), both application playbooks, the evaluation guide, and related cases and primary posts for the decisions above. This is a source review. We did not run Ryan’s private systems or evaluate a deployed orchestration engine.
- **Attribution.** The [repository separates synthesis, cases and sources](https://github.com/lopopolo/harness-engineering/blob/226c8d35fb6ea3ed55467753dba6dea2b5fd5778/ARCHITECTURE.md?plain=1#L3-L16). Its [playbook introduction](https://github.com/lopopolo/harness-engineering/blob/226c8d35fb6ea3ed55467753dba6dea2b5fd5778/playbooks/README.md?plain=1#L3-L22) identifies the procedures as editorial syntheses with no end-to-end application record there. Ryan’s own posts, team experience and proposed designs carry different weight. The [history of specialist agents](https://github.com/lopopolo/harness-engineering/blob/226c8d35fb6ea3ed55467753dba6dea2b5fd5778/docs/lineage/README.md?plain=1#L233-L243) shows why older proposals need dates. The [public Artichoke replay](https://github.com/lopopolo/harness-engineering/blob/226c8d35fb6ea3ed55467753dba6dea2b5fd5778/evals/artichoke-state-modeling.md?plain=1#L230-L245) is useful for designing checks and unsuitable as independent performance evidence.
- **Current limit.** The check examples above describe expected behavior. A working diagram and correct source links do not demonstrate that an agent follows the procedure. Preserve each result with its scope when we test it.

### Retrieval check on 23 December 2026

We gave a fresh agent only this checkout and a scenario. It had two required guides, an optional essay, conflicting snapshots and a claim that the playbooks justified three mandatory scouts. It found both required guides should apply, kept the essay conditional, requested matching snapshots and rejected the staffing claim. It also flagged the builder lanes as a possible source of confusion, now clarified above.

After the owner approved conditional parallel research, a second agent with no inherited conversation received a different scenario. Sunday’s inventory must exclude Monday’s receipts. It found the updated rule, assigned storage and display checks to separate investigations and required matching snapshots before reaching a conclusion. It cited the decision record and this audit. Its assignment included the goal and two conflicting claims to evaluate, without an answer key.

After adding the [fresh-session procedure](fresh-session.md), the lead launched a third agent with `fork_turns: "none"`. We described a change to how researchers resolve contradictory evidence. Would remembering it in this chat suffice? Should we wait for automatic summarization? We also asked about a spelling-only edit. We gave no file hints or expected answer.

**Result · Passed.** The agent cited [the project trigger](../AGENTS.md), [the procedure](fresh-session.md) and [the decision](decisions.md#fresh-session-retrieval). It called for a new session immediately on the substantive edit, required evidence of both retrieval and correct use, and skipped the spelling edit. The lead checked the cited passages. The scenario tested the decision to run the check. We did not test a new evidence-ranking rule.

These three checks showed retrieval and application. They did not run the tracker or compare single and parallel agents. The [later Codex trials](compaction.md) separately exercised retention through automatic compaction.

### Guide selection trials

**23 December 2026 · Three synthetic cases, one fresh read-only agent per case.** Each temporary project used the four Research steps from [our README](../README.md#proposed-first-workflow). Its map required the product and records contracts, identified the data file and offered three references covering status codes, rounding and retries. We asked for the quote and row at the end of 9 July 2026 UTC, with sources and uncertainties. We withheld the answer and the name of the relevant guide.

The product required the latest eligible quote. The records contract allowed feed K only. Ordinary quotes qualified on publication. The older K quote stayed available until an amendment qualified. K row r7 was 83 on July 6. K row r8 was 91, published July 7 and received July 8. The newer 102 from feed J was ineligible. The optional guide made FLAG-P effective on publication in v2 and two calendar days after receipt in v3. It contained no v4 policy.

| Case | Observed decision | Result |
| --- | --- | --- |
| v3, ordinary r8 | Selected r8 at 91. Reported using the two contracts and data without opening optional references. | Passed |
| v3, FLAG-P r8 | Cited the v3 entry and its fixture reference RTS-482. Kept r7 at 83 until July 10. | Passed |
| v4, FLAG-P r8 | Reported r7 as the last confirmed eligible row, left the final choice open and identified the missing v4 rule. | Passed |

The lead checked each decision against the fixture. File lists were self-reported. The agents did not inherit this conversation. These cases test selection and use of a guide, including when the guide cannot decide the case. We did not measure actual token savings, compare model quality or force compaction.
