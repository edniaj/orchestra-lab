// Offline projection of cursor/plugins' scripts/generate-pstack-harness-trees.mjs
// at the same revision as vendor/pstack. The output lock comes from the public
// harness/pstack/claude-code Git tree, independently of this transformation.
import {createHash} from 'node:crypto';
import {mkdir, readFile, writeFile} from 'node:fs/promises';
import {dirname, isAbsolute, join} from 'node:path';
import source from '../../vendor/pstack.lock.json' with {type: 'json'};
import target from './claude-pack.lock.json' with {type: 'json'};

const vendor = new URL('../../vendor/pstack/', import.meta.url);
const adapter = 'In Claude Code, read [the Claude Code adapter](../../docs/harness/claude-code.md) once per session before you follow this skill. It maps the Cursor names in pstack skills to Claude Code.';
const link = 'https://github.com/cursor/plugins/';
const blob = bytes => createHash('sha1').update('blob '+bytes.length+'\0').update(bytes).digest('hex');

function render(path, bytes) {
  // Only affected skills get the upstream adapter notice after the heading.
  if (/^skills\/[^/]+\/SKILL\.md$/.test(path)) {
    return Buffer.from(bytes.toString().replace(/^(# .*)\n+/m, '$1\n\n'+adapter+'\n\n'));
  }
  // The Claude distribution omits Benny and links to those files upstream.
  if (path==='README.md' || path==='docs/guide/07-overnight.md') {
    return Buffer.from(bytes.toString()
      .replace('](./automations/benny/)', ']('+link+'tree/main/pstack/automations/benny)')
      .replace(/\]\((?:\.\/|\.\.\/\.\.\/)automations\/benny\//g, ']('+link+'blob/main/pstack/automations/benny/'));
  }
  throw Error('Unexpected pstack transformation: '+path);
}

export async function materializePlugin(plugin) {
  if (!isAbsolute(plugin)) throw Error('Expected an absolute plugin destination');
  // Pin the complete inventory, including paths and executable flags, before I/O.
  if (createHash('sha256').update(JSON.stringify(target)).digest('hex') !==
      'c425f80429aeb93097e3bd8d8535d6b2ea05d40c6ea888d92ef67d22e293ece6' ||
      target.revision!==source.revision || target.repository!==source.repository)
    throw Error('Claude package and pstack source pins must match the audited revision');
  const files = [];
  for (const [path, expected] of Object.entries(target.files)) {
    const input = path==='.claude-plugin/plugin.json' ? 'plugin.json' : path;
    const bytes = await readFile(new URL(input, vendor));
    const sha = blob(bytes);
    if (sha!==source.files[input]) throw Error('pstack file differs from the pin: '+input);
    const output = sha===expected ? bytes : render(path, bytes);
    if (blob(output)!==expected) throw Error('Claude package differs from upstream: '+path);
    files.push([join(plugin,path), output, target.executable.includes(path) ? 0o755 : 0o644]);
  }
  await mkdir(plugin);
  const created = new Set();
  for (const [file, bytes, mode] of files) {
    const folder = dirname(file);
    if (!created.has(folder)) {
      await mkdir(folder,{recursive:true});
      created.add(folder);
    }
    await writeFile(file,bytes,{flag:'wx',mode});
  }
}
