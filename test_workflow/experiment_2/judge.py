"""Grade staged release checks locally in a separate Windows AppContainer."""
import base64
import hashlib
import json
from pathlib import Path
import re
import shutil
import platform
import sys
import time
import local_check as native

CASES = Path(__file__).resolve().parents[1] / "cases"
sys.path.insert(0, str(CASES))
import fixture


def digest(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def stage(folder, files, allowed):
    for key, value in files.items():
        if not re.fullmatch(allowed, key) or ".." in key or "\\" in key:
            raise ValueError("Unsupported release asset")
        path = folder/key
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as f:
            f.write(base64.b64decode(value, validate=True))


def run_phase(kind, label, tree, sid):
    args = ["test", label, "--testrunner=_results.Runner", "--noinput",
            "--verbosity=2", "--settings=pilotapp.settings", "--no-color"]
    code = ("import os, sys, runpy; sys.path.append(os.getcwd()); "
            "runpy.run_module('django',run_name='__main__',alter_sys=True)")
    started = time.monotonic()
    out = tree.parent
    log = out/(kind+'.log')
    stdout = out/(kind+'.stdout')
    with log.open('xb') as err, stdout.open('xb') as stream:
        status = native.child(sid, tree, code, args, stream, err, fixture.TIMEOUT)
    elapsed = round(1000*(time.monotonic()-started),3)
    checks = []
    for line in stdout.read_text(encoding='utf8',errors='replace').splitlines():
        if line.startswith("CASE_RECORD "):
            checks.append(json.loads(line.removeprefix("CASE_RECORD ")))
    if not checks or status is None:
        checks.append(dict(check_id=kind,check_status='timeout' if status is None else 'error',duration_ms=elapsed))
    passed = status == 0 and all(c['check_status']=='pass' for c in checks)
    return dict(phase=kind,exit=status,passed=passed,duration_ms=elapsed,metrics=[],
                checks=checks,log=log.name,stdout=stdout.name)


def job(data):
    runtime = json.loads((native.RUNTIME/'receipt.json').read_bytes())
    image = 'windows:' + platform.version() + ':' + runtime['identity']
    if data["judge"] != digest(Path(__file__)) or data["fixture"] != digest(CASES/"fixture.py") or (
        data["reporter"] != digest(CASES/"_results.py")
    ):
        raise RuntimeError("Check driver changed")
    pin = runtime['pin']
    if pin != fixture.PIN or pin != data["pin"]:
        raise RuntimeError("Framework revision changed")
    label = data["label"]
    if not re.fullmatch(r"pilotapp(?:\.[a-zA-Z_]\w*)*", label):
        raise ValueError("Invalid public test label")
    if data["hidden"] and label != "pilotapp":
        raise ValueError("All public checks are required for a submission")
    records = []
    with native.slot() as (out, sid):
        for kind, target in [("public", label), ("hidden", "acceptance_suite.acceptance")]:
            if kind == "hidden" and not data["hidden"]:
                continue
            tree = out/kind
            tree.mkdir()
            stage(tree, data["app"], r"pilotapp/(?:[\w-]+/)*[\w.-]+\.(?:py|jsonl?|csv|txt|xml|html|tsv)")
            shutil.copyfile(CASES/"_results.py", tree/"_results.py")
            if kind == "hidden":
                stage(tree/"acceptance_suite", data["hidden"], r"(?:[\w-]+/)*[\w.-]+\.(?:py|jsonl?|csv|txt)")
                (tree/"acceptance_suite"/"__init__.py").touch()
            before = fixture.inventory(tree/"pilotapp")
            result = run_phase(kind, target, tree, sid)
            if before != fixture.inventory(tree/"pilotapp"):
                raise RuntimeError("Submission changed during grading")
            # Only return the current phase's output. The model sees visible checks only.
            for field in ("log","stdout"):
                body = (out / result[field]).read_text(encoding="utf8",errors="replace")
                result[field] = "\n".join(line for line in body.splitlines()
                                          if not line.startswith("CASE_RECORD "))[-60000:]
            records.append(result)
    return {"image": image, "phases": records, "passed": all(r["passed"] for r in records)}


if __name__ == "__main__":
    if sys.argv[1:] != ["--sandbox"]:
        raise SystemExit("Expected --sandbox and a JSON check packet on stdin")
    print(json.dumps(job(json.load(sys.stdin))))
