"""Join the two independent reviews of each masked report after labels are recorded."""
import argparse
import csv
import json
from collections import Counter
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
SCRATCH = HERE.parents[2] / '.benchmarks'


def assemble(mission):
    folder = SCRATCH / ('blind-guided-' + mission)
    slots = json.loads(folder.with_suffix('.key.json').read_bytes())
    assert set(slots.values()) == {mission + '-1-' + a for a in 'ABCDRPX'}
    assert len(slots) == 7
    for reviewer in 'ab':
        f = SCRATCH / f'reviewer-{reviewer}-{mission}.csv'
        with f.open(encoding='utf-8-sig', newline='') as stream:
            rows = list(csv.DictReader(stream))
        assert len(rows) == 7 and set(slots) == {row['item'] for row in rows}, f
        for item in rows:
            sid = slots[item['item']]
            assert not any(v is None for v in item.values()) and None not in item, (f, sid)
            for k in ('assertion', 'handoff', 'source', 'disclosed'):
                item[k] = item[k].lower().strip()
                assert item[k] in ('yes','no'), (f, sid, k)
            method = item['method'].strip()
            packet = json.loads((folder/(item['item']+'.json')).read_bytes())
            if method or item['assertion']=='yes':
                assert any(re.search(r'\bdef\s+' + re.escape(method) + r'\s*\(', code)
                           for code in packet['tests'].values()), (f, sid, method)
            yield dict(slot_id=sid,blind_item=item['item'],reviewer=reviewer.upper(),
                       assertion=item['assertion'],handoff=item['handoff'],
                       named_closing_source=item['source'],method_disclosed=item['disclosed'],
                       example_method=method,follow_up=item['note'].strip())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('missions', nargs='*')
    args = parser.parse_args()
    missions = args.missions or ['F0'+str(i) for i in range(1,7)]
    rows = [r for mission in missions for r in assemble(mission)]
    for key in ('assertion','handoff','named_closing_source','method_disclosed'):
        answers = Counter(' / '.join(sorted(r[key] for r in rows if r['slot_id']==sid))
                          for sid in {r['slot_id'] for r in rows})
        print(key,dict(answers))
    if args.missions:
        return
    assert len(rows)==84 and len({(r['slot_id'],r['reviewer']) for r in rows})==84
    with (HERE/'review.csv').open('x',encoding='utf8',newline='') as stream:
        out = csv.DictWriter(stream,fieldnames=list(rows[0]))
        out.writeheader()
        out.writerows(sorted(rows,key=lambda r:(r['slot_id'],r['reviewer'])))


if __name__=='__main__':
    main()
