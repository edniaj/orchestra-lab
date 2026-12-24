"""Read the frozen E1 evidence only. Run with python -B guide_audit.py."""
import csv
import io
import json
from pathlib import Path
from zipfile import ZipFile

BASE = Path(__file__).resolve().parent
RESULTS = BASE.parent / 'results'


def inspect(row, archive, filename):
    reads, excerpts, workers = set(), [], set()
    searches = errors = 0
    for raw in archive.read(filename).splitlines():
        e = json.loads(raw)
        assert e['run_id'] == row['run_id']
        if e.get('tool') not in ('search_repo', 'read_file'):
            continue
        workers.add(e['worker_id'])
        if e.get('tool') == 'search_repo':
            if e.get('status') == 'error':
                assert not e.get('output_chars') and not e.get('excerpts')
                errors += 1
                continue
            if json.loads(e['args_json']).get('query'):
                searches += 1
            excerpts.extend(part['path'] for part in e['excerpts'])
        elif e.get('status') in {'ok', 'completed', 'success'} and e.get('output_chars'):
            if e['path'].startswith('guides/'):
                reads.add(e['path'])
    assert len(reads) == int(row['guides_opened'])
    assert row['root_map_loaded'].lower() == 'true'
    return dict(attempt=row['attempt_id'], workflow=row['workflow_id'],
                mission=row['mission'], settings=row['compaction'], injected_map='yes',
                workers_using_source_tools=len(workers), direct_guide_files=len(reads),
                content_searches=searches, search_errors=errors, all_excerpts=len(excerpts),
                guide_excerpts=sum(p.startswith('guides/') for p in excerpts),
                archive=Path(archive.filename).parent.name, event_file=filename)


def extract():
    records = []
    for folder in ['combined', 'v1_5']:
        with (RESULTS / folder / 'raw_results.csv').open(encoding='utf-8-sig', newline='') as f:
            records.extend(csv.DictReader(f))
    assert len(records) == len({r['attempt_id'] for r in records}) == 40
    guided = [r for r in records if r['repo_setup'] == 'guided']
    rows = []
    for wave in ['wave1', 'wave2']:
        with ZipFile(RESULTS / wave / 'evidence.zip') as archive:
            for r in guided:
                filename = r['attempt_id'] + '/' + r['run_id'] + '/events.jsonl'
                if filename in archive.namelist():
                    rows.append(inspect(r, archive, filename))
    assert len({r['attempt'] for r in rows}) == len(rows) == len(guided) == 15
    return rows


if __name__ == '__main__':
    results = extract()
    dest = BASE / 'guides.csv'
    output = io.StringIO(newline='')
    writer = csv.DictWriter(output, fieldnames=results[0].keys(), lineterminator='\n')
    writer.writeheader()
    writer.writerows(results)
    if dest.exists():
        assert dest.read_text(encoding='utf8') == output.getvalue(), 'Saved audit differs'
    else:
        dest.write_text(output.getvalue(), encoding='utf8', newline='')
    for method in sorted({r['workflow'] for r in results}):
        data = [r for r in results if r['workflow'] == method]
        print(method, len(data), 'attempts, direct reads in',
              sum(bool(r['direct_guide_files']) for r in data), 'search excerpts from guides',
              sum(r['guide_excerpts'] for r in data), 'of', sum(r['all_excerpts'] for r in data))
