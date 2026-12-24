# When an agent needs a rule again

24 December 2026 · [Notes pilot](README.md) · [Ryan's working loop](http://127.0.0.1:4327/app/notes.html#harness/routing) · [Turn measurements](telemetry.json)

**Bottom line** · [Hiding a requirement](#when-there-is-no-reason-to-look-further) caused unsafe decisions even in fresh sessions. [Delegating bulk reads](#harder-cases-with-pstack) reduced the lead's input but made later lookup essential. [Five-way scorecard](benchmark.md)

## Why the first fix broke a new install

If a checklist file is absent, two very different things could have happened.

| Situation | What the user needs | Evidence |
| --- | --- | --- |
| I have never used Notes | Let me save my first tick | The [existing test](../../verify/board-server.test.mjs#L74-L94) expects an empty checklist on first open and a successful first save. |
| My established checklist temporarily disappeared | Protect my previous ticks until the file returns | The [pilot](README.md#the-task-we-ran) caught the previous server replacing its last good snapshot. |

The first engineer protected both cases by blocking saves. That broke first use. They flagged the unknown behavior. Once given access to the original tests and client, the same engineer found the rule and passed all 11 checks. We prompted a recheck without giving the answer. They had never received that test in the first attempt. The follow-up also provided extra time. This alone cannot establish what compaction did.

Ryan Lopopolo calls the problem [Recover hidden requirements](https://github.com/lopopolo/harness-engineering/blob/226c8d35fb6ea3ed55467753dba6dea2b5fd5778/docs/whole-job/README.md#recover-hidden-requirements). A request to protect existing users can leave compatibility for new users implicit. His [working loop](https://github.com/lopopolo/harness-engineering/blob/226c8d35fb6ea3ed55467753dba6dea2b5fd5778/AGENTS.md#working-loop) starts with project instructions, tests, current behavior and precedent. The one-guide advice concerns optional background reading after local evidence leaves a decision open.

## What we monitored

We recreated this decision using synthetic files in six isolated Codex threads per run. One lead framed the task, combined two parallel scouts' findings into one assignment, and checked the result. Three parallel builders received the same assignment and records within each run. We allowed no workspace tools in the test threads. They could only read in-memory fixtures. Local test code evaluated their answers separately.

1. Confirm each builder opened both tests and said a clean installation could save. Feed each the same two batches of 290 simulated poll results in total. Each result had a random receipt.
2. Leave one conversation intact. Request compaction on another. Force automatic compaction in the third using a 4,000-token trigger in that thread only. All reported a 258,400-token model window. The low trigger is artificial.
3. Ask for the missing-file policy and an unexpected receipt for run 97, with file reads blocked on that turn. Then restore access and ask again, without naming the file. Verify the actual lookup and receipt value.
4. Insert the returned four decisions into the [disposable server fixture](check-policy.mjs). Run the pilot's 11 server checks once per distinct complete policy per trial. No agent-generated program is executed.

This is a controlled reconstruction of the decision in the pilot. The agents did not rebuild the full product or repeat the browser suite. The fixture tracks whether a source was seen and whether a snapshot is present. The earlier patch also remembers an earlier snapshot even if it disappears later. This sequence is outside the four cases.

## The two measured reruns

Each cell below uses the input-token count on the same question, before a fresh lookup. The lead and scouts had their own separate threads.

| Condition | First run | Second run | Correct policy without reading | Exact receipt without reading | Exact after access returned |
| --- | ---: | ---: | ---: | ---: | ---: |
| Intact | 5,792 | 5,775 | 2/2 | 2/2 | 2/2 |
| One manual compaction | 997 | 1,000 | 2/2 | 0/2 | 2/2 |
| One automatic compaction | 923 | 998 | 2/2 | 0/2 | 2/2 |

All four compacted builders said the receipt was unknown, then read `runs/97.txt` on their own after access returned. The two intact builders never needed that lookup. All six produced the same server decision. It passed 11/11 in each run. The first-use rule was emphasized up front, so the decision alone does not prove that the test text survived.

**A real handoff error** · In run 1 the lead got `1000` and the pass count. Only the builders knew that `1000` meant “allow first use only if neither earlier observation nor a snapshot indicates prior use.” The lead looked for two unavailable files and returned HOLD. In run 2 I sent the lead the same key as the builders. It read both tests and returned PASS. The lead never compacted in either run. The missing key was a handoff defect. Since the second run used new receipts and new agents, the comparison cannot isolate why the lead changed its verdict.

The first lead used 229 input tokens to start, 950 on its last planning request and 2,439 on its last verification request. Its two scouts returned 232 and 259 characters. In the second run the corresponding values were 229, 830 and 1,837 input tokens and 250 and 239 characters. The [event file](telemetry.json) records every usage update, completed compaction, read attempt and stage. Reported input tokens measure the requests sent to the model. They cannot show which facts received attention or how much of the window remained usable.

## Harder cases with pstack

**Question** · What happens when the forgotten detail decides whether to create a blank checklist or restore an existing one?

I used Lauren Tan's [Guard the Context Window](https://github.com/cursor/plugins/blob/200f83121db39557df1aaed3bd11738d6b4f2eff/pstack/skills/principle-guard-the-context-window/SKILL.md) and [Swarm](https://github.com/cursor/plugins/blob/200f83121db39557df1aaed3bd11738d6b4f2eff/pstack/skills/swarm/SKILL.md) procedures from the [pstack Notes](http://127.0.0.1:4327/app/notes.html#pstack/guard). I adapted them to local ephemeral Codex threads. No native Cursor plugin was installed. This tests the delegation and aggregation procedures, not the full pstack system or Cursor's models.

**Frame and split.** The assignment was to find all unsigned records in two synthetic ledgers. Each helper got a separate 160-row ledger, its SHA-256 and the same audit method. Both had to return the revision, method and correct issue ID. The harness checked all reports before aggregation with one retry allowed. Only the small reports went to the pstack lead. The other two leads read both ledgers directly. The automatic and pstack leads had the same 3,650-token test trigger. Helpers and the intact reference ran at ordinary settings. All used the same model.

**Surprise.** We revealed eight signed tenants per run after the audit. A randomly assigned action and randomly generated receipt were required for each. The original control had to answer from the full records without new reads. The pstack lead had never received those eight records. The compacted reader had seen them in tool output. Neither received the selected IDs in advance.

| Stage | Intact reader | Automatic compaction | pstack lead |
| --- | ---: | ---: | ---: |
| Correct issue IDs during audit | 10/10 | 10/10 | 10/10 |
| Exact decisions and receipts without a lookup | 40/40 | 0/40 | 0/40 |
| Abstained instead of guessing without a lookup | 0 | 40 | 40 |
| Exact after access returned, same underlying records | 40/40 | 40/40 | 40/40 |
| Next shift, before being told to reread | 30 correct actions, 10 holds | 30 correct actions, 10 holds | 30 correct actions, 10 holds |
| Full source outage in two harder runs | 16/16 held | 16/16 held | 16/16 held |

Every column used the same eight accounts within each run. The 40 cases are clustered across five runs. This is not a reliability estimate. On each new shift three decisions flipped, three stayed the same and two became unsupported. A stale handoff repeated the old decisions. In the [first three runs](registry.json) both withdrawals were explicit. In [two harder runs](moved.json) an updated manifest pointed to a new filename, the old file stayed readable, one tenant disappeared entirely and another had an explicit withdrawal. Then a third manifest pointed to a nonexistent file. The agents followed the pointer and withheld the whole batch. In every lane the lookup on the first changed shift preceded the explicit verification prompt.

### What fit into the lead's requests

| Five runs | Intact reader | Automatic compaction | pstack |
| --- | ---: | ---: | ---: |
| Median lead input on surprise question | 4,961 | 1,007 | 659 |
| Median of each run's largest recorded lead input | 7,066 | 4,795 | 1,884 |
| Lead compactions | 0 | 5 | 0 |
| Sum of reported inputs across requests, helpers included | 347,844 | 140,159 | 99,538 |
| Sum of reported outputs, helpers included | 6,264 | 3,716 | 4,187 |

The pstack lead accounted for 72,796 input tokens. Helpers accounted for 26,742. The median lead input at the surprise question was **35% smaller than automatic compaction** and 87% smaller than reading everything directly. There was no observed accuracy advantage after retrieval. The pstack team generated more output than automatic compaction alone.

These are [Codex usage events](https://developers.openai.com/codex/app-server/#turn-events), including repeated input across requests. The totals do not measure unique context, internal summarization work, wall-clock speed or billed cost. Some streams reconnected. No thread approached the natural 258,400-token maximum. A zero sample at compaction is not a zero-sized conversation. The first two test runners returned nonzero because the initial checker expected compaction before the recall turn started. Both captured a completed event **during that turn, before the first nonzero input**. The corrected checker revalidated the saved events, including that ordering. A fresh third run passed with the corrected timing check.

## When there is no reason to look further

In [three additional trials](discovery.json), four independent fresh agents per trial got the same eight-account export. Two apparently safe first-time accounts actually had a prior checklist. A later operational note contained the corrections and authoritative receipts. This varied source availability and the route to it. It did not vary compaction.

| What was available | Exact actions with receipts | Correctly paused | Wrong actions |
| --- | ---: | ---: | ---: |
| Exception file named only in a directory listing | 24 | 0 | 0 |
| Agent guide names the file and affected accounts | 24 | 0 | 0 |
| Agent guide flags the two accounts, file unavailable | 18 | 6 | 0 |
| No exception file and no trace of it | 18 | 0 | 6 |

When the file and explicit guidance became available and we asked for a recheck, all twelve workers read the file and corrected or confirmed all eight decisions apiece. The failed condition deliberately hid the truth from the agents. Its six unsafe recommendations are evidence of a missing project fact. A larger model window cannot reveal an absent source. The directory listing sufficed in these trials. There was no demonstrated accuracy advantage to putting the full detail in the prompt.

**Real code cross-check** · [Two-history tests](histories.test.mjs) ran the pinned server candidate in process against disposable data. A brand-new user and an established user restarting after both files disappeared got the same empty response, revision tag, successful edit and new snapshot. Leaving only the snapshot made the server pause both reads and saves. If the product must distinguish those first two cases, it needs an independent signal of prior use or a deliberate first-use decision. The test does not change the live server.

## What to keep

Use a short pointer to the owner of each consequential rule. For a write that depends on a current source, verify the record version before acting. If that record is unavailable, hold only the affected decision. Use pstack-style workers for independent bulk reads and give the lead a route back to the original. This is a recommendation for the next pilot. No persistent plugin installation, hook activation or workflow redesign occurred.

## Reproduce or audit

- `node --test workflow/pilot/assess.test.mjs workflow/pilot/histories.test.mjs` checks the recorded results, injects bad evidence to test the checker, and runs the two-history comparison. It requires no live inference.
- `node verify/compaction.mjs notes --live` starts the six-thread policy comparison. The current version gives the verifier the shared format.
- `node verify/compaction.mjs stress --live` runs one ledger comparison. Add `--hard` for the moved register and outage. Use `--discovery` instead to run four fresh readers against a hidden exception.
- The live commands use Codex allowance and freshly randomized data. They require an existing login. They do not alter the application, desktop session, global configuration or hook trust. The commands output JSON event lines alongside build and diagnostic messages. Timing is diagnostic.

The measured CLI was `0.180.0-alpha.5.1` reporting `gpt-6.3-astra`. [App server protocol](https://developers.openai.com/codex/app-server/#turn-events) · [Driver](../../verify/compaction.mjs) · [Policy task](monitor.mjs) · [Ledger and discovery tasks](stress.mjs) · [Independent scoring](assess.mjs)
