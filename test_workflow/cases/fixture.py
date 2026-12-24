"""Stage a single participant tree or evaluate a submitted app in isolation."""

import argparse
import csv
import hashlib
import json
import os
import re
import platform
import importlib.metadata
import sqlite3
import uuid
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

CASES = Path(__file__).resolve().parent
GUIDANCE = CASES.parent / "guidance" / "overlay"
DJANGO = CASES.parents[1] / ".benchmarks" / "django-5.2.8"
PIN = "47fe39af56ecd0ad73b9c7562511015e96b91b80"
FIXED = {
    "M1": ["urls.py", "models.py", "routing.py", "confirmations.py"],
    "M2": ["urls.py", "models.py"],
    "M3": ["models.py", "migrations/__init__.py", "migrations/0001_initial.py",
           "migrations/0002_expand.py"],
    "M4": ["urls.py", "feed.py"],
}
EXCLUDE = shutil.ignore_patterns("__pycache__", "*.pyc", "*.pyo")
TIMEOUT = 180


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inventory(folder):
    return {
        p.relative_to(folder).as_posix(): digest(p)
        for p in sorted(folder.rglob("*"))
        if p.is_file() and "__pycache__" not in p.parts and p.suffix not in (".pyc", ".pyo")
    }


def clone_source(dest):
    # Use only the pinned local source, never the current contents of the working tree.
    subprocess.run([
        "git", "clone", "--quiet", "--no-hardlinks", "--no-checkout",
        str(DJANGO), str(dest),
    ], check=True)
    git = ["git", "-C", str(dest)]
    subprocess.run(git + ["remote", "remove", "origin"], check=True)
    subprocess.run(git + ["config", "core.autocrlf", "false"], check=True)
    subprocess.run(git + ["checkout", "--quiet", "--detach", PIN], check=True)


def overlay(source, dest):
    shutil.copytree(source, dest, dirs_exist_ok=True, ignore=EXCLUDE)


def prepare(case, dest, setup):
    if dest.exists():
        raise FileExistsError(dest)
    clone_source(dest)
    project = case / "project"
    for entry in project.iterdir():
        if (dest / entry.name).exists():
            raise ValueError(f"Project collides with checkout at {entry.name}")
    overlay(project, dest)
    if setup == "guided":
        overlay(GUIDANCE, dest)

    # Give worktrees the same starter files and map as their lead.
    git = ["git", "-C", str(dest)]
    files = ["pilotapp", "SCENARIO.md"]
    if setup == "guided":
        files.extend(["AGENTS.md", "guides"])
    subprocess.run(git + ["add", "-f", "--", *files], check=True)
    author = {"NAME": "Fixture Builder", "EMAIL": "fixture@example.invalid",
              "DATE": "2026-12-24T00:00:00Z"}
    env = dict(os.environ)
    for who in ("AUTHOR", "COMMITTER"):
        for key, value in author.items():
            env[f"GIT_{who}_{key}"] = value
    subprocess.run(git + ["commit", "--quiet", "--no-gpg-sign", "-m",
                          "Prepare the application workspace"], env=env, check=True)


def validate_candidate(case, candidate):
    app = candidate / "pilotapp"
    if not app.is_dir():
        raise ValueError("Missing pilotapp directory")
    for path in [app, *app.rglob("*")]:
        if path.is_symlink() or path.is_junction():
            raise ValueError(f"Linked submission path: {path}")
    fixed = ["__init__.py", "settings.py", "tests.py", *FIXED[case.name]]
    for filename in fixed:
        if digest(app / filename) != digest(case / "project" / "pilotapp" / filename):
            raise ValueError(f"Protected file changed: pilotapp/{filename}")
    if digest(candidate / "SCENARIO.md") != digest(case / "project" / "SCENARIO.md"):
        raise ValueError("Scenario changed")
    return app


def write_json(path, obj):
    path.write_text(json.dumps(obj, indent=2) + "\n", encoding="utf-8")


def native_image():
    if sys.platform != "darwin":
        raise RuntimeError("The native evaluator requires macOS")
    versions = {name: importlib.metadata.version(name) for name in ("sqlparse", "asgiref", "tzdata")}
    details = [platform.mac_ver()[0], platform.machine(), sys.version, sqlite3.sqlite_version, versions]
    return "macos:" + hashlib.sha256(json.dumps(details).encode()).hexdigest()


def mac_command(image, django, tree, arguments):
    if native_image() != image:
        raise RuntimeError("Unexpected macOS evaluator runtime")
    scratch = (tree / ".runtime").resolve()
    scratch.mkdir(exist_ok=True)
    # Attach the profile to this child only. No system configuration changes.
    mounts = [tree.resolve(), Path(sys.prefix).resolve(), Path(sys.base_prefix).resolve(),
              Path(sys.executable).resolve().parent, django.resolve()]
    roots = " ".join(f"(subpath {json.dumps(str(p))})" for p in mounts)
    profile = f"""
(version 1)
(deny default)
(allow process-exec (literal {json.dumps(str(Path(sys.executable).resolve()))})
    (literal {json.dumps(str(Path(sys.base_prefix).resolve() / "Resources/Python.app/Contents/MacOS/Python"))}))
(allow sysctl-read mach-lookup file-read-metadata)
(allow file-read* {roots} (literal "/") (literal {json.dumps(str(django.resolve().parent))})
    (subpath "/System") (subpath "/usr") (subpath "/Library/Apple")
    (subpath "/opt/homebrew/Cellar") (subpath "/opt/homebrew/opt")
    (subpath "/private/etc") (subpath "/private/var/db/timezone")
    (literal "/dev/urandom") (literal "/dev/random") (literal "/dev/null"))
(allow file-write* (subpath {json.dumps(str(scratch))}) (literal "/dev/null"))
"""
    env = {"PATH": "/usr/bin:/bin", "HOME": str(scratch), "TMPDIR": str(scratch),
           "PYTHONDONTWRITEBYTECODE": "1", "PYTHONHASHSEED": "0", "TZ": "UTC",
           "PYTHONUTF8": "1", "PYTHONNOUSERSITE": "1", "CASE_EVIDENCE": "-"}
    if django.resolve().parent != tree.resolve():
        env["PYTHONPATH"] = str(django.resolve().parent)
    return ["/usr/bin/sandbox-exec", "-p", profile, sys.executable, *arguments], env


def isolated_command(image, django, tree, arguments, container):
    """Use a prebuilt local environment. Give the app no writable host mount."""
    if not re.fullmatch(r"sha256:[0-9a-f]{64}", image):
        raise ValueError("Expected a pinned local image ID")
    command = [
        "docker", "run", "--rm", "--name", container, "--pull=never",
        "--network=none", "--read-only", "--user=65534:65534", "--cap-drop=ALL",
        "--security-opt=no-new-privileges", "--pids-limit=128", "--cpus=2",
        "--memory=2g", "--tmpfs=/tmp:rw,nosuid,nodev,size=256m", "-w", "/work",
        "-e", "CASE_EVIDENCE=-", "-e", "PYTHONDONTWRITEBYTECODE=1", "-e", "TZ=UTC",
        "-e", "PYTHONHASHSEED=0", "-e", "PYTHONUTF8=1",
    ]
    mounts = {"django": django, "pilotapp": tree / "pilotapp"}
    for name in ("acceptance_suite", "_results.py"):
        if (tree / name).exists():
            mounts[name] = tree / name
    for name, path in mounts.items():
        command += ["--mount", f"type=bind,src={path.resolve()},dst=/work/{name},readonly"]
    return command + [image, "python", *arguments]


def run_phase(stage, label, tree, output, image=None, django=None):
    evidence = output / (stage + ".jsonl")
    log = output / (stage + ".log")
    stdout = output / (stage + ".stdout")
    env = dict(os.environ)
    for name in ("PYTHONPATH", "PYTHONHOME", "DJANGO_SETTINGS_MODULE"):
        env.pop(name, None)
    env.update(CASE_EVIDENCE=str(evidence), PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1",
               PYTHONNOUSERSITE="1", PYTHONHASHSEED="0", TZ="UTC")
    command = [sys.executable, "-m", "django"]
    if label:
        command.extend(["test", label, "--testrunner=_results.Runner", "--noinput",
                        "--verbosity=2"])
    else:
        command.extend(["makemigrations", "pilotapp", "--check", "--dry-run", "--noinput"])
    command.extend(["--settings=pilotapp.settings", "--no-color"])
    container = None
    if image and image.startswith("macos:"):
        command, env = mac_command(image, django or tree / "django", tree, command[1:])
    elif image:
        container = "orchestra-" + uuid.uuid4().hex
        command = isolated_command(image, django or tree / "django", tree, command[1:], container)
    started = time.monotonic()
    with log.open("xb") as stream, stdout.open("xb") as events:
        try:
            proc = subprocess.run(command, cwd=tree, env=env, stdin=subprocess.DEVNULL,
                                  stdout=events, stderr=stream, timeout=TIMEOUT)
            code = proc.returncode
        except subprocess.TimeoutExpired:
            code = None
            if container:
                subprocess.run(["docker", "kill", container], stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL, timeout=20)
    elapsed = round((time.monotonic() - started) * 1000, 3)
    if image:
        lines = stdout.read_text(encoding="utf-8", errors="replace").splitlines()
        with evidence.open("x", encoding="utf-8") as stream:
            for line in lines:
                if line.startswith("CASE_RECORD "):
                    stream.write(line.removeprefix("CASE_RECORD ") + "\n")
    records = []
    if evidence.exists():
        for line in evidence.read_text(encoding="utf-8").splitlines():
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError:
                records.append({"check_id": stage, "check_status": "incomplete"})
    if not label or not records or code is None:
        status = "timeout" if code is None else "error"
        if not label and code is not None:
            status = "pass" if code == 0 else "fail"
        records.append({"check_id": stage, "check_status": status, "duration_ms": elapsed})
    metrics = []
    for line in stdout.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.startswith("METRIC "):
            try:
                metrics.append(json.loads(line[7:]))
            except json.JSONDecodeError:
                metrics.append({"incomplete": True})
    passed = code == 0 and all(r["check_status"] == "pass" for r in records)
    return {"phase": stage, "exit": code, "passed": passed, "duration_ms": elapsed,
            "metrics": metrics, "checks": records, "log": log.name, "stdout": stdout.name}


def grade(case, output, kind, candidate, image=None):
    # Only the submitted application is imported into a new evaluator tree.
    project = case / "project"
    app = validate_candidate(case, candidate) if candidate else project / "pilotapp"
    output.mkdir(parents=True, exist_ok=False)
    report = {
        "mission": case.name, "kind": kind, "pin": PIN, "python": sys.version, "image": image,
        "fixture": inventory(project), "hidden": inventory(case / "hidden"),
        "reporter": digest(CASES / "_results.py"), "driver": digest(Path(__file__)),
        "phases": [], "status": "incomplete",
    }
    manifest = output / "result.json"
    write_json(manifest, report)
    with tempfile.TemporaryDirectory(prefix="mission-") as directory:
        tree = Path(directory) / "checkout"
        clone_source(tree)
        shutil.copy2(project / "SCENARIO.md", tree)
        overlay(app, tree / "pilotapp")
        if kind == "reference":
            overlay(case / "reference", tree)
        report["submission"] = inventory(tree / "pilotapp")
        shutil.copy2(CASES / "_results.py", tree)
        phases = [("public", "pilotapp")]
        if case.name == "M3":
            phases.append(("schema", None))
        phases.append(("hidden", "acceptance_suite.acceptance"))
        for stage, label in phases:
            if stage == "hidden":
                overlay(case / "hidden", tree / "acceptance_suite")
                (tree / "acceptance_suite" / "__init__.py").touch()
            result = run_phase(stage, label, tree, output, image)
            report["phases"].append(result)
            write_json(manifest, report)
            if report["submission"] != inventory(tree / "pilotapp"):
                raise ValueError("Application changed during evaluation")
    columns = ["phase", "check_id", "check_status", "duration_ms", "evidence_path"]
    with (output / "checks.csv").open("x", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=columns)
        writer.writeheader()
        for phase in report["phases"]:
            for record in phase["checks"]:
                writer.writerow({**record, "phase": phase["phase"], "evidence_path": phase["log"]})
    passed = all(phase["passed"] for phase in report["phases"])
    report["status"] = "pass" if passed else "did_not_pass"
    write_json(manifest, report)
    return 0 if passed else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    stage = actions.add_parser("prepare", help="materialize only participant-visible files")
    judge = actions.add_parser("grade", help="execute checks, for an authorized evaluation only")
    visible = actions.add_parser("visible", help="run a scoped check in a disposable container")
    visible.add_argument("--label", required=True)
    visible.add_argument("--candidate", type=Path, required=True)
    visible.add_argument("--checkout", type=Path, required=True)
    visible.add_argument("--image", required=True)
    judge.add_argument("--image")
    for action in [stage, judge, visible]:
        action.add_argument("mission", choices=FIXED)
        action.add_argument("--out", type=Path, required=True)
    stage.add_argument("--setup", choices=["original", "guided"], required=True)
    judge.add_argument("--kind", choices=["starter", "reference", "submission"], required=True)
    judge.add_argument("--candidate", type=Path)
    args = parser.parse_args()
    case = CASES / args.mission
    dest = args.out.resolve()
    if dest.is_relative_to(CASES.parents[1]):
        parser.error("Use a new directory outside the orchestration project")
    if args.action == "visible":
        if not re.fullmatch(r"pilotapp(?:\.[a-zA-Z_]\w*)*", args.label):
            parser.error("Invalid visible test label")
        validate_candidate(case, args.candidate)
        dest.mkdir(parents=True, exist_ok=False)
        with tempfile.TemporaryDirectory(prefix="visible-") as tmp:
            tree = Path(tmp)
            overlay(args.candidate / "pilotapp", tree / "pilotapp")
            shutil.copy2(CASES / "_results.py", tree)
            result = run_phase("visible", args.label, tree, dest, args.image,
                               args.checkout / "django")
            write_json(dest / "result.json", result)
            return 0 if result["passed"] else 1
    if args.action == "prepare":
        prepare(case, dest, args.setup)
        return 0
    if args.candidate and dest.is_relative_to(args.candidate.resolve()):
        parser.error("Keep grading evidence outside the submitted tree")
    if (args.kind == "submission") != (args.candidate is not None):
        parser.error("Provide --candidate only when grading a submission")
    return grade(case, dest, args.kind, args.candidate, args.image)


if __name__ == "__main__":
    sys.exit(main())
