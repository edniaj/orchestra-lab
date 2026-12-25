import {isUtf8} from 'node:buffer';
import {createInterface} from 'node:readline/promises';
import {requireThat} from './contract.mjs';
import {validateTree} from './snapshot.mjs';

const name = 'DIRECTORY.md';
const begin = '<!-- orchestra:directory -->', end = '<!-- /orchestra:directory -->';
const ignored = /(^|\/)(?:\.[^/]+|node_modules|vendor|dist|build|coverage|__pycache__|venv|target|test_workflow\/experiment_2\/progressive\/repo)\//i;
const guide = /(^|\/)DIRECTORY\.md$/;
const eligible = p=>!ignored.test(p) && !/(^|\/)\./.test(p);
export const mapPath = p=>eligible(p) && guide.test(p);
function block(bytes,path) {
  if (!bytes) return;
  requireThat(isUtf8(bytes) && !bytes.includes(0),'Unreadable directory map '+path);
  const text=bytes.toString();
  const marks=[...text.matchAll(/^<!-- \/?orchestra:directory -->(?=\r?$)/gm)];
  if (!marks.length) return;
  requireThat(marks.length===2 && marks[0][0]===begin && marks[1][0]===end &&
    /^\r?\n## Directory\r?\n/.test(text.slice(marks[0].index+begin.length)),
    'Ambiguous directory markers in '+path);
  return {before:text.slice(0,marks[0].index),after:text.slice(marks[1].index+end.length),
    body:text.slice(marks[0].index+begin.length,marks[1].index)};
}
export const managed = (bytes,path=name)=>!!block(bytes,path);

export function findMap(files) {
  let first;
  for (const [path,bytes] of files) if (mapPath(path)) {
    block(bytes,path);
    if (bytes.toString().trim() && (!first || path===name)) first=path;
  }
  return first;
}

// A confirmed task does not authorize an extra model session. Headless
// callers relay this question and retry the same command with the answer.
export const question = 'No project DIRECTORY.md found. Would you like one subagent to build directory maps before Research? The maps will be included in the patch for review.';
export async function chooseMaps(brief,files,input=process.stdin,output=process.stderr) {
  if (brief.directoryMaps!==undefined) {
    requireThat(typeof brief.directoryMaps==='boolean','directoryMaps must be true or false');
    return true;
  }
  if (findMap(files)) return true;
  if (!input.isTTY) return false;
  const reader = createInterface({input,output});
  try {
    const answer = (await reader.question(question+' [y/N] ')).trim();
    if (!/^(y(es)?|no?)?$/i.test(answer)) return false;
    brief.directoryMaps = /^y/i.test(answer);
    return true;
  } finally {reader.close()}
}

const escape = s=>s.replace(/[\\\x60*_[\]<>!&~|]/g,ch=>'&#'+ch.codePointAt(0)+';');
const url = path=>path.split('/').map(part=>encodeURIComponent(part).replace(/[()]/g,encode)).join('/');
function encode(c) {return '%'+c.charCodeAt(0).toString(16)}
const link = (label,path)=>'['+escape(label)+']('+url(path)+')';

// The helper picks useful entry points. The host owns exact paths, links and
// coverage. No model text is interpreted as Markdown, instructions or a path to write.
export function entryPoints(files,answer) {
  const paths = answer.entryPoints;
  requireThat(Array.isArray(paths) && paths.length<=8 &&
    paths.every(p=>typeof p==='string' && files.has(p) && eligible(p) && !mapPath(p)),
    'Mapping helper returned invalid entry points');
  return [...new Set(paths)];
}

// Only indexes created by Orchestra have managed blocks. Leave custom guides
// and numbered pages with their human authors and assigned builders.
export function refreshMaps(files,initial) {
  const existing=new Map(),covered=new Set();
  if (initial) covered.add('');
  for (const [p,bytes] of files) if (mapPath(p)) {
    const region=block(bytes,p);
    if (!region) continue;
    covered.add(p.slice(0,-name.length));
    existing.set(p,region);
  }
  if (!covered.size) return;
  const tree=new Map([['',new Set()]]);
  for (const [path,bytes] of files) {
    if (!eligible(path)) continue;
    const region=existing.get(path);
    if (region && !(region.before+region.after).trim()) continue;
    let folder='';
    const parts=path.split('/');
    for (const part of parts.slice(0,-1)) {
      tree.get(folder).add(part+'/');
      folder+=part+'/';
      if (!tree.has(folder)) tree.set(folder,new Set());
    }
    if (!mapPath(path)) tree.get(folder).add(parts.at(-1));
  }
  const starts=initial??[...(existing.get(name)?.body??'').matchAll(/^- Start at .+\]\(([^)]+)\)\r?$/gm)]
    .flatMap(m=>{try{return [decodeURIComponent(m[1])]} catch {return []}});
  for (const [folder,entries] of tree) {
    const parent=folder.replace(/[^/]+\/$/,'');
    if (!covered.has(folder) && !covered.has(parent)) continue;
    covered.add(folder);
    const path=folder+name, old=files.get(path),region=existing.get(path);
    existing.delete(path);
    if (!region && old?.toString().trim()) continue;
    const lines=[begin,'## Directory'];
    if (folder && files.has(parent+name)) lines.push('[Up](../DIRECTORY.md)');
    if (!folder) for (const p of starts) {
      if (files.has(p) && eligible(p) && !mapPath(p)) lines.push('- Start at '+link(p,p));
    }
    for (const item of [...entries].sort()) lines.push('- '+link(item,item.endsWith('/')?item+name:item));
    const {before='',after='\n'}=region??{};
    const eol=old?.includes('\r\n')?'\r\n':'\n';
    const bytes=Buffer.from(before+lines.concat(end).join(eol)+after);
    if (!old?.equals(bytes)) files.set(path,bytes);
  }
  // A generated-only folder disappeared. Handwritten notes keep a folder alive.
  for (const path of existing.keys()) files.delete(path);
  validateTree(files);
}
