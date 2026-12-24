"""Summarize an offline wave_report.py directory without changing its source CSVs."""

import argparse
import csv
from collections import Counter, defaultdict
from pathlib import Path
from statistics import fmean


ROOT = Path(__file__).resolve().parent
METHODS = {"codex": "Codex", "v1": "Our V1", "ryan": "Ryan", "pstack": "pstack", "dex": "Dex"}
SETUPS = ("original", "guided")
SETTINGS = ("default_compaction", "early_compaction")
OUTCOMES = {"verified", "did_not_pass", "no_submission", "input_token_limit",
            "output_token_limit", "wall_limit"}
MEANS = """main_peak_input_tokens main_window_tokens main_peak_percent
main_input_tokens helper_input_tokens team_input_tokens main_output_tokens
helper_output_tokens team_output_tokens cached_input_tokens wall_seconds
main_compactions helper_compactions team_compactions helpers_launched max_parallel_helpers""".split()
COUNTS = ("pass_count", "overlap_count")
REQUIRED_PAIRS = (set(MEANS) - {"main_window_tokens", "main_peak_percent", "wall_seconds",
                                "helper_compactions"}) | {"one_shot_pass", "wall_ms"}
NA = "—"


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def value(row, key):
    raw = row.get(key, "")
    if raw in ("true", "false"):
        return int(raw == "true")
    if key == "helper_compactions":
        main, team = value(row, "main_compactions"), value(row, "team_compactions")
        return team - main if None not in (main, team) and team >= main else None
    if key == "wall_seconds":
        ms = value(row, "wall_ms")
        return ms / 1000 if ms is not None else None
    if key == "main_peak_percent":
        peak, capacity = value(row, "main_peak_input_tokens"), value(row, "main_window_tokens")
        return 100 * peak / capacity if capacity and peak is not None else None
    if key == "pass_count":
        return value(row, "one_shot_pass")
    if key == "overlap_count":
        active = value(row, "max_parallel_helpers")
        return int(active >= 2) if active is not None else None
    return int(raw) if raw and raw.isdecimal() else None


def pair_ok(records, row, control, label):
    """Only accept runner-approved links and verify their numbers against the raw rows."""
    seen = set()
    for record in records:
        metric = record["metric"]
        a, b = value(row, metric), value(control, metric)
        if (metric in seen or None in (a, b) or record["control_run_id"] != control["run_id"]
                or record["comparison"] != label
                or any(record[k] != row[k] for k in ("run_id", "mission", "compaction"))
                or (record["observed"], record["control"], record["difference"]) !=
                (str(a), str(b), str(a - b))):
            return False
        seen.add(metric)
    return all(k in seen or value(row, k) is None or value(control, k) is None for k in REQUIRED_PAIRS)


def matched(plans, raw, pairs, run_ids):
    if len(plans) != 10:
        raise SystemExit("Expected ten assigned methods and setups per mission and compaction.")
    problems = []
    expected = {}
    for plan in plans:
        key = plan["attempt_id"]
        rows = raw[key]
        if len(rows) != 1:
            problems.append(f"{key} has {len(rows)} records")
            continue
        row = rows[0]
        if (not row["run_id"] or run_ids[row["run_id"]] != 1 or row["protocol_deviation"]
                or row["status"] not in OUTCOMES or value(row, "owner_interventions") != 0
                or value(row, "root_map_loaded") != (plan["repo_setup"] == "guided")
                or value(row, "one_shot_pass") != (row["status"] == "verified")
                or any(row[k] != plan[k] for k in ("mission", "compaction", "repo_setup",
                                                   "workflow_id", "baseline_id", "same_setup_codex_id"))):
            problems.append(f"{key} has inconsistent or ineligible evidence")
        if key != plan["baseline_id"]:
            expected[key, plan["baseline_id"]] = "unguided"
        if plan["repo_setup"] == "guided" and plan["method"] != "codex":
            expected[key, plan["same_setup_codex_id"]] = "guided"
    if not problems:
        for (key, control), label in expected.items():
            if not pair_ok(pairs[key, control], raw[key][0], raw[control][0], label):
                problems.append(f"{key} vs {control} missing or inconsistent")
        attempts = {p["attempt_id"] for p in plans}
        if any(k in attempts and (k, c) not in expected for k, c in pairs):
            problems.append("unexpected control link")
    return problems


def operational(rows):
    facts = [(value(r, "facts_applied"), value(r, "facts_required")) for r in rows]
    scored = [(a, n) for a, n in facts if None not in (a, n) and a <= n]
    outcomes = Counter(r["status"] or "unknown" for r in rows)
    result = dict(launches=len(rows), verified_launches=outcomes["verified"],
                  outcomes=" ".join(f"{k}={n}" for k, n in sorted(outcomes.items())),
                  facts_scored_launches=len(scored), facts_missing_launches=len(rows) - len(scored),
                  facts_applied=sum(a for a, _ in scored) if scored else None,
                  facts_required=sum(n for _, n in scored) if scored else None)
    for kind in ("input", "output"):
        costs = [value(r, f"team_{kind}_tokens") for r in rows]
        result[f"all_{kind}_tokens_per_verified"] = (
            sum(costs) / outcomes["verified"] if outcomes["verified"] and None not in costs else None)
    for label in ("verified", "failed"):
        durations = [value(r, "wall_seconds") for r in rows if r["status"] in OUTCOMES
                     and (r["status"] == "verified") == (label == "verified")]
        result[f"mean_{label}_seconds"] = fmean(durations) if durations and None not in durations else None
    return result


def summarize(cells, terms, missions):
    """Calculate contrasts within each mission, then average with equal weight."""
    result = {}
    for field in (*COUNTS, *MEANS):
        differences = []
        for mission in missions:
            values = [value(cells[mission, method, setup], field) for method, setup, _ in terms]
            if None in values:
                break
            differences.append(sum(v * t[2] for v, t in zip(values, terms)))
        complete = missions and len(differences) == len(missions)
        aggregate = sum if field in COUNTS else fmean
        result[field] = aggregate(differences) if complete else None
    return result


def contrasts(method, setup):
    own = (method, setup, 1)
    plain = ("codex", "original", -1)
    guided = ("codex", "guided", -1)
    yield "observed", [own]
    if method != "codex" or setup == "guided":
        yield "vs_plain", [own, plain]
    if method != "codex":
        yield "vs_same_setup", [own, guided if setup == "guided" else plain]
    if setup == "guided":
        original = (method, "original", -1)
        yield "guidance_change", [own, original]
        if method != "codex":
            yield "guidance_interaction", [own, original, guided, ("codex", "original", 1)]


def score(setting, missions, matrix, raw, pairs, run_ids):
    included, gaps, cells = [], [], {}
    groups = defaultdict(list)
    for mission in missions:
        plans = [p for p in matrix.values() if (p["mission"], p["compaction"]) == (mission, setting)]
        errors = matched(plans, raw, pairs, run_ids)
        if errors:
            gaps.append(f"{mission} excluded from matched results · " + ", ".join(errors))
        else:
            included.append(mission)
        for plan in plans:
            key = plan["method"], plan["repo_setup"]
            records = raw[plan["attempt_id"]]
            groups[key].extend(records)
            if not errors:
                cells[mission, *key] = records[0]
    scores = []
    for setup in SETUPS:
        for method in METHODS:
            for comparison, terms in contrasts(method, setup):
                row = dict(compaction=setting, method=method, repo_setup=setup, comparison=comparison,
                           planned_missions=" ".join(missions), matched_missions=" ".join(included),
                           matched_count=len(included))
                if comparison == "observed":
                    row.update(operational(groups[method, setup]))
                row.update(summarize(cells, terms, included))
                scores.append(row)
    return scores, gaps


def fmt(x, digits=0, sign=False):
    if x is None:
        return NA
    if not digits and x != int(x):
        digits = 2
    return format(x, ("+" if sign and x else "") + f",.{digits}f")


def line(*fields):
    return "| " + " | ".join(str(field) for field in fields) + " |"


def section(scores, gaps):
    first = scores[0]
    name = first["compaction"].split("_")[0].title()
    observed = [r for r in scores if r["comparison"] == "observed"]
    count = sum(r["launches"] for r in observed)
    passed = sum(r["verified_launches"] for r in observed)
    missing = sum(r["facts_missing_launches"] for r in observed)
    facts = "No fact scores were recorded."
    if missing < count:
        applied = sum(r["facts_applied"] or 0 for r in observed)
        required = sum(r["facts_required"] or 0 for r in observed)
        facts = f"Reviewers marked {applied}/{required} required facts applied across {count - missing} launches."
    missions = ", ".join(first["matched_missions"].split()) or "none"
    fact_gap = f" {missing} launches lack a complete fact score." if 0 < missing < count else ""
    lines = [f"## {name} compaction", "",
             f"The grader verified {passed} of {count} launches. Matched missions · {missions}. "
             f"{facts}{fact_gap}", ""]
    if gaps:
        lines.extend("- " + message for message in gaps)
        lines.append("")
    lines.extend([line("Method", "Repo", "Main peak", "Team input", "Output",
                       "Seconds", "Compactions", "Overlap", "Pass"),
                  "|---|---|---:|---:|---:|---:|---:|---:|---:|"])
    for r in observed:
        peak = fmt(r["main_peak_input_tokens"])
        if r["main_peak_percent"] is not None:
            peak += f" ({fmt(r['main_peak_percent'], 1)}%)"
        overlap = f"{r['overlap_count']}/{r['matched_count']}" if r["overlap_count"] is not None else NA
        verified = f"{r['verified_launches']}/{r['launches']}" if r["launches"] else NA
        lines.append(line(METHODS[r["method"]], r["repo_setup"], peak,
                          fmt(r["team_input_tokens"]), fmt(r["team_output_tokens"]),
                          fmt(r["wall_seconds"], 1), fmt(r["team_compactions"], 1), overlap, verified))
    lines.append("")
    for title, labels in (("Differences from Codex", {"vs_plain": "Plain", "vs_same_setup": "Guided"}),
                          ("Effect of adding guidance", {"guidance_change": "Change",
                                                         "guidance_interaction": "Beyond Codex"})):
        if not first["matched_count"]:
            break
        paired = "vs_plain" in labels
        lines.extend([f"### {title}", "",
                      line("Method", "Control" if paired else "Effect", "Main peak",
                           "Team input", "Output", "Seconds", "Δ passes"),
                      "|---|---|---:|---:|---:|---:|---:|"])
        for comparison, label in labels.items():
            for r in scores:
                if r["comparison"] != comparison or (comparison == "vs_same_setup" and r["repo_setup"] == "original"):
                    continue
                method = METHODS[r["method"]] + (" · " + r["repo_setup"] if paired else "")
                lines.append(line(method, label, *(fmt(r[k], sign=True) for k in
                                  ("main_peak_input_tokens", "team_input_tokens",
                                   "team_output_tokens")), fmt(r["wall_seconds"], 1, True),
                                   fmt(r["pass_count"], sign=True)))
        lines.append("")
    return lines


def main(directory, scope="auto"):
    matrix = {p["attempt_id"]: p for p in read(ROOT / "matrix.csv")}
    raw, pairs, run_ids = defaultdict(list), defaultdict(list), Counter()
    for row in read(directory / "raw_results.csv"):
        raw[row["attempt_id"]].append(row)
        run_ids[row["run_id"]] += 1
    for pair in read(directory / "comparisons.csv"):
        pairs[pair["attempt_id"], pair["control_id"]].append(pair)
    unknown = (set(raw) | {key for key, _ in pairs}) - matrix.keys()
    if unknown:
        raise SystemExit("Unknown assignments in report " + ", ".join(sorted(unknown)))
    observed = {matrix[k]["mission"] for k in set(raw) | {key for key, _ in pairs}}
    scopes = {"wave1": {"M4"}, "wave2": {"M1", "M2", "M3"}, "all": {"M1", "M2", "M3", "M4"}}
    missions = scopes.get(scope, observed | (scopes["wave2"] if observed - {"M4"} else set()))
    if not missions or not observed <= missions:
        raise SystemExit("Select a scope covering all launches.")
    lines = ["# Django delivery scorecard", "",
             "The first table for each setting counts verified deliveries across all launches, including failures and budget stops. "
             "All other table measurements use the same missions for every method within a compaction setting. "
             "A mission needs ten unique attempts and thirteen valid comparisons. A dash means unavailable.", "",
             "Main peak averages the largest lead request in each attempt, measured in input tokens. "
             "The percentage averages that request’s share of its reported capacity. "
             "Team input, output and completed compactions are means per attempt. Overlap counts attempts "
             "with at least two simultaneous helpers. Seconds average time to verification or failure under concurrent load. "
             "The CSV separates these durations for completed launches.", "",
             "Differences subtract the named Codex control. Plain is Codex without Guidance. Guided is Codex with Guidance. "
             "Change subtracts the original setup from the guided setup. Beyond Codex subtracts Codex’s own change. "
             "Verified differences count additional successes on matched missions. Compare speed and usage at equal quality. "
             "One attempt per condition cannot establish a ranking.", "",
             "[Full scorecard](scorecard.csv) · [All launches](raw_results.csv) · [Individual comparisons](comparisons.csv)", ""]
    result = []
    for setting in SETTINGS:
        scores, gaps = score(setting, sorted(missions), matrix, raw, pairs, run_ids)
        lines.extend(section(scores, gaps))
        result.extend(scores)
    output = directory / "scorecard.csv"
    markdown = directory / "scorecard.md"
    if output.exists() or markdown.exists():
        raise SystemExit("Existing scorecard preserved. Use a fresh report directory.")
    fields = list(dict.fromkeys(k for row in result for k in row))
    with output.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fields)
        writer.writeheader()
        for row in result:
            writer.writerow({k: round(v, 6) if isinstance(v, float) else v for k, v in row.items()})
    markdown.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    print(markdown)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report_dir", type=Path)
    parser.add_argument("--scope", choices=("auto", "wave1", "wave2", "all"), default="auto")
    args = parser.parse_args()
    main(args.report_dir, args.scope)
