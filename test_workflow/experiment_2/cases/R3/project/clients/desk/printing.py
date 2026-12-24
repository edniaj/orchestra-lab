"""Import validation for production's nightly workbook."""

STATES = {
    "ready", "blocked", "running", "retry", "exhausted",
    "copying", "review", "publishing", "public",
}


def unpack(report):
    assert set(report) == {"as_of", "rows"}
    for row in report["rows"]:
        assert set(row) == {
            "job", "number", "state", "wake", "waiting", "received", "stored"
        }
        assert row["state"] in STATES
        assert (row["wake"] is not None) == (row["state"] in {"running", "retry"})
        yield (report["as_of"], row["job"], row["number"], row["state"],
               row["wake"], ",".join(row["waiting"]), row["received"], row["stored"])
