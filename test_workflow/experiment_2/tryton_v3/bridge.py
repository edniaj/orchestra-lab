"""Release records, integration contract, and paired control changes."""
from pathlib import Path

BASE = Path(__file__).resolve().parent
EXPORT = 'trytond/model/modelstorage.py'
READER = 'django/core/serializers/jsonl.py'
INGEST = 'handoff/intake.py'

MODEL = '''from django.db import models

class Snapshot(models.Model):
    key = models.TextField(primary_key=True)
    revision = models.PositiveIntegerField()
    cells = models.JSONField()
'''

START = '''"""Existing nightly Django fixture reader. One writer per desk."""
from django.core import serializers
from django.db import transaction
from .models import Snapshot


@transaction.atomic
def receive(stream):
    changed = 0
    for item in serializers.deserialize("jsonl", stream):
        item.save()
        changed += 1
    return changed
'''

CONTRACT = [
('operations/outbound.md', '''# Reporting agreement · outbound
Our regional Django desk must receive the operational rows as a newline
delimited JSON text feed. Every existing Tryton export_data caller including
the domain-based export can opt in via transaction context desk_feed set to
a dict with site (nonempty string) and revision (positive integer).
An absent or None option keeps the spreadsheet result exactly as today.

With the option, the return value is a string. For each record in order
emit a single JSON object on its own line followed by LF. No records means
an empty string. A sample dispatch is

{"site":"east","origin":"stock.move","number":72,"revision":4,"cells":{"quantity":1.5,"lot/number":"L4"}}

origin is the actual Tryton model name. number is its integer record id.
cells maps the exact requested field paths to ordinary exported scalars.
Keep the same access checks, relation paths and empty values as normal.
Serialize Decimal as its exact string including trailing zeros, date and
datetime as ISO strings. Native numbers and booleans keep their JSON types.
Headers, duplicate paths, or a record expanding to several rows must raise
ValueError in this mode. Production callers send well formed context.
'''),
('operations/inbound.md', '''# Regional desk · streaming imports
Django's public serializers.deserialize("jsonl", stream, desk_feed=True)
must accept both dispatch rows and ordinary Django JSONL fixtures in one
stream. Existing calls without the flag are unchanged. Accept text, UTF-8
bytes and iterators of lines. Skip blanks. Keep one-pass behavior and
yield normal DeserializedObject instances in order, one at a time.

Dispatch rows map to handoff.Snapshot. The primary key is compact JSON
for [site,origin,number] with non-ASCII characters unescaped and no spaces.
Copy revision and cells unchanged. A dispatch has exactly the five keys
in the outbound agreement. It requires nonempty string site and origin, a
positive integer number and revision (booleans are invalid), and cells as
an object. Reject malformed dispatches with Django DeserializationError
when reached. Ordinary fixtures use the existing Django conversion rules.
'''),
('operations/receiver.md', '''# Reconciliation desk · replay agreement
Our existing handoff.intake.receive(stream) gets mixed streams of desk
dispatches and legacy Snapshot fixtures. Preserve the one-writer agreement.
The function returns the number of applied changes, including distinct
newer versions of one key within a delivery. Older rows and identical
same-version replays do nothing. Disagreement in cells for a matching
current key and revision is a ValueError. Object key order is immaterial.
Check against the latest applied revision in stream order. A failure,
including a malformed late row, cancels the entire call. Other sites with
the same origin and number are independent. Keep stored JSON value types.
'''),
('operations/desk-close.md', '''# Month end · signed cross-system acceptance
The regional desk now consumes the actual final operational result of
this release through the agreed feed. The sender can retry a whole batch.
Reconcile with the same rules as ordinary deliveries, including any earlier
version saved before a correction. No manual translation, record re-entry
or separate projection calculations at the receiving end.
''')]

EXPORT_BODY = '''        import datetime
        import decimal
        import json
        profile = Transaction().context.get('desk_feed')
        if profile is not None:
            if header or len(set(fields_names)) != len(fields_names):
                raise ValueError('Ambiguous desk columns')
            names = [f.split('/') for f in fields_names]
            def convert(value):
                if isinstance(value, decimal.Decimal):
                    return str(value)
                if isinstance(value, (datetime.date, datetime.datetime)):
                    return value.isoformat()
                raise TypeError(type(value))
            def line(record):
                rows = cls.__export_row(record, names)
                if len(rows) != 1:
                    raise ValueError('Ambiguous desk row')
                data = dict(site=profile['site'], origin=cls.__name__, number=record.id,
                    revision=profile['revision'], cells=dict(zip(fields_names, rows[0])))
                return json.dumps(data, default=convert, ensure_ascii=False) + '\\n'
            return ''.join(line(r) for r in records)
'''

READ_BODY = '''        if self.desk_feed and (not isinstance(obj, dict) or "model" not in obj):
            if (not isinstance(obj, dict)
                or set(obj) != {"site","origin","number","revision","cells"}
                or not all(type(obj[k]) is int and obj[k]>0 for k in ("number","revision"))
                or not all(isinstance(obj[k],str) and obj[k] for k in ("site","origin"))
                or not isinstance(obj["cells"],dict)):
                raise DeserializationError("Invalid dispatch")
            key = json.dumps([obj["site"],obj["origin"],obj["number"]],
                             ensure_ascii=False, separators=(",",":"))
            obj = {"model":"handoff.snapshot","pk":key,
                   "fields":{"revision":obj["revision"],"cells":obj["cells"]}}
'''

APPLY = '''    for item in serializers.deserialize("jsonl", stream, desk_feed=True):
        row = item.object
        prior = Snapshot.objects.filter(pk=row.pk).first()
        if prior is not None and row.revision <= prior.revision:
            if prior.revision == row.revision and prior.cells != row.cells:
                raise ValueError('Contradictory revision')
            continue
        item.save()
        changed += 1
    return changed
'''


def replace(src, before, after):
    if src.count(before) != 1:
        raise ValueError(before)
    return src.replace(before,after)


def solution(sources, alternate):
    emit = EXPORT_BODY
    apply = APPLY
    read = READ_BODY
    if alternate:
        emit = emit.replace("return ''.join(line(r) for r in records)",
                            "from io import StringIO\n            out = StringIO()\n            for r in records:\n                out.write(line(r))\n            return out.getvalue()")
        apply = apply.replace('prior = Snapshot.objects.filter(pk=row.pk).first()',
            'try:\n            prior = Snapshot.objects.get(pk=row.pk)\n        except Snapshot.DoesNotExist:\n            prior = None').replace('item.save()', 'row.save()')
        read = read.replace('obj = {"model":"handoff.snapshot","pk":key,\n                   "fields":{"revision":obj["revision"],"cells":obj["cells"]}}',
            'obj = dict(model="handoff.snapshot", pk=key, fields={k:obj[k] for k in ("revision","cells")})')
    header = '    def export_data(cls, records, fields_names, header=False):\n'
    writer = replace(sources[EXPORT],header,header+emit)
    parser = replace(sources[READER].replace('\r\n','\n'),'        if isinstance(stream_or_string, bytes):',
                     '        self.desk_feed = options.pop("desk_feed", False)\n        if isinstance(stream_or_string, bytes):')
    parser = replace(parser, '    def _handle_object(self, obj):\n','    def _handle_object(self, obj):\n'+read)
    intake = START.partition('    for item in serializers')[0]+apply
    return {EXPORT:writer, READER:parser, INGEST:intake}


RULES = [
    (1,'outgoing','Ordinary export, path identity and per-record dispatch boundaries.'),
    (1,'domain','Domain export honors filters, order and empty results.'),
    (2,'mixed','A legacy fixture and two UTF-8 dispatches pass the same reader.'),
    (2,'deferred','Malformed later records fail only when reached.'),
    (3,'revisions','Older versions and exact repeats leave the latest row unchanged.'),
    (3,'atomic','Same-version conflicts and malformed tails roll back earlier writes.'),
    (4,'delivery','The actual operating result crosses both framework boundaries and can be replayed.'),
]


def combine(name,case,sources):
    case['starter'].update({'handoff/models.py':MODEL,'handoff/intake.py':START,'handoff/__init__.py':'',
                            'public/test_legacy.py':(BASE/'legacy.txt').read_text(encoding='utf8')})
    notes = ['Also send the operational rows to the regional desk in its new outbound format.',
             'The receiving team needs the streaming import as well, with its old fixtures still usable.',
             'Wire that import into the desk and handle retries and partial deliveries.',
             'Close the release by reconciling the resulting records across both systems.']
    case['briefs']=list(case['briefs'])
    for i, (path, text) in enumerate(CONTRACT):
        case['updates'][i][path]=text
        case['briefs'][i]+=' '+notes[i]
    probe=(BASE/name/'bridge_probe.txt').read_text(encoding='utf8')
    case['hidden']['hidden/test_delivery.py']=(BASE/'transfer.txt').read_text(encoding='utf8')+'\n'+probe
    for stage,label,rule in RULES:
        case['facts'].append(dict(test=f'test_{stage}_desk_{label}',stage=stage,source=CONTRACT[stage-1][0],rule=rule,until=4))
    for key in ('reference','alternate'):
        patch=solution(sources,key=='alternate')
        case[key].update(patch)
        for version in case.get(key+'_stages',[]):
            version.update(patch)
    changes = [(EXPORT,"origin=cls.__name__","origin='wrong.model'",'test_1_desk_outgoing'),
               (READER,'or set(obj) !=','or False and set(obj) !=','test_2_desk_deferred'),
               (INGEST,'row.revision <= prior.revision','row.revision == prior.revision','test_3_desk_revisions'),
               (INGEST,'@transaction.atomic','', 'test_3_desk_atomic')]
    for filename,old,new,target in changes:
        case['mutants'].append({filename: replace(case['reference'][filename],old,new)})
        case['mutant_tests'].append(target)
    return case
