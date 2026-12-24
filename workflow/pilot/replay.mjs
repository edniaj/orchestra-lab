// Re-run saved implementations, without launching agents or writing to the checkout.
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { cpSync, mkdtempSync, readFileSync, realpathSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { basename, dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const root = join(here,'../..');
const vm = process.argv.includes('--vm');
const tempRoot = realpathSync(tmpdir());
const dir = mkdtempSync(join(tempRoot,'notes-research-'));
const hash = file => createHash('sha256').update(readFileSync(join(dir,file))).digest('hex');
const server = 'board-server.mjs';
const tests = 'verify/board-server.test.mjs';
const expected = JSON.parse(readFileSync(join(here,'results.json'),'utf8'));

function run(program,args,exit) {
  const r = spawnSync(program,args,{cwd:dir,encoding:'utf8',timeout:100000,windowsHide:true});
  if (r.error) throw r.error;
  assert.equal(r.status,exit,r.stdout + r.stderr);
  return r.stdout;
}
const patch = name => run('git',['-c','core.autocrlf=false','apply',join(here,name+'.patch')],0);
try {
  for (const file of ['app','.style','verify','verify.mjs',server])
    cpSync(join(root,file),join(dir,file),{recursive:true});
  patch('checks');
  assert.equal(hash(tests),expected.checks.server,'Different server tests');
  assert.equal(hash('verify/reviews.mjs'),expected.checks.browser,'Different browser tests');
  for (const [name,entry] of Object.entries(expected.runs)) {
    cpSync(join(root,server),join(dir,server));
    if (name!=='baseline') patch(name==='candidate'?name:'controls/'+name);
    assert.equal(hash(server),entry.sha256,name+' source changed');
    const output = run(process.execPath,['--test','--test-reporter=tap',tests],entry.failures.length?1:0);
    assert.match(output,/^# tests 11$/m);
    const failures = [...output.matchAll(/^not ok \d+ - (.+)$/gm)].map(m=>m[1]);
    assert.deepEqual(failures,entry.failures,output);
    console.log(name,11-failures.length+'/11',failures.length?'expected failures: '+failures.join(', '):'');
    if (!vm) continue;
    if (name==='baseline') {
      const result = run(process.execPath,['verify.mjs','reviews'],1);
      assert.ok(result.includes(expected.vm.baseline),result);
      console.log('VM reproduced the original failure');
    }
    if (name==='candidate') {
      // Check completed cancel and confirm interactions independently. See
      // dialog-order.mjs for the rapid-reopen case the original test exposed.
      if (!process.argv.includes('--original-timing')) {
        patch('dialog-test');
        assert.equal(hash('verify/shared.mjs'),expected.checks.orderedBoard,'Different board test');
      }
      const result = run(process.execPath,['verify.mjs','all'],0);
      for (const test of expected.vm.candidate) assert.ok(result.includes('PASS '+test),result);
      console.log(result.trim());
    }
  }
} finally {
  const actual = realpathSync(dir);
  assert.equal(dirname(actual),tempRoot);
  assert.match(basename(actual),/^notes-research-[A-Za-z0-9]+$/);
  rmSync(actual,{recursive:true,force:true});
}
