// Read the app's actual lesson data from this installation, never the target repo.
import {readFileSync} from 'node:fs';
import {runInNewContext} from 'node:vm';
import {groups,sourceFrom} from '../app/workflow-principles.js';
export {groups};

const window = {};
for (const name of ['lessons-talks','lessons-design','lessons-articles','lessons-vibe','lessons']) {
  const source = new URL('../app/' + name + '.js', import.meta.url);
  runInNewContext(readFileSync(source,'utf8'), {window}, {filename:source.pathname});
}

export const source = key => sourceFrom(window.lessons,key);

export function notes(stage) {
  return groups[stage].map(source).map(n =>
    '['+n.key+'] '+n.author+' · '+n.title+' — '+n.passage).join('\n');
}

// Fold both YAML block styles into a one-line preview from a complete header.
function description(bytes) {
  const [prefix,header,body] = bytes.subarray(0,2048).toString().split(/^---[ \t]*\r?$/m,3);
  if (prefix.trim() || body===undefined || header.includes('\0')) return '';
  const lines = header.split(/\r?\n/);
  const start = lines.findIndex(line=>line.startsWith('description:'));
  if (start<0) return '';
  const value = lines[start].slice('description:'.length).trim();
  if (!/^[>|]/.test(value)) return value.slice(0,240);
  if (!/^[>|](?:[+-]?[1-9]?|[1-9][+-])(?:[ \t]+#.*)?$/.test(value)) return '';
  const parts = [];
  for (const line of lines.slice(start+1)) {
    if (/^\S/.test(line)) break;
    if (line.trim()) parts.push(line.trim());
  }
  return parts.join(' ').slice(0,240);
}

// skills/discovery. Full instructions stay in the source until requested.
export function index(files) {
  const entries = [];
  for (const [path, bytes] of files) {
    if (path !== 'SKILL.md' && !path.endsWith('/SKILL.md')) continue;
    entries.push([path,description(bytes)]);
    if (entries.length===60) break;
  }
  return [
    files.has('AGENTS.md') ? 'Project index, AGENTS.md\n'+files.get('AGENTS.md').subarray(0,8192).toString() : '',
    entries.length ? 'Skills available via read_file. '+JSON.stringify(entries) : '',
  ].filter(Boolean).join('\n');
}
