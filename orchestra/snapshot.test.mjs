import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { chmod, mkdir, mkdtempDisposable, readFile, rename, stat, symlink, unlink, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import test from 'node:test';
import { capture, digest, makePatch, validateTree, validPath } from './snapshot.mjs';

const temp = () => mkdtempDisposable(join(tmpdir(), 'orchestra-snapshot-test-'));
const tree = obj => new Map(Object.entries(obj).map(([key, value]) => [key, Buffer.from(value)]));

function git(cwd, ...args) {
  const env = Object.fromEntries(Object.entries(process.env).filter(([key]) => !/^GIT_/i.test(key)));
  return execFileSync('git', ['-c', 'core.autocrlf=false', ...args], {
    cwd, windowsHide: true, env: { ...env, GIT_CONFIG_NOSYSTEM: '1', GIT_CONFIG_GLOBAL: '/dev/null' },
  });
}

test('paths are canonical, portable and cannot address Git metadata', () => {
  for (const path of ['app/with spaces.md', '日本語/ñ.js', '.github/task', '-option']) {
    assert.equal(validPath(path), path);
  }
  for (const path of [null, '', '.', './x', 'a/.', 'a/../b', 'a//b', '/etc', 'a/', 'C:foo',
    'a\\b', 'x:stream', 'x\0y', 'x\ny', '\uD800', '.git/config', 'x/.GiT/config', 'GIT~1/log',
    '.gi\u200ct/config', 'a./x', 'a /x', 'aux.js', 'com1', 'conout$', 'LPT².txt', 'test?']) {
    assert.throws(() => validPath(path), /Unsafe/, JSON.stringify(path));
  }
});

test('trees reject aliases, parent files and non-byte values before any writes', async () => {
  for (const paths of [['a', 'A'], ['a', 'a/b'], ['A', 'a/b'], ['Foo/x', 'foo/y'], ['é', 'e\u0301']]) {
    for (const order of [paths, [...paths].reverse()]) {
      assert.throws(() => validateTree(new Map(order.map(p => [p, Buffer.alloc(0)]))));
    }
  }
  assert.throws(() => validateTree(new Map([['file', 'text']])), /Buffer/);
  await assert.rejects(makePatch(new Map(), tree({ '../outside': 'no' })), /Unsafe/);
});

test('digest covers the exact paths and bytes independently of map order', () => {
  const files = tree({ x: 'abc', 'dir/y': [0, 255] });
  assert.match(digest(files), /^[a-f0-9]{64}$/);
  assert.equal(digest(files), digest(new Map([...files].reverse())));
  assert.notEqual(digest(files), digest(tree({ x: 'abc', 'dir/Y': [0, 255] })));
  assert.notEqual(digest(files), digest(tree({ x: 'abc', 'dir/y': [0, 254] })));
  assert.notEqual(digest(tree({ a: 'bc' })), digest(tree({ ab: 'c' })));
});

test('capture reads working bytes including unstaged and untracked changes without touching the index', async () => {
  await using repo = await temp();
  const root = repo.path;
  git(root, 'init', '-q');
  await mkdir(join(root, 'sub'));
  await writeFile(join(root, 'gone'), 'staged');
  await writeFile(join(root, 'a.log'), 'tracked');
  git(root, 'add', '-f', '--', 'gone', 'a.log');
  const index = await readFile(join(root, '.git/index'));
  await unlink(join(root, 'gone'));
  await writeFile(join(root, '.gitignore'), '*.log\n');
  await writeFile(join(root, 'a.log'), 'dirty\r\n');
  await writeFile(join(root, 'ignored.log'), 'ignored');
  await writeFile(join(root, 'sub', 'new file'), Buffer.from([0, 255]));
  assert.deepEqual(await capture(root), tree({
    '.gitignore': '*.log\n', 'a.log': 'dirty\r\n', 'sub/new file': [0, 255],
  }));
  assert.deepEqual(await readFile(join(root, '.git/index')), index);
  await assert.rejects(capture(join(root, 'sub')), /root/);
});

test('capture rejects a tracked parent replaced by an external symlink or junction', async () => {
  await using fixture = await temp();
  const root = join(fixture.path, 'repo');
  const external = join(fixture.path, 'outside');
  const sub = join(root, 'sub');
  await mkdir(sub, { recursive: true });
  git(root, 'init', '-q');
  await writeFile(join(sub, 'tracked'), 'before');
  git(root, 'add', '-f', '--', 'sub/tracked');
  await rename(sub, external);
  await symlink(external, sub, process.platform === 'win32' ? 'junction' : 'dir');
  await assert.rejects(capture(root), /link/i);
  assert.equal(await readFile(join(external, 'tracked'), 'utf8'), 'before');
});

test('binary patch replays in Git and leaves its source untouched until explicitly applied', async () => {
  await using fixture = await temp();
  const root = join(fixture.path, 'work');
  await mkdir(root);
  git(root, 'init', '-q');
  await writeFile(join(root, 'script'), 'before\r\n');
  await chmod(join(root, 'script'), 0o755);
  await writeFile(join(root, 'remove'), 'old');
  await writeFile(join(root, 'image'), Buffer.from([0, 255, 0, 2]));
  git(root, 'add', '-f', '--all');
  const base = await capture(root);
  assert.deepEqual(await makePatch(base, new Map(base)), Buffer.alloc(0));
  const candidate = tree({
    script: 'after\r\n', image: [0, 255, 0, 3], 'sub/空 file': '', 'sub/new file': 'no newline',
  });
  const patch = await makePatch(base, candidate);
  assert.match(patch.toString(), /GIT binary patch/);
  assert.deepEqual(await capture(root), base);
  const path = join(fixture.path, 'change.patch');
  await writeFile(path, patch);
  git(root, 'apply', '--binary', '--whitespace=nowarn', path);
  assert.deepEqual(await capture(root), candidate);
  if (process.platform !== 'win32') assert.ok((await stat(join(root, 'script'))).mode & 0o100);
});
