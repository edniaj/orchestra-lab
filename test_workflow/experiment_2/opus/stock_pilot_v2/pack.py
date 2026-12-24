"""Private pilot fixture for the shared cable shop. Loading does not run controls."""
from pathlib import Path
from runpy import run_path
from textwrap import indent

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / 'stock'
RUNTIME = run_path(str(BASE / 'runtime.py'))
HARNESS = run_path(str(BASE / 'suite.py'))['HARNESS']
STORE = RUNTIME['STORE'].replace('    """)', '''
        create table reels(plant, reel, grade, amount, unit, trim integer,
                           kind, state, stamp integer, primary key(plant,reel));
        create table allocations(plant, ticket, part, reel, mm integer,
                                 primary key(plant,ticket,part));
    """)''')

PREVIEW = '''
from exchange.erp import quantity


def preview(payload):
    return dict(label=sum(int(quantity(n, u, 'mm')) for _, n, u in payload['pieces']))
'''

PUBLIC = RUNTIME['PUBLIC'] + '''
    def test_order_label(self):
        from exchange.floor import preview
        self.assertEqual(preview({'pieces': [['P',1,'m'],['Q',2,'cm']]}), {'label': 1020})

    def test_no_stock(self):
        self.assertEqual(list(self.db.execute('select * from allocations')), [])
        self.assertEqual(list(self.db.execute('select * from reels')), [])
'''

BRIEFS = [
    'Fix the cable desk. North got two promises against the same drum, and small rush jobs are blocking full orders.',
    'Restore the dock feed and give supervisors a way to seal a bundle before cutting. Handle the quarantine incident.',
    'Recover the paper work orders without moving anything the night shift already cut.',
    'Roll out the signed remnant deal. Reissue our existing schedules where it helps.',
]

WIRE = """# Integrator bulletin, 2026-01-07 · cable line

The station uses exchange.store.connect() and exchange.counter. Each call
begins on a clean connection. Calls are serialized. grants gives each user
one role per plant. Check the role before reading or writing. Access outside
that assignment raises PermissionError. Keep view(db,user,plant,ticket,
version=1) and floor.preview(payload) compatible. Reader 1 gets ticket and
label, reader 2 gets the full card. Printed tickets with null payload are
retired identifiers. They remain readable and never participate in scheduling.

Only desk may call post(db,user,plant,ticket,edition,payload). Live editions
are positive integers. Return the full resulting card. Identity is plant and
ticket. A newer edition replaces the whole request and must print even if
its content is unchanged. An older edition or a replay at the current
edition with identical decoded JSON just returns the current card without
side effects.
Different content at the current edition raises ValueError. Ticket IDs are
case-sensitive strings and never begin with @.

Write JSON payload and card to current, and reflect the complete cut schedule
in allocations. There must be one row per planned cut with its net mm. No row
for missing or cancelled work. Append to print_log on every accepted new
edition and whenever the card for another ticket changes, once per affected
ticket in ascending ticket order. Never rewrite older printouts. Use the
ticket's own edition, retaining it on a replan. All changes induced by a call
must commit together. On error roll back the operation and propagate the
original exception. This includes a jam while printing any affected card.
"""

DRAFT = """# Supplier meeting, 2026-01-13 · no approval

A dealer offered to buy every unused tail. Sales requested that we treat
all returns like virgin drums. Purchasing has deferred that request.
The plant's current ban on allocating returned cable remains in force.
"""

CUTS = """# Shop worksheet, 2026-02-09 · dispatch foreman

Each plant now shares one cutting bench across open tickets. After a change,
replan that plant's entire bench. The catalog is loaded in reels before
orders start. A reel has a plant-local code, grade, gross amount and unit,
trim in mm, kind (virgin or return), state (clear or hold) and scanner stamp.
Usable length is gross converted to mm less trim. Use the Tryton product
unit conversion exposed by exchange.erp.quantity. Give each piece one reel
of the requested grade. Only clear virgin reels are available. No splicing.
Each piece consumes its net length plus 2 mm of saw loss, even the final one.
There is no charge for idle reels. Quantities must resolve to a positive
integer number of mm. Fractional mm and wrong dimensions raise ValueError.

A payload has grade, service (repair or build), priority (integer, lower
first), and pieces, an ordered list [part, amount, unit] with distinct part
codes. An empty list is a cancellation. Codes are case-sensitive strings.
Keep the entire ticket together for acceptance. Pieces may use different
reels. Never reserve part of a waiting order. Bench capacity is four reels
and seven pieces of movable demand across all tickets.

Card format is exactly {label, state, cuts}. For filled work, state is
ready, label is total net mm and cuts lists [part,reel,net_mm] in customer
order. Unfilled work
has state waiting. Cancelled work has state void. Both have label 0 and
an empty cuts list. Keep their edition history like any other ticket.
"""

RANK = """# Dispatch tie ruling, 2026-02-10 · service manager

Resolve contention in this order. Compare tickets by priority and then
ticket code, ascending. At the first ticket where two plans differ in
acceptance, choose the one that fills that ticket. A waiting job never
blocks trying later ones. Reassign earlier cuts if doing so can also fill
a later order. These decisions outweigh cable economy.

Among plans accepting the same tickets prefer fewer distinct reels used,
then smaller summed usable length of the distinct reels used, then the
lexicographically smallest sequence of reel codes. Read that sequence in
priority order and within each ticket in original piece order. Count each
shared reel once for the reel count and length sum. In the final sequence
repeat its code once per assigned piece, including consecutive repeats.
String ordering throughout is native Python ordering.
"""

SEAL = """# Quarantine 53, 2026-03-16 · production control

Only chief can call exchange.counter.seal(db,user,plant,ticket). Change a
ready card to sealed, returning None. Freeze the exact reel assignment and
lengths permanently. Repeating seal on a sealed ticket is harmless. Other
states, missing tickets and requests to replace a sealed ticket at a newer
edition raise ValueError. Keep older edition and exact replay behavior.

A seal reprints the changed card and leaves the edition intact. Fixed cuts
keep consuming reel capacity and saw loss through holds and policy changes.
Count their reels in both the distinct count and summed usable length.
Compare the final reel-code sequence for movable cuts only, since every
sealed assignment is already fixed. A hold prevents new cuts on that
reel. Movable reservations must be reconsidered after any supply change.
"""

RELAY = """# Receiving station recovery, 2026-03-17 · dock integrator

Partner messages already arrive in inbox. Each payload is JSON. For ticket
keys without a prefix use normal full-replacement post semantics internally.
An @ prefix names a reel, e.g. @R7 addresses reel R7. The envelope edition
is its scanner stamp and payload is {"state":"hold"} or {"state":"clear"}.
Apply higher stamps in reels, even if state is unchanged. Ignore older
messages. Same-stamp conflicting state raises ValueError. Identical replays
are safe. No ticket or receipt is created for the device itself. Apply the
normal printing rule for all changed orders.

Only the relay badge may call exchange.counter.drain(db,user,plant,limit).
Consume up to limit envelopes at this plant in ascending id. The limit is a
nonnegative integer. Return count consumed, including harmless replays.
Commit each change, its printouts and deletion of its inbox row together.
A failure propagates and stops the run with that row and the suffix still
pending. Earlier successful rows remain committed.
"""

FOLIO = """# Batch 198, 2026-04-01 · records office

Only chief may run exchange.counter.restore(db,user,plant,limit). Process
at most limit uncopied pages at this plant in ascending ticket order,
returning pages processed. Use the same nonnegative limits and individual
commit and failure boundaries as receiving. Mark copied=1 and preserve
folio.image in place. If the ticket already exists, count and mark the
page without decoding or overwriting. Leave pending inbox messages alone.

Each image is JSON. Header key head holds [grade,rank,department]. Map rank
to priority, department R to repair and B to build. Array lines holds
[part,length_in_cm] in cutting order. Convert to the usual pieces with
unit cm. Map fixed from part to reel. An empty map is open demand. A
nonempty map must cover exactly the parts and creates a sealed order on
those reels, even on held or returned stock. Reject missing, extra, unknown,
wrong-grade or over-capacity assignments with ValueError. Capacity must
include prior fixed cuts and saw loss. Movable work yields to historical
cuts. Import at edition zero. Each new ticket and any other changes print
under the normal per-operation rule in the same transaction as copied.
"""

AMEND = """# Signed purchasing addendum, 2026-05-12

Only chief may call exchange.counter.sign(db,user,plant) to activate the
following rule for a single plant. Return None. Record the plant once in
signatures. Replan both imported and current work in that transaction,
append only changed cards in ticket order and keep their editions. Retain
the rule for later orders, relay activity and imports. Retry is harmless.
A failure rolls back the signature and the entire replan.

For repair work only, clear returned reels are now eligible alongside
ordinary stock. If a returned reel gains any movable cuts, the FINAL
remainder after all cuts including saw losses must be zero or at least
20 mm. Assess the complete plant plan, since a second customer can use up
an otherwise forbidden tail. Fixed cuts alone are always grandfathered.
The ordinary preference order still applies. Build work, holds, the
two-mm loss and all sealed assignments are unaffected by this agreement.
"""

SOURCES = dict(wire='terminals/protocol.md', draft='purchasing/proposal.md',
               cuts='operations/worksheet.md', rank='dispatch/tie-ruling.md',
               seal='incidents/quarantine.md', relay='integrations/scanner.md',
               folio='records/work-orders.md', sign='purchasing/contract.md')


def build_one(mission):
    if mission != 'P02':
        raise ValueError(mission)
    engine = run_path(str(HERE / 'solutions.py'))
    suite = run_path(str(HERE / 'checks.py'))
    starter = {
        'exchange/store.py': STORE.strip() + '\n',
        'exchange/counter.py': RUNTIME['START'].strip() + '\n',
        'exchange/floor.py': PREVIEW.strip() + '\n',
        'public/test_display.py': PUBLIC.strip() + '\n',
        SOURCES['wire']: WIRE, SOURCES['draft']: DRAFT,
    }
    updates = [
        {SOURCES['cuts']: CUTS, SOURCES['rank']: RANK, 'dispatch/order.json':
         '{"priority":2,"service":"build","grade":"TC","pieces":[["red",4,"cm"],["blue",24,"mm"]]}\n'},
        {SOURCES['seal']: SEAL, SOURCES['relay']: RELAY},
        {SOURCES['folio']: FOLIO, 'records/example.json':
         '{"head":["TC",2,"B"],"lines":[["red",4],["blue",2]],"fixed":{"red":"a","blue":"b"}}\n'},
        {SOURCES['sign']: AMEND},
    ]
    facts = []
    hidden = HARNESS.strip() + '\n' + suite['HELPERS']
    for stage, name, key, rule, body in suite['TESTS']:
        test = f'test_{stage}_{name}'
        facts.append(dict(stage=stage, test=test, source=SOURCES[key], rule=rule))
        hidden += f'\n    def {test}(self):\n' + indent(body.strip(), '        ') + '\n'
    ref, alt = engine['solutions'](RUNTIME['READER'], PREVIEW)
    mutants = []
    targets = []
    for path, before, after, test in engine['FAULTS']:
        file = 'exchange/' + path + '.py'
        assert ref[file].count(before) == 1, before
        mutants.append({file: ref[file].replace(before, after)})
        targets.append(test)
    return dict(title='Cutting bench promises, sealed reservations and recovered reels',
                briefs=BRIEFS, starter=starter, updates=updates, reference=ref, alternate=alt,
                mutants=mutants, mutant_tests=targets, facts=facts, hidden={'hidden/test_bench.py': hidden})

