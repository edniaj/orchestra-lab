# Reproduce the Django trial

The [plan](protocol.md) describes the question, budget and scoring. The six JSONL logs are the source records. [Case 0](block-0.jsonl), [case 1](block-1.jsonl), [case 2](block-2.jsonl), [case 3](block-3.jsonl), [case 4](block-4.jsonl) and [case 5](block-5.jsonl) include the worker requests, file and line lookups, replies and Codex usage reports. The jobs used no private repository data.

## Offline score replay

The scorer compares each method with direct Codex within each compaction condition. For the [hardest case and complete comparison](../baseline.md), run `node workflow/pilot/scorecard.mjs`. Run `node --test workflow/pilot/baseline.test.mjs` to check the comparison logic.

Run in the project root with Node.js 24.24.0. This step checks the recorded outcomes and regenerates the small summary table and CSV. It makes no model calls and needs no Django installation.

```powershell
node workflow/pilot/django/score.mjs
```

[The CSV](outcomes.csv) has one row for each method on each ticket and condition. Join on `id` and `role`. The [grader output](grades.json) includes control results, candidate lines, cache hits, skipped tests and checksums. The [usage file](usage.json) separates workers. The [combined log](records.json) is the machine-readable union of the six event logs.

## Rebuild the data and run tests independently

I used Git 2.56.1.windows.2, Python 3.12.3, an isolated virtual environment, SQLite 3.45.1 in memory and the pinned [Django checkout](https://github.com/django/django/tree/47fe39af56ecd0ad73b9c7562511015e96b91b80). The first four commands prepare a fresh temporary directory and a checkout outside the project. Package and Git downloads require network access. No model login is needed for replay.

```powershell
$d = Join-Path ([IO.Path]::GetTempPath()) ('django-pilot-' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $d
git -c core.autocrlf=false clone --depth=1 --single-branch --branch 5.2.8 https://github.com/django/django.git "$d/django"
py -3.12 -m venv "$d/.venv"
$python = "$d/.venv/Scripts/python.exe"
& $python -m pip install --only-binary=:all: asgiref==3.9.2 sqlparse==0.5.5 tzdata==2025.2
$p = 'workflow/pilot/django'
node "$p/prepare.mjs" "$d/django" "$d/corpus.json"
node "$p/bench.mjs" collect
node "$p/audit.mjs" "$d/corpus.json"
node --test "$p/source.test.mjs"
& $python -B -m unittest discover -s $p -v
& $python -B "$p/grade.py" --repo "$d/django" --record "$p/records.json" --out "$p/grades.json" --approved "$p/approved.json"
node "$p/score.mjs"
```

Use a clean copy if you need to keep the previous derived reports byte-for-byte. Git line-ending conversion can invalidate hashes. The source loader checks blob IDs and the index of the versioned corpus. Benchmark agents can search 5,520 text files, including every Python file. Other file types include binary assets and non-UTF-8 text. The model cannot access the Git history, grading code, file mutation definitions or supplemental tests. Source results are bounded to 22 lines per literal search or a 70-line excerpt with character caps. This is a constraint of our evaluator.

## Fresh runs

Only use the following commands for a new model experiment. They consume Codex allowance. Start from a separate copy of the harness and the same project references. Keep the existing recordings intact. The recorder creates logs exclusively to prevent accidental overwrite. Use an empty output directory by copying the project without its six existing `block-*.jsonl` files. The run order used one process per list, in parallel. Each block runs two scouts, five leads and a separate handoff writer. The model is the CLI default, so compare the recorded model and CLI version before pooling runs.

```powershell
node "$p/bench.mjs" --live "$d/corpus.json" 0,2,4
node "$p/bench.mjs" --live "$d/corpus.json" 1,3,5
```

Then repeat from `bench.mjs collect`. The app server uses a new, temporary conversation for each worker. Only the early condition supplies a thread-local compaction threshold. Additional host instruction text, tools, model behavior and scheduling can vary across installations. The output logs reproduce what happened here. Future model replies can vary.

The grader accepts exact restorations automatically. Safe single-line alternatives may be reviewed and whitelisted via `--approved` as an array of file, line and replacement objects. Unapproved alternatives remain unresolved and never execute. The host tests the effective source tree once per distinct content and suite. A repair which restores identical bytes reuses the clean result. Pass counts therefore describe outcomes of candidate patches, not independent executions of the entire test suite for every lead.

## Source and scope

Django code excerpts, the two local mutation definitions, and the small model patches are covered by the [Django license](DJANGO-LICENSE.txt). Copyright Django Software Foundation and individual contributors. This benchmark was prepared independently. The [benchmark sources](../benchmark.md#what-was-compared) identify adaptations and [the protocol](../protocol.md#reference-copies) includes the original license and attribution for Ryan's material. [HumanLayer source and license](../reference/humanlayer-skills/SOURCE.md) · [pstack method and limits](../context.md#harder-cases-with-pstack)
