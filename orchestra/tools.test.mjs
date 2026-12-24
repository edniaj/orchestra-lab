import assert from 'node:assert/strict';
import test from 'node:test';
import {workspaceTools} from './tools.mjs';

function fixture() {
  return new Map([
    ['src/b.txt', Buffer.from('one\ntwo\nthree\n')],
    ['src/a.txt', Buffer.from('two words\nTWICE\n')],
    ['README.md', Buffer.from('one two')],
    ['raw.bin', Buffer.from('two\0bytes')],
  ]);
}

test('readers get only the snapshot, with literal searches and numbered lines', async () => {
  const {tools, call} = workspaceTools({files: fixture()});
  assert.deepEqual(tools.map(tool => tool.name), ['list_files', 'search_repo', 'read_file']);
  for (const {type, inputSchema} of tools) {
    assert.equal(type, 'function');
    assert.equal(inputSchema.additionalProperties, false);
  }
  assert.equal(await call('list_files', {prefix: 'src/'}), 'src/a.txt\nsrc/b.txt');
  assert.equal(await call('search_repo', {query: 'TWO', prefix: 'src/', skip: 1}), 'src/b.txt:2 two');
  assert.equal(await call('search_repo', {query: '.*'}), 'No matches.');
  assert.equal(await call('read_file', {path: 'src/b.txt', start: 2, end: 3}), '2 two\n3 three');
  for (const name of ['read_original', 'run_checks', 'edit_file', 'write_file', 'delete_file', 'shell'])
    await assert.rejects(call(name, {path: 'README.md', content: ''}), /unavailable/i);
});

test('writers can create, overwrite, edit and delete only exactly assigned text files', async () => {
  const files = fixture(), base = new Map(files);
  const path = 'src/new.txt', writes = [path, 'src/b.txt'];
  const {call} = workspaceTools({files, base, writes});
  writes.push('README.md');
  await assert.rejects(call('write_file', {path: 'README.md', content: ''}), /assigned/i);
  await assert.rejects(call('delete_file', {path: 'src/B.txt'}), /assigned/i);
  await assert.rejects(call('edit_file', {path, old_text: 'x', new_text: ''}), /no file/i);
  await call('write_file', {path, content: ''});
  assert.equal(files.get(path).length, 0);
  await call('write_file', {path, content: 'aaab\r\n'});
  for (const old_text of ['', 'aa', 'z'])
    await assert.rejects(call('edit_file', {path, old_text, new_text: ''}));
  await call('edit_file', {path, old_text: 'ab', new_text: '$&🌍'});
  assert.deepEqual(files.get(path), Buffer.from('aa$&🌍\r\n'));
  await call('delete_file', {path: 'src/b.txt'});
  assert.equal(files.has('src/b.txt'), false);
  assert.equal(await call('read_original', {path: 'src/b.txt', start: 2, end: 2}), '2 two');
  await assert.rejects(call('read_original', {path}), /no file/i);
  assert.deepEqual(base, fixture());
});

test('binary files cannot be read, replaced, edited or deleted', async () => {
  const files = fixture();
  files.set('bad.txt', Buffer.from([0xff, 0x74, 0x77, 0x6f]));
  const writes = ['raw.bin', 'bad.txt'];
  const {call} = workspaceTools({files, writes});
  assert.doesNotMatch(await call('search_repo', {query: 'two'}), /raw.bin|bad.txt/);
  for (const path of writes) {
    const bytes = Buffer.from(files.get(path));
    await assert.rejects(call('read_file', {path}), /binary/i);
    await assert.rejects(call('write_file', {path, content: 'x'}), /binary/i);
    await assert.rejects(call('edit_file', {path, old_text: 'two', new_text: 'x'}), /binary/i);
    await assert.rejects(call('delete_file', {path}), /binary/i);
    assert.deepEqual(files.get(path), bytes);
  }
});

test('unsafe and conflicting paths and malformed calls leave the tree unchanged', async () => {
  const files = fixture();
  for (const path of ['../out.txt', 'NUL.txt', 'src/file:alias', '.git/config', 'C:/out.txt'])
    assert.throws(() => workspaceTools({files, writes: [path]}));
  const {call} = workspaceTools({files, writes: ['src', 'src/A.txt', 'src/b.txt/sub', 'README.md']});
  for (const path of ['src', 'src/A.txt', 'src/b.txt/sub', '../out.txt', '.git/config'])
    await assert.rejects(call('write_file', {path, content: 'no'}));
  for (const content of [null, 1, {}, '\ud800', 'a\0b'])
    await assert.rejects(call('write_file', {path: 'README.md', content}));
  for (const args of [null, [], {}, {start: 1}, {path: 'README.md', start: 0},
    {path: 'README.md', start: 2, end: 1}, {path: 'README.md', extra: true}])
    await assert.rejects(call('read_file', args));
  await assert.rejects(call('search_repo', {query: 'x', skip: 0.5}));
  assert.deepEqual(files, fixture());
});

test('checks see the live revision and original reads remain stable across writes', async () => {
  const files = fixture(), path = 'README.md';
  const {call} = workspaceTools({files, base: files, writes: [path], check: () => files.get(path).toString()});
  await call('write_file', {path, content: 'edited'});
  assert.equal(await call('read_file', {path}), '1 edited');
  assert.equal(await call('run_checks'), 'edited');
  assert.equal(await call('read_original', {path}), '1 one two');
  await assert.rejects(call('run_checks', {command: 'anything'}));
});

test('large listings, matches, lines and check responses stay bounded', async () => {
  const files = new Map();
  for (let i = 0; i < 51; i++) files.set(String(i).padStart(2, '0'), Buffer.from('needle'));
  files.set('long', Buffer.from('z'.repeat(50000) + 'needle\nnext\n'));
  files.set('lines', Buffer.from('z\n'.repeat(201)));
  let calls = 0;
  const {call} = workspaceTools({files, check: async (...args) => {
    calls++;
    assert.deepEqual(args, []);
    return 'passed\n' + 'x'.repeat(50000);
  }});
  assert.match(await call('list_files'), /skip=50/);
  assert.match(await call('search_repo', {query: 'needle'}), /skip=50/);
  assert.match(await call('search_repo', {query: 'needle', skip: 50}), /long:1 .*needle/);
  assert.match(await call('read_file', {path: 'lines'}), /201/);
  assert.equal(await call('read_file', {path: 'long', start: 2}), '2 next');
  for (const text of [await call('read_file', {path: 'long'}), await call('run_checks')]) {
    assert.ok(text.length <= 16384);
    assert.match(text, /truncated/);
  }
  assert.equal(calls, 1);
});
