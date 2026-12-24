import { createHash, randomUUID } from 'node:crypto';
import { readFileSync, realpathSync, renameSync, rmSync, unwatchFile, watchFile, writeFileSync } from 'node:fs';
import { createServer } from 'node:http';
import { dirname, extname, join, sep } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import './app/board/sheet-book.js';

const sheets = globalThis.flowSheets();
const projectRoot = fileURLToPath(new URL('.', import.meta.url));
const types = {
  '.html':'text/html; charset=utf-8', '.js':'text/javascript; charset=utf-8',
  '.css':'text/css; charset=utf-8', '.svg':'image/svg+xml', '.png':'image/png'
};
const limit = 128 * 1024 ** 2;
const tag = bytes => '"' + createHash('sha256').update(bytes).digest('hex') + '"';

function parse(bytes) {
  const book = JSON.parse(new TextDecoder('utf-8', {fatal:true}).decode(bytes));
  if (!Array.isArray(book?.sheets)) throw new Error('Missing sheets');
  return sheets.read(book);
}

function fail(res, code, error) {
  res.writeHead(code, {'Content-Type':'application/json'}).end(JSON.stringify({error}));
}

function load(req, res, file, type = 'application/json') {
  const bytes = readFileSync(file);
  const etag = tag(bytes);
  if (req.headers['if-none-match'] === etag) return res.writeHead(304, {ETag:etag}).end();
  if (type === 'application/json') {
    try { parse(bytes); }
    catch { return fail(res, 503, 'Invalid workflow/board.json. Fix the file to resume syncing.'); }
  }
  res.writeHead(200, {'Content-Type':type, ETag:etag}).end(bytes);
}

async function readBody(req, res, maxBytes, sizeError) {
  if (req.headers['content-type']?.split(';')[0].trim() !== 'application/json')
    return fail(res, 415, 'Expected JSON.');
  if (Number(req.headers['content-length']) > maxBytes) return fail(res, 413, sizeError);
  const chunks = [];
  let size = 0;
  for await (const chunk of req) {
    size += chunk.length;
    if (size > maxBytes) return fail(res, 413, sizeError);
    chunks.push(chunk);
  }
  return Buffer.concat(chunks);
}

function replaceIfCurrent(file, bytes, isCurrent) {
  // Finish writing beside the file before comparing its current bytes. No await
  // between the comparison and atomic rename, so concurrent PUTs cannot interleave.
  const tmp = file + '.' + randomUUID() + '.tmp';
  try {
    writeFileSync(tmp, bytes, {flag:'wx', mode:0o600});
    if (!isCurrent()) return false;
    renameSync(tmp, file);
    return true;
  } finally {
    rmSync(tmp, {force:true});
  }
}

async function save(req, res, boardPath) {
  if (!req.headers['if-match']) return fail(res, 428, 'Read the board before saving.');
  const sizeError = 'Workbook exceeds 128 MiB.';
  const body = await readBody(req, res, limit, sizeError);
  if (!body) return;
  let bytes;
  try { bytes = Buffer.from(JSON.stringify(parse(body), null, 2) + '\n'); }
  catch { return fail(res, 422, 'Invalid workbook. The file was left unchanged.'); }
  if (bytes.length > limit) return fail(res, 413, sizeError);
  if (!replaceIfCurrent(boardPath, bytes, () => tag(readFileSync(boardPath)) === req.headers['if-match']))
    return fail(res, 412, 'The board changed on disk. Save a copy before reloading.');
  res.writeHead(204, {ETag:tag(bytes)}).end();
}

function readReviews(file) {
  try { return readFileSync(file); }
  catch (error) {
    if (error.code === 'ENOENT') return Buffer.from('{}\n');
    throw error;
  }
}

const chapterKey = key => typeof key === 'string' && /^[a-z0-9][a-z0-9-]*\/[a-z0-9][a-z0-9-]*$/.test(key);
const decodeJSON = bytes => JSON.parse(new TextDecoder('utf-8', {fatal:true}).decode(bytes));

function parseReviews(bytes) {
  const entries = decodeJSON(bytes);
  if (!entries || typeof entries !== 'object' || Array.isArray(entries) ||
      !Object.entries(entries).every(([chapter,state]) => chapterKey(chapter) &&
        typeof state?.discussed === 'boolean' && typeof state?.reviewed === 'boolean' &&
        Object.keys(state).length === 2))
    throw new Error('Invalid reviews');
  return entries;
}

// file:// Notes can load a sibling script. Generate it only from the same
// validated chapter IDs and booleans accepted by the HTTP endpoint.
function syncReviewSnapshot(file) {
  try {
    const bytes = readFileSync(file);
    const script = 'window.repoReviews = ' + JSON.stringify(parseReviews(bytes)) + ';\n';
    const snapshot = join(dirname(file),'reviews.snapshot.js');
    try { if (readFileSync(snapshot,'utf8') === script) return; }
    catch (error) { if (error.code !== 'ENOENT') throw error; }
    replaceIfCurrent(snapshot, script, () => bytes.equals(readFileSync(file)));
  } catch {
    // Preserve the last good snapshot when the source is missing, incomplete
    // or unavailable. A snapshot error must never fail a saved HTTP edit.
  }
}

async function reviews(req, res, file) {
  let change;
  if (req.method === 'PUT') {
    const body = await readBody(req, res, 1024, 'Send one checkbox at a time.');
    if (!body) return;
    try { change = decodeJSON(body); }
    catch { return fail(res, 422, 'Invalid JSON.'); }
    if (!chapterKey(change?.chapter) || !['discussed','reviewed'].includes(change.field) ||
        typeof change.checked !== 'boolean' || Object.keys(change).length !== 3)
      return fail(res, 422, 'Expected a chapter, field and boolean checked value.');
  }

  // Read after the request body arrives. Merge only this checkbox so a second
  // tab or an editor can update other chapters and fields independently.
  let bytes = readReviews(file);
  if (!change && req.headers['if-none-match'] === tag(bytes))
    return res.writeHead(304, {ETag:tag(bytes)}).end();
  let entries;
  try { entries = parseReviews(bytes); }
  catch { return fail(res, 503, 'Invalid workflow/reviews.json. Fix the file to resume syncing.'); }
  if (change) {
    const {chapter,field,checked} = change;
    entries[chapter] ??= {discussed:false, reviewed:false};
    entries[chapter][field] = checked;
    const updated = Buffer.from(JSON.stringify(entries, null, 2) + '\n');
    if (!replaceIfCurrent(file, updated, () => bytes.equals(readReviews(file))))
      return fail(res, 409, 'Reviews changed on disk. Retry the update.');
    bytes = updated;
    syncReviewSnapshot(file);
  }
  res.writeHead(200, {'Content-Type':'application/json', ETag:tag(bytes)}).end(bytes);
}

function serveAsset(res, root, path) {
  const type = types[extname(path)];
  if (!type || !/^\/(?:app|\.style)\/(?:[\w-]+\/)*[\w.-]+$/.test(path))
    return fail(res, 404, 'Not found.');
  let bytes;
  try {
    const file = realpathSync(join(root, path));
    if (!file.startsWith(join(root, path.split('/')[1]) + sep)) return fail(res, 404, 'Not found.');
    bytes = readFileSync(file);
  } catch { return fail(res, 404, 'Not found.'); }
  // Offline copies and unrelated static servers never opt into repo writes.
  if (path === '/app/board.html') bytes = bytes.toString().replace('<head>',
    '<head>\n  <meta name="board-api" content="/api/board" data-local>');
  if (path === '/app/notes.html') bytes = bytes.toString().replace('<head>',
    '<head>\n  <meta name="reviews-api" content="/api/reviews" data-local>');
  res.writeHead(200, {'Content-Type':type}).end(bytes);
}

export function createBoardServer({root = projectRoot, boardPath = join(root,'workflow','board.json'),
  mermaidPath = join(root,'workflow','execution.mmd'), reviewsPath = join(root,'workflow','reviews.json')} = {}) {
  root = realpathSync(root);
  const server = createServer(async (req,res) => {
    res.setHeader('Cache-Control','no-store');
    res.setHeader('Cross-Origin-Resource-Policy','same-origin');
    res.setHeader('X-Content-Type-Options','nosniff');
    res.setHeader('X-Frame-Options','SAMEORIGIN');
    const {host, origin} = req.headers;
    const port = req.socket.localPort;
    if (![ '127.0.0.1:'+port, 'localhost:'+port ].includes(host) ||
        ((origin !== undefined || req.method === 'PUT') && origin !== 'http://'+host))
      return fail(res, 403, 'Use the local board address.');
    const path = req.url.split('?')[0];
    if (path === '/api/board' || path === '/api/mermaid' || path === '/api/reviews') {
      if (['same-site','cross-site'].includes(req.headers['sec-fetch-site']))
        return fail(res, 403, 'Use the local board address.');
      if (path === '/api/mermaid') {
        if (req.method !== 'GET') return fail(res, 405, 'Expected GET.');
        try { return load(req,res,mermaidPath,'text/plain; charset=utf-8'); }
        catch { return fail(res, 503, 'Cannot access workflow/execution.mmd.'); }
      }
      if (path === '/api/reviews') {
        if (!['GET','PUT'].includes(req.method)) return fail(res, 405, 'Expected GET or PUT.');
        try { return await reviews(req,res,reviewsPath); }
        catch { return fail(res, 503, 'Cannot read or save workflow/reviews.json. Check the file and its permissions.'); }
      }
      try {
        if (req.method === 'GET') return load(req,res,boardPath);
        if (req.method === 'PUT') return await save(req,res,boardPath);
      } catch {
        return fail(res, 503, 'Cannot access workflow/board.json. Check the file and directory permissions.');
      }
      return fail(res, 405, 'Expected GET or PUT.');
    }
    if (req.method !== 'GET') return fail(res, 405, 'Expected GET.');
    if (path === '/') return res.writeHead(302, {Location:'/app/board.html#workflow-v0'}).end();
    serveAsset(res,root,path);
  });
  const sync = () => syncReviewSnapshot(reviewsPath);
  server.on('listening', () => {
    watchFile(reviewsPath, {interval:500, persistent:false}, sync);
    sync();
  });
  server.on('close', () => unwatchFile(reviewsPath, sync));
  return server;
}

if (process.argv[1] && pathToFileURL(process.argv[1]).href === import.meta.url) {
  const server = createBoardServer();
  server.listen(Number(process.env.PORT ?? 4327), '127.0.0.1', () => {
    console.log('Board ready at http://127.0.0.1:' + server.address().port + '/');
  });
}
