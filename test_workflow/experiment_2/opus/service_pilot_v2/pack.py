"""Fresh service pilot using the branch journal's existing wire format."""
from pathlib import Path
from runpy import run_path
from textwrap import indent

HERE = Path(__file__).resolve().parent
BRANCH = HERE.parent / "service"

BRIEFS = [
    "Workshop dispatch is turning work away when another choice of equipment would fit. Give both desks the best possible daily plan, including late requests.",
    "Audit found work on the wrong boards. Let reviewers fix entries and move a group to the right board safely. Keep yesterday’s decisions reproducible.",
    "Bring the old repair slips into the same system. An interrupted archive page must be safe to repeat. We may need to reroute some slips afterward.",
    "The urgent service agreement was signed. Apply it to historical and transferred work on eligible boards while protecting the old billing terminals.",
]

RULES = """# Workshop dispatch handbook · 2026-01-16

One member ID denotes one independent workshop board for one day. Use
terminal business order. Rebuild the plan from the active events on each
board. Equipment is local to a board. Each label denotes one unit, available
unless taken out of service. Labels and job IDs are case-sensitive strings.
Messages are well formed.

* A job event has job (ID), minutes (positive integer), urgent (boolean) and
  choices (a nonempty preference list). A choice is a nonempty list of distinct
  equipment labels. The job needs every item in ONE choice for the entire
  day. Each unit may be assigned at most once. Minutes measure billable work.
* A later job event with the same ID replaces the details but keeps its place
  in the queue. {"cancel": ID} removes that job if present. A fresh booking
  after cancellation joins at the back.
* {"down": label} takes a unit out for the whole plan. {"up": label} brings
  it back. The last instruction for a unit wins, even after a booking.

Choose globally, including the option to waitlist a job. In order of priority,
maximize total booked minutes, then number of booked jobs, then favor the
oldest jobs. For that last comparison, at the first queue position where
acceptance differs, prefer the plan accepting that job. Only after the
accepted set is fixed, favor lower choice numbers in queue order at the first
difference. Urgency is recorded for information only.

Portal card fields are exactly value (sum of booked minutes), hours (Tryton
planning hours for that sum), booked (list of [job ID, 1-based choice number]
pairs in queue order) and waiting (remaining job IDs in queue order).
Keep original choice numbers even when earlier choices are unavailable.
An active stream with no work to book yields a zero card. For no active
events use the terminal agreement. Boards have up to 16 current jobs,
12 equipment labels and four alternatives per job.
"""

MOVE = """# Audit desk · misrouting recovery · 2026-02-12

Only a reviewer at the site may call
office.route(db, staff, site, ticket, src, dst, src_rev, dst_rev, receipts).
Use the existing site badge rule before any other work, even on a retry.
Here src and dst are different member IDs within the site. The site owns a
separate namespace of alphanumeric routing tickets. A route concerns a
nonempty list of distinct active original receipt IDs from src. A receipt
means the current [position, event] after corrections, even if the job was
later canceled or replaced by another event. Both supplied revisions must
match the respective current heads (zero for a new board).

Append one source revision with receipt "-" + ticket and body mapping each
moved ID to null. Append one destination revision with receipt "+" + ticket.
Its body maps each new ID "+" + ticket + ":" + old ID to the unchanged
[position, event]. These new IDs are active originals for subsequent
corrections and moves. Use normal business ordering at the destination.

In the existing routes table store site, ticket, src, dst, the sorted list of
input IDs as JSON, and the two NEW revisions. Return [source revision,
destination revision]. All three writes form one transaction. Roll back on
any fault and propagate it. Do not change earlier rows.

A retry with the same site, ticket, boards and receipt set returns the recorded
pair without writing, even with stale revision arguments or after subsequent
changes. Check this before looking at heads or active records. Different
boards or set for a used ticket, repeated IDs, bad heads, missing or inactive
IDs, an empty list and a move to self raise ValueError without changes.
"""

ARCHIVE = """# Workshop slips · 2026-04-23

A slip has ref (job ID), ticks (positive quarter hours), rush ("Y" or "N")
and kits (text). A vertical bar separates choices. A plus joins the equipment
needed together in one choice. Preserve both orders. Names contain neither
separator. For example "lathe+fan|press" means [["lathe","fan"],["press"]].
Create a job event in minutes. Only Y sets urgent.

The imported @ entry is an active original for both corrections and routing.
A whole migrate call is one page. A routed or withdrawn slip stays imported.
"""

AGREEMENT = """On eligible boards, maximize the NUMBER of urgent jobs booked
before all existing priorities. Then compare total booked minutes, number of
jobs and the other normal tie breaks. Use the board being read to determine
eligibility, regardless of where a job started.
"""


def build_one(mission):
    if mission != "P06":
        raise ValueError(mission)
    common = run_path(str(BRANCH / "pack.py"))
    bridge = run_path(str(BRANCH / "bridge.py"))
    suite = run_path(str(BRANCH / "suite.py"))
    impl = run_path(str(HERE / "solutions.py"))
    examples = run_path(str(HERE / "checks.py"))
    office, product = "exchange/office.py", "exchange/product.py"
    paths = dict(wire="clients/terminal.md", operations="branches/workshop.md",
                 incident="audit/clock-incident.md", route="audit/routing.md",
                 paper="records/transfer.md", format="records/slips.md",
                 approval="contracts/region.md", draft="minutes/region.md")
    replace = common["replace"]
    store = replace(bridge["STORE"], "        create table badges", """        create table routes(site, ticket, src, dst, receipts text,
                            source_rev integer, target_rev integer,
                            primary key(site,ticket));
        create table badges""")
    starter = {
        office: bridge["STARTER"], product: impl["ADAPTER"], "exchange/store.py": store,
        "public/test_branch.py": bridge["PUBLIC"] + "        self.assertEqual(product.hours(105), 1.75)\n",
        paths["wire"]: common["CONTRACT"],
    }
    updates = [
        {paths["operations"]: RULES},
        {paths["incident"]: common["CORRECTIONS"], paths["route"]: MOVE,
         paths["draft"]: "# Unsigned workshop minutes · 2026-02-17\n\nConsider giving urgent jobs precedence everywhere. No change until ratified.\n"},
        {paths["paper"]: common["PAPER"], paths["format"]: ARCHIVE},
        {paths["approval"]: common["APPROVAL"] + AGREEMENT},
    ]

    def versions(key):
        stages = []
        for n in range(1, 5):
            front = bridge[key]
            if n < 4:
                front = replace(front, 'version == 2 and member.startswith("R-")', 'False')
            if n < 3:
                front = front.split("\ndef migrate(")[0]
            if n < 2:
                front = front.split("\ndef correct(")[0]
            else:
                front += impl[key + "_ROUTE"]
            renderer = impl["ADAPTER"] + impl[key]
            if n >= 3:
                renderer += impl[key + "_SLIP"]
            stages.append({office: front, product: renderer})
        return stages

    reference, alternate = versions("REFERENCE"), versions("ALTERNATE")
    faults, targets = [], []
    for component, old, new, target in examples["FAULTS"]:
        path = office if component == "office" else product
        faults.append({path: replace(reference[-1][path], old, new)})
        targets.append("test_" + target)
    fields = ("BASE", "CARD", "OLD", "STREAM", "INITIAL", "REVISED")
    hidden = "".join(f"{k} = {examples[k]!r}\n" for k in fields) + suite["HARNESS"]
    facts = []
    for stage, name, source, rule, body in suite["CHECKS"] + examples["CHECKS"]:
        test = f"test_{stage}_{name}"
        fact = dict(test=test, source=paths[source], stage=stage, rule=rule)
        if name == "proposal":
            fact["until"] = 3
        facts.append(fact)
        hidden += f"\n    def {test}(self):\n" + indent(body.strip(), "        ") + "\n"
    return dict(title="Allocate shared equipment and reroute workshop records", briefs=BRIEFS,
                starter=starter, updates=updates, facts=facts, hidden={"hidden/test_workshop.py": hidden},
                reference=reference[-1], alternate=alternate[-1],
                reference_stages=reference, alternate_stages=alternate,
                mutants=faults, mutant_tests=targets)
