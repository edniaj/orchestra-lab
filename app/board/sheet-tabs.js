// This function is also included in saved HTML copies. It operates on sheet
// metadata and actions only. The editor owns graphs, history and persistence.
window.mountSheetTabs = function mountSheetTabs(container, bindings) {
  'use strict';
  const doc = container.ownerDocument;
  const win = doc.defaultView;
  const element = tag => doc.createElement(tag);
  const button = (text, label) => {
    const el = element('button');
    el.type = 'button';
    el.textContent = text;
    if (label) { el.setAttribute('aria-label', label); el.title = label; }
    return el;
  };
  const state = () => bindings.read();
  const colors = [
    ['None', ''], ['Blue', '#5684ac'], ['Green', '#4c916e'], ['Amber', '#c69746'],
    ['Rose', '#be777c'], ['Purple', '#9478b6'], ['Teal', '#539a9b']
  ];
  const add = button('+', 'Add sheet'), list = button('☰', 'All sheets');
  add.id = 'sheetAdd'; list.id = 'sheetList';
  add.className = list.className = 'sheet-tool';
  const tabs = element('div');
  tabs.id = 'sheetTabs'; tabs.className = 'sheet-tabs';
  tabs.setAttribute('role','tablist'); tabs.setAttribute('aria-label','Sheets');
  const menu = element('div');
  menu.id = 'sheetMenu'; menu.className = 'sheet-menu'; menu.hidden = true;
  menu.setAttribute('role','menu');
  const dialog = element('dialog'), form = element('form'), heading = element('h2');
  const label = element('label'), input = element('input'), description = element('p');
  const actions = element('div'), cancel = button('Cancel'), accept = button('Apply');
  dialog.id = 'sheetDialog'; heading.id = 'sheetDialogTitle'; dialog.setAttribute('aria-labelledby', heading.id);
  label.textContent = 'Sheet name'; input.id = 'sheetName'; input.maxLength = 64; label.append(input);
  actions.className = 'actions'; accept.id = 'sheetAccept'; accept.type = 'submit';
  actions.append(cancel,accept); form.append(heading,label,description,actions); dialog.append(form);
  container.replaceChildren(add,list,tabs,menu,dialog);

  const popupAttrs = b => {
    b.setAttribute('aria-haspopup','menu'); b.setAttribute('aria-controls',menu.id);
    b.setAttribute('aria-expanded','false');
  };
  popupAttrs(list);
  let trigger = null, prompt = null, signature = '';
  function activeTab() { return tabs.querySelector('[aria-selected="true"]'); }
  function focusTab() {
    const t = activeTab();
    if (t) { t.focus({preventScroll:true}); reveal(t.parentElement); }
  }
  function reveal(group) {
    const outer = tabs.getBoundingClientRect(), inner = group.getBoundingClientRect();
    if (inner.left < outer.left) tabs.scrollLeft += inner.left-outer.left;
    else if (inner.right > outer.right) tabs.scrollLeft += inner.right-outer.right;
  }
  function dismiss(restore = false) {
    const prev = trigger;
    menu.hidden = true; menu.replaceChildren(); trigger = null;
    prev?.setAttribute('aria-expanded','false');
    if (restore && prev?.isConnected) prev.focus({preventScroll:true});
  }
  function perform(type, id, value) {
    dismiss();
    if (bindings.action(type, id, value) === false) return false;
    refresh(); focusTab();
    return true;
  }

  function openMenu(anchor, caption) {
    dismiss(); trigger = anchor;
    anchor.setAttribute('aria-expanded','true'); menu.setAttribute('aria-label',caption);
    menu.hidden = false;
  }
  function item(name, run, disabled = false) {
    const b = button(name);
    b.setAttribute('role','menuitem'); b.tabIndex = -1; b.disabled = disabled;
    b.onclick = run; menu.append(b);
    return b;
  }
  function placeMenu() {
    if (!trigger || menu.hidden) return;
    const a = trigger.getBoundingClientRect(), gap = 5;
    menu.style.left = '0px'; menu.style.top = '0px';
    const m = menu.getBoundingClientRect();
    menu.style.left = Math.max(gap,Math.min(a.left,win.innerWidth-m.width-gap))+'px';
    menu.style.top = Math.max(gap,a.top-m.height-gap)+'px';
  }
  function finishMenu() {
    placeMenu();
    menu.querySelector('button:not(:disabled)')?.focus({preventScroll:true});
  }
  function ask(type,sheet) {
    dismiss(); prompt = {type, id:sheet.id};
    const rename = type === 'rename';
    heading.textContent = rename ? 'Rename sheet' : 'Delete sheet?';
    label.hidden = !rename; input.disabled = !rename; input.required = rename;
    input.value = sheet.name; input.setCustomValidity('');
    description.hidden = rename;
    description.textContent = rename ? '' : 'Remove “'+sheet.name+'” and its diagram from this board?';
    accept.textContent = rename ? 'Rename' : 'Delete'; dialog.showModal();
    if (rename) { input.focus(); input.select(); } else cancel.focus();
  }
  form.onsubmit = event => {
    event.preventDefault();
    if (!prompt) return;
    const {type,id} = prompt, val = input.value.trim();
    if (type === 'rename' && (!val || state().sheets.some(s => s.id!==id && s.name.toLowerCase()===val.toLowerCase()))) {
      input.setCustomValidity(val ? 'A sheet already uses this name.' : 'Enter a sheet name.');
      input.reportValidity(); return;
    }
    if (bindings.action(type,id,type==='rename' ? val : undefined) === false) {
      if (type==='rename') { input.setCustomValidity('Choose a different sheet name.'); input.reportValidity(); }
      return;
    }
    dialog.close(); refresh(); focusTab();
  };
  input.oninput = () => input.setCustomValidity('');
  cancel.onclick = () => dialog.close();
  dialog.onclose = () => { prompt = null; focusTab(); };

  function settings(anchor,id) {
    const {sheets} = state(), visible = sheets.filter(s=>!s.hidden);
    const index = visible.findIndex(s=>s.id===id), sheet = visible[index];
    if (!sheet) return;
    const last = visible.length === 1;
    openMenu(anchor,'Sheet settings');
    item('Rename',()=>ask('rename',sheet));
    item('Duplicate',()=>perform('duplicate',id));
    item('Save sheet copy…',()=>perform('exportSheet',id));
    item('Change color',()=>{
      openMenu(anchor,'Sheet colors');
      for (const [name,color] of colors) {
        const choice = item(name,()=>perform('color',id,color)), swatch = element('span');
        swatch.className = 'sheet-swatch'; swatch.style.backgroundColor = color || 'transparent';
        choice.prepend(swatch);
      }
      finishMenu();
    });
    item(sheet.protected ? 'Unprotect sheet' : 'Protect sheet',()=>perform('protect',id));
    item('Hide',()=>perform('hide',id),last);
    item('Move left',()=>perform('left',id),index===0);
    item('Move right',()=>perform('right',id),index===visible.length-1);
    item('Delete',()=>ask('delete',sheet),last || !!sheet.protected);
    finishMenu();
  }

  add.onclick = () => perform('add');
  list.onclick = () => {
    if (trigger === list) { dismiss(true); return; }
    openMenu(list,'All sheets');
    const {sheets,activeId} = state();
    for (const s of sheets) {
      const name = s.hidden ? 'Show '+s.name : s.name;
      const b = item(name,()=>perform(s.hidden?'show':'select',s.id));
      if (s.id===activeId) b.setAttribute('aria-current','true');
    }
    finishMenu();
  };
  menu.onkeydown = event => {
    const choices = Array.from(menu.querySelectorAll('button:not(:disabled)'));
    const index = choices.indexOf(doc.activeElement);
    let to;
    if (event.key==='ArrowDown') to=(index+1)%choices.length;
    if (event.key==='ArrowUp') to=(index+choices.length-1)%choices.length;
    if (event.key==='Home') to=0;
    if (event.key==='End') to=choices.length-1;
    if (event.key==='Escape') { event.preventDefault(); dismiss(true); return; }
    if (event.key==='Tab') { dismiss(true); return; }
    if (to!=null && choices[to]) { event.preventDefault(); choices[to].focus(); }
  };
  // Keep canvas shortcuts (Delete, Space and arrow keys) out of all sheet controls.
  container.addEventListener('keydown', e=>{
    if (e.key.toLowerCase()==='n' && !dialog.open && menu.hidden && !moving) return;
    e.stopPropagation();
  });
  doc.addEventListener('pointerdown', e=>{
    if (!menu.hidden && !menu.contains(e.target) && e.target !== trigger) dismiss();
  },true);
  doc.addEventListener('focusin',e=>{
    if (!menu.hidden && !menu.contains(e.target) && e.target !== trigger) dismiss();
  });
  win.addEventListener('resize',placeMenu);
  tabs.addEventListener('scroll',placeMenu,{passive:true});

  // Preview the insertion slot without moving the captured tab in the DOM.
  let moving = null;
  function preview() {
    const {group, x, start, scroll, index, maxScroll} = moving;
    const rect = tabs.getBoundingClientRect();
    const step = x < rect.left+24 ? -10 : x > rect.right-24 ? 10 : 0;
    if (step) tabs.scrollLeft = Math.min(maxScroll,tabs.scrollLeft+step);
    group.style.transform = 'translateX('+(x-start+tabs.scrollLeft-scroll)+'px)';
    moving.target = index;
    [...tabs.children].forEach((other,i)=>{
      other.classList.remove('insert-before','insert-after');
      if (other === group) return;
      const box = other.getBoundingClientRect();
      if (i < index && x < box.right-8) moving.target = Math.min(i,moving.target);
      if (i > index && x > box.left+8) moving.target = Math.max(i,moving.target);
    });
    if (moving.target !== index)
      tabs.children[moving.target].classList.add(moving.target < index ? 'insert-before' : 'insert-after');
    const canScroll = step < 0 ? tabs.scrollLeft > 0 : tabs.scrollLeft < maxScroll;
    moving.frame = step && canScroll ? win.requestAnimationFrame(preview) : 0;
  }
  function finish(commit) {
    if (!moving) return;
    const {group,tab,p,target,index,frame} = moving;
    moving = null;
    win.cancelAnimationFrame(frame);
    if (tab.hasPointerCapture(p)) tab.releasePointerCapture(p);
    if (target == null) return;
    group.style.transform = '';
    for (const el of tabs.children) el.classList.remove('dragging','insert-before','insert-after');
    if (commit && target !== index) perform('reorder',group.dataset.sheetId,target);
  }
  win.addEventListener('blur',()=>finish(false));
  container.addEventListener('keydown',e=>{ if (e.key==='Escape') finish(false); });

  function makeDraggable(tab,group,index) {
    let dragged = false;
    tab.onpointerdown = e=>{
      if (moving || e.button !== 0 || !e.isPrimary) return;
      dragged = false;
      moving = {tab,group,index,p:e.pointerId,start:e.clientX,scroll:tabs.scrollLeft,
                maxScroll:tabs.scrollWidth-tabs.clientWidth};
      tab.setPointerCapture(e.pointerId);
    };
    tab.onpointermove = e=>{
      if (moving?.p !== e.pointerId || (!dragged && Math.abs(e.clientX-moving.start)<5)) return;
      dragged = true;
      group.classList.add('dragging');
      moving.x = e.clientX;
      if (!moving.frame) preview();
    };
    tab.onpointerup = e=>{ if (moving?.p===e.pointerId) finish(true); };
    tab.onlostpointercapture = tab.onpointercancel = e=>{ if (moving?.p===e.pointerId) finish(false); };
    tab.onclick = e=>{ if (!dragged || e.detail===0) perform('select',group.dataset.sheetId); };
  }

  function refresh() {
    const {sheets,activeId} = state();
    // Graph edits can refresh the shell too. Do not discard focus or an open
    // menu when the tab metadata didn't change.
    const key = JSON.stringify([activeId,sheets.map(s=>[s.id,s.name,s.hidden,s.protected,s.color])]);
    if (key===signature) return;
    signature = key;
    const hadFocus = tabs.contains(doc.activeElement) || menu.contains(doc.activeElement);
    finish(false);
    dismiss(); tabs.replaceChildren();
    const visible = sheets.filter(s=>!s.hidden);
    for (const [i,s] of visible.entries()) {
      const group = element('div'), t = button(s.name), opts = button('▾','Sheet settings for '+s.name);
      group.className = 'sheet-tab-group'+(s.id===activeId?' active':'');
      group.setAttribute('role','presentation'); group.dataset.sheetId = s.id;
      if (/^#[\da-f]{6}$/i.test(s.color)) group.style.setProperty('--tab-color',s.color);
      t.title = s.name+(s.protected?' (protected)':'')+' · Drag to reorder, double-click to rename';
      t.setAttribute('role','tab');
      t.setAttribute('aria-selected',String(s.id===activeId)); t.setAttribute('aria-controls','canvas');
      t.tabIndex = s.id===activeId?0:-1;
      opts.className = 'sheet-settings'; opts.dataset.sheetId = s.id; popupAttrs(opts);
      opts.tabIndex = s.id===activeId?0:-1;
      opts.onclick = () => trigger===opts ? dismiss(true) : settings(opts,s.id);
      group.oncontextmenu = e=>{e.preventDefault(); settings(opts,s.id);};
      makeDraggable(t,group,i);
      t.ondblclick = () => ask('rename',s);
      t.onkeydown = e=>{
        const next = {ArrowLeft:(i+visible.length-1)%visible.length,ArrowRight:(i+1)%visible.length,
                      Home:0,End:visible.length-1}[e.key];
        if (next!=null) { e.preventDefault(); perform('select',visible[next].id); }
        else if (e.key==='ArrowDown' || (e.key==='F10' && e.shiftKey)) {
          e.preventDefault(); settings(opts,s.id);
        }
      };
      if (s.protected) {
        const lock = element('span');
        lock.className = 'sheet-lock'; lock.textContent = '🔒'; lock.setAttribute('aria-hidden','true');
        t.prepend(lock); t.setAttribute('aria-label',s.name); t.setAttribute('aria-description','Protected sheet');
      }
      group.append(t,opts); tabs.append(group);
    }
    const selected = activeTab();
    if (selected) reveal(selected.parentElement);
    if (hadFocus) focusTab();
  }
  refresh();
  return refresh;
};
