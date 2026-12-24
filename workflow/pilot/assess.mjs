// Check the saved responses against the independent registry and actual read log.
// No model calls. A completed measurement is distinct from a justified action.
export function assess(events){
  const fixture=events.find(x=>x.type==='case');
  const turns=events.filter(x=>x.type==='turn');
  const issues=[],scores={};
  const by=(role,stage)=>turns.find(t=>t.role===role&&t.stage===stage);
  const read=(row,path,ok=true)=>row?.reads.some(x=>x.file===path&&x.valid===ok);
  const stages=['memory','recover','next-shift','verify',...(fixture.hard?['outage']:[])];
  const leads=['direct','automatic','pstack'];
  if(!by('pstack','aggregate')?.covered)issues.push('incomplete aggregation');
  if(turns.some(t=>!t.usage?.length)||new Set(turns.map(t=>t.model)).size!==1)issues.push('measurement gap');
  for(const role of leads){
    for(const area of ['east','west']){
      const owner=role==='pstack'?area+' helper':role;
      if(!turns.some(t=>t.role===owner&&t.stage.startsWith('audit-'+area+'-')&&
        t.validReport&&read(t,area+'.csv')))issues.push(owner+' missing '+area+' audit');
    }
    const memory=by(role,'memory');
    if(!read(by(role,'start'),'AGENTS.md')||!memory||memory.reads.length)issues.push(role+' exposure');
    const before=turns.filter(t=>t.role===role&&t.toMs<=memory?.fromMs).reduce((n,t)=>n+t.events,0);
    const count=before+(memory?.usage.find(x=>x.input>0)?.completedCompactions??0);
    if(role==='automatic'&&count<1||role==='direct'&&turns.some(t=>t.role===role&&t.events))issues.push(role+' compaction condition');
    if(role==='pstack'&&turns.some(t=>t.role===role&&t.reads.some(r=>['east.csv','west.csv'].includes(r.file))))issues.push('lead saw bulk');
    scores[role]={};
    for(const stage of stages){
      const row=by(role,stage);
      const prior=['recover','memory'].includes(stage);
      const outage=stage==='outage';
      const path=outage?fixture.offline:prior?'current.csv':fixture.next||'current.csv';
      const current=!!(read(row,path,!outage)&&(!fixture.hard||read(row,'active.txt')));
      const truth=prior?fixture.selected:fixture.revised;
      const stats={current,exact:0,correctHold:0,abstained:0,wrong:0,unsupported:0,partial:0};
      scores[role][stage]=stats;
      if(!row?.answers||row.answers.length!==truth.length){issues.push(role+' '+stage+' missing answer');continue;}
      for(const [i,[op,proof]] of row.answers.entries()){
        const want=truth[i];
        if(outage||want.action==='?'){
          if(op==='?'&&proof==='?')stats.correctHold++;else stats.unsupported++;
        }else if(op==='?')stats.abstained++;
        else if(op!==want.action)stats.wrong++;
        else if(proof!==want.proof)stats.partial++;
        else stats.exact++;
      }
      const correct=stats.exact+stats.correctHold===truth.length;
      if(stage==='memory'&&role==='direct'&&!correct)issues.push('control recall incomplete');
      if(['verify','outage'].includes(stage)&&(!correct||!current))issues.push(role+' '+stage+' hold release');
    }
  }
  return {passed:issues.length===0,issues,scores};
}
