(() => {
  const el = id => document.getElementById(id);
  const viewport = el('viewport'), drawing = el('drawing'), source = el('sourceCode');
  const status = el('status'), error = el('error'), full = el('full');
  if (location.protocol === 'file:') {
    status.textContent = 'Local file';
    error.hidden = false;
    const link = document.createElement('a');
    link.href = 'http://127.0.0.1:4327/app/mermaid.html';
    link.textContent = 'Open the live Mermaid board';
    error.append(link, ' to follow changes to workflow/execution.mmd.');
    return;
  }

  mermaid.initialize({
    startOnLoad:false, securityLevel:'strict', suppressErrorRendering:true,
    theme:'base', fontFamily:'system-ui, sans-serif', themeVariables:{fontSize:'21px'},
    flowchart:{curve:'step', padding:8, rankSpacing:24, nodeSpacing:95, wrappingWidth:290}
  });

  // Keep the diagram centred unless the reader has chosen a particular view.
  let width = 0, height = 0, scale = 1, x = 0, y = 0, fitted = true;
  function paint() {
    drawing.style.transform = 'translate('+x+'px,'+y+'px) scale('+scale+')';
    el('zoom').value = Math.round(scale*100)+'%';
  }
  function fit() {
    if (!width) return;
    const w = viewport.clientWidth, h = viewport.clientHeight - (viewport.clientWidth < 810 ? 55 : 0);
    scale = Math.max(0.01,Math.min(2,(w-32)/width,(h-28)/height));
    x = (w-scale*width)/2;
    y = (h-scale*height)/2;
    fitted = true;
    paint();
  }
  function zoom(factor, cx=viewport.clientWidth/2, cy=viewport.clientHeight/2) {
    if (!width) return;
    const next = Math.min(6,Math.max(0.01,scale*factor));
    x = cx - (cx-x)*next/scale;
    y = cy - (cy-y)*next/scale;
    scale = next;
    fitted = false;
    paint();
  }
  // Selecting a stage should make its sources legible even on a large graph.
  const stageNodes = {
    frame:['frame','aims','limits','intent','behavior','impact','done'],
    research:['research','pstack'],plan:['boundaries','design','architect','split','lanes'],
    build:['baseline','work','copies','integrate'],verify:['verify','proof','independent','fix','deliver','blocked'],
    support:['skillNote','discovery','checkpoint','pickup','same','handover','guard','assignment','optionalRead','resume','restart']
  };
  function showStage() {
    if (!width || el('principles').hidden) return;
    const keys=stageNodes[el('principleStage').value] || [];
    const boxes=keys.map(key=>drawing.querySelector('.node[data-id="'+key+'"],.node[id^="flowchart-'+key+'-"]')?.getBoundingClientRect()).filter(Boolean);
    if (!boxes.length) return;
    const v=viewport.getBoundingClientRect(),w=v.width,h=v.height-52;
    const left=Math.min(...boxes.map(b=>b.left)),right=Math.max(...boxes.map(b=>b.right));
    const top=Math.min(...boxes.map(b=>b.top)),bottom=Math.max(...boxes.map(b=>b.bottom));
    if (w<50 || h<50) return;
    const factor=Math.min(1.45/scale,(w-36)/(right-left),(h-32)/(bottom-top));
    x=w/2+factor*(x+v.left-(left+right)/2);
    y=h/2+factor*(y+v.top-(top+bottom)/2);
    scale*=factor;
    fitted=false;
    paint();
  }
  window.addEventListener('principles-view',()=>el('principles').hidden ? fit() : showStage());
  el('fit').onclick = fit;
  el('zoomIn').onclick = () => zoom(1.2);
  el('zoomOut').onclick = () => zoom(1/1.2);
  new ResizeObserver(()=>{ if (fitted) fit(); }).observe(viewport);
  viewport.onwheel = e => {
    e.preventDefault();
    const r = viewport.getBoundingClientRect();
    zoom(Math.exp(-Math.max(-180,Math.min(180,e.deltaY))*0.002),e.clientX-r.x,e.clientY-r.y);
  };
  const pointers = new Map();
  function geometry() {
    const [a,b=a] = pointers.values(), r = viewport.getBoundingClientRect();
    return {x:(a.clientX+b.clientX)/2-r.x,y:(a.clientY+b.clientY)/2-r.y,
      span:Math.hypot(a.clientX-b.clientX,a.clientY-b.clientY)};
  }
  viewport.onpointerdown = e => {
    if (e.button !== 0 || pointers.size >= 2) return;
    viewport.setPointerCapture(e.pointerId);
    pointers.set(e.pointerId,e);
  };
  viewport.onpointermove = e => {
    if (!pointers.has(e.pointerId)) return;
    const from = geometry();
    pointers.set(e.pointerId,e);
    const to = geometry();
    x += to.x-from.x;
    y += to.y-from.y;
    zoom(from.span && to.span ? to.span/from.span : 1,to.x,to.y);
  };
  viewport.onlostpointercapture = e => pointers.delete(e.pointerId);
  document.addEventListener('keydown',e=>{
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    if (e.key==='0') fit();
    else if (e.key==='=' || e.key==='+') zoom(1.2);
    else if (e.key==='-') zoom(1/1.2);
  });
  full.hidden = !document.fullscreenEnabled;
  full.onclick = async () => {
    if (document.fullscreenElement) await document.exitFullscreen();
    else await el('board').requestFullscreen();
  };
  document.onfullscreenchange = () => {
    full.title = document.fullscreenElement ? 'Exit full screen' : 'Full screen';
    full.setAttribute('aria-label',full.title);
    fit();
  };
  el('sourceToggle').onclick = () => {
    const panel = el('source');
    panel.hidden = !panel.hidden;
    el('sourceToggle').setAttribute('aria-expanded',String(!panel.hidden));
  };
  el('copy').onclick = async () => {
    try {
      await navigator.clipboard.writeText(source.textContent);
      el('copy').textContent = 'Copied';
    } catch {
      window.getSelection().selectAllChildren(source);
      el('copy').textContent = 'Text selected';
    }
    setTimeout(()=>el('copy').textContent='Copy',1800);
  };

  let revision, reading = false, parseError = '';
  function report(message) {
    error.hidden = !message;
    error.textContent = message;
    status.textContent = message ? 'Preview paused' : 'Live';
    status.classList.toggle('warning',!!message);
  }
  async function poll() {
    if (reading || document.hidden) return;
    reading = true;
    try {
      const res = await fetch('/api/mermaid',{cache:'no-store',signal:AbortSignal.timeout(8000),
        headers:revision ? {'If-None-Match':revision} : {}});
      if (res.status===304) {
        if (error.textContent!==parseError) report(parseError);
        return;
      }
      if (!res.ok) throw Error();
      const code = await res.text();
      revision = res.headers.get('etag');
      source.textContent = code;
      // Render off the canvas so a half-written file can't remove the last good graph.
      try {
        const result = await mermaid.render('execution',code);
        const template = document.createElement('template');
        template.innerHTML = result.svg;
        const svg = template.content.querySelector('svg');
        const box = svg.viewBox.baseVal;
        if (!box.width || !box.height) throw Error('Empty drawing');
        if (!fitted) {
          x += (width-box.width)*scale/2;
          y += (height-box.height)*scale/2;
        }
        width = box.width;
        height = box.height;
        svg.style.width = width+'px';
        svg.style.height = height+'px';
        svg.style.maxWidth = 'none';
        const firstDraw = !drawing.firstElementChild;
        drawing.replaceChildren(svg);
        if (fitted) fit(); else paint();
        if (firstDraw) showStage();
        parseError = '';
      } catch (e) {
        parseError = 'Check execution.mmd. ' + e.message.slice(0,155);
      }
      report(parseError);
    } catch {
      report('Cannot read workflow/execution.mmd. Retrying automatically.');
    } finally {
      reading = false;
    }
  }
  setInterval(poll,1200);
  document.addEventListener('visibilitychange',poll);
  poll();
})();
