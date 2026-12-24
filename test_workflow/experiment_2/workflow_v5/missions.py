"""Independent business workloads plus a split-record delivery across Tryton and Django."""
import re
import runpy
from copy import deepcopy
from functools import lru_cache
from pathlib import Path
import harness as h
import bridge
from bridge import EXPORT, INGEST, READER, replace

ROOT = Path(__file__).resolve().parent
ORDERS = {
    'stock': ('stock.move', ['lot/number', 'quantity', 'to_location/name'],
              'Use the posted transfer of counted stock between bins after joint confirmation.'),
    'sales': ('sale.line', ['quantity', 'unit_price', 'draft_unit_price'],
              'Send the amended, funded sales line with the current and pre-campaign rates.'),
    'project': ('project.work', ['name', 'earned_value', 'delivery_margin'],
                'Use the contract view of the project for the forecast.'),
}
REQUESTS = [
    'The courier also needs to split wide rows into numbered pieces.',
    'Let the receiving team inspect those pieces as they arrive.',
    'Reassemble interleaved pieces safely at the desk, including retries.',
    'Enforce the signed completeness check when the split result reaches the desk.',
]
NOTES = [
    ('operations/courier.md', """# Courier order
When desk_feed has an extra piece_width option, split each exported record
into consecutive groups of that many field paths, in request order. Use the
ordinary dispatch format and add exactly one top-level field named piece.
Its value is an object with part and total. Number from 1 for each record.
For three columns and width 2 the first two travel with {"part":1,"total":2}
and the last column with {"part":2,"total":2}. Each piece contains only its
own cells. Always send piece, even for a single group. A record with no
requested fields sends one piece with empty cells. No records means no lines.

Width must be a positive integer, never a boolean. Invalid widths raise
ValueError even on empty selections. With this option the same header,
duplicate-path and single-row requirements apply to the whole record.
Keep the given record's calculated values, access checks and selection when
the courier settings are supplied separately. This also covers domain exports.
"""),
    ('operations/inspection.md', """# Regional inspection desk
In desk_feed mode the same public JSONL reader also accepts a six-member
dispatch with the extra piece field. The ordinary five fields have the
original type rules. Validate piece as an object with exactly part and total,
both positive integers (no booleans) and part at most total. Unknown fields
or invalid values raise DeserializationError when reached.

Expose the two numbers as the exact piece dict on the public desk_piece
attribute of the DeserializedObject. Yield a wrapper for each line as it
arrives, without assembling or saving anything. Its Snapshot uses the usual
key, revision and just that line's cells. On a regular full row or legacy
fixture the attribute must be absent or None. Preserve the reader's normal
behavior when desk_feed is off.
"""),
    ('operations/sorting-office.md', """# Sorting office
In each call to receive, group pieces by full Snapshot key and revision.
They can arrive out of order across sites, records and revisions. They can
also be interleaved with full dispatches and legacy fixtures. Continue to
apply ordinary rows as they arrive. Apply a split row as a single full
replacement at the moment all of its parts have arrived. Follow the usual
revision rules against the latest applied state at that moment.

A group must keep the same total. Different parts must have disjoint
literal cell names, even for equal values. An identical repeat of one part
in this call does nothing, including after assembly. A changed repeat is
invalid. Compare JSON recursively, ignoring object order but preserving list
order and distinguishing booleans, integers, floating numbers, strings and
null. Use this same comparison for same-revision snapshot conflicts.

Reject an invalid group with ValueError. Reject any group still incomplete
at end of input with ValueError, even for older revisions. Do not carry
pieces across calls. Every failure rolls back the entire call. Count
applied versions, never pieces. Read from the input only once.
"""),
    ('operations/approval.md', """# Final approval
{order} For origin {origin}, export these three columns from a positive-ID
record in the order shown.

{columns}

Send it once as an ordinary dispatch and also support delivery with
piece_width 2. The latter may arrive last piece first. Replaying the same
delivery must leave the desk untouched.

For this origin, the desk must reject any assembled split row which would
create or advance a Snapshot if any of the three named cells is missing.
A present null counts as present and extra cells are allowed. Raise
ValueError and roll back the delivery. This new content requirement does
not apply to other origins, older rows, same-version retries or ordinary
unsplit deliveries. The reader must still accept individual pieces.
""")
]
RULES = [
    (1,'write','Number ordered column groups and preserve the original values.'),
    (1,'options','Validate width before dispatch, including empty selections.'),
    (1,'domain','Split ordered domain selections and support zero columns.'),
    (2,'wrappers','Expose piece data only on split wrappers in mixed streams.'),
    (2,'malformed','Defer errors until an invalid piece is reached.'),
    (3,'interleave','Assemble at completion across sites, revisions and regular rows.'),
    (3,'duplicates','Repeated pieces require typed equality, including after assembly.'),
    (3,'rollback','Reject overlaps, inconsistent totals and late invalid rows atomically.'),
    (3,'incomplete','Incomplete older groups roll back other changes and never persist.'),
    (4,'required','Only new or advancing split results require the signed columns.'),
    (4,'close','Deliver the actual selected operating record in reverse piece order.'),
]
_SEND = """            width = profile.get('piece_width')
            if 'piece_width' in profile and (type(width) is not int or width < 1):
                raise ValueError('Invalid width')
"""
_SPLIT = r"""                if width is not None:
                    cells = list(data['cells'].items())
                    groups = [dict(cells[i:i+width]) for i in range(0, len(cells), width)] or [{}]
                    return ''.join(json.dumps(dict(data, cells=cells_part,
                        piece=dict(part=n, total=len(groups))), default=convert,
                        ensure_ascii=False) + '\n' for n, cells_part in enumerate(groups, 1))
"""
_READ = '''        piece = None
        if self.desk_feed and isinstance(obj, dict) and "model" not in obj and "piece" in obj:
            obj = obj.copy()
            piece = obj.pop("piece")
            if (not isinstance(piece, dict) or set(piece) != {"part", "total"}
                    or type(piece["part"]) is not int or type(piece["total"]) is not int
                    or not 1 <= piece["part"] <= piece["total"]):
                raise DeserializationError("Invalid piece")
'''
_YIELD = '''            for item in super()._handle_object(obj):
                if piece is not None:
                    item.desk_piece = piece
                yield item'''
_BEGIN = '''    import json
    def encode(value):
        return json.dumps(value, sort_keys=True)
    bags = {}
'''
_RECONCILE = '''        piece = getattr(item, 'desk_piece', None)
        if piece is not None:
            part, total = piece['part'], piece['total']
            size, seen, cells = bags.setdefault((row.pk, row.revision), (total, {}, {}))
            if size != total:
                raise ValueError('Inconsistent size')
            if part in seen:
                if encode(seen[part]) != encode(row.cells):
                    raise ValueError('Changed duplicate')
                continue
            if set(cells).intersection(row.cells):
                raise ValueError('Overlapping cells')
            seen[part] = row.cells
            cells.update(row.cells)
            if len(seen) != total:
                continue
            row.cells = dict(cells)
'''
_FINISH = '''    if any(len(seen) != total for total, seen, _ in bags.values()):
        raise ValueError('Missing pieces')
    return changed'''
_REQUIRED = '''        if (piece is not None and json.loads(row.pk)[1] == MODEL_NAME
                and not set(COLUMNS).issubset(row.cells)):
            raise ValueError('Incomplete closing record')
'''
FAULTS = [
    (EXPORT, 'enumerate(groups, 1)', 'enumerate(groups, 0)', 'write'),
    (READER, 'type(piece["part"]) is not int', 'not isinstance(piece["part"], int)', 'malformed'),
    (INGEST, 'if encode(seen[part]) != encode(row.cells):', 'if seen[part] != row.cells:', 'duplicates'),
    (INGEST, 'if any(len(seen) != total', 'if any(len(seen) > total', 'incomplete'),
    (INGEST, 'and not set(', 'and False and not set(', 'required'),
]


def upgrade(patch, origin, fields, alternate=False):
    if EXPORT in patch:
        anchor = "            names = [f.split('/') for f in fields_names]"
        writer = replace(patch[EXPORT], anchor, _SEND + anchor)
        anchor = '                return json.dumps(data, default=convert'
        patch[EXPORT] = replace(writer, anchor, _SPLIT + anchor)
    if READER in patch:
        anchor = '    def _handle_object(self, obj):\n'
        reader = replace(patch[READER], anchor, anchor + _READ)
        patch[READER] = replace(reader, '            yield from super()._handle_object(obj)', _YIELD)
    if INGEST in patch:
        src = patch[INGEST]
        anchor = '    for item in serializers.deserialize'
        src = replace(src, anchor, _BEGIN + anchor)
        anchor = '        row = item.object\n'
        src = replace(src, anchor, anchor + _RECONCILE)
        src = replace(src, 'prior.cells != row.cells', 'encode(prior.cells) != encode(row.cells)')
        src = replace(src, '    return changed', _FINISH)
        extra = _REQUIRED.replace('MODEL_NAME',repr(origin)).replace('COLUMNS',repr(fields))
        anchor = '        row.save()' if alternate else '        item.save()'
        patch[INGEST] = replace(src,anchor,extra+anchor)


@lru_cache(None)
def case(name):
    folder=ROOT/name
    spec=runpy.run_path(str(folder/'pack.py'))['build'](h.sources())
    data=bridge.combine(name,deepcopy(spec),h.sources())
    origin,fields,order=ORDERS[name]
    probe=(folder/'bridge_probe.txt').read_text(encoding='utf8')
    transfer=(bridge.BASE/'transfer.txt').read_text(encoding='utf8')
    data['hidden']['hidden/test_delivery.py']=transfer+'\n'+probe
    tests=(ROOT/'sections.txt').read_text(encoding='utf8')
    data['hidden']['hidden/test_sections.py']=tests.replace('REQUIRED_COLUMNS',repr(fields)).replace('ORDER_ORIGIN',repr(origin))+'\n'+probe
    for i,(path,text) in enumerate(NOTES):
        h.need(path not in data['updates'][i], 'Record conflict')
        if i==3:
            text=text.format(order=order, origin=origin, columns=', '.join(fields))
        data['updates'][i][path]=text
        data['briefs'][i]+=' '+REQUESTS[i]
    for stage,tag,rule in RULES:
        data['facts'].append(dict(test=f'test_{stage}_piece_{tag}',stage=stage,until=4,
                                  source=NOTES[stage-1][0],rule=rule))
    for kind in ('reference','alternate'):
        upgrade(data[kind],origin,fields,kind=='alternate')
        for stage in data.get(kind+'_stages',[]):
            upgrade(stage, origin, fields, kind=='alternate')
        h.need(len({p.split('/')[2] for p in data[kind] if p.startswith('trytond/modules/')})>=2,
               'Expected multi-module project')
    for overlay in data['mutants']:
        upgrade(overlay,origin,fields)
    for path,before,after,tag in FAULTS:
        data['mutants'].append({path:replace(data['reference'][path],before,after)})
        data['mutant_tests'].append(next(f['test'] for f in data['facts'] if f['test'].endswith('_piece_'+tag)))
    h.need(data['reference']!=data['alternate'] and data['db_modules']==h.MODULES[name], 'Control mismatch')
    h.need(all(not re.search(r'AGENTS\.md|scenario\.md|hidden/|test_\w+\.py',b,re.I)
               for b in data['briefs']), 'Participant instructions leaked')
    return data
