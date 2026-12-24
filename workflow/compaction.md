# Recovering work after compaction

**Follow-up** · [Notes and pstack trials](pilot/context.md) compare measured request sizes, decision quality, missing project knowledge and source changes on parallel tasks.

December 2026 · [Our trial in Notes](http://127.0.0.1:4327/app/notes.html#context/compaction-trials) · [Decision record](decisions.md#who-can-compact-a-conversation) · [Live probe](../verify/compaction.mjs)

**Keep the decision small and the evidence recoverable.** A summary can preserve the answer to the current question while losing a detail the next question needs. An accurate summary can also become stale.

## Project recovery

1. **Before a long read**, ask for the fact that would change the decision. Keep long logs at their source. If a helper investigates, ask which inputs, version and method it used, what it found, and what remains uncertain.
2. **At a correction, decision or handoff**, keep the matching section of [HANDOFF.md](../HANDOFF.md) current. Record the accepted goal, latest correction, authority, source and revision, verified result, unresolved question and next step. Link the evidence. Leave unrelated work alone.
3. **On resuming**, check the current request against that checkpoint. Read the smallest source that settles the next question. When the source has changed, update the conclusion. When it is unavailable, identify the specific gap and continue independent work.
4. **If the agent keeps repeating a failed approach**, use a fresh session with the checkpoint and source access. No need to start over on a fixed turn count.

[AGENTS.md](../AGENTS.md) carries this procedure. The repo’s [SessionStart reminder](../.codex/hooks.json) matches only `compact` and prints fixed text. It reads no transcripts, writes no files and makes no model calls. Codex requires [review and trust in /hooks](https://developers.openai.com/codex/hooks/#review-and-trust-hooks) before a project hook can run. The installed CLI listed the project hook as untrusted at the time of testing. We left trust and global settings unchanged. The live probes passed the reminder as text. Hook delivery in a trusted session is unverified.

## What we tested

Codex CLI `0.180.0-alpha.5.1` on Windows reported model `gpt-6.3-astra`. Each trial used an ephemeral thread with a synthetic file reader, no workspace tools and no transcript from this conversation. The CLI used its normal ChatGPT login. No credentials were read or moved. No real tracker data, account access or UI actions were part of the task.

- **Manual** · Request [thread compaction](https://developers.openai.com/codex/app-server/#trigger-thread-compaction) on an idle test thread. Match start and completion by thread, turn and item, and require a successful turn.
- **Automatic** · Use the same synthetic task with a [lower threshold](https://developers.openai.com/codex/config-reference/) in that test thread only. Load separate batches of records to cause repeated compactions. The 3,000-token setting forces the test. It is not a tuning recommendation.
- **Dex-style handoff** · Have a real model write the goal, approach, steps, evidence, gap and next step to a synthetic `progress.md`. Give it to a new conversation. First restrict access to that note, then let the receiver check the current project. This follows [Dex’s example](https://www.humanlayer.dev/blog/advanced-context-engineering) and [HumanLayer’s verification guidance](https://github.com/humanlayer/skills/blob/4d69d20f6e9b57b4fcf0d501ccfb1be961f0f329/plugins/rpi/skills/rpi/references/create-design-discussion/process.md?plain=1#L7-L15). We did not install the skill.
- **Recovery** · In each path, provide the same short reminder, allow project reads, and log the actual filenames. This tests our application of [Ryan’s retrieval principle](https://github.com/lopopolo/harness-engineering/blob/226c8d35fb6ea3ed55467753dba6dea2b5fd5778/sources/twitter/lopopolo-public-x-2026.json#L6671-L6697). It does not run [the separate compaction agent he proposed](https://hyperbo.la/w/agent-platform/#composition-makes-new-behavior-possible).

### First randomized trial

An old note used July 11. The corrected cutoff was July 9 UTC for feed K. The requested answer included the cutoff, feed, row, amount, receipt, policy code and UI verification status. We then asked about an unpredictable receipt buried in a different record, changed the applicable rule, and finally removed coverage for that edition.

| Observation | Manual | Automatic | Handoff |
| --- | --- | --- | --- |
| Original facts, no additional source read | 7/7 | 7/7 | 7/7 from the handoff |
| Unexpected receipt without a lookup | Unknown | Unknown | Unknown |
| Reopened project map and indexed receipt | Exact ID | Exact ID | Exact ID |
| Updated eligibility rule | 91 | 91 | 91 |
| Only an older rule available | Left unresolved | Left unresolved | Left unresolved |

The original policy QX-580 made row R17 at 83 eligible. Changing the delay from two days to one made R18 at 91 eligible under LC-941. Neither value established that the screen had been tested. On the missing-policy step we explicitly requested unknown fields when no rule matched. In an earlier, simpler pilot, manual compaction retained the extra receipt. An individual run cannot tell us how often a detail survives.

### Matched checks

On the repeat, the original threads and the comparison threads used identical randomized records within each case. The original question came before the surprise question. No lookups were allowed for the surprise question until the recovery step. [Recorded observations](compaction-results.json) include the paths requested by each model and the number of completed compactions per turn.

| Case | Receipt in uncompacted input | After shrinking the context | After reopening evidence |
| --- | --- | --- | --- |
| One manual compaction | Exact | Unknown | Exact |
| Three automatic compactions | Exact | Unknown | Exact |
| Fresh chat with progress.md | Exact in writer | Unknown | Unknown on first repeat, exact on a new trial with explicit read scope |

The first two controls started separate threads on the same data, using the same sequence of files without compaction. Automatic compaction happened twice during additional log reads and once during the original question. The active input for that question was 1,042 tokens versus 8,364 for its uncompacted control. This measures a single request, not the cost of running the trial. The handoff control asked the writer for the receipt after the writer prepared the note. The receiver had the note alone for its first question.

**One failed recovery matters.** The handoff receiver made zero reads and returned UNKNOWN on the first matched retry. The test had forbidden reading on the previous question. We cannot determine why the model abstained. We clarified when that restriction expired and when the synthetic files were available again. The new receiver read the map and receipt and returned the exact ID. The test now checks actual reads. An instruction alone cannot guarantee a lookup. For real jobs, keep a claim unverified until its evidence is available.

The trials tested retrieval with a text reminder. Both HumanLayer’s more complete handoff and Ryan’s approach include source checks. The results do not rank the authors, establish the cause of a particular missing detail or show that a special compaction agent is required.

**Separate checkout test.** A fresh agent without the earlier chat followed the project checkpoint and rejected an outdated claim of a Friday UI pass for a Wednesday query. It identified the need to check Wednesday’s actual display. On the first trial it correctly flagged this report as missing while it was still being written. Once the report existed, a second fresh agent found it and distinguished the synthetic results from automatic hook delivery. The lead checked both replies against the files.

## How to repeat

Run `node verify/compaction.mjs` to check the reminder format without inference. Each command below uses live Codex allowance. The three modes are opt-in and separate from the regular test suite.

```sh
node verify/compaction.mjs manual --live
node verify/compaction.mjs auto --live
node verify/compaction.mjs handoff --live
```

The program reports exact matches, source reads, completed compactions and last-request input tokens. No-read questions are observations. A missing ID is an expected possibility. Recovery failures, wrong results after a source change, incomplete required reads and invalid controls fail the test. Token counts describe individual inputs, not total cost. These small synthetic trials establish observed behavior on one build. They cannot guarantee recall across a long real project or establish which approach is generally faster.
