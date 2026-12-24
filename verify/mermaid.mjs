import assert from 'node:assert/strict';
import { once } from 'node:events';
import { existsSync, mkdtempSync, readFileSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { createBoardServer } from '../board-server.mjs';
import { groups } from '../app/workflow-principles.js';

export async function checkMermaid({open,click,read,until,viewport}) {
  const dir = mkdtempSync('fixture-');
  const boardPath = resolve(dir,'board.json'), mermaidPath = resolve(dir,'diagram.mmd');
  writeFileSync(boardPath,JSON.stringify({version:2,activeId:'workflow-v0',
    sheets:[{id:'workflow-v0',name:'Workflow v0',graph:{nodes:[],links:[]}}]}));
  const source = 'flowchart LR\n  A[Request] --> B[Build] --> C[Check]\n';
  writeFileSync(mermaidPath,source);
  const server = createBoardServer({root:resolve('.'),boardPath,mermaidPath});
  server.listen(0,'127.0.0.1');
  try {
    await once(server,'listening');
    const url = 'http://127.0.0.1:'+server.address().port+'/app/';
    await open(url+'board.html');
    await until('shared board',()=>!document.body.inert);
    await click('a[href="mermaid.html"]');
    const rendered = text => until('diagram showing '+text,label=>
      document.querySelector('#error')?.hidden && document.querySelector('#drawing svg')?.textContent.includes(label),text);
    await rendered('Build');
    const start = await read(()=>performance.timeOrigin);
    const width = await read(()=>document.querySelector('#drawing svg .node').getBoundingClientRect().width);
    await click('#zoomIn');
    await until('larger diagram',w=>document.querySelector('#drawing svg .node').getBoundingClientRect().width>w+1,width);
    await click('#fit');
    await until('fit diagram',w=>Math.abs(document.querySelector('#drawing svg .node').getBoundingClientRect().width-w)<1,width);
    await click('#sourceToggle');
    await until('read-only source',expected=>{
      const el = document.querySelector('#sourceCode');
      return !!el?.offsetWidth && !el.isContentEditable && el.readOnly!==false &&
        (el.value ?? el.textContent).trim()===expected;
    },source.trim());
    await click('#sourceToggle');

    writeFileSync(mermaidPath,source.replace('Check','Verify'));
    await rendered('Verify');
    writeFileSync(mermaidPath,'flowchart LR\n  A --> B[Unclosed');
    await until('syntax error',()=>!document.querySelector('#error').hidden);
    assert.ok(await read(()=>document.querySelector('#drawing svg')?.textContent.includes('Verify')),
      'Invalid edit replaced the last good diagram');
    writeFileSync(mermaidPath,'flowchart LR\n  A[Request] --> B[Build] --> C{Tests pass?}\n  C -->|Yes| D[Deliver]\n  C -->|No| B\n');
    await rendered('Deliver');
    assert.equal(await read(()=>performance.timeOrigin),start,'File updates reloaded the page');

    await open(url+'mermaid.html#plan');
    await until('Ryan in architecture',()=>document.querySelector('#principles a')?.dataset.note==='harness/scope'
      && !document.querySelector('#principles').hidden);
    assert.ok(await read(()=>document.querySelector('#principleList').innerText.includes('Ryan Lopopolo')));
    for (const [stage,keys] of Object.entries(groups)) {
      await read(value=>{
        const select = document.querySelector('#principleStage');
        select.value=value;
        select.dispatchEvent(new Event('change'));
      },stage);
      assert.deepEqual(await read(()=>[...document.querySelectorAll('#principles a')].map(a=>a.getAttribute('href'))),
        keys.map(k=>'notes.html#'+k));
      assert.equal(await read(()=>location.hash),'#'+stage);
    }
    await click('#sourceToggle');
    assert.ok(await read(()=>document.querySelector('#principles').hidden && !document.querySelector('#source').hidden));
    await click('#principlesToggle');
    assert.ok(await read(()=>!document.querySelector('#principles').hidden && document.querySelector('#source').hidden));
    await viewport(375,800);
    await click('[data-theme-choice="day"]');
    assert.ok(await read(()=>document.documentElement.scrollWidth<=innerWidth &&
      document.querySelector('#principleList').clientHeight>0 && document.documentElement.dataset.theme==='day'));
    await viewport();
    await click('[data-theme-choice="night"]');
    await click('#principlesToggle');

    // Optional screenshot fixture supplied on the VM. verify.mjs never transfers .mmd files.
    if (existsSync('verify/preview.mmd')) {
      writeFileSync(mermaidPath,readFileSync('verify/preview.mmd'));
      await open(url+'mermaid.html');
      await until('preview diagram',()=>!!document.querySelector('#drawing svg')?.getBoundingClientRect().width);
    }
  } finally {
    server.close();
  }
}
