// Only the launcher polls the existing CLI session. No billing methods, keys or account details.
import {spawn} from 'node:child_process';
import {createInterface} from 'node:readline';
import {join,resolve} from 'node:path';
import {existsSync,mkdirSync,appendFileSync} from 'node:fs';

import {pathToFileURL} from 'node:url';

async function rpc(codex,fn) {
  const env=Object.fromEntries(Object.entries(process.env).filter(([name])=>
    /^(PATH|PATHEXT|HOME|USERPROFILE|SYSTEMROOT|WINDIR|PROGRAMDATA|APPDATA|LOCALAPPDATA|TMP|TMPDIR|TEMP|LANG|LC_ALL|CODEX_HOME|XDG_CONFIG_HOME|XDG_CACHE_HOME|XDG_STATE_HOME)$/i.test(name)));
  const child=spawn(codex,['app-server','--stdio'],{cwd:import.meta.dirname,shell:false,env,windowsHide:true,stdio:['pipe','pipe','ignore']});
  const lines=createInterface({input:child.stdout});let seq=0, pending;
  function error() { pending?.reject(new Error('Account status unavailable')); }
  child.on('error',error);child.once('exit',error);child.stdin.on('error',error);
  lines.on('line',line=>{
    try {
      const msg=JSON.parse(line);
      if(pending && msg.id===pending.id && !msg.method){
        if(msg.error) error(); else pending.resolve(msg.result);
      }
    } catch { error(); }
  });
  const send=obj=>child.stdin.write(JSON.stringify(obj)+'\n');
  async function call(method,params){
    pending={...Promise.withResolvers(),id:++seq};
    const timer=setTimeout(error,25000);
    try{send({method,id:seq,...params && {params}});return await pending.promise}
    finally{clearTimeout(timer);pending=null}
  }
  try{
    await call('initialize',{clientInfo:{name:'orchestra_capacity',version:'1.0.0'},capabilities:{experimentalApi:true}});
    send({method:'initialized'});
    const auth=await call('account/read',{refreshToken:false});
    if(auth?.account?.type!=='chatgpt') throw new Error('Expected the authorized ChatGPT account');
    return await fn(call);
  }finally{lines.close();child.stdin.end();child.kill()}
}

export function status(data){
  const raw=data.rateLimitsByLimitId?.codex ?? data.rateLimits;
  const windows=[raw?.primary,raw?.secondary].filter(x=>Number.isFinite(x?.usedPercent)).map(x=>({
    percent:x.usedPercent,minutes:x.windowDurationMins??null,reset:x.resetsAt??null}));
  return {windows,earned:data.rateLimitResetCredits?.availableCount??null,
    reached:raw?.rateLimitReachedType??null,blocked:windows.some(x=>x.percent>=100)};
}
export async function readQuota(codex){return rpc(codex,async q=>status(await q('account/rateLimits/read')))}

// Public archive only reports the current allowance.
export async function checkAllowance(query) {return status(await query("account/rateLimits/read"))}
export const allowanceDir=join(process.env.LOCALAPPDATA,'orchestra-2412','workflow-v4-allowance');
export async function watch(codex){
  mkdirSync(allowanceDir,{recursive:true});
  const end=Date.now()+3*60*60*1000;
  const stopped=()=>existsSync(join(allowanceDir,'stop'))||Date.now()>end;
  let last='';
  while(!stopped()){
    try{
      const v=await rpc(codex,q=>checkAllowance(q,allowanceDir));
      const data=JSON.stringify(v);
      if(data!==last){
        const event=JSON.stringify({at:new Date().toISOString(),...v});
        appendFileSync(join(allowanceDir,'history.jsonl'),event+'\n');
        console.log(event);last=data;
      }
      if(existsSync(join(allowanceDir,'receipt.json')))return;
    }catch{console.log('Account status temporarily unavailable');}
    for(let i=0; i<25 && !stopped();i++)await new Promise(r=>setTimeout(r,1000));
  }
}
if(process.argv[1] && pathToFileURL(resolve(process.argv[1])).href===import.meta.url){
  if(process.argv[3]==='--watch')await watch(process.argv[2]);
  else console.log(JSON.stringify(await readQuota(process.argv[2])));
}
