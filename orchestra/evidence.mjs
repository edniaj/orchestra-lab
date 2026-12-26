import {createHash} from 'node:crypto';

export const failureTool = {type:'function',name:'read_failure',
  description:'Read one historical failed run as paged JSON. Index and optional offset start at zero.',
  inputSchema:{type:'object',properties:{index:{type:'integer',minimum:0},offset:{type:'integer',minimum:0}},
    required:['index'],additionalProperties:false}};

export function readFailure(read,args) {
  if (!args || typeof args!=='object' || !Object.hasOwn(args,'index') ||
      Object.entries(args).some(([key,n])=>!['index','offset'].includes(key) || !Number.isSafeInteger(n) || n<0))
    throw Error('Invalid failure index or offset');
  const record = read(args.index), start = args.offset??0;
  if (start>=record.length) throw Error('Offset past the end of this record');
  if (/[\uDC00-\uDFFF]/.test(record[start])) throw Error('Invalid offset inside a Unicode character');
  let end = start+16336;
  if (!record.slice(start,end).isWellFormed()) end--;
  return record.slice(start,end)+(end<record.length?'\nContinue at offset '+end:'');
}

const fingerprint = bytes => bytes===undefined ? null : createHash('sha256').update(bytes).digest('hex');

// Save identities, not copies of earlier private source files. A missing path
// means a deletion. The reviewer can compare a final test to the one run red.
export function snapshotEdits(files,paths) {
  return paths.map(path=>[path,fingerprint(files.get(path))]);
}

// Only host observations from earlier worker executions. Never pass on a
// builder's opinion, or use a different revision as evidence of a final pass.
export function failureEvidence(state,files,revision) {
  const rows = (state.failedChecks??[]).filter(r=>r.stage.startsWith('worker-') && r.revision!==revision);
  if (!rows.length) return {};
  function detail(index) {
    const row = rows[index];
    if (!row) throw Error('Unknown failure index');
    const owner = state.plan.tasks.find(t=>'worker-'+t.id===row.stage);
    const paths = row.edits?.map(([path,hash])=>[path,hash===fingerprint(files.get(path))?'same as final':'differs from final']);
    return {index,revision:row.revision,check:row.id,code:row.code,timedOut:!!row.timedOut,
      assignedCases:owner?.cases,changesFromBase:paths??'unknown',output:row.output};
  }
  // Keep a small sample in the prompt. A later failure of the same command
  // may be the first one with a real regression test.
  const sample = [];
  for (let i=0;i<rows.length && sample.length<3;i++) {
    if (!rows[i].edits?.length || rows[i].timedOut) continue;
    const {output,changesFromBase,...info} = detail(i);
    sample.push(JSON.stringify({...info,paths:changesFromBase.slice(0,10),morePaths:changesFromBase.length>10,
      output:output.length<=1100?output:output.slice(0,500)+'…'+output.slice(-600)}));
  }
  const prompt = ['Historical check failures on other snapshots in observation order, indices 0 to '+(rows.length-1)+'.',
    'Use read_failure for the recorded details. Paths compare the edits present at failure with the final files. Assigned cases describe scope only.',
    'When test-first evidence matters, check the actual failing assertion, file versions and order. Timeouts and unrelated errors prove no regression. A changed test needs separate evidence. Earlier checks cannot approve this revision.',
    ...sample].join('\n');
  return {prompt,read:index=>JSON.stringify(detail(index))};
}
