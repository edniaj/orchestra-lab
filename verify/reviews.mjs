import assert from 'node:assert/strict';
import { once } from 'node:events';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { createBoardServer } from '../board-server.mjs';

export async function checkReviews({open,click,read,until,viewport}) {
  // verify.mjs uses a disposable VM directory without the user's workflow.
  mkdirSync('workflow');
  const reviewsPath = resolve('workflow','reviews.json');
  const chapter = 'harness/sequence', other = 'pstack/restate';
  const initial = {discussed:true,reviewed:false};
  const saved = () => JSON.parse(readFileSync(reviewsPath));
  writeFileSync(reviewsPath,JSON.stringify({[chapter]:initial,[other]:initial}));
  const server = createBoardServer({reviewsPath});
  server.listen(0,'127.0.0.1');
  try {
    await once(server,'listening');
    const base = 'http://127.0.0.1:'+server.address().port+'/app/notes.html#';
    const input = (id,name) => '[id="'+id+'"] .reviews input[name="'+name+'"]';
    const expect = (id,d,r) => until('marks on '+id, (key,one,two)=>{
      const boxes = document.getElementById(key)?.querySelectorAll('.reviews input');
      return boxes?.length===2 && [...boxes].every(el=>!el.disabled && el.offsetWidth && el.getAttribute('aria-label')) &&
        boxes[0].checked===one && boxes[1].checked===two;
    },id,d,r);
    await open(base+'all/index');
    await expect(chapter,true,false);
    await click(input(chapter,'reviewed'));
    await expect(chapter,true,true);
    assert.equal(await read(()=>location.hash),'#all/index');
    assert.deepEqual(saved()[chapter],{discussed:true,reviewed:true});
    await open(base+'harness/cards');
    await expect(chapter,true,true);
    await click(input(chapter,'discussed'));
    await expect(chapter,false,true);
    assert.equal(await read(()=>location.hash),'#harness/cards');
    await open(base+chapter);
    await expect(chapter,false,true);
    const start = await read(()=>performance.timeOrigin);
    writeFileSync(reviewsPath,JSON.stringify({...saved(),[chapter]:initial}));
    await expect(chapter,true,false);
    assert.equal(await read(()=>performance.timeOrigin),start);
    await viewport(375,810);
    await open(base+other);
    await expect(other,true,false);
    assert.ok(await read(()=>document.documentElement.scrollWidth<=innerWidth));
    await viewport();
    await open('notes.html#'+other);
    await expect(other,true,false);
    assert.equal(await read(()=>document.querySelector('#shared-reviews').href),'http://127.0.0.1:4327/app/notes.html#'+other);
    await click(input(other,'reviewed'));
    await open('notes.html#'+other);
    await expect(other,true,true);
    assert.deepEqual(saved()[other],initial);
    await open(base+other);
    await expect(other,true,false);
    await open(base+'all/index');
    await read(()=>{
      const stage=document.querySelector('#stage');
      stage.value='framing';
      stage.dispatchEvent(new Event('change'));
    });
    await until('Problem framing checklist',()=>location.hash==='#framing/index' &&
      document.querySelector('.review-key').textContent==='Discussed 2/5 · V1 reviewed 0/5' &&
      document.querySelector('#shared-reviews').hidden);
    await expect(other,true,false);
    assert.deepEqual(await read(()=>[...document.querySelectorAll('#chapters .chapter')].map(c=>c.id).sort()),
      ['context/judgment','harness/sequence','pstack/frame','pstack/restate','vibe/architecture']);
    await click(input('pstack/frame','discussed'));
    await expect('pstack/frame',true,false);
    await open(base+'research/index');
    await expect('pstack/frame',true,false);
      await expect('pstack/guard',false,false);
      await expect('harness/tools',false,false);
    assert.equal(await read(()=>document.querySelector('#stage').value),'research');
    await open(base+'architecture/index');
    await until('Architecture and contracts checklist',()=>document.querySelector('#stage').value==='architecture' &&
        document.querySelectorAll('#chapters .chapter').length===8);
    assert.deepEqual(await read(()=>[...document.querySelectorAll('#chapters .chapter')].map(c=>c.id).sort()),
        ['context/judgment','context/leverage','harness/scope','patterns/choose','patterns/lanes','poteto/architecture','pstack/architecture','vibe/architecture']);
      for (const [id,count] of [['execution',8],['quality',7],['support',6]]) {
        await open(base+id+'/index');
        await until(id+' stage loaded', (id,count)=>document.querySelector('#stage').value===id &&
          document.querySelectorAll('#chapters .chapter').length===count,id,count);
      }
    await open('notes.html#all/index');
    assert.equal(await read(()=>document.querySelector('#shared-reviews').href),'http://127.0.0.1:4327/app/notes.html#all/index');
    await open(base+'framing/index');
    await expect('pstack/frame',true,false);
    await viewport(956,990);
    await open('notes.html#all/index');
    await expect(chapter,true,false);
    const fileStart = await read(()=>performance.timeOrigin);
    const keys=['context/plan','context/judgment','context/fresh','context/on-demand',
      'context/research','context/isolation','harness/timing','harness/sequence'];
    writeFileSync(reviewsPath,JSON.stringify(Object.fromEntries(keys.map(id=>[id,initial]))));
    await expect('context/on-demand',true,false);
    assert.equal(await read(()=>performance.timeOrigin),fileStart);
    assert.equal(await read(()=>document.querySelectorAll('.reviews input:checked').length),keys.length);
    assert.ok(await read(()=>document.documentElement.scrollWidth<=innerWidth &&
      document.querySelector('#shared-reviews').textContent.includes('Repo checks')));
    await viewport();
  } finally {
    server.close();
  }
}
