"""Build the dedicated Windows grader interpreter. Run with long-env/Scripts/python.exe -I -B.

This copies trusted runtime files only. It does not grant access, run a model,
load an application or start the grading service.
"""

import base64
import hashlib
import importlib.metadata
import io
import json
import os
from pathlib import Path, PurePosixPath
import platform
import stat
import subprocess
import sys
import tarfile


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "cases"))
import fixture


ENV = HERE.parents[1] / ".benchmarks" / "long-env"
VERSIONS = {"asgiref": "3.9.2", "sqlparse": "0.5.5", "tzdata": "2025.2"}
NATIVE = (
    "python.exe", "python3.dll", "python312.dll", "vcruntime140.dll",
    "vcruntime140_1.dll", "LICENSE.txt",
)
SKIP = {"ensurepip", "idlelib", "tkinter", "turtledemo", "venv", "test", "tests"}


def regular(path):
    info = path.lstat()
    if info.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        raise ValueError(f"Unexpected link at {path}")
    if stat.S_ISDIR(info.st_mode):
        return False
    if not stat.S_ISREG(info.st_mode):
        raise ValueError(f"Unexpected file type at {path}")
    return True


def stdlib(lib):
    for f in lib.iterdir():
        if f.name in SKIP or f.name == "__pycache__":
            continue
        if regular(f):
            if f.suffix == ".py":
                yield f
        else:
            yield from stdlib(f)


def runtime_files():
    base = Path(sys.base_prefix)
    for name in NATIVE:
        src = base / name
        if regular(src):
            yield name, src.read_bytes()
    for src in (base / "DLLs").iterdir():
        if (src.suffix in {".pyd", ".dll"} and not src.name.startswith("_test")
                and src.stem not in {"_ctypes_test", "_tkinter", "tk86t", "tcl86t"} and regular(src)):
            yield "DLLs/" + src.name, src.read_bytes()
    for src in (base / "Lib").iterdir():
        if src.stem not in sys.stdlib_module_names or src.stem in SKIP:
            continue
        if regular(src):
            if src.suffix == ".py":
                yield "Lib/" + src.name, src.read_bytes()
        else:
            for child in stdlib(src):
                yield child.relative_to(base).as_posix(), child.read_bytes()
    # No site startup or registry/PYTHONPATH lookup. The trusted driver adds
    # the current grading directory explicitly, after these runtime paths.
    yield "python312._pth", b"Lib\nDLLs\npackages\n.\n"


def dependencies():
    site = ENV / "Lib" / "site-packages"
    for name, version in VERSIONS.items():
        dist = importlib.metadata.distribution(name)
        if dist.version != version or Path(dist.locate_file("")).resolve() != site.resolve():
            raise ValueError(f"Wrong package source or version for {name}")
        metadata = f"{name}-{version}.dist-info"
        # Use only recorded package files, excluding generated caches and CLI launchers.
        for f in dist.files:
            if f.parts[0] not in (name, metadata) or "__pycache__" in f.parts:
                continue
            path = site / f
            if ".." in f.parts or not regular(path) or not path.resolve().is_relative_to(site.resolve()):
                raise ValueError(f"Invalid package path {f}")
            data = path.read_bytes()
            digest = base64.urlsafe_b64encode(hashlib.sha256(data).digest()).decode().rstrip("=")
            if str(f) != metadata + "/RECORD" and (
                not f.hash or f.hash.mode != "sha256" or f.hash.value != digest
            ):
                raise ValueError(f"Package file differs from its RECORD entry at {f}")
            yield "packages/" + f.as_posix(), data


def framework():
    archive = subprocess.check_output([
        "git", "-C", str(fixture.DJANGO), "archive", "--format=tar", fixture.PIN, "--", "django/",
    ])
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:") as tar:
        for item in tar:
            if item.isdir():
                continue
            key = PurePosixPath(item.name)
            if (not item.isfile() or not key.is_relative_to("django") or ".." in key.parts
                    or "\\" in item.name or ":" in item.name):
                raise ValueError(f"Unexpected Django archive member {item.name}")
            yield "packages/" + key.as_posix(), tar.extractfile(item).read()


def inventory(dest):
    files = {}
    for path in dest.rglob("*"):
        if regular(path) and path != dest / "receipt.json":
            if path.stat().st_nlink != 1:
                raise ValueError(f"Unexpected hard link at {path}")
            files[path.relative_to(dest).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return files


def build():
    if (sys.platform != "win32" or sys.version_info[:2] != (3, 12)
            or Path(sys.executable).resolve() != (ENV / "Scripts" / "python.exe").resolve()):
        raise SystemExit("Use .benchmarks/long-env/Scripts/python.exe -I -B on Windows.")
    dest = Path(os.environ["LOCALAPPDATA"]) / "orchestra-2412" / "e2-runtime-v1"
    if regular(dest.parent):
        raise ValueError("Expected a dedicated runtime parent directory")
    files = {}
    dest.mkdir(exist_ok=False)
    for provider in (runtime_files, dependencies, framework):
        for key, data in provider():
            path = dest / key
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("xb") as f:
                f.write(data)
            files[key] = hashlib.sha256(data).hexdigest()
    if inventory(dest) != files or "packages/django/__init__.py" not in files:
        raise ValueError("Runtime contents do not match the source inventory")
    identity = hashlib.sha256(json.dumps(files, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    meta = dict(identity=identity, pin=fixture.PIN, python=platform.python_version(),
                versions=VERSIONS, file_count=len(files))
    with (dest / "receipt.json").open("x", encoding="utf-8") as f:
        json.dump(dict(meta, files=files), f, sort_keys=True, indent=2)
        f.write("\n")
    print(dest)
    print(json.dumps(meta))


if __name__ == "__main__":
    build()
