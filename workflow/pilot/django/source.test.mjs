import assert from 'node:assert/strict';
import test from 'node:test';
import {view} from './source.mjs';
import {plan} from './run.mjs';
const files=new Map([['django/first.py',Array.from({length:95},(_,i)=>'needle '+(i+1)).join('\n')],
  ['tests/forms_tests/example.py','NEEDLE\nnext'],['django/long.py','z'.repeat(500)]]);

test('Case pairing and trigger changes leave task membership balanced',()=>{
  for(const task of ['forms','orm','joint']){
    assert.deepEqual(plan.filter(([k])=>k===task).map(r=>r[1]).sort(),['default','early']);
  }
});
test('Only the in-memory tree can be read or searched',()=>{
  assert.equal(view(files,'read_file',{path:'../orm.json'}),null);
  assert.equal(view(files,'read_file',{path:'forms.json'}),null);
  assert.equal(view(files,'search_repo',{query:'needle',prefix:'../'}),'No matches.');
  assert.equal(view(files,'unknown',{path:'django/first.py'}),null);
});
test('File reads use one-based inclusive numbers and bounded excerpts',()=>{
  const read=args=>view(files,'read_file',{path:'django/first.py',...args});
  assert.equal(read({start:2,end:3}),'2 needle 2\n3 needle 3');
  assert.equal(read({start:8,end:95}).split('\n').length,70);
  assert.equal(read({start:99}),'No lines at that range.');
  assert.equal(read({path:'django/long.py'}).length,242);
});
test('Search is literal, prefix scoped and paginated',()=>{
  const search=args=>view(files,'search_repo',args);
  assert.equal(search({query:'Needle'}).split('\n').length,22);
  assert.equal(search({query:'needle',skip:95}),'tests/forms_tests/example.py:1 NEEDLE');
  assert.equal(search({query:'needle',prefix:'tests/'}),'tests/forms_tests/example.py:1 NEEDLE');
  assert.equal(search({query:'n.*e'}),'No matches.');
  assert.equal(search({query:'',prefix:'tests/'}),'tests/forms_tests/example.py');
});