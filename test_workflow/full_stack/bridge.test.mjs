import assert from 'node:assert/strict';
import {spawn} from 'node:child_process';
import {once} from 'node:events';
import {createInterface} from 'node:readline';
import test from 'node:test';
import {openBridge} from './bridge.mjs';

const tool = {
  name:'read_file', description:'Read the participant file.',
  inputSchema:{type:'object', properties:{path:{type:'string'}}, additionalProperties:false},
};
const rpc = (id, method, params) => JSON.stringify({jsonrpc:'2.0', id, method, params}) + '\n';
const read = (id, args) => rpc(id, 'tools/call', {name:tool.name, arguments:args});

async function fixture(t, call, signal) {
  const {config, close} = await openBridge({tools:[{type:'function', ...tool}], call, signal});
  t.after(close);
  const {command, args, env} = config.mcpServers.project;
  function client(overrides = {}) {
    const child = spawn(command, args, {
      windowsHide:true, timeout:5000, env:{...process.env, ...env, ...overrides},
    });
    const closed = once(child, 'close');
    t.after(() => { if (child.exitCode === null) child.kill(); });
    const lines = createInterface({input:child.stdout})[Symbol.asyncIterator]();
    let stderr = '';
    child.stderr.on('data', chunk => { stderr += chunk; });
    return {
      send: text => child.stdin.write(text),
      end: text => child.stdin.end(text),
      async next() { return JSON.parse((await lines.next()).value); },
      async done() {
        const [code, signal] = await closed;
        assert.equal(signal, null);
        assert.equal(stderr, '');
        assert.equal((await lines.next()).done, true);
        return code;
      },
    };
  }
  return {client, close, env};
}

test('stdio negotiates MCP and exposes only the project descriptors', async t => {
  const calls = [];
  const {client} = await fixture(t, async (...args) => { calls.push(args); return '1 你好\n2 end'; });
  const peer = client();
  peer.send(rpc(0, 'initialize', {protocolVersion:'2025-06-18'}));
  const init = await peer.next();
  assert.equal(init.id, 0);
  assert.equal(init.result.protocolVersion, '2025-06-18');
  assert.deepEqual(init.result.capabilities, {tools:{}});
  peer.send(rpc(undefined, 'notifications/initialized') + rpc('p', 'ping') + rpc(2, 'tools/list'));
  assert.deepEqual(await peer.next(), {jsonrpc:'2.0', id:'p', result:{}});
  assert.deepEqual((await peer.next()).result.tools, [tool]);
  const request = read(3, {path:'目录/file.py'});
  peer.send(request.slice(0, 28));
  peer.end(request.slice(28));
  assert.deepEqual((await peer.next()).result.content, [{type:'text', text:'1 你好\n2 end'}]);
  assert.deepEqual(calls, [['read_file', {path:'目录/file.py'}]]);
  assert.equal(await peer.done(), 0);
});

test('malformed frames, unknown names and handler errors disclose no host details', async t => {
  const calls = [];
  const {client} = await fixture(t, async (...args) => { calls.push(args); throw Error('host detail'); });
  const peer = client();
  peer.end('bad json\nnull\n' + rpc(1, 'resources/list') + rpc(2, 'tools/call', {name:'constructor'})
    + read(3, []) + read(undefined) + read(4));
  for (const code of [-32700, -32600, -32601, -32602, -32602])
    assert.equal((await peer.next()).error.code, code);
  const failure = await peer.next();
  assert.equal(failure.result.isError, true);
  assert.doesNotMatch(JSON.stringify(failure), /host detail/);
  assert.deepEqual(calls, [['read_file', {}]]);
  assert.equal(await peer.done(), 0);
});

test('run secrets isolate clients and abort closes connected agents', async t => {
  const controller = new AbortController();
  let calls = 0;
  const first = await fixture(t, async () => String(++calls), controller.signal);
  const other = await fixture(t, async () => 'other');
  const wrong = first.client(other.env);
  wrong.end(read(1));
  await wrong.done();
  assert.equal(calls, 0);
  const agents = [first.client(), first.client()];
  for (const peer of agents) peer.send(read(1));
  const replies = await Promise.all(agents.map(peer => peer.next()));
  assert.deepEqual(replies.map(r => r.result.content[0].text).sort(), ['1', '2']);
  controller.abort();
  await Promise.all(agents.map(peer => peer.done()));
  await first.close();
  const stale = first.client();
  stale.end(read(2));
  assert.equal(await stale.done(), 1);
  assert.equal(calls, 2);
  const fresh = other.client();
  fresh.end(read(2));
  assert.equal((await fresh.next()).result.content[0].text, 'other');
  assert.equal(await fresh.done(), 0);
  await assert.rejects(openBridge({tools:[], signal:controller.signal}), {name:'AbortError'});
});

test('close disconnects without waiting on a handler and discards queued requests', async t => {
  const started = Promise.withResolvers();
  const pending = Promise.withResolvers();
  const calls = [];
  const bridge = await fixture(t, async (name, args) => {
    calls.push(args);
    started.resolve();
    return pending.promise;
  });
  const peer = bridge.client();
  peer.send(read(1, {path:'first'}) + read(2, {path:'second'}));
  await started.promise;
  await bridge.close();
  await peer.done();
  pending.resolve('late response');
  await new Promise(resolve => setImmediate(resolve));
  assert.deepEqual(calls, [{path:'first'}]);
});
