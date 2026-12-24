import assert from 'node:assert/strict';
import { once } from 'node:events';
import { mkdtempSync, readFileSync, readdirSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import test from 'node:test';
import { setTimeout as pause } from 'node:timers/promises';
import { createBoardServer } from '../board-server.mjs';

const workbook = name => JSON.stringify({
  version:2, activeId:'test', sheets:[{id:'test', name, graph:{nodes:[],links:[]}}]
});

async function fixture(t, initialReviews) {
  const dir = mkdtempSync(join(tmpdir(),'board-server-'));
  const boardPath = join(dir,'board.json');
  const mermaidPath = join(dir,'execution.mmd');
  const reviewsPath = join(dir,'reviews.json');
  const snapshotPath = join(dir,'reviews.snapshot.js');
  if (initialReviews) writeFileSync(reviewsPath,JSON.stringify(initialReviews));
  const edit = bytes => writeFileSync(boardPath,bytes);
  const contents = () => readFileSync(boardPath,'utf8');
  edit(workbook('Original'));
  const server = createBoardServer({boardPath,mermaidPath,reviewsPath});
  t.after(() => {
    server.close();
    server.closeAllConnections();
    rmSync(mermaidPath,{force:true});
    rmSync(reviewsPath,{force:true});
    rmSync(snapshotPath,{force:true});
    assert.deepEqual(readdirSync(dir), ['board.json']);
    rmSync(dir, {recursive:true, force:true});
  });
  server.listen(0,'127.0.0.1');
  await once(server,'listening');
  const origin = 'http://127.0.0.1:' + server.address().port;
  const api = origin + '/api/board';
  const read = etag => fetch(api, {headers:etag ? {'if-none-match':etag} : {}});
  const save = (etag, body, extra) => fetch(api, {method:'PUT',body,
    headers:{'content-type':'application/json', origin, ...(etag && {'if-match':etag}), ...extra}});
  const review = (change, extra) => fetch(origin+'/api/reviews', {method:'PUT',
    body:typeof change === 'string' ? change : JSON.stringify(change),
    headers:{'content-type':'application/json',origin,...extra}});
  return {origin, api, edit, contents, read, save, mermaidPath, reviewsPath, snapshotPath, review};
}

test('file Notes snapshot follows startup, PUTs and direct edits, keeping only valid data', async t => {
  const chapter = 'context/judgment';
  const initial = {[chapter]:{discussed:true,reviewed:false}};
  const {reviewsPath,snapshotPath,review} = await fixture(t,initial);
  const script = () => readFileSync(snapshotPath,'utf8');
  const snapshot = data => 'window.repoReviews = ' + JSON.stringify(data) + ';\n';
  assert.equal(script(),snapshot(initial));
  const change = {chapter,field:'reviewed',checked:true};
  const saved = await review(change);
  assert.equal(saved.status,200);
  const lastGood = snapshot(await saved.json());
  assert.equal(script(),lastGood);
  const stamp = statSync(snapshotPath).mtimeMs;
  await review(change);
  assert.equal(statSync(snapshotPath).mtimeMs,stamp);

  writeFileSync(reviewsPath,JSON.stringify({'a/b;alert(1)':initial[chapter]}));
  await pause(650);
  assert.equal(script(),lastGood);
  rmSync(reviewsPath);
  await pause(650);
  assert.equal(script(),lastGood);
  writeFileSync(reviewsPath,JSON.stringify(initial));
  for (let tries = 0; tries < 40 && script() !== snapshot(initial); tries++) await pause(50);
  assert.equal(script(),snapshot(initial));
});

test('Notes reviews start empty, merge individual changes and support polling', async t => {
  const {origin,reviewsPath,review} = await fixture(t);
  const url = origin+'/api/reviews';
  const page = await fetch(origin+'/app/notes.html');
  assert.match(await page.text(), /<meta name="reviews-api" content="\/api\/reviews" data-local>/);
  const poll = response => fetch(url,{headers:{'if-none-match':response.headers.get('etag')}});
  const first = await fetch(url);
  assert.deepEqual(await first.json(),{});
  assert.equal((await poll(first)).status,304);

  const chapter = 'pstack/in-your-own-words';
  const discussed = {chapter,field:'discussed',checked:true};
  const saved = await review(discussed);
  assert.equal(saved.status,200);
  const initial = {[chapter]:{discussed:true,reviewed:false}};
  assert.deepEqual(await saved.json(),initial);
  assert.equal((await poll(first)).status,200);
  assert.equal((await poll(saved)).status,304);

  // A direct repo change and simultaneous edits from two tabs should all survive.
  initial['context/judgment'] = {discussed:true,reviewed:false};
  writeFileSync(reviewsPath,JSON.stringify(initial));
  assert.deepEqual(await (await poll(saved)).json(),initial);
  const updates = await Promise.all([
    review({...discussed,checked:false}), review({...discussed,field:'reviewed'}),
    review({...discussed,chapter:'harness/sequence'})
  ]);
  assert.ok(updates.every(r=>r.status===200));
  const expected = {...initial, [chapter]:{discussed:false,reviewed:true},
    'harness/sequence':{discussed:true,reviewed:false}};
  assert.deepEqual(JSON.parse(readFileSync(reviewsPath,'utf8')),expected);
  assert.deepEqual(await (await fetch(url)).json(),expected);
  assert.equal((await fetch(origin+'/workflow/reviews.json')).status,404);
});

test('Notes reviews reject invalid or cross-origin writes and preserve malformed files', async t => {
  const {origin,reviewsPath,review} = await fixture(t);
  const url = origin+'/api/reviews';
  const change = {chapter:'tdd/example',field:'discussed',checked:true};
  writeFileSync(reviewsPath,'{}');
  for (const invalid of ['{', null, {}, {...change,chapter:'../file'}, {...change,chapter:['a/b']},
    {...change,field:'__proto__'}, {...change,checked:1}, {...change,reviewed:true}])
    assert.equal((await review(invalid)).status,422);
  assert.equal((await review(' '.repeat(1025))).status,413);
  assert.equal((await review(change,{'content-type':'text/plain'})).status,415);
  assert.equal((await review(change,{origin:'http://localhost:8081'})).status,403);
  assert.equal((await fetch(url,{method:'PUT',body:JSON.stringify(change)})).status,403);
  assert.equal((await fetch(url,{method:'POST'})).status,405);
  assert.equal(readFileSync(reviewsPath,'utf8'),'{}');

  for (const bad of ['{','null','[]','{"tdd/example":{"discussed":false,"reviewed":"yes"}}',
    '{"bad key":{"discussed":false,"reviewed":true}}']) {
    writeFileSync(reviewsPath,bad);
    assert.equal((await fetch(url)).status,503);
    assert.equal((await review(change)).status,503);
    assert.equal(readFileSync(reviewsPath,'utf8'),bad);
  }
  writeFileSync(reviewsPath,'{}');
  assert.equal((await review(change)).status,200);
});

test('Mermaid source is read-only, supports polling and recovers from missing files', async t => {
  const {origin, mermaidPath} = await fixture(t);
  const url = origin + '/api/mermaid';
  assert.equal((await fetch(url)).status,503);
  const source = 'flowchart LR\n  A[Début] --> B\n';
  writeFileSync(mermaidPath,source);
  const first = await fetch(url);
  assert.equal(first.status,200);
  assert.equal(first.headers.get('content-type'),'text/plain; charset=utf-8');
  assert.equal(await first.text(),source);
  const etag = first.headers.get('etag');
  const poll = () => fetch(url,{headers:{'if-none-match':etag}});
  assert.equal((await poll()).status,304);
  assert.equal((await fetch(url,{method:'PUT',headers:{origin},body:'ignored'})).status,405);
  assert.equal(readFileSync(mermaidPath,'utf8'),source);
  writeFileSync(mermaidPath,source+'  B --> C\n');
  const changed = await poll();
  assert.equal(changed.status,200);
  assert.notEqual(changed.headers.get('etag'),etag);
  assert.equal((await fetch(origin+'/workflow/execution.mmd')).status,404);
});

test('read, conditional poll and save use the revision of the actual file', async t => {
  const {read, save, edit, contents} = await fixture(t);
  const first = await read();
  const etag = first.headers.get('etag');
  assert.equal(await first.text(), contents());
  assert.equal((await read(etag)).status,304);
  const result = await save(etag,workbook('From browser'));
  assert.equal(result.status,204);
  assert.equal(JSON.parse(contents()).sheets[0].name,'From browser');
  const next = result.headers.get('etag');
  assert.notEqual(next,etag);
  assert.equal((await read(next)).status,304);
  edit(workbook('From editor'));
  assert.equal((await save(next,workbook('Stale browser'))).status,412);
  assert.equal(contents(),workbook('From editor'));
  const polled = await read(next);
  assert.equal(polled.status,200);
  assert.equal(await polled.text(),contents());
});

test('two clients racing with the same revision can only save once', async t => {
  const {read, save, contents} = await fixture(t);
  const etag = (await read()).headers.get('etag');
  const results = await Promise.all(['One','Two'].map(async name =>
    ({name,status:(await save(etag,workbook(name))).status})));
  assert.deepEqual(results.map(r => r.status).sort(),[204,412]);
  assert.equal(JSON.parse(contents()).sheets[0].name,results.find(r => r.status===204).name);
});

test('reject malformed workbooks, then recover once the file is repaired', async t => {
  const {read, save, edit, contents} = await fixture(t);
  const etag = (await read()).headers.get('etag');
  const invalid = JSON.parse(workbook('Bad edge'));
  invalid.sheets[0].graph.links.push(['missing','missing']);
  for (const bad of ['{', '{}', JSON.stringify(invalid)]) {
    assert.equal((await save(etag,bad)).status,422);
    assert.equal(contents(),workbook('Original'));
    edit(bad);
    assert.equal((await read(etag)).status,503);
    assert.equal((await save(etag,workbook('Stale'))).status,412);
    assert.equal(contents(),bad);
    edit(workbook('Original'));
  }
  assert.equal((await read()).status,200);
});

test('only the local board can save, and only app assets are served', async t => {
  const {origin, api, read, save, contents} = await fixture(t);
  const page = await fetch(origin);
  assert.equal(page.status,200);
  assert.match(await page.text(), /<meta name="board-api" content="\/api\/board" data-local>/);
  assert.equal((await fetch(origin+'/.style/tokens.css')).status,200);
  for (const path of ['/workflow/board.json','/.git/config','/app/%2e%2e%2fboard-server.mjs','/board-server.mjs'])
    assert.equal((await fetch(origin+path)).status,404);
  const other = {origin:'http://localhost:8081'};
  assert.equal((await fetch(api,{headers:other})).status,403);
  const etag = (await read()).headers.get('etag');
  assert.equal((await save(etag,workbook('Bad'),other)).status,403);
  assert.equal((await fetch(api,{method:'PUT',body:workbook('Bad')})).status,403);
  assert.equal((await save(null,workbook('Bad'))).status,428);
  assert.equal((await save(etag,workbook('Bad'),{'content-type':'text/plain'})).status,415);
  assert.equal(contents(),workbook('Original'));
});
