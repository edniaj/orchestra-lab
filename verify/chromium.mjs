import { spawn } from 'node:child_process';
import { once } from 'node:events';
import { setTimeout as delay } from 'node:timers/promises';
import { pathToFileURL } from 'node:url';
import { resolve } from 'node:path';

// Chromium's debugging pipe transports NUL-delimited JSON over two private file descriptors.
export async function launch() {
  const chrome = spawn('/usr/bin/chromium', [
    '--headless', '--no-first-run', '--mute-audio', '--disable-background-networking',
    '--user-data-dir=' + resolve('profile'), '--window-size=1350,920', '--remote-debugging-pipe', 'about:blank'
  ], {stdio:['ignore','ignore','ignore','pipe','pipe']});
  const pending = new Map();
  let id = 0, sessionId, buffer = '', error;
  const stop = e => {
    error = e;
    for (const done of [...pending.values()]) done({error:e});
  };
  chrome.on('error', stop);
  chrome.on('exit', code => stop(Error('Chromium exited (' + code + ')')));
  chrome.stdio[3].on('error', stop);
  chrome.stdio[4].setEncoding('utf8').on('data', chunk => {
    const messages = (buffer + chunk).split('\0');
    buffer = messages.pop();
    for (const message of messages) {
      const event = JSON.parse(message);
      if (event.method === 'Runtime.exceptionThrown') {
        const detail = event.params.exceptionDetails;
        error = Error(detail.exception?.description || detail.text);
      }
      pending.get(event.id)?.(event);
    }
  });
  const send = (method,params = {}) => new Promise((resolve,reject) => {
    const seq = ++id;
    const timer = setTimeout(() => pending.get(seq)({error:Error('Timeout in ' + method)}), 7000);
    pending.set(seq, reply => {
      clearTimeout(timer);
      pending.delete(seq);
      if (reply.error) reject(Error(reply.error.message));
      else resolve(reply.result);
    });
    chrome.stdio[3].write(JSON.stringify({id:seq,method,params,sessionId}) + '\0');
  });
  const close = async () => {
    if (chrome.exitCode !== null || !chrome.pid) return;
    const closed = once(chrome,'exit');
    const timer = setTimeout(() => chrome.kill('SIGKILL'), 2000);
    sessionId = undefined;
    try { await send('Browser.close'); } catch { chrome.kill(); }
    await closed;
    clearTimeout(timer);
  };
  try {
    const {targetId} = await send('Target.createTarget',{url:'about:blank'});
    ({sessionId} = await send('Target.attachToTarget',{targetId,flatten:true}));
    await send('Runtime.enable');
  } catch (e) { await close(); throw e; }

  const read = async (fn,...args) => {
    if (error) throw error;
    const expression = '(' + fn + ')(...' + JSON.stringify(args) + ')';
    const {result,exceptionDetails} = await send('Runtime.evaluate',{expression,returnByValue:true});
    if (exceptionDetails) throw Error(exceptionDetails.exception?.description || exceptionDetails.text);
    return result.value;
  };
  async function until(description, fn, ...args) {
    const deadline = Date.now() + 5000;
    do {
      const value = await read(fn,...args);
      if (value) return value;
      await delay(60);
    } while (Date.now() < deadline);
    throw Error('Timed out waiting for ' + description);
  }
  async function open(path) {
    const url = new URL(path,pathToFileURL(resolve('app') + '/')).href;
    // A fresh document also clears in-memory drafts when verifying persistence.
    await send('Page.navigate',{url:'about:blank'});
    await until('blank page', () => location.href === 'about:blank');
    await send('Page.navigate',{url});
    // Board consumes the fragment once it selects the requested sheet.
    await until(path, expected => location.href.split('#')[0] === expected &&
      document.readyState === 'complete', url.split('#')[0]);
  }
  async function click(selector) {
    const point = await until('clickable ' + selector, s => {
      const el = document.querySelector(s);
      if (!el || el.disabled) return;
      el.scrollIntoView({block:'center',inline:'center',behavior:'instant'});
      const r = el.getBoundingClientRect();
      const x = r.x+r.width/2, y = r.y+r.height/2;
      if (el.contains(document.elementFromPoint(x,y))) return {x,y};
    }, selector);
    for (const type of ['mousePressed','mouseReleased']) {
      await send('Input.dispatchMouseEvent',{type,...point,button:'left',clickCount:1});
    }
  }
  return { open, click, read, until, close,
    viewport: (width,height) => width
      ? send('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor:1,mobile:false})
      : send('Emulation.clearDeviceMetricsOverride'),
    type: text => send('Input.insertText',{text}),
    screenshot: async () => (await send('Page.captureScreenshot',{format:'png'})).data
  };
}
