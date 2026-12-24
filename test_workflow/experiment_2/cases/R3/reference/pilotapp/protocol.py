"""Convert both encodings to a single immutable journal shape."""
import re

from .errors import Invalid


def require(ok):
    if not ok:
        raise Invalid


def fields(value, *keys):
    require(isinstance(value, dict) and value.keys() == set(keys))


def token(value):
    require(isinstance(value, str) and re.fullmatch("[A-Za-z0-9_-]{1,48}", value))
    return value


def count(value):
    require(type(value) is int and 0 < value <= 2147483647)
    return value


def convert(data):
    receipt = token(data.get("id"))
    if data.get("what") == "file":
        fields(data, "id", "what", "frame", "version", "path", "size")
        return receipt, {"file": {"name": data["frame"], "revision": data["version"],
                                  "object": data["path"], "bytes": data["size"]}}
    if data.get("what") == "ok":
        fields(data, "id", "what", "take")
        require(isinstance(data["take"], dict))
        return receipt, {"seal": [{"name": k, "revision": v} for k, v in data["take"].items()]}
    fields(data, "id", "what", "reason")
    require(data["what"] == "error")
    return receipt, {"fault": data["reason"]}


def decode(data, frames):
    body = data.copy()
    body.pop("trace", None)
    if "id" in body:
        receipt, body = convert(body)
    else:
        receipt = token(body.pop("receipt", None))
    if "file" in body:
        fields(body, "file")
        item = body["file"]
        fields(item, "name", "revision", "object", "bytes")
        require(token(item["name"]) in frames)
        token(item["object"])
        count(item["bytes"])
        rev = count(item["revision"])
        return receipt, f"file/{item['name']}/{rev}", body
    if "seal" in body:
        fields(body, "seal")
        require(isinstance(body["seal"], list))
        selection = {}
        for item in body["seal"]:
            fields(item, "name", "revision")
            name = token(item["name"])
            require(name not in selection)
            selection[name] = count(item["revision"])
        require(selection.keys() == set(frames))
        return receipt, "end", {"seal": selection}
    fields(body, "fault")
    token(body["fault"])
    return receipt, "end", body
