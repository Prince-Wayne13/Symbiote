importScripts('classify.js');

const DEFAULTS = { port: 8765, paused: false, rules: [] };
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

async function send(rec, s, splitKnown) {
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
      await note(r.ok ? 'ok: sent ' + rec.kind + (rec.tag ? ' / ' + rec.tag : '') + (rec.split ? ' + split view (' + (rec.others || []).length + ' other)' : '') + (splitKnown ? '' : ' [this Chrome does not report split view]') : 'watcher said ' + r.status);
      return;
    } catch (e) {
      token = null;
      await note('watcher not reachable (is Symbiote running?)');
      return;
    }
  }
}

let lastSig = '', lastSigAt = 0;

async function report() {
  const s = await settings();
  if (s.paused) return;
  const win = await chrome.windows.getLastFocused();
  if (!win || !win.focused || win.incognito) return;        // browser not in front: say nothing
  const tabs = await chrome.tabs.query({ windowId: win.id });
  const active = tabs.find(t => t.active);
  if (!active || active.incognito) return;
  const c = SymbioteClassify.classify(active, s.rules);
  if (!c) return;

  // Split view (Chrome 155 and newer tells extensions which tabs share a split view; older versions do not).
  const splitKnown = active.splitViewId !== undefined;
  const inSplit = splitKnown && active.splitViewId !== -1;
  const others = [];
  if (inSplit) {
    for (const t of tabs) {
      if (t.id !== active.id && t.splitViewId === active.splitViewId && !t.incognito) {
        const o = SymbioteClassify.classify(t, s.rules);
        if (o) others.push(o);
      }
    }
  }
  const pane = p => ({ kind: p.kind, tag: p.tag, playing: p.playing, domain: p.domain, title: p.title, url: p.url });
  const rec = Object.assign(pane(c), { browser: browserName(), split: inSplit });
  if (others.length) rec.others = others.map(pane);

  const sig = JSON.stringify([rec.kind, rec.url, rec.title, rec.playing, rec.split, (rec.others || []).map(o => o.url)]);
  const now = Date.now();
  if (sig === lastSig && now - lastSigAt < 2000) return;    // the browser often fires two events for one change
  lastSig = sig; lastSigAt = now;
  await send(rec, s, splitKnown);
}

chrome.tabs.onActivated.addListener(report);
chrome.tabs.onUpdated.addListener((id, change) => { if (change.status === 'complete' || change.title || change.audible !== undefined) report(); });
chrome.windows.onFocusChanged.addListener(report);
chrome.alarms.create('beat', { periodInMinutes: 1 });
chrome.alarms.onAlarm.addListener(a => { if (a.name === 'beat') report(); });
chrome.runtime.onInstalled.addListener(() => chrome.alarms.create('beat', { periodInMinutes: 1 }));
