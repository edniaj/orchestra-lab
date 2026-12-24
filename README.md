# Orchestra Lab

This project includes the native Codex runner, editable design board, engineering notes, decisions and benchmark reports. For a smaller install, use the [standalone runner](https://github.com/edniaj/orchestra).

## Start locally

Use Node.js 24.4 or later and Git. From the project root run the offline checks and then start the local board.

```sh
node verify.mjs
node board-server.mjs
```

Open the [board](http://127.0.0.1:4327/app/board.html), [Mermaid workflow](http://127.0.0.1:4327/app/mermaid.html) or [notes](http://127.0.0.1:4327/app/notes.html). Board and review changes save to files in this checkout. Keep private notes out of public pushes.

For actual runs install the native Codex CLI with dynamic tools and sandbox support, sign in on this device and read the [runbook](workflow/implementation.md). Live calls consume your allowance. Use secret-free projects and trusted commands. See the [sample brief](example.brief.json).

**Adaptive reasoning is optional.** Tell Codex "Use Orchestra with adaptive effort" or set `"effort": "adaptive"` in the brief. The runner assigns Medium, High or XHigh per job using [these rules](workflow/implementation.md#adaptive-reasoning). No other setting is needed. Fixed briefs keep their original level. The published benchmark used fixed Medium. Adaptive runs may use more credits and have not been benchmarked.

## Starting in a new Codex chat

Keep one checkout of Orchestra on each device. Open a separate target project in Codex. Replace `<orchestra-folder>` with the path to this checkout. Here is a prompt you can reuse.

> Use the native runner at `<orchestra-folder>/orchestra.mjs` on the current project. Build a simple financial tracker with manual income and expense entries, a monthly balance and local storage. Use synthetic examples only. Prepare a local Git project if needed and keep the brief outside it. Show me the scope, acceptance examples and test commands for confirmation. After I confirm, run Orchestra, report the checks and show me the patch before applying it.

This is a chat prompt. The CLI accepts a JSON brief. The chat can write it for you. For a new project, establish a runnable starter and real checks before starting the automated build. If the scope and checks are already confirmed, the chat can use `run` directly.

A run prints its local directory. Keep that path to check progress with `node orchestra.mjs status RUN_DIR` or continue interrupted work with `node orchestra.mjs resume RUN_DIR`. A new chat needs the path. Run records stay on the original device.

## Study archive

- [Workflow decisions](workflow/decisions.md), [source audit](workflow/audit/principles.md) and [skill inventory](workflow/audit/skills.md)
- [Progressive disclosure study](test_workflow/experiment_2/progressive/findings.md)
- [Full workflow comparison](test_workflow/full_stack/findings.md), [by workflow](test_workflow/full_stack/results/by_arm.csv) and [by mission](test_workflow/full_stack/results/scorecard.csv)
- [Context cost analysis](test_workflow/context_cost/README.md) and [follow-up comparison](test_workflow/context_cost/rerun/by_arm.csv)

This is a public source snapshot. It excludes private Git history, local configuration, remote machine launchers, raw session logs, generated patches and machine-specific benchmark assets. Session identifiers in reports are pseudonymized and local evidence paths are omitted. Some historical links and replay steps require those original files. The host-dependent tests and archived replays require separate fixtures. The Windows benchmark quota monitor in this copy can only read usage. The workflow runner uses Codex. The Claude integration under the benchmark directory belongs to the comparison experiment.

The pinned [pstack sources](vendor/pstack/README.md) retain their [MIT license](vendor/pstack/LICENSE). See the [Mermaid license](app/vendor/mermaid.LICENSE) and source attributions in the notes.
