// Diagnostic of the original board handlers with a simulated event queue.
// No real browser, file edits, network or inference. Reports each event order.
import {readFileSync} from 'node:fs';
import {runInNewContext} from 'node:vm';

const code=readFileSync(new URL('../../app/board/repo-sync.js',import.meta.url),'utf8');
for (const delayed of [false,true]) {
 const events=[];
 const elements={loadLatest:{},confirmLatest:{},discardDialog:{
   open:false,showModal(){ this.open=true; },close(){ this.open=false; events.push(this.onclose); }
 }};
 const {loadLatest,confirmLatest,discardDialog}=elements;
 const window={addEventListener(){}};
 const pending=Promise.withResolvers();
 runInNewContext(code,{window,document:{
   getElementById:id=>elements[id]??={},addEventListener(){}
 },AbortSignal,fetch:()=>pending.promise,setInterval(){}});
 let applied=0;
 const board=window.repoBoard('/example',{decode:x=>x,state:()=>{}});
 board.watch({busy:()=>false,apply:()=>applied++});
 loadLatest.onclick();
 discardDialog.close(); // cancel, before the browser dispatches its close event
 if(!delayed) events.shift()();
 loadLatest.onclick();
 const result=confirmLatest.onclick();
 if(delayed) events.shift()();
 pending.resolve(new Response('{}',{headers:{ETag:'"new"'}}));
 await result;
 console.log(JSON.stringify({priorClose:delayed?'during second fetch':'before reopening',applied,dialogOpen:discardDialog.open}));
}
