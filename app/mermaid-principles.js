import {groups, sourceFrom} from './workflow-principles.js';

const el = id => document.getElementById(id);
const toggle = el('principlesToggle'), panel = el('principles');
const stage = el('principleStage'), list = el('principleList');
const sourceToggle = el('sourceToggle');

function entry(key) {
  const {author, title, passage} = sourceFrom(window.lessons, key);
  const item = document.createElement('li');
  const byline = document.createElement('span');
  const link = document.createElement('a');
  const summary = document.createElement('p');
  byline.textContent = author;
  link.textContent = title;
  link.href = 'notes.html#' + key;
  link.dataset.note = key;
  summary.textContent = passage;
  item.append(byline, link, summary);
  return item;
}

function show(open) {
  if (open) {
    if (!el('source').hidden) sourceToggle.click();
    const keys = groups[stage.value];
    list.replaceChildren(...keys.map(entry));
    list.scrollTop = 0;
    el('principleCount').textContent = keys.length + (keys.length === 1 ? ' note' : ' notes');
    el('researchNote').hidden = stage.value !== 'research';
  }
  panel.hidden = !open;
  toggle.setAttribute('aria-expanded', String(open));
  window.dispatchEvent(new Event('principles-view'));
}

function choose(open) {
  show(open);
  const url = new URL(location.href);
  url.hash = open ? stage.value : '';
  history.replaceState(history.state, '', url);
}

function followLink() {
  const key = location.hash.slice(1);
  const open = Object.hasOwn(groups, key);
  if (open) stage.value = key;
  show(open);
}

toggle.addEventListener('click', () => {
  choose(panel.hidden);
  if (!panel.hidden) stage.focus({preventScroll:true});
});
sourceToggle.addEventListener('click', () => {
  if (!panel.hidden) choose(false);
});
stage.addEventListener('change', () => choose(true));
panel.addEventListener('keydown', event => {
  if (event.key === 'Escape') {
    choose(false);
    toggle.focus();
  }
});
window.addEventListener('hashchange', followLink);
if (location.protocol !== 'file:') {
  toggle.hidden = false;
  followLink();
}
