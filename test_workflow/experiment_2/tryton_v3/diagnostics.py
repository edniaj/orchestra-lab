"""Descriptive diagnostics on the archived attempt records. No reruns or grading changes."""
import csv
import json
from pathlib import Path
import sys
import zipfile


def table(folder, name):
    with (folder / (name + '.csv')).open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream))


def rows(folder):
    # Public checks include a different number of new tests per submission.
    # Keep those apart from the supplied examples and the withheld acceptance tests.
    raw = sorted(table(folder, 'raw_results'), key=lambda r: r['slot_id'])
    if len(raw) != 9 or len({r['block_id'] for r in raw}) != 1:
        raise ValueError('Expected one nine-attempt block')
    scores = {s['slot']: s for s in table(folder, 'regression_scores')}
    outcomes = table(folder, 'checks')
    exposures = table(folder, 'exposures')
    with zipfile.ZipFile(folder / 'evidence.zip') as archive:
        for r in raw:
            slot = r['slot_id']
            events = [json.loads(l) for l in archive.read(slot + '/events.jsonl').splitlines()]
            if any(e['run_id'] != r['run_id'] for e in events):
                raise ValueError('Attempt mismatch')
            def count(event, **kw):
                return sum(e['type'] == event and all(e[k] == v for k, v in kw.items()) for e in events)
            def number(key):
                return int(r[key]) if r[key] else None
            def seconds(key):
                return number(key) / 1000 if number(key) is not None else None
            def tests(suite, prefix):
                selected = [c for c in outcomes if c['slot_id'] == slot and c['suite'] == suite
                            and c['id'].startswith(prefix)]
                if not selected:
                    return None
                return f"{sum(c['status']=='pass' for c in selected)}/{len(selected)}"
            read = [e for e in exposures if e['slot'] == slot and e['mode'] == 'read']
            def files(*prefixes):
                return len({e['path'] for e in read if e['path'].startswith(prefixes)})
            total, cached = number('team_input'), number('cached_input')
            g = scores[slot]
            if g['run_id'] != r['run_id'] or g['corrected_status'] != r['status']:
                raise ValueError('Mismatched regression record')
            by_role = [e['role'] for e in events if e['type'] == 'assignment']
            result = dict(slot=slot, setup=r['arm'], mission=r['mission'],
                          lead_peak=r['lead_peak'], window_pct=round(float(r['lead_fraction'])*100, 3)
                          if r['lead_fraction'] else None, helper_peak=r['helper_peak'],
                          lead_in=r['lead_input'], helpers_in=r['helper_input'], team_in=total, cached=cached,
                          uncached=total-cached if None not in (total, cached) else None, output=r['team_output'],
                          compactions=r['auto_compactions'], lead_compactions=r['main_compactions'],
                          helpers=r['helpers_launched'], builders=by_role.count('builder'),
                          researchers=by_role.count('researcher'), integrations=count('integration'),
                          notes_saved=count('checkpoint'), note_queries=count('reopen', tool='read_notes'),
                          request_queries=count('reopen', tool='requests'),
                          tryton_files_read=files('trytond/'), django_framework_read=files('django/'),
                          django_docs_tests_read=files('django_checkout/'), desk_files_read=files('handoff/'),
                          visible_runs=count('check_end'), submitted_s=seconds('submission_ms'),
                          grading_s=seconds('verification_ms'), elapsed_s=r['elapsed_s'],
                          supplied=tests('public','public.'), added=tests('public','exchange.test_'),
                          hidden=tests('private','hidden.'), regression=g.get('corrected_detects'),
                          faults_detected=g.get('mutants_detected'), faults_run=g.get('mutants_run'),
                          status=r['status'])
            yield result


def main(folder):
    data = list(rows(folder))
    with (folder / 'diagnostics.csv').open('x', encoding='utf8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(data[0]))
        writer.writeheader()
        writer.writerows(data)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
