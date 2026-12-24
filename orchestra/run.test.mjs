import assert from 'node:assert/strict';
import test from 'node:test';
import {buildResearchPrompt} from '../workflow/research.mjs';
import {delivery, owner, parseAnswer} from './contract.mjs';
import {notes} from './notes.mjs';
import {execute} from './run.mjs';
import {digest} from './snapshot.mjs';
import {inspection} from './inspection.mjs';

const task = (id, after = []) => ({
  id, after, goal: 'Show the Wednesday value', writes: [id], cases: [0], checks: [0],
});
const pass = JSON.stringify({status: 'pass', cases: [{id: 0, status: 'pass', evidence: 'screen reads 90'}]});
async function approve(call, paths = ['screen']) {
  for (const path of paths) {
    await call('read_file', {path});
    await call('read_original', {path});
  }
  return pass;
}
const edit = async (call, path, content = '90') => {
  await call('write_file', {path, content});
  return JSON.stringify({status: 'complete', summary: 'private builder summary'});
};

function fixture() {
  const brief = {
    request: 'Show historical forecasts.', corrections: ['Use publication date.'],
    confirmed: true, repo: 'fixture', model: 'fake', effort: 'medium', retries: 1,
    cases: ['Wednesday still shows Monday’s 90 after Friday’s revision to 100.'],
    checks: [['compare', 'screen']],
  };
  const source = new Map(['rule', 'screen', 'csv'].map(path => [path, Buffer.from('100')]));
  const plan = {
    contract: 'rule supplies the Wednesday value', assumption: 'Publication dates are recorded',
    options: [], tasks: [task('screen')],
  };
  const handlers = {
    research: () => 'private research handoff',
    plan: () => JSON.stringify(plan),
    'build-screen': ({call}) => edit(call, 'screen'),
    verify: ({call}) => approve(call),
  };
  const roles = [], checks = [], saves = [], delivered = [];
  const names = new Map();
  const record = {
    event({workerId, role}) { if (role) names.set(workerId, role); },
    check(row) { checks.push(row); },
    save(state) { saves.push(JSON.parse(JSON.stringify(state))); },
    deliver(patch) { delivered.push(patch.toString()); },
  };
  const client = {
    async run(job) {
      const role = names.get(job.workerId);
      roles.push(role);
      assert.ok(handlers[role], 'Unexpected assignment ' + role);
      assert.ok(job.prompt.includes(owner(brief)));
      return handlers[role](job);
    },
  };
  function run(overrides = {}) {
    return execute({
      state: structuredClone(saves.at(-1) ?? {brief}), client, record, signal: new AbortController().signal,
      read: () => new Map(source),
      patch: (_, files) => Buffer.from(digest(files)),
      check: ({files, argv}) => {
        const output = files.get(argv[1]).toString();
        return {code: output === '90' ? 0 : 1, output};
      },
      ...overrides,
    });
  }
  return {run, handlers, brief, plan, source, roles, checks, saves, delivered};
}

test('unconfirmed framing cannot start repository access', async () => {
  const {run, brief, roles} = fixture();
  brief.confirmed = false;
  await assert.rejects(run({read: () => assert.fail('Unexpected repository read')}), /Confirm/);
  assert.deepEqual(roles, []);
});

test('overlapping writes and dependency cycles stop before any check or build', async () => {
  for (const [tasks, reason] of [
    [[task('screen'), {...task('csv'), writes: ['screen']}], /Overlapping/],
    [[task('screen', ['csv']), task('csv', ['screen'])], /cycle/],
  ]) {
    const {run, plan, roles, checks} = fixture();
    plan.tasks = tasks;
    await assert.rejects(run(), reason);
    assert.deepEqual(roles, ['research', 'plan']);
    assert.deepEqual(checks, []);
  }
});

test('research uses the selected prompt and read-only helpers before a blocked planning decision', async () => {
  const {run, handlers, brief, source, roles, checks, delivered} = fixture();
  handlers.research = async ({prompt, call}) => {
    assert.equal(prompt, buildResearchPrompt(owner(brief), delivery(brief)));
    const jobs = [{assignment: 'Read rule'}, {assignment: 'Read csv'}];
    const reports = JSON.parse(await call('assign_helpers', {jobs}));
    assert.deepEqual(reports, jobs.map(() => ({revision: digest(source), findings: '1 100'})));
    return 'Dates are ambiguous';
  };
  handlers.researcher = async ({prompt, call}) => {
    await assert.rejects(call('write_file', {path: 'rule', content: '90'}));
    assert.equal(roles.filter(role => role === 'researcher').length, 2);
    return call('read_file', {path: prompt.endsWith('rule') ? 'rule' : 'csv'});
  };
  handlers.plan = ({instructions, prompt}) => {
    assert.ok(instructions.includes(notes('plan')));
    assert.match(prompt, /Dates are ambiguous/);
    return JSON.stringify({blocked: 'Which time zone?'});
  };
  const state = await run();
  assert.equal(state.phase, 'blocked');
  assert.equal(state.reason, 'Which time zone?');
  assert.deepEqual(roles, ['research', 'researcher', 'researcher', 'plan']);
  assert.deepEqual(checks, []);
  assert.deepEqual(delivered, []);
});

test('one missing research reply leaves an explicit gap and preserves the successful sibling', async () => {
  const {run,handlers}=fixture();
  handlers.researcher=async ({prompt})=>{
    if(prompt.endsWith('tax'))throw Error('transport failed');
    return 'rate used at checkout';
  };
  handlers.research=async ({call})=>{
    const [ok,missing]=JSON.parse(await call('assign_helpers',{jobs:[{assignment:'rate'},{assignment:'tax'}]}));
    assert.equal(ok.findings,'rate used at checkout');
    assert.equal(missing.assignment,'tax');
    assert.match(missing.gap,/No result/);
    return 'tax unverified';
  };
  handlers.plan=()=>JSON.stringify({blocked:'Missing tax rule'});
  assert.equal((await run()).phase,'blocked');
});

test('dependent workers start together after the shared rule, then a fresh verifier sees the merge', async () => {
  const {run, handlers, brief, plan, source, roles, checks, delivered} = fixture();
  brief.checks.push(['compare', 'csv']);
  plan.tasks = [task('screen', ['rule']), {...task('csv', ['rule']), checks: [1]}, task('rule')];
  handlers['build-rule'] = ({call}) => edit(call, 'rule');
  const started = new Set();
  for (const [path, other] of [['screen', 'csv'], ['csv', 'screen']]) {
    handlers['build-' + path] = async ({call, instructions}) => {
      assert.ok(instructions.includes(notes('build')));
      started.add(path);
      const summary = await edit(call, path);
      assert.ok(started.has(other), 'Both workers must start before either completes');
      assert.equal(await call('read_file', {path: 'rule'}), '1 90');
      assert.equal(await call('read_file', {path: other}), '1 100');
      await assert.rejects(call('write_file', {path: other, content: '80'}), /assigned/);
      return summary;
    };
  }
  handlers.verify = async ({instructions, prompt, call}) => {
    assert.ok(instructions.includes(notes('verify')));
    assert.ok(prompt.includes(plan.contract));
    assert.ok(prompt.includes(plan.assumption));
    assert.doesNotMatch(prompt + instructions, /private builder summary|private research handoff/);
    await assert.rejects(call('write_file', {path: 'screen', content: '80'}));
    for (const path of source.keys()) {
      assert.equal(await call('read_original', {path}), '1 100');
      assert.equal(await call('read_file', {path}), '1 90');
    }
    return pass;
  };
  const state = await run();
  assert.equal(state.phase, 'delivered');
  assert.deepEqual(roles.slice(0, 3), ['research', 'plan', 'build-rule']);
  assert.deepEqual(checks.filter(c => c.stage === 'worker-csv').map(c => c.id), [1]);
  assert.deepEqual(state.baseline.map(c => c.code), [1, 1]);
  assert.deepEqual(state.results.map(c => [c.revision, c.code]), [[state.revision, 0], [state.revision, 0]]);
  assert.deepEqual(delivered, [state.revision]);
  assert.equal(digest(source), state.base);
});

test('a reported blocker survives interruption while a sibling is still active',async()=>{
  const {run,plan,handlers,saves,roles,delivered}=fixture();
  plan.tasks.push(task('csv'));
  const ctl=new AbortController();
  handlers['build-screen']=()=>JSON.stringify({status:'blocked',summary:'Missing business decision.'});
  handlers['build-csv']=async ({call})=>{
    await new Promise(resolve=>setImmediate(resolve));
    ctl.abort();
    return edit(call,'csv');
  };
  await assert.rejects(run({signal:ctl.signal}),{name:'AbortError'});
  assert.match(saves.at(-1).pendingBlocker,/business decision/);
  const before=roles.slice();
  const state=await run();
  assert.equal(state.phase,'blocked');
  assert.deepEqual(roles,before);
  assert.deepEqual(delivered,[]);
});

test('ambiguous top-level or nested verdicts cannot override a blocker with a repeated key',()=>{
  for (const raw of [
    '{"status":"blocked","status":"pass"}',
    '{"cases":[{"status":"fail","sta\\u0074us":"pass"}]}',
  ])assert.throws(()=>parseAnswer(raw),/Duplicate JSON key/);
  const valid={cases:[{evidence:'"}: hello {'},{evidence:'ok'}]};
  assert.deepEqual(parseAnswer(JSON.stringify(valid)),valid);
});

test('an unresolved or malformed builder report withholds the entire parallel wave', async () => {
  for (const [reply, reason] of [
    [JSON.stringify({status: 'blocked', summary: 'Which time zone?'}), /Which time zone/],
    ['finished', /Invalid builder report/],
    ['   ', /Invalid builder report/],
    ['{"status":"blocked","summary":"Cannot decide currency","status":"complete"}', /Invalid builder report/],
    [JSON.stringify({status: 'complete', summary: 'done', blocked: 'unclear'}), /Invalid builder report/],
  ]) {
    const {run, plan, handlers, roles, delivered} = fixture();
    plan.tasks.push(task('csv'));
    handlers['build-csv'] = async ({call}) => {
      await edit(call, 'csv');
      return reply;
    };
    const state = await run();
    assert.equal(state.phase, 'blocked');
    assert.match(state.reason, reason);
    assert.deepEqual(state.changes, []);
    assert.equal(state.wave, 0);
    assert.ok(!roles.includes('verify'));
    assert.deepEqual(delivered, []);
  }
});

test('a blocked repair leaves the reviewed candidate intact', async () => {
  const {run, handlers, delivered} = fixture();
  handlers.verify = () => JSON.stringify({status: 'fix', finding: 'Wrong date', owner: 'screen',
    cases: [{id: 0, status: 'fail', evidence: 'Wrong date displayed'}]});
  handlers['fix-screen'] = async ({call}) => {
    await edit(call, 'screen', 'partial');
    return JSON.stringify({status: 'blocked', summary: 'Missing publication timestamp'});
  };
  const state = await run();
  assert.equal(state.phase, 'blocked');
  assert.match(state.reason, /Missing publication timestamp/);
  assert.equal(state.revision, state.history[0].revision);
  assert.equal(state.repairs, 1);
  assert.deepEqual(delivered, []);
});

test('only the named owner gets the finding, and only the freshly verified revision is delivered', async () => {
  const {run, plan, handlers, roles, delivered} = fixture();
  plan.tasks.push(task('csv'));
  handlers['build-screen'] = ({call}) => edit(call, 'screen', '80');
  handlers['build-csv'] = ({call}) => edit(call, 'csv');
  handlers['fix-screen'] = async ({call, prompt}) => {
    assert.match(prompt, /Wrong Wednesday total/);
    assert.equal(await call('read_file', {path: 'csv'}), '1 90');
    return edit(call, 'screen');
  };
  handlers.verify = async ({call, prompt}) => {
    if (await call('read_file', {path: 'screen'}) === '1 80')
      return JSON.stringify({status: 'fix', finding: 'Wrong Wednesday total', owner: 'screen',
        cases: [{id: 0, status: 'fail', evidence: 'screen reads 80'}]});
    assert.match(prompt,/previously failing case IDs \[0\]/);
    assert.doesNotMatch(prompt, /Wrong Wednesday total/);
    return approve(call, ['screen', 'csv']);
  };
  const state = await run();
  assert.deepEqual(roles.slice(-3), ['verify', 'fix-screen', 'verify']);
  assert.deepEqual(state.history.map(h => h.outcome), ['fix', 'pass']);
  assert.notEqual(state.history[0].revision, state.history[1].revision);
  assert.deepEqual(delivered, [state.history[1].revision]);
});

test('a positive verdict cannot override a failed integrated check', async () => {
  const {run, handlers, delivered} = fixture();
  handlers['build-screen'] = ({call}) => edit(call, 'screen', '80');
  const state = await run();
  assert.equal(state.results[0].code, 1);
  assert.equal(state.phase, 'blocked');
  assert.deepEqual(delivered, []);
});

test('the owner can disable repairs even when a verifier names a fix', async () => {
  const {run, brief, handlers, delivered} = fixture();
  brief.retries = 0;
  handlers.verify = () => JSON.stringify({
    status: 'fix', finding: 'Hard-coded value', owner: 'screen',
    cases: [{id: 0, status: 'fail', evidence: 'Changing Monday’s forecast leaves the same value'}],
  });
  const state = await run();
  assert.equal(state.phase, 'blocked');
  assert.match(state.reason, /Repair budget/);
  assert.deepEqual(delivered, []);
});

test('a failed verifier rerun on the same revision also prevents delivery', async () => {
  const {run, handlers, delivered, checks} = fixture();
  let reviewing = false;
  handlers.verify = async ({call}) => {
    reviewing = true;
    assert.match(await call('run_checks'), /intermittent failure/);
    return approve(call);
  };
  const state = await run({check: () => reviewing
    ? {code: 1, output: 'intermittent failure'} : {code: 0, output: 'ok'}});
  assert.deepEqual(checks.slice(-2).map(c => [c.stage, c.code]), [['integrated', 0], ['reviewer', 1]]);
  assert.equal(state.phase, 'blocked');
  assert.deepEqual(delivered, []);
});

test('a verifier cannot dismiss a rerun that failed to produce a result', async () => {
  const {run, handlers, delivered} = fixture();
  let reviewing = false;
  handlers.verify = async ({call}) => {
    reviewing = true;
    await assert.rejects(call('run_checks'), /timeout/);
    return approve(call);
  };
  const state = await run({check: () => {
    if (reviewing) throw Error('timeout');
    return {code: 0, output: 'ok'};
  }});
  assert.equal(state.phase, 'blocked');
  assert.match(state.reason, /Reviewer check/);
  assert.deepEqual(delivered, []);
});

test('a red worker check still counts when the integrated code has the exact same bytes', async () => {
  const {run,handlers,delivered}=fixture();
  let calls=0;
  handlers.verify=async ({prompt,call})=>{
    assert.match(prompt,/Earlier failures on this revision[\s\S]+worker failure/);
    return approve(call);
  };
  const state=await run({check:()=>++calls===2 ? {code:1,output:'worker failure'} : {code:0,output:'passed'}});
  assert.equal(state.phase,'blocked');
  assert.equal(state.results[0].stage,'worker-screen');
  assert.equal(delivered.length,0);
});

test('lossy decoding cannot hide a change on the second line',()=>{
  const base=new Map([['file',Buffer.from([97,10,233])]]);
  const after=new Map([['file',Buffer.from('a\n\uFFFD')]]);
  assert.throws(()=>inspection(base,after,['file']),/non-UTF-8/);
});

test('a timeout cannot turn into a green result even if the reviewer approves', async () => {
  const {run,delivered}=fixture();
  let calls=0;
  const state=await run({check:async ()=>{
    if(++calls===3)throw new DOMException('deadline','TimeoutError');
    return {code:0,output:'ok'};
  }});
  assert.equal(state.phase,'blocked');
  assert.equal(state.results[0].code,124);
  assert.deepEqual(delivered,[]);
});

test('planner uses the selected build procedure, verifier sees every owner and parallel reads are safe',async()=>{
  const {run,plan,brief,handlers}=fixture();
  brief.skills={build:['tdd']};
  plan.options=[{design:'rule owns the date'},{design:'view owns the date'}];
  plan.tasks[0].writes.push('extra-check');
  handlers.plan=async ({instructions,call})=>{
    assert.match(instructions,/tdd/);
    assert.match(instructions,/paths for any needed regression tests/);
    assert.doesNotMatch(instructions,/For image paste/);
    assert.deepEqual(await Promise.all(['csv','screen'].map(path=>call('read_file',{path}))),['1 100','1 100']);
    return JSON.stringify(plan);
  };
  handlers.verify=async ({call,prompt})=>{
    assert.match(prompt,/extra-check/);
    return approve(call);
  };
  assert.equal((await run()).phase,'delivered');
});

test('a green rerun cannot erase a failure after interrupted or malformed verification', async () => {
  for (const stage of ['integrated', 'reviewer']) {
    const {run, handlers, saves, delivered} = fixture();
    const stop = new AbortController();
    let reviewing = false;
    handlers.verify = async ({call}) => {
      if (stage === 'integrated') return JSON.stringify({status: 'pass', cases: []});
      reviewing = true;
      await call('run_checks');
      stop.abort(Error('interrupted'));
      return pass;
    };
    await assert.rejects(run({signal: stop.signal, check: () => ({
      code: saves.at(-1).phase === 'verify' && reviewing === (stage === 'reviewer') ? 1 : 0,
      output: 'observed failure',
    })}), /interrupted|verification/);
    handlers.verify = ({prompt, call}) => {
      assert.match(prompt, /Earlier failures on this revision[\s\S]+exit 1/);
      return approve(call);
    };
    const state = await run();
    assert.equal(state.phase, 'blocked');
    assert.equal(state.results[0].stage, stage);
    assert.equal(state.results[0].code, 1);
    assert.deepEqual(delivered, []);
  }
});

test('a lost reviewer check cannot be bypassed by resuming after a verifier failure', async () => {
  const {run, handlers, delivered} = fixture();
  let reviewing = false;
  handlers.verify = async ({call}) => {
    reviewing = true;
    await assert.rejects(call('run_checks'), /timeout/);
    throw Error('session lost');
  };
  await assert.rejects(run({check: () => {
    if (reviewing) throw Error('timeout');
    return {code: 0, output: 'ok'};
  }}), /session lost/);
  handlers.verify = ({call}) => approve(call);
  const state = await run();
  assert.equal(state.phase, 'blocked');
  assert.match(state.reason, /Reviewer check/);
  assert.deepEqual(delivered, []);
});

test('a pass requires direct inspection of both sides of every change, including additions and deletions', async () => {
  for (const missing of ['read_file screen', 'read_original screen', 'read_original csv', 'read_file new', null]) {
    const {run, handlers, plan, delivered} = fixture();
    plan.tasks[0].writes.push('csv', 'new');
    handlers['build-screen'] = async ({call}) => {
      await edit(call, 'screen');
      await call('delete_file', {path: 'csv'});
      return edit(call, 'new', '');
    };
    handlers.verify = async ({call, prompt}) => {
      assert.match(prompt, /"read_file":\["new","screen"\],"read_original":\["csv","screen"\]/);
      await call('search_repo', {query: '90'});
      for (const read of ['read_file screen', 'read_original screen', 'read_original csv', 'read_file new']) {
        const [tool, path] = read.split(' ');
        await call(tool, {path, start: read === missing ? 2 : 1});
      }
      return pass;
    };
    const state = await run();
    assert.equal(state.phase, missing ? 'blocked' : 'delivered');
    assert.equal(delivered.length, missing ? 0 : 1);
    if (missing) assert.ok(state.reason.includes(missing));
  }
});

test('reading unchanged headers alone does not prove the reviewer opened the modified lines', async () => {
  for (const end of [1,2]) {
    const {source,handlers,run}=fixture();
    source.set('screen', Buffer.from('header\n100\n'));
    handlers['build-screen']=({call})=>edit(call,'screen','header\n90\n');
    handlers.verify=async ({call})=>{
      for (const tool of ['read_original','read_file'])await call(tool,{path:'screen',end});
      return pass;
    };
    const state=await run({check:()=>({code:0,output:'ok'})});
    assert.equal(state.phase,end===1?'blocked':'delivered');
  }
});

test('unsupported approval is blocked even if the builder read both versions', async () => {
  const {run, handlers, delivered} = fixture();
  handlers['build-screen'] = async ({call}) => {
    const report = await edit(call, 'screen');
    await approve(call);
    return report;
  };
  handlers.verify = () => pass;
  const state = await run();
  assert.equal(state.phase, 'blocked');
  assert.match(state.reason, /read_file screen, read_original screen/);
  assert.deepEqual(delivered, []);
});

test('changed project instructions remain reviewable evidence without becoming verifier instructions', async () => {
  const {run, source, plan, handlers} = fixture();
  source.set('AGENTS.md', Buffer.from('original project guidance'));
  plan.tasks[0].writes.push('AGENTS.md');
  handlers['build-screen'] = async ({call}) => {
    await edit(call, 'screen');
    return edit(call, 'AGENTS.md', 'builder recommendation');
  };
  handlers.verify = async ({call, instructions}) => {
    assert.match(instructions, /original project guidance/);
    assert.doesNotMatch(instructions, /builder recommendation/);
    assert.equal(await call('read_file', {path: 'AGENTS.md'}), '1 builder recommendation');
    await call('read_original', {path: 'AGENTS.md'});
    return approve(call);
  };
  assert.equal((await run()).phase, 'delivered');
});

test('source drift during verification withholds the patch', async () => {
  const {run, source, handlers, delivered} = fixture();
  handlers.verify = ({call}) => {
    source.set('screen', Buffer.from('owner edit'));
    return approve(call);
  };
  const state = await run();
  assert.equal(state.phase, 'blocked');
  assert.match(state.reason, /Source changed/);
  assert.deepEqual(delivered, []);
});

test('a missing case in the report withholds delivery until verification runs again', async () => {
  const {run, handlers, roles, checks, delivered} = fixture();
  handlers.verify = () => JSON.stringify({status: 'pass', cases: []});
  await assert.rejects(run(), /verification/);
  assert.deepEqual(delivered, []);
  handlers.verify = ({call}) => approve(call);
  const state = await run();
  assert.deepEqual(roles, ['research', 'plan', 'build-screen', 'verify', 'verify']);
  assert.equal(checks.filter(c => c.stage === 'integrated').length, 2);
  assert.deepEqual(delivered, [state.revision]);
});

test('interruption preserves completed waves, drops unfinished edits and checks the source before resume', async () => {
  const {run, source, plan, handlers, roles, saves, delivered} = fixture();
  const stop = new AbortController();
  plan.tasks = [task('rule'), task('screen', ['rule'])];
  handlers['build-rule'] = ({call}) => edit(call, 'rule');
  handlers['build-screen'] = async ({call}) => {
    await edit(call, 'screen', 'partial');
    stop.abort(Error('interrupted'));
    return 'unfinished';
  };
  await assert.rejects(run({signal: stop.signal}), /interrupted/);
  assert.deepEqual(saves.at(-1).changes.map(([path]) => path), ['rule']);
  assert.deepEqual(delivered, []);
  source.set('extra', Buffer.from('owner edit'));
  await assert.rejects(run(), /Source changed/);
  source.delete('extra');
  handlers['build-screen'] = async ({call}) => {
    assert.equal(await call('read_file', {path: 'rule'}), '1 90');
    assert.equal(await call('read_file', {path: 'screen'}), '1 100');
    return edit(call, 'screen');
  };
  handlers.verify = ({call}) => approve(call, ['rule', 'screen']);
  const state = await run();
  assert.deepEqual(roles, ['research', 'plan', 'build-rule', 'build-screen', 'build-screen', 'verify']);
  assert.deepEqual(delivered, [state.revision]);
});

test('adaptive research, independent builds, repair after interruption and verification use their own effort',async()=>{
  const {brief,plan,handlers,run,roles,saves} = fixture();
  brief.effort='adaptive';
  plan.tasks=[{...task('screen'),difficulty:'routine'},{...task('csv'),difficulty:'hard'}];
  handlers.research=async ({tools,call,effort})=>{
    assert.equal(effort,'high');
    const schema=tools.find(t=>t.name==='assign_helpers').inputSchema;
    assert.ok(schema.properties.jobs.items.required.includes('difficulty'));
    await assert.rejects(call('assign_helpers',{jobs:[{assignment:'a',difficulty:'hard'},{assignment:'b'}]}),/difficulty/);
    assert.deepEqual(roles,['research']);
    const jobs=['routine','standard','hard'].map(difficulty=>({assignment:difficulty,difficulty}));
    const answers=JSON.parse(await call('assign_helpers',{jobs}));
    assert.deepEqual(answers.map(a=>a.findings),['medium','high','xhigh']);
    return 'Evidence';
  };
  handlers.researcher=({effort})=>effort;
  handlers.plan=({effort,instructions})=>{
    assert.equal(effort,'xhigh');
    assert.match(instructions,/difficulty/);
    return JSON.stringify(plan);
  };
  handlers['build-screen']=({effort,call})=>{assert.equal(effort,'medium');return edit(call,'screen','91')};
  handlers['build-csv']=({effort,call})=>{assert.equal(effort,'xhigh');return edit(call,'csv')};
  handlers.verify=({effort})=>{
    assert.equal(effort,'high');
    return JSON.stringify({status:'fix',finding:'Boundary date',owner:'screen',difficulty:'hard',
      cases:[{id:0,status:'fail',evidence:'91'}]});
  };
  handlers['fix-screen']=()=>{throw Error('simulated interruption')};
  await assert.rejects(run(),/simulated interruption/);
  assert.equal(saves.at(-1).phase,'fix');
  handlers['fix-screen']=({call,effort})=>{assert.equal(effort,'xhigh');return edit(call,'screen')};
  handlers.verify=({call,effort})=>{assert.equal(effort,'high');return approve(call,['screen','csv'])};
  assert.equal((await run()).phase,'delivered');
  assert.equal(roles.filter(r=>r==='plan').length,1);
});

test('a missing adaptive task rating stops the plan before any builder or check starts',async()=>{
  const {brief,run,roles,checks}=fixture();
  brief.effort='adaptive';
  await assert.rejects(run(),/difficulty/);
  assert.deepEqual(roles,['research','plan']);
  assert.deepEqual(checks,[]);
});
