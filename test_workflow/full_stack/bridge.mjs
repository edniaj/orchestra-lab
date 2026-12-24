// One runner owns the workspace. Each MCP stdio process is just a pipe to it.
import {randomBytes} from 'node:crypto';
import {once} from 'node:events';
import {connect, createServer} from 'node:net';
import {createInterface} from 'node:readline';

const host = '127.0.0.1';
const versions = ['2025-11-25', '2025-06-18', '2025-03-26', '2024-11-05'];
const object = value => value !== null && typeof value === 'object' && !Array.isArray(value);

async function respond(line, tools, call) {
  let request;
  const error = (code, message, id = null) => ({jsonrpc:'2.0', id, error:{code, message}});
  try { request = JSON.parse(line); }
  catch { return error(-32700, 'Parse error'); }
  if (request?.jsonrpc !== '2.0' || typeof request.method !== 'string')
    return error(-32600, 'Invalid request');
  const {id, method, params} = request;
  if (id === undefined) return; // notifications/initialized and other notifications
  if (typeof id !== 'string' && !Number.isSafeInteger(id)) return error(-32600, 'Invalid request');
  const reply = result => ({jsonrpc:'2.0', id, result});
  if (method === 'ping') return reply({});
  if (method === 'initialize') return reply({
    protocolVersion: versions.includes(params?.protocolVersion) ? params.protocolVersion : versions[0],
    capabilities: {tools:{}},
    serverInfo: {name:'project', version:'1.0.0'},
  });
  if (method === 'tools/list') return reply({tools});
  if (method !== 'tools/call') return error(-32601, 'Method not found', id);
  const {name, arguments:args = {}} = params ?? {};
  if (!tools.some(tool => tool.name === name) || !object(args))
    return error(-32602, 'Invalid tool or arguments', id);
  try {
    const text = await call(name, args);
    if (typeof text === 'string') return reply({content:[{type:'text', text}]});
  } catch { /* Handler exceptions may contain private host details. */ }
  return reply({isError:true, content:[{type:'text', text:'Project tool failed.'}]});
}

export async function openBridge({tools, call, signal}) {
  signal?.throwIfAborted();
  const published = tools.map(({name, description, inputSchema}) => ({name, description, inputSchema}));
  const secret = randomBytes(32).toString('hex');
  const sockets = new Set();
  async function serve(socket) {
    const lines = createInterface({input:socket, crlfDelay:Infinity});
    let authenticated = false;
    for await (const line of lines) {
      if (socket.destroyed) return;
      if (!authenticated) {
        if (line !== secret) return socket.destroy();
        authenticated = true;
        socket.setTimeout(0);
        continue;
      }
      const response = await respond(line, published, call);
      if (socket.destroyed) return;
      if (response) socket.write(JSON.stringify(response) + '\n');
    }
    socket.end();
  }
  const server = createServer({allowHalfOpen:true}, socket => {
    sockets.add(socket);
    socket.once('close', () => sockets.delete(socket));
    socket.setTimeout(5000, () => socket.destroy());
    socket.on('error', () => socket.destroy());
    serve(socket).catch(() => socket.destroy());
  });
  server.listen({host, port:0});
  await once(server, 'listening');
  let closing;
  function close() {
    signal?.removeEventListener('abort', close);
    closing ??= new Promise(resolve => {
      server.close(resolve);
      for (const socket of sockets) socket.destroy();
    });
    return closing;
  }
  signal?.addEventListener('abort', close, {once:true});
  if (signal?.aborted) {
    await close();
    signal.throwIfAborted();
  }
  const project = {
    command: process.execPath,
    args: [import.meta.filename, String(server.address().port)],
    env: {PROJECT_BRIDGE_SECRET:secret},
  };
  return {config:{mcpServers:{project}}, close};
}

if (import.meta.main) {
  const socket = connect({host, port:Number(process.argv[2])});
  socket.on('error', () => { process.exitCode = 1; });
  socket.once('close', () => process.stdin.destroy());
  process.stdin.on('error', () => socket.destroy());
  process.stdout.on('error', () => socket.destroy());
  socket.write(process.env.PROJECT_BRIDGE_SECRET + '\n');
  process.stdin.pipe(socket).pipe(process.stdout);
}
