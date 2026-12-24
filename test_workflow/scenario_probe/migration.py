"""Verify the final M3 comparison, grouping like inputs and retaining all outcomes."""
from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
from compare import (HERE, ROOT, RESULTS, digest, document, driver_hashes, unpack, audit,
                     verify, require, write_table, comparison, clock, table)


def build(out,archive):
    groups=[('Codex','Full','B15-codex'),('V1.5','Full','B15-v15'),
            ('Codex','Empty','B15-blank'),('V1.5','Empty','B15-v15blank')]
    folders,valid,seen={}, {}, set()
    files=[RESULTS/d/'evidence.zip' for d in ('wave1','wave2','v1_5/mac','v1_5/pc','scenario_probe')]
    with TemporaryDirectory() as td:
        dest=Path(td)
        unpack(RESULTS/'wave0/calibration.zip',dest,controls=True)
        for i,z in enumerate([*files,archive]):
            unpack(z,dest/str(i))
            for f in (dest/str(i)).glob('B*/*/summary.json'):
                p=f.parent
                k=p.parent.name
                require(k not in folders and document(f)['attempt_id']==k and p.name==document(f)['run_id'],k)
                folders[k]=p
                valid[k]=audit(p,dest/'evidence/controls3',seen)
                require(not valid[k]['audit_flags'],k+' failed audit')
        require(len(folders)==47 and folders['B15-v15blank'].is_relative_to(dest/'5'),'Assignment set changed')
        src=folders['B15-v15blank']
        ref=folders['B15-v15']
        control=folders['B15-blank']
        plan=document(ref/'manifest.json')['row']
        receipt=document(src.parent/'followup.json')
        hashes=driver_hashes((ROOT/'runner').as_uri())
        require(receipt['prior']==ref.name and receipt['blankControl']==control.name,'Reference IDs changed')
        require(receipt['research']==digest((ROOT/'v1_5/research.md').read_bytes()),'Wrong V1.5 instructions')
        for field in ('driver','view','visible_hash'):
            require(document(control.parent/'followup.json')[field]==hashes[field],field)
        hashes['launcher']=digest((HERE/'v15.mjs').read_bytes())
        logs=defaultdict(list)
        row=verify(src,ref,plan,True,hashes,valid['B15-v15blank'],logs)
        require(logs['audit'][0]['empty_file_reads']>=1,'No recorded read')
        before=document(control/'manifest.json')
        after=document(src/'manifest.json')
        for key in ('hashes','app_hash','checkout','model','effort','limits','image','trigger','platform','cli','python'):
            require(after[key]==before[key],key)
        for key in ('ticket','delivery'):
            require(after['inputs'][key]==before['inputs'][key],key)
        rows={k:document(folders[k]/'summary.json') for _,_,k in groups}
        logs['comparisons']=[comparison(row,rows[prior]) for prior in ('B15-v15','B15-blank')]
        lines=['# Schema migration · V1.5 and plain Codex','',
               'Each row is one attempt on the same Windows host with default compaction, high effort, no repository map and the original Mac test service. The two empty-file runs shared the same owner request, starter, tools, budget and grader. Only V1.5 received its [research instructions](../../v1_5/research.md). Compare workflows within each file condition.','',
               '| Workflow | Scenario | Lead peak | Window | Team input | Output | Helpers | Time | Public | Hidden | Pass |',
               '| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: |']
        for name,scenario,k in groups:
            r=rows[k]
            a=valid[k]
            frac=r['main_peak_input_tokens']/r['main_window_tokens']
            def checks(phase):
                return f"{a[phase+'_passed']}/{a[phase+'_required']}" if phase+'_passed' in a else '—'
            lines.append(f"| {name} | {scenario} | {r['main_peak_input_tokens']:,} | {100*frac:.2f}% | "
                         f"{r['team_input_tokens']:,} | {r['team_output_tokens']:,} | {r['helpers_launched']} | "
                         f"{clock(r['wall_ms']/1000)} | {checks('public')} | {checks('hidden')} | "
                         f"{'✓' if r['one_shot_pass'] else '✗'} |")
            logs['four_runs'].append(dict(workflow=name,scenario=scenario,attempt_id=k,run_id=r['run_id'],
                lead_peak=r['main_peak_input_tokens'],peak_fraction=frac,team_input=r['team_input_tokens'],
                team_output=r['team_output_tokens'],wall_ms=r['wall_ms'],helpers=r['helpers_launched'],
                public=checks('public'),hidden=checks('hidden'),passed=r['one_shot_pass']))
        lines.extend(['','Public and hidden counts exclude the separate schema check and any added regressions. '
                      'All required checks count toward the verdict. Elapsed time has no weight. Different run times and single observations limit the conclusions.',
                      '', '[Four runs](four_runs.csv) · [V1.5 raw results](raw_results.csv) · [Audit](audit.csv) · '
                      '[Checks](checks.csv) · [Differences](comparisons.csv) · [Evidence](evidence.zip)',''])
        out.mkdir(parents=True,exist_ok=False)
        for name,entries in logs.items():
            if not entries:continue
            write_table(out/(name+'.csv'),list(dict.fromkeys(k for a in entries for k in a)),entries)
        (out/'report.md').write_text('\n'.join(lines),encoding='utf8')
        print('Verified',len(folders),'attempts across',len(seen),'sessions.')
        print('Report written to',out)


if __name__=='__main__':
    build(Path(sys.argv[1]),Path(sys.argv[2]))
