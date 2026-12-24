"""Remote kit from the original freight racks."""


def image(receipt, name, revision, locator, size):
    return dict(id=receipt, what="file", frame=name, version=revision, path=locator, size=size)


def close(receipt, selected):
    return dict(id=receipt, what="ok", take=selected)


def abort(receipt, code):
    return dict(id=receipt, what="error", reason=code)
