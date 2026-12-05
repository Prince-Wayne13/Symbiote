importScripts('classify.js');

const DEFAULTS = { port: 8765, sendDomain: false, paused: false, rules: [] };
let token = null;

async function settings() {
  const s = await chrome.storage.local.get(DEFAULTS);
  return Object.assign({}, DEFAULTS, s);
}
async function note(msg) { await chrome.storage.local.set({ lastStatus: { msg: msg, at: Date.now() } }); }

function browserName() { return /Edg\//.test(navigator.userAgent) ? 'edge' : 'chrome'; }

async function getToken(base) {
  const r = await fetch(base + '/api/session');
  if (!r.ok) throw new Error('session ' + r.status);
  token = (await r.json()).token;
}

async function send(rec, s) {
  const base = 'http://127.0.0.1:' + s.port;
  for (let attempt = 0; attempt < 2; attempt++) {
    try {
      if (!token) await getToken(base);
      const r = await fetch(base + '/api/browser/tab', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'X-Symbiote-Token': token },
        body: JSON.stringify(rec)
      });
      if (r.status === 401) { token = null; continue; }
      await note(r.ok ? 'ok: sent ' + rec.kind + (rec.tag ? ' / ' + rec.tag : '') : 'watcher said ' + r.status);
      return;
    } catch (e) {
      token = null;
      await note('watcher not reachable (is Symbiote running?)');
      return;
    }
  }
}

async function report() {
  const s = await settings();
  if (s.paused) return;
  const win = await chrome.windows.getLastFocused();
  if (!win || !win.focused || win.incognito) return;        // browser not in front: say nothing
  const tabs = await chrome.tabs.query({ active: true, windowId: win.id });
  const tab = tabs[0];
  if (!tab || tab.incognito) return;
  const c = SymbioteClassify.classify(tab, s.rules);
  if (!c) return;
  const rec = { kind: c.kind, tag: c.tag, playing: c.playing, browser: browserName() };
  if (s.sendDomain) rec.domain = c.domain;
  await send(rec, s);
}

chrome.tabs.onActivated.addListener(report);
chrome.tabs.onUpdated.addListener((id, change) => { if (change.status === 'complete' || change.title || change.audible !== undefined) report(); });
chrome.windows.onFocusChanged.addListener(report);
chrome.alarms.create('beat', { periodInMinutes: 1 });
chrome.alarms.onAlarm.addListener(a => { if (a.name === 'beat') report(); });
chrome.runtime.onInstalled.addListener(() => chrome.alarms.create('beat', { periodInMinutes: 1 }));
