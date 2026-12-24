// Release-study fork of runner/workspace.mjs. Keep the scored Wave 1/2 runner frozen.
// Git object reads give each session immutable, byte-identical framework sources.
// No caller-provided paths are ever passed to Git.
import { isUtf8 } from 'node:buffer';
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { lstatSync, readFileSync, readdirSync } from 'node:fs';
import { join, relative, sep } from 'node:path';

export const hash = value => createHash('sha256').update(value).digest('hex');
export const pin = '47fe39af56ecd0ad73b9c7562511015e96b91b80';
export const root = import.meta.dirname;
const readLimit = 200;
const searchLimit = 50;

export function tree(base) {
  const files = new Map();
  const entries = readdirSync(base,{recursive:true,withFileTypes:true});
  for (const entry of entries) {
    if (entry.isSymbolicLink()) throw Error('Linked fixture');
    if (!entry.isFile()) continue;
    const full = join(entry.parentPath,entry.name);
    const key = relative(base,full).split(sep).join('/');
    if (key.split('/').includes('__pycache__') || key.endsWith('.pyc')) continue;
    if (!lstatSync(full).isFile()) throw Error('Expected regular file');
    files.set(key,readFileSync(full));
  }
  return files;
}

export function digest(files) {
  return hash(JSON.stringify([...files].map(([name,data])=>[name,hash(data)]).sort()));
}

let library;
function framework(){
  if (library) return library;
  const cwd = join(root,'../../.benchmarks/django-5.2.8');
  const git = (args,input) => execFileSync('git',args,{cwd,input,windowsHide:true,maxBuffer:256*1024*1024});
  const objects = git(['ls-tree','-rz',pin]).toString().split('\0').map(x =>
    /^100(?:644|755) blob ([a-f0-9]+)\t(.+)$/s.exec(x)).filter(Boolean);
  const data = git(['cat-file','--batch'],objects.map(m=>m[1]+'\n').join(''));
  const files = new Map();
  let p = 0;
  for(const [,oid,path] of objects) {
    const end = data.indexOf(10,p);
    const [id,type,size] = data.toString('ascii',p,end).split(' ');
    if(end<0 || oid!==id || type!=='blob' || !/^\d+$/.test(size)) throw Error('Git object mismatch');
    const bytes = data.subarray(end+1,end+1+Number(size));
    if (!bytes.includes(0) && isUtf8(bytes)) files.set(path,bytes.toString('utf8'));
    p = end+2+Number(size);
  }
  if(p!==data.length || !files.has('django/__init__.py')) throw Error('Incomplete Django tree');
  library=files;
  return files;
}

export function openWorkspace({project,protectedModules,overlay=new Map()}) {
  const files = new Map(framework());
  const appPaths = new Set();
  for (const path of project.keys()) {
    if(!path.includes('/') || /(^|\/)(?:scenario|agents)\.md$/i.test(path)) {
      throw Error('Unexpected shared guidance or root file '+path);
    }
  }
  for (const [path, data] of [...project,...overlay]) {
    if (files.has(path) || !isUtf8(data) || data.includes(0)) throw Error('Unexpected fixture file '+path);
    files.set(path,data.toString('utf8'));
    if (path.startsWith('pilotapp/')) appPaths.add(path);
  }
  const protectedPaths = new Set(['__init__.py','settings.py','tests.py',...protectedModules]
    .map(x=>'pilotapp/'+x));
  for (const path of protectedPaths) if(!files.has(path)) throw Error('Missing protected module '+path);
  const head=hash([pin,digest(project),digest(overlay)].join('\n'));
  return new Workspace({files,appPaths,protectedPaths,head});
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
  schema('write_file', 'Create or fully replace a Python module in the application. Use forward slashes. Configuration, contracts and supplied tests are read-only.',
    { path: string, content: string }, ['path', 'content']),
  schema('edit_file', 'Replace exactly one literal occurrence of old_text in a Python module in the application. Include enough context for a unique match.',
    { path: string, old_text: string, new_text: string }, ['path', 'old_text', 'new_text']),
];

function checkPath(base, edits, path) {
  // Portable Python paths also exclude traversal, alternate streams and Windows device names.
  if (typeof path !== 'string' || !/^pilotapp\/(?:[a-zA-Z0-9_]+\/)*[a-zA-Z0-9_]+\.py$/.test(path)
      || path.split('/').some(part => /^(?:con|prn|aux|nul|com[1-9]|lpt[1-9]|__pycache__)(?:\.py)?$/i.test(part))) {
    throw new Error('Use a portable application module path');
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

  // Visible checks need the entire tree, even on a helper's private snapshot.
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
