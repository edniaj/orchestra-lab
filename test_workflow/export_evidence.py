"""Pack finished attempts for analysis without shipping full framework clones."""
import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

TOP = {"events.jsonl", "summary.json", "launch.json", "manifest.json", "changes.json",
       "raw_results.csv", "checks.csv", "facts.csv", "workers.csv",
       "usage_events.csv", "source_calls.csv"}
SUFFIXES = ("-input.json", "-report.md", "-changes.json")
CHECK_FILES = {".log", ".stdout", ".jsonl", ".csv", ".json"}


def export(batch, output):
    rows = []
    threads = set()
    with ZipFile(output, "x", ZIP_DEFLATED, compresslevel=6) as archive:
        for sidecar in sorted(batch.glob("B*/followup.json")):
            key = sidecar.relative_to(batch).as_posix()
            data = sidecar.read_bytes()
            archive.writestr(key,data)
            rows.append(hashlib.sha256(data).hexdigest() + "  " + key)
        for summary in sorted(batch.glob("B*/*/summary.json")):
            run = summary.parent
            doc = json.loads(summary.read_bytes())
            if doc["run_id"] != run.name or doc["attempt_id"] != run.parent.name:
                raise ValueError(f"Identity mismatch for {run}")
            for line in (run / "events.jsonl").read_text(encoding="utf-8").splitlines():
                event = json.loads(line)
                if event["type"] == "isolation":
                    key = event["thread_id_hash"]
                    if key in threads:
                        raise ValueError("Duplicate worker thread")
                    threads.add(key)
            for path in sorted(run.iterdir()):
                if path.name in TOP or path.name.endswith(SUFFIXES) or (
                    path.name.startswith("note-") and path.suffix == ".md"
                ):
                    files = [path]
                elif path.name == "evaluation" or (
                    path.name.startswith("visible-") and path.name[8:].isdecimal()
                ):
                    files = sorted(p for p in path.iterdir() if p.suffix in CHECK_FILES)
                else:
                    continue
                for f in files:
                    if f.is_symlink() or not f.is_file():
                        raise ValueError(f"Expected an ordinary file: {f}")
                    key = f.relative_to(batch).as_posix()
                    data = f.read_bytes()
                    archive.writestr(key, data)
                    rows.append(hashlib.sha256(data).hexdigest() + "  " + key)
        if not rows:
            raise ValueError("No evidence found")
        archive.writestr("SHA256SUMS", "\n".join(rows) + "\n")
    print(f"Packed {len(rows)} evidence files and {len(threads)} distinct threads")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("batch", type=Path)
    parser.add_argument("output", type=Path)
    opts = parser.parse_args()
    export(opts.batch, opts.output)
