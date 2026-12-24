"""Audit the nine Tryton and Django attempts. No test or model execution.

Usage: python -B export.py BASE FRESH_DESTINATION
"""
import argparse
import ast
from collections import defaultdict
import json
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import patch
import zipfile

HERE = Path(__file__).resolve().parent
OPUS = HERE.parent / "opus"
sys.path.insert(0, str(OPUS))
import decisions
import report
import export_v2 as audit
import window_report_v2 as window

sys.path.insert(0, str(HERE))
import harness

MISSIONS = {"P01": "stock", "P03": "sales", "P05": "project"}
ARMS = {"A": "Plain Codex", "B": "Codex with map", "C": "V1 without map"}
PREFIXES = {"tryton": "trytond/", "django": "django/", "django_checkout": "django_checkout/",
            "handoff": "handoff/", "regression": "exchange/test_"}
check, digest, load = audit.check, audit.digest, audit.load


def writable(path):
    return harness.editable(path) or harness.is_test(path)


def original(path, starter, library):
    if path.startswith(("trytond/", "django/", "django_checkout/")):
        return library[path]
    if harness.is_test(path):
        return None
    return starter[path]


def area(path):
    return next((k for k, prefix in PREFIXES.items() if path.startswith(prefix)), "other")


def changeset(changes, starter, library):
    """Compare exact contents, including the line endings in the staged framework."""
    edits = {}
    seen = set()
    for change in changes:
        path = change["path"]
        check(writable(path) and path.casefold() not in seen and len(path) < 170, "Invalid edit " + path)
        check(change["before"] == original(path, starter, library), "Wrong original content " + path)
        check(isinstance(change["after"], str) and "\0" not in change["after"]
              and change["before"] != change["after"], "Invalid change " + path)
        seen.add(path.casefold())
        edits[path] = digest(change["after"])
    return edits


def source_review(change):
    """Describe edits without importing any submitted code. Preserve syntax failures."""
    def parse(text):
        tree = ast.parse(text, filename=change["path"])
        members = {}

        def visit(body, prefix):
            for node in body:
                if isinstance(node, ast.ClassDef):
                    visit(node.body, prefix + node.name + ".")
                elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    members.setdefault(prefix + node.name, []).append(ast.dump(node))
        visit(tree.body, "")
        return ast.dump(tree), members

    try:
        old, before = parse(change["before"] or "")
        new, after = parse(change["after"])
    except (SyntaxError, ValueError, RecursionError) as error:
        return dict(parsed=False, parse_error=type(error).__name__,
                    error_line=getattr(error, "lineno", None))
    return dict(parsed=True, ast_changed=old != new, added=sorted(after.keys() - before.keys()),
                removed=sorted(before.keys() - after.keys()),
                modified=sorted(k for k in before.keys() & after.keys() if before[k] != after[k]))


def revisions(folder, row, project, library, hashes, tables, nav):
    """Verify patch chains, fork points, merges, exposed source revisions and saved diffs."""
    sid, starter = row["slot_id"], project["starter"]
    base = hashes | audit.indexed(starter)
    if row["arm"] == "B":
        base["AGENTS.md"] = digest(nav)
    actual = {"lead": {}}
    forked = {}
    ordinal = 0

    def write(files, path, after):
        if base.get(path) == after:
            files.pop(path, None)
        else:
            files[path] = after

    def snapshot(files, changes):
        check(changeset(changes, starter, library) == files, "Saved diff disagrees with edit log")
        for c in changes:
            path = c["path"]
            tables["changes"].append(dict(slot=sid, stage=ordinal, path=path, component=area(path),
                                          original_hash=base.get(path), edited_hash=files[path],
                                          original_lines=len(c["before"].splitlines()) if c["before"] is not None else None,
                                          edited_lines=len(c["after"].splitlines()), **source_review(c)))

    with (folder / "events.jsonl").open("rb") as stream:
        for line in stream:
            e = json.loads(line)
            kind, worker = e["type"], e["worker_id"]
            if kind == "release":
                ordinal += 1
                base.update(audit.indexed(project["updates"][ordinal - 1]))
            elif kind == "assignment":
                child = e["child"]
                check(worker == "lead" and child not in actual, "Invalid helper assignment")
                forked[child] = actual[worker].copy()
                actual[child] = actual[worker].copy()
            elif kind == "patch":
                path = e["path"]
                edits = actual[worker]
                check(writable(path) and e["before_hash"] == edits.get(path, base.get(path)),
                      "Broken patch chain for " + path)
                write(edits, path, e["after_hash"])
            elif kind == "integration":
                child = e["child"]
                initial, changes, lead = forked[child], actual[child], actual["lead"]
                merged = set()
                for path in initial.keys() | changes.keys():
                    before, after = initial.get(path, base.get(path)), changes.get(path, base.get(path))
                    current = lead.get(path, base.get(path))
                    if before == after or current == after:
                        continue
                    check(current == before, "Unexpected merge conflict " + path)
                    write(lead, path, after)
                    merged.add(path)
                check(merged == set(e["files"]), "Inconsistent merge receipt")
            elif kind == "source" and e["status"] == "ok":
                for item in ([e] if e["tool"] == "read_file" else e["excerpts"]):
                    path = item["path"]
                    expected = actual[worker].get(path, base.get(path))
                    check(expected is not None and (item.get("listing") or item["source_revision"] == expected),
                          "Unavailable or wrong source revision " + path)
            elif kind == "milestone":
                snapshot(actual["lead"], load(folder / e["path"])["changes"])
    if (folder / "changes.json").is_file():
        snapshot(actual["lead"], load(folder / "changes.json"))


def module_receipts(folder, row, case, tables):
    """Report module loading separately from successful delivery or direct reads."""
    if not (folder / "evaluation.json").is_file():
        return
    sid = row["slot_id"]
    result = load(folder / "evaluation.json")
    suites = [(s["stage"], "private", s) for s in result["history"]]
    suites += [(4, name, result[name]) for name in ("public", "private")]
    for stage, kind, receipt in suites:
        edited = {c["path"][:-3].replace("/", ".") for c in tables["changes"]
                  if c["slot"] == sid and c["stage"] == stage and c["component"] != "regression"}
        if not receipt["complete"] and receipt["checks"] == [{"id": "module.startup", "status": "error"}]:
            tables["modules"].append(dict(slot=sid, stage=stage, suite=kind, changed=len(edited),
                                          expected=case["db_modules"], startup_error=True))
            continue
        active, loaded = set(receipt["activated"]), set(receipt["loaded"])
        check(set(case["db_modules"]) <= active and loaded <= edited,
              "Wrong active database or unexpected edited module")
        tables["modules"].append(dict(slot=sid, stage=stage, suite=kind, activated=len(active), startup_error=False,
                                      expected=case["db_modules"], changed=len(edited),
                                      loaded=len(loaded), loaded_modules=sorted(loaded),
                                      not_observed=sorted(edited - loaded)))


def describe(row, case, tables):
    sid = row["slot_id"]
    records = {p for update in case["updates"] for p in update}
    read = defaultdict(set)
    snippets = defaultdict(set)
    exposed = defaultdict(set)
    for e in tables["exposures"]:
        if e["slot"] != sid:
            continue
        exposed[e["stage"], e["mode"]].add(e["path"])
        if e["mode"] == "read":
            read[e["path"]].add(e["stage"])
        elif e["mode"] == "snippet":
            snippets[e["path"]].add(e["stage"])
    for s in tables["stages"]:
        if s["slot"] != sid:
            continue
        for key, mode in (("direct", "read"), ("search", "snippet"), ("listed", "listing")):
            paths = exposed[s["stage"], mode]
            for component, prefix in PREFIXES.items():
                s[key + "_" + component] = sum(p.startswith(prefix) for p in paths)
    final = [c for c in tables["changes"] if c["slot"] == sid and c["stage"] == 4]
    summary = tables["audit"][-1]
    summary.update(domain=MISSIONS[row["mission"]], title=case["title"], records=len(records),
                   map_injected=row["root_map_loaded"], v1_lead_prompt=row["arm"] == "C",
                   direct_records=len(records & read.keys()))
    for component, prefix in PREFIXES.items():
        summary["direct_" + component] = sum(p.startswith(prefix) for p in read)
        summary["edited_" + component] = sum(c["component"] == component for c in final)
    checks = {(c["suite"], c["id"].split(".")[-1]): c["status"] for c in row["checks"]}
    for fact in case["facts"]:
        path, test = fact["source"], fact["test"]
        for n in range(fact["stage"], fact.get("until", 4) + 1):
            key = "private" if n == 4 else "history" + str(n)
            tables["rule_observations"].append(dict(slot=sid, stage=n, fact=test, record=path,
                first_direct_stage=min(read[path], default=None), read_by_stage=any(s <= n for s in read[path]),
                first_snippet_stage=min(snippets[path], default=None),
                snippet_by_stage=any(s <= n for s in snippets[path]),
                check=checks.get((key, test)), behavior=fact["rule"]))
    for entry in tables["mutants"]:
        if entry["slot"] == sid:
            entry["target"] = case["mutant_tests"][int(entry["fault"].removeprefix("fault_"))]


def attempt(base, row, plan, library, hashes, seen, tables):
    code = row["mission"]
    folder = base / row["slot_id"]
    name = MISSIONS[code]
    case = harness.case(name)
    project = plan["projects"][code]
    check(harness.signature(case) == plan["freeze"]["fixtures"][code], "Changed mission fixture")
    # The shared audit expects the starter to include every editable original.
    # Include both installed source trees in its local lookup without changing the checkout.
    lookup = dict(project, starter=library | project["starter"])
    adapted = dict(plan, projects={code: lookup})
    adapter = SimpleNamespace(editable=writable, fingerprint=harness.signature, current=harness.current,
                              get=lambda key: harness.case(MISSIONS[key]))
    original_ids = audit.regression_v2._ids

    def ids(result, verdict):
        # grade.py retains a failed application startup as an unsuccessful check.
        if not result or not result["complete"]:
            return set()
        return original_ids(result, verdict)

    # Scope adapters to the audit functions alone. Use the original schedule and report.
    with patch.object(audit, "cases", adapter), patch.object(audit, "regression_v2", SimpleNamespace(_ids=ids)):
        audit.attempt(folder, row, adapted, hashes, seen, tables)
    revisions(folder, row, project, library, hashes, tables, plan["freeze"]["map"])
    module_receipts(folder, row, case, tables)
    describe(row, case, tables)


def chart(output):
    names = {code: harness.case(name)["title"] for code, name in MISSIONS.items()}
    html = window.HTML.replace("Study 1 &nbsp; / &nbsp; Experiment 2", "Tryton and Django &nbsp; / &nbsp; Experiment 2")
    html = html.replace("Lead context by call · Study 1", "Lead context by call · Tryton and Django")
    html = html.replace("The earlier regression rule recorded a different result.",
                        "A hypothetical starter-only check gives a different result.")
    pane = (HERE / "matched.html").read_text(encoding="utf8")
    html = html.replace("</header>", "</header>\n" + pane, 1)
    html = html.replace("showGroup(names[names.length-1]);", """
showGroup(names[names.length-1]);
for (const arm of ['A','B','C']) {
  const team = rows.filter(r=>r.arm===arm);
  const tr = $('matched').insertRow();
  tr.style.cursor='default';
  tr.insertCell().textContent=team[0].setup;
  for (const mission of ['P01','P03','P05']) {
    const r = team.find(r=>r.mission===mission);
    const b = document.createElement('button');
    b.className=['pass','fail'].includes(r.status)?r.status:'review';
    b.textContent=({pass:'Pass',fail:'Fail'})[r.status]||'Review';
    b.setAttribute('aria-label',[r.setup,r.name,b.textContent].join(' · '));
    b.addEventListener('click',()=>{
      showRun(rows.indexOf(r));
      $('group').scrollIntoView({block:'nearest'});
    });
    tr.insertCell().append(b);
  }
  const valid=team.filter(r=>['pass','fail'].includes(r.status));
  const avg=valid.length && valid.every(r=>r.peak!=null && r.capacity)
      ?pct(valid.reduce((s,r)=>s+r.peak/r.capacity,0),valid.length):'Unknown';
  tr.insertCell().textContent=avg;
  for(const key of ['input','output']) tr.insertCell().textContent=valid.length?number(knownSum(valid,key)):'Unknown';
  tr.insertCell().textContent=ratio(valid.filter(r=>r.status==='pass').length,team.length);
}
""")
    with patch.dict(window.NAMES, names), patch.dict(window.ARMS, ARMS), patch.object(window, "HTML", html):
        window.build(output)


def collect(base, freeze):
    """The frozen nine slots define this entire comparison."""
    slots = freeze["rows"]
    expected = {f"{code}-1-{arm}" for code in MISSIONS for arm in ARMS}
    check(len(slots) == len(expected) and {s["slot_id"] for s in slots} == expected,
          "Expected nine distinct assignments")
    check(freeze["domains"] == MISSIONS and freeze["map"].strip() and freeze["research"].strip(),
          "Missing comparison inputs")
    check({p.parent.name for p in base.glob("*/manifest.json")} == expected,
          "Expected one launch per assignment")
    rows = []
    for slot in slots:
        sid, code, arm = slot["slot_id"], slot["mission"], slot["arm"]
        check(code in MISSIONS and arm in ARMS and sid == f"{code}-1-{arm}"
              and slot["phase"] == "scored" and slot["repeat"] == "1"
              and slot["baseline"] == f"{code}-1-A" and slot["effort"] == "medium"
              and slot["compaction"] == "default", "Unexpected assignment " + sid)
        rows.append(report._attempt(base / sid, slot))
    return sorted(rows, key=lambda r: r["started"])


def compare(rows, slots, scores):
    """Aggregate first launches and paired, same-mission deliveries. No gated stages."""
    plan = {s["slot_id"]: s for s in slots}
    block, history, issues = decisions._index(rows, plan)
    check(all(len(runs) == 1 for runs in history.values()), "Every slot needs exactly one launch")
    valid = {key: runs[0] for key, runs in history.items() if runs[0]["status"] in decisions.VALID}
    issues.extend(f"{k} awaits review" for k in plan if k not in valid)
    original = {r["slot"]: r["original_status"] for r in scores}
    check(len(original) == len(scores) and set(original) == set(plan), "Incomplete regression report")
    check(all(r["corrected_status"] == history[r["slot"]][0]["status"] for r in scores),
          "Regression summary disagrees with saved verdict")

    def aggregate(keys):
        result = decisions._summary(keys, history, valid)
        result["original_passes"] = sum(original[k] == "pass" for k in keys if k in valid)
        result["corrected_passes"] = result["passes"]
        for metric in ("public_count", "public_passes", "private_count", "private_passes",
                       "lead_output", "helper_output", "model_requests", "helpers_launched"):
            values = [valid[k].get(metric) for k in keys if k in valid]
            result[metric + "_n"] = sum(v is not None for v in values)
            result[metric] = decisions._known(values)
        return result

    arms = {a: aggregate([k for k, slot in plan.items() if slot["arm"] == a]) for a in ARMS}
    pairs, missions, contrasts = [], [], {}
    for a in ("B", "C"):
        matched = [decisions._pair(s, valid) for s in slots if s["arm"] == a]
        grouped = []
        for pair in matched:
            candidate, plain = pair["slot_id"], pair["baseline"]
            pair.update(status=history[candidate][0]["status"], baseline_status=history[plain][0]["status"],
                        original_status=original[candidate], original_baseline_status=original[plain],
                        original_pass_delta=(int(original[candidate] == "pass") - int(original[plain] == "pass"))
                        if pair["valid"] else None)
            # One pair per mission. Missing outcomes remain unknown in the observed comparison.
            mission = decisions._mission(a, pair["mission"], [pair], valid)
            pair["outcome"] = mission["outcome"]
            grouped.append(dict(mission, slot_id=candidate, baseline=plain, domain=MISSIONS[pair["mission"]]))
        contrasts[a] = decisions._contrast(a, matched, grouped)
        pairs.extend(matched)
        missions.extend(grouped)
    return (dict(block_id=block, stage="review" if issues else "complete", issues=issues, exploratory=True,
                 primary="First-launch verified deliveries", time_weight=0, total=aggregate(list(plan)),
                 arms=arms, comparisons=contrasts), pairs, missions)


def markdown(rows, summary, pairs):
    def fmt(n):
        return "unknown" if n is None else f"{n:,.2f}" if isinstance(n, float) else f"{n:,}"

    def fraction(n):
        return "unknown" if n is None else f"{n:.2%}"

    total = summary["total"]
    lines = [
        "# Tryton and Django delivery comparison · original grader", "",
        "The original regression replay omitted importable public modules. Keep this record for audit. "
        "See the [uniform regrade](fixture_audit/comparison.csv) and [reviewed scorecard](scorecard.csv).", "",
        f"**{total['first_passes']} of {total['first_launches']} first launches passed full automated verification.** "
        f"{total['failures']} failed and {total['unresolved']} await review.",
        "",
        "Each setup attempted stock, sales and project work once with medium reasoning and default compaction. "
        "A pass requires the final public and private checks and a regression test that detects a defect. "
        "Earlier snapshots describe progress. Time has zero ranking and tie-breaking weight.", "",
        "[Lead context by call](window.html) · [Raw attempts](raw_results.csv) · "
        "[Evidence archive](evidence.zip) · [Module loading](modules.csv) · [Changes](changes.csv)", "",
        "## Verified deliveries", "",
        "| Setup | First passes / starts | Valid outcomes | Starter rule passes | Verified under revised rule |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for arm, name in ARMS.items():
        a = summary["arms"][arm]
        lines.append(f"| {arm} · {name} | {a['first_passes']} / {a['first_launches']} | {a['valid']} | "
                     f"{a['original_passes']} | {a['corrected_passes']} |")
    lines += ["", "The revised rule accepts a starter assertion or an assertion on a seeded fault after "
              "the same test passed both correct controls. [Test results](regression_scores.csv) · "
              "[Seeded faults](mutants.csv)", "", "## Matched against plain Codex", "",
              "| Mission | A | B | B vs A | C | C vs A |", "| --- | --- | --- | --- | --- | --- |"]
    for code, name in MISSIONS.items():
        b, c = (next(p for p in pairs if p["mission"] == code and p["arm"] == a) for a in "BC")
        lines.append(f"| {code} · {name.title()} | {b['baseline_status']} | {b['status']} | "
                     f"{b['outcome'] or 'unknown'} | {c['status']} | {c['outcome'] or 'unknown'} |")
    lines += ["", "A win means the alternative alone passed. A tie means both passed or both failed. "
              "Three missions with one attempt each support descriptive comparisons only. Incomplete "
              "comparisons are inconclusive. [Pair differences](pairs.csv) · [Aggregate comparisons](comparisons.csv)",
              "", "## Work across valid attempts", "",
              "| Setup | Mean lead peak | Mean window | Lead input | Helper input | Team input | Cached | Output | Tokens per pass |",
              "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for arm, a in summary["arms"].items():
        values = [fmt(a["lead_peak_mean"]), fraction(a["lead_fraction_mean"])]
        values.extend(fmt(a[k]) for k in ("lead_input", "helper_input", "team_input", "cached_input",
                                           "team_output", "team_tokens_per_pass"))
        lines.append("| " + arm + " | " + " | ".join(values) + " |")
    lines += ["", "Team input includes cached tokens and repeated history. Tokens per pass include inputs and "
              "outputs on valid failures. Missing readings and zero-delivery ratios remain unknown.",
              "", "## Attempts", "",
              "| Slot | Peak | Window | Input | Output | Elapsed seconds | Visible | Hidden | Pass |",
              "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |"]
    for r in sorted(rows, key=lambda item: item["slot_id"]):
        counts = [f"{r[k+'_passes']} / {r[k+'_count']}" if r.get(k+"_count") is not None else "unknown"
                  for k in ("public", "private")]
        values = [r["slot_id"], fmt(r["lead_peak"]), fraction(r["lead_fraction"]), fmt(r["team_input"]),
                  fmt(r["team_output"]), fmt(r["elapsed_s"]), *counts, r["status"]]
        lines.append("| " + " | ".join(values) + " |")
    lines += ["", "Elapsed seconds run through verification or termination. A direct read records exposure. "
              "Source support and handoff quality require separate review. "
              "[Stage checks](stages.csv) · [Rule observations](rule_observations.csv) · [Source exposure](exposures.csv)", ""]
    return "\n".join(lines)


def export(rows, slots, scores, output):
    summary, pairs, missions = compare(rows, slots, scores)
    output.mkdir(parents=True, exist_ok=False)
    save = decisions._write_csv
    with (output / "records.jsonl").open("x", encoding="utf8") as stream:
        for r in rows:
            stream.write(json.dumps(r, ensure_ascii=False, allow_nan=False) + "\n")
    with (output / "decision.json").open("x", encoding="utf8") as stream:
        stream.write(json.dumps(summary, allow_nan=False, indent=2) + "\n")
    with (output / "report.md").open("x", encoding="utf8") as stream:
        stream.write(markdown(rows, summary, pairs))
    by_slot = {r["slot_id"]: r for r in rows}
    ledger = []
    for slot in slots:
        r = by_slot[slot["slot_id"]]
        ledger.append(dict(slot, launches=1, first_run=r["run_id"], first_status=r["status"], status=r["status"],
                           valid_run=r["run_id"] if r["status"] in decisions.VALID else None))
    save(output / "allocation.csv", ledger)
    save(output / "raw_results.csv", [{k: v for k, v in r.items() if k not in decisions.DETAILS}
                                      for r in rows], decisions.RAW_COLUMNS)
    for table in (*decisions.DETAILS, "check_counts"):
        details = [dict(item, slot_id=r["slot_id"], run_id=r["run_id"])
                   for r in rows for item in r.get(table) or []]
        save(output / (table + ".csv"), details, ("slot_id", "run_id"))
    save(output / "summary.csv", [dict(group=a, **stats) for a, stats in summary["arms"].items()])
    save(output / "pairs.csv", pairs)
    save(output / "missions.csv", missions)
    save(output / "comparisons.csv", list(summary["comparisons"].values()))
    return summary


def archive(base, output):
    base, output = Path(base).resolve(strict=True), Path(output).resolve()
    check(base.is_dir() and not output.is_relative_to(base), "Keep reports outside evidence")
    if output.exists():
        raise FileExistsError(output)
    import plan
    files = audit.index(base)
    prepared = plan.prepare()
    check(load(base / "protocol.json") == prepared["freeze"], "Protocol drift")
    data = Path(prepared["library"]).read_bytes()
    check(digest(data) == prepared["freeze"]["sources"], "Changed source catalog")
    library = json.loads(data)
    hashes = audit.indexed(library)
    rows = collect(base, prepared["freeze"])
    tables = {k: [] for k in ("audit", "stages", "exposures", "regression_scores", "mutants",
                              "changes", "modules", "rule_observations")}
    seen = set()
    for row in rows:
        try:
            attempt(base, row, prepared, library, hashes, seen, tables)
        except (KeyError, TypeError, ValueError, OSError) as exc:
            raise ValueError(f"{row['slot_id']} audit failed ({exc})") from exc
    check(files == audit.index(base), "Evidence changed during audit")
    summary = export(rows, prepared["freeze"]["rows"], tables["regression_scores"], output)
    for key, records in tables.items():
        decisions._write_csv(output / (key + ".csv"), records, ("slot",))
    chart(output)
    path = output / "evidence.zip"
    with zipfile.ZipFile(path, "x", compression=zipfile.ZIP_DEFLATED) as z:
        for name in files:
            z.write(base / name, name)
        z.writestr("sha256.json", json.dumps(files, sort_keys=True, indent=2))
    with zipfile.ZipFile(path) as z:
        check(json.loads(z.read("sha256.json")) == files and
              all(digest(z.read(name)) == h for name, h in files.items()), "Archive mismatch")
    check(files == audit.index(base), "Evidence changed during export")
    return dict(attempts=len(rows), sessions=len(seen), stages=len(tables["stages"]), files=len(files),
                requests=sum(d["requests"] for d in tables["audit"]), block=prepared["block"],
                stage=summary["stage"], issues=summary["issues"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    print(json.dumps(archive(args.base, args.output)))
