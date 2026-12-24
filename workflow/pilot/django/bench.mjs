// Run an entire block in its own app-server process. Flush each event for interrupted-run audits.
import {spawn} from 'node:child_process';
import {createInterface} from 'node:readline';
import {appendFileSync,writeFileSync,readFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import {plan} from './run.mjs';
import {sha} from './source.mjs';
const root=fileURLToPath(new URL('.',import.meta.url));
const protocol=sha(readFileSync(root+'protocol.md'));
const path=i=>root+'block-'+i+'.jsonl';
if(process.argv[2]==='collect'){
  const runs=plan.map((_,i)=>{
    const [head,...events]=readFileSync(path(i),'utf8').trim().split(/\r?\n/).map(JSON.parse);
    const tail=events.at(-1)?.type==='exit'?events.pop():{exit:1,interrupted:true};
    return {...head,...tail,events};
  });
  writeFileSync(root+'records.json',JSON.stringify({runs},null,1)+'\n');
}else{
  if(process.argv[2]!=='--live'||!process.argv[3]||!process.argv[4])throw Error('Use --live <corpus.json> <block ids, comma separated> or collect');
  for(const i of process.argv[4].split(',').map(Number)){
    const [task,condition]=plan[i];
    const start=new Date().toISOString();
    writeFileSync(path(i),JSON.stringify({id:'django-'+i,task,condition,protocol,start})+'\n',{flag:'wx'});
    const p=spawn(process.execPath,[resolve(root,'../../../verify/compaction.mjs'),'stress','--live','--django',resolve(process.argv[3]),String(i)],{windowsHide:true,stdio:['ignore','pipe','pipe']});
    const closed=new Promise(r=>p.once('close',r));
    let notices=0,cli='';
    p.stderr.on('data',d=>{notices+=String(d).match(/Reconnecting/g)?.length||0; if(!String(d).startsWith('thread '))process.stderr.write(String(d).slice(0,280))});
    for await (const line of createInterface({input:p.stdout})){
      if(line.startsWith('codex-cli'))cli=line;
      if(!line.startsWith('{'))continue;
      const event=JSON.parse(line);
      appendFileSync(path(i),line+'\n');
      console.log(i,event.type,event.role||task,event.reads?.length,event.events);
    }
    const exit=await closed;
    appendFileSync(path(i),JSON.stringify({type:'exit',exit,cli,notices,end:new Date().toISOString()})+'\n');
    if(exit)process.exitCode=1;
  }
}
