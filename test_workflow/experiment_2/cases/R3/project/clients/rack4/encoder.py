"""Encoder 4.2. The tunnel adds a fresh trace label on every send."""


def image(receipt, name, revision, locator, size):
    record = {"name": name, "revision": revision, "object": locator, "bytes": size}
    return {"receipt": receipt, "file": record}


def close(receipt, selected):
    return {"receipt": receipt, "seal": [
        {"name": frame, "revision": revision} for frame, revision in selected.items()
    ]}


def abort(receipt, code):
    return {"receipt": receipt, "fault": code}
