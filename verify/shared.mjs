import assert from 'node:assert/strict';
import { once } from 'node:events';
import { mkdtempSync, readFileSync, renameSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { runInNewContext } from 'node:vm';
import { createBoardServer } from '../board-server.mjs';

// Work only in the VM verifier's temporary directory, from the public starter sheets.
function starter() {
  let seed;
  runInNewContext(readFileSync('app/board/starter.js','utf8'), {
    location:{search:''}, URLSearchParams,
    window:{startFlowBoard({version,sheets}) { seed = {version,sheets,activeId:'workflow-v0'}; }}
  });
  return seed;
}

export async function checkShared({open,click,read,type,until}) {
  const boardPath = resolve(mkdtempSync('fixture-'), 'board.json');
  const load = () => JSON.parse(readFileSync(boardPath,'utf8'));
  const idea = book => book.sheets.find(s=>s.id==='workflow-v0').graph.nodes.find(n=>n.id==='idea');
  function replaceNote(text,book=load()) {
    idea(book).note = text;
    writeFileSync(boardPath+'.tmp',JSON.stringify(book));
    renameSync(boardPath+'.tmp',boardPath);
  }
  const path = 'board.html#workflow-v0';
  const field = '[data-id="idea"] textarea';
  const note = () => read(s=>document.querySelector(s).value,field);
  const waitForNote = (label,expected) => until(label,(s,value)=>
    !document.body.inert && document.querySelector(s)?.value === value,field,expected);
  async function edit(text) {
    await click(field);
    await read(()=>document.activeElement.select());
    await type(text);
    await click('#less');
  }
  await open(path);
  await until('offline workflow',s=>!document.body.inert && !!document.querySelector(s),field);
  const offline = await note();
  const initial = 'Which assumption could a second reviewer challenge?';
  replaceNote(initial,starter());
  const server = createBoardServer({root:resolve('.'),boardPath});
  server.listen(0,'127.0.0.1');
  try {
    await once(server,'listening');
    const url = 'http://127.0.0.1:'+server.address().port+'/app/'+path;
    await open(url);
    await waitForNote('load the file into the browser',initial);
    const fromDisk = readFileSync(boardPath,'utf8');
    await click('[data-sheet-id="plan"] [role="tab"]');
    await click('[data-sheet-id="workflow-v0"] [role="tab"]');
    assert.equal(await read(()=>document.querySelector('#saveState').textContent),'Saved to repo');
    assert.equal(readFileSync(boardPath,'utf8'),fromDisk,'Just looking at a tab changed the file');

    // Make the file temporarily unavailable at the first save, then bring it back.
    function interrupt(request) {
      if (request.method !== 'PUT') return;
      server.off('request',interrupt);
      renameSync(boardPath,boardPath+'.offline');
    }
    server.prependListener('request',interrupt);
    const typed = 'Check the copy after reopening both sheets.';
    await edit(typed);
    await until('interrupted save',()=>document.querySelector('#saveState').textContent==='Unsaved');
    assert.equal(await note(),typed);
    renameSync(boardPath+'.offline',boardPath);
    await until('browser save',()=>document.querySelector('#saveState').textContent==='Saved to repo');
    assert.equal(idea(load()).note,typed,'Browser edit missing on disk');
    await open(url);
    await waitForNote('reload the saved edit',typed);

    await click('#less');
    const view = () => read(()=>[performance.timeOrigin,document.querySelector('#world').style.transform]);
    const before = await view();
    const edited = load();
    edited.activeId = 'plan';
    const incoming = 'What did the first check miss?';
    replaceNote(incoming,edited);
    await waitForNote('live edit on the same sheet',incoming);
    assert.deepEqual(await view(),before,'Incoming edit reloaded the page or moved the view');
    assert.ok(await read(()=>document.querySelector('#undo').disabled),'Undo can revert an external edit');

    await click(field);
    replaceNote('Waiting until the note is released.');
    await until('defer updates during editing',()=>document.querySelector('#saveState').textContent==='Update waiting');
    assert.equal(await note(),incoming);
    await click('#more');
    await waitForNote('resume after editing','Waiting until the note is released.');

    // Land a competing edit exactly when the browser sends its save, before the server checks the revision.
    const latest = 'One idea for v1\n\nTry a fresh verifier when a mistake would be hard to spot.';
    function intervene(request) {
      if (request.method !== 'PUT') return;
      server.off('request',intervene);
      replaceNote(latest);
    }
    server.prependListener('request',intervene);
    const draft = 'Keep my unsaved text';
    await edit(draft);
    await until('stale tab warning',()=>document.querySelector('#saveState').textContent==='Edit conflict');
    assert.equal(idea(load()).note,latest,'Stale save overwrote the newer file');
    assert.equal(await note(),draft,'Lost the draft during conflict');
    await click('#loadLatest');
    await click('#discardDialog button[autofocus]');
    assert.equal(await note(),draft,'Cancel discarded the unsaved edit');
    await click('#loadLatest');
    await click('#confirmLatest');
    await waitForNote('load the newer edit',latest);

    // Importing a saved copy adds the sheets alongside the shared ones.
    const backup = load();
    const prior = backup.sheets.length;
    idea(backup).note = draft;
    await read(data=>{
      const input = document.querySelector('#importFile');
      const transfer = new DataTransfer();
      transfer.items.add(new File([JSON.stringify(data)],'older.json',{type:'application/json'}));
      input.files = transfer.files;
      input.dispatchEvent(new Event('change'));
    },backup);
    await until('append a backup',n=>document.querySelectorAll('#sheetTabs [role="tab"]').length === 2*n &&
      document.querySelector('#saveState').textContent==='Saved to repo',prior);
    const combined = load();
    assert.equal(idea(combined).note, latest);
    const copies = combined.sheets.slice(prior);
    assert.equal(copies.find(s=>s.name==='Workflow v0 (2)').graph.nodes.find(n=>n.id==='idea').note,draft);
    const targets = copies.flatMap(s=>s.graph.nodes.map(n=>n.sheetId)).filter(Boolean);
    assert.ok(targets.length && targets.every(id=>copies.some(s=>s.id===id)),'Imported links point into the original');
    await click('#undo');
    await until('undo an import',()=>document.querySelector('#saveState').textContent==='Saved to repo');
    assert.equal(load().sheets.length,prior);
    await open(path);
    await waitForNote('offline workbook is separate',offline);
    await open(url);
    await waitForNote('reopen shared workbook',latest);
  } finally {
    server.close();
  }
}
