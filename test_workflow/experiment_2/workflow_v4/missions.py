"""Build independent four-release missions from the frozen V3 applications."""
from copy import deepcopy
from functools import lru_cache
from pathlib import Path

import harness as h
import plan
from bridge import EXPORT, INGEST, READER, replace


# Capture the original builder before a V4 grade process redirects h.case.
_base_case = h.case
_close = 'operations/desk-close.md'
_orders = {name: plan.participant(name)['updates'][3][_close] for name in h.MODULES}
_checks = Path(__file__).with_name('corrections.txt').read_text(encoding='utf8')

PAIRS = {
    'stock': ('stock.move', 'lot/number', 'quantity'),
    'sales': ('sale.line', 'unit_price', 'base_price'),
    'project': ('project.work', 'cost', 'amount_to_invoice'),
}

BRIEFS = (
    'Regional staff also need to issue partial corrections without erasing local notes.',
    'Make those corrections readable alongside full dispatches in the same delivery.',
    'Prevent partial corrections from overwriting intervening work, even during a retry.',
    'The desk found split corrections at close. Enforce its paired-field rule on the final handoff.',
)

NOTES = (
    ('operations/correction-export.md', """# Outbound amendment for regional corrections
We need two kinds of dispatch. Full shipments follow the outbound agreement.
For a correction, the operator adds both base_revision and removals to the
desk_feed options. Send both as extra top-level JSON members on each row.
Send only the requested fields in cells. Use the normal export paths, value
conversions, record order and domain selection in both modes.

Example of a correction from revision 3 to 7

{"site":"east","origin":"party.party","number":8,"revision":7,"cells":{"name":"Li"},"base_revision":3,"removals":["phone","old/code"]}

The base is a positive integer strictly below revision. A boolean cannot be
a revision. Removals is an ordered list of distinct nonempty strings. Treat
each as a literal cell name, including slashes. A cell cannot be both sent
and removed. Either collection can be empty. A partial pair of options or
invalid correction terms must raise ValueError, even on an empty selection.
The original guarantees about site and revision still apply.
"""),
    ('operations/correction-reader.md', """# Receiving amendment for regional corrections
The five-member inbound rule still applies to full dispatches. With desk_feed
enabled the same JSONL reader must also accept the seven-member corrections
from the outbound amendment. Apply the original checks and the extra rules
for base_revision and removals. No additional keys are authorized. Raise
Django DeserializationError at the offending row, even for a bad term on a
correction that will eventually be stale.

Each correction yields a DeserializedObject with the same Snapshot identity,
revision and just the supplied cells. The receiving clerk needs a public
desk_correction attribute on that wrapper, a dict containing exactly
base_revision and removals in their original types, preserving removal order.
On a full dispatch or legacy fixture this attribute must be absent or None.
Reading does no reconciliation and requires no existing Snapshot. Send the
whole mixed stream to receive for settlement.
"""),
    ('operations/correction-settlement.md', """# Settlement of partial corrections
Full dispatches and ordinary fixtures remain complete replacements under
the replay agreement. Corrections follow these rules in the same receive call.

* Ignore a correction older than the current key. For a newer one the key
  must already exist at exactly base_revision. A missing or mismatched base
  is a ValueError. Use the latest applied state, including earlier rows of
  this delivery. Advancing the revision counts once even if values agree.
* Replace each supplied cell as a whole. JSON null is a value. Drop each
  listed cell if present and preserve all other cells. No path expansion.
* For a correction at the current revision, ignore the historical base.
  A retry counts zero only if all supplied cells already exist with matching
  values and all listed removals are absent. Otherwise raise ValueError.
  Compare recursively. Object order is irrelevant and array order matters.
  Distinguish booleans, integers, floating point values, strings and null.
* Reject the entire call on failure. Never leave a partially updated key or
  writes to another site from a rejected delivery.
"""),
    ('operations/correction-close.md', """# Paired figures at close
The original full desk order stands. Also support a second run in which
the sender corrects only {first} and {second} together on an existing
{origin} snapshot, retiring an obsolete cell while keeping local notes.
Use the same calculated values and feed. Repeating this close must be safe.

For this model only, receive must reject any newer correction that sends
just one of these two cells or lists either one for removal. Raise ValueError
and roll back the delivery. Sending neither is allowed. Apply the ordinary
rules to older rows, same-revision retries, full snapshots and other models.
This is a settlement rule. Export and import still allow individual fields.
"""),
)

RULES = (
    (1, 'outbound', 'Direct and ordered domain exports carry the correction terms.'),
    (1, 'terms', 'Invalid or incomplete correction terms fail even with no rows.'),
    (2, 'mixed', 'Mixed records expose correction metadata only on the proper wrapper.'),
    (2, 'invalid', 'Reject malformed corrections lazily and retain the full dispatch checks.'),
    (3, 'chain', 'Merge literals and replace whole cells across a replayed chain of revisions.'),
    (3, 'base', 'Missing or mismatched base versions undo earlier writes, including other sites.'),
    (3, 'retry', 'A retry distinguishes null, omission, removal and nested JSON types.'),
    (3, 'tail', 'A late invalid correction rolls back the mixed delivery.'),
    (4, 'pair', 'Only newer corrections for the designated model must keep the pair intact.'),
    (4, 'close', 'The operational pair crosses both frameworks without losing unrelated cells.'),
)


_send = '''            terms = {}
            if 'base_revision' in profile or 'removals' in profile:
                base = profile.get('base_revision')
                drops = profile.get('removals')
                if (type(base) is not int or not 0 < base < profile['revision']
                        or not isinstance(drops, list)
                        or not all(isinstance(k, str) and k for k in drops)
                        or len(set(drops)) != len(drops)
                        or set(drops).intersection(fields_names)):
                    raise ValueError('Invalid correction terms')
                terms = dict(base_revision=base, removals=drops)
'''

_read = '''        correction = None
        if (self.desk_feed and isinstance(obj, dict) and "model" not in obj
                and ("base_revision" in obj or "removals" in obj)):
            obj = obj.copy()
            base = obj.pop("base_revision", None)
            drops = obj.pop("removals", None)
            if (type(base) is not int or type(obj.get("revision")) is not int
                    or not 0 < base < obj["revision"]
                    or not isinstance(drops, list)
                    or not all(isinstance(k, str) and k for k in drops)
                    or len(drops) != len(set(drops))
                    or not isinstance(obj.get("cells"), dict)
                    or set(drops).intersection(obj["cells"])):
                raise DeserializationError("Invalid correction")
            correction = {"base_revision": base, "removals": drops}
'''

_yield = '''            for item in super()._handle_object(obj):
                if correction is not None:
                    item.desk_correction = correction
                yield item'''

_settle = '''        terms = getattr(item, 'desk_correction', None)
        if terms is not None:
            import json
            if prior is None:
                raise ValueError('Missing base')
            if prior.revision > row.revision:
                continue
            drops = terms['removals']
            if prior.revision == row.revision:
                def encode(value):
                    return json.dumps(value, sort_keys=True)
                if (any(k in prior.cells for k in drops)
                        or any(k not in prior.cells or encode(prior.cells[k]) != encode(v)
                               for k, v in row.cells.items())):
                    raise ValueError('Correction conflicts with current record')
                continue
            if prior.revision != terms['base_revision']:
                raise ValueError('Wrong base')
            origin, first, second = PAIR_SPEC
            if json.loads(row.pk)[1] == origin:
                if ((first in row.cells) != (second in row.cells)
                        or first in drops or second in drops):
                    raise ValueError('Incomplete pair')
            merged = prior.cells.copy()
            for k in drops:
                merged.pop(k, None)
            merged.update(row.cells)
            row.cells = merged
'''

_merge = '''            merged = prior.cells.copy()
            for k in drops:
                merged.pop(k, None)
            merged.update(row.cells)
            row.cells = merged'''
_other_merge = '''            row.cells = {**{k: v for k, v in prior.cells.items()
                            if k not in drops}, **row.cells}'''


def _upgrade(patch, pair, alternate=False):
    """Apply the same extension to clean and defective V3 overlays."""
    if EXPORT in patch:
        anchor = "            names = [f.split('/') for f in fields_names]"
        writer = replace(patch[EXPORT], anchor, _send + anchor)
        anchor = '                return json.dumps(data, default=convert'
        patch[EXPORT] = replace(writer, anchor, '                data.update(terms)\n' + anchor)
    if READER in patch:
        anchor = '    def _handle_object(self, obj):\n'
        reader = replace(patch[READER], anchor, anchor + _read)
        patch[READER] = replace(reader, '            yield from super()._handle_object(obj)', _yield)
    if INGEST in patch:
        settle = replace(_settle, 'PAIR_SPEC', repr(pair))
        if alternate:
            settle = replace(settle, _merge, _other_merge)
        anchor = '        if prior is not None and row.revision'
        patch[INGEST] = replace(patch[INGEST], anchor, settle + anchor)


FAULTS = (
    (EXPORT, 'base_revision=base, removals=drops', 'base_revision=base, removals=[]',
     'test_1_correction_outbound'),
    (READER, 'type(base) is not int', 'not isinstance(base, int)',
     'test_2_correction_invalid'),
    (INGEST, "prior.revision != terms['base_revision']", "prior.revision < terms['base_revision']",
     'test_3_correction_base'),
    (INGEST, 'or first in drops or second in drops', 'or first in drops',
     'test_4_correction_pair'),
)


@lru_cache(None)
def case(name):
    data = deepcopy(_base_case(name))
    data['updates'][3][_close] = _orders[name]
    pair = PAIRS[name]
    origin, first, second = pair
    for i, (path, note) in enumerate(NOTES):
        h.need(path not in data['updates'][i], 'Duplicate correction record')
        data['updates'][i][path] = (note.format(origin=origin, first=first, second=second)
                                    if i == 3 else note)
        data['briefs'][i] += ' ' + BRIEFS[i]
    data['hidden']['hidden/test_corrections.py'] = replace(_checks, 'PAIR_SPEC', repr(pair))
    for stage, label, rule in RULES:
        data['facts'].append(dict(stage=stage, until=4, test=f'test_{stage}_correction_{label}',
                                  source=NOTES[stage - 1][0], rule=rule))

    for key in ('reference', 'alternate'):
        _upgrade(data[key], pair, alternate=key == 'alternate')
    for delta in data['mutants']:
        _upgrade(delta, pair)
    for path, before, after, target in FAULTS:
        data['mutants'].append({path: replace(data['reference'][path], before, after)})
        data['mutant_tests'].append(target)
    names = h.methods(data['hidden'])
    h.need(len(set(names)) == len(names) and names == h.current(data, 4), 'Correction checks')
    h.need(len(data['mutants']) == len(data['mutant_tests'])
           and set(data['mutant_tests']) <= set(names), 'Unmapped defect')
    return data
