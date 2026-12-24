// Export only text from the pinned Git tree, never the host filesystem or evaluator.
import {execFileSync} from 'node:child_process';
import {readFileSync,lstatSync} from 'node:fs';
import {join} from 'node:path';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';

export const pin='47fe39af56ecd0ad73b9c7562511015e96b91b80';
export const sha=s=>createHash('sha256').update(s).digest('hex');
export const readJson=name=>JSON.parse(readFileSync(new URL(name+'.json',import.meta.url),'utf8'));
export const tools=[
  {type:'function',name:'search_repo',description:'Case-insensitive literal search of versioned Django text. prefix selects a directory or file. Empty query lists paths. Up to 22 matching lines per call. Use skip to page.',
    inputSchema:{type:'object',properties:{query:{type:'string'},prefix:{type:'string'},skip:{type:'integer'}},required:['query'],additionalProperties:false}},
  {type:'function',name:'read_file',description:'Read numbered lines from a Django project file, one-based start and optional end inclusive. At most 70 lines per call.',
    inputSchema:{type:'object',properties:{path:{type:'string'},start:{type:'integer'},end:{type:'integer'}},required:['path'],additionalProperties:false}}
];
const normalPath=p=>String(p||'').replaceAll('\\','/').replace(/^\.\//,'');
export function view(files,tool,args={}){
  if(tool==='search_repo'){
    const needle=String(args.query??'').toLowerCase();
    const prefix=normalPath(args.prefix);
    let skip=Math.max(0,args.skip||0);
    const found=[];
    for(const [file,source] of files){
      if(!file.startsWith(prefix))continue;
      if(!needle){
        if(skip>0)skip--;else found.push(file);
      }else if(source.toLowerCase().includes(needle)){
        let i=0;
        for(const line of source.split('\n')){
          i++;
          if(!line.toLowerCase().includes(needle))continue;
          if(skip>0)skip--;else found.push(file+':'+i+' '+line.trim().slice(0,170));
          if(found.length>=22)break;
        }
      }
      if(found.length>=22)break;
    }
    return found.join('\n')||'No matches.';
  }
  if(tool!=='read_file')return null;
  const body=files.get(normalPath(args.path));
  if(body===undefined)return null;
  const start=Math.max(1,args.start||1);
  return body.split('\n').slice(start-1,Math.min(args.end||Infinity,start+69))
    .map((line,i)=>String(i+start)+' '+line.slice(0,240)).join('\n').slice(0,5500)||'No lines at that range.';
}
export function checkout(root){
  const git=(...args)=>execFileSync('git',['-C',root,...args],{windowsHide:true,encoding:'utf8',maxBuffer:16e6});
  assert.equal(git('rev-parse','HEAD').trim(),pin);
  assert.equal(git('status','--porcelain','--untracked-files=no').trim(),'');
  const index=git('ls-tree','-r','-z',pin).split('\0').filter(Boolean);
  const files=new Map();
  let python=0,lines=0;
  for(const record of index){
    const [meta,file]=record.split('\t');
    if(!/^100(644|755) blob /.test(meta))continue;
    const path=join(root,file);
    assert(lstatSync(path).isFile());
    const bytes=readFileSync(path);
    assert.equal(createHash('sha1').update('blob '+bytes.length+'\0').update(bytes).digest('hex'),meta.split(' ')[2],file);
    if(bytes.includes(0))continue;
    const text=bytes.toString('utf8');
    if(text.includes('\uFFFD')&&!file.endsWith('.py'))continue;
    files.set(file,text);
    if(file.endsWith('.py')){python++;lines+=text.split('\n').length-Number(text.endsWith('\n'))}
  }
  return {files,counts:{tracked:index.length,text:files.size,python,pythonLines:lines}};
}
export const corpusHash='05df0f1ca4f398f53fb3b00eb09f257192aaeddb09bfe16a9ed69d4047ee012e';
export function project(corpus,id){
  assert(['forms','orm','joint'].includes(id));
  const bytes=readFileSync(corpus);
  assert.equal(sha(bytes),corpusHash);
  const data=JSON.parse(bytes);
  const files=new Map(data.files),counts=data.counts;
  const cases=(id==='joint'?['forms','orm']:[id]).map(readJson);
  for(const c of cases)for(const e of c.edits){
    const lines=files.get(e.file).split('\n');
    assert.equal(lines[e.line-1],e.original);
    assert(!e.broken.includes('\n')&&e.broken!==e.original);
    lines[e.line-1]=e.broken;
    files.set(e.file,lines.join('\n'));
  }
  return {files,counts,cases};
}
