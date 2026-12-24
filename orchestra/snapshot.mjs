import { execFile } from 'node:child_process';
import { createHash } from 'node:crypto';
import { lstat, mkdir, mkdtempDisposable, readFile, readdir, realpath, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { dirname, join, relative, sep } from 'node:path';
import { promisify } from 'node:util';

const run = promisify(execFile);
const executables = new WeakMap();

// Some macOS filesystems ignore these characters when looking up a name.
const folded = path => path.normalize('NFC').replace(/[\u200c-\u200f\u202a-\u202e\u206a-\u206f\ufeff]/gu, '').toUpperCase();

export function validPath(path) {
  // Use the same spelling when addressing a Map, Git and a Windows or POSIX tree.
  if (typeof path !== 'string' || !path.isWellFormed() || folded(path).split('/').some(part =>
    !part || /[. ]$|[\x00-\x1f\x7f<>:"\\|?*]/u.test(part) ||
    /^(?:\.GIT|GIT~\d+)$/.test(part) ||
    /^(?:CON|PRN|AUX|NUL|CONIN\$|CONOUT\$|COM[0-9¹²³]|LPT[0-9¹²³]) *(?:\.|$)/.test(part)
  )) throw new Error(`Unsafe repository path: ${JSON.stringify(path)}`);
  return path;
}

export function validateTree(files) {
  const entries = new Map();
  for (const [path, bytes] of files) {
    if (!Buffer.isBuffer(bytes)) throw new TypeError(`Expected a Buffer for ${path}`);
    let prefix = '';
    for (const part of validPath(path).split('/')) {
      prefix = prefix ? `${prefix}/${part}` : part;
      const key = folded(prefix);
      const other = entries.get(key);
      if (other && prefix !== other) {
        throw new Error(`Conflicting repository paths: ${other} and ${path}`);
      }
      if (prefix !== path && files.has(prefix)) {
        throw new Error(`File used as directory: ${prefix} in ${path}`);
      }
      entries.set(key, prefix);
    }
  }
}

export function digest(files) {
  validateTree(files);
  const hash = createHash('sha256');
  for (const path of [...files.keys()].sort()) {
    const bytes = files.get(path);
    hash.update(path).update(`\0${bytes.length}\0`).update(bytes);
  }
  return hash.digest('hex');
}

async function git(cwd, args, isolated = false) {
  // Never inherit a GIT_DIR, GIT_WORK_TREE or GIT_INDEX_FILE from the caller.
  const env = Object.fromEntries(Object.entries(process.env).filter(([key]) => !/^GIT_/i.test(key)));
  if (isolated) Object.assign(env, {
    GIT_CEILING_DIRECTORIES: dirname(cwd),
    GIT_CONFIG_NOSYSTEM: '1', GIT_CONFIG_GLOBAL: '/dev/null', GIT_ATTR_NOSYSTEM: '1',
  });
  const options = ['--no-optional-locks', '-c', 'core.fsmonitor=false', '-c', 'core.longpaths=true'];
  if (isolated) options.push('-c', 'core.autocrlf=false', '-c', 'core.attributesfile=/dev/null');
  try {
    const result = await run('git', [...options, ...args], {
      cwd, env, encoding: 'buffer', windowsHide: true, maxBuffer: Infinity,
    });
    return result.stdout;
  } catch (error) {
    // git diff --no-index reports differences with exit code 1.
    if (args[0] === 'diff' && error.code === 1 && error.stdout?.length) return error.stdout;
    throw error;
  }
}

async function readEntry(root, path, executable) {
  let current = root;
  try {
    // A tracked directory may have been replaced with a link in the working tree.
    for (const part of path.split('/')) {
      current = join(current, part);
      const stat = await lstat(current);
      if (stat.isSymbolicLink()) throw new Error(`Symbolic link in repository path: ${path}`);
      if (stat.isDirectory()) continue;
      if (!stat.isFile()) throw new Error(`Expected a regular file: ${path}`);
      if (current !== join(root, path)) return; // A file replaced the parent directory.
      if (stat.mode & 0o100) executable.add(path);
      return await readFile(current);
    }
  } catch (error) {
    if (error.code !== 'ENOENT') throw error; // Locally deleted tracked file.
  }
}

export async function capture(repo) {
  const root = await realpath(repo);
  const location = await git(root, ['rev-parse', '--is-inside-work-tree', '--show-prefix']);
  if (location.toString() !== 'true\n\n') throw new Error('Expected the root of a Git working tree');
  const listing = await git(root, ['ls-files', '-z', '-t', '--stage', '--others', '--exclude-standard']);
  const records = new TextDecoder('utf-8', { fatal: true, ignoreBOM: true }).decode(listing);
  const files = new Map();
  const executable = new Set();
  for (const record of records.split('\0')) {
    if (!record) continue;
    // The '?' tag distinguishes untracked names from index metadata.
    const tracked = /^[HS] 100(?:644|755) [0-9a-f]+ 0\t(.*)$/s.exec(record);
    if (!tracked && !record.startsWith('? ')) {
      throw new Error(`Unsupported Git link, submodule or unresolved conflict: ${record.split('\t').at(-1)}`);
    }
    const path = validPath(tracked ? tracked[1] : record.slice(2));
    const bytes = await readEntry(root, path, executable);
    if (bytes) files.set(path, bytes);
  }
  validateTree(files);
  executables.set(files, executable);
  return files;
}

async function materialize(root, files, executable) {
  await mkdir(root);
  for (const [path, bytes] of files) {
    const file = join(root, path);
    await mkdir(dirname(file), { recursive: true });
    await writeFile(file, bytes, { flag: 'wx', mode: executable?.has(path) ? 0o755 : 0o644 });
  }
}

async function verifyReplay(root, candidate) {
  let count = 0;
  for (const entry of await readdir(root, { recursive: true, withFileTypes: true })) {
    if (entry.isDirectory()) continue;
    const file = join(entry.parentPath, entry.name);
    const path = relative(root, file).split(sep).join('/');
    if (!entry.isFile() || !candidate.get(path)?.equals(await readFile(file))) {
      throw new Error(`Patch replay differs from candidate: ${path}`);
    }
    count++;
  }
  if (count !== candidate.size) throw new Error('Patch replay did not create every candidate file');
}

export async function makePatch(base, candidate) {
  if (digest(base) === digest(candidate)) return Buffer.alloc(0);
  await using temp = await mkdtempDisposable(join(tmpdir(), 'orchestra-patch-'));
  const before = join(temp.path, 'a');
  await materialize(before, base, executables.get(base));
  await materialize(join(temp.path, 'b'), candidate, executables.get(base));
  // Naming the directories a and b gives git apply its usual one-level prefixes.
  const patch = await git(temp.path, [
    'diff', '--no-index', '--no-prefix', '--binary', '--no-renames', '--no-ext-diff', '--', 'a', 'b',
  ], true);
  const file = join(temp.path, 'change.patch');
  await writeFile(file, patch);
  await git(before, ['apply', '--binary', '--whitespace=nowarn', file], true);
  await verifyReplay(before, candidate);
  return patch;
}
