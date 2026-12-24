"""Join the archived measurements with the uniform fixture replay. Retain original grades."""
import csv
import json
from pathlib import Path
import re
import sys
from statistics import mean

from diagnostics import table


def write(folder, name, rows):
    with (folder / name).open('x', encoding='utf8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def build(folder):
    data = table(folder, 'diagnostics')
    replays = table(folder / 'fixture_audit', 'comparison')
    corrections = {r['slot']: r for r in replays}
    if len(corrections) != 9 or {r['slot'] for r in data} != corrections.keys():
        raise ValueError('Expected all nine fixture replays')
    for row in data:
        c = corrections[row['slot']]
        row['recorded_grade'] = row.pop('status')
        if ((row['recorded_grade'] == 'pass') != (c['recorded_verified'] == 'True')
                or c['replay_import_error'] != 'False'):
            raise ValueError('Mismatched grade or unresolved public import')
        if c['verified_with_fixtures'] == 'True' and not int(c['replay_authored_hits']):
            raise ValueError('Review potential inherited assertion')
        row['recorded_faults'] = row.pop('faults_detected')
        row['recorded_regression'] = row.pop('regression')
        row['functional'] = c['functional']
        row['replayed_faults'] = c['replay_faults']
        row['replayed_own_hits'] = c['replay_authored_hits']
        row['verified'] = 'pass' if c['verified_with_fixtures'] == 'True' else 'fail'
    write(folder, 'scorecard.csv', data)
    stats = []
    for setup in 'ABC':
        team = [r for r in data if r['setup'] == setup]
        raw = [r for r in table(folder, 'raw_results') if r['arm'] == setup]
        def total(k):
            return sum(int(r[k]) for r in team) if all(r[k] for r in team) else None
        def avg(k):
            return mean(float(r[k]) for r in team) if all(r[k] for r in team) else None
        stats.append(dict(setup=setup, launches=len(team), recorded=sum(r['recorded_grade']=='pass' for r in team),
                          functional=sum(r['functional']=='True' for r in team),
                          avg_peak_tokens=avg('lead_peak'),
                          avg_peak_pct=mean(100*float(r['lead_fraction']) for r in raw),
                          max_peak_pct=max(100*float(r['lead_fraction']) for r in raw),
                          lead_input=total('lead_in'), helper_input=total('helpers_in'), team_input=total('team_in'),
                          cached=total('cached'), uncached=total('uncached'), output=total('output'),
                          helpers=total('helpers'), notes=total('notes_saved'), compactions=total('compactions'),
                          mean_submission_s=avg('submitted_s'), mean_elapsed_s=avg('elapsed_s'),
                          faults_detected=total('replayed_faults'), faults_run=total('faults_run'),
                          verified=sum(r['verified']=='pass' for r in team)))
    write(folder, 'scorecard_by_setup.csv', stats)
    page = (folder / 'window.html').read_text(encoding='utf8')
    tag = '<script id="payload" type="application/json">'
    head, rest = page.split(tag)
    contents, tail = rest.split('</script>', 1)
    values = json.loads(contents)
    for a in values['rows']:
        r = next(r for r in data if r['slot'] == a['id'])
        if a['status'] != r['recorded_grade']:
            raise ValueError('Chart status drift')
        a['original'], a['status'] = a['status'], r['verified']
        a['detected'] = int(r['replayed_faults'])
    head = head.replace('First attempts · original grader', 'First attempts · uniform fixture replay')
    head = re.sub(r'<p>Some tests could not import.*?</p>',
                  '<p>All nine test suites replayed with the supplied modules available. '
                  '<a href="window.html">Original grader</a> · <a href="scorecard.csv">Scorecard</a> · '
                  '<a href="fixture_audit/comparison.csv">Replay details</a></p>', head)
    head = head.replace('href="regression_scores.csv"', 'href="fixture_audit/comparison.csv"')
    head = head.replace('<th>Verified</th>', '<th>Helpers</th><th>Faults caught</th><th>Verified</th>')
    head = head.replace('Choose any result to inspect its context window below.',
                        'Select any result to inspect it. Faults caught counts seeded defects detected by the team’s tests.')
    tail = tail.replace('  tr.insertCell().textContent=ratio(valid.filter',
                        """  tr.insertCell().textContent=number(knownSum(valid,'helperCount'));
  tr.insertCell().textContent=ratio(knownSum(valid,'detected'),knownSum(valid,'tested'));
  tr.insertCell().textContent=ratio(valid.filter""")
    tail = tail.replace('A hypothetical starter-only check gives a different result.',
                        'Restoring the supplied modules changed this grade.')
    payload = json.dumps(values, separators=(',', ':'), allow_nan=False).replace('<', r'\u003c')
    with (folder / 'reviewed.html').open('x', encoding='utf8') as out:
        out.write(head + tag + payload + '</script>' + tail)


if __name__ == '__main__':
    build(Path(sys.argv[1]))
