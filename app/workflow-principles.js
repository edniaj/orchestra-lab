// Shared by the runner and the Mermaid board. The Notes shelf also keeps historical candidates.
export const groups = {
  frame: ['pstack/restate','pstack/frame','harness/sequence','vibe/architecture','context/judgment'],
  research: ['pstack/guard'], // Provenance only. The tested prompt is loaded separately.
  plan: ['harness/scope','poteto/architecture','patterns/lanes','vibe/architecture','context/judgment',
    'context/leverage','pstack/architecture','patterns/choose','parallel/planning','patterns/verbatim'],
  build: ['patterns/verbatim','parallel/worktrees','parallel/run','poteto/driver','pstack/evidence',
    'harness/qa-plan','manual/baseline'],
  verify: ['patterns/verify','patterns/team','poteto/contract','poteto/regression','poteto/handoff',
    'poteto/runtime','harness/qa-plan'],
  support: ['pstack/guard','context/isolation','context/budget','skills/discovery','evals/trace','poteto/tokens'],
};

export function sourceFrom(lessons,key) {
  const [book, section] = key.split('/');
  const volume = lessons.find(b => b.id === book);
  const chapter = volume?.sections.find(s => s.id === section);
  if (!chapter) throw Error('Missing Notes chapter ' + key);
  const author = chapter.discussion ? 'Local discussion example' :
    book === 'pstack' ? 'Lauren Tan · pstack' : volume.author;
  // The owner explicitly retained only item one of Phase A for framing.
  const passage = key === 'pstack/frame' ? 'Definition of done only. What should the user see?' :
    chapter.takeaway ?? chapter.summary;
  return {key, author, title:chapter.title, passage, url:'http://127.0.0.1:4327/app/notes.html#'+key};
}
