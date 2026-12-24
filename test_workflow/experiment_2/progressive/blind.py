"""Make shuffled, blind review copies. Read submitted artifacts as data only."""
import argparse
import json
from pathlib import Path
import re
from secrets import SystemRandom

import sys
import prepare
study=prepare.study_for(sys.argv.pop(1))


# Restrict substitutions to participant prose and authored tests. In particular,
# "handoff", "map" and "index" on their own are ordinary application terms.
IDENTITY = re.compile(r"""
    (?<![a-z0-9])
    (?:
        F0[123456]-1-[ABCDRPX]
      | (?:arm|setup|configuration|treatment)\s*[:=\#-]?\s*(?-i:[ABCDRPX])
      | (?:(?:plain|guided|unguided|direct)[\x20_-]+)?codex
        (?:[\x20_-]+(?:with|without)[\x20_-]+(?:a[\x20_-]+)?(?:guidance|map))?
      | \bv1(?:[._-]5)?\b | pstack
      | ryan(?:[\x20_-]+lopopolo)? | dex(?:[\x20_-]+horthy)?
      | AGENTS\.md | app_map_only
      | (?:application(?:\s+and\s+repository)?|app|repo(?:sitory)?|component|navigation)
        [\x20_-]+(?:map|index)(?:\.md)?
      | (?:with|without)\s+(?:a\s+)?(?:map|guidance)
      | (?:guided|unguided|map-only)(?:\s+(?:setup|workflow|reference|arm))?
      | DIRECTORY(?:-\d+)?\.md | lead-research | research\s+handoff | fresh\s+(?:implementer|lead)
    )
    (?![a-z0-9])
""", re.IGNORECASE | re.VERBOSE)


def masked(text):
    text = IDENTITY.sub('[masked]', text)
    # Also cover headings such as an arm letter, a separator and a method.
    return re.sub(r'\b[ABCDRPX][ \t]*[·:|–—-][ \t]*(?=\[masked\])', '', text)


def review(folder, domain):
    visible = study.participant(domain)
    case = study.h.case(domain)
    study.h.need(visible == {k: case[k] for k in ('starter', 'updates', 'briefs')},
                 'Unexpected participant materials')
    records = {path: body for files in (visible['starter'], *visible['updates'])
               for path, body in files.items() if not path.endswith('.py')}
    changes = json.loads((folder / 'changes.json').read_bytes())
    report = (folder / 'lead-report.md').read_bytes().decode('utf8')
    return dict(requests=visible['briefs'], records=records, report=masked(report),
                edited_files=[change['path'] for change in changes],
                tests={change['path']: masked(change['after']) for change in changes
                       if study.h.is_test(change['path'])})


def save(path, data):
    with path.open('x', encoding='utf8', newline='\n') as stream:
        json.dump(data, stream, ensure_ascii=False, indent=2)
        stream.write('\n')


def packet(base, out, mission=None):
    base, out = base.resolve(), out.resolve()
    keyfile = out.with_name(out.name + '.key.json')
    if out.is_relative_to(base) or out.exists() or keyfile.exists():
        raise ValueError('Use a new review directory outside the evidence folder')
    rows = [row for row in study.schedule() if mission is None or row['mission'] == mission]
    if not rows or not all((base / row['slot_id'] / name).is_file() for row in rows
                           for name in ('changes.json', 'lead-report.md')):
        raise ValueError('Wait for every selected submission and report')
    SystemRandom().shuffle(rows)
    packets, key = {}, {}
    for index, row in enumerate(rows, 1):
        label = f'item-{index:02}'
        packets[label] = review(base / row['slot_id'], study.DOMAINS[row['mission']])
        key[label] = row['slot_id']
    out.mkdir(parents=True)
    save(keyfile, key)
    for label, data in packets.items():
        save(out / (label + '.json'), data)
    print(len(packets), 'masked submissions to review')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('base', type=Path)
    parser.add_argument('out', type=Path)
    parser.add_argument('--blind', action='store_true', required=True,
                        help='Exclude grades, research notes, telemetry and setup labels')
    parser.add_argument('--mission', choices=study.DOMAINS, help='Limit review to one completed mission')
    args = parser.parse_args()
    packet(args.base, args.out, args.mission)
