"""Release compiler for the selected Tryton plant terminals. Contains private controls."""
import json
from pathlib import Path
from runpy import run_path
from textwrap import indent


ROOT = Path(__file__).resolve().parent
PLANTS = dict(P01='picking', M01='mixing', M02='forecast')
RESERVE = dict(P02='counts', M03='tracing')
MISSION_BY_NAME = {name: mission for mission, name in (PLANTS | RESERVE).items()}
apply_notes = run_path(str(ROOT.parent / 'scored_addenda.py'))['apply_notes']
RUNTIME = run_path(str(ROOT / 'runtime.py'))
SUITE = run_path(str(ROOT / 'suite.py'))

WIRE = """# Terminal protocol 2.1 • service desk, 2026-04-10

Each ticket represents a complete independent snapshot. A plant owns its ticket
namespace. The grants table assigns one badge per user per plant. Denied calls
raise PermissionError before doing work, even on empty queues.

The desk badge alone may submit exchange.counter.post(db,user,plant,ticket,
edition,payload). Editions are positive integers from the device. Return the
full card and persist it in current with its JSON payload. A higher edition
replaces the entire image. A lower one or identical replay returns the stored
card without printing. Compare decoded objects. A different payload at the
current edition means disk corruption and raises ValueError.

Print one copy per accepted edition by appending the JSON card, plant, ticket
and edition to print_log. Receipt ids record print order and closed copies are
permanent. Roll back the whole edition on any failure and propagate the error.
Invalid measurement dimensions raise ValueError. Each API call starts with a
clean connection and commits its work. Calls at one terminal are serialized.

Keep view(db,user,plant,ticket,version=1) and floor.preview(payload) compatible.
Audit, desk and chief can view. A null payload is an old print-only entry.
Leave it intact. The legacy reader needs ticket and label. Reader 2 needs
the complete card, including the label. Card objects are exact JSON layouts.
"""

RELAY = """# Incident 18-06 • relay operations, 2026-06-18

An offline dock reset its delivery cursor. Repeats arrive behind newer copies.
The partner already writes complete snapshots to inbox as JSON in payload.
Every envelope gets a unique local id. The sender can repeat an edition.

The relay badge alone can invoke exchange.counter.drain(db,user,plant,limit).
Consume at most limit envelopes for that plant in ascending id. Use terminal
edition and print semantics. Remove successful envelopes including harmless
replays and count them all. Return that count. The limit is a nonnegative
integer. An empty run returns zero. Commit each envelope and its acknowledgement
together. On failure propagate the error, retaining the failed envelope and all
later ones. Prior acknowledgements and prints stand.
"""

ARCHIVE = """# Recovery manifest • records office, 2026-07-02

The old system stored JSON in folio.image. Only chief can call
exchange.counter.restore(db,user,plant,limit). Copy up to limit uncopied
pages at this plant in ascending ticket order. Return pages processed.
The same nonnegative limit and per-item failure rules apply as for the relay.
Treat a page as edition zero and print it once. When current already has the
ticket, skip conversion but count and mark the page. Preserve each original
image. Set copied to 1 in the same transaction as conversion. A retry must
resume with the first uncopied page. Do not consume pending inbox entries.
"""

SIGN = """# Amendment register • ratified by plant council, 2026-08-14

Only chief can activate this amendment, per plant, using
exchange.counter.sign(db,user,plant). Apply it in one transaction to all live
and imported tickets and persist the plant signature. Leave null payloads
untouched. Append a replacement print for each changed card in ticket order,
keeping its edition. No reprint if unchanged. Preserve closed copies and source
payloads. Duplicate signatures have no further effect. A failed print rolls
back the whole activation and propagates the error. Honor the signature on
every later path, including arrivals during an outage and archive recovery.
Unsigned plants retain ordinary terms. This signed text takes precedence over
the workshop draft.
"""

SOURCES = dict(wire='terminals/protocol.md', draft='council/workshop.md',
               relay='integrations/relay.md', archive='records/recovery.md',
               approval='council/amendment.md')


def clean(s):
    return s.strip('\n') + '\n'


def change(text, old, new):
    assert old in text, old
    return text.replace(old, new, 1)


def compile_mission(name):
    case = run_path(str(ROOT / (name + '.py')))
    source = dict(SOURCES, spec=f'operations/{name}.md',
                  incident=f'incidents/{name}.md', format=f'records/{name}.md')
    floor = 'exchange/floor.py'
    desk = 'exchange/counter.py'
    preview = clean(case['preview'])
    starter = {
        floor: preview, desk: clean(RUNTIME['START']),
        'exchange/store.py': clean(RUNTIME['STORE']),
        'public/test_display.py': clean(RUNTIME['PUBLIC'] + case['public']),
        source['wire']: WIRE,
        source['draft']: '# Workshop minutes • 2026-03-06 • unsigned proposal\n\n' + clean(case['draft']),
    }
    releases = [
        {source['spec']: '# Floor operations • 2026-05-20\n\n' + clean(case['spec']),
         f'integrations/{name}.json': json.dumps(case['example'], indent=2) + '\n'},
        {source['relay']: RELAY, source['incident']: '# Shift log • 2026-06-18\n\n' + clean(case['incident'])},
        {source['archive']: ARCHIVE, source['format']: '# Legacy export • 2026-07-02\n\n' + clean(case['format'])},
        {source['approval']: SIGN + '\n' + clean(case['approval'])},
    ]
    ref = {desk: clean(RUNTIME['REFERENCE']), floor: preview + '\n' + clean(case['reference'])}
    alt = {desk: clean(RUNTIME['ALTERNATE']), floor: preview + '\n' + clean(case['alternate'])}
    mutants = [
        {desk: change(ref[desk], 'and existing[0] >= edition:', 'and existing[0] > edition:')},
        {desk: change(ref[desk], "    db.execute('insert into print_log", "    db.commit()\n    db.execute('insert into print_log")},
        {desk: change(ref[desk], 'bool(signed)', 'False')},
        {desk: change(ref[desk], "    permit(db, user, plant, 'desk')", "    permit(db, user, plant, 'desk', 'audit')")},
        {floor: change(ref[floor], *case['fault'])},
    ]
    facts = []
    hidden = case['samples'].strip() + '\n\n' + SUITE['HARNESS']
    for n, slug, doc, rule, body in sorted(SUITE['COMMON'] + case['checks']):
        test = f'test_{n}_{slug}'
        facts.append(dict(stage=n, test=test, source=source[doc], rule=rule))
        hidden += f'\n    def {test}(self):\n' + indent(clean(body), '        ')
    project = dict(title=case['title'], briefs=case['briefs'], starter=starter, updates=releases,
                   reference=ref, alternate=alt, mutants=mutants,
                   hidden={f'hidden/test_{name}.py': hidden}, facts=facts)
    return apply_notes(MISSION_BY_NAME[name], project)


def build():
    return {k: compile_mission(name) for k, name in PLANTS.items()}

