import {openTransport} from '../test_workflow/runner/transport.mjs';

// The shared transport pins effort for the life of an app-server connection.
// Keep fixed briefs on their original path. Adaptive workers share a connection
// per level, never a thread. Concurrent starts await the same opening promise.
export async function openClient(options,connect=openTransport) {
  if (options.effort!=='adaptive') return connect(options);
  const connections = new Map();
  let closed = false, fatal;
  return {
    async run(job) {
      if (closed) throw Error('Orchestra client closed');
      if (fatal) throw fatal;
      const {effort} = job;
      if (!['medium','high','xhigh'].includes(effort)) throw Error('Missing or invalid adaptive worker effort');
      if (!connections.has(effort)) {
        const opening = connect({...options,effort}).catch(error=>{fatal=error; throw error});
        connections.set(effort,opening);
      }
      const client = await connections.get(effort);
      try {
        const answer = await client.run(job);
        // A research lead may tolerate a missing helper, never a broken
        // isolation check on a sibling connection.
        if (fatal) throw fatal;
        return answer;
      } catch (error) {
        if (/isolation, model or effort mismatch|model was rerouted/.test(error.message)) fatal=error;
        throw error;
      }
    },
    async close() {
      closed=true;
      const opened=await Promise.allSettled(connections.values());
      await Promise.all(opened.filter(r=>r.status==='fulfilled').map(r=>r.value.close()));
    },
  };
}
