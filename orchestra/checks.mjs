// parallel/worktrees, parallel/run and poteto/runtime. Exercise the supplied
// revision in a clean directory. Only the owner supplies the command.
import {spawn, spawnSync} from 'node:child_process';
import {once} from 'node:events';
import {existsSync} from 'node:fs';
import {mkdir, mkdtemp, rm, writeFile} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {delimiter, dirname, isAbsolute, join, resolve} from 'node:path';
import {validateTree} from './snapshot.mjs';

const windows = process.platform === 'win32';
const outputLimit = 64 * 1024;

// Resolve the launcher before changing cwd. In particular, a codex.exe in
// the candidate tree must never be selected by Windows executable lookup.
function launcher(codex, directories) {
  if (typeof codex !== 'string' || !codex.trim()) throw Error('Missing Codex sandbox executable');
  if (isAbsolute(codex) || /[/\\]/.test(codex)) return resolve(codex);
  const name = windows && !/\.exe$/i.test(codex) ? codex + '.exe' : codex;
  for (const directory of directories) {
    const path = join(directory, name);
    if (existsSync(path)) return path;
  }
  throw Error('Cannot find Codex sandbox executable ' + codex);
}

function terminate(child, env) {
  if (!child.pid || child.exitCode !== null || child.signalCode !== null) return;
  if (windows) {
    const result = spawnSync(join(env.SystemRoot, 'System32', 'taskkill.exe'),
      ['/PID', String(child.pid), '/T', '/F'], {env, windowsHide: true, stdio: 'ignore', timeout: 5000});
    if (result.status !== 0) child.kill('SIGKILL');
  } else {
    // The detached launcher leads its own process group, including the check.
    try { process.kill(-child.pid, 'SIGKILL'); }
    catch { child.kill('SIGKILL'); }
  }
}

async function execute(binary, argv, cwd, env, signal) {
  const args = ['sandbox', '-c', 'sandbox_mode="workspace-write"',
    '-c', 'sandbox_workspace_write.network_access=false',
    '-c', 'sandbox_workspace_write.exclude_slash_tmp=true', '--', ...argv];
  const child = spawn(binary, args, {
    cwd, env, stdio: ['ignore', 'pipe', 'pipe'], shell: false, windowsHide: true, detached: !windows,
  });
  // Drain both pipes and retain the opening diagnostic and closing test summary.
  const edge = outputLimit / 2;
  let bytes = Buffer.alloc(0), truncated = false;
  function collect(chunk) {
    bytes = Buffer.concat([bytes, chunk]);
    if (bytes.length > outputLimit) {
      bytes = Buffer.concat([bytes.subarray(0, edge), bytes.subarray(-edge)]);
      truncated = true;
    }
  }
  child.stdout.on('data', collect);
  child.stderr.on('data', collect);
  const cancel = () => terminate(child, env);
  signal.addEventListener('abort', cancel, {once: true});
  try {
    const [code, reason] = await once(child, 'close').catch(error => {
      throw Error('Cannot launch Codex sandbox. ' + error.message, {cause: error});
    });
    signal.throwIfAborted();
    if (code === null) throw Error('Codex sandbox terminated by ' + reason);
    const output = truncated
      ? bytes.toString('utf8', 0, edge) + '\n[output truncated]\n' + bytes.toString('utf8', edge)
      : bytes.toString();
    return {code, output};
  } finally {
    signal.removeEventListener('abort', cancel);
  }
}

export async function runCheck({files, argv, codex = 'codex', signal, timeoutMs = 120_000}) {
  if (!Array.isArray(argv) || !argv.length ||
      [...argv].some(arg => typeof arg !== 'string' || arg.includes('\0')) || !argv[0].trim())
    throw Error('Checks require an explicit owner command as an argv array');
  if (!Number.isInteger(timeoutMs) || timeoutMs < 1 || timeoutMs > 2_147_483_647)
    throw Error('Invalid check timeout');
  const deadline = AbortSignal.timeout(timeoutMs);
  const stop = signal ? AbortSignal.any([signal, deadline]) : deadline;
  stop.throwIfAborted();
  if (!(files instanceof Map)) throw Error('Checks require a file snapshot');
  const command = [...argv];
  const tree = new Map(files);
  validateTree(tree);
  const directories = (process.env.PATH ?? '').split(delimiter).filter(isAbsolute);
  const binary = launcher(codex, directories);
  const root = await mkdtemp(join(tmpdir(), 'orchestra-check-'));
  try {
    const cwd = join(root, 'tree'), home = join(root, 'home'), temp = join(root, 'tmp');
    const env = {
      PATH: directories.join(delimiter), HOME: home, CODEX_HOME: join(root, 'codex'),
      TMPDIR: temp, TEMP: temp, TMP: temp,
    };
    if (windows) Object.assign(env, {SystemRoot: process.env.SystemRoot, USERPROFILE: home});
    for (const path of [cwd, home, temp, env.CODEX_HOME]) await mkdir(path);
    for (const [name, data] of tree) {
      stop.throwIfAborted();
      const file = join(cwd, name);
      await mkdir(dirname(file), {recursive: true});
      await writeFile(file, data, {flag: 'wx', signal: stop});
    }
    stop.throwIfAborted();
    return await execute(binary, command, cwd, env, stop);
  } catch (error) {
    // A cancelled write can otherwise mask the deadline with a generic AbortError.
    stop.throwIfAborted();
    throw error;
  } finally {
    await rm(root, {recursive: true, force: true, maxRetries: 5});
  }
}
