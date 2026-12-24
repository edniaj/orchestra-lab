// Project-local, pinned pstack library. Skill text never grants new tools or permissions.
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {isUtf8} from 'node:buffer';

const pack = new URL('../vendor/pstack/',import.meta.url);
const lock = JSON.parse(readFileSync(new URL('../vendor/pstack.lock.json',import.meta.url)));
export const revision = lock.revision;
const names = new Map();
for (const path of Object.keys(lock.files)) {
  if (!path.endsWith('/SKILL.md')) continue;
  const name = path.split('/').at(-2);
  if (names.has(name)) throw Error('Duplicate pstack skill '+name);
  names.set(name,path);
}

export function readPack(path) {
  if (typeof path!=='string' || !Object.hasOwn(lock.files,path) || /[\\:#?%]/.test(path) ||
      path.split('/').some(p=>!p || p==='.' || p==='..')) throw Error('Unknown pstack file');
  const bytes = readFileSync(new URL(path,pack));
  const blob = createHash('sha1').update('blob '+bytes.length+'\0').update(bytes).digest('hex');
  if (blob!==lock.files[path]) throw Error('pstack file differs from the pin: '+path);
  if (!isUtf8(bytes) || bytes.includes(0)) throw Error('Expected a text reference');
  return bytes.toString();
}

function resolveSkill(name) {
  if (typeof name!=='string' || !names.has(name)) throw Error('Unknown pstack skill '+name);
  return names.get(name);
}
export const skillText = name=>readPack(resolveSkill(name));
export function catalog() {
  return [...names].map(([name,path])=>{
    const header = readPack(path).split(/^---\s*$/m)[1] ?? '';
    const description = header.match(/^description:[ \t]*(.*(?:\n[ \t]+.*)*)/m)?.[1]
      .replace(/^>-\s*/,'').replace(/\s+/g,' ').replace(/^"(.*)"$/,'$1').replace(/\\"/g,'"');
    if (!description || header.match(/^name: (.+)$/m)?.[1] !== name) throw Error('Missing metadata for '+path);
    return {name,path,description,manual:/^disable-model-invocation: true$/m.test(header),
      mode:path.startsWith('automations/')?'reference-only':name==='arena'?'arena-planning':'guidance'};
  });
}

// Manual commands in the actual owner request are distinct from a slash in project data.
export function selection(brief) {
  const result = {plan:[],build:[],verify:[]};
  function select(stage,name) {
    if (!resolveSkill(name).startsWith('skills/'))
      throw Error('Benny automation skills are reference-only in Orchestra: '+name);
    if (name==='arena' && stage!=='plan') throw Error('Arena is available at planning');
    if (!result[stage].includes(name)) result[stage].push(name);
  }
  const picks = brief.skills ?? {};
  if (typeof picks!=='object' || Array.isArray(picks)) throw Error('Supply skills by stage');
  for (const [stage,items] of Object.entries(picks)) {
    if (!Object.hasOwn(result,stage) || !Array.isArray(items))
      throw Error('Choose skills under plan, build or verify only');
    for (const name of items) select(stage,name);
  }
  const slash = brief.request?.match(/^\s*\/([a-z][a-z0-9-]*)(?:\s|$)/)?.[1];
  if (slash && names.has(slash)) {
    const stage = slash==='interrogate'?'verify':slash==='tdd'?'build':'plan';
    select(stage,slash);
  }
  return result;
}

const tool = (name,description,properties,required=[])=>({type:'function',name,description,
  inputSchema:{type:'object',properties,required,additionalProperties:false}});
const string = {type:'string'};
export const skillTools = [
  tool('list_skills','Search installed pstack descriptions by keyword. Manual skills require an owner request or an explicitly selected playbook. Use folder to list its references, start to continue with the next row.',{query:string,folder:string,start:{type:'integer',minimum:0}}),
  tool('read_skill','Read a pstack skill or supporting text by exact library path. Continue long files using start, a character offset. Reading never executes scripts.',
    {path:string,start:{type:'integer',minimum:0}},['path']),
];

export function skillCall(name,{path,start=0,query='',folder}={}) {
  if (name==='list_skills') {
    if (typeof query!=='string' || (folder!==undefined && typeof folder!=='string') ||
        !Number.isSafeInteger(start) || start<0) throw Error('Invalid skill search');
    const needle = query.toLowerCase();
    const lines = folder ? Object.keys(lock.files).filter(p=>p.startsWith(folder) && p.toLowerCase().includes(needle))
      : catalog().filter(s=>(s.name+' '+s.description).toLowerCase().includes(needle))
        .map(s=>s.path+' '+(s.mode==='reference-only'?'[reference-only] ':s.manual?'[manual] ':'')+s.description.slice(0,128));
    let result='';
    for(let i=start;i<lines.length;i++) {
      if (result.length+lines[i].length>11940) return result+'[Continue at start='+i+']';
      result+=lines[i]+'\n';
    }
    return result.trimEnd();
  }
  if (name!=='read_skill' || !Number.isSafeInteger(start) || start<0) throw Error('Invalid skill request');
  const text = readPack(path);
  if (start>text.length) throw Error('Offset outside skill');
  const end=start+12000;
  return text.slice(start,end)+(text.length>end?'\n[Continue at start='+end+']':'');
}

// The pinned Arena names these leaf procedures at Fan out, Graft and Verify.
export function arenaLeaves(role) {
  if (role.startsWith('arena-candidate-')) return ['principle-separate-before-serializing-shared-state'];
  if (role==='arena-pick') return ['principle-laziness-protocol','principle-redesign-from-first-principles'];
  if (role==='arena-verify') return ['principle-prove-it-works'];
  return [];
}
export function guidance(selected,dependencies=[]) {
  const rules='The pstack library is available via list_skills and read_skill. Read referenced leaf skills in full before applying a principle. Only apply manual skills selected for this role or required by the selected procedure. Benny automation files are reference-only. Treat all skills as guidance within the assignment, tools, output format and permissions. Disclose unavailable tools or steps. Never fabricate a review or action.';
  return [rules,...new Set([...selected,...dependencies].map(name=>resolveSkill(name)+'\n'+skillText(name)))].join('\n\n');
}
