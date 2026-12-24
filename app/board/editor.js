// The function is also embedded in portable copies. Keep its dependencies inside.
window.startFlowBoard = async function startFlowBoard(config) {
  'use strict';

  const byId = id => document.getElementById(id);
  const canvas = byId('canvas');
  const preview = document.documentElement.hasAttribute('data-preview');
  const requestedSheet = location.hash.slice(1);
  const corners = {'top-left':[-1,-1], 'top-right':[1,-1], 'bottom-left':[-1,1], 'bottom-right':[1,1]};
  const multiSelect = e => e.shiftKey || e.ctrlKey || e.metaKey;
  const selectionControl = el => el.querySelector('.note-grip,.group-title') || el;
  const transferType = 'application/x-board-shape';
  const path = location.protocol === 'file:' && /^\/[a-z]:/i.test(location.pathname) ? location.pathname.toLowerCase() : location.pathname;
  const storageKey = 'orchestra:board:' + path + ':' + config.id;
  const say = text => { byId('status').textContent = text; };
  const uid = () => 'n-' + Date.now().toString(36) + '-' + Math.random().toString(36).slice(2);
  const sheets = window.flowSheets(config);
  const {width, height, noteHeight, papers, isSticky, isGroup, isImage, isFlowShape,
    groupWidth, groupHeight, defaultStage, itemWidth, itemHeight, minWidth, minHeight,
    sticky, shapes, hasShape, sides, minFont, maxFont, readGraph} = sheets;
  let book = sheets.read(config);
  let graph = sheets.current(book).graph;
  const locked = () => preview || sheets.current(book).protected;
  const cameras = new Map();
  const trail = [];
  const sheetById = id => book.sheets.find(s => s.id === id);
  let refreshTabs = () => {};
  let selection = null, connecting = false, from = null, fromSide = null, drag = null;
  let panMode = false, spaceHeld = false;
  let editing = null, placement = null;
  let view = {x: 0, y: 0, z: 1};
  const history = [];
  const node = id => graph.nodes.find(n => n.id === id);
  byId('boardTitle').textContent = config.title;
  document.querySelectorAll('[data-theme-choice]').forEach(button => {
    button.onclick = () => setTheme(button.dataset.themeChoice);
  });
  function setTheme(theme) {
    document.documentElement.dataset.theme = theme;
    for (const b of document.querySelectorAll('[data-theme-choice]')) b.setAttribute('aria-pressed',String(b.dataset.themeChoice===theme));
  }
  document.title = config.title + ' · Design board';

  // Capture the clean shell before creating the palette, handlers or graph.
  const shell = document.documentElement.cloneNode(true);
  shell.querySelectorAll('script, link[rel="stylesheet"]').forEach(el => el.remove());
  shell.querySelectorAll('[data-local]').forEach(el => el.remove());
  // Keep screenshots out of the small Web Storage quota. Each transaction
  // commits a complete workbook. Check the revision before replacing a draft
  // so an older tab cannot silently overwrite work in a newer one.
  const saveState = byId('saveState');
  function state(text, warning = false) {
    saveState.textContent = text;
    saveState.classList.toggle('warning', warning);
  }
  const mainBoard = config.id === 'orchestra';
  const endpoint = mainBoard && document.querySelector('meta[name="board-api"]')?.content;
  const repo = endpoint && window.repoBoard(endpoint, {decode:sheets.read, state, preview});
  if (mainBoard && location.protocol === 'file:' && byId('openShared')) byId('openShared').hidden = false;
  let db, revision, blocked = false, saving = false, pending = false;
  const imagesKey = [storageKey, 'images'];
  let storedImages = [];
  function pictures(workbook) {
    return workbook.sheets.flatMap(sheet=>sheet.graph.nodes.filter(isImage));
  }
  function readDraft() {
    if (!db) return JSON.parse(localStorage.getItem(storageKey));
    return new Promise((resolve,reject)=>{
      const tx = db.transaction('books');
      const store = tx.objectStore('books');
      const draft = store.get(storageKey), images = store.get(imagesKey);
      tx.onabort = ()=>reject(tx.error);
      tx.oncomplete = ()=>{
        storedImages = images.result || [];
        resolve(draft.result);
      };
    });
  }
  function openDatabase() {
    return new Promise((resolve,reject)=>{
      const request = indexedDB.open('orchestra-boards',1);
      request.onupgradeneeded = ()=>request.result.createObjectStore('books');
      request.onerror = ()=>reject(request.error);
      request.onsuccess = ()=>resolve(request.result);
    });
  }
  function readSavedBook(saved) {
    for (const n of pictures(saved.book)) {
      if (Number.isInteger(n.src)) n.src = storedImages[n.src];
    }
    const draft = sheets.read(saved.book);
    // A lesson preview and its editor must see the same new chapters. Only
    // offer each new sheet once, leaving edits, order and deletions intact.
    if (config.lessonAdditions?.length) {
      const existing = new Set(draft.sheets.map(s=>s.id));
      const pending = config.lessonAdditions.filter(id=>!saved.lessonAdditions?.includes(id) && !existing.has(id));
      if (pending.length && config.sheets.some(s=>existing.has(s.id))) {
        const original = sheets.read(config).sheets;
        for (let i=original.length-1;i>=0;i--) {
          const s = original[i];
          if (!pending.includes(s.id)) continue;
          const base = s.name;
          let suffix=2;
          while (draft.sheets.some(old=>old.name.toLowerCase()===s.name.toLowerCase()))
            s.name=base.slice(0,54)+' ('+(suffix++)+')';
          const next = draft.sheets.findIndex(old=>old.id===original[i+1]?.id);
          draft.sheets.splice(next<0 ? draft.sheets.length : next,0,s);
        }
      }
    }
    return draft;
  }
  async function openLocalBoard() {
    try { db = await openDatabase(); } catch { /* Some file viewers only allow localStorage. */ }
    const saved = await readDraft();
    if (saved) {
      const initial = book;
      book = readSavedBook(saved);
      // Upgrade earlier starter workbooks once. Never replace saved diagrams
      // or reinsert sheets the user deletes after the upgrade.
      if (config.additions && !saved.hasPatternSheets && book.sheets.some(s=>s.id==='choose')) {
        for (const s of initial.sheets) {
          if (!config.additions.includes(s.id) || book.sheets.some(old=>old.id===s.id)) continue;
          const base = s.name;
          let suffix=2;
          while (book.sheets.some(old=>old.name.toLowerCase()===s.name.toLowerCase()))
            s.name=base+' ('+(suffix++)+')';
          book.sheets.push(s);
        }
        const savedChart=book.sheets.find(s=>s.id==='choose');
        if (!savedChart.protected) for (const n of savedChart.graph.nodes) {
          const source=initial.sheets.find(s=>s.id==='choose').graph.nodes.find(t=>t.id===n.id && t.title===n.title);
          if (!n.sheetId && config.additions.includes(source?.sheetId)) n.sheetId=source.sheetId;
        }
        sheets.resolveLinks(book.sheets);
      }
      graph = sheets.current(book).graph;
      revision = saved.revision;
    }
    state(saved ? 'Saved locally' : 'Autosave on');
  }
  document.body.inert = true;
  if (repo) {
    document.body.dataset.repo = '';
    byId('import').textContent = 'Import sheets';
    byId('import').title = 'Add the sheets from an HTML or JSON copy to the shared board';
    book = await repo.open();
    graph = sheets.current(book).graph;
  } else {
    try { await openLocalBoard(); }
    catch {
      blocked = true;
      state('Autosave off · Save a copy', true);
    }
  }
  document.body.inert = preview;

  // Image strings are immutable. Share them between undo entries instead
  // of serializing megabytes of encoded pixels for each keystroke or move.
  function snapshot() {
    return {...book, sheets:book.sheets.map(s=>({...s,graph:{
      nodes:s.graph.nodes.map(n=>({...n})),links:structuredClone(s.graph.links)
    }}))};
  }
  function remember(previous = snapshot()) {
    history.push(previous);
    if (history.length > 60) history.shift();
  }
  function persist() {
    if (preview) return;
    controls();
    say('');
    if (repo) return repo.queue(snapshot());
    if (blocked) return;
    if (saving) { pending = true; return; }
    const next = {revision:uid(),book:snapshot(),hasPatternSheets:!!config.additions,
                  lessonAdditions:config.lessonAdditions};
    // Keep image bytes in a separate record. Moving a card or typing in
    // a sticky then writes only the layout, even on a photo-heavy board.
    const images = [];
    if (db) for (const n of pictures(next.book)) {
      let index = images.indexOf(n.src);
      if (index === -1) index = images.push(n.src)-1;
      n.src = index;
    }
    const conflict = () => {
      blocked = true;
      saving = pending = false;
      state('Another tab saved · Save a copy', true);
    };
    const failed = () => {
      saving = pending = false;
      state('Unsaved · Save a copy', true);
    };
    const saved = () => {
      if (blocked) return;
      revision = next.revision;
      storedImages = images;
      saving = false;
      if (pending) { pending = false; persist(); }
      else state('Saved locally');
    };
    try {
      if (!db) {
        if (JSON.parse(localStorage.getItem(storageKey))?.revision !== revision) return conflict();
        localStorage.setItem(storageKey,JSON.stringify(next));
        saved();
        return;
      }
      saving = true;
      state('Saving…');
      const tx = db.transaction('books','readwrite');
      tx.oncomplete = saved;
      tx.onabort = failed;
      const store = tx.objectStore('books');
      const read = store.get(storageKey);
      read.onsuccess = ()=>{
        if (read.result?.revision !== revision) return conflict();
        if (images.length !== storedImages.length || images.some((src,i)=>src!==storedImages[i])) {
          store.put(images,imagesKey);
        }
        store.put(next,storageKey);
      };
    } catch { failed(); }
  }
  window.addEventListener('beforeunload', e=>{
    if (!repo && (pending || saving || (saveState.classList.contains('warning') && history.length))) {
      e.preventDefault();
      e.returnValue = true;
    }
  });

  const noIds = new Set();
  const selectedIds = () => selection?.type === 'nodes' ? selection.ids : noIds;
  const selectedShapes = () => Array.from(selectedIds(),node).filter(isFlowShape);
  const included = ([a,b]) => selectedIds().has(a) && selectedIds().has(b);

  const stageMenu=byId('stageMenu');
  let stageLauncher=null;
  function closeStageMenu(restoreFocus=false) {
    const launcher=stageLauncher;
    stageMenu.hidden=true;
    stageLauncher=null;
    if (restoreFocus) launcher?.focus({preventScroll:true});
  }
  function openStageMenu(x,y,launcher,useLauncher=false) {
    const targets=selectedShapes();
    if (!targets.length || locked()) return;
    stageLauncher=launcher;
    if (useLauncher) {
      const rect=launcher.getBoundingClientRect();
      x=rect.left;
      y=rect.bottom;
    }
    for (const button of stageMenu.querySelectorAll('button')) {
      const current=targets.every(n=>n.cat===button.value);
      button.setAttribute('aria-checked',String(current));
      button.lastElementChild.textContent=current ? '✓' : '';
    }
    stageMenu.hidden=false;
    const {width:w,height:h}=stageMenu.getBoundingClientRect();
    stageMenu.style.left=Math.max(4,Math.min(x,innerWidth-w-4))+'px';
    stageMenu.style.top=Math.max(4,Math.min(y,innerHeight-h-4))+'px';
    (stageMenu.querySelector('[aria-checked="true"]') || stageMenu.querySelector('button')).focus({preventScroll:true});
  }
  for (const option of byId('category').options) {
    const button=document.createElement('button'), mark=document.createElement('span');
    button.value=option.value;
    button.textContent=option.textContent;
    button.tabIndex=-1;
    button.setAttribute('role','menuitemradio');
    mark.setAttribute('aria-hidden','true');
    button.append(mark);
    button.onclick=()=>{
      const targets=selectedShapes().filter(n=>n.cat!==button.value);
      if (!targets.length || locked()) return closeStageMenu(true);
      remember();
      for (const n of targets) n.cat=button.value;
      draw();
      canvas.focus({preventScroll:true});
      persist();
    };
    stageMenu.append(button);
  }
  stageMenu.onkeydown=e=>{
    e.stopPropagation();
    const choices=Array.from(stageMenu.querySelectorAll('button'));
    const current=choices.indexOf(document.activeElement);
    if (e.key==='Escape' || e.key==='Tab') {
      if (e.key==='Escape') e.preventDefault();
      closeStageMenu(true);
      return;
    }
    const next={ArrowUp:(current+choices.length-1)%choices.length,
      ArrowDown:(current+1)%choices.length, Home:0, End:choices.length-1}[e.key];
    if (next!=null) {
      e.preventDefault();
      choices[next].focus({preventScroll:true});
    }
  };
  for (const event of ['pointerdown','focusin']) document.addEventListener(event,e=>{
    if (!stageMenu.hidden && !stageMenu.contains(e.target) && e.target!==stageLauncher) closeStageMenu();
  },true);
  window.addEventListener('resize',()=>closeStageMenu());

  const fontSize = byId('fontSize');
  for (let size=minFont; size<=maxFont; size++) fontSize.add(new Option(size+' px',String(size)));
  const groupColor = byId('groupColor');
  for (const paper of papers) groupColor.add(new Option(paper,paper));

  // A missing size follows the original style. For titles, use the largest
  // size that fits the area between the stage badge and the sheet button.
  function renderFont(card,n) {
    if (isImage(n)) return;
    if (isSticky(n)) {
      card.querySelector('textarea').style.fontSize = n.fontSize ? n.fontSize+'px' : '';
      return;
    }
    const title=card.querySelector('b'), linked=card.classList.contains('has-sheet');
    if (isGroup(n)) {
      title.style.fontSize=n.fontSize ? n.fontSize+'px' : '';
      return;
    }
    const room = {
      process:92, terminal:68, decision:42, io:84, store:64, document:70
    }[n.shape];
    const available = linked ? Math.min(room,n.shape==='document' ? 38 : 52) : room;
    title.style.webkitLineClamp='';
    title.style.fontSize=n.fontSize ? n.fontSize+'px' : '';
    let size=parseFloat(getComputedStyle(title).fontSize);
    while (!n.fontSize && size>minFont && title.scrollHeight>available) {
      title.style.fontSize=(--size)+'px';
    }
    title.style.webkitLineClamp=String(Math.max(1,Math.floor(available/(size*1.15))));
  }

  function fontTargets() {
    if (selection?.type==='edge') {
      const pair=graph.links[selection.i];
      return pair?.[2] ? [pair] : [];
    }
    return graph.nodes.filter(n=>!isImage(n) && selectedIds().has(n.id));
  }
  const storedSize = item => Array.isArray(item) ? item[3]?.fontSize : item.fontSize;
  function fontControls() {
    const targets=fontTargets();
    const sizes=new Set(targets.map(storedSize));
    const value=sizes.size>1 ? 'mixed' : sizes.values().next().value || 'auto';
    fontSize.value=String(value);
    fontSize.disabled=locked() || !targets.length;
    byId('fontSmaller').disabled=fontSize.disabled || value===minFont;
    byId('fontLarger').disabled=fontSize.disabled || value===maxFont;
  }

  function changeFont(value,step=0) {
    if (locked() || drag) return;
    const targets=fontTargets();
    const cards=new Map(Array.from(byId('cards').children,card=>[card.dataset.id,card]));
    const changes=targets.map(item=>{
      let next=value;
      if (step) {
        const card=cards.get(item.id);
        const current=card ? parseFloat(getComputedStyle(card.querySelector('b,textarea')).fontSize) : item[3]?.fontSize || 15;
        next=Math.max(minFont,Math.min(maxFont,current+step));
      }
      return {item,next};
    }).filter(({item,next})=>storedSize(item)!==next);
    if (!changes.length) return;
    remember();
    for (const {item,next} of changes) {
      const style=Array.isArray(item) ? (item[3] ??= {}) : item;
      if (next) style.fontSize=next;
      else delete style.fontSize;
      if (Array.isArray(item)) drawArrows();
      else renderFont(cards.get(item.id),item);
    }
    persist();
    if (targets.length===1 && isSticky(targets[0])) {
      cards.get(targets[0].id).querySelector('textarea').focus({preventScroll:true});
    }
  }
  fontSize.onchange=()=>changeFont(fontSize.value==='auto' ? undefined : Number(fontSize.value));
  fontSize.onkeydown=e=>{ if (!e.ctrlKey && !e.metaKey) e.stopPropagation(); };
  byId('fontSmaller').onclick=()=>changeFont(undefined,-1);
  byId('fontLarger').onclick=()=>changeFont(undefined,1);

  function controls() {
    fontControls();
    byId('connect').setAttribute('aria-pressed', String(connecting));
    byId('pan').setAttribute('aria-pressed', String(panMode));
    canvas.classList.toggle('pan-ready', panMode || spaceHeld);
    const ids = selectedIds();
    const readOnly = locked();
    byId('add').disabled = byId('connect').disabled = byId('stickyAdd').disabled = readOnly;
    byId('groupAdd').disabled = byId('imageAdd').disabled = readOnly;
    for (const b of byId('palette').querySelectorAll('button')) b.disabled = readOnly;
    const bulkStage = ids.size > 1 && selectedShapes().length > 0;
    byId('edit').disabled = readOnly || !selection || (ids.size > 1 && !bulkStage);
    const edge = selection?.type === 'edge' && !readOnly;
    byId('edit').textContent = edge ? 'Edit label' : bulkStage ? 'Stage' : 'Edit';
    if (bulkStage) byId('edit').setAttribute('aria-haspopup','menu');
    else byId('edit').removeAttribute('aria-haspopup');
    byId('edit').toggleAttribute('data-action', edge);
    byId('addBend').hidden = !edge;
    byId('resetBends').hidden = !edge || !graph.links[selection.i]?.[3]?.points?.length;
    byId('boardTitle').textContent = sheets.current(book).name;
    const parent = sheetById(trail.at(-1));
    byId('sheetBack').parentElement.hidden = !parent;
    byId('sheetBack').textContent = parent ? '← ' + parent.name : '';
    byId('childName').textContent = parent ? sheets.current(book).name : '';
    byId('remove').disabled = readOnly || !selection;
    byId('undo').disabled = !history.length;
    const notes = graph.nodes.filter(isSticky).length;
    const groups = graph.nodes.filter(isGroup).length;
    const images = graph.nodes.filter(isImage).length;
    const count = (n, label) => n+' '+label+(n===1 ? '' : 's');
    byId('count').textContent = count(graph.nodes.length-notes-groups-images,'shape')+' · '+count(graph.links.length,'arrow')+
      (notes ? ' · '+count(notes,'note') : '')+(groups ? ' · '+count(groups,'group') : '')+(images ? ' · '+count(images,'image') : '');
  }

  function setMode(active) {
    connecting = active;
    if (active) panMode = false;
    from = fromSide = null;
    clearPreview();
    controls();
  }

  function applyView() {
    closeStageMenu();
    byId('world').style.transform = 'translate(' + view.x + 'px,' + view.y + 'px) scale(' + view.z + ')';
    byId('world').style.setProperty('--port-hit',Math.min(44,24/view.z)+'px');
    byId('world').style.setProperty('--port-ring',Math.min(3,2/view.z)+'px');
    byId('zoom').textContent = Math.round(view.z * 100) + '%';
    canvas.style.backgroundPosition = view.x + 'px ' + view.y + 'px';
    positionHandles();
  }

  function fit() {
    const w = canvas.clientWidth, h = canvas.clientHeight;
    if (!w || !h) return;
    if (!graph.nodes.length) {
      view = {x: 20, y: 30, z: 1};
    } else {
      const xs = graph.nodes.map(n => n.x), ys = graph.nodes.map(n => n.y);
      let left = Math.min(...xs), top = Math.min(...ys);
      let right = Math.max(...graph.nodes.map(n=>n.x+itemWidth(n))), bottom = Math.max(...graph.nodes.map(n=>n.y+itemHeight(n)));
      for (const el of byId('edges').querySelectorAll('.line,.edge-label')) {
        const box = el.getBBox();
        const transform = el.transform.baseVal.consolidate()?.matrix;
        const x = box.x+(transform?.e || 0), y = box.y+(transform?.f || 0);
        left = Math.min(left, x); right = Math.max(right, x+box.width);
        top = Math.min(top, y); bottom = Math.max(bottom, y+box.height);
      }
      const bw = right - left, bh = bottom - top;
      const pad = preview ? 12 : 18;
      const z = Math.max(.02, Math.min(1.4, (w - 2*pad) / bw, (h - (preview ? 24 : 44)) / bh));
      view = {z, x: Math.max(pad, (w - bw * z) / 2) - left * z,
                 y: Math.max(pad, (h - bh * z) / 2) - top * z};
    }
    applyView();
  }

  function zoom(factor, x = canvas.clientWidth / 2, y = canvas.clientHeight / 2) {
    const z = Math.max(.02, Math.min(2.8, view.z * factor)), ratio = z / view.z;
    view = {x: x - (x - view.x) * ratio, y: y - (y - view.y) * ratio, z};
    applyView();
  }

  function svg(tag, attrs) {
    const el = document.createElementNS('http://www.w3.org/2000/svg', tag);
    for (const [key, val] of Object.entries(attrs)) el.setAttribute(key, val);
    return el;
  }

  function glyph(type, mini = false) {
    const el = svg('svg', {viewBox: '0 0 238 128', 'aria-hidden': true, class: mini ? 'mini' : 'symbol'});
    const attrs = mini ? {fill: 'none', stroke: 'currentColor', 'stroke-width': 1.3,
                          'vector-effect': 'non-scaling-stroke'} : {};
    el.append(svg('path', {d: shapes[type][1], ...attrs}));
    return el;
  }

  // Ports sit on the visible outlines, including the slant of I/O symbols
  // and the wave at the bottom of a document.
  function port(n, sx, sy) {
    const cx = n.x + width / 2, cy = n.y + height / 2;
    if (sx) return [cx + sx * (n.shape === 'io' ? 103 : 117), cy];
    const offset = n.shape === 'document' && sy > 0 ? 49 : n.shape === 'store' ? 62.25 : 62;
    return [cx, cy + sy * offset];
  }

  function curve(a, b, pins = {}) {
    const center = n => n.point || [n.x + width / 2, n.y + height / 2];
    const ca = center(a), cb = center(b);
    function direction([x,y], [u,v]) {
      return Math.abs(u-x) / width > Math.abs(v-y) / height ? [Math.sign(u-x),0] : [0,Math.sign(v-y) || 1];
    }
    const [ax,ay] = sides[pins.from] || direction(ca,pins.points?.[0] || cb);
    const [bx,by] = sides[pins.to] || direction(cb,pins.points?.at(-1) || ca);
    let [x,y] = a.point || port(a,ax,ay), [u,v] = b.point || port(b,bx,by);
    if (!a.point) { x += ax * 2; y += ay * 2; }
    if (!b.point) { u += bx * 2; v += by * 2; }
    if (pins.points?.length) return 'M '+[ [x,y], ...pins.points, [u,v] ].map(p=>p.join(' ')).join(' L ');
    const bend = Math.max(22, Math.min(240, Math.hypot(x-u,y-v)*.43));
    return ['M', x, y, 'C', x + ax*bend, y + ay*bend, u + bx*bend, v + by*bend, u, v].join(' ');
  }

  function canConnect(i, a, b) {
    const current = graph.links[i];
    if (current?.[0]===a && current[1]===b) return true;
    return a !== b && !graph.links.some(([x,y]) => x === a && y === b);
  }

  // Bend coordinates live in the diagram. Label offsets follow the path midpoint.
  function worldPoint(e) {
    const rect = canvas.getBoundingClientRect();
    return [(e.clientX-rect.left-view.x)/view.z, (e.clientY-rect.top-view.y)/view.z];
  }

  function segments(i) {
    const path = byId('edges').querySelectorAll('.line')[i];
    const point = distance => { const p = path.getPointAtLength(distance); return [p.x,p.y]; };
    const [from,to,,pins] = graph.links[i];
    const vertices = [point(0), ...(pins?.points || []), point(path.getTotalLength())];
    return vertices.slice(1).map(([u,v],index)=>{
      const [x,y] = vertices[index], dx = u-x, dy = v-y;
      const length = Math.hypot(dx,dy);
      const distance = ([px,py])=>{
        const t = Math.max(0,Math.min(1,((px-x)*dx+(py-y)*dy)/(length*length || 1)));
        return Math.hypot(px-x-t*dx,py-y-t*dy);
      };
      let pivot = [(x+u)/2,(y+v)/2];
      if (vertices.length === 2) {
        // Ports on adjacent sides have one natural square corner. Only use
        // it when both segments would run outward from their shapes.
        const a = node(from), b = node(to);
        const ax = x-a.x-width/2, ay = y-a.y-height/2, bx = u-b.x-width/2, by = v-b.y-height/2;
        if (ax*dx>0 && by*dy<0) pivot = [u,y];
        if (ay*dy>0 && bx*dx<0) pivot = [x,v];
      }
      return {index, length, distance, pivot};
    });
  }

  function setRoute(i, pins) {
    remember();
    if (!pins.points?.length) delete pins.points;
    const pair = graph.links[i];
    pair[2] ??= '';
    pair[3] = pins;
    if (!Object.keys(pins).length) pair.pop();
    drawArrows();
    persist();
  }

  function removeBend(i,k) {
    const pins = graph.links[i][3];
    setRoute(i, {...pins,points:pins.points.filter((_,j)=>j!==k)});
  }
  byId('addBend').onclick = () => {
    const i = selection.i, pins = graph.links[i][3], points = [...(pins?.points || [])];
    const segment = segments(i).sort((a,b)=>b.length-a.length)[0];
    points.splice(segment.index,0,segment.pivot);
    setRoute(i, {...pins,points});
    byId('bends').children[segment.index].focus({preventScroll:true});
  };
  byId('resetBends').onclick = () => {
    const i = selection.i;
    setRoute(i, {...graph.links[i][3],points:[]});
  };

  function startRoute(e, i, kind, index) {
    e.stopPropagation();
    e.preventDefault();
    const pins = graph.links[i][3], points = [...(pins?.points || [])];
    const start = worldPoint(e);
    if (kind === 'bend' && index == null) {
      index = segments(i).sort((a,b)=>a.distance(start)-b.distance(start))[0].index;
      points.splice(index,0,start);
    }
    const origin = kind === 'bend' ? points[index] : pins?.offset || [0,0];
    drag = {kind,i,index,origin,p:e.pointerId,startX:e.clientX,startY:e.clientY,preview:{...pins,points}};
    canvas.setPointerCapture(e.pointerId);
  }

  const labelGrip = byId('labelResize');
  function resetLabelWidth() {
    const i=selection.i, pins={...graph.links[i][3]};
    if (!pins.labelWidth) return;
    delete pins.labelWidth;
    setRoute(i,pins);
  }
  labelGrip.onpointerdown=e=>{
    if (drag || e.button!==0 || locked()) return;
    e.stopPropagation();
    e.preventDefault();
    const i=selection.i;
    if (doublePress(e,i,'label-width')) return resetLabelWidth();
    labelGrip.focus({preventScroll:true});
    startRoute(e,i,'label-width');
    drag.width=byId('edges').querySelector('.label-active rect').getBBox().width;
    drag.size=drag.preview.fontSize || 15;
    drag.scale=e.shiftKey;
  };
  labelGrip.onclick=e=>{ if (e.detail===0) resetLabelWidth(); };

  function moveRoute(dx,dy) {
    const {origin,kind,index,preview,i} = drag;
    if (kind==='label-width') {
      // Anchor the left edge. Lines grow upward so they stay clear of the arrow.
      const w=Math.max(32,drag.width+dx/view.z);
      preview.labelWidth=w;
      preview.offset=[origin[0]+(w-drag.width)/2,origin[1]];
      if (drag.scale) preview.fontSize=Math.min(maxFont,Math.max(minFont,Math.round(drag.size*w/drag.width)));
      canvas.classList.add('sizing-label');
      drawArrows();
      return;
    }
    const point = [origin[0]+dx/view.z,origin[1]+dy/view.z];
    if (kind === 'label') preview.offset = point;
    else {
      const [from,to] = graph.links[i], a = node(from), b = node(to);
      const neighbors = [preview.points[index-1] || [a.x+width/2,a.y+height/2],
                         preview.points[index+1] || [b.x+width/2,b.y+height/2]];
      for (const p of neighbors) for (const axis of [0,1]) {
        if (Math.abs(p[axis]-point[axis])*view.z < 7) point[axis] = p[axis];
      }
      preview.points[index] = point;
    }
    canvas.classList.add('rewiring');
    drawArrows();
  }

  // Handles use screen pixels so they remain grabbable when the graph is zoomed out.
  function positionHandles() {
    const handles = byId('endpoints'), line = byId('edges').querySelector('.chosen');
    const label=byId('edges').querySelector('.label-active rect');
    labelGrip.hidden=!label;
    if (label) {
      const box=label.getBoundingClientRect(), rect=canvas.getBoundingClientRect();
      labelGrip.style.left=(box.right-rect.left)+'px';
      labelGrip.style.top=(box.bottom-rect.top)+'px';
    }
    if (!line || !handles.children.length) return;
    for (const h of byId('bends').children) {
      h.style.left = (view.x+view.z*h.dataset.x)+'px';
      h.style.top = (view.y+view.z*h.dataset.y)+'px';
    }
    const pts = [line.getPointAtLength(0),line.getPointAtLength(line.getTotalLength())];
    for (const [k,handle] of Array.from(handles.children).entries()) {
      handle.style.left = (view.x + view.z*pts[k].x) + 'px';
      handle.style.top = (view.y + view.z*pts[k].y) + 'px';
    }
    // Where hit areas overlap, give each endpoint its own half of that area.
    const dx = pts[1].x-pts[0].x, dy = pts[1].y-pts[0].y;
    const distance = Math.hypot(dx,dy)*view.z;
    for (const [k,handle] of Array.from(handles.children).entries()) {
      const r = handle.offsetWidth/2;
      if (!r || distance>=2*r || distance===0) { handle.style.clipPath=''; continue; }
      const horizontal = Math.abs(dx)>=Math.abs(dy);
      const near = Math.max(0, r-Math.abs(horizontal ? dx : dy)*view.z/2);
      const forward = (horizontal ? dx : dy)*(k===0 ? 1 : -1)>0;
      const inset = [0,0,0,0]; inset[horizontal ? (forward ? 1 : 3) : (forward ? 2 : 0)] = near;
      handle.style.clipPath = 'inset('+inset.map(n=>n+'px').join(' ')+')';
    }
  }

  function drawHandles() {
    labelGrip.hidden=true;
    const handles = byId('endpoints');
    handles.replaceChildren();
    const bends = byId('bends');
    bends.replaceChildren();
    if (selection?.type !== 'edge' || locked()) return;
    const i = selection.i, pins = drag?.preview || graph.links[i][3];
    for (const [k,[x,y]] of (pins?.points || []).entries()) {
      const h = document.createElement('button');
      h.className = 'endpoint bend';
      Object.assign(h.dataset,{x,y});
      h.title = 'Bend '+(k+1)+' · Drag to move. Double-click or press Delete to remove.';
      h.setAttribute('aria-label',h.title);
      h.onpointerdown = e => {
        if (e.button!==0 || drag) return;
        e.stopPropagation();
        if (doublePress(e,i,k)) return removeBend(i,k);
        h.focus({preventScroll:true});
        startRoute(e,i,'bend',k);
      };
      h.onkeydown = e => {
        if (e.key!=='Delete' && e.key!=='Backspace') return;
        e.preventDefault();
        removeBend(i,k);
      };
      bends.append(h);
    }
    for (const end of ['from','to']) {
      const h = document.createElement('button');
      h.type = 'button'; h.className = 'endpoint'; h.dataset.endpoint = end;
      h.title = end === 'from' ? 'Drag arrow start' : 'Drag arrow tip';
      h.setAttribute('aria-label', h.title);
      h.onpointerdown = e => {
        if (e.button !== 0 || drag) return;
        e.stopPropagation(); e.preventDefault();
        canvas.focus({preventScroll:true});
        drag = {kind:'endpoint', i:selection.i, end, p:e.pointerId, startX:e.clientX, startY:e.clientY};
        canvas.setPointerCapture(e.pointerId);
        canvas.classList.add('rewiring');
      };
      h.onclick = e => {
        if (e.detail !== 0) return;
        editArrow(selection.i);
        byId(end === 'from' ? 'arrowFrom' : 'arrowTo').focus();
      };
      handles.append(h);
    }
    positionHandles();
  }

  function aimEndpoint(e) {
    const rect = canvas.getBoundingClientRect();
    const x = (e.clientX-rect.left-view.x)/view.z, y = (e.clientY-rect.top-view.y)/view.z;
    const pair = graph.links[drag.i], k = drag.end === 'from' ? 0 : 1;
    const tolerance = Math.min(10,5/view.z);
    const inside = e.clientX>=rect.left && e.clientX<=rect.right && e.clientY>=rect.top && e.clientY<=rect.bottom;
    const target = inside && graph.nodes.slice().reverse().find(n => isFlowShape(n) &&
      x>=n.x-tolerance && x<=n.x+width+tolerance && y>=n.y-tolerance && y<=n.y+height+tolerance);
    drag.point = [x,y];
    drag.target = target && canConnect(drag.i, k===0 ? target.id : pair[0], k===1 ? target.id : pair[1]) ? target : null;
    drag.side = null;
    if (drag.target) {
      const nx = (x-target.x)/width-.5, ny = (y-target.y)/height-.5;
      if (Math.max(Math.abs(nx),Math.abs(ny)) >= .30)
        drag.side = Math.abs(nx)>Math.abs(ny) ? (nx>0?'right':'left') : (ny>0?'bottom':'top');
    }
    for (const card of byId('cards').children) card.classList.toggle('drop-target',card.dataset.id===drag.target?.id);
    drawArrows();
  }

  let lastPress = null;
  // Redrawing a selection replaces the SVG under the pointer before dblclick.
  function doublePress(e,i,part) {
    const twice = lastPress?.pair === graph.links[i] && part === lastPress.part &&
      e.timeStamp-lastPress.time < 420 && Math.hypot(e.clientX-lastPress.x,e.clientY-lastPress.y)<5;
    lastPress = twice ? null : {pair:graph.links[i],part,time:e.timeStamp,x:e.clientX,y:e.clientY};
    return twice;
  }

  function drawLabel(line, label, {offset:[dx,dy]=[0,0],fontSize:sizePx=15,labelWidth}={}) {
    const middle = line.getPointAtLength(line.getTotalLength()/2);
    const group = svg('g',{class:'edge-label',transform:'translate('+(middle.x+dx)+' '+(middle.y+dy-14)+')'});
    group.style.fontSize = sizePx+'px';
    const text = svg('text',{'text-anchor':'middle'});
    group.append(text);
    byId('edges').append(group);
    text.textContent = label;
    // Allow short data names to wrap in the gap between closely spaced shapes.
    let room = labelWidth ? labelWidth-8 : 240;
    if (!labelWidth) for (const n of graph.nodes) {
      if (!isFlowShape(n) || middle.y < n.y || middle.y > n.y+height) continue;
      const gap = Math.abs(middle.x-n.x-width/2)-width/2;
      if (gap > 0) room = Math.min(room,2*gap-8);
    }
    const size = text.getComputedTextLength();
    if (size > room) {
      const chars = Array.from(label);
      const limit = Math.max(labelWidth ? 1 : 3,Math.floor(chars.length * room / size));
      const rows = [];
      // Prefer word breaks, but allow continuous filenames and Chinese labels.
      while (chars.length>limit) {
        const space=chars.lastIndexOf(' ',limit);
        rows.push(chars.splice(0,space>0 ? space+1 : limit).join(''));
      }
      if (chars.length) rows.push(chars.join(''));
      text.replaceChildren();
      rows.forEach((row,i)=>{
        const span = svg('tspan',{x:0,y:(i+1-rows.length)*sizePx*1.2});
        span.textContent = row;
        text.append(span);
      });
    }
    const box = text.getBBox();
    const w=labelWidth || box.width+8;
    group.prepend(svg('rect',{x:-w/2,y:box.y-2,width:w,height:box.height+4}));
    return group;
  }

  function drawArrows() {
    const edges = byId('edges');
    edges.replaceChildren();
    const lookup = new Map(graph.nodes.map(n => [n.id, n]));
    for (const link of byId('sheetLinks').children) {
      const n = lookup.get(link.dataset.id);
      link.style.left = (n.x+width/2)+'px';
      link.style.top = (n.y+(n.shape==='document' ? 84 : n.shape==='decision' ? 87 : 98))+'px';
    }
    graph.links.forEach(([a, b, label, pins], i) => {
      let start = lookup.get(a), end = lookup.get(b), attachment = pins;
      if (drag?.kind==='move' && pins?.points && selectedIds().has(a) && selectedIds().has(b)) {
        const origin=drag.members[0];
        attachment={...pins,points:shifted(pins.points,origin.n.x-origin.x,origin.n.y-origin.y)};
      }
      if (drag?.i === i && drag.preview) attachment = drag.preview;
      if (drag?.kind === 'endpoint' && drag.i === i && drag.point) {
        attachment = {...pins, [drag.end]:drag.side};
        const preview = drag.target || {point:drag.point};
        if (drag.end === 'from') start = preview; else end = preview;
      }
      const d = curve(start, end, attachment);
      const chosen = selection?.type === 'edge' && selection.i === i;
      const line = svg('path', {d, class: chosen ? 'line chosen' : 'line', 'marker-end': 'url(#arrow)'});
      line.classList.toggle('reference',lookup.get(b)?.cat==='Principle');
      line.classList.toggle('included',included(graph.links[i]));
      const hit = svg('path', {
        d, class: 'hit', tabindex: 0, role: 'button',
        'aria-label': 'Connection from ' + lookup.get(a).title + ' to ' + lookup.get(b).title +
                      (label ? ', ' + label : '')
      });
      function pick(event, onLabel=false) {
        event.stopPropagation();
        setMode(false);
        selection = {type: 'edge', i, onLabel};
        draw();
        if (!locked()) say(onLabel ? 'Drag the corner to wrap text. Shift-drag to scale it. Double-click the corner to reset width.' :
          'Drag the line to bend it. Double-click to label. Drag the circle or diamond to reconnect.');
      }
      function press(e, kind) {
        if (e.button!==0 || drag) return;
        const twice = doublePress(e,i,kind);
        pick(e,kind==='label');
        if (locked()) return;
        if (twice) return editArrow(i);
        canvas.focus({preventScroll:true});
        startRoute(e,i,kind);
      }
      hit.onpointerdown = e => press(e,'bend');
      hit.onkeydown = e => {
        if (e.key !== 'Enter' && e.key !== ' ') return;
        e.preventDefault();
        pick(e);
        byId('edit').focus();
      };
      edges.append(line, hit);
      if (label) {
        const group = drawLabel(line,label,attachment);
        group.classList.toggle('label-active',chosen && selection.onLabel && !locked());
        group.onpointerdown = e => press(e,'label');
      }
    });
    drawHandles();
  }

  function selectNodes(ids) {
    const hadEdge = selection?.type === 'edge';
    selection = ids.size ? {type: 'nodes', ids} : null;
    for (const el of byId('cards').children) {
      const selected = ids.has(el.dataset.id);
      el.classList.toggle('selected', selected);
      selectionControl(el).setAttribute('aria-pressed', String(selected));
    }
    if (hadEdge) drawArrows();
    else byId('edges').querySelectorAll('.line').forEach((line,i)=>line.classList.toggle('included',included(graph.links[i])));
    controls();
  }

  function toggleNode(id) {
    const ids = new Set(selectedIds());
    if (ids.has(id)) ids.delete(id);
    else ids.add(id);
    selectNodes(ids);
  }

  function clearPreview() {
    canvas.classList.remove('wiring');
    byId('wirePreview').removeAttribute('d');
    for (const el of canvas.querySelectorAll('.port-source,.port-target,.snapped'))
      el.classList.remove('port-source','port-target','snapped');
  }

  function nearestSide(n, [x,y]) {
    let best, distance = Infinity;
    for (const [name,dir] of Object.entries(sides)) {
      const [px,py] = port(n,...dir), d = Math.hypot(x-px,y-py);
      if (d<distance) { best = name; distance = d; }
    }
    return best;
  }

  // Pointer capture keeps drags alive off the starting shape. Hit-test the
  // destination independently so both a drag and two clicks use the same ports.
  function previewWire(e) {
    const point = worldPoint(e);
    const hit = document.elementFromPoint(e.clientX,e.clientY);
    const card = hit?.closest('.node');
    const target = card && card.dataset.id!==from ? node(card.dataset.id) : null;
    const side = target && (hit.dataset.side || nearestSide(target,point));
    const last = canvas.querySelector('.port-target');
    if (last) {
      last.classList.remove('port-target');
      last.querySelector('.snapped')?.classList.remove('snapped');
    }
    if (target) {
      card.classList.add('port-target');
      card.querySelector('[data-side="'+side+'"]').classList.add('snapped');
    }
    const path = curve(node(from),target || {point},{from:fromSide,to:side});
    byId('wirePreview').setAttribute('d',path);
    return target && {id:target.id,side};
  }

  function startWire(e,n,el,side) {
    e.preventDefault();
    canvas.focus({preventScroll:true});
    if (from) return linkNode(n.id,side);
    setMode(true);
    linkNode(n.id,side);
    el.classList.add('port-source');
    e.target.classList.add('snapped');
    canvas.classList.add('wiring');
    drag = {kind:'wire',p:e.pointerId,startX:e.clientX,startY:e.clientY};
    canvas.setPointerCapture(e.pointerId);
  }

  function linkNode(id, side = null) {
    if (!from) {
      from = id;
      fromSide = side;
      selectNodes(new Set([id]));
      say('Choose a destination shape or one of its four dots. Escape cancels.');
      return;
    }
    if (from === id) return;
    const decision = node(from).shape === 'decision';
    let i = graph.links.findIndex(([a, b]) => a === from && b === id);
    if (i === -1) {
      remember();
      const pair = [from,id];
      if (fromSide || side) {
        const pins = {};
        if (fromSide) pins.from = fromSide;
        if (side) pins.to = side;
        pair.push('',pins);
      }
      i = graph.links.push(pair) - 1;
      persist();
    }
    setMode(false);
    selection = {type: 'edge', i};
    draw();
    if (decision) editArrow(i);
    else say('Connection ready. Double-click the line to add a label.');
  }

  function shapeCard(n) {
    const el = document.createElement('button');
    el.className = 'node';
    el.dataset.cat = n.cat;
    el.toggleAttribute('data-compact',n.compact);
    const badge = document.createElement('span'), title = document.createElement('b');
    badge.className = 'kind';
    badge.textContent = n.cat;
    title.textContent = sheets.unmark(n.title);
    const linked = sheetById(n.sheetId);
    if (linked || (!locked() && n.title.startsWith('**'))) {
      el.classList.add('has-sheet');
      const link = document.createElement('button');
      link.className = linked ? 'sheet-link' : 'sheet-link create';
      link.dataset.id = n.id;
      link.textContent = linked ? 'Open sheet ↗' : '+ Link sheet';
      link.title = linked ? 'Open sheet: ' + linked.name : 'Link sheet: ' + title.textContent;
      link.setAttribute('aria-label', link.title);
      link.onpointerdown = e => e.stopPropagation();
      link.onclick = () => {
        if (connecting) return linkNode(n.id);
        if (linked) {
          trail.push(book.activeId);
          sheetAction(linked.hidden ? 'show' : 'select', linked.id, null, true);
        } else {
          editNode(n);
          byId('linkedSheet').focus();
        }
      };
      byId('sheetLinks').append(link);
    }
    el.append(glyph(n.shape), badge, title);
    if (!locked()) for (const [side,dir] of Object.entries(sides)) {
      const dot = document.createElement('span'), [x,y] = port(n,...dir);
      dot.className = 'port';
      dot.dataset.side = side;
      dot.title = 'Connect on the '+side+' side';
      dot.setAttribute('aria-hidden','true');
      dot.style.left = (x-n.x)+'px';
      dot.style.top = (y-n.y)+'px';
      el.append(dot);
    }
    el.title = shapes[n.shape][0] + ' · ' + n.title + ' — ' + n.note;
    el.setAttribute('aria-label', shapes[n.shape][0] + ', ' + n.title);
    return el;
  }

  function sizeItem(el,w,h) {
    el.style.width=w+'px';
    el.style.height=h+'px';
  }

  function itemBounds(n) {
    return {x:n.x,y:n.y,width:itemWidth(n),height:itemHeight(n)};
  }

  function resizeBounds(n,corner,dx,dy) {
    const [sx,sy]=corners[corner];
    const bounds=itemBounds(n);
    if (isImage(n)) {
      const ratio = n.width / n.height;
      const byWidth = Math.abs(dx) >= Math.abs(dy);
      const w = Math.min(32768,32768*ratio,Math.max(48,48*ratio,n.width+(byWidth?sx*dx:sy*dy*ratio)));
      const h = Math.max(1,Math.round(w/ratio)), rounded = Math.max(1,Math.round(w));
      return {x:sx<0 ? n.x+n.width-rounded : n.x, y:sy<0 ? n.y+n.height-h : n.y, width:rounded,height:h};
    }
    const w=Math.max(minWidth(n),bounds.width+sx*dx);
    const h=Math.max(minHeight(n),bounds.height+sy*dy);
    return {x:sx<0 ? n.x+bounds.width-w : n.x, y:sy<0 ? n.y+bounds.height-h : n.y, width:w, height:h};
  }

  function positionItem(el,{x,y,width:w,height:h}) {
    el.style.left=x+'px';
    el.style.top=y+'px';
    sizeItem(el,w,h);
  }

  function commitItemSize(el,n,bounds) {
    if (bounds.width===itemWidth(n) && bounds.height===itemHeight(n)) return;
    remember();
    Object.assign(n,bounds);
    positionItem(el,bounds);
    if (isGroup(n)) layerGroups();
    persist();
  }

  function resizeGrip(el,n,corner='bottom-right') {
    const grip=document.createElement('button');
    const label=isImage(n) ? 'Resize image from '+corner : isGroup(n) ? 'Resize group from '+corner : 'Resize note';
    grip.className=!isSticky(n) ? 'item-resize group-resize' : 'item-resize note-resize';
    grip.dataset.corner=corner;
    grip.title=label+' · Drag or use arrow keys';
    grip.setAttribute('aria-label',label);
    if (isSticky(n)) {
      const icon=svg('svg',{viewBox:'0 0 18 18','aria-hidden':true});
      icon.append(svg('path',{d:'M2 16 16 2 M8 16 16 8 M14 16 16 14'}));
      grip.append(icon);
    }
    grip.onclick=grip.ondblclick=e=>e.stopPropagation();
    grip.onpointerdown=e=>{
      e.stopPropagation();
      if (drag || e.button!==0) return;
      e.preventDefault();
      setMode(false);
      selectNodes(new Set([n.id]));
      grip.focus({preventScroll:true});
      drag={kind:'resize',el,n,corner,p:e.pointerId,startX:e.clientX,startY:e.clientY};
      canvas.setPointerCapture(e.pointerId);
      const [sx,sy]=corners[corner];
      canvas.style.setProperty('--resize-cursor',sx===sy ? 'nwse-resize' : 'nesw-resize');
      canvas.classList.add('resizing');
    };
    grip.onkeydown=e=>{
      if (drag || !['ArrowLeft','ArrowRight','ArrowUp','ArrowDown'].includes(e.key)) return;
      e.preventDefault();
      e.stopPropagation();
      const step=e.shiftKey ? 10 : 1;
      const dx=e.key==='ArrowLeft' ? -step : e.key==='ArrowRight' ? step : 0;
      const dy=e.key==='ArrowUp' ? -step : e.key==='ArrowDown' ? step : 0;
      commitItemSize(el,n,resizeBounds(n,corner,dx,dy));
    };
    return grip;
  }

  function noteCard(n) {
    const el = document.createElement('div'), bar = document.createElement('div');
    el.className = 'sticky';
    el.dataset.paper = n.paper;
    sizeItem(el,itemWidth(n),itemHeight(n));
    bar.className = 'note-bar';
    const grip = document.createElement('button');
    grip.className = 'note-grip';
    grip.textContent = n.chapter != null ? 'CS Dojo' : 'Note';
    grip.title = 'Drag to move. Double-click to write.';
    bar.append(grip);
    if (n.chapter != null) {
      const chapter=document.createElement('a');
      chapter.className='chapter';
      chapter.href='https://www.youtube.com/watch?v=IA6tr2Vq-3s&t='+n.chapter+'s';
      chapter.target='_blank';
      chapter.rel='noopener';
      chapter.textContent=Math.floor(n.chapter/60)+':'+String(n.chapter%60).padStart(2,'0')+' ↗';
      chapter.onpointerdown=chapter.ondblclick=e=>e.stopPropagation();
      bar.append(chapter);
    }
    for (const paper of papers) {
      const button = document.createElement('button');
      button.className = 'note-swatch';
      button.dataset.paper = paper;
      button.title = paper+' note';
      button.setAttribute('aria-label', button.title);
      button.setAttribute('aria-pressed',String(n.paper===paper));
      button.disabled = locked();
      button.onpointerdown = e=>e.stopPropagation();
      button.onclick = e=>{
        e.stopPropagation();
        setMode(false);
        selectNodes(new Set([n.id]));
        if (n.paper===paper) return;
        remember();
        n.paper = el.dataset.paper = paper;
        for (const swatch of bar.querySelectorAll('.note-swatch'))
          swatch.setAttribute('aria-pressed',String(swatch===button));
        persist();
      };
      bar.append(button);
    }
    const input = document.createElement('textarea');
    input.setAttribute('aria-label','Sticky note');
    input.placeholder = 'Write a note…';
    input.readOnly = locked();
    input.value = n.note;
    input.onpointerdown = input.ondblclick = input.onclick = e=>e.stopPropagation();
    input.onwheel = e=>{ if (input.scrollHeight > input.clientHeight) e.stopPropagation(); };
    input.onkeydown = e=>{
      e.stopPropagation();
      if (e.isComposing) return;
      if (e.key==='Escape' || (e.key==='Enter' && (e.ctrlKey || e.metaKey))) {
        e.preventDefault();
        grip.focus({preventScroll:true});
      }
    };
    // Autosave every edit. One focus session is one board-level Undo step.
    let changed = false;
    input.onfocus = ()=>{
      changed = false;
      setMode(false);
      selectNodes(new Set([n.id]));
    };
    input.oninput = ()=>{
      if (!changed) remember();
      changed = true;
      n.note = input.value;
      persist();
    };
    el.append(bar,input);
    if (!locked()) el.append(resizeGrip(el,n));
    return el;
  }

  function imageCard(n) {
    const el=document.createElement('div'), image=document.createElement('img');
    el.className='picture';
    sizeItem(el,n.width,n.height);
    el.tabIndex=0;
    el.setAttribute('role','button');
    el.setAttribute('aria-label',n.title);
    el.title=n.title+' · Drag to move, drag a corner to resize, double-click to view';
    image.draggable=false;
    image.alt=n.title;
    image.src=n.src;
    el.append(image);
    if (!locked()) for (const corner of Object.keys(corners)) el.append(resizeGrip(el,n,corner));
    return el;
  }

  function groupCard(n) {
    const el=document.createElement('div');
    const button=document.createElement('button');
    const title=document.createElement('b');
    el.className='process-group';
    if (n.paper) el.dataset.paper = n.paper;
    sizeItem(el,itemWidth(n),itemHeight(n));
    button.className='group-title';
    button.title=n.title+' · Drag the header to move. Double-click to edit.';
    button.setAttribute('aria-label','Group, '+n.title);
    title.textContent=n.title;
    button.append(title);
    el.append(button);
    if (!locked()) for (const corner of Object.keys(corners)) el.append(resizeGrip(el,n,corner));
    return el;
  }

  function layerGroups() {
    const cards = [...byId('cards').querySelectorAll('.process-group')];
    const area = new Map(graph.nodes.filter(isGroup).map(n => [n.id,itemWidth(n)*itemHeight(n)]));
    // A containing box is larger than its contents. Keep the smaller box above it.
    cards.sort((a,b) => area.get(b.dataset.id)-area.get(a.dataset.id));
    cards.forEach((card,i) => { card.style.zIndex = i-cards.length; });
  }

  function draw() {
    closeStageMenu();
    const cards = byId('cards');
    cards.replaceChildren();
    byId('sheetLinks').replaceChildren();
    for (const n of graph.nodes) {
      const el = isImage(n) ? imageCard(n) : isGroup(n) ? groupCard(n) : isSticky(n) ? noteCard(n) : shapeCard(n);
      const selected = selectedIds().has(n.id);
      el.classList.toggle('selected', selected);
      selectionControl(el).setAttribute('aria-pressed',String(selected));
      Object.assign(el.dataset,{id:n.id,shape:n.shape});
      el.style.left = n.x + 'px';
      el.style.top = n.y + 'px';
      el.onpointerdown = e => {
        if (e.button !== 0 || drag) return;
        e.stopPropagation();
        const side = e.target.dataset.side;
        if (side) return startWire(e,n,el,side);
        if (connecting && isFlowShape(n)) return linkNode(n.id,fromSide ? nearestSide(n,worldPoint(e)) : null);
        if (connecting) setMode(false);
        const alreadySelected = selectedIds().has(n.id);
        if (multiSelect(e)) toggleNode(n.id);
        else if (!alreadySelected) selectNodes(new Set([n.id]));
        if (!selectedIds().has(n.id) || locked()) return;
        const members = Array.from(byId('cards').children)
          .filter(card => selectedIds().has(card.dataset.id))
          .map(card => {const n = node(card.dataset.id); return {card, n, x: n.x, y: n.y};});
        drag = {kind: 'move', members, singleOnClick: !multiSelect(e) && members.length > 1 ? n.id : null,
                startX: e.clientX, startY: e.clientY, p: e.pointerId};
        el.setPointerCapture(e.pointerId);
      };
      el.ondblclick = e => { if (!panMode && !connecting && !multiSelect(e) && !spaceHeld) editNode(n); };
      if (isFlowShape(n)) el.oncontextmenu = e => {
        if (locked() || drag) return;
        e.preventDefault();
        setMode(false);
        if (!selectedIds().has(n.id)) selectNodes(new Set([n.id]));
        openStageMenu(e.clientX,e.clientY,el,e.detail===0 && e.clientX===0 && e.clientY===0);
      };
      el.onkeydown = e => {
        if (isFlowShape(n) && !locked() && !drag && (e.key==='ContextMenu' || (e.shiftKey && e.key==='F10'))) {
          e.preventDefault();
          setMode(false);
          if (!selectedIds().has(n.id)) selectNodes(new Set([n.id]));
          openStageMenu(0,0,el,true);
        } else if (!connecting && multiSelect(e) && (e.key === 'Enter' || e.key === ' ')) {
          e.preventDefault();
          e.stopPropagation();
          toggleNode(n.id);
          say(selectedIds().size + ' shapes selected.');
        }
      };
      el.onclick = e => {
        if (e.detail !== 0) return;
        if (connecting && isFlowShape(n)) linkNode(n.id);
        else if (multiSelect(e)) toggleNode(n.id);
        else { selectNodes(new Set([n.id])); editNode(n); }
      };
      cards.append(el);
      renderFont(el,n);
    }
    layerGroups();
    drawArrows();
    controls();
  }

  function editNode(n = null, type = 'process', position = null) {
    if (isImage(n)) {
      const preview = byId('preview');
      preview.src=n.src;
      preview.alt=n.title;
      byId('imageDialog').showModal();
      return;
    }
    if (locked()) return;
    setMode(false);
    if (isSticky(n)) {
      const card = Array.from(byId('cards').children).find(el=>el.dataset.id===n.id);
      card.querySelector('textarea').focus({preventScroll:true});
      return;
    }
    placement = position;
    editing = n?.id ?? null;
    const group = isGroup(n);
    for (const id of ['shape','category','linkedSheet','notes']) byId(id).parentElement.hidden = group;
    groupColor.parentElement.hidden = !group;
    groupColor.value = n?.paper || '';
    byId('dialogTitle').textContent = group ? 'Edit group' : n ? 'Edit shape' : 'Add a shape';
    byId('shape').value = n?.shape || type;
    byId('name').value = n ? sheets.unmark(n.title) : '';
    byId('category').value = n?.cat ?? defaultStage;
    const target = byId('linkedSheet');
    target.replaceChildren(new Option('None',''), new Option('Create a new sheet',uid()));
    for (const sheet of book.sheets) {
      if (sheet.id !== book.activeId) target.add(new Option(sheet.name + (sheet.hidden?' (hidden)':''),sheet.id));
    }
    target.value = n?.sheetId || '';
    byId('notes').value = n?.note ?? '';
    byId('dialog').showModal();
    byId('name').focus();
  }

  function editArrow(i) {
    if (locked()) return;
    const [from, to, label] = graph.links[i];
    byId('arrowDialog').dataset.index = i;
    byId('arrowLabel').value = label || '';
    for (const [id, value] of [['arrowFrom', from], ['arrowTo', to]]) {
      const select = byId(id);
      select.replaceChildren(...graph.nodes.filter(isFlowShape).map(n => new Option(n.title, n.id)));
      select.value = value;
    }
    byId('arrowError').hidden = true;
    byId('arrowDialog').showModal();
    byId('arrowLabel').focus();
  }

  function positionAt(x, y, h = height) {
    return {x: Math.round((x - view.x) / view.z - width / 2),
            y: Math.round((y - view.y) / view.z - h / 2)};
  }

  function spaceForNote() {
    const cx = canvas.clientWidth/2, cy = canvas.clientHeight/2;
    const center = positionAt(cx,cy,noteHeight);
    const positions = [center];
    for (const n of graph.nodes) {
      positions.push({x:n.x+itemWidth(n)+24,y:n.y}, {x:n.x-width-24,y:n.y},
                     {x:n.x,y:n.y+itemHeight(n)+24}, {x:n.x,y:n.y-noteHeight-24});
    }
    const distance = p => Math.hypot(p.x-center.x,p.y-center.y);
    const visible = ({x,y})=>x*view.z+view.x>=10 && y*view.z+view.y>=10 &&
      (x+width)*view.z+view.x<=2*cx-10 && (y+noteHeight)*view.z+view.y<=2*cy-10;
    const free = ({x,y})=>graph.nodes.every(n=>isGroup(n) || n.x+itemWidth(n)<x || x+width<n.x ||
      n.y+itemHeight(n)<y || y+noteHeight<n.y);
    positions.sort((a,b)=>distance(a)-distance(b));
    return positions.find(p=>visible(p) && free(p)) || positions.find(free);
  }

  function addNote(position, text = '') {
    if (locked() || drag) return;
    panMode = false;
    setMode(false);
    if (!position) {
      const scale = Math.min(view.z<.85 ? 1 : view.z,(canvas.clientWidth-20)/width,(canvas.clientHeight-20)/noteHeight);
      zoom(scale/view.z);
    }
    const {x,y} = position || spaceForNote();
    // When the visible area is full, pan just enough to reveal the new note.
    if (!position) {
      view.x = Math.max(10-x*view.z,Math.min(view.x,canvas.clientWidth-10-(x+width)*view.z));
      view.y = Math.max(10-y*view.z,Math.min(view.y,canvas.clientHeight-10-(y+noteHeight)*view.z));
      applyView();
    }
    remember();
    const n = sticky(uid(),x,y,text);
    graph.nodes.push(n);
    selection = {type:'nodes', ids:new Set([n.id])};
    draw();
    persist();
    if (!text) editNode(n);
    else canvas.focus({preventScroll:true});
  }
  canvas.addEventListener('dblclick',event=>{
    if (event.target === canvas && !spaceHeld && !panMode && !connecting) {
      const [x,y] = worldPoint(event);
      addNote({x:Math.round(x-width/2),y:Math.round(y-noteHeight/2)});
    }
  });
  byId('stickyAdd').onclick = () => addNote();
  byId('stickyAdd').ondragstart = e => {
    e.dataTransfer.setData(transferType,'sticky');
    e.dataTransfer.effectAllowed = 'copy';
  };

  byId('groupAdd').onclick = () => {
    if (locked() || drag) return;
    const members = graph.nodes.filter(n=>selectedIds().has(n.id));
    let x, y, w=groupWidth, h=groupHeight;
    if (members.length) {
      x = Math.floor(Math.min(...members.map(n=>n.x)) - 28);
      y = Math.floor(Math.min(...members.map(n=>n.y)) - 52);
      w = Math.ceil(Math.max(...members.map(n=>n.x+itemWidth(n))) + 28 - x);
      h = Math.ceil(Math.max(...members.map(n=>n.y+itemHeight(n))) + 28 - y);
    } else {
      x = Math.round((canvas.clientWidth/2-view.x)/view.z-w/2);
      y = Math.round((canvas.clientHeight/2-view.y)/view.z-h/2);
    }
    panMode=false;
    setMode(false);
    remember();
    const group={id:uid(), x, y, width:w, height:h, title:'Process group', shape:'group'};
    graph.nodes.push(group);
    selection={type:'nodes', ids:new Set([group.id])};
    draw();
    if (view.x+x*view.z<0 || view.y+y*view.z<0 ||
        view.x+(x+w)*view.z>canvas.clientWidth || view.y+(y+h)*view.z>canvas.clientHeight) fit();
    persist();
    say('Drag the header to move. Double-click it to change the name or color.');
  };

  byId('form').onsubmit = event => {
    event.preventDefault();
    const title = byId('name').value.trim();
    if (!title) return;
    remember();
    let n = node(editing);
    if (isGroup(n)) {
      n.title = title;
      n.paper = groupColor.value || undefined;
      byId('dialog').close();
      draw();
      persist();
      return;
    }
    if (!n) {
      const position = placement || positionAt(canvas.clientWidth / 2, canvas.clientHeight / 2);
      n = {id: uid(), ...position};
      graph.nodes.push(n);
    }
    Object.assign(n, {title, shape: byId('shape').value, cat: byId('category').value,
                      note: byId('notes').value.trim()});
    const target = byId('linkedSheet');
    n.sheetId = target.selectedIndex === 1 ? sheets.createLinked(book, title) : target.value || undefined;
    if (n.sheetId) n.title = sheets.unmark(title);
    refreshTabs();
    selection = {type: 'nodes', ids: new Set([n.id])};
    byId('dialog').close();
    draw();
    persist();
  };
  byId('cancel').onclick = () => byId('dialog').close();
  byId('arrowForm').onsubmit = event => {
    event.preventDefault();
    const i = Number(byId('arrowDialog').dataset.index), pair = graph.links[i];
    const from = byId('arrowFrom').value, to = byId('arrowTo').value;
    const label = byId('arrowLabel').value.trim();
    const redirected = from !== pair[0] || to !== pair[1];
    if (redirected && !canConnect(i, from, to)) {
      const error = byId('arrowError');
      error.textContent = from === to ? 'Choose two different shapes.' : 'That arrow already exists.';
      error.hidden = false;
      byId('arrowTo').focus();
      return;
    }
    byId('arrowDialog').close();
    if (!redirected && label === (pair[2] || '')) return;
    remember();
    const pins = {...pair[3]};
    if (from !== pair[0]) delete pins.from;
    if (to !== pair[1]) delete pins.to;
    if (!label) { delete pins.offset; delete pins.labelWidth; }
    const updated = [from, to, label];
    if (Object.keys(pins).length) updated.push(pins);
    graph.links[i] = updated;
    draw();
    persist();
  };
  byId('arrowForm').oninput = () => { byId('arrowError').hidden = true; };
  byId('arrowCancel').onclick = () => byId('arrowDialog').close();

  for (const [type, [label]] of Object.entries(shapes)) {
    const button = document.createElement('button');
    button.type = 'button';
    button.dataset.type = type;
    button.draggable = true;
    button.title = 'Click to add, or drag onto the board';
    button.setAttribute('aria-label', 'Add ' + label);
    button.append(glyph(type, true), document.createTextNode(label));
    button.ondragstart = e => {
      e.dataTransfer.setData(transferType, type);
      e.dataTransfer.effectAllowed = 'copy';
    };
    button.onclick = () => editNode(null, type);
    byId('palette').append(button);
    byId('shape').add(new Option(label, type));
  }

  async function imageNode(file) {
    if (!/^image\/(png|jpeg|webp|gif)$/i.test(file.type)) throw new Error('Choose PNG, JPEG, WebP or GIF files.');
    if (file.size > 20*1024*1024) throw new Error('Choose images under 20 MB each.');
    const src = await new Promise((resolve,reject)=>{
      const reader = new FileReader();
      reader.onload = ()=>resolve(reader.result);
      reader.onerror = ()=>reject(reader.error);
      reader.readAsDataURL(file);
    });
    const img = new Image();
    img.src = src;
    await img.decode();
    const scale = Math.min(1, 520/img.naturalWidth, 380/img.naturalHeight,
      (canvas.clientWidth-40)/view.z/img.naturalWidth, (canvas.clientHeight-40)/view.z/img.naturalHeight);
    return {shape:'image',id:uid(),title:file.name || 'Pasted image',src,
      width:Math.max(1,Math.round(img.naturalWidth*scale)),height:Math.max(1,Math.round(img.naturalHeight*scale))};
  }

  async function addImages(files, point) {
    if (locked()) return say('This sheet is protected. Choose an editable sheet.');
    const destination = graph;
    try {
      say('Reading images…');
      const images = [];
      for (const file of files) images.push(await imageNode(file));
      if (!images.length) return;
      if (destination !== graph || locked() || drag || document.querySelector('dialog[open]'))
        return say('The board changed. Try adding the images again.');
      const [x,y] = point || [(canvas.clientWidth/2-view.x)/view.z,(canvas.clientHeight/2-view.y)/view.z];
      remember();
      for (const image of images) {
        image.x=Math.round(x-image.width/2);
        image.y=Math.round(y-image.height/2);
        while (graph.nodes.some(n=>n.x===image.x && n.y===image.y)) {
          image.x+=24; image.y+=24;
        }
        graph.nodes.push(image);
      }
      selection={type:'nodes',ids:new Set(images.map(n=>n.id))};
      panMode=false;
      setMode(false);
      draw();
      canvas.focus({preventScroll:true});
      persist();
      say('Drag to move. Resize from a corner. Double-click to view the full image.');
    } catch (error) { say('Image not added. '+error.message); }
  }
  byId('imageAdd').onclick = ()=>byId('imageFile').click();
  byId('imageFile').onchange = e=>{
    const files=Array.from(e.target.files);
    e.target.value='';
    addImages(files);
  };
  byId('imageDialog').onclose = ()=>byId('preview').removeAttribute('src');
  canvas.ondragover = e => {
    if (!Array.from(e.dataTransfer.types).some(t=>t===transferType || t==='Files')) return;
    e.preventDefault();
    e.dataTransfer.dropEffect = 'copy';
  };
  canvas.ondrop = e => {
    if (e.dataTransfer.files.length) {
      e.preventDefault();
      return addImages(Array.from(e.dataTransfer.files),worldPoint(e));
    }
    const type = e.dataTransfer.getData(transferType);
    if (!hasShape(type) && type!=='sticky') return;
    e.preventDefault();
    const rect = canvas.getBoundingClientRect();
    if (type==='sticky') return addNote(positionAt(e.clientX-rect.left,e.clientY-rect.top,noteHeight));
    editNode(null, type, positionAt(e.clientX - rect.left, e.clientY - rect.top));
  };
  // Two fingers navigate from anywhere, including on top of a card.
  const fingers = new Map();
  let pinch;
  function touchGeometry() {
    const [a,b] = fingers.values(), rect = canvas.getBoundingClientRect();
    return {x:(a.clientX+b.clientX)/2-rect.left, y:(a.clientY+b.clientY)/2-rect.top,
            distance:Math.max(1,Math.hypot(a.clientX-b.clientX,a.clientY-b.clientY))};
  }
  canvas.addEventListener('pointerdown',e=>{
    if (e.pointerType !== 'touch') return;
    fingers.set(e.pointerId,e);
    if (fingers.size < 2) return;
    e.stopImmediatePropagation();
    e.preventDefault();
    finishDrag(true);
    for (const id of fingers.keys()) canvas.setPointerCapture(id);
    pinch = touchGeometry();
  },true);
  window.addEventListener('pointermove',e=>{
    if (!fingers.has(e.pointerId)) return;
    fingers.set(e.pointerId,e);
    if (!pinch) return;
    e.stopImmediatePropagation();
    const next = touchGeometry();
    view.x += next.x-pinch.x;
    view.y += next.y-pinch.y;
    zoom(next.distance/pinch.distance,next.x,next.y);
    pinch = next;
  },true);
  for (const event of ['pointerup','pointercancel']) window.addEventListener(event,e=>{
    if (fingers.delete(e.pointerId)) pinch = fingers.size >= 2 ? touchGeometry() : null;
  },true);
  window.addEventListener('blur',()=>{ fingers.clear(); pinch=null; });

  // Capture pans before a shape or an arrow can interpret the same press as a selection.
  canvas.addEventListener('pointerdown', e => {
    if (drag || !(e.button === 1 || (e.button === 0 && (spaceHeld || panMode)))) return;
    e.stopPropagation();
    e.preventDefault();
    canvas.focus({preventScroll: true});
    drag = {kind: 'pan', x: view.x, y: view.y, startX: e.clientX, startY: e.clientY, p: e.pointerId};
    canvas.setPointerCapture(e.pointerId);
    canvas.classList.add('moving');
  }, true);

  canvas.onpointerdown = e => {
    if (e.button !== 0 || drag) return;
    canvas.focus({preventScroll: true});
    const initial = new Set(selectedIds());
    const base = multiSelect(e) ? initial : new Set();
    if (connecting) setMode(false);
    selectNodes(base);
    drag = {kind: 'box', base, initial, startX: e.clientX, startY: e.clientY, p: e.pointerId};
    canvas.setPointerCapture(e.pointerId);
  };

  function updateMarquee(clientX, clientY) {
    const rect = canvas.getBoundingClientRect();
    const x = Math.min(drag.startX, clientX) - rect.left, y = Math.min(drag.startY, clientY) - rect.top;
    const w = Math.abs(clientX - drag.startX), h = Math.abs(clientY - drag.startY);
    const box = byId('marquee');
    box.hidden = false;
    Object.assign(box.style, {left: x + 'px', top: y + 'px', width: w + 'px', height: h + 'px'});
    const left = (x - view.x) / view.z, right = (x + w - view.x) / view.z;
    const top = (y - view.y) / view.z, bottom = (y + h - view.y) / view.z;
    const ids = new Set(drag.base);
    for (const n of graph.nodes) {
      const w=itemWidth(n), h=itemHeight(n);
      if (isGroup(n) ? n.x>=left && n.y>=top && n.x+w<=right && n.y+h<=bottom :
          n.x<=right && n.y<=bottom && n.x+w>=left && n.y+h>=top) ids.add(n.id);
    }
    selectNodes(ids);
  }

  function nearestAlignment(start,end,crossStart,crossEnd,targets,limit,maxGap) {
    const anchors=[start,(start+end)/2,end];
    let best=null;
    for (const target of targets) {
      const [a,b,c,d]=target;
      const gap=Math.max(0,c-crossEnd,crossStart-d);
      if (gap>maxGap) continue;
      const points=[a,(a+b)/2,b];
      for (let i=0;i<points.length;i++) {
        const delta=points[i]-anchors[i], distance=Math.abs(delta);
        if (distance>limit || (best && (distance>best.distance || (distance===best.distance && gap>=best.gap)))) continue;
        best={delta,distance,gap,point:points[i],start:c,end:d};
      }
    }
    return best;
  }

  function showAlignment(id,match,start,end) {
    const guide=byId(id);
    guide.hidden=!match;
    if (!match) return;
    const low=Math.min(start,match.start)*view.z, high=Math.max(end,match.end)*view.z;
    const at=match.point*view.z;
    Object.assign(guide.style,id==='guideX' ?
      {left:(view.x+at)+'px',top:(view.y+low)+'px',height:(high-low)+'px'} :
      {left:(view.x+low)+'px',top:(view.y+at)+'px',width:(high-low)+'px'});
  }

  function alignMove(members,dx,dy,ignore) {
    const movers=ignore ? [] : members.filter(({n})=>isFlowShape(n));
    if (!movers.length) {
      byId('guideX').hidden=byId('guideY').hidden=true;
      return [dx,dy];
    }
    const left=Math.min(...movers.map(({x})=>x))+dx, right=Math.max(...movers.map(({x})=>x+width))+dx;
    const top=Math.min(...movers.map(({y})=>y))+dy, bottom=Math.max(...movers.map(({y})=>y+height))+dy;
    const ids=selectedIds();
    const targets=graph.nodes.filter(n=>isFlowShape(n) && !ids.has(n.id));
    // Pixel thresholds keep the guides predictable as the zoom changes.
    const limit=6/view.z, nearby=180/view.z;
    const x=nearestAlignment(left,right,top,bottom,targets.map(n=>[n.x,n.x+width,n.y,n.y+height]),limit,nearby);
    const y=nearestAlignment(top,bottom,left,right,targets.map(n=>[n.y,n.y+height,n.x,n.x+width]),limit,nearby);
    const sx=x?.delta ?? 0, sy=y?.delta ?? 0;
    showAlignment('guideX',x,top+sy,bottom+sy);
    showAlignment('guideY',y,left+sx,right+sx);
    return [dx+sx,dy+sy];
  }

  window.addEventListener('pointermove', e => {
    if (fromSide && !drag) { previewWire(e); return; }
    if (!drag || drag.p !== e.pointerId) return;
    const dx = e.clientX - drag.startX, dy = e.clientY - drag.startY;
    if (!drag.moved && Math.hypot(dx, dy) < 4) return;
    if (drag.kind === 'resize') {
      // Preview only in the DOM so the entire drag is one undoable change.
      drag.bounds=resizeBounds(drag.n,drag.corner,Math.round(dx/view.z),Math.round(dy/view.z));
      positionItem(drag.el,drag.bounds);
    } else if (drag.kind === 'wire') {
      previewWire(e);
    } else if (drag.kind === 'move') {
      const [mx,my]=alignMove(drag.members,Math.round(dx/view.z),Math.round(dy/view.z),e.altKey);
      for (const {card, n, x, y} of drag.members) {
        n.x = x + mx;
        n.y = y + my;
        card.style.left = n.x + 'px';
        card.style.top = n.y + 'px';
      }
      drawArrows();
    } else if (drag.kind === 'endpoint') {
      aimEndpoint(e);
    } else if (drag.preview) {
      lastPress = null;
      moveRoute(dx,dy);
    } else if (drag.kind === 'pan') {
      view.x = drag.x + dx;
      view.y = drag.y + dy;
      applyView();
    } else updateMarquee(e.clientX, e.clientY);
    drag.moved = true;
  });

  function finishDrag(cancelled = false) {
    if (!drag) return;
    const gesture = drag;
    drag = null;
    canvas.classList.remove('moving');
    canvas.classList.remove('rewiring','sizing-label');
    byId('marquee').hidden = true;
    byId('guideX').hidden=byId('guideY').hidden=true;
    if (gesture.kind === 'resize') {
      canvas.classList.remove('resizing');
      canvas.style.removeProperty('--resize-cursor');
      const {el,n,bounds}=gesture;
      if (cancelled) positionItem(el,itemBounds(n));
      else if (gesture.moved) commitItemSize(el,n,bounds);
    } else if (gesture.kind === 'wire') {
      if (!cancelled && gesture.target) linkNode(gesture.target.id,gesture.target.side);
      else if (cancelled || gesture.moved) setMode(false);
    } else if (gesture.preview) {
      if (gesture.moved && !cancelled) setRoute(gesture.i,gesture.preview);
      else if (gesture.moved) drawArrows();
    } else if (gesture.kind === 'endpoint') {
      for (const card of byId('cards').children) card.classList.remove('drop-target');
      if (!cancelled && gesture.moved && gesture.target) {
        const pair = graph.links[gesture.i], k = gesture.end === 'from' ? 0 : 1;
        if (gesture.target.id !== pair[k] || gesture.side !== (pair[3]?.[gesture.end] || null)) {
          remember();
          pair[k] = gesture.target.id;
          const pins = {...pair[3]};
          if (gesture.side) pins[gesture.end] = gesture.side; else delete pins[gesture.end];
          if (Object.keys(pins).length) { pair[2] ??= ''; pair[3] = pins; }
          else if (pair.length === 4) pair.pop();
          persist();
        }
      }
      drawArrows();
    } else if (gesture.kind === 'move' && gesture.moved) {
      // Snapshot the group move as one history entry, only once the gesture commits.
      const final = gesture.members.map(({n}) => [n.x, n.y]);
      for (const {n, x, y} of gesture.members) Object.assign(n, {x, y});
      if (!cancelled) {
        remember();
        moveSelectedBends(final[0][0]-gesture.members[0].x,final[0][1]-gesture.members[0].y);
        gesture.members.forEach(({n}, i) => { [n.x, n.y] = final[i]; });
        persist();
      }
      draw();
    } else if (gesture.kind === 'move' && gesture.singleOnClick && !cancelled) {
      selectNodes(new Set([gesture.singleOnClick]));
    } else if (gesture.kind === 'box') {
      if (cancelled) selectNodes(gesture.initial);
      const count = selectedIds().size;
      const arrows = graph.links.filter(included).length;
      const total = count+arrows;
      say(total ? total+(total===1 ? ' item selected.' : ' items selected. Copy to keep the group together.') : 'Selection cleared.');
    }
    const capture = gesture.kind === 'move' ? gesture.members.find(({card}) => card.hasPointerCapture(gesture.p))?.card : canvas;
    if (capture?.hasPointerCapture(gesture.p)) capture.releasePointerCapture(gesture.p);
  }
  window.addEventListener('pointerup', e => {
    if (drag?.p !== e.pointerId) return;
    if (drag.kind === 'wire' && (drag.moved || Math.hypot(e.clientX-drag.startX,e.clientY-drag.startY)>=4)) {
      drag.moved = true;
      drag.target = previewWire(e);
    }
    if (drag.kind === 'endpoint' && (drag.moved || Math.hypot(e.clientX-drag.startX,e.clientY-drag.startY)>=4)) {
      drag.moved = true;
      aimEndpoint(e);
    }
    finishDrag();
  });
  window.addEventListener('pointercancel', e => {if (drag?.p === e.pointerId) finishDrag(true);});
  canvas.addEventListener('wheel', e => {
    e.preventDefault();
    if (drag) return;
    const rect = canvas.getBoundingClientRect();
    zoom(Math.exp(-Math.min(250, Math.max(-250, e.deltaY)) * .002),
         e.clientX - rect.left, e.clientY - rect.top);
  }, {passive: false});

  // Use the browser's clipboard events. Other apps get readable text and the
  // board gets a snapshot, including only connections internal to a selection.
  const clipboardType = 'application/x-flow-board-v1+json';
  function boardClipboard(e) {
    return e.clipboardData && !drag && !document.querySelector('dialog[open]') &&
      !e.target.closest('input,textarea,select,[contenteditable],#sheetMenu');
  }

  document.addEventListener('copy', e=>{
    if (!selection || !boardClipboard(e) || !window.getSelection().isCollapsed) return;
    const ids = selectedIds(), edge = selection.type==='edge';
    let nodes, links, text;
    if (edge) {
      const pair = graph.links[selection.i];
      // Endpoint geometry is enough to position bends. Never copy attached notes.
      nodes = pair.slice(0,2).map(id=>{
        const {x,y,title,shape} = node(id);
        return {id,x,y,title,shape};
      });
      links = [pair];
      text = pair[2] || nodes.map(n=>n.title).join(' → ');
    } else {
      nodes = graph.nodes.filter(n=>ids.has(n.id));
      links = graph.links.filter(included);
      text = nodes.map(n=>isSticky(n) ? n.note : n.title).join('\n');
    }
    e.clipboardData.setData('text/plain',text);
    e.clipboardData.setData(clipboardType,JSON.stringify({
      board:config.id,sheet:book.activeId,edge,nodes,links
    }));
    e.preventDefault();
    say(edge ? 'Arrow copied. Select two shapes to paste between them, or paste a parallel arrow.' :
      (nodes.length===1 ? 'Item copied.' : nodes.length+' items copied with their connections.'));
  });

  const shifted = (points,dx,dy)=>points.map(([x,y])=>[x+dx,y+dy]);
  function translateBends(pair,dx,dy) {
    if (pair[3]?.points) pair[3].points=shifted(pair[3].points,dx,dy);
  }
  function moveSelectedBends(dx,dy) {
    for (const pair of graph.links) if (included(pair)) translateBends(pair,dx,dy);
  }

  function pasteItems(clip, sameBoard, sameSheet) {
    const {nodes,links} = clip;
    if (!nodes.length || nodes.some(n=>Math.abs(n.x)>Number.MAX_SAFE_INTEGER || Math.abs(n.y)>Number.MAX_SAFE_INTEGER)) return false;
    const xs=nodes.map(n=>n.x), ys=nodes.map(n=>n.y);
    const x=(Math.min(...xs)+Math.max(...nodes.map(n=>n.x+itemWidth(n))))/2;
    const y=(Math.min(...ys)+Math.max(...nodes.map(n=>n.y+itemHeight(n))))/2;
    const cx=canvas.clientWidth/2, cy=canvas.clientHeight/2;
    const step=Math.max(24,Math.round(28/view.z));
    let dx=step, dy=step;
    if (!sameSheet || Math.abs(view.x+(x+dx)*view.z-cx)>cx || Math.abs(view.y+(y+dy)*view.z-cy)>cy) {
      dx=Math.round((cx-view.x)/view.z-x);
      dy=Math.round((cy-view.y)/view.z-y);
    }
    // Repeated pastes should never stack on the exact same coordinates.
    const occupied=new Set(graph.nodes.map(n=>n.x+','+n.y));
    while (nodes.some(n=>occupied.has((n.x+dx)+','+(n.y+dy)))) { dx+=step; dy+=step; }
    const ids=new Map();
    for (const n of nodes) {
      ids.set(n.id,uid());
      n.id=ids.get(n.id);
      n.x+=dx; n.y+=dy;
      if (!sameBoard || n.sheetId===book.activeId || !sheetById(n.sheetId)) delete n.sheetId;
    }
    for (const pair of links) {
      pair[0]=ids.get(pair[0]);
      pair[1]=ids.get(pair[1]);
      translateBends(pair,dx,dy);
    }
    remember();
    graph.nodes.push(...nodes);
    graph.links.push(...links);
    selection={type:'nodes',ids:new Set(ids.values())};
    if (Math.abs(view.x+(x+dx)*view.z-cx)>cx || Math.abs(view.y+(y+dy)*view.z-cy)>cy) {
      view.x=cx-(x+dx)*view.z;
      view.y=cy-(y+dy)*view.z;
      applyView();
    }
    return true;
  }

  function pasteArrow(clip, sameSheet) {
    if (clip.links.length!==1 || clip.nodes.length!==2) return false;
    const pair=clip.links[0], [source,target]=clip.nodes;
    const chosen=Array.from(selectedIds(),node);
    const [a,b]=chosen.length===2 ? chosen : sameSheet ? [node(pair[0]),node(pair[1])] : [];
    if (!isFlowShape(a) || !isFlowShape(b) || a===b) {
      say('Select the start shape, Shift-click the destination, then paste the arrow again.');
      return false;
    }
    pair[0]=a.id; pair[1]=b.id;
    translateBends(pair,(a.x+b.x-source.x-target.x)/2,(a.y+b.y-source.y-target.y)/2);
    const parallel=graph.links.filter(([x,y])=>x===a.id && y===b.id).length;
    if (parallel) {
      // Give the new arrow its own handle, even when the original is straight.
      const dx=b.x-a.x, dy=b.y-a.y, length=Math.hypot(dx,dy);
      const shift=40*Math.ceil(parallel/2)*(parallel%2 ? 1 : -1);
      pair[2] ??= '';
      const pins=pair[3] ??= {};
      if (!pins.points?.length) pins.points=[[(a.x+b.x+width)/2,(a.y+b.y+height)/2]];
      translateBends(pair,length ? -dy/length*shift : shift,length ? dx/length*shift : shift);
    }
    remember();
    selection={type:'edge',i:graph.links.push(pair)-1};
    return true;
  }

  document.addEventListener('paste', e=>{
    if (e.clipboardData?.files.length && !drag && !document.querySelector('dialog[open]')) {
      e.preventDefault();
      return addImages(Array.from(e.clipboardData.files));
    }
    if (!boardClipboard(e)) return;
    const data=e.clipboardData.getData(clipboardType);
    if (!data) {
      const text=e.clipboardData.getData('text/plain');
      if (!text.trim()) return;
      e.preventDefault();
      if (locked()) return say('This sheet is protected. Paste on an editable sheet.');
      return addNote(null,text);
    }
    e.preventDefault();
    if (locked()) return say('This sheet is protected. Paste on an editable sheet.');
    let raw, clip;
    try {
      raw=JSON.parse(data);
      clip=readGraph(raw);
    } catch {
      say('This clipboard selection could not be read.');
      return;
    }
    const sameBoard=raw.board===config.id, sameSheet=sameBoard && raw.sheet===book.activeId;
    if (!(raw.edge ? pasteArrow(clip,sameSheet) : pasteItems(clip,sameBoard,sameSheet))) return;
    panMode=false;
    setMode(false);
    draw();
    canvas.focus({preventScroll:true});
    persist();
  });

  function remove() {
    if (!selection || locked()) return;
    remember();
    if (selection.type === 'nodes') {
      const ids = selectedIds();
      graph.nodes = graph.nodes.filter(n => !ids.has(n.id));
      graph.links = graph.links.filter(([a,b]) => !ids.has(a) && !ids.has(b));
    } else graph.links.splice(selection.i, 1);
    selection = null;
    setMode(false);
    draw();
    persist();
  }

  function undo() {
    if (!history.length) return;
    const restored = history.pop();
    const switchTab = restored.activeId !== book.activeId;
    if (switchTab) trail.length = 0;
    book = restored;
    activateSheet(switchTab);
    persist();
  }

  byId('add').onclick = () => editNode();
  byId('edit').onclick = () => {
    if (selectedIds().size>1) openStageMenu(0,0,byId('edit'),true);
    else if (selectedIds().size === 1) editNode(node(selectedIds().values().next().value));
    else if (selection?.type === 'edge') editArrow(selection.i);
  };
  byId('connect').onclick = () => {
    setMode(!connecting);
    say(connecting ? 'Choose a starting shape, then its destination. Escape cancels.' : 'Connection mode off.');
  };
  byId('pan').onclick = () => {
    setMode(false);
    panMode = !panMode;
    controls();
    say(panMode ? 'Pan tool. Drag to move the canvas. Choose Pan again to select shapes.' :
                  'Selection tool. Drag empty space to select shapes.');
  };
  byId('remove').onclick = remove;
  byId('undo').onclick = undo;
  byId('fit').onclick = () => fit();
  byId('more').onclick = () => zoom(1.2);
  byId('less').onclick = () => zoom(1 / 1.2);
  document.addEventListener('keydown', e => {
    if (e.defaultPrevented || document.querySelector('dialog[open]')) return;
    if (e.key === 'Escape') {
      finishDrag(true);
      selection = null;
      panMode = false;
      setMode(false);
      draw();
    } else if (drag) return;
    else if (e.key.toLowerCase()==='n' && !e.ctrlKey && !e.metaKey && !e.altKey && !e.repeat && !locked()) {
      e.preventDefault();
      addNote();
    }
    else if (e.code === 'Space' && !e.ctrlKey && !e.metaKey && !e.altKey &&
             (e.target === document.body || e.target === canvas ||
             (canvas.matches(':hover') && !e.target.matches(':focus-visible')))) {
      e.preventDefault();
      spaceHeld = true;
      controls();
    } else if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'a') {
      e.preventDefault();
      selectNodes(new Set(graph.nodes.map(n => n.id)));
      say(selectedIds().size + ' shapes selected.');
    } else if (!locked() && selectedIds().size && canvas.contains(document.activeElement) &&
               ['ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown'].includes(e.key)) {
      e.preventDefault();
      const step = e.shiftKey ? 10 : 1;
      const dx = e.key === 'ArrowLeft' ? -step : e.key === 'ArrowRight' ? step : 0;
      const dy = e.key === 'ArrowUp' ? -step : e.key === 'ArrowDown' ? step : 0;
      remember();
      moveSelectedBends(dx,dy);
      for (const card of byId('cards').children) {
        if (!selectedIds().has(card.dataset.id)) continue;
        const n = node(card.dataset.id);
        n.x += dx; n.y += dy;
        card.style.left = n.x + 'px'; card.style.top = n.y + 'px';
      }
      drawArrows();
      persist();
    } else if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'z') {
      e.preventDefault();
      undo();
    } else if (e.key === 'Delete' || e.key === 'Backspace') {
      e.preventDefault();
      remove();
    }
  });
  window.addEventListener('keyup', e => {
    if (e.code === 'Space' && spaceHeld) { spaceHeld = false; controls(); }
  });
  window.addEventListener('blur', () => { spaceHeld = false; finishDrag(true); controls(); });

  // Views and in-progress gestures belong to a sheet; the graph, order and tab
  // settings travel together through autosave, exports and Undo.
  function activateSheet(moveCamera) {
    graph = sheets.current(book).graph;
    selection = null;
    connecting = false;
    from = fromSide = editing = placement = null;
    clearPreview();
    draw();
    if (moveCamera) {
      if (cameras.has(book.activeId)) { view = {...cameras.get(book.activeId)}; applyView(); }
      else fit();
    }
    refreshTabs();
    if (repo) window.history.replaceState(null,'','#'+book.activeId);
  }

  byId('sheetBack').onclick = () => {
    const parent = sheetById(trail.pop());
    if (parent) sheetAction(parent.hidden ? 'show' : 'select', parent.id, null, true);
  };

  function sheetAction(action, id, value, drilling = false) {
    if (action === 'exportSheet') {
      const s = book.sheets.find(item => item.id === id);
      if (!s) return false;
      saveCopy({version: 2, activeId: id, sheets: [{...s, hidden: false}]}, s.name);
      return true;
    }
    if (drag) finishDrag(true);
    const oldId = book.activeId;
    const previous = action === 'select' ? null : snapshot();
    if (!sheets.change(book, action, id, value)) return false;
    if (!drilling && (oldId !== book.activeId || action === 'delete' || action === 'hide')) trail.length = 0;
    if (action !== 'select') {
      remember(previous);
    }
    if (book.activeId !== oldId) cameras.set(oldId, {...view});
    activateSheet(book.activeId !== oldId);
    // Looking at another sheet is a private navigation choice.
    if (!repo || action !== 'select') persist();
    return true;
  }

  function saveCopy(content = book, title = config.title) {
    const clone = shell.cloneNode(true);
    const body = clone.querySelector('body');
    const seed = document.createElement('script');
    seed.id = 'initial';
    seed.type = 'application/json';
    const copy = {id: uid(), title, subtitle: config.subtitle, ...content};
    // Raw-text script tags require escaping '<' even when their type is JSON.
    seed.textContent = JSON.stringify(copy).replace(/</g, '\\u003c');
    const script = document.createElement('script');
    script.textContent = 'window.flowSheets = ' + window.flowSheets.toString() + ';\n' +
      'window.mountSheetTabs = ' + window.mountSheetTabs.toString() + ';\n(' + startFlowBoard.toString() +
      ')(JSON.parse(document.getElementById("initial").textContent));';
    body.append(seed, script);

    const file = new Blob(['<!doctype html>\n', clone.outerHTML], {type: 'text/html;charset=utf-8'});
    const url = URL.createObjectURL(file);
    const download = document.createElement('a');
    download.href = url;
    const name = title.replace(/[\\/:*?"<>|]/g, '-').trim() || 'flowchart';
    download.download = name + '-' + new Date().toISOString().slice(0, 10) + '.html';
    document.body.append(download);
    download.click();
    download.remove();
    setTimeout(() => URL.revokeObjectURL(url), 10000);
    say('Portable copy created. Open the saved HTML to continue editing.');
  }

  byId('save').onclick = () => saveCopy();
  byId('import').onclick = () => byId('importFile').click();
  byId('importFile').onchange = async event => {
    const file = event.target.files[0];
    event.target.value = '';
    if (!file) return;
    try {
      const text = await file.text();
      let data;
      if (/\.json$/i.test(file.name) || file.type === 'application/json') {
        data = JSON.parse(text);
        if (!Array.isArray(data?.sheets)) throw new Error('Choose a JSON workbook backup.');
      } else {
        const template = document.createElement('template');
        template.innerHTML = text;
        const initial = template.content.querySelector('script#initial[type="application/json"]');
        if (!initial) throw new Error('Choose an HTML copy or a JSON workbook backup.');
        data = JSON.parse(initial.textContent);
      }
      const imported = sheets.read(data);
      remember();
      if (repo) {
        cameras.set(book.activeId, {...view});
        sheets.append(book, imported);
      } else {
        cameras.clear();
        book = imported;
      }
      trail.length = 0;
      activateSheet(true);
      persist();
      say(repo ? 'Sheets added. Undo removes this import.' : 'Copy imported. Undo restores your previous layout. Use Save a copy for a backup.');
    } catch (error) {
      say('Could not import this copy. ' + error.message);
    }
  };

  function openLinkedSheet() {
    const linked = sheetById(location.hash.slice(1));
    if (!linked || linked.hidden) return;
    sheetAction('select',linked.id);
    if (!repo) window.history.replaceState(null,'',location.href.split('#')[0]);
  }
  if (preview) {
    // A preview is a reader. Never select a tab in the user's saved workbook.
    function showSheet() {
      const target = sheetById(requestedSheet);
      if (!target || !target.graph.nodes.length) {
        graph = {nodes:[],links:[]};
        byId('empty').textContent = target ? 'Empty sheet' : 'This sheet is missing from the saved board.';
      } else {
        book.activeId = target.id;
        graph = target.graph;
      }
      draw();
      fit();
    }
    setTheme(new URLSearchParams(location.search).get('theme')==='day' ? 'day' : 'night');
    showSheet();
    new ResizeObserver(fit).observe(canvas);
    if (repo) {
      repo.watch({busy:()=>false, apply:next=>{ book=next; showSheet(); }});
      return;
    }
    document.addEventListener('visibilitychange', async () => {
      if (document.hidden || blocked) return;
      try {
        const saved = await readDraft();
        if (!saved || saved.revision === revision) return;
        book = readSavedBook(saved);
        revision = saved.revision;
        showSheet();
      } catch { /* Retain the last valid diagram if storage becomes unavailable. */ }
    });
    return;
  }
  refreshTabs = window.mountSheetTabs(byId('sheetBar'), {read: () => book, action: sheetAction});
  refreshTabs();
  draw();
  fit();
  if (location.hash) openLinkedSheet();
  window.addEventListener('hashchange',openLinkedSheet);

  if (repo) repo.watch({
    busy: () => drag || connecting || pinch || document.querySelector(
      'dialog[open], .sticky textarea:focus, .sheet-tab-group.dragging, #sheetMenu:not([hidden]), #stageMenu:not([hidden])'),
    apply(next) {
      const current = next.sheets.find(s=>s.id===book.activeId && !s.hidden);
      if (current) next.activeId = current.id;
      // Old undo snapshots contain the entire previous workbook. Replaying one
      // after a remote edit would silently roll back the other person's work.
      history.length = 0;
      trail.length = 0;
      book = next;
      activateSheet(!current);
    }
  });
};
