import { readFileSync } from 'node:fs';

// Same lead assignment as Experiment 2, setup P. The runner supplies any repo
// index separately in the worker instructions, outside the research prompt.
export const research = readFileSync(new URL('./research.md', import.meta.url), 'utf8');

export function buildResearchPrompt(requests, delivery) {
  if (!requests?.trim() || !delivery?.trim()) {
    throw new Error('Supply the confirmed request and shared delivery requirements.');
  }
  return [requests, delivery, research].join('\n\n');
}
