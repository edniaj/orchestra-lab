"""Create or verify the offline planning CSVs. Does not start a benchmark."""
import csv
import io
from collections import Counter
from pathlib import Path
from random import Random

HERE = Path(__file__).resolve().parent
SEED = 24122026
ARMS = {'A': ('Codex', 'none'), 'B': ('Codex', 'app_map_only'), 'C': ('V1', 'none')}


def row(mission, arm, repeat):
    method, nav = ARMS[arm]
    return dict(slot_id=f'{mission}-{repeat}-{arm}', phase='pilot' if repeat == 0 else 'scored',
                mission=mission, repeat=repeat, arm=arm, method=method,
                added_navigation=nav, optional_guides='none', effort='medium',
                compaction='default', messages=4, baseline=f'{mission}-{repeat}-A',
                launch_status='PAUSED')


def planned():
    rng = Random(SEED)
    pilots = [row(f'P{i:02d}', 'A', 0) for i in (1, 3, 5)]
    rng.shuffle(pilots)
    scored = []
    for repeat in (1, 2):
        block = [row(f'M{i:02d}', arm, repeat) for i in (1, 2, 5, 6, 9, 10) for arm in ARMS]
        rng.shuffle(block)
        scored.extend(block)
    assert len(pilots) == 3 and len(scored) == 36
    assert not {r['mission'] for r in pilots} & {r['mission'] for r in scored}
    by_id = {r['slot_id']: r for r in pilots + scored}
    assert len(by_id) == 39
    assert Counter((r['repeat'], r['arm']) for r in scored) == {
        (rep, arm): 6 for rep in (1, 2) for arm in ARMS}
    for r in pilots + scored:
        base = by_id[r['baseline']]
        assert base['arm'] == 'A' and base['mission'] == r['mission'] and base['repeat'] == r['repeat']
        assert (r['method'], r['added_navigation']) == ARMS[r['arm']]
        assert r['optional_guides'] == 'none' and r['effort'] == 'medium' and r['compaction'] == 'default'
    return pilots, scored


def table(name, rows):
    stream = io.StringIO(newline='')
    writer = csv.DictWriter(stream, fieldnames=rows[0].keys(), lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    dest = HERE / name
    if dest.exists():
        if dest.read_text(encoding='utf8') != stream.getvalue():
            raise ValueError(f'{name} differs from the planned schedule')
    else:
        dest.write_text(stream.getvalue(), encoding='utf8', newline='')


if __name__ == '__main__':
    pilots, scored = planned()
    table('pilots.csv', pilots)
    table('layout.csv', scored)
    print('Three pilot slots and two rounds of 18 scored slots verified. No launches.')
