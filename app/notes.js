(() => {
  const $ = selector => document.querySelector(selector);
  const books = window.lessons;
  const readingList = ['harness','patterns','context','poteto'];
  const featured = readingList.map(id=>books.find(book=>book.id===id));
  const allNotes = {id:'all', title:'All notes', members:featured};
  // Stage views reuse chapter IDs, including sources outside the four featured talks.
  // A chapter can apply to several stages without duplicating the user's checks.
  function stageView(id,title,topics) {
    const members = Object.entries(topics).map(([key,ids])=>{
      const book=books.find(b=>b.id===key);
      return {...book,sections:book.sections.filter(part=>ids.includes(part.id))};
    });
    return {id,title,members};
  }
  const stages = [
    stageView('framing','Problem framing',{
      pstack:['restate','frame'], harness:['sequence'], vibe:['architecture'], context:['judgment']
    }),
    stageView('research','Research',{
      context:['fresh','on-demand','isolation','research','plan'], vibe:['context','tools'], harness:['timing','tools'], pstack:['frame','guard']
    }),
    stageView('architecture','Architecture & contracts',{
      harness:['scope'], poteto:['architecture'], patterns:['lanes','choose'], vibe:['architecture'],
      context:['judgment','leverage'], pstack:['architecture']
    }),
    stageView('execution','Implementation & integration',{
      patterns:['verbatim'],parallel:['planning','worktrees','run'],poteto:['driver'],
      pstack:['evidence'],harness:['qa-plan'],manual:['baseline']
    }),
    stageView('quality','Verification & delivery',{
      patterns:['verify','team'],poteto:['contract','regression','handoff','runtime'],harness:['qa-plan']
    }),
    stageView('support','Context & skills',{
      pstack:['guard'],context:['isolation','budget'],skills:['discovery'],evals:['trace'],poteto:['tokens']
    })
  ];
  const stage = $('#stage'), sharedReviews = $('#shared-reviews');
  for (const item of stages) stage.append(new Option(item.title,item.id));
  stage.onchange=()=>{location.hash=stage.value+'/'+(inIndex()?'index':inCards()?'cards':'read');};
  const search = $('#find-notes');
  let groups = [];
  const picker = $('#lesson'), chapters = $('#chapters'), outline = $('#outline');
  const main = $('main'), reader = $('#read-view'), cards = $('#card-view'), indexView = $('#index-view');
  const pad = $('#scratchpad'), status = $('#save-status'), zoom = $('#zoom');
  const prefix = 'project-orchestration.notes.';
  const drafts = new Map();
  let current, storageAvailable = true;
  const padKey = id => id === 'patterns' ? 'project-orchestration.scratchpad.v1' : prefix + id;
  const keyFor = (book, section) => prefix + book.id + '.' + section.id;
  const hashFor = (book, section) => '#' + book.id + '/' + section.id;
  const source = (book, time) => {
    if (!book.video) return book.url;
    const url = 'https://www.youtube.com/watch?v=' + book.video;
    if (!time) return url;
    const seconds = time.split(':').reduce((n, part) => n*60 + Number(part),0);
    return url + '&t=' + seconds + 's';
  };
  function outside(label, href) {
    const link = document.createElement('a');
    link.textContent = label;
    link.href = href;
    link.target = '_blank';
    link.rel = 'noopener';
    return link;
  }
  function read(key) {
    if (drafts.has(key)) return drafts.get(key);
    try { return localStorage.getItem(key) || ''; }
    catch { storageAvailable = false; return ''; }
  }

  // Reviews belong to a chapter across all views. Personal writing stays local.
  const reviewApi = $('meta[name="reviews-api"]')?.content;
  sharedReviews.hidden = location.protocol !== 'file:';
  const reviewStatus = $('#review-status'), reviewQueue = [];
  const localReviewKey = (id,field) => prefix+'review.'+id+'.'+field;
  let reviews = {}, reviewTag, syncing = false, messageTimer;
  function reviewMessage(text, duration = 0) {
    clearTimeout(messageTimer);
    messageTimer = null;
    reviewStatus.textContent = text;
    if (duration) messageTimer = setTimeout(()=>reviewMessage(''),duration);
  }
  function showReviews() {
    let localEdits = false;
    for (const box of chapters.querySelectorAll('.reviews input')) {
      const id = box.closest('.chapter').id;
      const pending = reviewQueue.find(edit=>edit.chapter===id && edit.field===box.name);
      box.disabled = !!pending || (!!reviewApi && !reviewTag);
      const saved = !!reviews[id]?.[box.name];
      const local = reviewApi ? '' : read(localReviewKey(id,box.name));
      box.checked = pending?.checked ?? (local ? local==='1' : saved);
      if (local && box.checked!==saved) localEdits = true;
    }
    if (!sharedReviews.hidden) sharedReviews.textContent = !window.repoReviews || localEdits
      ? 'Local checks · Open shared Notes ↗' : 'Repo checks · Edit in shared Notes ↗';
    if (current?.members) {
      const count = name=>chapters.querySelectorAll('.reviews input[name="'+name+'"]:checked').length;
      const total = chapters.querySelectorAll('.chapter').length;
      $('.review-key').textContent = reviewApi && !reviewTag ? 'Loading repo checks…'
        : 'Discussed '+count('discussed')+'/'+total+' · V1 reviewed '+count('reviewed')+'/'+total;
    }
  }
  // Serialize edits and reads so a slow poll cannot undo a newer check.
  async function syncReviews() {
    if (!reviewApi || syncing || (document.hidden && !reviewQueue.length)) return;
    syncing = true;
    const edit = reviewQueue[0];
    try {
      const options = edit
        ? {method:'PUT', headers:{'Content-Type':'application/json'}, body:JSON.stringify(edit), keepalive:true}
        : {headers:reviewTag ? {'If-None-Match':reviewTag} : {}};
      const res = await fetch(reviewApi,{...options,cache:'no-store',signal:AbortSignal.timeout(5000)});
      if (res.status !== 304) {
        if (!res.ok) throw Error();
        reviews = await res.json();
        reviewTag = res.headers.get('etag');
        if (edit) reviewMessage('Review saved to repo',1500);
        else showReviews();
      }
      if (!edit && !messageTimer && reviewStatus.textContent) reviewMessage('');
    } catch {
      reviewMessage(edit ? 'Review change not saved. Check the box again.' : 'Review sync paused. Retrying…',edit ? 6000 : 0);
    } finally {
      if (edit) {
        reviewQueue.shift();
        showReviews();
      }
      syncing = false;
      if (reviewQueue.length) syncReviews();
    }
  }
  chapters.addEventListener('change', e=>{
    const box = e.target;
    if (!box.matches('.reviews input')) return;
    const chapter = box.closest('.chapter').id;
    if (reviewApi) {
      reviewQueue.push({chapter,field:box.name,checked:box.checked});
      showReviews();
      syncReviews();
    } else {
      try {
        const key = localReviewKey(chapter,box.name);
        if (box.checked===!!reviews[chapter]?.[box.name]) localStorage.removeItem(key);
        else localStorage.setItem(key,box.checked?'1':'0');
        showReviews();
        reviewMessage('Review saved in this browser only',2200);
      } catch {
        box.checked = !box.checked;
        reviewMessage('Review change not saved. Browser storage unavailable.',4500);
      }
    }
  });
  // A file page cannot call the same-origin API. Load the server's validated
  // snapshot as a classic script, just like the lesson data. Keep edits local.
  function loadSnapshot() {
    if (document.hidden || syncing) return;
    syncing = true;
    const script=document.createElement('script');
    script.src='../workflow/reviews.snapshot.js?v='+Date.now();
    script.onload=script.onerror=()=>{
      script.remove();
      syncing = false;
      if (window.repoReviews && JSON.stringify(window.repoReviews)!==reviewTag) {
        reviews=window.repoReviews;
        reviewTag=JSON.stringify(reviews);
        showReviews();
      }
    };
    document.head.append(script);
  }
  if (reviewApi) {
    syncReviews();
    setInterval(syncReviews,1200);
    document.addEventListener('visibilitychange',syncReviews);
  } else {
    if (location.protocol==='file:') {
      loadSnapshot();
      setInterval(loadSnapshot,1500);
      document.addEventListener('visibilitychange',loadSnapshot);
    }
    window.addEventListener('storage', e=>{
      if (e.key?.startsWith(prefix+'review.')) showReviews();
    });
  }
  // The overview shows the same personal writing as each notebook, including
  // older notes on examples that have since moved inside a chapter.
  function previewWriting(input) {
    const block=input.closest('.chapter, .source-heading');
    if (!block || !current?.members) return;
    const value=[...block.querySelectorAll('textarea')].map(field=>field.value.trim()).filter(Boolean).join('\n');
    block.querySelector('.my-preview').textContent=value;
  }
  function bind(input,key) {
    input.value = read(key);
    input.dataset.key = key;
    input.oninput = () => {
      drafts.set(key,input.value);
      previewWriting(input);
      try {
        localStorage.setItem(key,input.value);
        status.textContent = 'Saved in this browser';
      } catch {
        storageAvailable = false;
        status.textContent = 'Unsaved · Download a copy';
      }
      input.closest('.personal')?.classList.toggle('unsaved',!storageAvailable);
    };
  }
  window.addEventListener('storage', e => {
    if (!e.key) return;
    const field = [...document.querySelectorAll('textarea')].find(t=>t.dataset.key===e.key);
    if (field && document.activeElement===field) {
      status.textContent='Edited in another tab · Download a copy';
      drafts.set(e.key,field.value);
    } else {
      drafts.delete(e.key);
      if (field) {
        field.value=e.newValue || '';
        previewWriting(field);
        if (field.closest('.example')) field.closest('.personal').hidden=!field.value;
      }
    }
  });

  function boardUrl(book, part, preview = false) {
    const url = new URL('board.html',location.href);
    if (!part.sheet) url.searchParams.set('lesson',book.id);
    if (preview) {
      url.searchParams.set('preview','1');
      url.searchParams.set('theme',document.documentElement.dataset.theme);
    }
    url.hash = part.sheet || part.id;
    return url.href;
  }

  // Reserve the diagram's footprint before its lazy frame loads. This keeps
  // jumps to chapters stable even on the longest lesson.
  function ratio(part) {
    if (part.sheet) return ({verify:2.25,team:2.25,choose:1.96,'best-of-n':2.15})[part.sheet] || 2.15;
    const flow=part.flow;
    if (flow.ratio) return flow.ratio;
    if (flow.branches) return flow.branches.length===2 ? 3 : 1.98;
    if (flow.retry) return 3.35;
    return flow.length===4 ? 6.4 : 5.1;
  }
  // Create a frame only near the viewport. Setting src on a live frame as
  // we scroll would add the preview's navigations to browser Back history.
  const previews=new IntersectionObserver(entries=>{
    for (const {target, isIntersecting} of entries) {
      if (!target.isConnected) continue;
      if (!isIntersecting) target.replaceChildren();
      else if (!target.firstChild) {
        const frame=document.createElement('iframe');
        frame.title=target.dataset.title;
        frame.inert=true;
        frame.tabIndex=-1;
        frame.src=target.dataset.preview;
        target.append(frame);
      }
    }
  },{rootMargin:'900px 0px'});
  function setDiagram(frame,book,part,defer=false) {
    frame.title = part.title + ' · diagram';
    frame.style.aspectRatio = String(ratio(part));
    const url=boardUrl(book,part,true);
    if (defer) {
      const slot=document.createElement('div');
      slot.className='diagram-slot';
      slot.style.aspectRatio=frame.style.aspectRatio;
      slot.dataset.preview=url;
      slot.dataset.title=frame.title;
      frame.replaceWith(slot);
      previews.observe(slot);
    } else frame.src=url;
  }
  function enlargeDiagram(book,part) {
    $('#diagram-name').textContent = part.title;
    zoom.querySelector('a').href = boardUrl(book,part);
    const large = document.createElement('iframe');
    large.inert = true;
    setDiagram(large,book,part);
    $('#large').replaceChildren(large);
    zoom.showModal();
  }
  function showDiagram(card,book,part) {
    setDiagram(card.querySelector('iframe'),book,part,!!current.members);
    card.querySelector('.credit').textContent = part.credit || (part.sourceDiagram ? 'Redrawn from your screenshot' : 'Teaching diagram');
    const edit = card.querySelector('.edit');
    edit.href = boardUrl(book,part);
    const enlarge = card.querySelector('.expand');
    enlarge.title = 'Enlarge diagram';
    enlarge.setAttribute('aria-label','Enlarge diagram · '+part.title);
    enlarge.onclick = () => enlargeDiagram(book,part);
  }
  zoom.querySelector('button').onclick = () => zoom.close();
  zoom.onclose = () => $('#large').replaceChildren();

  // A slide may illustrate several chapters. Only its main chapter carries
  // the full image, so it appears just once in the notebook's slide sequence.
  const slides = $('#slides'), view = slides.querySelector('.slide-view');
  const zoomImage = view.querySelector('button');
  let originals = [], slideIndex = 0;
  function showSlide(index) {
    slideIndex = (index + originals.length) % originals.length;
    const part = originals[slideIndex], slide = part.slide;
    $('#slide-name').textContent = slide.title;
    slides.querySelector('.position').textContent = (slideIndex+1)+' / '+originals.length;
    slides.querySelector('.position').parentElement.hidden = originals.length===1;
    slides.querySelector('.file').href = slide.src;
    slides.querySelector('.to-chapter').href = current.members
      ? '#'+current.id+'/read/'+part.book.id+'/'+part.id : hashFor(current,part);
    zoomImage.setAttribute('aria-pressed','false');
    const img = view.querySelector('img');
    Object.assign(img,{width:slide.width,height:slide.height,alt:slide.alt,src:slide.src});
    if (!slides.open) slides.showModal();
    view.scrollTo(0,0);
  }
  zoomImage.onclick = () => {
    zoomImage.setAttribute('aria-pressed',String(zoomImage.getAttribute('aria-pressed')!=='true'));
  };
  slides.querySelector('.previous').onclick = () => showSlide(slideIndex-1);
  slides.querySelector('.next').onclick = () => showSlide(slideIndex+1);
  slides.querySelector('.close').onclick = () => slides.close();
  slides.querySelector('.to-chapter').onclick = () => slides.close();
  slides.onkeydown = e => {
    if (originals.length<2 || e.altKey || e.ctrlKey || e.metaKey || zoomImage.getAttribute('aria-pressed')==='true') return;
    if (e.key==='ArrowLeft' || e.key==='ArrowRight') {
      e.preventDefault();
      showSlide(slideIndex + (e.key==='ArrowRight' ? 1 : -1));
    }
  };
  function slideButton(label, index) {
    const button=document.createElement('button');
    button.type='button';
    button.className='slides-link';
    button.setAttribute('aria-haspopup','dialog');
    button.textContent=label;
    button.onclick=()=>showSlide(index);
    return button;
  }
  const slidesFor = part => part.slides || (part.slide ? [part.slide] : []);
  function addOriginal(card,part,slide) {
    const index=originals.findIndex(p=>p.slide===slide);
    if (index<0) return;
    if (part.slideRef) {
      card.querySelector('.extra').append(slideButton('View original slide',index));
      return;
    }
    const original=$('#original-slide').content.firstElementChild.cloneNode(true);
    const {title,src,alt,width,height}=slide;
    original.querySelector('summary span').textContent=title;
    const img=original.querySelector('img');
    Object.assign(img,{width,height,alt,src});
    original.querySelector('button').onclick=()=>showSlide(index);
    card.querySelector('.personal').before(original);
  }
  new MutationObserver(() => {
    for (const element of document.querySelectorAll('.diagram-slot, iframe')) {
      const url = new URL(element.dataset.preview || element.src);
      url.searchParams.set('theme',document.documentElement.dataset.theme);
      if (element.dataset.preview) element.dataset.preview=url.href;
      else {
        const next=element.cloneNode(false);
        next.src=url.href;
        element.replaceWith(next);
      }
    }
  }).observe(document.documentElement,{attributes:true,attributeFilter:['data-theme']});

  function related(book, part) {
    return [...(part.links || []), ...(part.more || []).map(([time,name])=>[time+' · '+name,source(book,time)])];
  }
  const checkHeaders = part => part.checkHeaders || ['Starting state','Action','Expected result'];
  function addChecks(container,part) {
    const table = document.createElement('table');
    const head = table.createTHead().insertRow();
    for (const label of checkHeaders(part)) {
      const cell = document.createElement('th');
      cell.scope = 'col';
      cell.textContent = label;
      head.append(cell);
    }
    const body = table.createTBody();
    for (const check of part.checks) {
      const row = body.insertRow();
      for (const value of check) row.insertCell().textContent = value;
    }
    container.append(table);
  }
  function addExamples(card,book,part) {
    const group=document.createElement('details');
    group.className='examples';
    const summary=document.createElement('summary');
    summary.textContent=part.examples.length===1 ? 'Example · '+part.examples[0].title :
      'Worked examples and diagrams ('+part.examples.length+')';
    group.append(summary);
    for (const ex of part.examples) {
      const block=$('#example').content.firstElementChild.cloneNode(true);
      block.id=book.id+'/'+ex.id;
      block.querySelector('h4').textContent=ex.title;
      block.querySelector('p').textContent=ex.summary;
      const body=block.querySelector('.teach');
      if (ex.checks) addChecks(body,ex);
      if (ex.why) {
        const p=document.createElement('p');
        p.textContent=ex.why;
        body.append(p);
      }
      const links=block.querySelector('.extra');
      if (ex.time) links.append(outside(ex.time+' ↗',source(book,ex.time)));
      else if (ex.discussion) links.append('From our discussion');
      block.querySelector('button').onclick=()=>enlargeDiagram(book,ex);
      for (const [label,href] of related(book,ex)) links.append(outside(label,href));
      const field=block.querySelector('textarea');
      field.setAttribute('aria-label','My notes on '+ex.title);
      bind(field,keyFor(book,ex));
      field.closest('.personal').hidden=!field.value;
      group.append(block);
    }
    card.querySelector('.personal').before(group);
  }
  function makeChapter(book,part,i,container=chapters) {
    const card = $('#chapter').content.firstElementChild.cloneNode(true);
    const position = current.members ? books.find(b=>b.id===book.id).sections.indexOf(part) : i;
    const number = part.recap ? 'Map' : String(position+1).padStart(2,'0');
    card.id=book.id+'/'+part.id;
    card.querySelector('.reviews').setAttribute('aria-label','Review progress for '+part.title);
    for (const box of card.querySelectorAll('.reviews input')) {
      box.setAttribute('aria-label',box.parentElement.textContent+' · '+part.title);
    }
    card.querySelector('.number').textContent = number;
    card.querySelector('.open-chapter').textContent=part.title;
    const link=card.querySelector('.time');
    if (part.discussion) {
      const label=document.createElement('span');
      label.textContent='Discussion';
      label.className='discussion';
      link.replaceWith(label);
      if (!current.members && !book.sections[i-1]?.discussion) {
        const heading=document.createElement('h3');
        heading.textContent='From our discussion';
        outline.append(heading);
      }
    } else {
      link.textContent = part.time ? part.time+' ↗' : 'Source ↗';
      link.href = part.url || source(book,part.time);
    }
    card.querySelector('.summary').textContent=part.summary;
    card.querySelector('.takeaway').textContent=part.takeaway || part.summary;
    showDiagram(card,book,part);
    card.querySelector('.explanation').textContent=part.teach;
    if (part.checks) addChecks(card.querySelector('.teach'),part);
    if (part.why) {
      const p=document.createElement('p');
      p.textContent=part.why;
      card.querySelector('.teach').append(p);
    }
    for (const [label,href] of related(book,part)) card.querySelector('.extra').append(outside(label,href));
    if (part.revisit) {
      const details=document.createElement('details');
      details.className='examples revisit';
      const heading=document.createElement('summary');
      heading.textContent=part.revisit.title;
      details.append(heading);
      for (const group of part.revisit.groups) {
        const intro=document.createElement('p');
        intro.textContent=group.text;
        const links=document.createElement('div');
        links.className='extra';
        for (const [label,href] of group.links) links.append(outside(label,href));
        details.append(intro,links);
      }
      card.querySelector('.personal').before(details);
    }
    if (part.slideRef) addOriginal(card,part,originals.find(p=>p.book===book && p.id===part.slideRef)?.slide);
    for (const slide of slidesFor(part)) addOriginal(card,part,slide);
    const field=card.querySelector('textarea');
    field.setAttribute('aria-label','My notes on '+part.title);
    bind(field,keyFor(book,part));
    if (part.examples) addExamples(card,book,part);
    container.append(card);
    if (current.members) {
      const mine=document.createElement('span');
      mine.className='my-preview';
      card.querySelector('.takeaway').append(mine);
      previewWriting(field);
      return card;
    }

    const jump=document.createElement('a');
    jump.href=hashFor(book,part);
    const n=document.createElement('span');
    n.textContent=number;
    const title=document.createElement('span');
    title.textContent=part.title;
    const time=document.createElement('span');
    time.textContent=part.time||'';
    jump.append(n,title,time);
    outline.append(jump);
  }
  function addGroup(book,index) {
    const group=document.createElement('section');
    group.className='notebook';
    group.setAttribute('aria-labelledby','name-'+book.id);
    const head=$('#source-heading').content.firstElementChild.cloneNode(true);
    head.id='book-'+book.id;
    head.querySelector('h2').id='name-'+book.id;
    head.querySelector('h2').textContent=book.title;
    head.querySelector('.speaker').textContent=book.author;
    head.querySelector('.one-book').href='#'+book.id;
    const field=head.querySelector('textarea');
    field.setAttribute('aria-label','My notes on '+book.title);
    bind(field,padKey(book.id));
    previewWriting(field);
    group.append(head);
    const entries=book.sections.map((part,i)=>{
      const card=makeChapter(book,part,i,group);
      const text=[part.title,part.takeaway,part.summary,part.teach,part.why,part.time,
        ...(part.examples || []).map(ex=>ex.title+' '+ex.summary),...(part.checks || []).flat(),
        card.querySelector('.extra').textContent].join(' ').toLowerCase();
      return {card,text};
    });
    chapters.append(group);
    const jump=document.createElement('a');
    jump.textContent=book.title;
    $('#jump-books').append(jump);
    const row=document.createElement('a');
    row.href='#'+current.id+'/read/'+book.id;
    for (const text of [String(index+1).padStart(2,'0'),book.title,book.sections.length]) {
      const span=document.createElement('span');
      span.textContent=text;
      row.append(span);
    }
    outline.append(row);
    return {book,group,head,jump,row,entries};
  }
  function filterNotes() {
    if (!current.members) return;
    const words=search.value.trim().toLowerCase().split(/\s+/).filter(Boolean);
    let count=0, total=0;
    for (const {head,group,jump,row,entries,book} of groups) {
      const info=(book.title+' '+book.author+' '+head.querySelector('textarea').value).toLowerCase();
      let hits=0;
      for (const {card,text} of entries) {
        const extra=card.querySelector('.my-preview').textContent.toLowerCase();
        card.hidden=words.some(word=>!info.includes(word) && !text.includes(word) && !extra.includes(word));
        if (!card.hidden) hits++;
      }
      total+=entries.length;
      count+=hits;
      group.hidden=jump.hidden=row.hidden=hits===0;
      head.querySelector('.total').textContent=hits+(hits===1?' note':' notes');
      row.lastElementChild.textContent=hits;
    }
    $('#card-count').textContent=words.length ? count+' of '+total+' notes' : total+' notes';
    $('#no-results').hidden=count!==0;
  }
  search.oninput=filterNotes;
  $('#no-results button').onclick=()=>{search.value=''; filterNotes(); search.focus();};

  function openBook(book) {
    if (slides.open) slides.close();
    if (zoom.open) zoom.close();
    previews.disconnect();
    current=book;
    const combined=!!book.members;
    main.classList.toggle('collection',combined);
    originals=(book.members || [book]).flatMap(owner=>owner.sections.flatMap(part=>
      slidesFor(part).map(slide=>({book:owner,id:part.id,slide}))));
    // Old bookmarks and reference links still open their original notebook.
    picker.hidden=!combined && !readingList.includes(book.id);
    $('#all-notes').hidden=!picker.hidden;
    $('.scope-label').hidden=picker.hidden;
    picker.value=combined?'all':book.id;
    stage.value=combined?book.id:'all';
    search.placeholder=book.members && book!==allNotes ? 'Search this stage' : 'Search all notes';
    document.title=book.title+' · Notes';
    $('#author').textContent=book.author || '';
    $('#title').textContent=book.title;
    $('#contents').textContent=combined?'Notebooks':'In this lesson';
    $('#intro').textContent=book.intro || '';
    const sourceId = book.id==='pstack' ? 'poteto' : book.id;
    $('#reading').href='engineering.html'+(readingList.includes(sourceId) ? '#'+sourceId : '');
    $('#sources').replaceChildren();
    if (!combined) $('#sources').append(outside(book.video?'Watch video ↗':'Read source ↗', source(book)));
    if (originals.length) $('#sources').append(slideButton(originals.length===1 ? 'Original slide' : 'Original slides ('+originals.length+')',0));
    for (const [label,href] of book.refs || []) {
      if (href!==source(book)) $('#sources').append(outside(label+' ↗',href));
    }
    if (book.id==='poteto') {
      const link=document.createElement('a');
      link.href='#pstack';
      link.textContent='pstack source notes →';
      $('#sources').append(link);
    }
    const shortcuts=$('#shortcuts');
    shortcuts.replaceChildren();
    shortcuts.hidden=!book.shortcuts?.length;
    for (const [id,label] of book.shortcuts || []) {
      const jump=document.createElement('a');
      jump.href='#'+book.id+'/'+id;
      jump.textContent=label;
      shortcuts.append(jump);
    }
    outline.replaceChildren();
    chapters.replaceChildren();
    $('#jump-books').replaceChildren();
    $('#no-results').hidden=true;
    groups=[];
    if (combined) {
      // Each source has its own pad in the combined reader.
      pad.value='';
      delete pad.dataset.key;
      pad.oninput=null;
      groups=book.members.map(addGroup);
    } else {
      $('#card-count').textContent=book.sections.length+' cards';
      book.sections.forEach((part,i)=>makeChapter(book,part,i));
      bind(pad,padKey(book.id));
    }
    showReviews();
    status.textContent=storageAvailable?'Autosaves in this browser':'Unsaved · Download a copy';
    $('.mobile-jump').href='#'+book.id+'/contents';
  }
  // Individual chapters keep their URLs. ALL links carry both the source
  // and the chapter ID, so Back can select the same entry in either overview.
  const inCards = () => main.classList.contains('cards');
  const size = $('#card-size');
  const sizeKey = prefix+'card-width';
  size.value=read(sizeKey) || size.defaultValue;
  function sizeCards() {
    chapters.style.setProperty('--card-width',size.value+'px');
  }
  sizeCards();
  size.oninput=sizeCards;
  size.onchange=()=>{
    try { localStorage.setItem(sizeKey,size.value); } catch { /* Keep the size for this page. */ }
  };
  const inIndex=()=>main.classList.contains('index-mode');
  const overviewHash = (card,mode=inIndex()?'index':'cards') =>
    '#'+current.id+'/'+mode+(card ? '/'+(current.members ? card.id : card.id.split('/')[1]) : '');
  const visibleChapters = () => [...chapters.querySelectorAll('.chapter:not([hidden])')];
  function activeChapter() {
    const line = Math.max($('.picker').getBoundingClientRect().bottom + 12,innerHeight*.35);
    const entries=visibleChapters();
    return entries.filter(el=>el.getBoundingClientRect().top<line).pop() || entries[0];
  }
  cards.onclick = () => {
    if (!inCards() || inIndex()) {
      const target=inIndex()?chapters.querySelector('[data-selected]:not([hidden])'):window.scrollY?activeChapter():null;
      location.hash=overviewHash(target,'cards');
    }
  };
  indexView.onclick=()=>{
    if (!inIndex()) location.hash=overviewHash(window.scrollY ? activeChapter() : null,'index');
  };
  reader.onclick = () => {
    if (!inCards()) return;
    const selected = chapters.querySelector('[data-selected]');
    const visible = card => card.getBoundingClientRect().bottom>$('.picker').getBoundingClientRect().bottom &&
      card.getBoundingClientRect().top<innerHeight;
    const target = selected && !selected.hidden && visible(selected) ? selected : visibleChapters().find(visible);
    const anchor = target && (selected || window.scrollY) ? target.id : '';
    location.hash = current.members ? current.id+'/read'+(anchor?'/'+anchor:'') : anchor || current.id;
  };
  chapters.addEventListener('click',e=>{
    const link = e.target.closest('.open-chapter');
    if (inCards() && link && !e.ctrlKey && !e.metaKey && !e.shiftKey && !e.altKey) {
      history.replaceState({query:current.members?search.value:''},'',overviewHash(link.closest('.chapter')));
    }
  });
  function navigate() {
    const key=location.hash.slice(1);
    if (key==='watch') { location.replace('engineering.html#watch'); return; }
    const [id,part,focus,section]=(key==='readability'?'pstack/readability':key).split('/');
    sharedReviews.href='http://127.0.0.1:4327/app/notes.html'+location.hash;
    const book=books.find(b=>b.id===id) || stages.find(b=>b.id===id) || allNotes;
    const index=!!book.members && part==='index';
    const grid=index || part==='cards' || (!!book.members && !part);
    if (book.members && book!==current) search.value=history.state?.query || '';
    if (book!==current) openBook(book);
    main.classList.toggle('cards',grid);
    main.classList.toggle('index-mode',index);
    reader.setAttribute('aria-pressed',String(!grid));
    cards.setAttribute('aria-pressed',String(grid && !index));
    indexView.setAttribute('aria-pressed',String(index));
    $('.back').href=grid ? overviewHash() : '#'+book.id+(book.members?'/read':'');
    let destination;
    if (book.members) {
      for (const {jump,book:owner} of groups) jump.href='#'+book.id+(grid?'/cards/':'/read/')+owner.id;
      filterNotes();
      if (focus) destination=document.getElementById(section ? focus+'/'+section : 'book-'+focus);
      if (destination?.closest('[hidden]')) { search.value=''; filterNotes(); }
    } else {
      destination=document.getElementById(book.id+'/'+(grid ? focus : part));
    }
    if (part==='contents') destination=$('#contents');
    if (destination?.classList.contains('example')) {
      if (grid) destination=destination.closest('.chapter');
      else destination.closest('details').open=true;
    }
    for (const card of chapters.querySelectorAll('.chapter')) {
      const link=card.querySelector('.open-chapter');
      if (grid) link.href='#'+card.id;
      else link.removeAttribute('href');
      card.toggleAttribute('data-selected',grid && card===destination);
    }
    if (destination) destination.scrollIntoView({block:grid && destination.matches('.chapter')?'center':'start'});
    else window.scrollTo(0,0);
    highlight();
  }
  function highlight() {
    if (inCards()) return;
    const active=activeChapter();
    const hash=active && (current.members ? '#'+current.id+'/read/'+active.id.split('/')[0] : '#'+active.id);
    for (const link of outline.children) {
      if (link.hash!==hash) {
        link.removeAttribute('aria-current');
        continue;
      }
      if (link.hasAttribute('aria-current')) continue;
      link.setAttribute('aria-current','location');
      // Follow the active chapter only within the outline. Scrolling the page
      // here would interrupt reading and deep links.
      if (outline.scrollHeight>outline.clientHeight) {
        const box=outline.getBoundingClientRect(), row=link.getBoundingClientRect();
        if (row.top<box.top) outline.scrollTop+=row.top-box.top;
        if (row.bottom>box.bottom) outline.scrollTop+=row.bottom-box.bottom;
      }
    }
  }
  for (const book of featured) picker.append(new Option(book.title,book.id));
  picker.onchange=()=>{
    location.hash=picker.value==='all' ? 'all' : picker.value+(inCards()?'/cards':'');
  };
  window.addEventListener('hashchange',navigate);
  window.addEventListener('scroll',highlight,{passive:true});
  navigate();

  $('#download').onclick = () => {
    const lines=[];
    for (const book of books) {
      lines.push(book.title, book.author, source(book),book.intro);
      for (const [label,href] of book.refs || []) lines.push(label+' · '+href);
      lines.push('','My notes',read(padKey(book.id)));
      for (const part of book.sections.flatMap(p=>[p,...(p.examples || [])])) {
        lines.push('',part.title,part.discussion ? 'From our discussion' : part.url || source(book,part.time),part.summary,
          ...slidesFor(part).map(slide=>'Original slide · '+new URL(slide.src,location.href).href),
          'Board · '+boardUrl(book,part),...(part.credit ? [part.credit] : []),
          ...(part.teach ? ['Teach me',part.teach] : []));
        if (part.checks) lines.push(checkHeaders(part).join(' | '),...part.checks.map(row=>row.join(' | ')));
        if (part.why) lines.push(part.why);
        for (const [label,href] of related(book,part)) lines.push(label+' · '+new URL(href,location.href).href);
        if (part.revisit) {
          lines.push('',part.revisit.title);
          for (const group of part.revisit.groups) {
            lines.push('',group.text);
            for (const [label,href] of group.links) lines.push(label+' · '+new URL(href,location.href).href);
          }
        }
        const mine=read(keyFor(book,part));
        if (mine) lines.push('My notes',mine);
      }
      lines.push('','----------------------','');
    }
    const file=new Blob([lines.join('\n')],{type:'text/plain;charset=utf-8'});
    const link=document.createElement('a');
    link.href=URL.createObjectURL(file);
    link.download='engineering-notes.txt';
    link.click();
    setTimeout(()=>URL.revokeObjectURL(link.href),1000);
  };
})();
