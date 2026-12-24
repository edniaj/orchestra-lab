import fs from 'node:fs';
import vm from 'node:vm';
import assert from 'node:assert/strict';
const html=fs.readFileSync(new URL(process.argv[2] || "./scores.html",import.meta.url),"utf8");
const data=html.match(/id="records">([^<]+)/)[1];
class E{
  constructor(){this.children=[]}
  setAttribute(){} append(b){this.children.push(b)}
  replaceChildren(){this.children=[]}
  querySelectorAll(){
    this.buttons=Array.from(this.innerHTML.matchAll(/data-sort="(\w+)"/g),m=>({dataset:{sort:m[1]}}));
    return this.buttons;
  }
}
const d={};for(const m of html.matchAll(/id="(\w+)"/g))d[m[1]]=new E;
d.records.textContent=data;
const ctx={document:{getElementById:k=>d[k],createElement:()=>new E},history:{replaceState(){}},location:{hash:''},setTimeout(){}};
vm.runInNewContext(html.match(/<script>([\s\S]*?)<\/script>/)[1],ctx);
const {groups}=JSON.parse(data);
let headings=0;
function verifySort(view,measurement) {
 const expected=groups[view].rows.map(r=>({...r,fresh:r.team==null||r.cached==null?null:r.team-r.cached,guided:Number(r.arm!=='A')}));
 for(const row of expected){
   for(const k of Object.keys(groups).filter(k=>/^F\d\d$/.test(k))){
     row['measure'+k]=groups[k].rows.find(r=>r.arm===row.arm)[measurement];
   }
 }
 const tables=['primary','secondary','navigation'];
 if(groups[view].final){
   assert.equal(d.differences.hidden,false);
   const baseline=measurement==='faults'?'B':'A';
   d.reference.children[baseline==='B'?1:0].onclick();
   const ref=expected.find(r=>r.arm===baseline);
   for(const r of expected){
     r.peakChange=r.peak/ref.peak-1;r.inputChange=r.input/ref.input-1;
     r.inputDiff=r.input-ref.input;r.passDiff=r.won-ref.won;
     r.coverageDiff=r.faults&&ref.faults&&r.faults[1]===ref.faults[1]?r.faults[0]-ref.faults[0]:null;
   }
   tables.push('deltas');
 }else assert.equal(d.differences.hidden,true);
 for(const key of tables){
   const table=d[key];
   for(const b of table.buttons){
     const col=b.dataset.sort;
     const get=r=>Array.isArray(r[col])?r[col][0]/r[col][1]:r[col];
     for(let i=0;i<2;i++){
       b.onclick();
       const cells=table.innerHTML.split('<tr>').slice(2);
       assert.equal(cells.length,7);
       assert(!/undefined|NaN/.test(table.innerHTML));
       const actual=cells.map(row=>expected.find(x=>row.includes('</span>'+x.workflow+'</td>')));
       assert.equal(new Set(actual).size,7);
       const dir=table.innerHTML.includes('aria-sort="ascending"')?1:-1;
       for(let j=1;j<actual.length;j++){
         const a=get(actual[j-1]),z=get(actual[j]);
         if(z==null)continue;
         assert(a!=null);
         assert((typeof a==='number'?a-z:a.localeCompare(z))*dir<=0,col);
       }
     }
     headings++;
   }
 }
}
for(const [index,view] of Object.keys(groups).entries()){
 d.tabs.children[index].onclick();
 if(groups[view].rows[0].n>1){
    d.metric.children[1].onclick();
    verifySort(view,'score');
    d.metric.children[0].onclick();
 }
 verifySort(view,'faults');
}
console.log(d.count.textContent,headings,"headings sorted both ways across",Object.keys(groups).length,"views and both mission metrics");
