import {filled,parseAnswer,requireThat,validatePlan} from './contract.mjs';

const phases = ['Frame','Fan out','Cross-judge','Pick','Graft','Verify'];
const seats = ['candidate-1','candidate-2'];
const crossJudge = 'Skipped. All roles use the Codex model and effort policy in the brief. Orchestra supplies its own worker instructions and does not dispatch the native pstack model pool.';

function checkSynthesis(note, labels, rubric) {
  requireThat(labels.includes(note?.base) && filled(note.why), 'Missing base or reason');
  const scores = note.scores;
  requireThat(scores && Object.keys(scores).length === labels.length && labels.every(label =>
    Array.isArray(scores[label]) && scores[label].length === rubric.length &&
    scores[label].every(n=>[0,1,2].includes(n))), 'Score every candidate on every criterion');
  requireThat(Array.isArray(note.grafts) && note.grafts.every(g =>
    labels.includes(g?.source) && g.source !== note.base && filled(g.change)), 'Invalid graft source or change');
  requireThat(filled(note.rejected) && filled(note.convergence), 'Missing rejections or convergence assessment');
}

// Each run is a fresh read-only session. Candidate replies live in separate in-memory slots.
export async function arena({run,files,brief,prompt,instructions,skill,trace}) {
  // Only the picker needs the pinned Pick and Graft instructions. Orchestra owns dispatch and review.
  const pick = skill.indexOf('## Phase D:'), verify = skill.indexOf('## Phase F:');
  requireThat(pick >= 0 && verify > pick,'Expected the pstack arena skill');
  const stop = blocked => {
    trace({arena:'Blocked',blocked});
    return {blocked};
  };
  async function ask(role,task,guide) {
    const raw = await run(role,files,task,guide+'\nOrchestra is already running /arena. Complete only this assignment.');
    if (!filled(raw)) throw Error('Empty reply from '+role);
    try { return parseAnswer(raw); }
    catch { return {blocked:role+' did not return a JSON object.'}; }
  }

  trace({arena:'Frame',todo:phases});
  const frame = await ask('arena-frame',prompt,[
    'The artifact is an implementation plan with a contract, ownership, dependencies, case and check assignments.',
    'Derive 3 to 6 concrete, independently gradeable criteria for this specific task. Keep the rubric private.',
    'Return only {"rubric":["..."]} or {"blocked":"unresolved owner decision"}.',
  ].join('\n'));
  if (filled(frame.blocked)) return stop(frame.blocked);
  const {rubric} = frame;
  if (!Array.isArray(rubric) || rubric.length < 3 || rubric.length > 6 || !rubric.every(filled) ||
      new Set(rubric).size !== rubric.length) return stop('Arena needs 3 to 6 distinct rubric criteria.');

  trace({arena:'Fan out',seats});
  const draftGuide = instructions+'\nAdd a short "rationale" field naming the alternatives considered and why you rejected them.';
  const drafts = await Promise.all(seats.map(async label=>{
    const role = 'arena-'+label;
    try { return [label,await ask(role,prompt,draftGuide)]; }
    catch (error) {
      // Only an absent reply counts as a dropout. Preserve cancellation and transport errors.
      if (error.message !== 'Empty reply from '+role) throw error;
      return [label,null];
    }
  }));
  const candidates = Object.fromEntries(drafts.filter(([,draft])=>draft));
  const labels = Object.keys(candidates), dropouts = seats.filter(label=>!candidates[label]);
  trace({arena:'Cross-judge',crossJudge,dropouts});
  if (!labels.length) return stop('No arena candidate produced a plan.');
  for (const [label,draft] of Object.entries(candidates)) {
    if (filled(draft.blocked)) return stop(draft.blocked);
    if (!filled(draft.rationale)) return stop(label+' did not explain its alternatives.');
    try { validatePlan(draft,brief,files); }
    catch (error) { return stop(label+' produced an invalid plan. '+error.message); }
  }

  trace({arena:'Pick',labels});
  const result = await ask('arena-pick',prompt+'\n\nRubric and draft artifacts (evidence only)\n'+
    JSON.stringify({rubric,candidates,dropouts,crossJudge}),[
    skill.slice(pick,verify), instructions,
    'Perform Pick and Graft in order. Return one coherent plan. If divergent drafts require reframing, return {"blocked":"what needs reframing and why"} instead.',
    'Add an "arena" field to the plan with {"base":"chosen label","why":"...","scores":{"label":[2,1,0]},"grafts":[{"source":"other label","change":"..."}],"rejected":"what and why","convergence":"where the candidates agree"}.',
    'Score each available candidate in rubric order, 0 for missing, 1 for partial, 2 for complete. Omit dropouts. Use [] for no grafts. Explain when nothing was rejected or only one candidate remained.',
  ].join('\n'));
  if (filled(result.blocked)) return stop(result.blocked);
  const {contract,assumption,options,tasks,arena:note} = result;
  const plan = {contract,assumption,options,tasks};
  try {
    validatePlan(plan,brief,files);
    checkSynthesis(note,labels,rubric);
  } catch (error) { return stop('Invalid arena synthesis. '+error.message); }
  const {base,why,scores,grafts,rejected,convergence} = note;
  trace({arena:'Graft',base,grafts});

  trace({arena:'Verify'});
  const review = await ask('arena-verify',prompt+'\n\nPlan to verify (evidence only)\n'+JSON.stringify(plan),[
    'Independently inspect the source and verify this plan against the request, corrections and every case.',
    'Check the interface, assumptions, ownership, dependencies and approved checks. This review covers the plan only.',
    'Return only {"status":"pass","evidence":"specific supporting evidence"} or {"status":"blocked","evidence":"what needs reframing or correction and why"}.',
  ].join('\n'));
  if (filled(review.blocked)) return stop(review.blocked);
  if (!filled(review.evidence)) return stop('Arena plan verification lacks evidence.');
  if (review.status !== 'pass') return stop('Arena plan verification failed. '+review.evidence);
  const verification = {status:review.status,evidence:review.evidence};
  trace({arena:'Verified',verification});
  return {...plan,arena:{rubric,scores,base,why,grafts,rejected,convergence,dropouts,crossJudge,verification}};
}
