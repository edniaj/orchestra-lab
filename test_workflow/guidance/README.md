# Project guidance for the Django study

The [root map](overlay/AGENTS.md) and nine [topic guides](overlay/guides/) are the entire documentation change. Links in the map resolve at the Django checkout root. A separate author used the clean repository without seeing mission tickets or solutions. The map shows how to find code, local documentation and tests. It supplies no mission-specific design, expected outcome or patch.

| Local material | Purpose |
| --- | --- |
| `.benchmarks/django-5.2.8` | Original Django at `47fe39af56ecd0ad73b9c7562511015e96b91b80` |
| `.benchmarks/django-5.2.8-guided` | Separate local checkout at the same revision with this overlay copied into its root |
| `guidance/overlay/` | Reproducible source of the added files. The local checkouts are ignored by Git. |

## Preparing future attempts

Use a fresh isolated copy of the pinned base and an identical mission fixture for each attempt. Do not give participants the experiment folder, this parent project's instructions, another method's guidance or any prior session history. Both setups retain Django's normal documentation and tests.

For a guided attempt, copy only the contents of `overlay/` into the trial root after checkout. A Git checkout alone omits the untracked map and guides. Include the root map once at startup for each participating agent, including fresh workers. Count it in input. Let the agents decide which deeper guides to read. No extra research prompt goes to either Codex control.

Before release, preserve the exact input manifest and record the root map delivery separately from optional guides opened and rules applied. Treat accidental map exposure in an original attempt and missing map delivery in a guided attempt as protocol deviations. Keep the overlay out of submitted patches. Replace neither reference checkout with a working trial.
