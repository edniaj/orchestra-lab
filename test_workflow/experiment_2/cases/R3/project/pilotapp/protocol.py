"""Translate the two rack encoders into the journal vocabulary."""
from .errors import Invalid


def decode(data, frames):
    if "id" in data:
        receipt = data["id"]
        if data["what"] == "file":
            data = {"file": {"name": data["frame"], "revision": data["version"],
                             "object": data["path"], "bytes": data["size"]}}
        elif data["what"] == "ok":
            data = {"seal": [{"name": k, "revision": v} for k, v in data["take"].items()]}
        else:
            data = {"fault": data["reason"]}
    else:
        receipt = data["receipt"]
    if "file" in data:
        item = data["file"]
        return receipt, f"file/{item['name']}/{item['revision']}", {"file": item}
    if "seal" in data:
        return receipt, "end", {"seal": {p["name"]: p["revision"] for p in data["seal"]}}
    if "fault" in data:
        return receipt, "end", {"fault": data["fault"]}
    raise Invalid
