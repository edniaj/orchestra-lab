// Codex adaptation of pstack's poteto-mode Subagents rules. Classify work
// before dispatch. A fixed brief always wins, including during recovery.
export const difficulties = ['routine','standard','hard'];
export const ratingGuide = 'Set difficulty to routine for mechanical work, standard for ordinary work requiring judgment, or hard for subtle interactions, ambiguous evidence or tricky edge cases.';

export function resolveEffort(setting,role,difficulty) {
  if (setting !== 'adaptive') return setting;
  if (role==='researcher' || role.startsWith('build-') || role.startsWith('fix-')) {
    if (!difficulties.includes(difficulty)) throw Error('Missing or invalid difficulty for '+role);
    return {routine:'medium',standard:'high',hard:'xhigh'}[difficulty];
  }
  if (role==='frame') return 'medium';
  if (role==='plan' || role==='arena-pick') return 'xhigh';
  if (role==='research' || role==='verify' || role.startsWith('arena-')) return 'high';
  throw Error('Unknown effort role '+role);
}
