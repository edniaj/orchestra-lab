"""Map grader fault IDs to their original controls. Never run the solutions here."""
import csv
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
OUT = HERE / "results"


def targets(cohort):
    # The two cohorts both use a module named "study" and have different cases.
    cwd = HERE.parent / "experiment_2" / ("workflow_" + cohort)
    cmd = ("import study,json;print(json.dumps({m:study.h.case(d)['mutant_tests'] "
           "for m,d in study.DOMAINS.items()}))")
    return json.loads(subprocess.check_output([sys.executable, "-B", "-c", cmd], cwd=cwd))


def rows():
    protocol = json.loads((OUT / "protocol.json").read_text(encoding="utf-8"))
    labels = {**targets("v4"), **targets("v5")}
    for mission in protocol["packages"]:
        mid = mission["id"]
        columns = {}
        for arm in protocol["arms"]:
            slot = OUT / (mid + "-" + arm)
            if not (slot / "grade.json").is_file():
                continue
            result = json.loads((slot / "result.json").read_text(encoding="utf-8"))
            grade = json.loads((slot / "grade.json").read_text(encoding="utf-8"))
            if result["cause"] == "infrastructure":
                continue
            hits = grade["regression_v2"]["detected_by_fault"]
            if hits and set(hits) != {"fault_" + str(i) for i in range(len(labels[mid]))}:
                raise ValueError("Control IDs differ for " + mid)
            if grade["faults_total"] != len(labels[mid]):
                raise ValueError("Control count differs for " + mid)
            columns[arm] = hits if result["submitted"] else {}
        for i, test in enumerate(labels[mid]):
            key = "fault_" + str(i)
            row = {"mission": mid, "fault": key, "target": test}
            for arm in protocol["arms"]:
                row[arm] = int(bool(columns[arm].get(key))) if arm in columns else ""
            yield row


if __name__ == "__main__":
    records = list(rows())
    tmp = OUT / "faults.csv.tmp"
    with tmp.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=records[0].keys())
        writer.writeheader()
        writer.writerows(records)
    tmp.replace(OUT / "faults.csv")
    print(len(records), "seeded faults across", len({r["mission"] for r in records}), "missions")
