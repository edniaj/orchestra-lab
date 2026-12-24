"""Rebuild the V1.5 comparison from verified archives, keeping setup changes explicit."""
import csv
import hashlib
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0,str(ROOT))
from analyze_evidence import unpack, describe
from audit_wave import audit
from wave_report import document, table, write_table

METRICS = ['main_peak_input_tokens','team_input_tokens','cached_input_tokens','team_output_tokens',
           'wall_ms','helpers_launched','team_compactions','repeat_lines']


def require(ok,why):
    if not ok:
        raise ValueError(why)


def sha(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()


def result(root):
    return document(root/'summary.json')


def table_of(path,rows):
    write_table(path,list(dict.fromkeys(k for row in rows for k in row)),rows)


def compare(archives,out):
    # Both prior waves are required and retain their original assignment denominators.
    with TemporaryDirectory(prefix='v15-study-') as tmp:
        tmp=Path(tmp)
        unpack(ROOT/'results/wave0/calibration.zip',tmp,controls=True)
        for archive in (ROOT/'results/wave1/evidence.zip',ROOT/'results/wave2/evidence.zip',*archives):
            unpack(archive,tmp/'runs'/archive.parent.name)
        seen=set()
        folders={}
        audits=[]
        compacts=[]
        timings=[]
        workers=[]
        for f in (tmp/'runs').glob('*/B*/*/summary.json'):
            p=f.parent
            key=p.parent.name
            require(key not in folders,'Duplicate assignment '+key)
            folders[key]=p
            record=audit(p,tmp/'evidence/controls3',seen)
            require(not record['audit_flags'],'Audit flag '+key+' '+record['audit_flags'])
            if not key.endswith('-v15'):
                continue
            audits.append(record)
            events=[json.loads(line) for line in (p/'events.jsonl').read_bytes().splitlines()]
            w=table(p/'workers.csv')
            timings_row,charges=describe(p,events,w)
            timings.append(timings_row)
            compacts.extend(charges)
            workers.extend(dict(attempt_id=key,**entry) for entry in w)
            side=document(p.parent/'followup.json')
            manifest=document(p/'manifest.json')
            require(side['driver']==sha(HERE/'frozen-attempt.mjs') and side['plan']==sha(HERE/'plan.csv')
                    and side['launcher']==sha(HERE/'run.mjs') and side['row']==manifest['row']
                    and side['originalHashes']==manifest['hashes'],'Follow-up provenance mismatch')
            require(side['research']==sha(HERE/'research.md')==manifest['inputs']['research'],'Different research')
            require(all(x['root_map_loaded']=='false' for x in w),'Unexpected map')
            require(all(not e.get('inherited_instruction_count') and e.get('reasoning_effort')=='high'
                    for e in events if e['type']=='isolation'),'Session mismatch')
            require(not any(e['type']=='meter_issue' for e in events),'Usage flag')
            first=document(p/('lead-research-input.json' if key[:3] in ('B04','B08') else 'lead-input.json'))
            require((HERE/'research.md').read_text(encoding='utf8').strip() in first['prompt'],'Missing prompt')
            require('Repository instructions from AGENTS.md' not in first['instructions'],'Unexpected repo map')
        plan=table(HERE/'plan.csv')
        require({p['attempt_id'] for p in plan}=={a['attempt_id'] for a in audits},'Incomplete follow-up')
        out.mkdir(parents=True,exist_ok=False)
        summaries=[]
        pairs=[]
        display=[]
        for item in plan:
            key=item['attempt_id']
            r=result(folders[key])
            summaries.append(r)
            a=document(folders[key]/'manifest.json')
            require(a['platform']==item['host'] and r['mission']==item['mission']
                    and r['compaction']==item['compaction'],'Condition mismatch')
            for label in ('plain_codex','prior_v1','prior_guided_v1'):
                prior=item[label]
                if not prior:
                    continue
                c=result(folders[prior])
                b=document(folders[prior]/'manifest.json')
                for field in ('model','effort','limits','image','trigger','baseInstructions','node',
                              'platform','arch','cpu','host_memory_bytes','cli','python','app_hash','hashes'):
                    require(a[field]==b[field],field+' mismatch '+prior)
                for field in ('ticket','delivery'):
                    require(a['inputs'][field]==b['inputs'][field],field+' changed '+prior)
                for field in ('mission','compaction','handoffs','main_window_tokens'):
                    require(r[field]==c[field],field+' changed '+prior)
                guided=label=='prior_guided_v1'
                require((c['repo_setup']=='guided')==guided,'Setup mismatch '+prior)
                if not guided:
                    require(a['checkout']==b['checkout'],'Revision mismatch '+prior)
                for entry in (r,c):
                    require(not entry['protocol_deviation'] and entry['owner_interventions']==0 and
                            entry['status'] in ('verified','did_not_pass','input_token_limit','output_token_limit',
                                                'wall_limit','no_submission'),'Unusable assignment '+entry['attempt_id'])
                row=dict(attempt_id=key,run_id=r['run_id'],control=prior,control_run_id=c['run_id'],
                         mission=r['mission'],compaction=r['compaction'],comparison=label,
                         changed_setup=guided,passed=r['one_shot_pass'],control_passed=c['one_shot_pass'])
                for k in METRICS:
                    row[k]=r[k]
                    row['control_'+k]=c[k]
                    row['delta_'+k]=r[k]-c[k] if all(isinstance(x[k],int) for x in (r,c)) else None
                pairs.append(row)
                display.append((r,c,label))
        table_of(out/'audit.csv',audits)
        table_of(out/'workers.csv',workers)
        table_of(out/'timing.csv',timings)
        if compacts:
            table_of(out/'compactions.csv',compacts)
        table_of(out/'comparisons.csv',pairs)
        with (ROOT/'data/raw_results.csv').open(encoding='utf8') as f:
            fields=next(csv.reader(f))
        for r in summaries:
            r['events_path']=folders[r['attempt_id']].parent.name+'/'+r['run_id']+'/events.jsonl'
            r['manifest_path']=r['events_path'].replace('events.jsonl','manifest.json')
        write_table(out/'raw_results.csv',fields,summaries)
        print(len(audits),'V1.5 rows,',len(pairs),'matched pairs,',len(seen),'independent sessions across both studies')
        render(out,display,summaries)


def render(out,pairs,summaries):
    lines=['# V1.5 follow-up', '',
           f"**{sum(r['one_shot_pass'] for r in summaries)}/{len(summaries)} verified** on four distinct tasks. "
           'Downloads appears twice because the lead used both compaction settings. '
           'Each row used the earlier ticket, common specification, grading and host. '
           'The new attempts ran later under different concurrent load.', '',
           '[Original prompt](../../research/v1.md) · [V1.5 prompt](../../v1_5/research.md) · '
           '[Raw results](raw_results.csv) · [Full pair data](comparisons.csv) · [Audit](audit.csv)', '']
    for name,title in [('prior_v1','V1.5 versus V1 without a map'),('plain_codex','V1.5 versus plain Codex'),
                       ('prior_guided_v1','V1.5 versus V1 with a map')]:
        lines+=['## '+title,'']
        if name=='prior_guided_v1':
            lines+=['These comparisons change the research instructions and remove the map. '
                    'Order edits and schema migration have no guided V1 run.', '']
        if name=='prior_v1':
            lines+=['The report case had a guided V1 run only. The migration had no V1 run. '
                    'Several prompt clauses changed together. This cannot attribute an effect to one engineer.', '']
        lines+=['Each cell shows **V1.5 / earlier run**. Peak is the largest lead request, '
                'team input includes cached history and seconds include verification.', '',
                '| Task | Compaction | Peak tokens | Team input | Output | Seconds | Pass |',
                '| --- | --- | ---: | ---: | ---: | ---: | ---: |']
        for r,c,key in pairs:
            if key!=name:
                continue
            task={'M1':'Order edits','M2':'Sales reports','M3':'Schema migration','M4':'Downloads'}[r['mission']]
            def values(field,formatting):
                return ' / '.join(formatting(row[field]) for row in (r,c))
            def tokens(k):return values(k,lambda n:f'{n:,}')
            lines.append('| '+' | '.join([task,r['compaction'].split('_')[0],
                        tokens('main_peak_input_tokens'),tokens('team_input_tokens'),tokens('team_output_tokens'),
                        values('wall_ms',lambda n:f'{n/1000:.1f}'),
                        values('one_shot_pass',lambda v:'Yes' if v else 'No')])+' |')
        lines.append('')
    (out/'report.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    if len(sys.argv)!=4:
        raise SystemExit('compare.py OUTPUT_DIR MAC_ARCHIVE PC_ARCHIVE')
    compare([Path(p) for p in sys.argv[2:]],Path(sys.argv[1]))
