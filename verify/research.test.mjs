import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import { buildResearchPrompt, research } from '../workflow/research.mjs';
import { groups,source } from '../orchestra/notes.mjs';

const read = file => readFileSync(new URL(file, import.meta.url), 'utf8').replaceAll('\r\n', '\n');

test('Research matches protocol.json research.P from both Experiment 2 archives', () => {
  const original = read('../test_workflow/research/pstack.md');
  assert.equal(createHash('sha256').update(original).digest('hex'),
    '875e76d7bfbdb28109b2a3c13b520eb237f8b9c3d7930035f3d8c4bc5aa484b6');
  assert.equal(research, original);
  assert.equal(buildResearchPrompt('Request 1\nCheck totals', 'Verify totals'),
    'Request 1\nCheck totals\n\nVerify totals\n\n' + original);
  assert.throws(() => buildResearchPrompt(' ', 'Verify totals'));
});

test('The live Research stage points only to the pstack principle', () => {
  const diagram = read('../workflow/execution.mmd');
  const stage = diagram.split('subgraph investigation[')[1].split('request([')[0];
  assert.match(stage, /research -\.\.-> pstack/);
  assert.match(stage, /Lauren Tan · pstack/);
  assert.doesNotMatch(stage, /Ryan|Dex|Working loop|Frame for long tasks/);
  assert.equal(diagram.match(/framing --> investigation/g)?.length, 1);
  assert.match(diagram, /investigation --> architecture --> split/);
  assert.match(diagram, /subgraph architecture\[.*?\bdesign\["<b>Architecture & contracts<\/b>/s);
});

test('Board places Ryan at the design and QA decisions, outside automatic context recovery', () => {
  const graph = read('../workflow/execution.mmd');
  const continuity = graph.split('subgraph continuity[')[1].split('style continuity ')[0];
  assert.match(continuity,/Codex handles compaction/);
  assert.match(continuity,/Optional file read/);
  assert.match(continuity,/handover -\.\.-> guard\["Lauren Tan · pstack/);
  assert.doesNotMatch(continuity,/Ryan Lopopolo|Just-in-time context|Intentional compaction/);
  assert.ok(!groups.support.includes('harness/timing') && !groups.support.includes('context/compact'));
  assert.deepEqual(groups.research,['pstack/guard']);
  for (const [stage,id,from,to] of [['plan','harness/scope','design','boundaries'],['verify','harness/qa-plan','verify','proof']]) {
    assert.ok(groups[stage].includes(id));
    const {author,title}=source(id);
    assert.ok(graph.includes(to+'["'+author+'<br/><b>'+title+'</b>'));
    assert.ok(graph.includes(from+' -..-> '+to));
  }
});
