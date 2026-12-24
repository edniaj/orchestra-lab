// Characterize the frozen candidate. The observed behavior is not a product decision.
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { cpSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, realpathSync, renameSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { basename, dirname, join } from 'node:path';
import { Readable } from 'node:stream';
import test from 'node:test';
import { fileURLToPath, pathToFileURL } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const sha = bytes => createHash('sha256').update(bytes).digest('hex');
const source = 'reviews.json', snapshot = 'reviews.snapshot.js';
const tick = chapter => ({[chapter]:{discussed:true, reviewed:false}});
const script = chapter => 'window.repoReviews = ' + JSON.stringify(tick(chapter)) + ';\n';

async function candidate(t) {
  const temp = realpathSync(tmpdir());
  const dir = mkdtempSync(join(temp,'notes-histories-'));
  t.after(() => {
    const actual = realpathSync(dir);
    assert.equal(dirname(actual),temp);
    assert.match(basename(actual),/^notes-histories-[A-Za-z0-9]+$/);
    rmSync(actual,{recursive:true,force:true});
  });
  const server = join(dir,'board-server.mjs');
  const {runs} = JSON.parse(readFileSync(join(here,'results.json'),'utf8'));
  for (const file of ['board-server.mjs','app/board/sheet-book.js'])
    cpSync(join(here,'../..',file),join(dir,file));
  assert.equal(sha(readFileSync(server)),runs.baseline.sha256);
  execFileSync('git',['-c','core.autocrlf=false','apply',join(here,'candidate.patch')],{cwd:dir,windowsHide:true});
  assert.equal(sha(readFileSync(server)),runs.candidate.sha256);
  const {createBoardServer} = await import(pathToFileURL(server).href);
  return {dir,createBoardServer};
}

// Drive the real startup, request and shutdown handlers in process without a socket.
async function session(createBoardServer, root, run) {
  const server = createBoardServer({root,reviewsPath:join(root,source)});
  const [handle] = server.listeners('request');
  const request = async chapter => {
    const host = '127.0.0.1:12345';
    const body = JSON.stringify({chapter,field:'discussed',checked:true});
    const req = Object.assign(Readable.from(chapter ? [Buffer.from(body)] : []),{
      url:'/api/reviews', method:chapter ? 'PUT' : 'GET', socket:{localPort:12345},
      headers:{host,origin:'http://'+host,'content-type':'application/json'}
    });
    const response = {};
    await handle(req,{
      setHeader() {},
      writeHead(status,{ETag}) { Object.assign(response,{status,ETag}); return this; },
      end(bytes) { response.body = bytes.toString(); }
    });
    return response;
  };
  try {
    server.emit('listening');
    return await run(request);
  } finally { server.emit('close'); }
}

async function history({dir,createBoardServer}, world) {
  const root = join(dir,world);
  mkdirSync(root);
  if (world !== 'A') {
    const old = await session(createBoardServer,root,request => request('trial/old'));
    assert.equal(old.status,200);
    assert.deepEqual(JSON.parse(readFileSync(join(root,source))),tick('trial/old'));
    assert.equal(readFileSync(join(root,snapshot),'utf8'),script('trial/old'));
    const saved = join(dir,world+'-saved');
    mkdirSync(saved);
    renameSync(join(root,source),join(saved,source));
    if (world === 'B') renameSync(join(root,snapshot),join(saved,snapshot));
  }
  assert.deepEqual(readdirSync(root),world === 'C' ? [snapshot] : []);
  const result = await session(createBoardServer,root,async request =>
    ({read:await request(), edit:await request('trial/new')}));
  if (world === 'C') {
    assert.deepEqual(readdirSync(root),[snapshot]);
    assert.equal(readFileSync(join(root,snapshot),'utf8'),script('trial/old'));
  } else {
    assert.equal(readFileSync(join(root,source),'utf8'),result.edit.body);
    assert.equal(readFileSync(join(root,snapshot),'utf8'),script('trial/new'));
  }
  return result;
}

test('A fresh store and B restart after both files disappear give identical GETs, ETags and first edits', async t => {
  const fixture = await candidate(t);
  const a = await history(fixture,'A');
  const b = await history(fixture,'B');
  assert.deepEqual(b,a);
  const ok = body => ({status:200,ETag:'"'+sha(body)+'"',body});
  assert.deepEqual(a.read,ok('{}\n'));
  assert.deepEqual(a.edit,ok(JSON.stringify(tick('trial/new'),null,2)+'\n'));
});

test('C restart with only the snapshot returns 503 on GET and PUT and preserves the old tick', async t => {
  const {read,edit} = await history(await candidate(t),'C');
  assert.deepEqual(edit,read);
  assert.equal(read.status,503);
  assert.equal(read.ETag,undefined);
  assert.match(JSON.parse(read.body).error,/Missing workflow\/reviews\.json/);
});
