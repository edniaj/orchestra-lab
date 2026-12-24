import csv
import json
from io import StringIO


COLUMNS = (
    "key", "as_of", "currency", "status", "first", "locked_at", "history",
    "actual_id", "actual", "actual_fx", "median", "delta", "surprise_bp",
    "contributors", "excluded",
)


def _compact(records):
    return json.dumps(records, sort_keys=True, separators=(",", ":"))


def render(manifest):
    target = StringIO(newline="")
    writer = csv.writer(target)
    writer.writerow(COLUMNS)
    for row in manifest["rows"]:
        reading = row["actual"] or {}
        book = row["forecast"]
        writer.writerow((
            row["key"], row["as_of"], row["currency"], row["status"],
            row["first"], row["locked_at"], _compact(row["history"]),
            reading.get("id"), reading.get("value"), reading.get("fx"),
            book["median"], row["delta"], row["surprise_bp"],
            _compact(book["contributors"]), _compact(book["excluded"]),
        ))
    return target.getvalue().encode("utf-8")
