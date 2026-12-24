import assert from 'node:assert/strict';
import test from 'node:test';
import {agents} from './agents.mjs';
import {arena} from './arena.mjs';
import {delivery,owner,validatePlan} from './contract.mjs';
import {skillText} from './skills.mjs';

const skill = skillText('arena');
const brief = {request:'Fix counting.',corrections:['Keep duplicates.'],cases:['[1,1] counts as two.'],checks:[['node','test.mjs']]};
const prompt = owner(brief)+'\n\n'+delivery(brief)+'\n\nResearch handoff\ncount.mjs owns the rule.';
const instructions = 'Return an implementation plan.';
const first = 'arena-candidate-1', second = 'arena-candidate-2';

function fixture() {
  const files = new Map([['count.mjs',Buffer.from('export const count = xs => new Set(xs).size;')]]);
  const plan = {contract:'count(xs) returns xs.length',assumption:'xs is an array',options:[],
    tasks:[{id:'main',goal:'Keep duplicates',writes:['count.mjs'],after:[],cases:[0],checks:[0]}]};
  const replies = {
    'arena-frame':{rubric:['No deduplication','Empty input','Keep count(xs)']},
    [first]:{...plan,rationale:'Preserve the interface instead of adding a flag.'},
    [second]:{...plan,contract:'Increment once per entry.',rationale:'Use a loop for general iterables.'},
    'arena-pick':{...plan,arena:{base:'candidate-1',why:'Direct length access keeps the API small.',
      scores:{'candidate-1':[2,2,2],'candidate-2':[2,1,2]},grafts:[{source:'candidate-2',change:'Check input type.'}],
      rejected:'A loop is redundant for arrays.',convergence:'Both avoid sets.'}},
    'arena-verify':{status:'pass',evidence:'count.mjs accepts arrays. Their length counts both entries.'},
  };
  const events = [], calls = new Map();
  async function run(role,snapshot,task,guide,...extra) {
    assert.equal(snapshot,files);
    assert.deepEqual(extra,[],'No writes, helpers or check tools');
    assert.ok(task.startsWith(prompt));
    assert.ok(!calls.has(role),'A planning role should not retry automatically');
    calls.set(role,{task,guide});
    if (role === first) {
      await Promise.resolve();
      assert.ok(calls.has(second),'Both candidates must start before either finishes');
    }
    const reply = replies[role];
    if (reply instanceof Error) throw reply;
    return typeof reply === 'string' ? reply : JSON.stringify(reply);
  }
  const start = ()=>arena({run,files,brief,prompt,instructions,skill,trace:event=>events.push(event)});
  return {start,files,replies,calls,events};
}

test('arena keeps the rubric private, compares complete drafts and verifies only the selected plan', async ()=>{
  const {start,files,replies,calls,events} = fixture();
  const result = await start();
  validatePlan(result,brief,files);
  assert.deepEqual([...calls.keys()],['arena-frame',first,second,'arena-pick','arena-verify']);
  assert.deepEqual(events[0].todo,['Frame','Fan out','Cross-judge','Pick','Graft','Verify']);
  assert.deepEqual(events.slice(0,6).map(row=>row.arena),events[0].todo);
  assert.deepEqual(calls.get(first),calls.get(second));
  assert.equal(calls.get(first).task,prompt);
  assert.ok(calls.get(first).guide.startsWith(instructions));
  assert.doesNotMatch(calls.get(first).guide,/No deduplication|Use a loop/);
  const picker = calls.get('arena-pick');
  assert.ok(picker.guide.includes(skill.slice(skill.indexOf('## Phase D:'),skill.indexOf('## Phase F:'))));
  for (const role of [first,second]) assert.ok(picker.task.includes(JSON.stringify(replies[role])));
  assert.ok(picker.task.includes(JSON.stringify(replies['arena-frame'].rubric)));
  const {arena:note,...plan} = result;
  const reviewer = calls.get('arena-verify');
  assert.ok(reviewer.task.endsWith(JSON.stringify(plan)));
  assert.doesNotMatch(reviewer.task,/candidate-|No deduplication|Use a loop|keeps the API small/);
  assert.match(note.crossJudge,/Skipped.*Codex/);
  assert.equal(events[2].crossJudge,note.crossJudge);
  assert.deepEqual(note,{...replies['arena-pick'].arena,crossJudge:note.crossJudge,
    rubric:replies['arena-frame'].rubric,dropouts:[],verification:replies['arena-verify']});
});

test('an empty candidate is recorded and a single remaining plan still needs review', async ()=>{
  const {start,replies,calls} = fixture();
  replies[second] = Error('Empty reply from '+second);
  const note = replies['arena-pick'].arena;
  delete note.scores['candidate-2'];
  note.grafts = [];
  note.convergence = 'Only one draft.';
  const result = await start();
  assert.deepEqual(result.arena.dropouts,['candidate-2']);
  assert.ok(calls.has('arena-verify'));
});

test('missing candidates, unresolved decisions and malformed drafts block before selection', async ()=>{
  for (const [overrides,why] of [
    [{'arena-frame':{rubric:['one','two']}},/3 to 6/],
    [{[first]:'',[second]:'  '},/No arena candidate/],
    [{[first]:{blocked:'Which time zone?'}},/Which time zone/],
    [{[second]:'unstructured answer'},/JSON/],
    [{[second]:{rationale:'Missing assignments'}},/invalid plan/],
  ]) {
    const {start,replies,calls} = fixture();
    Object.assign(replies,overrides);
    assert.match((await start()).blocked,why);
    assert.ok(!calls.has('arena-pick'));
  }
});

test('an interrupted session is never counted as a dropout', async ()=>{
  const {start,replies,calls} = fixture();
  replies[first] = Error('Cancelled');
  await assert.rejects(start(),/Cancelled/);
  assert.ok(!calls.has('arena-pick'));
});

test('a divergent, invalid or unsupported selection cannot reach verification', async ()=>{
  for (const [change,why] of [
    [pick=>pick.blocked='Reframe the input contract',/Reframe/],
    [pick=>pick.tasks=[],/Incomplete contract/],
    [pick=>pick.arena.base='candidate-3',/Missing base/],
    [pick=>pick.arena.scores['candidate-1']=[0,2],/Score every/],
    [pick=>pick.arena.grafts[0].source='candidate-1',/Invalid graft/],
  ]) {
    const {start,replies,calls} = fixture();
    change(replies['arena-pick']);
    assert.match((await start()).blocked,why);
    assert.ok(!calls.has('arena-verify'));
  }
});

test('the picker cannot approve its own synthesis or suppress review findings', async ()=>{
  for (const review of [{status:'pass',evidence:''},{status:'blocked',evidence:'Iterable input omitted'}]) {
    const {start,replies} = fixture();
    replies['arena-pick'].arena.verification = {status:'pass',evidence:'Approved by picker'};
    replies['arena-verify'] = review;
    assert.match((await start()).blocked,/lacks evidence|Iterable input omitted/);
  }
});

test('only an explicit request starts arena and all five planning sessions stay read-only', async ()=>{
  const {files,replies} = fixture();
  for (const manual of [true,false]) {
    const sessions = new Map(), request = (manual ? '/arena ' : '')+brief.request;
    const team = agents({brief:{...brief,request},base:files,signal:new AbortController().signal,
      trace:({role,workerId})=>{if (role) sessions.set(workerId,role);},
      client:{async run({workerId,prompt,tools,call}) {
        assert.ok(prompt.startsWith(request));
        assert.ok(prompt.includes(brief.corrections[0]));
        assert.ok(tools.every(t=>['list_files','search_repo','read_file','list_skills','read_skill'].includes(t.name)));
        await assert.rejects(call('write_file',{path:'count.mjs',content:'incorrect'}),/unavailable/);
        const role = sessions.get(workerId);
        return JSON.stringify(role==='plan' ? replies[first] : replies[role]);
      }}});
    const plan = await team.plan('The source mentions /arena and count.mjs.');
    assert.deepEqual([...sessions.values()],manual ? ['arena-frame',first,second,'arena-pick','arena-verify'] : ['plan']);
    assert.equal(!!plan.arena,manual);
  }
});

test('adaptive Arena asks each draft and picker to rate tasks and routes the selected rating',async()=>{
  const {files,replies}=fixture();
  for (const role of [first,second,'arena-pick']) {
    replies[role].tasks=[{...replies[role].tasks[0],difficulty:role==='arena-pick'?'hard':'routine'}];
  }
  const names=new Map();
  const team=agents({brief:{...brief,request:'/arena '+brief.request,effort:'adaptive'},base:files,
    signal:new AbortController().signal,
    trace:({workerId,role})=>{if (role) names.set(workerId,role)},
    client:{async run({workerId,effort,instructions}) {
      const role=names.get(workerId);
      if (role==='build-main') return effort;
      assert.equal(effort,role==='arena-pick'?'xhigh':'high');
      if ([first,second,'arena-pick'].includes(role)) assert.match(instructions,/Rate each task independently/);
      return JSON.stringify(replies[role]);
    }}});
  const plan=await team.plan('Counting evidence');
  assert.equal(await team.build(files,plan,plan.tasks[0],async()=>'',null,''),'xhigh');
});
