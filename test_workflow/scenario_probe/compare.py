"""Audit the six Wave 2 empty-file trials and build separate diagnostic rankings."""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
RESULTS = ROOT / 'results'
sys.path.insert(0, str(ROOT))
from analyze_evidence import unpack, describe
from audit_wave import audit
from wave_report import document, table, write_table
from rank import TICKET, clock, make_point, rank, tick

TASKS = ('M1', 'M2', 'M3')
METRICS = ('main_peak_input_tokens', 'main_input_tokens', 'helper_input_tokens', 'team_input_tokens',
           'team_output_tokens', 'cached_input_tokens', 'team_compactions', 'repeat_lines', 'wall_ms')


def require(value, reason):
    if not value:
        raise ValueError(reason)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def driver_hashes(runner_uri):
    # The driver imports the archived runner's modules using absolute file URLs.
    src = (ROOT/'runner/workspace.mjs').read_bytes()
    marker = b'  return new Workspace({ root, head, files, appPaths, protectedPaths });'
    require(src.count(marker) == 1, 'Workspace source changed')
    view = src.replace(marker, b"  files.set('SCENARIO.md', '');\n"+marker)
    src = (ROOT/'runner/run.mjs').read_bytes().split(b'\nfunction comparisons(')[0]
    prefix = runner_uri.rstrip('/').encode() + b'/'
    driver = src.replace(b"from './", b"from '"+prefix).replace(prefix+b'workspace.mjs', b'./view.mjs', 1)
    return dict(driver=digest(driver+b'\nexport {attempt};\n'), view=digest(view),
                launcher=digest((HERE/'run.mjs').read_bytes()), visible_hash=digest(b''))


def events(path):
    return [json.loads(line) for line in (path/'events.jsonl').read_bytes().splitlines()]


def verify(p, ref, plan, matched, hashes, checks, tables):
    row, manifest = document(p/'summary.json'), document(p/'manifest.json')
    receipt = document(p.parent/'followup.json')
    v15 = plan['workflow_id']=='v15'
    key = plan['block']+('-v15blank' if v15 else '-blank')
    control = plan['attempt_id'] if matched else ''
    expected = dict(plan, attempt_id=key, position='diagnostic', workflow='Plain Codex (empty scenario)',
                    baseline_id=control, same_setup_codex_id=control)
    if v15:
        require(key=='B15-v15blank' and matched and control=='B15-v15','V1.5 was requested only for M3 default')
        expected.update(workflow='V1.5 (empty scenario)',baseline_id='B15-blank',
                        same_setup_codex_id='B15-blank',plain_codex_id='B15-blank')
    require(receipt['row'] == expected == manifest['row'] and receipt['original'] == plan and
            receipt['originalHashes'] == manifest['hashes'] and receipt['paired'] == matched,
            key+' assignment mismatch')
    require(all(row[k] == v for k,v in expected.items() if k in row and k != 'status'),
            key+' summary mismatch')
    require(all(receipt[k] == v for k,v in hashes.items()), key+' launcher or workspace mismatch')
    full = (ROOT/'cases'/plan['mission']/'project/SCENARIO.md').read_bytes()
    require(full and digest(full) == receipt['control_hash'], key+' full specification mismatch')
    old = document(ref/'manifest.json')
    for field in ('model','effort','limits','image','baseInstructions','node','platform','arch','cpu',
                  'host_memory_bytes','cli','python','app_hash','hashes','checkout','inputs'):
        require(manifest[field] == old[field], key+' changed '+field)
    require((ref/'lead-input.json').read_bytes() == (p/'lead-input.json').read_bytes(),
            key+' lead prompt or tools changed')
    require(any(e.get('path') == 'SCENARIO.md' and e.get('tool') == 'read_file' and e['status'] == 'ok'
                and e['source_revision'] == digest(full) for e in events(ref)), key+' missing control read')
    trigger = 18500 if plan['compaction'] == 'early_compaction' else None
    research = (ROOT/'v1_5/research.md').read_bytes() if v15 else b''
    require(manifest['trigger'] == trigger and manifest['inputs']['research'] == digest(research)
            and not row['root_map_loaded'] and not row['guides_opened'] and not row['owner_interventions']
            and row['main_window_tokens'] == document(ref/'summary.json')['main_window_tokens']
            and row['one_shot_pass'] == (row['status'] == 'verified')
            and row['status'] in ('verified','did_not_pass','no_submission','input_token_limit',
                                  'output_token_limit','wall_limit'), key+' condition or status mismatch')
    ev = events(p)
    reads = [e for e in ev if e.get('path') == 'SCENARIO.md' and e.get('tool') == 'read_file']
    require(all(e['status'] == 'empty' and e['source_revision'] == digest(b'')
                and e['content_hash'] == digest(b'No lines at that range.') for e in reads),
            key+' nonempty scenario read')
    require(not any(x['path'] == 'SCENARIO.md' for e in ev for x in e.get('excerpts', [])),
            key+' scenario appeared in search results')
    require(all(e['run_id']==p.name and e['type']!='meter_issue' for e in ev)
            and all(e['reasoning_effort']=='high' and e['model']==manifest['model']
                    for e in ev if e['type']=='isolation')
            and all(not e['root_map_loaded'] and e['requested_trigger_tokens']==trigger
                    for e in ev if e['type']=='worker_start'), key+' worker condition mismatch')
    checks.update(empty_file_reads=len(reads), full_spec_control=control, packet_reference=ref.parent.name)
    tables['audit'].append(checks)
    timing, compactions = describe(p,ev,table(p/'workers.csv'))
    tables['timing'].append(timing)
    tables['compactions'].extend(compactions)
    for name in ('workers','checks','source_calls','usage_events'):
        for record in table(p/(name+'.csv')):
            require(record['run_id']==p.name, key+' mismatched '+name)
            tables[name].append(dict(record,attempt_id=key))
    raw, = table(p/'raw_results.csv')
    for k, v in row.items():
        require(raw.get(k) == (str(v).lower() if isinstance(v,bool) else str(v)), key+' raw mismatch '+k)
    for field in ('manifest_path','events_path'):
        raw[field] = f'{key}/{p.name}/{raw[field]}'
    tables['raw_results'].append(raw)
    return row


def comparison(row, prior):
    data = dict(attempt_id=row['attempt_id'], run_id=row['run_id'], mission=row['mission'],
                compaction=row['compaction'], matched=bool(prior), control=prior.get('attempt_id'),
                control_run_id=prior.get('run_id'))
    for k in METRICS:
        x,y = row[k],prior.get(k)
        data[k],data['control_'+k] = x,y
        if isinstance(x,int) and isinstance(y,int):
            data['delta_'+k] = x-y
            data['pct_change_'+k] = 100*(x-y)/y if y else None
    data.update(control_pass=prior.get('one_shot_pass'),passed=row['one_shot_pass'])
    return data


def render(out, tables, previous):
    rows = tables['comparisons']
    results = {r['attempt_id']:r for r in tables['audit']}
    lines = ['# Experiment 1 · Wave 2 with an empty scenario', '',
             f"**{sum(r['passed'] for r in rows)}/6 passed.** Only the new plain Codex runs saw an empty "
             '`SCENARIO.md`. The file remained listed and the original instruction still asked the agent to read it. '
             'The owner request, delivery requirements, starter, tools and grader stayed the same. Removing the '
             'specification also removes product requirements. These later single attempts cannot establish causality.', '',
             '## Direct comparisons with plain Codex', '',
             'Changes are relative to the full specification with the same compaction setting. A negative change '
             'means less usage. The earlier study omitted M1 early and M2 default. Dashes mark missing controls. '
             'Public and hidden counts cover the fixed tests. The final verdict also requires a design and passing regression.', '',
             '| Task | Early | Peak | Δ peak | Team input | Δ input | Compactions | Time | Public | Hidden | Pass |',
             '| --- | :---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |']
    for r in rows:
        a = results[r['attempt_id']]
        def delta(k):
            v = r.get('pct_change_'+k)
            return f'{v:+.1f}%' if v is not None else '—'
        def count(k):
            return f"{a[k+'_passed']}/{a[k+'_required']}" if k+'_passed' in a else '—'
        fields = [TICKET[r['mission']], tick(r['compaction']=='early_compaction'),
                  f"{r['main_peak_input_tokens']:,}", delta('main_peak_input_tokens'),
                  f"{r['team_input_tokens']:,}", delta('team_input_tokens'), str(r['team_compactions']),
                  clock(r['wall_ms']/1000), count('public'), count('hidden'), '✓' if r['passed'] else '✗']
        lines.append('| '+' | '.join(fields)+' |')
    lines += ['', '[Raw rows](raw_results.csv) · [Paired data](comparisons.csv) · [Audit](audit.csv) · '
              '[Checks](checks.csv) · [Timing](timing.csv)', '', '## Illustrative replacement rankings', '',
              '**Asymmetric inputs.** The original plain Codex rows are replaced only in these views. Every '
              'other workflow still had the full specification. Guidance ✓ means an extra map and guides. '
              'Early ✓ requests compaction at 18,500 tokens. Team input includes cached and repeated history. '
              'Each score uses the best passing values in that table divided by the row’s values, weighted '
              '4/7 for peak lead window and 3/7 for team input. Time has zero weight. Failed runs receive no score.']
    for m in TASKS:
        points = [make_point(r) for r in previous if r['mission']==m and not
                  (r['workflow_id']=='codex' and r['repo_setup']=='original')]
        for r in tables['raw_results']:
            if r['mission']==m:
                p = make_point(dict(r,attempt_id=r['block']+'-codex'))
                points.append(dict(p,workflow='Codex (empty)',ids=r['attempt_id']))
        ordered = rank(points)
        write_table(out/(m+'.csv'), [k for k in ordered[0] if k!='passed']+['passed'],ordered)
        lines += ['', f'### {m} · {TICKET[m]}', '', f'[Unrounded values]({m}.csv)', '',
                  '| Rank | Workflow | Guidance | Early | Score | Peak window | Team input | Time | Pass |',
                  '| ---: | --- | :---: | :---: | ---: | ---: | ---: | ---: | ---: |']
        for p in ordered:
            score = f"{p['score']:.1f}" if p['score'] is not None else '—'
            fields = [str(p['rank']),p['workflow'],tick(p['guidance']),tick(p['early']),score,
                      f"{p['peak']:.2f}%",f"{p['input']:,}",clock(p['seconds']),'✓' if p['passed'] else '✗']
            lines.append('| '+' | '.join(fields)+' |')
    (out/'report.md').write_text('\n'.join(lines)+'\n',encoding='utf8')


def compare(out, archive, runner_uri):
    if out.exists():
        raise FileExistsError('Choose a fresh output directory')
    plan = [r for r in table(ROOT/'matrix.csv') if r['method']=='codex'
            and r['repo_setup']=='original' and r['mission'] in TASKS]
    require(len({(r['mission'],r['compaction']) for r in plan}) == len(plan) == 6, 'Incomplete plan')
    expected = {r['attempt_id'] for group in (RESULTS/'retained.csv', ROOT/'v1_5/plan.csv') for r in table(group)}
    require(len(expected)==40, 'Earlier cohort changed')
    seen, folders, records = set(), {}, {}
    tables = defaultdict(list)
    with TemporaryDirectory(prefix='scenario-study-') as tmp:
        tmp = Path(tmp)
        unpack(RESULTS/'wave0/calibration.zip',tmp,controls=True)
        sources = [RESULTS/d/'evidence.zip' for d in ('wave1','wave2','v1_5/mac','v1_5/pc')]
        for i,source in enumerate([*sources,archive]):
            d = tmp/str(i)
            unpack(source,d)
            for f in sorted(d.glob('B*/*/summary.json')):
                p = f.parent
                key = p.parent.name
                require(key not in folders and document(f)['attempt_id']==key and document(f)['run_id']==p.name,
                        'Duplicate or incorrect identity '+key)
                folders[key] = p
                records[key] = audit(p,tmp/'evidence/controls3',seen)
                require(not records[key]['audit_flags'], key+' '+records[key]['audit_flags'])
            if i==len(sources)-1:
                require(set(folders)==expected, 'Earlier archive mismatch')
        require(set(folders)-expected == {r['block']+'-blank' for r in plan}, 'Expected six diagnostic trials')
        hashes = driver_hashes(runner_uri)
        for original in sorted(plan,key=lambda r:(r['mission'],r['compaction'])):
            key = original['block']+'-blank'
            control = original['attempt_id']
            matched = control in expected
            # For unpaired runs use the same mission's other condition only to check the packet and checkout.
            ref = control if matched else next(r['attempt_id'] for r in plan
                      if r['mission']==original['mission'] and r['attempt_id'] in expected)
            r = verify(folders[key], folders[ref], original, matched, hashes, records[key], tables)
            prior = document(folders[control]/'summary.json') if matched else {}
            tables['comparisons'].append(comparison(r,prior))
        require({r['attempt_id'] for r in tables['comparisons'] if not r['matched']} ==
                {'B09-blank','B10-blank'}, 'Expected four matched runs')
        previous = [document(folders[k]/'summary.json') for k in sorted(expected)]
        out.mkdir(parents=True)
        for name,rows in tables.items():
            fields = list(dict.fromkeys(k for r in rows for k in r))
            if name=='comparisons':
                fields = [k for k in fields if k!='passed']+['passed']
            if not fields and name=='compactions':
                fields = 'attempt_id run_id worker_id role event_no elapsed_ms previous_input next_input'.split()
            write_table(out/(name+'.csv'),fields,rows)
        render(out,tables,previous)
        print(f'6 trials, 4 matched controls, 40 historical runs, {len(seen)} distinct sessions. See {out/"report.md"}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    parser.add_argument('archive',type=Path)
    parser.add_argument('--runner-uri',default=(ROOT/'runner').as_uri(),help='Original runner folder as a file URL')
    args = parser.parse_args()
    compare(args.output,args.archive,args.runner_uri)
