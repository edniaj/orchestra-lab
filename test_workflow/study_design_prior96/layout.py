"""Construct a design spreadsheet only. No runner, model, secrets or project payloads."""
import csv
import io
from collections import Counter
from itertools import product
from pathlib import Path
from random import Random

METHODS = ('Codex', 'V1', 'V1.5', 'Ryan', 'pstack', 'Dex')
SETUPS = ('G0', 'G1')
STRATA = tuple(product(('medium', 'high'), ('default', 'early')))
SEED = 24122026
HERE = Path(__file__).resolve().parent


CORE = METHODS[:2]


def pair_rows(slot, rep, method, flip, stratum, six):
    def key(name, setup):
        return f'{slot}-{rep}-{name}-{setup}'

    return [dict(
        design_id=key(method, setup), status='PROPOSAL_ONLY',
        release_slot=slot, replicate=rep, effort=stratum[0], compaction_policy=stratum[1],
        method=method, map=setup, baseline=key('Codex', 'G0'), same_setup=key('Codex', setup),
        guidance_pair=key(method, 'G0' if setup == 'G1' else 'G1'),
        core_comparison='yes' if method in CORE else 'no',
        all_six_match='yes' if six else 'no',
    ) for setup in (SETUPS[::-1] if flip else SETUPS)]


def build():
    rng = Random(SEED)
    # Two groups of four release slots, balanced by effort and compaction.
    pairs = []
    methods = list(METHODS)
    rng.shuffle(methods)
    for group in range(2):
        strata = list(STRATA)
        rng.shuffle(strata)
        for index, stratum in enumerate(strata):
            slot = f'S{group * 4 + index + 1:02d}'
            for rep in (1, 2):
                six = group == 0 and rep == 1
                for m in (METHODS if six else CORE):
                    flip = (methods.index(m) + index + group + rep) % 2
                    pairs.append(pair_rows(slot, rep, m, flip, stratum, six))
    # Never use method results to select the order. Balance which setup goes first.
    rng.shuffle(pairs)
    records = [r for pair in pairs for r in pair]
    verify(records)
    return records


def verify(rows):
    indexed = {r['design_id']: r for r in rows}
    assert len(rows) == len(indexed) == 96
    assert sum(r['core_comparison'] == 'yes' for r in rows) == 64
    assert sum(r['all_six_match'] == 'yes' for r in rows) == 48
    for r in rows:
        for field in ('baseline', 'same_setup', 'guidance_pair'):
            control = indexed[r[field]]
            for key in ('release_slot', 'replicate', 'effort', 'compaction_policy'):
                assert control[key] == r[key]
        assert indexed[r['baseline']]['map'] == 'G0'
        assert indexed[r['same_setup']]['map'] == r['map']
        assert indexed[r['baseline']]['method'] == indexed[r['same_setup']]['method'] == 'Codex'
        match = indexed[r['guidance_pair']]
        assert match['guidance_pair'] == r['design_id'] and match['method'] == r['method']
        assert match['map'] != r['map']
    for slot in range(1, 9):
        block = [r for r in rows if r['release_slot'] == f'S{slot:02d}']
        assert len({(r['effort'], r['compaction_policy']) for r in block}) == 1
        for rep in (1, 2):
            matched = [r for r in block if r['replicate'] == rep]
            members = METHODS if slot <= 4 and rep == 1 else CORE
            assert {(r['method'], r['map']) for r in matched} == set(product(members, SETUPS))
    for method, setup in product(METHODS, SETUPS):
        group = [r for r in rows if r['method'] == method and r['map'] == setup]
        count = 4 if method in CORE else 1
        assert Counter((r['effort'], r['compaction_policy']) for r in group) == Counter(STRATA * count)
        assert sum(r['method'] == method and r['map'] == setup for r in rows[::2]) == len(group)//2


if __name__ == '__main__':
    rows = build()
    stream = io.StringIO(newline='')
    csvfile = csv.DictWriter(stream, fieldnames=rows[0].keys(), lineterminator='\n')
    csvfile.writeheader()
    csvfile.writerows(rows)
    path = HERE / 'layout.csv'
    if path.exists():
        assert path.read_text(encoding='utf8') == stream.getvalue(), 'Existing layout differs'
    else:
        path.write_text(stream.getvalue(), encoding='utf8', newline='')
    print('96 design rows verified. 8 release slots, 64 core rows, 48 guidance pairs. No launches.')
