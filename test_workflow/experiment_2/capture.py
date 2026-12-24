"""Export calibration and measurement receipts after all four trials finish. Offline only."""
import hashlib
import json
from pathlib import Path
import sys
from zipfile import ZipFile, ZIP_DEFLATED
import report


def capture(study, out, model):
    src = study/'trials'/('model-'+model)
    ids = [r['attempt_id'] for r in report.table(report.ROOT/'calibration.csv')]
    if len(ids)!=4 or not all((src/k/'result.json').exists() for k in ids):
        raise ValueError('Wait for all four calibration results')
    events = [json.loads(line) for line in (src/'queue-calibration/schedule.jsonl').read_bytes().splitlines()]
    if not any(x['event']=='summary' for x in events):
        raise ValueError('Wait for queue shutdown')
    if any(src.glob('R?-*')):
        raise ValueError('Export from the calibration-only directory')
    report.collect(src,out)
    outcomes = report.table(out/'raw_results.csv')
    stages = report.table(out/'stages.csv')
    flags = report.table(out/'audit_flags.csv')
    capacity = report.load(study/'capacity.json')
    rows = []
    for n in capacity['summary']:
        rows.append(dict(lanes=n['count'],checks=3*n['count'],per_second=n['rate'],
                         median_ms=n['median_ms'],p95_ms=n['p95_ms']))
    report.write(out/'grading_capacity.csv',rows)
    # Exclude working directories, Python runtime binaries and host environment files.
    files=[study/'capacity.json',*sorted((study/'controls').rglob('*.json'))]
    for key in ids+['queue-calibration']:
        files.extend(sorted(p for p in (src/key).iterdir() if p.is_file() and
                     p.suffix in {'.json','.jsonl','.md','.log','.csv'}))
    with ZipFile(out/'evidence.zip','x',ZIP_DEFLATED,compresslevel=6) as archive:
        hashes=[]
        for p in files:
            if not p.resolve().is_relative_to(study.resolve()) or p.is_symlink():
                raise ValueError('Unexpected evidence path')
            name=p.relative_to(study).as_posix()
            contents=p.read_bytes()
            hashes.append(hashlib.sha256(contents).hexdigest()+'  '+name)
            archive.writestr(name,contents)
        archive.writestr('SHA256SUMS','\n'.join(hashes)+'\n')
    with ZipFile(out/'evidence.zip') as z:
        for s in z.read('SHA256SUMS').decode().splitlines():
            h,k=s.split('  ',1)
            if hashlib.sha256(z.read(k)).hexdigest()!=h: raise ValueError(k)
    def check_counts(key, phase):
        expected=report.load(study/'controls/C1/controls.json')[phase]
        actual=[x for x in report.table(out/'checks.csv') if x['attempt_id']==key and x['phase']==phase]
        passed=sum([x['check_status'] for x in actual if x['check_id']==k]==['pass'] for k in expected)
        return f'{passed}/{len(expected)}' if actual else '—'
    qualify=sum(r['calibration_qualified']=='True' for r in outcomes)
    delivered=sum(r['passed']=='1' for r in outcomes)
    txt=['# Experiment 2 · Jetty Supply calibration','',
        f'**{qualify}/4 qualified for context pressure. {delivered}/4 delivered a passing release.** '
        f'The offline audit flagged {len(flags)} attempt(s). '+('The scored phase requires four qualifying runs.' if qualify<4 else 'All four met the predeclared pressure criteria.'),'',
        f'Plain Codex, {model}, default compaction, no map, no scenario file. Two independent attempts per effort on the same product. Each had four successive owner requests.','',
        '[Explore the four context traces](window.html) · [Workload and freight rule review](findings.md)','',
        '## Delivery results','',
        '| Effort | Run | Lead peak | Team input | Team output | Compactions | Time | Public | Hidden | Pass |',
        '| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: |']
    pressure=[]
    for r in outcomes:
        key=r['attempt_id']
        if not r['status'] or r['eligible']!='True':
            txt.append(f"| {r['effort']} | {r['replicate']} | — | — | — | — | — | — | — | See audit |")
            continue
        name=f"| {r['effort'].capitalize()} | {r['replicate']} |"
        t=round(float(r['wall_ms'])/1000)
        txt.append(f"{name} {float(r['peak_percent']):.2f}% | {int(r['team_input_tokens']):,} | "
                   f"{int(r['team_output_tokens']):,} | {r['team_compactions']} | {t//60}m {t%60:02}s | "
                   f"{check_counts(key,'public')} | {check_counts(key,'hidden')} | {'✓' if r['passed']=='1' else '✗'} |")
        records=[s for s in stages if s['attempt_id']==key]
        by_step={s['request']:s for s in records}
        peak=[by_step.get(str(i),{}).get('peak_percent') for i in range(1,5)]
        checked=sum(s['checked_current_revision']=='True' and s['integrated_change']=='True' for s in records)
        pressure.append(name+' '+' | '.join(f'{float(p):.2f}%' if p else '—' for p in peak)+
                        f" | {r['lead_readings_over_30_pct']} | {checked}/4 | {'✓' if r['calibration_qualified']=='True' else '✗'} |")
    txt.extend(['','Public and hidden counts use the original test methods. The final pass also requires a design and passing added regression coverage. Team input includes repeated and cached history. Elapsed time has no scoring weight.','',
        '## Peak lead window by request','',
        '| Effort | Run | Dispatch | Scanners | Credits | Freight | Requests ≥30% | Changed and checked | Qualifies |',
        '| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: |',*pressure,'',
        'Each trial needs a lead peak of at least 40% and five or more lead requests at or above 30%, plus four changed and checked milestones and a complete delivery record. A milestone check can fail. The pressure criterion measures workload. Only the final grade measures delivery.','',
        '## Windows check throughput','',
        '| Concurrent checks | Checks per second | Median elapsed | 95th percentile |',
        '| ---: | ---: | ---: | ---: |'])
    for n in rows:
        txt.append(f"| {n['lanes']} | {n['per_second']:.2f} | {n['median_ms']/1000:.2f}s | {n['p95_ms']/1000:.2f}s |")
    txt.extend(['','Three timed batches per setting, each running the same C1 public checks, with a separate warm-up. Measurements overlap the four calibration leads. The highest tested local rate does not establish the optimal number of concurrent Codex sessions.','',
                '[Run CSV](raw_results.csv) · [Per-request measurements](stages.csv) · [Checks](checks.csv) · [Capacity](grading_capacity.csv) · [Audit](audit_flags.csv) · [Evidence archive](evidence.zip)',''])
    (out/'README.md').write_text('\n'.join(txt),encoding='utf8')
    print(f'{qualify}/4 qualified, {delivered}/4 verified. Report written to {out}.')


if __name__=='__main__':
    if len(sys.argv)!=4:
        raise SystemExit('capture.py STUDY NEW_REPORT_FOLDER MODEL')
    capture(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3])
