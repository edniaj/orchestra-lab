"""Compare completed original and guided exports without running any participants."""
import argparse
import csv
from itertools import chain
import math
from pathlib import Path
from statistics import mean
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from rank import rank


ARMS = dict(A="Plain Codex", B="Codex with guidance", C="V1", D="V1.5",
            R="Ryan", P="pstack", X="Dex")
METHOD = dict(A="codex", B="codex", C="v1", D="v1_5", R="ryan", P="pstack", X="dex")
BLOCKS = ({"F01", "F02", "F03"}, {"F04", "F05", "F06"})
TOTALS = ("lead_input", "helper_input", "team_input", "cached_input", "uncached_input",
          "lead_output", "helper_output", "team_output", "team_tokens", "elapsed_s",
          "faults_detected", "faults_total", "auto_compactions")
CONTRASTS = ("passes", "peak_pct", "team_input", "uncached_input", "team_output",
             "elapsed_s", "faults_detected", "coverage_pct")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def points(n, d):
    return 100 * n / d if n is not None and d else None


def subtract(x, y):
    return x - y if x is not None and y is not None else None


def read(path, fresh):
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    missions = {r["mission"] for r in rows}
    expected = {f"{m}-1-{a}" for m in missions for a in ARMS}
    require(missions in BLOCKS and len(rows) == len(expected) and
            {r["slot_id"] for r in rows} == expected, f"{path} needs one full 21-slot block")
    require(len({r["block_id"] for r in rows}) == 1 and rows[0]["block_id"], f"Mixed block in {path}")
    for r in rows:
        arm, sid = r["arm"], r["slot_id"]
        require(arm in ARMS and sid == f"{r['mission']}-1-{arm}" and r["method"] == METHOD[arm],
                f"Wrong assignment for {sid}")
        require(r["status"] in ("pass", "fail") and r["run_id"] and not r["retry_of"]
                and not r["protocol_deviation"] and r["phase"] == "scored" and r["repeat"] == "1"
                and r["effort"] == "medium" and r["compaction"] == "default" and r["messages"] == "4",
                f"Incomplete or unmatched first attempt for {sid}")
        guidance = ("progressive_root", "directory_maps") if fresh and arm != "A" else (
            "app_map_only" if arm == "B" else "none", "none")
        require((r["added_navigation"], r["optional_guides"]) == guidance,
                f"Unexpected guidance for {sid} in {path}")
        for key in (*TOTALS, "lead_peak", "lead_capacity"):
            value = r[key]
            if value == "":
                r[key] = None
                continue
            r[key] = float(value) if key == "elapsed_s" else int(value)
            require(math.isfinite(r[key]) and r[key] >= 0, f"Invalid {key} for {sid}")
        require(r["lead_capacity"] != 0, f"Zero lead window for {sid}")
        r["peak_pct"] = points(r["lead_peak"], r["lead_capacity"])
        for total, left, right in (("team_input", "lead_input", "helper_input"),
                                   ("team_output", "lead_output", "helper_output"),
                                   ("team_input", "cached_input", "uncached_input"),
                                   ("team_tokens", "team_input", "team_output")):
            if None not in (r[total], r[left], r[right]):
                require(r[total] == r[left] + r[right], f"Inconsistent {total} for {sid}")
        if None not in (r["faults_detected"], r["faults_total"]):
            require(r["faults_detected"] <= r["faults_total"], f"Impossible coverage for {sid}")
    return {r["slot_id"]: r for r in rows}


def aggregate(rows):
    def measured(items, key, operation=sum):
        values = [r[key] for r in items]
        return operation(values) if values and None not in values else None

    passed = [r for r in rows if r["status"] == "pass"]
    totals = {k: measured(rows, k) for k in TOTALS}
    return dict(passes=len(passed), peak_pct=measured(rows, "peak_pct", mean),
                mean_verified_s=measured(passed, "elapsed_s", mean),
                coverage_pct=points(totals["faults_detected"], totals["faults_total"]), **totals)


def score(records):
    groups = {a: [r for r in records.values() if r["arm"] == a] for a in ARMS}
    totals = {a: aggregate(group) for a, group in groups.items()}
    entries = [dict(arm=a, passed=t["passes"], n=len(groups[a]), peak=t["peak_pct"],
                    input=t["team_input"]) for a, t in totals.items()]
    # A missing measurement on a perfect delivery leaves the reference minima unknown.
    if any(e["passed"] == e["n"] and not (e["peak"] and e["input"]) for e in entries):
        for t in totals.values():
            t.update(rank=None, score=None)
    else:
        for item in rank(entries):
            totals[item["arm"]].update(rank=item["rank"], score=item["score"])
    return totals


def delta(before, after):
    out = {}
    for key, old in before.items():
        out["original_" + key] = old
        out["fresh_" + key] = after[key]
        out["delta_" + key] = subtract(after[key], old)
    out["team_input_change_pct"] = points(out["delta_team_input"], before["team_input"])
    return out


def summarize(old, new):
    original, fresh = score(old), score(new)
    changes = {a: delta(original[a], fresh[a]) for a in ARMS}
    pairs, summary = [], []
    for a, label in ARMS.items():
        counts = dict(retained=0, gained=0, lost=0, failed_both=0)
        for sid in sorted(k for k in old if old[k]["arm"] == a):
            x, y = old[sid], new[sid]
            outcome = {("pass", "pass"): "retained", ("fail", "pass"): "gained",
                       ("pass", "fail"): "lost", ("fail", "fail"): "failed_both"}[x["status"], y["status"]]
            counts[outcome] += 1
            pair = dict(slot_id=sid, mission=x["mission"], arm=a, workflow=label, outcome=outcome)
            for prefix, r in (("original_", x), ("fresh_", y)):
                for key in ("block_id", "run_id", "status", "added_navigation", "optional_guides",
                            "lead_peak", "lead_capacity"):
                    pair[prefix + key] = r[key]
            pairs.append(dict(**pair, **delta(aggregate([x]), aggregate([y]))))
        row = dict(arm=a, workflow=label, missions=sum(counts.values()), **counts, **changes[a])
        for k in CONTRASTS:
            row["delta_less_plain_" + k] = subtract(changes[a]["delta_" + k], changes["A"]["delta_" + k])
            row["fresh_vs_plain_" + k] = subtract(fresh[a][k], fresh["A"][k])
            row["fresh_vs_guided_codex_" + k] = subtract(fresh[a][k], fresh["B"][k])
        summary.append(row)
    return summary, pairs


def fmt(value, spec="+,"):
    return "—" if value is None else format(value, spec)


def markdown(rows, old, new):
    n = rows[0]["missions"]
    guided = [aggregate([r for r in cohort.values() if r["arm"] != "A"]) for cohort in (old, new)]
    before, after = guided
    plain = rows[0]
    ordered = sorted(rows, key=lambda r: r["fresh_rank"] or 0)
    lines = [
        f"# Guidance rerun across {n} missions", "",
        f"**The six guided workflows passed {after['passes']}/{6*n} on the rerun, "
        f"compared with {before['passes']}/{6*n} originally.**",
        f"Plain Codex repeated unchanged and passed {plain['fresh_passes']}/{n} "
        f"after {plain['original_passes']}/{n} originally.", "",
        "Codex with guidance (B) started with a root map only. V1, V1.5, Ryan, pstack and Dex "
        "started without a map. All six received the new root and directory guides on the rerun. "
        "Plain Codex (A) received neither in either round.", "",
        "[Workflow totals and differences](comparison.csv) · [Matched attempts](pairs.csv)", "",
        "## Passes and efficiency", "",
        "| Workflow | Original passes | Rerun passes | Kept | Gained | Lost | Original score | Rerun score | Change |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for r in ordered:
        lines.append(f"| {r['workflow']} | {r['original_passes']}/{n} | {r['fresh_passes']}/{n} | "
                     f"{r['retained']} | {r['gained']} | {r['lost']} | {fmt(r['original_score'], '.2f')} | "
                     f"{fmt(r['fresh_score'], '.2f')} | {fmt(r['delta_score'], '+.2f')} |")
    lines += ["", "Only workflows passing every mission earn an efficiency score out of 100. "
              "Each round sets its own reference using the lowest mean lead peak and lowest total team input "
              "among eligible workflows. Each reference is divided by the workflow’s value. The weights are "
              "4/7 for peak and 3/7 for input. Changes in the eligible group can move the scores.", "",
              "## Change from the original attempts", "",
              "| Workflow | Peak (pp) | Input | Input (%) | Uncached | Output | Elapsed (s) | Bugs caught, original → rerun |",
              "| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |"]
    for r in ordered:
        coverage = " → ".join(f"{fmt(r[k+'faults_detected'], ',')}/{fmt(r[k+'faults_total'], ',')}"
                              for k in ("original_", "fresh_"))
        lines.append(f"| {r['workflow']} | {fmt(r['delta_peak_pct'], '+.2f')} | {fmt(r['delta_team_input'])} | "
                     f"{fmt(r['team_input_change_pct'], '+.1f')} | {fmt(r['delta_uncached_input'])} | "
                     f"{fmt(r['delta_team_output'])} | {fmt(r['delta_elapsed_s'], '+,.1f')} | {coverage} |")
    lines += ["", "Changes subtract original values from rerun values. Lower resource use gives a negative number. "
              "Peak is the average of each mission’s largest lead input divided by its window. "
              "The change is in percentage points (pp). Both Dex leads count. "
              "Token and elapsed totals include failed attempts, helpers and grading time where applicable. "
              "Input includes cached history. Elapsed seconds add across concurrent attempts. "
              "Bug counts pool all seeded defects. Time and bug coverage carry no score weight.", "",
              "## How the changes compare with plain Codex", "",
              "Each row subtracts the change for plain Codex on the same missions. "
              "A positive pass difference means the workflow gained more passes or lost fewer.", "",
              "| Workflow | Pass difference | Peak difference (pp) | Input difference | Bugs caught difference |",
              "| --- | ---: | ---: | ---: | ---: |"]
    for r in ordered:
        if r["arm"] != "A":
            lines.append(f"| {r['workflow']} | {fmt(r['delta_less_plain_passes'])} | "
                         f"{fmt(r['delta_less_plain_peak_pct'], '+.2f')} | {fmt(r['delta_less_plain_team_input'])} | "
                         f"{fmt(r['delta_less_plain_faults_detected'])} |")
    lines += ["", "The CSV also compares each rerun directly with plain Codex and guided Codex. "
              "There was one attempt per workflow and mission in each round. The missions share applications. "
              "Ordinary variation between runs and changes in concurrent load could account for differences. "
              "These comparisons cannot isolate the effect of guidance. A dash or empty CSV field marks "
              "an unavailable measurement or an ineligible score.", ""]
    return "\n".join(lines)


def compare(original_csv, fresh_csv, output_dir):
    """Pass a single path on each side or two aligned sequences of block paths."""
    def paths(value):
        return [value] if isinstance(value, (str, Path)) else list(value)

    originals, reruns = paths(original_csv), paths(fresh_csv)
    require(1 <= len(originals) == len(reruns) <= 2, "Supply one or two original and rerun pairs")
    old, new = {}, {}
    for left, right in zip(originals, reruns):
        x, y = read(left, False), read(right, True)
        require(x.keys() == y.keys() and old.keys().isdisjoint(x), "Unmatched or repeated missions")
        old.update(x)
        new.update(y)
    records = list(chain(old.values(), new.values()))
    require(len({r["run_id"] for r in records}) == len(records), "Repeated run ID")
    require(len({r["block_id"] for r in records}) == len(originals) * 2, "Repeated block ID")
    for field in ("model", "cli"):
        require(len({r[field] for r in records}) == 1 and records[0][field], f"Different or missing {field}")
    for mission in {r["mission"] for r in records}:
        totals = {r["faults_total"] for r in records if r["mission"] == mission}
        require(len(totals - {None}) <= 1, "Different fault counts for " + mission)
    summary, pairs = summarize(old, new)
    report = markdown(summary, old, new)
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    files = {"comparison.csv": summary, "pairs.csv": pairs}
    if any((out / filename).exists() for filename in (*files, "comparison.md")):
        raise FileExistsError(f"Comparison already exists in {out}")
    for name, rows in files.items():
        with (out / name).open("x", encoding="utf8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)
    with (out / "comparison.md").open("x", encoding="utf8") as stream:
        stream.write(report)
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pair", nargs=2, action="append", metavar=("ORIGINAL", "RERUN"), required=True)
    parser.add_argument("--output", "-o", type=Path, required=True)
    args = parser.parse_args()
    compare(*zip(*args.pair), args.output)
    print(args.output / "comparison.md")
