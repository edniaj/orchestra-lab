// One stdio child per attempt. Only this adapter knows the app-server protocol.
import {spawn} from 'node:child_process';
import {createHash} from 'node:crypto';
import {createInterface} from 'node:readline';

// Required by isolatedDynamicTools. This stays identical across arms and roles.
export const baseInstructions = 'You are a coding assistant working on a software project. Use only the supplied project tools and instructions.';
const hash = value => createHash('sha256').update(value).digest('hex');
const count = value => Number.isSafeInteger(value) && value >= 0 ? value : null;
const builtinActions = new Set([
  'commandExecution', 'fileChange', 'mcpToolCall', 'collabAgentToolCall',
  'webSearch', 'imageView', 'imageGeneration', 'hookPrompt', 'subAgentActivity',
]);

export async function openTransport({cwd, model, effort, trigger, signal, onUsage, onCompaction,
                                     onIsolation, onMeterIssue, codex}) {
  signal.throwIfAborted();
  if (!cwd || !codex || !model || !effort || (trigger !== null && trigger !== 18500)) {
    throw new Error('Invalid mission transport settings');
  }
  // Keep the existing CLI login. Do not inherit API keys, a desktop thread ID,
  // alternate endpoints, or unrelated credentials from the launching process.
  const env = Object.fromEntries(Object.entries(process.env).filter(([name]) =>
    /^(PATH|PATHEXT|HOME|USERPROFILE|SYSTEMROOT|WINDIR|PROGRAMDATA|APPDATA|LOCALAPPDATA|TMP|TMPDIR|TEMP|LANG|LC_ALL|CODEX_HOME|XDG_CONFIG_HOME|XDG_CACHE_HOME|XDG_STATE_HOME)$/i.test(name)));
  const server = spawn(codex, ['app-server', '--stdio'], {
    cwd, env, windowsHide: true, shell: false, stdio: ['pipe', 'pipe', 'ignore'],
  });
  const lines = createInterface({input: server.stdout, crlfDelay: Infinity});
  const closed = Promise.withResolvers();
  const requests = new Map();
  const active = new Map();
  const seen = new Set();
  let nextId = 0;
  let stopped;

  function abort() {
    stop(signal.reason instanceof Error ? signal.reason : new Error('Attempt aborted'));
  }
  function stop(error, graceful = false) {
    if (stopped) return;
    stopped = error;
    signal.removeEventListener('abort', abort);
    for (const pending of requests.values()) pending.reject(error);
    for (const worker of active.values()) worker.reject(error);
    requests.clear();
    active.clear();
    lines.close();
    if (server.pid && server.exitCode === null && server.signalCode === null) {
      if (graceful) {
        server.stdin.end();
        const timer = setTimeout(() => server.kill('SIGKILL'), 2000);
        server.once('close', () => clearTimeout(timer));
      } else {
        server.kill('SIGKILL');
      }
    }
  }
  function close() {
    stop(new Error('Mission transport closed'), !requests.size && !active.size);
    return closed.promise;
  }
  const disconnected = () => stop(new Error('Lost the mission app-server connection'));
  server.on('error', disconnected);
  server.stdin.on('error', disconnected);
  lines.on('error', disconnected);
  lines.on('close', disconnected);
  server.once('close', () => {
    disconnected();
    closed.resolve();
  });
  signal.addEventListener('abort', abort, {once: true});

  function send(message) {
    if (stopped) return;
    try {
      server.stdin.write(JSON.stringify(message) + '\n');
    } catch {
      disconnected();
    }
  }
  function request(method, params) {
    if (stopped) return Promise.reject(stopped);
    const id = ++nextId;
    const pending = Promise.withResolvers();
    requests.set(id, {...pending, method});
    send({id, method, params});
    return pending.promise;
  }

  async function tool(id, worker, params) {
    let success = false;
    let text = 'Tool unavailable or failed.';
    if (worker.names.has(params.tool) && !params.namespace) {
      try {
        const result = await worker.call(params.tool, params.arguments);
        if (typeof result === 'string') {
          success = true;
          text = result;
        }
      } catch {
        // Never forward a host exception, local path or stack to the model.
      }
    }
    if (active.get(params.threadId) === worker) {
      send({id, result: {success, contentItems: [{type: 'inputText', text}]}});
    }
  }

  function bindTurn(worker, id) {
    if (!id || (worker.turnId && worker.turnId !== id)) {
      throw new Error('Unexpected app-server turn');
    }
    worker.turnId = id;
  }

  function meter(worker, usage) {
    const fields = ['inputTokens', 'cachedInputTokens', 'outputTokens'];
    const last = fields.map(key => count(usage?.last?.[key]));
    const total = fields.map(key => count(usage?.total?.[key]));
    const window = count(usage?.modelContextWindow);
    const prior = worker.total;
    const issue = reason => onMeterIssue?.(worker.workerId, reason);
    // Compaction can emit a 0/0 marker and rebase the counters. Preserve that
    // event. Identical requests still count when their cumulative totals grow.
    const marker = last.every(value => value === 0);
    if (total.includes(null)) {
      issue('missing_cumulative_usage');
      worker.total = null;
    } else {
      if (!marker && prior && total.every((value, i) => value === prior[i]) &&
          worker.last?.every((value, i) => value === last[i])) return;
      if (!marker && prior && total.some((value, i) => last[i] != null && value - prior[i] !== last[i])) {
        issue('inconsistent_usage_delta');
      }
      worker.total = total;
    }
    if (last.includes(null) || !window) issue('incomplete_usage');
    worker.last = last;
    if (last[0] > 0 || last[2] > 0) worker.hasUsage = true;
    onUsage(worker.workerId, {
      input_tokens: last[0], cached_input_tokens: last[1], output_tokens: last[2],
      window_tokens: window, cumulative_input_tokens: total[0],
      cumulative_cached_input_tokens: total[1], cumulative_output_tokens: total[2],
    });
  }

  function receive({id, method, params: p, error, result}) {
    if (id !== undefined && !method) {
      const pending = requests.get(id);
      if (!pending) throw new Error('Unexpected app-server response');
      requests.delete(id);
      if (error) pending.reject(new Error('App-server rejected ' + pending.method));
      else pending.resolve(result);
      return;
    }
    const worker = active.get(p?.threadId);
    if (id !== undefined) {
      if (worker && method === 'item/tool/call') {
        bindTurn(worker, p.turnId);
        // A tool may wait for another worker on this same connection.
        void tool(id, worker, p).catch(disconnected);
      } else {
        send({id, error: {code: -32601, message: 'Request outside mission scope'}});
      }
      return;
    }
    if (method === 'model/rerouted') throw new Error('Mission model was rerouted');
    if (method === 'account/updated' && p.authMode !== 'chatgpt') throw new Error('ChatGPT login changed');
    if ((method === 'item/started' || method === 'item/completed') &&
        (builtinActions.has(p.item?.type) || p.item?.memoryCitation != null)) {
      throw new Error('Unexpected action or inherited context in isolated mission');
    }
    if (!worker) return;
    if (method === 'turn/started' || method === 'turn/completed') bindTurn(worker, p.turn.id);
    if (p.turnId) bindTurn(worker, p.turnId);
    if (method === 'thread/tokenUsage/updated') meter(worker, p.tokenUsage);
    if (p.item?.type === 'contextCompaction' && p.turnId && p.item.id) {
      if (worker.completed.has(p.item.id)) return;
      if (method === 'item/started') worker.started.add(p.item.id);
      if (method === 'item/completed') {
        if (worker.started.delete(p.item.id)) {
          worker.completed.add(p.item.id);
          onCompaction(worker.workerId);
        } else onMeterIssue?.(worker.workerId, 'unmatched_compaction');
      }
    }
    if (method === 'item/completed' && p.item?.type === 'agentMessage' &&
        (p.item.phase == null || p.item.phase === 'final_answer')) {
      worker.answer = p.item.text;
    }
    if (method === 'turn/completed') {
      if (!worker.hasUsage) onMeterIssue?.(worker.workerId, 'missing_usage');
      if (worker.started.size) onMeterIssue?.(worker.workerId, 'incomplete_compaction');
      if (p.turn.status !== 'completed' || p.turn.error) worker.reject(new Error('Mission turn failed'));
      else if (typeof worker.answer !== 'string') worker.reject(new Error('Missing final answer'));
      else worker.resolve(worker.answer);
    }
  }
  lines.on('line', line => {
    if (stopped || !line.trim()) return;
    let message;
    try {
      message = JSON.parse(line);
    } catch {
      stop(new Error('Invalid app-server response'));
      return;
    }
    try {
      receive(message);
    } catch (error) {
      stop(error);
    }
  });

  async function run({workerId, prompt, instructions, tools, call}) {
    const config = {web_search: 'disabled', model_reasoning_effort: effort};
    if (trigger !== null) config.model_auto_compact_token_limit = trigger;
    const start = await request('thread/start', {
      cwd, model, modelProvider: 'openai', config, approvalPolicy: 'never',
      sandbox: 'read-only', ephemeral: true, isolatedDynamicTools: true, environments: [],
      baseInstructions, developerInstructions: instructions, dynamicTools: tools,
    });
    if (stopped) throw stopped;
    const thread = start?.thread;
    const threadId = thread?.id;
    // A read-only sandbox alone would still expose unrelated files. Require
    // the server to acknowledge the dynamic-only policy before any turn.
    if (!threadId || seen.has(threadId) || thread.sessionId !== threadId || thread.ephemeral !== true ||
        thread.forkedFromId || thread.parentThreadId || thread.attachedToThreadId || thread.preview ||
        start.isolatedDynamicTools !== true || !Array.isArray(start.instructionSources) ||
        start.instructionSources.length || !Array.isArray(thread.environments) || thread.environments.length ||
        start.model !== model || start.modelProvider !== 'openai' || start.reasoningEffort !== effort ||
        start.sandbox?.type !== 'readOnly' || start.sandbox.networkAccess !== false ||
        start.approvalPolicy !== 'never') {
      stop(new Error('Mission thread isolation, model or effort mismatch'));
      throw stopped;
    }
    seen.add(threadId);
    onIsolation?.(workerId, {
      thread_id_hash: hash(threadId), session_id_hash: hash(thread.sessionId),
      isolated_dynamic_tools: start.isolatedDynamicTools, ephemeral: thread.ephemeral,
      inherited_instruction_count: start.instructionSources.length,
      environment_count: thread.environments.length, parentless: true,
      sandbox: start.sandbox.type, network_access: start.sandbox.networkAccess,
      approval_policy: start.approvalPolicy, model: start.model, model_provider: start.modelProvider,
      reasoning_effort: start.reasoningEffort, base_instructions_hash: hash(baseInstructions),
    });
    if (stopped) throw stopped;
    const worker = {
      ...Promise.withResolvers(), workerId, call, names: new Set(tools.map(t => t.name)),
      started: new Set(), completed: new Set(), total: [0, 0, 0], hasUsage: false,
    };
    active.set(threadId, worker);
    try {
      const accepted = request('turn/start', {
        threadId, model, effort, input: [{type: 'text', text: prompt, text_elements: []}],
      }).then(response => bindTurn(worker, response.turn.id));
      const [, answer] = await Promise.all([accepted, worker.promise]);
      if (stopped) throw stopped;
      return answer;
    } finally {
      active.delete(threadId);
    }
  }

  try {
    await request('initialize', {
      clientInfo: {name: 'orchestra_missions', version: '1.0.0'},
      capabilities: {experimentalApi: true},
    });
    send({method: 'initialized'});
    const auth = await request('account/read', {refreshToken: false});
    if (auth?.account?.type !== 'chatgpt') throw new Error('Existing ChatGPT login required');
    if (stopped) throw stopped;
    return {run, close};
  } catch (error) {
    stop(error);
    await closed.promise;
    throw error;
  }
}
