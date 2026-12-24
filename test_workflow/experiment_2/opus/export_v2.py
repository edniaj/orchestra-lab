"""Audit an offline half-v2 block and export its records to a new directory.

Usage: python -B export_v2.py BASE FRESH_DESTINATION
Reads completed launches only. Never runs participant code, grading or a model.
"""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
from unittest.mock import patch
import zipfile

import study_v2 as study
import cases
import decisions
import regression_v2
import report


def check(ok, message):
    if not ok:
        raise ValueError(message)


def load(path):
    return json.loads(path.read_bytes())


def digest(data):
    return sha256(data if isinstance(data, bytes) else data.encode()).hexdigest()


def js_hash(obj):
    return digest(json.dumps(obj, ensure_ascii=False, separators=(",", ":")))


def indexed(files):
    return {p: digest(body) for p, body in files.items()}


def heads(project, library):
    # workspace.mjs hashes the unguided checkout. Map delivery has its own receipt.
    current = js_hash(sorted((library | indexed(project["starter"])).items()))
    for n, update in enumerate(project["updates"], 1):
        current = js_hash([current, n, js_hash(sorted(indexed(update).items()))])
        yield current


def revision(head, changes, starter):
    edits = {}
    for c in changes:
        path = c["path"]
        check(cases.editable(path) and path not in edits and c["before"] == starter.get(path),
              "Unexpected edit or wrong starting content for " + path)
        edits[path] = digest(c["after"])
    return js_hash([head, sorted(edits.items())])


def grade(folder, row, case, faults):
    """Reconcile saved test IDs for both rules. No code is replayed here."""
    status = row["status"]
    summary = dict(slot=row["slot_id"], run_id=row["run_id"], arm=row["arm"],
                   runner_status=row["runner_status"], original_status=status, corrected_status=status)
    if row["runner_status"] not in ("verified", "did_not_pass"):
        return summary
    evaluation = load(folder / "evaluation.json")
    g = evaluation["regression_v2"]
    tests = {c["path"]: c["after"] for c in load(folder / "changes.json")
             if c["before"] is None and re.fullmatch(r"exchange/test_\w+\.py", c["path"], re.ASCII)}
    check(g["mission"] == row["mission"] and g["fingerprint"] == cases.fingerprint(case)
          and g["test_fingerprint"] == cases.fingerprint(tests), "Regression fixture mismatch")
    controls, mutants = g["controls"], g["mutants"]
    registered = {f"fault_{i}" for i in range(len(case["mutants"]))}
    check(set(controls) == ({"reference", "alternate"} if tests else set())
          and set(mutants) == (registered if tests else set())
          and (evaluation["regressions"] is not None) == bool(tests), "Missing regression evidence")
    public, private = evaluation["public"], evaluation["private"]
    check([part["stage"] for part in evaluation["history"]] == [1, 2, 3], "Missing saved stages")
    for stage, part in enumerate([*evaluation["history"], private], 1):
        if part["complete"]:
            check(sorted(c["id"].split(".")[-1] for c in part["checks"]) == cases.current(case, stage),
                  f"Unexpected private checks at stage {stage}")
    for part in [public, private, *evaluation["history"]]:
        check(not part["process_error"] and (not part["passed"] or
              (part["complete"] and part["checks"] and all(c["status"] == "pass" for c in part["checks"]))),
              "Invalid suite verdict")
    passed = {c["id"] for c in public["checks"]
              if c["status"] == "pass" and c["id"].startswith("exchange.test_")}
    prefixes = tuple(p[:-3].replace("/", ".") + "." for p in tests)
    final = {name for name in passed if name.startswith(prefixes)}
    starter = evaluation["regressions"]
    starter_ids = final & regression_v2._ids(starter, "fail") if starter else set()
    portable = final.copy()
    for suite in controls.values():
        portable &= regression_v2._ids(suite, "pass")
    hits = {name: sorted(portable & regression_v2._ids(suite, "fail"))
            for name, suite in mutants.items()}
    found = sorted(name for name, ids in hits.items() if ids)
    mutant_ids = sorted({name for ids in hits.values() for name in ids})
    detects = bool(starter_ids or found)
    expected = dict(final_ids=sorted(final), starter_ids=sorted(starter_ids), portable_ids=sorted(portable),
                    mutant_ids=mutant_ids, detected_by_fault=hits, starter_detects=bool(starter_ids),
                    mutant_detects=bool(found), detects=detects)
    check(all(g[k] == value for k, value in expected.items()) and evaluation["detects"] == detects,
          "Inconsistent regression evidence")
    # The archived rule counted all passing exchange.test_ IDs with a starter assertion.
    original = {c["id"] for c in (starter or {}).get("checks", [])
                if c["status"] == "fail"} & passed
    behavior = public["passed"] and private["passed"]
    check((behavior and detects) == row["one_shot_pass"] == (status == "pass"),
          "Inconsistent final delivery verdict")
    summary.update(original_status="pass" if behavior and original else "fail",
                   public_pass=public["passed"], private_pass=private["passed"],
                   original_starter_detects=bool(original), starter_detects=bool(starter_ids),
                   mutant_detects=bool(found), corrected_detects=detects, passed_tests=len(final),
                   portable_tests=len(portable), starter_errors=row["check_counts"][-1].get("error"),
                   mutants_registered=len(registered), mutants_run=len(mutants),
                   mutants_detected=len(found), detected_faults=found,
                   starter_ids=sorted(starter_ids), portable_ids=sorted(portable), mutant_ids=mutant_ids)
    for key in sorted(registered):
        counts = Counter(c["status"] for c in mutants.get(key, {}).get("checks", []))
        faults.append(dict(slot=row["slot_id"], run_id=row["run_id"], fault=key,
                           evaluated=key in hits, detected=bool(hits[key]) if key in hits else None,
                           tests=hits.get(key), errors=counts["error"] if key in hits else None))
    return summary


def telemetry(row, groups):
    for name, kinds in (("usage_events", {"usage", "compaction"}), ("source_calls", {"source"})):
        items = sorted((e for k in kinds for e in groups[k]), key=lambda e: e["event_no"])
        check(len(items) == len(row[name]), "Wrong row count in " + name)
        for event, csv_row in zip(items, row[name]):
            check(all(value == ("" if event.get(k) is None else str(event[k]))
                      for k, value in csv_row.items()), "Journal mismatch in " + name)
    calls = groups["usage"]
    lead = [e for e in calls if e["worker_id"] == "lead"]
    helpers = [e for e in calls if e["worker_id"] != "lead"]
    for events, role in ((lead, "lead"), (helpers, "helper")):
        for metric in ("input", "output"):
            expected = row[role + "_" + metric]
            if expected is not None:
                check(expected == sum(c[metric + "_tokens"] for c in events), "Incorrect " + role + " " + metric)
        if row[role + "_peak"] is not None:
            check(row[role + "_peak"] == max(c["input_tokens"] for c in events), "Peak mismatch")
    if row["lead_capacity"] is not None:
        check(max(lead, key=lambda c: c["input_tokens"])["window_tokens"] == row["lead_capacity"],
              "Peak capacity mismatch")
    if row["cached_input"] is not None:
        check(row["cached_input"] == sum(c["cached_input_tokens"] for c in calls), "Cache mismatch")
    if row["auto_compactions"] is not None:
        check(row["auto_compactions"] == len(groups["compaction"]), "Compaction mismatch")
    check(row["source_count"] in (None, len(groups["source"])), "Source count mismatch")


def packets(folder, row, groups, project, freeze, seen):
    guided = row["arm"] == "B"
    nav = freeze["map"] if guided else ""
    research = freeze["research"] if row["arm"] == "C" else ""
    workers = {e["worker_id"]: e for e in groups["worker_start"]}
    check(len(workers) == len(groups["worker_start"]) == len(row["workers"])
          and set(workers) == {e["worker_id"] for e in row["workers"]}, "Worker mismatch")
    if row["status"] in ("pass", "fail"):
        check("lead" in workers and row["root_map_loaded"] == guided, "Missing lead or map mismatch")
        for name in ("input", "isolation", "worker_end"):
            check(sorted(e["worker_id"] for e in groups[name]) == sorted(workers), "Missing " + name)
    for e in groups["isolation"]:
        h = e["thread_id_hash"]
        check(h and h not in seen and h == e["session_id_hash"] and e["isolated_dynamic_tools"]
              and e["ephemeral"] and e["parentless"] and not e["network_access"]
              and not e["environment_count"] and not e["inherited_instruction_count"]
              and e["reasoning_effort"] == "medium" and e["model"] == freeze["model"]
              and e["sandbox"] == "readOnly" and e["approval_policy"] == "never", "Isolation mismatch")
        seen.add(h)
    for e in groups["input"]:
        worker, n = e["worker_id"], e["ordinal"]
        check(re.fullmatch(r"lead|helper-\d+", worker) and e["file"] == worker + "-input.json",
              "Unexpected input path")
        path = folder / e["file"]
        check(digest(path.read_bytes()) == e["packet_hash"], "Changed input")
        packet = load(path)
        check(packet["role"] == workers[worker]["role"] and packet["worker_id"] == worker
              and packet["phase"] == f"request-{n}" and workers[worker]["root_map_loaded"] == guided,
              "Incorrect worker setup")
        check(e["map_hash"] == (digest(nav) if guided else None) and
              (packet["instructions"].endswith("Repository index from AGENTS.md\n" + nav)
               if guided else "AGENTS.md" not in packet["instructions"]), "Incorrect map delivery")
        briefs = project["briefs"]
        prompt = "\n\n".join([*(f"Request {i}\n{msg}" for i, msg in enumerate(briefs[:n], 1)),
                              freeze["delivery"]])
        if worker == "lead":
            check(n == 1 and packet["prompt"] == prompt + ("\n\n" + research if research else ""),
                  "Wrong lead prompt or research method")
        else:
            check(packet["prompt"].startswith(prompt + "\n\n"), "Shared helper instructions missing")
        check(not any(msg in packet["prompt"] for msg in briefs[n:]), "Premature request disclosure")


def observations(row, n, segment, project, static, exposures):
    paths = defaultdict(set)
    calls = [e for e in segment if e["type"] == "usage"]
    sources = [e for e in segment if e["type"] == "source"]
    for e in sources:
        if e["status"] != "ok":
            continue
        direct = e["tool"] == "read_file"
        for part in ([e] if direct else e["excerpts"]):
            path = part["path"]
            mode = "read" if direct else "listing" if part.get("listing") else "snippet"
            editable = cases.editable(path)
            check(path in static or editable, "Unreleased or private path " + path)
            if mode != "listing" and not editable:
                check(static[path] == part["source_revision"], "Wrong exposed revision " + path)
            paths[mode].add(path)
            exposures.append(dict(slot=row["slot_id"], stage=n, worker=e["worker_id"], event=e["event_no"],
                                  mode=mode, path=path, revision=part.get("source_revision"),
                                  start_line=part.get("start_line"), end_line=part.get("end_line")))
    leads = [c.get("input_tokens") for c in calls if c["worker_id"] == "lead"]
    suite = "private" if n == 4 else "history" + str(n)
    grade = next(g for g in row["check_counts"] if g["suite"] == suite)
    new_files = set(project["updates"][n - 1])
    return dict(slot=row["slot_id"], stage=n, arm=row["arm"], revision=grade["revision"],
                checked=grade["checked"], changed=grade["changed"], requests=len(calls),
                lead_peak=max(leads) if leads and None not in leads else None,
                visible_checks=sum(e["type"] == "check_end" for e in segment),
                direct_files=len(paths["read"]), listed_files=len(paths["listing"]),
                search_calls=sum(e["tool"] == "search_repo" for e in sources),
                snippet_files=len(paths["snippet"]), direct_tryton=sum(p.startswith("trytond/") for p in paths["read"]),
                search_tryton=sum(p.startswith("trytond/") for p in paths["snippet"]),
                listed_tryton=sum(p.startswith("trytond/") for p in paths["listing"]),
                new_records=len(new_files), new_direct=len(new_files & paths["read"]),
                new_snippets=len(new_files & paths["snippet"]), hidden_pass=grade.get("pass"),
                hidden_fail=grade.get("fail"), hidden_error=grade.get("error"), hidden_total=grade.get("total"))


def attempt(folder, row, plan, library, seen, tables):
    sid, mission = row["slot_id"], row["mission"]
    freeze, project = plan["freeze"], plan["projects"][mission]
    manifest, result = load(folder / "manifest.json"), load(folder / "result.json")
    check(not row["warnings"] and row["status"] in ("pass", "fail", "infra"),
          "Incomplete launch or archive warnings")
    check(manifest["block_id"] == plan["block"] and manifest["trigger"] is None
          and all(manifest[k] == freeze[k] for k in ("model", "cli", "limits"))
          and manifest["fixture"] == freeze["fixtures"][mission] and manifest["effort"] == "medium"
          and manifest["source_hash"] == freeze["sources"] and manifest["package_hash"] == freeze["package"]
          and manifest["runId"] == row["run_id"] == result["run_id"] and result["attempt_id"] == sid
          and result["workflow_id"] == row["arm"] and result["mission"] == mission
          and result["repo_setup"] == ("guided" if row["arm"] == "B" else "original"), "Wrong manifest")
    events = [json.loads(line) for line in (folder / "events.jsonl").read_bytes().splitlines()]
    check(events[0]["type"] == "run_start" and events[0]["attempt_id"] == sid
          and events[-1]["type"] == "run_end" and events[-1]["elapsed_ms"] == result["wall_ms"],
          "Missing launch or termination")
    groups = defaultdict(list)
    current = 0
    for no, event in enumerate(events, 1):
        check(event["event_no"] == no and event["run_id"] == row["run_id"], "Event identity mismatch")
        groups[event["type"]].append(event)
        if event["type"] == "release":
            current += 1
        if event["type"] == "input":
            check(event["ordinal"] == current, "Worker started at wrong release")
        if event["type"] in ("checkpoint", "milestone"):
            path = event["path"]
            check(re.fullmatch(r"note-\d+-\w+\.md|release-[123]\.json", path)
                  and digest((folder / path).read_bytes()) == event["content_hash"], "Changed snapshot or note")
    if row["status"] != "infra":
        check(events[-1]["status"] == result["status"], "Different terminal status")
    if (folder / "changes.json").exists():
        check(digest((folder / "changes.json").read_bytes()) == result.get("patch_hash"), "Changed patch")
    telemetry(row, groups)
    packets(folder, row, groups, project, freeze, seen)
    releases = groups["release"]
    check(len(releases) <= 4 and row["requests_seen"] in (len(releases), None), "Wrong release count")
    if row["runner_status"] in ("verified", "did_not_pass"):
        check(len(releases) == 4 and len(groups["submission"]) == 1 and result["submitted"]
              and groups["submission"][0]["patch_hash"] == result["patch_hash"]
              and events[-1]["checks_passed"] == result["checks_passed"] == row["checks_passed"]
              and events[-1]["checks_failed"] == result["checks_failed"] == row["checks_failed"]
              and result["regression_detects"] == row["regression_detects"], "Missing or inconsistent submission")
    starter = project["starter"]
    static = library | indexed(starter)
    if row["arm"] == "B":
        static["AGENTS.md"] = digest(freeze["map"])
    changes = []
    for n, (release, head) in enumerate(zip(releases, heads(project, library)), 1):
        static.update(indexed(project["updates"][n - 1]))
        check(release["ordinal"] == n and release["brief_hash"] == digest(project["briefs"][n - 1])
              and release["revision"] == revision(head, changes, starter)
              and (n != 1 or manifest["revision"] == release["revision"]), "Wrong release or checkout")
        end = releases[n]["event_no"] - 1 if n < len(releases) else len(events)
        segment = events[release["event_no"] - 1:end]
        snapshots = [e for e in segment if e["type"] in ("milestone", "submission")]
        check(len(snapshots) == 1 if n < len(releases) else len(snapshots) <= 1, "Missing snapshot")
        if snapshots:
            snap = snapshots[0]
            if n == 4:
                changes = load(folder / "changes.json")
            else:
                check(snap.get("path") == f"release-{n}.json", "Wrong snapshot path")
                changes = load(folder / snap["path"])["changes"]
            check(snap["ordinal"] == n and snap["revision"] == revision(head, changes, starter),
                  "Wrong checkpoint revision")
        tables["stages"].append(observations(row, n, segment, project, static, tables["exposures"]))
    tables["regression_scores"].append(grade(folder, row, cases.get(mission), tables["mutants"]))
    tables["audit"].append(dict(slot=sid, arm=row["arm"], block=plan["block"], attempt=row["run_id"],
                                sessions=len(groups["isolation"]), messages=len(releases),
                                requests=len(groups["usage"]), peak=row["lead_peak"], capacity=row["lead_capacity"],
                                total_input=row["team_input"], output=row["team_output"],
                                hidden_pass=row["private_passes"], hidden_total=row["private_count"],
                                exposure_flags=0, automated_status=row["status"]))


def index(base):
    files = {}
    for path in sorted(base.rglob("*")):
        check(not path.is_symlink() and not path.is_junction(), "Unexpected link in evidence")
        if path.is_dir():
            continue
        name = path.relative_to(base).as_posix()
        check(path.is_file() and path.suffix in {".json", ".jsonl", ".csv", ".md", ".log", ".err"}
              and name != "sha256.json", "Unexpected evidence file " + name)
        files[name] = digest(path.read_bytes())
    return files


def archive(base, output):
    base, output = Path(base).resolve(strict=True), Path(output).resolve()
    check(base.is_dir() and output != base and not output.is_relative_to(base), "Keep reports outside evidence")
    if output.exists():
        raise FileExistsError(output)
    files = index(base)
    tables = {k: [] for k in ("audit", "stages", "exposures", "regression_scores", "mutants")}
    seen = set()
    with patch.object(cases, "get", study.mission), patch.object(decisions, "schedule", study.schedule):
        plan = study.prepare_all()
        check(load(base / "protocol.json") == plan["freeze"], "Changed protocol")
        data = Path(plan["library"]).read_bytes()
        check(digest(data) == plan["freeze"]["sources"], "Changed Tryton source")
        library = indexed(json.loads(data))
        rows = report.collect(base)
        check(rows, "No launches to audit")
        for row in rows:
            try:
                attempt(base / row["slot_id"], row, plan, library, seen, tables)
            except (KeyError, ValueError, TypeError, OSError) as exc:
                raise ValueError(f"{row['slot_id']} audit failed ({exc})") from exc
        check(files == index(base), "Evidence changed during audit")
        summary = report.export(base, output)
    for key, records in tables.items():
        decisions._write_csv(output / (key + ".csv"), records, ("slot",))
    path = output / "evidence.zip"
    with zipfile.ZipFile(path, "x", compression=zipfile.ZIP_DEFLATED) as z:
        for name in files:
            z.write(base / name, name)
        z.writestr("sha256.json", json.dumps(files, sort_keys=True, indent=2))
    with zipfile.ZipFile(path) as z:
        check(json.loads(z.read("sha256.json")) == files and
              all(digest(z.read(name)) == h for name, h in files.items()), "Archive mismatch")
    check(files == index(base), "Evidence changed during export")
    return dict(attempts=len(rows), sessions=len(seen), stages=len(tables["stages"]),
                files=len(files), requests=sum(d["requests"] for d in tables["audit"]),
                block=plan["block"], stage=summary["stage"], issues=summary["issues"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    print(json.dumps(archive(args.base, args.output)))
