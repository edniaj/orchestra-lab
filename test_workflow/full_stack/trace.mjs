// Supplement to the locked scoreboard. Read only completed records. No host or model calls.
import {existsSync,readFileSync,writeFileSync,renameSync} from 'node:fs';
import {join} from 'node:path';
const root=join(import.meta.dirname,'results');
const read=f=>readFileSync(join(root,f),'utf8');
const json=f=>JSON.parse(read(f));
const lines=f=>read(f).split(/\r?\n/).filter(Boolean).map(JSON.parse);
const unique=xs=>[...new Set(xs.filter(Boolean))];
const add=(rows,k)=>rows.reduce((sum,r)=>sum+r[k],0);
const tally=(rows,k)=>rows.filter(r=>r.kind===k).length;

function save(file,rows){
  if(!rows.length)return;
  const field=v=>v==null?'':typeof v==='string'?'"'+v.replaceAll('"','""')+'"':String(v);
  const fields=Object.keys(rows[0]);
  const table=[fields.join(','),...rows.map(r=>fields.map(k=>field(r[k])).join(','))];
  const path=join(root,file),temp=path+'.'+process.pid+'.tmp';
  writeFileSync(temp,table.join('\n')+'\n');renameSync(temp,path);
}

export function observations(slot,events,checks){
  const tools=events.filter(e=>e.tool), calls=events.filter(e=>e.kind==='usage');
  const native=slot.endsWith('-pstack'), init=events.find(e=>e.kind==='init');
  const summary=events.findLast(e=>e.kind==='result');
  const helpers=events.filter(e=>e.kind==='helper');
  const roles=events.filter(e=>e.role && e.workerId);
  const books=events.filter(e=>e.kind==='playbook'||e.kind==='helper-playbook');
  const reads=events.filter(e=>e.kind==='plugin-read');
  const write=tools.find(e=>!e.failed&&/^(edit_file|write_file|delete_file)$/.test(e.tool));
  const keys=unique([...roles.map(r=>r.workerId),...calls.map(r=>r.worker)]);
  const workers=keys.map((key,i)=>{
    const part=calls.filter(c=>c.worker===key);
    const peak=part.reduce((p,c)=>!p||p.input<c.input?c:p,null);
    const model=peak?.model, window=peak?.window??summary?.modelUsage?.[model]?.contextWindow;
    const role=roles.find(r=>r.workerId===key)?.role??(key==='lead'?'lead':'helper');
    return {slot,worker:native&&key!=='lead'?'helper-'+(i+1):key,role,model,
      source:native?'stream estimate':'usage events',peak_input:peak?.input,window,
      peak_pct:window?(100*peak.input/window).toFixed(2):null,
      input:part.length?add(part,'input'):null,cached:part.length?add(part,'cached'):null,
      output:!native&&part.length?add(part,'output'):null,
      compactions:events.filter(e=>e.worker===key&&e.kind==='compaction').length};
  });
  const probes=roles.filter(r=>r.role==='researcher');
  const testCounts=checks?checks.filter(r=>r.code===0).length:null;
  const row={slot,observed_models:unique(calls.map(c=>c.model)).join(' | '),
    observed_workers:keys.length,observed_sessions:tally(events,'isolation')||null,
    researchers:native?null:probes.length,builders:native?null:roles.filter(r=>/^build/.test(r.role)).length,
    verifiers:native?null:roles.filter(r=>r.role==='verify').length,
    project_calls:tools.length,failed_calls:tools.filter(e=>e.failed).length,
    first_write_ms:write?.ms,public_check_invocations:checks?.length,green_invocations:testCounts,
    native_plugin:native?init?.plugins?.includes('pstack'):null,
    native_adapter_read:native?reads.some(e=>e.file==='docs/harness/claude-code.md'):null,
    native_read_requests:native?events.filter(e=>e.kind==='tool'&&e.name==='Read').length:null,
    native_plugin_reads:native?reads.length:null,native_files:unique(reads.map(e=>e.file)).join(' | '),
    native_lead_playbooks:unique(books.filter(e=>e.worker==='lead').map(e=>e.file)).join(' | '),
    native_helper_playbooks:unique(books.filter(e=>e.worker!=='lead').map(e=>e.file)).join(' | '),
    first_book_before_first_write:write&&books.length?events.indexOf(books[0])<events.indexOf(write):null,
    native_helper_requests:native?helpers.length:null,over_helper_limit:native?helpers.some(e=>e.over_limit):null,
    native_permissions_denied:summary?.denied?.length,api_errors:tally(events,'api-error'),
    compactions:tally(events,'compaction')};
  return {workers,row};
}

if(import.meta.main){
  const protocol=json('protocol.json'),workers=[],rows=[];
  for(const {id} of protocol.packages)for(const arm of protocol.arms){
    const slot=id+'-'+arm;
    if(!existsSync(join(root,slot,'result.json'))) continue;
    const checks=slot+'/checks.jsonl',events=slot+'/events.jsonl';
    if(!existsSync(join(root,events))){console.warn('No events for '+slot);continue}
    const out=observations(slot,lines(events),existsSync(join(root,checks))?lines(checks):null);
    rows.push(out.row);workers.push(...out.workers);
  }
  save('activity.csv',rows);save('windows.csv',workers);
  console.log(rows.length+' completed attempts with events, '+workers.length+' observed worker IDs.');
}
