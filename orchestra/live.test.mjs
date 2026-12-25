// Opt in explicitly. This checks the real local transport, workspace and sandbox,
// with no benchmark files, private code or existing project data.
import test from 'node:test';
import assert from 'node:assert/strict';
import {execFile} from 'node:child_process';
import {mkdtempDisposable,mkdir,writeFile,readFile} from 'node:fs/promises';
import {join} from 'node:path';
import {tmpdir} from 'node:os';
import {fileURLToPath} from 'node:url';
import {promisify} from 'node:util';
const run = promisify(execFile);

test('live Codex can deliver a verified patch and leaves the source alone',
  {skip:process.env.ORCHESTRA_LIVE !== '1'}, async()=>{
    await using temp = await mkdtempDisposable(join(tmpdir(),'orchestra-integration-'));
    const repo = join(temp.path,'project');
    await mkdir(repo);
    await run('git',['init','-q'],{cwd:repo,windowsHide:true});
    const before = 'export const count = xs => xs.length + 1;\n';
    await writeFile(join(repo,'count.mjs'),before);
    await writeFile(join(repo,'check.mjs'),[
      "import assert from 'node:assert/strict';",
      "import {count} from './count.mjs';",
      "assert.equal(count([]),0); console.log('empty ok');",
      "assert.equal(count([1,1,2]),3); console.log('three including duplicates ok');",
    ].join('\n'));
    const brief = {model:process.env.ORCHESTRA_MODEL || 'gpt-6.3-astra',effort:'medium',repo,
      request:'Correct the off-by-one error in the existing array count function in count.mjs. Only edit count.mjs. Keep the public API and checks unchanged.',
      cases:['An empty array counts as zero.','Three elements including duplicates count as three.'],
      confirmed:true,directoryMaps:false,checks:[[process.execPath,'check.mjs']],retries:0};
    const input = join(temp.path,'brief.json');
    await writeFile(input,JSON.stringify(brief));
    const cli = fileURLToPath(new URL('../orchestra.mjs',import.meta.url));
    const mode = process.env.ORCHESTRA_ARENA==='1' ? '/arena' : 'run';
    const result = await run(process.execPath,[cli,mode,input],{windowsHide:true});
    console.log(result.stderr);
    const summary = JSON.parse(result.stdout);
    if (mode==='/arena') {
      assert.equal(summary.arena.verification.status,'pass');
      assert.equal(Object.keys(summary.arena.scores).length,2);
      assert.match(summary.arena.crossJudge,/Skipped/);
    }
    assert.equal(summary.phase,'delivered');
    assert.deepEqual(summary.changed,['count.mjs']);
    assert.deepEqual(summary.checks,[{id:0,code:0}]);
    assert.equal(await readFile(join(repo,'count.mjs'),'utf8'),before);
    const dir = result.stderr.split(/\r?\n/)[0].slice('Run directory '.length);
    const patch = join(dir,'changes.patch');
    await run('git',['-c','core.autocrlf=false','apply','--binary','--whitespace=nowarn',patch],{cwd:repo,windowsHide:true});
    assert.match(await readFile(join(repo,'count.mjs'),'utf8'),/count/);
    // The owner command was already run in the sandbox. Never run generated code on host.
  });
