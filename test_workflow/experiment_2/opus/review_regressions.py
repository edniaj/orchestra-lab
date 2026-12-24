"""Post-pilot sensitivity check. Offline only. Never edit original grades or launches."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import csv
import json
import sys
import zipfile

import cases
import judge
import prepare


def review(archive, out):
    plan = prepare.prepare("pilot")
    jobs = []
    with zipfile.ZipFile(archive) as z:
        def read(file):
            return json.loads(z.read(file))

        if read("protocol.json") != plan["freeze"]:
            raise ValueError("Pilot protocol mismatch")
        for row in plan["freeze"]["rows"]:
            name = row["mission"]
            case = cases.get(name)
            prefix = row["slot_id"] + "/"
            original = read(prefix + "result.json")
            data = z.read(prefix + "changes.json")
            if prepare.digest(data) != original["patch_hash"]:
                raise ValueError("Submission changed")
            tests = {c["path"]: c["after"] for c in json.loads(data)
                     if c["before"] is None and c["path"].startswith("exchange/test_")
                     and c["path"].endswith(".py")}
            if not tests:
                raise ValueError("No tests in submission")
            ids = {c["id"] for c in read(prefix + "evaluation.json")["public"]["checks"]
                   if c["id"].startswith("exchange.test_") and c["status"] == "pass"}
            versions = {"reference": case["reference"], "alternate": case["alternate"]}
            for i, mutant in enumerate(case["mutants"]):
                versions[f"fault_{i}"] = {**case["reference"], **mutant}
            for version, change in versions.items():
                if tests.keys() & change.keys():
                    raise ValueError("Test file collision")
                jobs.append((name, version, {**change, **tests}, ids))

    def examine(job):
        name, version, changes, ids = job
        res = judge.check(cases.get(name), 4, changes, "regressions")
        if res.get("process_error") or not res.get("complete"):
            raise ValueError(f"{name} {version}: check process failed")
        statuses = {c["id"]: c["status"] for c in res["checks"]}
        rows = [dict(mission=name, version=version, test=t,
                     outcome=statuses.get(t, "missing")) for t in sorted(ids)]
        return rows, dict(mission=name, version=version, details=res)

    rows, logs = [], []
    with ThreadPoolExecutor(3) as pool:
        for results, log in pool.map(examine, jobs):
            rows.extend(results)
            logs.append(log)
    # Require each counted test to pass on the submission AND both correct controls.
    clean = {(r["mission"], r["test"]) for r in rows
             if r["version"] in ("reference", "alternate") and r["outcome"] != "pass"}
    for r in rows:
        r["portable"] = (r["mission"], r["test"]) not in clean
        r["candidate_detection"] = (r["portable"] and r["outcome"] == "fail"
                                    and r["version"].startswith("fault_"))
    out.mkdir(parents=True, exist_ok=False)
    with (out/"sensitivity.csv").open("x", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    (out/"logs.json").write_text(json.dumps(logs, indent=2), encoding="utf8")
    for name in sorted({r["mission"] for r in rows}):
        detected = sorted({r["version"] for r in rows if r["mission"] == name and r["candidate_detection"]})
        print(name, "of", len(cases.get(name)["mutants"]), "possible faults detected", detected)


if __name__ == "__main__":
    review(Path(sys.argv[1]), Path(sys.argv[2]))
