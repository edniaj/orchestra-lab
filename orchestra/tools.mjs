import {isUtf8} from 'node:buffer';
import {validPath, validateTree} from './snapshot.mjs';

const string = {type: 'string'};
const line = {type: 'integer', minimum: 1};
const range = {path: string, start: line, end: line};
const page = {prefix: string, skip: {type: 'integer', minimum: 0}};
const maxChars = 16384;
const pageChars = maxChars - 48; // Reserve space for a continuation hint.
const controls = /[\x00-\x08\x0e-\x1f\x7f]/;

function tool(name, description, properties, required = Object.keys(properties)) {
  return {type: 'function', name, description, inputSchema: {
    type: 'object', properties, required, additionalProperties: false,
  }};
}

function validate({properties, required}, args) {
  if (!args || typeof args !== 'object' || Array.isArray(args)
      || required.some(key => !Object.hasOwn(args, key))) throw Error('Missing tool arguments');
  for (const [key, value] of Object.entries(args)) {
    if (!Object.hasOwn(properties, key)) throw Error('Unknown tool argument');
    const spec = properties[key];
    const ok = spec.type === 'integer'
      ? Number.isSafeInteger(value) && value >= spec.minimum
      : typeof value === 'string' && value.isWellFormed() && !controls.test(value);
    if (!ok) throw Error('Invalid argument ' + key);
  }
}

function bounded(text, limit = maxChars) {
  if (typeof text !== 'string') throw Error('Expected a text result');
  const marker = '… [truncated]';
  return text.length <= limit ? text : text.slice(0, limit - marker.length).toWellFormed() + marker;
}

function decode(bytes) {
  if (!isUtf8(bytes)) return null;
  const text = bytes.toString('utf8');
  return controls.test(text) ? null : text;
}

function readText(files, path) {
  if (!files.has(path)) throw Error('No file at ' + path);
  const text = decode(files.get(path));
  if (text === null) throw Error('Binary file');
  return text;
}

// Scan incrementally so a short read does not allocate an array of every line.
function* lines(text) {
  for (let start = 0, n = 1; start < text.length; n++) {
    const newline = text.indexOf('\n', start);
    if (newline < 0) {
      yield [n, text.slice(start)];
      return;
    }
    yield [n, text.slice(start, newline)];
    start = newline + 1;
  }
}

function read(text, {start = 1, end = Infinity}) {
  if (start > end) throw Error('end precedes start');
  let output = '';
  for (const [n, row] of lines(text)) {
    if (n < start) continue;
    if (n > end) break;
    const numbered = n + ' ' + row;
    if (n - start >= 200 || (output && output.length + numbered.length > pageChars))
      return output + 'Continue at line ' + n + '.';
    output += bounded(numbered, pageChars) + '\n';
  }
  return output.slice(0, -1) || 'No lines at that range.';
}

function* matches(files, prefix, needle) {
  for (const path of [...files.keys()].sort()) {
    if (!path.startsWith(prefix)) continue;
    if (!needle) {
      yield path;
      continue;
    }
    const text = decode(files.get(path));
    if (!text || !text.toLowerCase().includes(needle)) continue;
    for (const [n, row] of lines(text)) {
      const at = row.toLowerCase().indexOf(needle);
      if (at < 0) continue;
      const start = Math.max(0, at - 100);
      const excerpt = row.slice(start, start + 300).toWellFormed();
      yield path + ':' + n + ' ' + (start ? '…' : '') + excerpt + (start + 300 < row.length ? '…' : '');
    }
  }
}

function search(files, {prefix = '', query = '', skip = 0}) {
  let output = '', shown = 0, skipped = 0;
  for (const match of matches(files, prefix, query.toLowerCase())) {
    if (skipped++ < skip) continue;
    if (shown === 50 || (shown && output.length + match.length > pageChars))
      return output + 'Continue with skip=' + (skip + shown) + '.';
    output += bounded(match, pageChars) + '\n';
    shown++;
  }
  return output.slice(0, -1) || 'No matches.';
}

function update(files, name, {path, content, old_text, new_text}) {
  const before = files.has(path) ? readText(files, path) : undefined;
  if (before === undefined && name !== 'write_file') throw Error('No file at ' + path);
  if (name === 'delete_file') {
    files.delete(path);
    return 'Deleted.';
  }
  if (name === 'edit_file') {
    const at = before.indexOf(old_text);
    if (!old_text || at < 0 || before.indexOf(old_text, at + 1) >= 0)
      throw Error('old_text must be nonempty and match exactly once');
    content = before.slice(0, at) + new_text + before.slice(at + old_text.length);
  }
  if (content === before) return 'No change.';
  const bytes = Buffer.from(content);
  if (before === undefined) validateTree(new Map(files).set(path, bytes));
  files.set(path, bytes);
  return 'Updated.';
}

export function workspaceTools({files, writes = [], check, base}) {
  validateTree(files);
  if (base) {
    validateTree(base);
    base = new Map(base);
  }
  const assigned = new Set(writes.map(validPath));
  const tools = [
    tool('list_files', 'List up to 50 sorted paths. Filter by prefix and page with skip.', page, []),
    tool('search_repo', 'Search for literal text, ignoring case. Empty query lists paths. Filter by prefix and page with skip.',
      {query: string, ...page}, ['query']),
    tool('read_file', 'Read up to 200 numbered lines. Optional start and end are one-based and inclusive.', range, ['path']),
  ];
  if (base) tools.push(tool('read_original', 'Read numbered lines from the original snapshot. Same range as read_file.', range, ['path']));
  if (assigned.size) tools.push(
    tool('write_file', 'Create or overwrite an assigned UTF-8 text file.', {path: string, content: string}),
    tool('edit_file', 'Replace a unique literal occurrence in an assigned text file.', {path: string, old_text: string, new_text: string}),
    tool('delete_file', 'Delete an assigned text file.', {path: string}),
  );
  if (check) tools.push(tool('run_checks', 'Run the configured checks on the current files.', {}));

  async function call(name, args = {}) {
    const spec = tools.find(tool => tool.name === name);
    if (!spec) throw Error('Tool unavailable');
    validate(spec.inputSchema, args);
    if (name === 'run_checks') return bounded(await check());
    if (name === 'list_files' || name === 'search_repo') return search(files, args);
    const path = validPath(args.path);
    if (name === 'read_file' || name === 'read_original')
      return read(readText(name === 'read_file' ? files : base, path), args);
    if (!assigned.has(path)) throw Error('File is not assigned for writing');
    return update(files, name, args);
  }
  return {tools: structuredClone(tools), call};
}
