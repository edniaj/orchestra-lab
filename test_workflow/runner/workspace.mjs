// Only the host opens a checkout and materializes a copy. Agent calls operate on text in memory.
import { isUtf8 } from 'node:buffer';
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { lstatSync, mkdirSync, readFileSync, realpathSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';

// Keep these in sync with cases/fixture.py, including validate_candidate().
const fixed = {
  M1: ['urls.py', 'models.py', 'routing.py', 'confirmations.py'],
  M2: ['urls.py', 'models.py'],
  M3: ['models.py', 'migrations/__init__.py', 'migrations/0001_initial.py',
       'migrations/0002_expand.py'],
  M4: ['urls.py', 'feed.py'],
};
const hash = value => createHash('sha256').update(value).digest('hex');
const readLimit = 100;
const searchLimit = 30;

function schema(name, description, properties, required) {
  return { type: 'function', name, description, inputSchema: {
    type: 'object', properties, required, additionalProperties: false,
  } };
}

const string = { type: 'string' };
const line = { type: 'integer', minimum: 1 };
const readers = [
  schema('read_file', `Read numbered lines of a repository text file. Optional start and end are one-based and inclusive. Up to ${readLimit} lines per call.`,
    { path: string, start: line, end: line }, ['path']),
  schema('search_repo', `Case-insensitive literal search of repository text. Empty query lists paths. Optional prefix filters repository paths. Up to ${searchLimit} hits. Use skip to page.`,
    { query: string, prefix: string, skip: { type: 'integer', minimum: 0 } }, ['query']),
];
const writers = [
  schema('write_file', 'Create or fully replace a Python file under pilotapp/. Use forward slashes. Respect the fixed files in SCENARIO.md.',
    { path: string, content: string }, ['path', 'content']),
  schema('edit_file', 'Replace exactly one literal occurrence of old_text in a Python file under pilotapp/. Include enough context for a unique match.',
    { path: string, old_text: string, new_text: string }, ['path', 'old_text', 'new_text']),
];

export function openWorkspace({ checkout, mission }) {
  if (!Object.hasOwn(fixed, mission)) throw new Error('Unknown mission');
  const root = realpathSync(checkout);
  const git = (...args) => execFileSync('git', ['-C', root, ...args], {
    encoding: 'utf8', windowsHide: true, maxBuffer: 16 * 1024 * 1024,
  });
  if (git('status', '--porcelain', '--untracked-files=normal')) {
    throw new Error('Expected a clean prepared checkout');
  }
  const head = git('rev-parse', 'HEAD').trim();
  const files = new Map();
  const directories = new Set();
  const appPaths = new Set();
  for (const entry of git('ls-tree', '-rz', head).split('\0')) {
    const match = /^100(?:644|755) blob ([a-f0-9]+)\t(.+)$/s.exec(entry);
    if (!match) continue; // Skip Git symlinks and submodules.
    const [, oid, path] = match;
    if (path.startsWith('pilotapp/')) appPaths.add(path);
    const parts = path.split('/');
    parts.pop();
    let dir = root;
    for (const part of parts) {
      dir = join(dir, part);
      if (directories.has(dir)) continue;
      if (!lstatSync(dir).isDirectory()) throw new Error(`Invalid directory for ${path}`);
      directories.add(dir);
    }
    const file = join(root, path);
    if (!lstatSync(file).isFile()) throw new Error(`Invalid tracked file ${path}`);
    const bytes = readFileSync(file);
    const blob = createHash('sha1').update(`blob ${bytes.length}\0`).update(bytes).digest('hex');
    if (blob !== oid) throw new Error(`Checkout differs from Git blob for ${path}`);
    if (!bytes.includes(0) && isUtf8(bytes)) files.set(path, bytes.toString('utf8'));
  }
  const protectedPaths = new Set(['__init__.py', 'settings.py', 'tests.py', ...fixed[mission]]
    .map(path => 'pilotapp/' + path));
  for (const path of ['SCENARIO.md', ...protectedPaths]) {
    if (!files.has(path)) throw new Error(`Incomplete mission checkout, missing ${path}`);
  }
  return new Workspace({ root, head, files, appPaths, protectedPaths });
}

function checkPath(base, edits, path) {
  // Portable Python paths also exclude traversal, alternate streams and Windows device names.
  if (typeof path !== 'string' || !/^pilotapp\/(?:[a-zA-Z0-9_]+\/)*[a-zA-Z0-9_]+\.py$/.test(path)
      || path.split('/').some(part => /^(?:con|prn|aux|nul|com[1-9]|lpt[1-9]|__pycache__)(?:\.py)?$/i.test(part))) {
    throw new Error('Use a portable pilotapp/ Python module path');
  }
  if (base.protectedPaths.has(path)) throw new Error(`Protected file ${path}`);
  if (base.appPaths.has(path) && !base.files.has(path)) throw new Error('Expected a text file');
  const parts = path.split('/');
  for (const existing of [...base.appPaths, ...edits.keys()]) {
    const other = existing.split('/');
    for (let i = 1; i < Math.min(parts.length, other.length); i++) {
      if (parts[i].toLowerCase() !== other[i].toLowerCase()) break;
      if (parts[i] !== other[i]) throw new Error(`Path case conflicts with ${existing}`);
    }
  }
}

function validateArgs(tool, args) {
  const { properties, required } = tool.inputSchema;
  if (!args || typeof args !== 'object' || Array.isArray(args)
      || required.some(key => !Object.hasOwn(args, key))) throw new Error('Missing tool arguments');
  for (const [key, value] of Object.entries(args)) {
    if (!Object.hasOwn(properties, key)) throw new Error('Unknown argument');
    const spec = properties[key];
    const valid = spec.type === 'integer'
      ? Number.isSafeInteger(value) && value >= spec.minimum
      : typeof value === 'string' && value.isWellFormed() && !value.includes('\0');
    if (!valid) throw new Error(`Invalid argument ${key}`);
  }
}

function linesOf(text) {
  if (!text) return [];
  const lines = text.split('\n');
  if (text.endsWith('\n')) lines.pop();
  return lines;
}

class Workspace {
  #base;
  #parent;
  #start;
  #edits;

  constructor(base, parent = null) {
    this.#base = base;
    this.#parent = parent;
    // Each fork snapshots the full overlay. Only immutable strings and the Git baseline are shared.
    this.#start = new Map(parent ? parent.#edits : []);
    this.#edits = new Map(this.#start);
  }

  tools({ write = false } = {}) {
    return structuredClone(write ? [...readers, ...writers] : readers);
  }

  get(path) {
    return this.#edits.get(path) ?? this.#base.files.get(path);
  }

  #revision() {
    const changes = [...this.#edits.keys()].sort().map(path => [path, hash(this.get(path))]);
    return hash(JSON.stringify([this.#base.head, changes]));
  }

  #read({ path, start = 1, end = Infinity }, record) {
    const text = this.get(path);
    if (text === undefined) {
      record.status = 'missing';
      throw new Error(`No repository text file at ${path}`);
    }
    record.source_revision = hash(text);
    if (end < start) throw new Error('end precedes start');
    const lines = linesOf(text);
    const last = Math.min(lines.length, start + readLimit - 1, end);
    if (last < start) {
      record.status = 'empty';
      return 'No lines at that range.';
    }
    record.start_line = start;
    const output = [];
    let chars = 0;
    for (let i = start; i <= last; i++) {
      const line = lines[i - 1];
      if (chars && chars + line.length > 16000) break;
      output.push(`${i} ${line.length > 16000 ? line.slice(0, 16000) + '… [truncated]' : line}`);
      chars += line.length + 1;
      record.end_line = i;
    }
    if (record.end_line < Math.min(lines.length, end)) output.push(`Continue at line ${record.end_line + 1}.`);
    return output.join('\n');
  }

  #search({ query, prefix = '', skip = 0 }, record) {
    const needle = query.toLowerCase();
    const output = [];
    const paths = new Set([...this.#base.files.keys(), ...this.#edits.keys()]);
    // Keep one lookup row and retain the revision of each displayed line in the raw event.
    record.excerpts = [];
    for (const path of [...paths].sort()) {
      if (!path.startsWith(prefix)) continue;
      if (!needle) {
        if (skip) skip--;
        else output.push(path);
      } else {
        const text = this.get(path);
        if (!text.toLowerCase().includes(needle)) continue;
        const lines = linesOf(text);
        let revision;
        for (let i = 0; i < lines.length; i++) {
          const match = lines[i].toLowerCase().indexOf(needle);
          if (match < 0) continue;
          if (skip) { skip--; continue; }
          revision ??= hash(text);
          const start = Math.max(0, match - 100);
          const excerpt = (start ? '…' : '') + lines[i].slice(start, start + 300)
            + (lines[i].length > start + 300 ? '…' : '');
          output.push(`${path}:${i + 1} ${excerpt}`);
          record.excerpts.push({ path, source_revision: revision, start_line: i + 1, end_line: i + 1 });
          if (output.length === searchLimit) break;
        }
      }
      if (output.length === searchLimit) break;
    }
    if (!output.length) record.status = 'empty';
    return output.join('\n') || 'No matches.';
  }

  call(name, args, { write = false, source, patch } = {}) {
    const reader = readers.find(tool => tool.name === name);
    if (reader) {
      const path = name === 'read_file' ? args?.path : args?.prefix;
      const fields = Object.keys(reader.inputSchema.properties);
      const record = {
        tool: name, source_revision: this.#revision(), path: typeof path === 'string' ? path : '',
        start_line: null, end_line: null, args_json: JSON.stringify(args ?? {}, fields),
        output_chars: 0, status: 'error', content_hash: null,
      };
      try {
        validateArgs(reader, args);
        record.status = 'ok';
        const output = name === 'read_file' ? this.#read(args, record) : this.#search(args, record);
        record.output_chars = output.length;
        record.content_hash = hash(output);
        return output;
      } catch (error) {
        if (record.status !== 'missing') record.status = 'error';
        throw error;
      } finally {
        source?.(record);
      }
    }

    const writer = writers.find(tool => tool.name === name);
    if (!writer || !write) throw new Error('Tool unavailable for this worker');
    validateArgs(writer, args);
    const { path, old_text, new_text } = args;
    checkPath(this.#base, this.#edits, path);
    const before = this.get(path);
    let after = args.content;
    if (name === 'edit_file') {
      if (before === undefined) throw new Error(`No file at ${path}`);
      const index = before.indexOf(old_text);
      if (!old_text || index < 0 || before.indexOf(old_text, index + 1) !== -1) {
        throw new Error('old_text must be nonempty and match exactly once');
      }
      after = before.slice(0, index) + new_text + before.slice(index + old_text.length);
    }
    if (after === before) return `No change to ${path}.`;
    this.#set(this.#edits, path, after);
    patch?.({
      tool: name, path, before_hash: before === undefined ? null : hash(before), after_hash: hash(after),
      before_chars: before?.length ?? null, after_chars: after.length,
    });
    return `Updated ${path}.`;
  }

  #set(edits, path, after) {
    if (after === this.#base.files.get(path)) edits.delete(path);
    else edits.set(path, after);
  }

  fork() {
    return new Workspace(this.#base, this);
  }

  diff() {
    const delta = [];
    for (const path of new Set([...this.#start.keys(), ...this.#edits.keys()])) {
      const before = this.#start.get(path) ?? this.#base.files.get(path) ?? null;
      const after = this.get(path);
      if (before !== after) delta.push({ path, before, after });
    }
    return delta;
  }

  merge(child) {
    if (!(child instanceof Workspace) || child.#parent !== this) throw new Error('Expected a direct fork');
    const merged = new Map(this.#edits);
    const changed = [];
    for (const { path, before, after } of child.diff()) {
      checkPath(this.#base, merged, path);
      const current = this.get(path) ?? null;
      if (current === after) continue;
      if (current !== before) throw new Error(`Merge conflict in ${path}`);
      this.#set(merged, path, after);
      changed.push(path);
    }
    this.#edits = merged;
    return changed;
  }

  materialize(dest) {
    const root = realpathSync(dest);
    if (root === this.#base.root) throw new Error('Use a fresh copy of the prepared checkout');
    for (const [path, text] of this.#edits) {
      const parts = path.split('/');
      const name = parts.pop();
      let dir = root;
      for (const [index, part] of parts.entries()) {
        dir = join(dir, part);
        const info = lstatSync(dir, { throwIfNoEntry: false });
        if (!info && index > 0) mkdirSync(dir);
        else if (!info?.isDirectory()) throw new Error(`Invalid destination directory for ${path}`);
      }
      const file = join(dir, name);
      const original = this.#base.files.get(path);
      if (original === undefined) {
        writeFileSync(file, text, { flag: 'wx' });
      } else {
        const info = lstatSync(file);
        if (!info.isFile() || info.nlink !== 1 || readFileSync(file, 'utf8') !== original) {
          throw new Error(`Expected an unmodified copy of ${path}`);
        }
        writeFileSync(file, text);
      }
    }
  }
}
