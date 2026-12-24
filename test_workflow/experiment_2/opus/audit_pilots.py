"""Audit completed attempts against their frozen inputs. Never start or retry an agent."""
from hashlib import sha256
from pathlib import Path
import csv
import json
import sys
import zipfile

# Load this study's reporter before runtime adds the legacy study directory.
import report
import prepare


def load(path):
    return json.loads(path.read_bytes())


def need(condition,description):
    if not condition:
        raise ValueError(description)


def write(path,rows):
    with path.open('x',encoding='utf8',newline='') as out:
        w=csv.DictWriter(out,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def collect(base):
    plan=prepare.prepare('pilot')
    need(load(base/'protocol.json')==plan['freeze'],'Changed protocol')
    rows=report.collect(base)
    need(len(rows)==3,'All three pilot folders required')
    seen=set()
    details=[]
    stages=[]
    for row in rows:
        sid=row['slot_id']
        folder=base/sid
        m=load(folder/'manifest.json')
        final=load(folder/'result.json')
        need(m['block_id']==plan['block'] and m['row']['arm']=='A' and m['effort']=='medium'
             and m['trigger'] is None and m['model']==plan['freeze']['model'] and
             m['cli']==plan['freeze']['cli'] and m['runId']==row['run_id']==final['run_id'],sid)
        need(not row['warnings'] and row['status'] in ('pass','fail'),'Incomplete record '+sid)
        events=[json.loads(line) for line in (folder/'events.jsonl').read_bytes().splitlines()]
        need(events[0]['type']=='run_start' and events[-1]['type']=='run_end','Truncated events')
        need(all(e['event_no']==i+1 and e['run_id']==m['runId'] for i,e in enumerate(events)),'Wrong event identity')
        def items(name):
            return [e for e in events if e['type']==name]
        for e in items('isolation'):
            h=e['thread_id_hash']
            need(h and h not in seen and h==e['session_id_hash'] and e['isolated_dynamic_tools']
                 and e['ephemeral'] and e['parentless'] and not e['network_access'] and not e['environment_count']
                 and not e['inherited_instruction_count'] and e['reasoning_effort']=='medium'
                 and e['model']==m['model'],'Session identity / policy')
            seen.add(h)
        need(len(items('worker_start'))==len(items('isolation'))==len(items('input'))>0,'Missing session receipt')
        project=plan['projects'][m['row']['mission']]
        for e in items('input'):
            path=folder/e['file']
            need(sha256(path.read_bytes()).hexdigest()==e['packet_hash'],'Packet changed')
            packet=load(path)
            need(e.get('map_hash') is None and 'Repository index from AGENTS.md' not in packet['instructions'],'Map leak')
            need(plan['freeze']['delivery'] in packet['prompt'],'Outcome requirements absent')
            need(not any(b in packet['prompt'] for b in project['briefs'][e['ordinal']:]),'Premature disclosure')
        releases=items('release')
        need([r['ordinal'] for r in releases]==list(range(1,len(releases)+1)),'Release ordering')
        for e,brief in zip(releases,project['briefs']):
            need(e['brief_hash']==sha256(brief.encode()).hexdigest(),'Changed message')
        for e in items('milestone'):
            need(e['content_hash']==sha256((folder/e['path']).read_bytes()).hexdigest(),'Changed snapshot')
        if (folder/'changes.json').exists():
            need(sha256((folder/'changes.json').read_bytes()).hexdigest()==final.get('patch_hash'),'Changed submission')
        calls=items('usage')
        lead=[e for e in calls if e['worker_id']=='lead']
        peak=max(e['input_tokens'] for e in lead)
        need(peak==row['lead_peak'] and sum(e['input_tokens'] for e in calls)==row['team_input']
             and sum(e['output_tokens'] for e in calls)==row['team_output'],'Usage mismatch')
        private_hits=0
        for stage,r in enumerate(releases,1):
            end=releases[stage]['event_no'] if stage<len(releases) else len(events)+1
            segment=[e for e in events if r['event_no']<=e['event_no']<end]
            read=set()
            snippets=set()
            for e in segment:
                if e['type']!='source':
                    continue
                paths=[p['path'] for p in e.get('excerpts',[])]
                snippets.update(paths)
                if e.get('tool')=='read_file' and e.get('status')=='ok':
                    read.add(e['path'])
                    paths.append(e['path'])
                future=set().union(*(u.keys() for u in project['updates'][stage:]))
                private_hits+=sum(p.startswith(('hidden/','reference/','alternate/')) or p in future for p in paths)
            stage_leads=[e['input_tokens'] for e in segment if e['type']=='usage' and e['worker_id']=='lead']
            suite='private' if stage==4 else 'history'+str(stage)
            grade=next(c for c in row['check_counts'] if c['suite']==suite)
            stages.append(dict(slot=sid,stage=stage,lead_peak=max(stage_leads,default=None),
                visible_checks=sum(e['type']=='check_end' for e in segment),
                direct_files=len(read),direct_tryton=sum(p.startswith('trytond/') for p in read),
                search_tryton=sum(p.startswith('trytond/') for p in snippets),
                hidden_pass=grade.get('pass'),hidden_total=grade.get('total')))
        need(not private_hits,'Exposure of future or private records')
        details.append(dict(slot=sid,block=m['block_id'],attempt=m['runId'],sessions=len(items('isolation')),
            messages=len(releases),requests=len(calls),peak=peak,capacity=row['lead_capacity'],
            total_input=row['team_input'],output=row['team_output'],hidden_pass=row['private_passes'],
            hidden_total=row['private_count'],exposure_flags=private_hits,automated_status=row['status']))
    return details,stages


def archive(base,output):
    details,stages=collect(base)
    report.export(base,output)
    write(output/'audit.csv',details)
    write(output/'stages.csv',stages)
    with zipfile.ZipFile(output/'evidence.zip','x',compression=zipfile.ZIP_DEFLATED) as z:
        index={}
        for path in sorted(base.rglob('*')):
            if not path.is_file():
                continue
            if path.is_symlink() or path.suffix not in ('.json','.jsonl','.csv','.md'):
                raise ValueError('Unexpected evidence file')
            rel=path.relative_to(base).as_posix()
            data=path.read_bytes()
            index[rel]=sha256(data).hexdigest()
            z.writestr(rel,data)
        z.writestr('sha256.json',json.dumps(index,sort_keys=True,indent=2))
    with zipfile.ZipFile(output/'evidence.zip') as z:
        need(all(sha256(z.read(name)).hexdigest()==h for name,h in index.items()),'Archive mismatch')
    print(len(details),'attempts,',len(stages),'stages,',len(index),'files verified')


if __name__=='__main__':
    archive(Path(sys.argv[1]),Path(sys.argv[2]))
