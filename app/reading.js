{
  const form = document.querySelector('.lookup');
  const search = document.querySelector('#find');
  const count = form.querySelector('output');
  const items = [...document.querySelectorAll('.track > li')];
  const headings = [...document.querySelectorAll('main section')];
  const titles = items.map(item => item.textContent.toLowerCase().replace(/\s+/g, ' '));

  function filter() {
    const words = search.value.toLowerCase().trim().split(/\s+/);
    let visible = 0;
    items.forEach((item, index) => {
      item.hidden = !words.every(word => titles[index].includes(word));
      if (!item.hidden) visible++;
    });
    for (const heading of headings) {
      heading.hidden = !heading.querySelector('li:not([hidden])');
    }
    count.textContent = visible ? visible + ' of ' + items.length : 'No matches';
  }

  function revealDestination(hash) {
    const target = document.getElementById(hash.slice(1));
    if (!target || !target.closest('[hidden]')) return;
    search.value = '';
    filter();
    target.scrollIntoView();
  }

  function syncTag() {
    if (location.hash === '#workflow') search.value = '#workflow';
    else if (search.value === '#workflow') search.value = '';
    filter();
    revealDestination(location.hash);
  }
  search.addEventListener('input', () => {
    if (location.hash === '#workflow') history.replaceState(null, '', location.pathname + location.search);
    filter();
  });
  window.addEventListener('hashchange', syncTag);
  document.querySelector('.index').addEventListener('click', event => {
    const link = event.target.closest('a');
    if (link) revealDestination(link.hash);
  });
  form.hidden = false;
  syncTag();

  // Preserve the completion keys previously used on the Notes page.
  const prefix = 'project-orchestration.watch.';
  for (const box of document.querySelectorAll('.byline input')) {
    const key = prefix + box.id;
    try { box.checked = localStorage.getItem(key) === '1'; }
    catch { /* Browsers may disable storage on local pages. */ }
    box.addEventListener('change', () => {
      try { localStorage.setItem(key, box.checked ? '1' : '0'); }
      catch { document.querySelector('footer').textContent = 'Check marks last only while this page is open.'; }
    });
  }
  window.addEventListener('storage', event => {
    if (!event.key?.startsWith(prefix)) return;
    const box = document.getElementById(event.key.slice(prefix.length));
    if (box?.type === 'checkbox') box.checked = event.newValue === '1';
  });
}
