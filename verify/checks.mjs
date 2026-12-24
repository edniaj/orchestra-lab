import assert from 'node:assert/strict';

// The descriptions double as the CLI's feature map. Each check can run on its own.
export const features = {
  reading: {
    description: 'Check the four selected talks, workflow bookmarks, search, completion and notebook links.',
    async check({open,click,type,read,until}) {
      const kept = ['harness','patterns','context','poteto'];
      await open('engineering.html');
      assert.deepEqual(await read(() => [...document.querySelectorAll('.track > li')].map(el=>el.id)), kept,
        'Keep only the four selected talks in order');
      assert.deepEqual(await read(() => [...document.querySelectorAll('.notes-link')].map(link=>link.hash.slice(1))), kept);
      assert.ok(await read(() => document.querySelector('.lookup output').textContent === '4 of 4' &&
        [...document.querySelectorAll('.index a')].every(a=>document.getElementById(a.hash.slice(1)))));
      await open('engineering.html#workflow');
      await until('saved workflow references',()=>document.querySelector('#find').value==='#workflow' &&
        !!document.querySelector('.workflow-links a[href="https://github.com/KentBeck/BPlusTree3"]')?.offsetWidth &&
        !!document.querySelector('#context .more .tag')?.offsetWidth && document.querySelector('#poteto').hidden);
      await click('.lookup .clear-tag');
      await until('clear tag',()=>!document.querySelector('#find').value && !document.querySelector('#poteto').hidden);
      await click('#find');
      await type('Lauren Tan');
      assert.ok(await read(() => !document.querySelector('#poteto').hidden && !!document.querySelector('.track li[hidden]')),
        'Search should keep the talk and hide unrelated items');
      await click('#seen-poteto');
      await open('engineering.html#poteto');
      assert.ok(await read(() => document.querySelector('#seen-poteto').checked), 'Completion lost on reopen');
      await click('#poteto .notes-link');
      await until('Lauren Tan notebook', () => document.querySelector('#lesson')?.value === 'poteto');
      assert.deepEqual(await read(() => [...document.querySelector('#lesson').options].map(o=>o.value)), ['all',...kept]);
      assert.ok(await read(()=>!document.querySelector('#lesson optgroup') && document.querySelector('#lesson option').textContent==='ALL'));
      assert.equal(await read(() => document.querySelector('#reading').hash),'#poteto');
      await open('notes.html#tdd/expectations');
      assert.ok(await read(() => document.getElementById('tdd/expectations') && !document.querySelector('#reading').hash),
        'Older notes should still open and link back to the list');
    }
  },
  notes: {
    description: 'Write a chapter note, reopen it, check it stayed separate and enlarge the diagram.',
    async check({open,click,type,read,until}) {
      const path = 'notes.html#poteto/runtime';
      const chapter = '[id="poteto/runtime"]';
      await open(path);
      await click(chapter + ' textarea');
      await type('Check the outcome');
      await open(path);
      assert.equal(await read(s => document.querySelector(s).value, chapter + ' textarea'), 'Check the outcome', 'Chapter note lost on reopen');
      assert.equal(await read(() => document.querySelector('#scratchpad').value), '', 'Chapter note leaked into notebook');
      await click(chapter + ' .expand');
      await until('expanded runtime diagram', () => document.querySelector('#zoom[open] iframe')?.src.endsWith('#runtime'));
      await open('notes.html#context/plan');
      const revisit='[id="context/plan"] .revisit';
      await click(revisit+' > summary');
      const links=await read(s=>[...document.querySelectorAll(s+'[open] a')]
        .filter(a=>a.offsetWidth>0).map(a=>a.pathname.split('/').pop()),revisit);
      for (const file of ['research_codebase.md','create_plan.md','implement_plan.md','validate_plan.md',
        'fix-assert-syntax-validation-no-research.md','baml-test-assertion-validation-with-research.md']) {
        assert.ok(links.includes(file),'Missing workflow reference '+file);
      }
      await open('notes.html#context/compaction-trials');
      await until('compaction results within intentional compaction', () =>
        document.getElementById('context/compaction-trials')?.closest('details[open]')?.closest('.chapter')?.id === 'context/compact');
      await open('notes.html#pstack/guard');
      await until('context guidance and primary sources',()=>{
        const guide=document.getElementById('pstack/guard');
        return guide?.textContent.includes('Guard the Context Window') &&
          ['session-pickup.md','pause-safely.md','/recall/SKILL.md','hyperbo.la/w/agent-platform/']
            .every(source=>[...guide.querySelectorAll('a')].some(a=>a.href.includes(source)));
      });
      await open('notes.html#harness/routing');
      await until('working loop within just-in-time context', () =>
        document.getElementById('harness/routing')?.closest('details[open]')?.closest('.chapter')?.id === 'harness/timing');
      await click('[id="harness/routing"] .slides-link');
      await until('working loop diagram', () => document.querySelector('#zoom[open] iframe')?.src.endsWith('#routing'));
      await open('board.html?lesson=harness&preview=1#routing');
      await until('both guidance paths', () => document.querySelectorAll('#cards .node').length === 7 &&
        document.querySelector('#cards').textContent.includes('Read all required guidance') &&
        document.querySelector('#cards').textContent.includes('Read one optional guide') &&
        document.querySelector('#cards').textContent.includes('Continue'));
      for (const [book,parent,example,labels] of [
        ['harness','timing','fresh-session',['Start a fresh chat','Check source and result']],
        ['context','isolation','parallel-research',['Trace saved revisions','Trace Wednesday’s query','Lead checks both findings']]
      ]) {
        const id = book+'/'+example;
        await open('notes.html#'+id);
        await until('worked example '+id, (key,chapter) =>
          document.getElementById(key)?.closest('details[open]')?.closest('.chapter')?.id === chapter, id,book+'/'+parent);
        await click('[id="'+id+'"] .slides-link');
        await until('matching diagram '+id, hash => document.querySelector('#zoom[open] iframe')?.src.endsWith(hash),'#'+example);
        await open('board.html?lesson='+book+'&preview=1#'+example);
        await until('diagram content '+id, texts => texts.every(t => document.querySelector('#cards')?.textContent.includes(t)), labels);
      }
    }
  },
  cards: {
    description: 'Open a principle, return to its card, enlarge the diagram and follow an older example link.',
    async check({open,click,read,until}) {
      const start = '[id="harness/start"]';
      await open('notes.html#harness/cards');
      assert.equal(await read(() => document.querySelectorAll('main.cards #chapters > .chapter').length), 8);
      assert.ok(await read(() => [...document.querySelectorAll('#chapters > .chapter')].every(card =>
        card.querySelector('iframe').offsetWidth && !card.querySelector('.teach').offsetWidth &&
        card.querySelector('.takeaway').textContent && card.querySelector('.takeaway').getBoundingClientRect().top >= card.querySelector('iframe').getBoundingClientRect().bottom &&
        !card.querySelector('.open-chapter').textContent.includes('?'))));
      await click(start + ' .open-chapter');
      await until('full principle', s => location.hash === '#harness/start' &&
        document.querySelector(s + ' .teach .explanation')?.offsetHeight > 0, start);
      assert.equal(await read(s => document.querySelector(s + ' .open-chapter').textContent, start), 'Automate recurring bottlenecks');
      await read(() => history.back());
      await until('selected card', s => location.hash === '#harness/cards/start' &&
        !!document.querySelector('main.cards ' + s + '[data-selected]'), start);
      await click(start + ' .expand');
      await until('expanded card diagram', () => document.querySelector('#zoom[open] iframe')?.src.endsWith('#start'));
      await click('#zoom button');
      assert.ok(await read(() => location.hash === '#harness/cards/start' && !!document.querySelector('main.cards')));
      await open('notes.html#harness/subtree');
      await until('worked example inside scope', () => {
        const example = document.getElementById('harness/subtree');
        const rect = example?.getBoundingClientRect();
        return example?.closest('.chapter')?.id === 'harness/scope' && rect.height > 0 && rect.top < innerHeight && rect.bottom > 0;
      });
    }
  },
  overview: {
    description: 'Scan the four talks together, return to a card and share writing across views.',
    async check({open,click,type,read,until,viewport}) {
      const ids = () => [...document.querySelectorAll('main.cards #chapters .chapter')].map(card=>card.id);
      const chapter = '[id="poteto/contract"]';
      await open('notes.html');
      const expected = await read(() => ['harness','patterns','context','poteto'].flatMap(id=>
        window.lessons.find(book=>book.id===id).sections.map(part=>id+'/'+part.id)));
      assert.deepEqual(await read(ids), expected, 'The default overview should group all four talks in order');
      await click(chapter+' .expand');
      await until('matching board sheet', () => {
        const link = document.querySelector('#zoom[open] a');
        return link?.hash==='#contract' && new URL(link.href).searchParams.get('lesson')==='poteto';
      });
      await click('#zoom button');
      await click(chapter+' .open-chapter');
      await until('individual chapter', s=>location.hash==='#poteto/contract' &&
        !!document.querySelector(s+' .teach')?.offsetHeight, chapter);
      await read(() => history.back());
      await until('return to the same overview card', (s,count)=>{
        const rect=document.querySelector('main.cards '+s+'[data-selected]')?.getBoundingClientRect();
        return rect && rect.top<innerHeight && rect.bottom>0 && document.querySelectorAll('#chapters .chapter').length===count;
      }, chapter, expected.length);

      await open('notes.html#all/read');
      assert.deepEqual(await read(() => [...document.querySelectorAll('#chapters .chapter')]
        .filter(c=>c.querySelector('.teach')?.offsetHeight).map(c=>c.id)), expected);
      await click(chapter+' textarea');
      await type('Check the paste contract');
      await open('notes.html#poteto/contract');
      assert.equal(await read(s=>document.querySelector(s+' textarea').value,chapter), 'Check the paste contract');
      await read(()=>{
        const picker=document.querySelector('#lesson');
        picker.value='all';
        picker.dispatchEvent(new Event('change'));
      });
      await until('all four talks', count=>document.querySelectorAll('main.cards #chapters .chapter').length===count,expected.length);
      assert.deepEqual(await read(ids),expected);
      await click('#find-notes');
      await type('paste contract');
      await until('search personal text',s=>document.querySelector(s+' .my-preview')?.offsetHeight>0 &&
        document.querySelectorAll('#chapters .notebook:not([hidden])').length===1,chapter);
      await click(chapter+' .open-chapter');
      await until('open search result',()=>location.hash==='#poteto/contract');
      await read(()=>history.back());
      await until('back to search',s=>document.querySelector('#find-notes').value==='paste contract' &&
        document.querySelector(s+'[data-selected]')?.offsetHeight>0,chapter);

      await open('notes.html');
      await click('#index-view');
      await until('four-column index',()=>document.querySelectorAll('.index-mode .notebook').length===4 &&
        new Set([...document.querySelectorAll('.notebook')].map(group=>group.getBoundingClientRect().left)).size===4);
      assert.ok(await read(()=>[...document.querySelectorAll('.chapter')].every(c=>
        c.querySelector('.open-chapter').offsetHeight>0 && !c.querySelector('figure').offsetHeight)));
      await click('[id="context/plan"] .open-chapter');
      await until('open from index',()=>location.hash==='#context/plan' &&
        document.querySelector('#lesson').value==='context' && !!document.querySelector('[id="context/plan"] .teach')?.offsetHeight);
      await read(()=>history.back());
      await until('index position',()=>!!document.querySelector('.index-mode [id="context/plan"][data-selected]'));
      await viewport(1280,720);
      await read(()=>window.scrollTo(0,0));
      assert.ok(await read(()=>[...document.querySelectorAll('.chapter')].every(c=>
        c.getBoundingClientRect().bottom<=innerHeight)), 'Index should fit at 1280×720');
      await viewport(375,810);
      for (const mode of ['index','card','read']) {
        await click('#'+mode+'-view');
        await until('mobile '+mode,m=>document.querySelector('#'+m+'-view').getAttribute('aria-pressed')==='true',mode);
        assert.ok(await read(()=>document.documentElement.scrollWidth<=innerWidth),'Horizontal overflow in '+mode);
      }
      await viewport();
      await open('notes.html#all/index');
    }
  },
  slides: {
    description: 'Browse original slides, zoom a screenshot and jump back to its editable diagram.',
    async check({open,click,read,until}) {
      for (const [book,count] of [['patterns',2],['poteto',9],['harness',1],['context',24]]) {
        await open('notes.html#'+book);
        const originals=await read(()=>[...document.querySelectorAll('.original[open] img')].map(img=>{
          img.loading='eager';
          return {src:img.src,id:img.closest('.chapter').id};
        }));
        assert.equal(originals.length,count);
        assert.equal(new Set(originals.map(o=>o.src)).size,count);
        await until('uncropped original images',()=>[...document.querySelectorAll('.original img')].every(img=>
          img.alt && img.naturalWidth===Number(img.getAttribute('width')) && img.naturalHeight===Number(img.getAttribute('height'))));
        await click('#sources .slides-link');
        assert.equal(await read(()=>document.querySelector('#slides .next').getClientRects().length===0),count===1);
        for (const [i,{src,id}] of originals.entries()) {
          if (i) await click('#slides .next');
          await until('slide for '+id, url=>{
            const img=document.querySelector('#slides[open] img');
            return img?.src===url && img.complete && img.naturalWidth>0;
          },src);
          assert.equal(await read(()=>document.querySelector('#slides .to-chapter').hash),'#'+id);
        }
        await click('#slides .slide-view button');
        await until('image zoom',()=>document.querySelector('.slide-view').scrollWidth>document.querySelector('.slide-view').clientWidth);
        await click('#slides .to-chapter');
        await until('chapter jump',id=>!document.querySelector('#slides').open && location.hash==='#'+id &&
          document.querySelector('#outline [aria-current]')?.hash==='#'+id, originals.at(-1).id);
        const chapter='[id="'+originals.at(-1).id+'"]';
        await click(chapter+' .original:nth-last-child(1 of .original) button');
        await until('reopen original slide',src=>document.querySelector('#slides[open] .file')?.href===src, originals.at(-1).src);
        await click('#slides .close');
        await click(chapter+' .expand');
        assert.ok(await read(()=>document.querySelector('#zoom[open] iframe')?.src.includes('board.html')));
        await click('#zoom button');
      }
    }
  },
  workflow: {
    description: 'Duplicate Workflow v0, edit one sticky and reopen both sheets to check the original stayed intact.',
    async check({open,click,type,read,until}) {
      const sheet = async id => {
        await open('board.html#' + id);
        await until('selected sheet ' + id, key => !document.body.inert &&
          document.querySelector('.sheet-tab-group.active')?.dataset.sheetId === key, id);
      };
      const idea = '[data-id="idea"] textarea';
      const note = () => read(s => document.querySelector(s).value, idea);
      await sheet('workflow-v0');
      const original = await note();
      await click('.sheet-tab-group.active .sheet-settings');
      await read(() => [...document.querySelectorAll('#sheetMenu button')].find(b => b.textContent === 'Duplicate').click());
      const copy = await read(() => document.querySelector('.sheet-tab-group.active').dataset.sheetId);
      assert.notEqual(copy, 'workflow-v0');
      await click(idea);
      await type('Try a fresh verifier');
      await until('saved copy', () => document.querySelector('#saveState').textContent === 'Saved locally');
      await sheet(copy);
      assert.match(await note(), /Try a fresh verifier/, 'Lost the new idea on the copy');
      await sheet('workflow-v0');
      assert.equal(await note(), original, 'Editing the copy changed the original');
    }
  },
  reviews: {
    description: 'Check both review passes, repo updates, saved marks across views and offline isolation.',
    async check(browser) {
      const {checkReviews} = await import('./reviews.mjs');
      await checkReviews(browser);
    }
  },
  mermaid: {
    description: 'Open Mermaid from Board, zoom, inspect the source and recover from a broken file edit.',
    async check(browser) {
      const {checkMermaid} = await import('./mermaid.mjs');
      await checkMermaid(browser);
    }
  },
  shared: {
    description: 'Check browser and file edits, live refresh, view stability, conflicts and offline isolation.',
    async check(browser) {
      const {checkShared} = await import('./shared.mjs');
      await checkShared(browser);
    }
  },
  board: {
    description: 'Open the runtime sheet, add a sticky, reopen the board and verify the text on that sheet.',
    async check({open,click,type,read,until}) {
      const path = 'board.html?lesson=poteto#runtime';
      const ready = () => until('active runtime sheet', () => !document.body.inert &&
        !!document.querySelector('[data-sheet-id="runtime"] [aria-selected="true"]') &&
        !!document.querySelector('#cards .node'));
      await open(path);
      await ready();
      await click('#stickyAdd');
      await until('sticky editor focus', () => document.activeElement.matches('.sticky textarea'));
      await type('Verify after reopening');
      await until('board autosave', () => document.querySelector('#saveState').textContent === 'Saved locally');
      await open(path);
      await ready();
      assert.equal(await read(() => document.querySelector('.sticky textarea')?.value), 'Verify after reopening', 'Sticky lost on reopen');
    }
  }
};
