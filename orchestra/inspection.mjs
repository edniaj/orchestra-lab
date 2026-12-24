import {diff} from 'node:util';
import {isUtf8} from 'node:buffer';

// Inspect the actual changed lines. On the unchanged side of a pure insertion
// or deletion keep one adjacent line as the anchor. Treat the final LF as data.
const lines=bytes=>{
  if(bytes && !isUtf8(bytes))throw Error('Cannot review changed non-UTF-8 file');
  return bytes?.toString().match(/[^\n]*\n|[^\n]+$/g)??[];
};
function ranges(rows) {
  const result=[];
  for(const n of rows) {
    const last=result.at(-1);
    if(last && n===last[1]+1)last[1]=n;
    else result.push([n,n]);
  }
  return result;
}

export function inspection(base,files,changed) {
  const targets=[];
  for(const path of changed){
    const old=lines(base.get(path)),now=lines(files.get(path));
    const before=[],after=[];
    let i=1,j=1,anchor;
    // Avoid a quadratic diff for massive rewrites. Conservatively review
    // both whole versions when computing a minimal delta would be excessive.
    if(!old.length || !now.length || old.length*now.length>100_000_000){
      old.forEach((_,k)=>before.push(k+1));
      now.forEach((_,k)=>after.push(k+1));
    }else{
      for(const [op] of diff(old,now)){
        if(op!==0)anchor??=[i,j];
        if(op===1)before.push(i);
        if(op===-1)after.push(j);
        if(op!==-1)i++;
        if(op!==1)j++;
      }
    }
    for(const [tool,exists,nums,length,pos] of [
      ['read_original',base.has(path),before,old.length,anchor?.[0]],
      ['read_file',files.has(path),after,now.length,anchor?.[1]]]){
      if(!exists)continue;
      if(!nums.length)nums.push(Math.max(1,Math.min(pos??1,length)));
      const bytes=(tool==='read_original'?base:files).get(path);
      targets.push({tool,path,required:ranges(nums),finalLF:bytes.at(-1)===10,seen:new Set()});
    }
  }
  return {
    describe:()=>targets.map(({tool,path,required,finalLF})=>[tool,path,required,{finalLF}]),
    observe({tool,path,start,end}){
      const target=targets.find(t=>t.tool===tool&&t.path===path);
      if(target)for(let i=start;i<=end;i++)target.seen.add(i);
    },
    missing:()=>targets.filter(({required,seen})=>required.some(([lo,hi])=>{
      for(let n=lo;n<=hi;n++)if(!seen.has(n))return true;
      return false;
    })).sort((a,b)=>a.tool.localeCompare(b.tool)).map(t=>t.tool+' '+t.path),
  };
}
