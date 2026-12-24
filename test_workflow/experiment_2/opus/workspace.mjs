// Participant-side in-memory Tryton tree. Unreleased records never enter a fork.
import { createHash } from 'node:crypto';

export const root = import.meta.dirname;
export const hash = value => createHash('sha256').update(value).digest('hex');
const readLimit = 200;
const searchLimit = 50;
const protectedPaths = new Set(['exchange/__init__.py', 'exchange/erp.py']);
const reserved = /^(?:con|prn|aux|nul|com[1-9]|lpt[1-9]|__pycache__)(?:\.|$)/i;
const withheld = /^(?:agents\.md|scenario\.md|hidden|reference|alternate|mutants|briefs|guides)$/i;
const validText = value => typeof value === 'string' && value.isWellFormed() && !value.includes('\0');

export function digest(files) {
  const pairs = files instanceof Map ? [...files] : Object.entries(files);
  return hash(JSON.stringify(pairs.map(([path, body]) => [path, hash(body)]).sort()));
}

function pathsFrom(object, kind, seen) {
  if (!object || ![Object.prototype, null].includes(Object.getPrototypeOf(object)) || Array.isArray(object))
    throw Error('Expected a source dictionary');
  const entries = Object.entries(object);
  for (const [path, value] of entries) {
    const parts = path.split('/');
    if (!validText(value) || path.length >= 170 || !/^(?:[a-zA-Z0-9_-]+\/)+[a-zA-Z0-9_.-]+$/.test(path)
        || parts.some(p => p.endsWith('.') || reserved.test(p) || withheld.test(p)))
      throw Error('Invalid project file');
    if (kind === 'library' ? parts[0] !== 'trytond' : /^trytond$/i.test(parts[0]))
      throw Error('Invalid package namespace');
    if (kind === 'update' && (/^(exchange|public)$/i.test(parts[0]) || /\.py$/i.test(path)))
      throw Error('Updates are read-only product records');
    if (/^(exchange|public)$/i.test(parts[0]) && !/^(exchange|public)\/(?:\w+\/)*\w+\.py$/.test(path))
      throw Error('Unexpected application path');
    if ((protectedPaths.has(path.toLowerCase()) && !protectedPaths.has(path)) || /^exchange\/erp\//i.test(path))
      throw Error('Protected module alias');
    let prefix = '';
    for (const [i, part] of parts.entries()) {
      prefix += (i ? '/' : '') + part;
      const key = prefix.toLowerCase();
      const previous = seen.get(key);
      const file = i === parts.length - 1;
      if (previous && (previous.path !== prefix || file || previous.file))
        throw Error('Duplicate or conflicting project path');
      seen.set(key, {path: prefix, file});
    }
  }
  return new Map(entries);
}

export function openWorkspace({starter, updates, library, map = ''}) {
  if (!Array.isArray(updates) || updates.length !== 4 || !validText(map) || (map && !map.trim()))
    throw Error('Expected four evidence releases and an optional map');
  const seen = new Map();
  const files = pathsFrom(library, 'library', seen);
  const project = pathsFrom(starter, 'starter', seen);
  const releases = Array.from(updates, next => pathsFrom(next, 'update', seen));
  for (const [path, body] of project) files.set(path, body);
  // Keep checkout revisions comparable across arms. Map exposure is recorded separately.
  const head = digest(files);
  if (map) files.set('AGENTS.md', map);
  const appPaths = new Set([...project.keys()].filter(p => p.startsWith('exchange/')));
  const ws = new Workspace({files, protectedPaths, appPaths, head, stage: 0}, null, releases);
  ws.advance();
  return ws;
}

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
  schema('write_file', 'Create or replace a Python module in exchange/. Use forward slashes. The package root __init__.py and erp.py are read-only.',
    { path: string, content: string }, ['path', 'content']),
  schema('edit_file', 'Replace exactly one literal occurrence of old_text in a Python module in the application. Include enough context for a unique match.',
    { path: string, old_text: string, new_text: string }, ['path', 'old_text', 'new_text']),
];

function checkPath(base, edits, path) {
  // Portable Python paths also exclude traversal, alternate streams and Windows device names.
  if (typeof path !== 'string' || path.length >= 170 || !/^exchange\/(?:\w+\/)*\w+\.py$/.test(path)
      || path.split('/').some(part => reserved.test(part))) {
    throw new Error('Use a portable application module path');
  }
  // A package of the same name takes precedence over erp.py on import.
  if (base.protectedPaths.has(path.toLowerCase()) || /^exchange\/erp\//i.test(path))
    throw new Error(`Protected file ${path}`);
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
  #releases;

  constructor(base, parent = null, releases = null) {
    this.#releases = releases;
    this.#base = base;
    this.#parent = parent;
    // Only the lead holds the pending deliveries. The visible base is immutable per release.
    this.#start = new Map(parent ? parent.#edits : []);
    this.#edits = new Map(this.#start);
  }

  get stage() { return this.#base.stage; }

  advance() {
    if (this.#parent || !this.#releases || this.stage >= this.#releases.length)
      throw Error('No further release available');
    const next = this.#releases[this.stage];
    const files = new Map(this.#base.files);
    for (const [path, body] of next) files.set(path, body);
    const head = hash(JSON.stringify([this.#base.head, this.stage + 1, digest(next)]));
    this.#base = {...this.#base, files, head, stage: this.stage + 1};
    return this.stage;
  }

  tools({ write = false } = {}) {
    return structuredClone(write ? [...readers, ...writers] : readers);
  }

  get(path) {
    return this.#edits.get(path) ?? this.#base.files.get(path);
  }

  revision() { return this.#revision(); }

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
    // File listings are distinct from displayed source lines.
    record.excerpts = [];
    for (const path of [...paths].sort()) {
      if (!path.startsWith(prefix)) continue;
      if (!needle) {
        if (skip) skip--;
        else {
          output.push(path);
          record.excerpts.push({path, listing:true});
        }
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

  // Visible checks include existing edits inherited from the lead.
  // diff() compares only with the fork point for conflict-aware integration.
  changesFromBaseline() {
    return [...this.#edits].map(([path, after]) => ({
      path, before:this.#base.files.get(path) ?? null, after
    }));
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

}
