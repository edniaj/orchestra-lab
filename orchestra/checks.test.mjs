import assert from 'node:assert/strict';
import {existsSync} from 'node:fs';
import {dirname, join} from 'node:path';
import test from 'node:test';
import {runCheck} from './checks.mjs';

const files = new Map();
const argv = [process.execPath, '-e', 'console.log(process.versions.node)'];

test('real local Codex sandbox runs Node and captures its output', async () => {
  const result = await runCheck({files, argv});
  assert.equal(result.code, 0, result.output);
  assert.equal(result.output.trim(), process.versions.node);
});

test('parallel checks use private snapshots, literal argv and a clean environment', async t => {
  const key = 'ORCHESTRA_PRIVATE_TEST_VALUE';
  const prior = process.env[key];
  process.env[key] = 'not for checks';
  t.after(() => {
    if (prior === undefined) delete process.env[key];
    else process.env[key] = prior;
  });
  const script = Buffer.from(`
    import {readFileSync, realpathSync} from 'node:fs';
    console.log(JSON.stringify({
      data: readFileSync('fixture/data.bin').toString('hex'),
      cwd: realpathSync('.'), home: realpathSync(process.env.HOME), secret: process.env.${key},
      arg: process.argv[2],
    }));
  `);
  const literal = 'two words & $HOME | %PATH%';
  const roots = await Promise.all([0, 255].map(async value => {
    const data = Buffer.from([value]);
    const snapshot = new Map([['check.mjs', script], ['fixture/data.bin', data]]);
    const result = await runCheck({files: snapshot, argv: [process.execPath, 'check.mjs', literal]});
    assert.equal(result.code, 0, result.output);
    const {cwd, home, secret, arg, data: actual} = JSON.parse(result.output);
    assert.equal(actual, data.toString('hex'));
    assert.equal(secret, undefined);
    assert.equal(arg, literal);
    assert.notEqual(cwd, process.cwd());
    const root = dirname(cwd);
    assert.equal(dirname(home), root);
    assert.equal(existsSync(root), false);
    return root;
  }));
  assert.notEqual(roots[0], roots[1]);
});

test('nonzero status and stderr survive the sandbox', async () => {
  const command = [process.execPath, '-e', 'console.log("observed"); console.error("mismatch"); process.exitCode = 17'];
  const result = await runCheck({files, argv: command});
  assert.equal(result.code, 17, result.output);
  assert.match(result.output, /observed/);
  assert.match(result.output, /mismatch/);
});

test('large output is drained and marked as truncated', async () => {
  const command = [process.execPath, '-e', 'process.stdout.write("start" + "x".repeat(300000) + "summary")'];
  const result = await runCheck({files, argv: command});
  assert.equal(result.code, 0, result.output.slice(0, 100));
  assert.match(result.output.trim(), /^startx+\n\[output truncated\]\nx+summary$/);
  assert.ok(result.output.length < 66000);
});

test('invalid input and a missing launcher fail without running outside Codex', async () => {
  for (const invalid of [undefined, 'node --version', [], [' '], ['node', 0], ['node', 'a\0b']])
    await assert.rejects(runCheck({files, argv: invalid}), /argv/);
  const unsafe = new Map([['../outside', Buffer.from('bad')]]);
  await assert.rejects(runCheck({files: unsafe, argv}), /unsafe/i);
  const codex = join(process.cwd(), 'no-such-orchestra-launcher.exe');
  await assert.rejects(runCheck({files, argv, codex}), /Cannot launch Codex sandbox/);
});

test('checks respect cancellation and timeouts', async () => {
  const signal = AbortSignal.abort(new Error('cancelled'));
  await assert.rejects(runCheck({files, argv, signal}), /cancelled/);
  await assert.rejects(runCheck({files, argv, timeoutMs: 0}), /timeout/);
  const command = [process.execPath, '-e', 'setTimeout(() => {}, 5000)'];
  await assert.rejects(runCheck({files, argv: command, timeoutMs: 500}), {name: 'TimeoutError'});
});
