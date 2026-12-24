// One writer at a time. The file's ETag is the revision the editor actually read.
window.repoBoard = function repoBoard(endpoint, {decode, state, preview}) {
  const byId = id => document.getElementById(id);
  const latest = byId('loadLatest');
  const dialog = byId('discardDialog');
  const interval = 1200;
  let revision, draft, timer, reading = false, writing = false, conflict = false;

  function report(label, message = '') {
    state(label, !!message);
    byId('saveState').title = label === 'Update waiting' ?
      'Finish editing or click the canvas to see the latest board' : 'Live sync with workflow/board.json on this computer';
    byId('syncMessage').textContent = message;
    byId('syncNotice').hidden = !message;
    latest.hidden = !conflict;
  }
  function saved() {
    report('Saved to repo');
  }
  async function request(options) {
    const res = await fetch(endpoint, {mode:'same-origin', cache:'no-store',
      signal:AbortSignal.timeout(15000), ...options});
    if (!res.ok && res.status !== 304 && res.status !== 412) {
      const detail = await res.json().catch(()=>null);
      const error = new Error(detail?.error || 'Board unavailable.');
      error.status = res.status;
      throw error;
    }
    return res;
  }
  async function read(tag) {
    const res = await request({headers:tag ? {'If-None-Match':tag} : {}});
    if (res.status === 304) return;
    const next = res.headers.get('etag');
    if (!next || !res.ok) throw Error('Missing revision.');
    return {revision:next, book:decode(await res.json())};
  }
  function unavailable(error) {
    const message = error.status ? error.message : 'Cannot reach the local board server.';
    report(draft ? 'Unsaved' : 'Sync paused', message + ' Retrying automatically.');
  }
  async function open() {
    // Never make an offline starter editable in place of a missing repo file.
    while (true) {
      try {
        const initial = await read();
        revision = initial.revision;
        saved();
        return initial.book;
      } catch (error) {
        unavailable(error);
        await new Promise(resolve=>setTimeout(resolve,interval));
      }
    }
  }

  function schedule(delay) {
    if (!timer && !writing && !conflict) timer = setTimeout(write,delay);
  }
  function queue(book) {
    draft = book;
    if (conflict) return;
    report('Saving…');
    schedule(160);
  }
  async function write() {
    timer = null;
    const sending = draft;
    writing = true;
    try {
      const res = await request({method:'PUT', body:JSON.stringify(sending),
        headers:{'Content-Type':'application/json','If-Match':revision}});
      if (res.status === 412) {
        conflict = true;
        report('Edit conflict','The file changed before this tab could save. Choose Save a copy to keep your edits, then load the latest board.');
        return;
      }
      const tag = res.headers.get('etag');
      if (!tag) throw Error('Missing revision.');
      revision = tag;
      if (draft === sending) {
        draft = null;
        saved();
      }
    } catch (error) {
      if (error.status === 413 || error.status === 422) {
        report('Unsaved',error.message + ' Undo the edit or save a copy.');
      } else {
        unavailable(error);
        timer = setTimeout(write,interval);
      }
    } finally {
      writing = false;
      if (draft !== sending && draft) schedule(100);
    }
  }

  function watch({busy, apply}) {
    async function poll() {
      if (reading || draft || document.hidden) return;
      reading = true;
      const base = revision;
      try {
        const incoming = await read(base);
        // A local change can start and finish while the GET is in flight.
        if (draft || revision !== base) return;
        if (incoming) {
          if (busy()) {
            // Avoid moving the canvas by inserting a banner during a gesture.
            report('Update waiting');
            return;
          }
          apply(incoming.book);
          revision = incoming.revision;
        }
        if (incoming || byId('saveState').textContent !== 'Saved to repo') saved();
      } catch (error) {
        if (!draft && revision === base) unavailable(error);
      } finally {
        reading = false;
      }
    }
    document.addEventListener('visibilitychange',poll);
    if (preview) return;
    setInterval(poll,interval);
    window.addEventListener('beforeunload',e=>{
      if (draft) { e.preventDefault(); e.returnValue = true; }
    });
    latest.onclick = () => dialog.showModal();
    const confirm = byId('confirmLatest');
    let attempt = 0;
    dialog.onclose = () => { attempt++; confirm.disabled = false; };
    confirm.onclick = async () => {
      const load = ++attempt;
      confirm.disabled = true;
      try {
        const incoming = await read();
        if (!dialog.open || load !== attempt) return;
        apply(incoming.book);
        revision = incoming.revision;
        draft = null;
        conflict = false;
        saved();
      } catch {
        if (load === attempt) report('Edit conflict','Could not load the latest board. Your edits are still here. Try again or save a copy.');
      } finally {
        if (load === attempt) dialog.close();
      }
    };
  }
  return {open, queue, watch};
};
