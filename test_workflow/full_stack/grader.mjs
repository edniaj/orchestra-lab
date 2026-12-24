// Host only. The project tool exposes checkPublic. Final grading runs after submission.
import {execFile, execFileSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import {readFileSync} from 'node:fs';
import {join, resolve} from 'node:path';

const root = resolve(import.meta.dirname, '../..');
const python = join(root, '.benchmarks/opus-env/Scripts/python.exe');
const read = path => JSON.parse(readFileSync(path, 'utf8'));
const manifest = read(join(import.meta.dirname, 'missions.json'));
const options = {windowsHide:true, encoding:'utf8', maxBuffer:64 * 1024 * 1024};
// Original protocols in experiment_2/progressive/prepare.py, before adding navigation.
const pins = {
  v4:'08b77f6197d595ab6a50861bc11215518b293044f28e1ed123cddee56bbb9a4e',
  v5:'5ef5193c0085c3266e56c483452d13fbe74d338719910578b9f6af46a2c54188',
};
const missions = new Map();
let library;

function prepare(cohort) {
  if (!Object.hasOwn(pins, cohort)) throw Error('Unknown grading cohort');
  // The two Python studies have identically named modules and different fixtures.
  const cwd = join(root, 'test_workflow/experiment_2/workflow_' + cohort);
  const plan = JSON.parse(execFileSync(python, ['-B', 'study.py', '--verified'], {...options, cwd}));
  const {freeze} = plan;
  if (plan.block !== pins[cohort] || freeze.sources !== manifest.catalog.sha256)
    throw Error('Verified study differs from the pinned protocol');
  if (!library) {
    const bytes = readFileSync(plan.library);
    if (createHash('sha256').update(bytes).digest('hex') !== freeze.sources)
      throw Error('Source catalog changed');
    library = JSON.parse(bytes);
  }
  for (const [id, domain] of Object.entries(freeze.domains)) {
    const entry = manifest.missions.find(row => row.id === id);
    if (entry?.cohort !== cohort || entry.domain !== domain || entry.participant_sha256 !== freeze.participants[id])
      throw Error('Mission differs from manifest ' + id);
    const {controls} = read(join(cwd, 'checks/validated', domain + '.json'));
    const faults = Object.keys(controls).filter(key => key.startsWith('fault-')).length;
    missions.set(id, {cwd, cohort, block:plan.block, freeze, project:plan.projects[id], faults, title:entry.title});
  }
}

function lookup(id) {
  const entry = manifest.missions.find(row => row.id === id);
  if (!entry) throw Error('Unknown mission');
  if (!missions.has(id)) prepare(entry.cohort);
  const plan = missions.get(id);
  if (!plan) throw Error('Missing verified mission');
  return plan;
}

// Return a separate copy per arm. The catalog and source dictionaries contain text only.
export function loadMission(id) {
  const {cohort, block, freeze, project, faults, title} = lookup(id);
  return {
    id, cohort, title, domain:freeze.domains[id], block, library:{...library},
    ...structuredClone(project), delivery:freeze.delivery, model:freeze.model, cli:freeze.cli,
    limits:{...freeze.limits}, source_hash:freeze.sources, package_hash:freeze.package,
    participant_sha256:freeze.participants[id], fixture:freeze.fixtures[id], image:freeze.images[id],
    faults_total:faults,
  };
}

// The frozen Python harness also validates edit permissions and exact baseline contents.
function snapshot(changes) {
  if (!Array.isArray(changes)) throw Error('Expected a list of source edits');
  return changes.map(({path, before, after}) => {
    if (typeof path !== 'string' || (before !== null && typeof before !== 'string') ||
        typeof after !== 'string' || !after.isWellFormed() || after.includes('\0'))
      throw Error('Invalid source edit');
    return {path, before, after};
  });
}

// The AppContainer host has eight slots. Each fault replay uses two in parallel.
let available = 8;
const queue = [];
function drain() {
  while (queue.length && queue[0].cost <= available) {
    const {cost, start} = queue.shift();
    available -= cost;
    start();
  }
}

async function judge(id, request, operation = 'check') {
  const {freeze, cohort, cwd} = lookup(id);
  const packet = {mission:id, image:freeze.images[id], fingerprint:freeze.fixtures[id], ...request};
  const cost = operation === 'regression' ? 2 : 1;
  await new Promise(start => {
    queue.push({cost, start});
    drain();
  });
  try {
    const args = ['-B', 'judge_' + cohort + '.py', operation];
    return await new Promise((resolve, reject) => {
      const child = execFile(python, args, {...options, cwd}, (error, stdout) => {
        if (error) return reject(new Error('Isolated grader unavailable', {cause:error}));
        try {
          const value = JSON.parse(stdout);
          if (value.process_error) throw Error('Isolated check failed');
          resolve(value);
        } catch (cause) {
          reject(new Error('Invalid grader response', {cause}));
        }
      });
      child.stdin.on('error', cause => reject(new Error('Grader input failed', {cause})));
      child.stdin.end(JSON.stringify(packet));
    });
  } finally {
    available += cost;
    drain();
  }
}

export async function checkPublic(mission, stage, changes) {
  if (![1, 2, 3, 4].includes(stage)) throw Error('Invalid release');
  const {passed, log} = await judge(mission.id, {stage, kind:'public', changes:snapshot(changes)});
  // Tracebacks should address the same relative source files the participant can open.
  const visible = log
    .replace(/[A-Z]:[\\/][^"\r\n]*?[\\/]orchestra-2412[\\/](?:grade-[\w-]+|e2-runtime-v\d+)[\\/]/gi, '')
    .replace(/^  File "(?:isolated|check_driver)\.py"[^\n]*\n(?:    [^\n]*\n)*/gm, '');
  return {code:passed ? 0 : 1, output:(passed ? 'PASS' : 'DID NOT PASS') + '\n' + visible.slice(-12000)};
}

export async function grade(mission, changes) {
  const start = performance.now();
  const {id} = mission;
  const patch = snapshot(changes);
  const tests = patch.filter(({path, before}) => /^exchange\/test_\w+\.py$/.test(path) && before === null);
  const run = (kind, edits) => judge(id, {stage:4, kind, changes:edits});
  const pub = await run('public', patch);
  const priv = await run('private', patch);
  const regressions = tests.length ? await run('regressions', tests) : null;
  const passedTests = pub.checks.filter(c => c.status === 'pass' && c.id.startsWith('exchange.test_')).map(c => c.id);
  const regression_v2 = await judge(id, {tests, passedTests, starter:regressions}, 'regression');
  const {detects, detected_by_fault} = regression_v2;
  const checks = [...pub.checks, ...priv.checks];
  const passed = checks.filter(c => c.status === 'pass').length;
  const hits = Object.values(detected_by_fault);
  const {faults} = lookup(id);
  if (tests.length && hits.length !== faults) throw Error('Incomplete fault replay');
  return {
    public:pub, private:priv, regressions, regression_v2, detects,
    regression_added:passedTests.length > 0, regression_detects:detects,
    checks_passed:passed, checks_failed:checks.length - passed,
    faults_detected:hits.filter(ids => ids.length).length, faults_total:faults,
    one_shot_pass:pub.passed && priv.passed && detects,
    verification_ms:Math.round(performance.now() - start),
  };
}
