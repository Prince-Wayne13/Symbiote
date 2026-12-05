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

// ---- PDFs: the tab address and title often do not say "pdf" (Moodle, Drive, download?id=7 ...), so we also watch what the
// server answers for the page itself. Kept in storage.session because this worker sleeps after ~30 s.
async function pdfSet(tabId, url) {
  const { pdfTabs = {} } = await chrome.storage.session.get('pdfTabs');
  if (url) pdfTabs[tabId] = url; else delete pdfTabs[tabId];
  await chrome.storage.session.set({ pdfTabs: pdfTabs });
}
chrome.webRequest.onHeadersReceived.addListener(d => {
  if (d.tabId < 0) return;
  const h = k => ((d.responseHeaders || []).find(x => x.name.toLowerCase() === k) || {}).value || '';
  const isPdf = /application\/pdf/i.test(h('content-type')) || /filename\*?=.*\.pdf/i.test(h('content-disposition'));
  pdfSet(d.tabId, isPdf ? d.url : null);
}, { urls: ['http://*/*', 'https://*/*'], types: ['main_frame'] }, ['responseHeaders']);
chrome.tabs.onRemoved.addListener(id => pdfSet(id, null));

let lastSig = '', lastSigAt = 0;

async function report() {
  const s = await settings();
  if (s.paused) return;
  const win = await chrome.windows.getLastFocused();
  if (!win || !win.focused || win.incognito) return;        // browser not in front: say nothing
  const tabs = await chrome.tabs.query({ windowId: win.id });
  const active = tabs.find(t => t.active);
  if (!active || active.incognito) return;
  const { pdfTabs = {} } = await chrome.storage.session.get('pdfTabs');
  const hint = t => ({ pdf: pdfTabs[t.id] !== undefined && pdfTabs[t.id] === t.url });
  const c = SymbioteClassify.classify(active, s.rules, hint(active));
  if (!c) {                                                  // say what we skipped, so a missing page can be explained
    await note('skipped a page that is not http, https, file or blob: ' + String(active.url || '').split(':')[0] + ':');
    return;
  }

  // Split view (Chrome 155 and newer tells extensions which tabs share a split view; older versions do not).
  const splitKnown = active.splitViewId !== undefined;
  const inSplit = splitKnown && active.splitViewId !== -1;
  const others = [];
  if (inSplit) {
    for (const t of tabs) {
      if (t.id !== active.id && t.splitViewId === active.splitViewId && !t.incognito) {
        const o = SymbioteClassify.classify(t, s.rules, hint(t));
        if (o) others.push(o);
      }
    }
  }
  const pane = p => ({ kind: p.kind, tag: p.tag, playing: p.playing, domain: p.domain, title: p.title, url: p.url });
  // layout: split = two pages side by side, single = one page, unknown = this Chrome cannot say (needs Chrome 155+)
  const rec = Object.assign(pane(c), { browser: browserName(), split: inSplit, layout: !splitKnown ? 'unknown' : inSplit ? 'split' : 'single' });
  if (others.length) rec.others = others.map(pane);

  const sig = JSON.stringify([rec.kind, rec.url, rec.title, rec.playing, rec.layout, (rec.others || []).map(o => o.url)]);
  const now = Date.now();
  if (sig === lastSig && now - lastSigAt < 2000) return;    // the browser often fires two events for one change
  lastSig = sig; lastSigAt = now;
  await send(rec, s, splitKnown);
}

chrome.tabs.onActivated.addListener(report);
chrome.tabs.onUpdated.addListener((id, change) => {
  if (change.status === 'complete' || change.title || change.url || change.audible !== undefined || change.splitViewId !== undefined) report();
});
chrome.tabs.onHighlighted.addListener(report);               // both panes of a split view are highlighted: fires when one opens or closes
chrome.windows.onFocusChanged.addListener(report);
chrome.alarms.create('beat', { periodInMinutes: 0.5 });
chrome.alarms.onAlarm.addListener(a => { if (a.name === 'beat') report(); });
chrome.runtime.onInstalled.addListener(() => chrome.alarms.create('beat', { periodInMinutes: 0.5 }));
