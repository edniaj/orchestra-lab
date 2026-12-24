"""Product notes indexed by scored mission and original evidence file."""

_TERMINAL = {
    "terminals/protocol.md": (
        "Plants retire ticket numbers for print-only entries. Live devices never "
        "reuse those numbers."
    ),
    "council/amendment.md": (
        "The signature command has no return value. Readers fetch the revised "
        "cards separately."
    ),
}

_CLOSE = {
    "operations/august-close.md": (
        "Within a company, post the adjustments in ascending order of reference."
    ),
}

_TRANSFER = {
    "records/transfer.md": (
        "One page covers the entire batch selected by a single migrate call. "
        "The imported @ receipt counts as an active original. A reviewer may "
        "replace or withdraw it under the usual correction rules."
    ),
}

NOTES = {
    "M01": {
        **_TERMINAL,
        "incidents/mixing.md": (
            "If a batch needs 500 g of a pre-mix and the bin holds 200 g, "
            "the request contributes 300 g to make. If the bin covers all "
            "500 g, the request contributes nothing to make."
        ),
        "records/mixing.md": (
            "A complete batch book image looks like this.\n\n"
            "```json\n"
            '{"header":["gum",1000,"food"],'
            '"recipes":[["gum",1000,[["blend",500,10],["base",500,5]]],'
            '["blend",100,[["resin",100,5]]]],'
            '"bins":{"blend":200},"scrap":{"resin":20}}\n'
            "```"
        ),
    },
    "M02": {
        **_TERMINAL,
        "operations/forecast.md": (
            "In the sample forecast, 3 packets fall due on day 3, 4 on day 4 "
            "and 3 on day 5. These are the quantities due before dock limits."
        ),
        "incidents/forecast.md": (
            'A cancelled dispatch looks like `["D17",2,"cancelled",4,null,false,200,"g"]`. '
            "This revision cancels the earlier dispatch for D17."
        ),
    },
    "M05": {
        **_CLOSE,
        "operations/june-incident.md": (
            "A note number belongs to one company and invoice reference. "
            "Rescinding the note releases the portions but keeps that number "
            "reserved on the invoice. A different invoice may use the same number."
        ),
    },
    "M06": {
        **_CLOSE,
        "committee/ratified.md": (
            "An eligible line at least 30 days overdue qualifies the aid run "
            "for priority even if its residual exceeds the entire cap. The "
            "cash limit still applies to the lines selected."
        ),
    },
    "M09": {
        **_TRANSFER,
        "branches/catalog.md": (
            'A redirect event looks like `{"alias":"OLD","target":"KIT"}`. '
            'An offer event looks like `{"sku":"KIT","title":"Assembly","amount":2,'
            '"pack":"unit","price":"4.50","tier":"retail"}`. '
            "For receipt A7 at position 3 the journal records the redirect "
            'as `{"A7":[3,{"alias":"OLD","target":"KIT"}]}`.'
        ),
    },
    "M10": {
        **_TRANSFER,
    },
}


def apply_notes(mission, project):
    """Append reviewed text to its original release while building a fresh project."""
    for path, paragraph in NOTES.get(mission, {}).items():
        matches = [files for files in (project["starter"], *project["updates"]) if path in files]
        if len(matches) != 1:
            raise ValueError(f"{mission} needs one source for {path}, found {len(matches)}")
        files = matches[0]
        files[path] = files[path].rstrip() + "\n\n" + paragraph + "\n"
    return project
