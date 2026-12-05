// Runs background.js against a fake browser. Run:  node symbiote-browser/background.test.js
const fs = require('fs'), path = require('path'), assert = require('assert'), vm = require('vm');
const sent = [];
let TABS = [], FOCUSED = true, store = {}, pdfTabs = {};
const listeners = {};
const ev = n => ({ addListener: f => { listeners[n] = f; } });
const sandbox = {
  console, setTimeout, JSON, URL, Date,
  navigator: { userAgent: 'Mozilla/5.0 Chrome/155 Edg/155' },
  importScripts: f => vm.runInContext(fs.readFileSync(path.join(__dirname, f), 'utf8'), sandbox),
  fetch: async (url, o) => {
    if (url.endsWith('/api/session')) return { ok: true, status: 200, json: async () => ({ token: 't' }) };
    sent.push(JSON.parse(o.body)); return { ok: true, status: 200 };
  },
  chrome: {
    storage: { local: { get: async d => Object.assign({}, d, store), set: async o => Object.assign(store, o) },
               session: { get: async () => ({ pdfTabs: Object.assign({}, pdfTabs) }), set: async o => { pdfTabs = o.pdfTabs; } } },
    webRequest: { onHeadersReceived: { addListener: f => { listeners.headers = f; } } },
    windows: { getLastFocused: async () => ({ id: 1, focused: FOCUSED, incognito: false }), onFocusChanged: ev('win') },
    tabs: { query: async () => TABS, onActivated: ev('act'), onUpdated: ev('upd'), onHighlighted: ev('hi'), onRemoved: ev('rm') },
    alarms: { create() {}, onAlarm: ev('alarm') },
    runtime: { onInstalled: ev('inst') }
  }
};
sandbox.self = sandbox; sandbox.globalThis = sandbox;
vm.createContext(sandbox);
vm.runInContext(fs.readFileSync(path.join(__dirname, 'background.js'), 'utf8'), sandbox);
const report = () => sandbox.report();
const tab = (id, url, title, extra) => Object.assign({ id, url, title, active: false, incognito: false, audible: false }, extra || {});

(async () => {
  // single tab, Chrome that does not know split view
  TABS = [tab(1, 'file:///C:/s/a.pdf', 'a.pdf', { active: true })];
  await report();
  assert.strictEqual(sent.length, 1);
  assert.strictEqual(sent[0].kind, 'pdf'); assert.strictEqual(sent[0].split, false); assert.strictEqual(sent[0].browser, 'edge');
  assert.ok(/does not report split view/.test(store.lastStatus.msg));

  // same thing again right away: skipped (double event)
  await report(); assert.strictEqual(sent.length, 1);

  // split view: pdf on the left (active), gemini on the right, a third tab elsewhere
  TABS = [tab(1, 'file:///C:/s/a.pdf', 'a.pdf', { active: true, splitViewId: 7 }),
          tab(2, 'https://gemini.google.com/app', 'Gemini', { splitViewId: 7 }),
          tab(3, 'https://www.youtube.com/watch?v=1', 'x', { splitViewId: -1 })];
  await report();
  assert.strictEqual(sent.length, 2);
  const r = sent[1];
  assert.strictEqual(r.split, true); assert.strictEqual(r.kind, 'pdf');
  assert.strictEqual(r.others.length, 1); assert.strictEqual(r.others[0].kind, 'ai_chat');
  assert.ok(!/does not report/.test(store.lastStatus.msg));

  // not split (-1): no others
  TABS = [tab(3, 'https://www.youtube.com/watch?v=1', 'x', { active: true, splitViewId: -1, audible: true })];
  await report();
  assert.strictEqual(sent[2].split, false); assert.strictEqual(sent[2].others, undefined); assert.strictEqual(sent[2].playing, true);

  // browser not in front: nothing
  FOCUSED = false; TABS[0].title = 'changed'; await report(); assert.strictEqual(sent.length, 3);
  // paused: nothing
  FOCUSED = true; store.paused = true; await report(); assert.strictEqual(sent.length, 3);
  // layout says single / split / unknown
  assert.strictEqual(sent[0].layout, 'unknown'); assert.strictEqual(sent[1].layout, 'split'); assert.strictEqual(sent[2].layout, 'single');

  // a PDF with no ".pdf" anywhere: found because the server said application/pdf for that exact address
  FOCUSED = true; store.paused = false;
  TABS = [tab(9, 'https://lms.uni.test/mod/resource/view?id=7', 'Week 4', { active: true })];
  await report(); assert.strictEqual(sent[sent.length - 1].kind, 'other');
  listeners.headers({ tabId: 9, url: 'https://lms.uni.test/mod/resource/view?id=7', responseHeaders: [{ name: 'Content-Type', value: 'application/pdf' }] });
  await new Promise(r => setTimeout(r, 20));
  TABS[0].title = 'Week 4 notes'; await report(); assert.strictEqual(sent[sent.length - 1].kind, 'pdf');
  // the tab then goes to another page: the old hint must not stick
  TABS = [tab(9, 'https://lms.uni.test/other', 'Other', { active: true })];
  await report(); assert.strictEqual(sent[sent.length - 1].kind, 'other');

  // pages we cannot classify are said out loud in the status line, not silently dropped
  const n = sent.length;
  TABS = [tab(10, 'chrome://downloads', 'Downloads', { active: true })];
  await report(); assert.strictEqual(sent.length, n); assert.ok(/skipped/.test(store.lastStatus.msg));
  console.log('background: all checks passed');
})().catch(e => { console.error(e); process.exit(1); });
