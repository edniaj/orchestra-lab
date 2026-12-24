// Score a four-bit decision against the pinned pilot tests in a disposable copy.
import assert from 'node:assert/strict';
import { execFile } from 'node:child_process';
import { createHash } from 'node:crypto';
import { cpSync, mkdtempSync, readFileSync, realpathSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { basename, dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { promisify } from 'node:util';

const run = promisify(execFile);
const here = dirname(fileURLToPath(import.meta.url));
const root = join(here,'../..');
const server = 'board-server.mjs';
const tests = 'verify/board-server.test.mjs';
const policy = `    files.seen ||= !!lstatSync(files.snapshot, {throwIfNoEntry:false});
    if (files.seen) throw new MissingReviews();`;

export async function checkPolicy(bits) {
  if (typeof bits !== 'string' || !/^[01]{4}$/.test(bits))
    throw new TypeError('Expected exactly four binary digits');
  const expected = JSON.parse(readFileSync(join(here,'results.json'),'utf8'));
  const tempRoot = realpathSync(tmpdir());
  const dir = mkdtempSync(join(tempRoot,'notes-policy-'));
  const hash = file => createHash('sha256').update(readFileSync(join(dir,file))).digest('hex');
  const options = {cwd:dir,encoding:'utf8',timeout:100000,windowsHide:true};
  try {
    for (const file of ['app','.style','verify','verify.mjs',server])
      cpSync(join(root,file),join(dir,file),{recursive:true});
    for (const patch of ['checks','candidate'])
      await run('git',['-c','core.autocrlf=false','apply',join(here,patch+'.patch')],options);
    assert.equal(hash(tests),expected.checks.server,'Different server tests');
    assert.equal(hash('verify/reviews.mjs'),expected.checks.browser,'Different browser tests');
    assert.equal(hash(server),expected.runs.candidate.sha256,'Different candidate');

    const path = join(dir,server);
    const source = readFileSync(path,'utf8');
    assert.equal(source.split(policy).length,2,'Expected one missing-file policy');
    // Successful reads and writes already latch files.seen. A snapshot alone
    // must stay distinct from a source read, including after the startup sync.
    writeFileSync(path,source.replace(policy,`    const snapshot = !!lstatSync(files.snapshot, {throwIfNoEntry:false});
    const state = 2 * Number(files.seen) + Number(snapshot);
    if ('${bits}'[state] === '0') throw new MissingReviews();`));
    const sha256 = hash(server);
    const {NODE_TEST_CONTEXT, ...env} = process.env;
    const result = await run(process.execPath,['--test','--test-reporter=tap',tests],{...options,env})
      .catch(error => { if (error.code === 1) return error; throw error; });
    const output = result.stdout;
    assert.match(output,/^# tests 11$/m);
    const failed = [...output.matchAll(/^not ok \d+ - (.+)$/gm)].map(m=>m[1]);
    const passed = [...output.matchAll(/^ok \d+ - .+$/gm)].length;
    assert.equal(passed+failed.length,11,output);
    assert.match(output,new RegExp('^# pass '+passed+'$','m'));
    assert.match(output,new RegExp('^# fail '+failed.length+'$','m'));
    assert.equal(result.code ?? 0,failed.length ? 1 : 0,output);
    return {passed,failed,sha256};
  } finally {
    const actual = realpathSync(dir);
    assert.equal(dirname(actual),tempRoot);
    assert.match(basename(actual),/^notes-policy-[A-Za-z0-9]+$/);
    rmSync(actual,{recursive:true,force:true});
  }
}
