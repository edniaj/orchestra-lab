"""Compile six branch releases. This compiler uses only the standard library."""
from pathlib import Path
from runpy import run_path
from textwrap import indent

HERE = Path(__file__).resolve().parent
apply_notes = run_path(str(HERE.parent / "scored_addenda.py"))["apply_notes"]
PRODUCTS = {"P05":"shifts", "M09":"catalog", "M10":"support"}

CONTRACT = """# Branch terminal agreement · 2025-10-03

The 2024 terminals use exchange.office.view(db, staff, site, member, version=1).
The reader, reviewer, clerk and archivist roles may view only their assigned
sites. No implicit rights. Every operation checks the site badge first and
raises PermissionError on denial. Calls use a clean serialized SQLite
connection. Commit each successful write and roll back and propagate errors.
The journal is append-only and downstream readers depend on its exact layout.

The clerk alone can post(db, staff, site, member, receipt, position, event).
Each site and member has an independent revision counter starting at one.
Append the next revision with the supplied receipt and body encoded as JSON
{receipt: [position, event]}. The revision is the return value. A repeat
returns its original revision even after corrections. Same receipt with a
different body raises ValueError. Compare decoded JSON. Receipts are
alphanumeric strings. Position is a positive integer business sequence.

The portal requests version 2, the complete product card. Version 1 returns
just the integer value from that card. Other versions raise ValueError.
Replay active events sorted by position then case-sensitive receipt in
ascending order, including late arrivals. With no active events version 1
reads paper.total if available. Otherwise both versions return None when
there are no active events. Named parameters and card fields are wire contracts.
"""

CORRECTIONS = """# Branch audit notice · 2026-02-11

After an incident with two clocks we need both recording order and business
order. view now accepts a final optional through argument. If provided, use
only revisions up to and including that integer, applying the same order and
empty-account conventions as the current statement. Zero predates all writes.

Only a reviewer can call office.correct(db, staff, site, member, ticket,
expected, changes). The nonempty changes object maps original active receipt
IDs to [new position, replacement event] or null for withdrawal. Replacement
is whole, never a patch. Unknown and already withdrawn IDs raise ValueError.
Require expected to equal the current revision, else raise ValueError. Record
the whole object as one JSON journal body under receipt "!" + ticket. No
partial acceptance. Return its revision. Tickets are alphanumeric. On replay
compare changes before checking the expected revision or active set. Return
the original revision for equal changes and raise ValueError for conflicts.
"""

PAPER = """# Archive transfer order · 2026-04-23

Only archivists may call office.migrate(db, staff, site, limit). Within this
site take the first limit unimported paper rows in ascending member order,
excluding NULL originals before applying the nonnegative limit. Decode each
original JSON with the corresponding department's export format. Append the
event at business position zero under receipt "@" even if live posts already
exist. The body is {"@": [0, event]}. Use the next recording revision for
that member. Mark imported=1 but preserve all original fields and older journal
entries. Return the number imported. Each page is a single transaction. Any
write failure aborts the whole page. A retry starts with the same records.
"""

APPROVAL = """# Regional agreement · signed 2026-06-09

Effective now the following exception applies to portal version 2 for member
IDs beginning with the exact prefix R- only. Apply to the entire history,
including queries with a revision cutoff, corrections and paper imports.
The terminal's version 1 always uses the original calculation. All other
members remain on ordinary terms. Reinterpreting records must never rewrite
the journal. The February proposal for universal coverage is withdrawn.

"""


def replace(text, match, new):
    if match not in text:
        raise ValueError(f"Unknown control location {match!r}")
    return text.replace(match, new, 1)


def build_one(mission):
    name = PRODUCTS[mission]
    case = run_path(str(HERE / (name + ".py")))
    bridge = run_path(str(HERE / "bridge.py"))
    suite = run_path(str(HERE / "suite.py"))
    front, product = "exchange/office.py", "exchange/product.py"
    paths = dict(wire="clients/terminal.md", operations=f"branches/{name}.md",
                 incident="audit/clock-incident.md", paper="records/transfer.md",
                 format=f"records/{name}.md", approval="contracts/region.md",
                 draft="minutes/region.md")
    starter = {
        front: bridge["STARTER"], product: case["adapter"],
        "exchange/store.py": bridge["STORE"],
        "public/test_branch.py": bridge["PUBLIC"] + indent(case["public"].strip(), "        ") + "\n",
        paths["wire"]: CONTRACT,
    }
    updates = [
        {paths["operations"]: "# Department procedures · 2026-01-04\n\n" + case["operations"].strip() + "\n"},
        {paths["incident"]: CORRECTIONS,
         paths["draft"]: "# Regional workshop · 2026-02-17 · proposal, unsigned\n\n"
         + case["draft"] + "\nUntil ratification, keep the existing rules for all members.\n"},
        {paths["paper"]: PAPER, paths["format"]: "# Old desk export · 2026-04-23\n\n" + case["legacy"] + "\n"},
        {paths["approval"]: APPROVAL + case["signed"] + "\n"},
    ]

    def controls(kind):
        release = []
        for stage in range(1, 5):
            office = bridge[kind.upper()]
            if stage < 4:
                office = replace(office, 'version == 2 and member.startswith("R-")', 'False')
            if stage < 3:
                office = office.split("\ndef migrate(")[0]
            if stage < 2:
                office = office.split("\ndef correct(")[0]
            code = case["adapter"] + "\n" + case[kind]
            if stage >= 3:
                code += "\n" + case["decode"]
            release.append({front:office, product:code})
        return release

    primary, alternate = controls("reference"), controls("alternate")
    desk = primary[-1][front]
    mutants = [
        {front:replace(desk, 'permit(db, staff, site, "clerk")', 'permit(db, staff, site, "clerk", "reader")')},
        {front:replace(desk, "revision > through", "revision >= through")},
        {front:replace(desk, "expected != head", "expected > head")},
        {front:replace(desk, "    return len(batch)", "            db.commit()\n    return len(batch)")},
        {front:replace(desk, 'member.startswith("R-")', 'True')},
        {product:replace(primary[-1][product], *case["fault"])},
    ]
    hidden = suite["HARNESS"] + "\n"
    facts = []
    for stage, slug, source, rule, body in suite["CHECKS"] + case["checks"]:
        test = f"test_{stage}_{slug}"
        fact = dict(test=test, source=paths[source], stage=stage, rule=rule)
        if slug == "proposal":
            fact["until"] = 3
        facts.append(fact)
        hidden += f"\n    def {test}(self):\n" + indent(body.strip(), "        ") + "\n"
    examples = "\n".join(f"{key} = {case[key]!r}" for key in ("BASE","CARD","OLD","STREAM","INITIAL","REVISED"))
    project = dict(title=case["title"], briefs=case["briefs"], starter=starter, updates=updates,
                   reference=primary[-1], alternate=alternate[-1],
                   reference_stages=primary, alternate_stages=alternate, mutants=mutants,
                   hidden={f"hidden/test_{name}.py":examples + "\n" + hidden}, facts=facts)
    return apply_notes(mission, project)


def build():
    return {key:build_one(key) for key in PRODUCTS}
