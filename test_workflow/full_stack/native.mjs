import {mkdtempDisposable} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {execFileSync,spawn} from 'node:child_process';
import {createInterface} from 'node:readline';
import {openBridge} from './bridge.mjs';

import {materializePlugin} from './claude-pack.mjs';
const env=()=>Object.fromEntries(Object.entries(process.env).filter(([key])=>
  /^(PATH|HOME|USERPROFILE|SYSTEMROOT|WINDIR|COMSPEC|APPDATA|LOCALAPPDATA|PROGRAMDATA|TMP|TEMP|TMPDIR|LANG|PATHEXT|PROGRAMFILES|PROGRAMFILES\(X86\))$/i.test(key)));

export function auth(cli) {
  const account=JSON.parse(execFileSync(cli,['auth','status','--json'],{windowsHide:true,cwd:tmpdir(),encoding:'utf8',env:env()}));
  if(!account.loggedIn || account.authMethod!=='claude.ai' || account.subscriptionType!=='max')
    throw Error('Expected signed-in Claude Max, stopping before inference');
}

export async function native({cli,tools,call,prompt,signal,log,onComplete,model='claude-opus-5-6'}) {
  signal.throwIfAborted();
  auth(cli);
  await using tmp=await mkdtempDisposable(join(tmpdir(),'ps-run-'));
  const cwd=tmp.path, plugin=join(cwd,'pstack');
  await materializePlugin(plugin);
  const {config,close}=await openBridge({signal,tools,call});
  try {
    const guide=[
      'This is a private local software task. Read pstack/docs/harness/claude-code.md for the plugin tool mapping. Use only this installed pstack and the supplied project tools. No external actions.',
      'The application lives exclusively in mcp__project tools. Use those for ALL project reads, searches, edits and checks. Native Read is for the bundled plugin files only. Your local working directory contains just the plugin at '+plugin+'.',
      'Pass that path, the project tool names and these limits to all helpers. Use Agent for delegation. Use the current Opus model for all helpers and request medium effort. This overrides the native model and effort defaults. Disclose any substitution. Use at most three simultaneous helpers. Confirm actual changes through the project tools.',
      'Do not attempt shell, external network, authentication, billing, or repository publishing. If a tool is unavailable report it. Deliver one final report in this session.'
    ].join('\n');
    const builtin='Read,Agent,Skill,TodoWrite,TaskCreate,TaskUpdate,TaskGet,TaskList';
    const args=['-p','--model',model,'--effort','medium','--restricted','--no-chrome','--no-session-persistence',
      '--permission-mode','dontAsk','--permission-prompts','none','--setting-sources','','--plugin-dir',plugin,
      '--strict-mcp-config','--mcp-config',JSON.stringify(config),'--tools',builtin,'--allowedTools',builtin.replace('Read,','Read(./pstack/**),')+',mcp__project',
      '--output-format','stream-json','--verbose','--append-system-prompt',guide];
    const child=spawn(cli,args,{cwd,env:env(),windowsHide:true,stdio:'pipe',signal});
    const exit=new Promise((ok,fail)=>{child.once('error',fail);child.once('close',ok)});
    exit.catch(()=>{});
    let err='',result,init,playbook=false;
    child.stderr.on('data',chunk=>{if(err.length<450)err+=chunk.toString().slice(0,450)});
    const lines=createInterface({input:child.stdout,crlfDelay:Infinity});
    child.stdin.on('error',()=>{});
    child.stdin.end('/pstack:poteto-mode '+prompt);
    const ids=new Map(), reads=new Map(), agents=new Set();
    try {
      for await(const line of lines) {
        if (!line.trim())continue;
        let e;
        try{e=JSON.parse(line)}catch{throw Error('Unexpected native output')}
        const worker=e.parent_tool_use_id||'lead';
        if(e.type==='system'&&e.subtype==='init'){
          init={model:e.model,plugins:e.plugins?.map(p=>p.name),mcp:e.mcp_servers,tools:e.tools,
            router:e.slash_commands?.filter(c=>c.includes('poteto-mode')),auth:e.apiKeySource};
          log({kind:'init',...init});
          if(init.model!==model||!init.router?.length||!init.plugins?.includes('pstack')||!init.mcp?.some(m=>m.name==='project'&&m.status==='connected'))
            throw Error('pstack plugin or project tools unavailable at initialization');
        }
        if(e.type==='system'&&e.subtype==='compact_boundary')log({kind:'compaction',worker});
        if(e.type==='assistant') {
          const m=e.message;
          if(m?.usage && m.id && (!ids.has(m.id)||ids.get(m.id)<m.usage.output_tokens)) {
            const u=m.usage;
            const prior=ids.get(m.id);
            ids.set(m.id,u.output_tokens);
            log({kind:'usage',worker,model:m.model,input:prior===undefined?u.input_tokens+(u.cache_read_input_tokens??0)+(u.cache_creation_input_tokens??0):0,
              cached:prior===undefined?(u.cache_read_input_tokens??0):0,output:u.output_tokens-(prior||0)});
          }
          for(const block of m?.content||[])if(block.type==='tool_use'){
            const f=String(block.input?.file_path||'').replaceAll('\\','/').split('/pstack/').at(-1).replace(/^(?:\.\/)?pstack\//,'');
            if(block.name==='Read'&&/^(?:skills|docs|agents)\//.test(f))
              reads.set(block.id,{file:f,worker,offset:block.input.offset??1,limit:block.input.limit});
            if(['Task','Agent'].includes(block.name)) {
              agents.add(block.id);
              log({kind:'helper',worker,concurrency:agents.size,requestedModel:block.input?.model,
                requestedEffort:block.input?.effort,over_limit:agents.size>3});
            }
            log({kind:'tool',worker,name:block.name,file:block.name==='Read'?f.slice(-120):undefined,agent:block.input?.subagent_type});
          }
          if(e.error)log({kind:'api-error',error:e.error});
        }
        if(e.type==='user'&&Array.isArray(e.message?.content))for(const item of e.message.content){
          if(item.type!=='tool_result')continue;
          agents.delete(item.tool_use_id);
          const read=reads.get(item.tool_use_id);
          if(read&&!item.is_error){
            log({kind:'plugin-read',...read});
            if(read.file.includes('playbooks/')||read.file==='skills/figure-it-out/SKILL.md'){
              if(read.worker==='lead')playbook=true;
              log({kind:read.worker==='lead'?'playbook':'helper-playbook',...read});
            }
          }
        }
        if(e.type==='rate_limit_event'){
          const q=e.rate_limit_info;
          log({kind:'quota',status:q?.status,overage:q?.isUsingOverage});
          if(q?.isUsingOverage||q?.status==='rejected')throw Error('Subscription capacity unavailable');
        }
        if(e.type==='result') {
          log({kind:'result',status:e.subtype,error:e.is_error,usage:e.usage,modelUsage:e.modelUsage,
            turns:e.num_turns,denied:e.permission_denials?.map(p=>p.tool_name)});
          result=e;
        }
      }
      const rc=await exit;
      signal.throwIfAborted();
      if(!init||!result||rc||result.is_error)throw Error('Native run failed. '+String(result?.result||err).slice(0,240));
      const submission={report:result.result,playbook,init,usage:result.usage};
      onComplete?.(submission);
      return submission;
    } finally {
      if(child.exitCode===null && child.signalCode===null)child.kill();
      await exit.catch(()=>{});
    }
  } finally {await close()}
}
