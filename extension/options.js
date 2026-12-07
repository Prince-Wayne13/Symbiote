const $ = id => document.getElementById(id);
const DEFAULTS = { port: 8765, paused: false, rules: [] };

function parseRules(text) {
  return text.split('\n').map(l => l.trim()).filter(Boolean).map(l => {
    const i = l.indexOf('=');
    return i < 0 ? null : { match: l.slice(0, i).trim(), tag: l.slice(i + 1).trim() };
  }).filter(r => r && r.match && r.tag);
}

async function load() {
  const s = Object.assign({}, DEFAULTS, await chrome.storage.local.get(DEFAULTS));
  $('port').value = s.port;
  $('paused').checked = s.paused;
  $('rules').value = s.rules.map(r => r.match + ' = ' + r.tag).join('\n');
  const { lastStatus } = await chrome.storage.local.get('lastStatus');
  $('status').textContent = 'Last result: ' + (lastStatus ? lastStatus.msg + ' (' + new Date(lastStatus.at).toLocaleTimeString() + ')' : 'nothing sent yet');
}

$('save').onclick = async () => {
  await chrome.storage.local.set({
    port: parseInt($('port').value, 10) || 8765,
    paused: $('paused').checked,
    rules: parseRules($('rules').value)
  });
  $('saved').textContent = 'Saved.';
};
async function env() {
  const v = (navigator.userAgent.match(/Chrome\/(\d+)/) || [])[1] || '?';
  const [t] = await chrome.tabs.query({ active: true, lastFocusedWindow: true });
  const knows = t && t.splitViewId !== undefined;
  $('env').textContent = 'Browser version ' + v + '. Split view: ' + (knows ? 'this browser reports it.' : 'this browser does NOT report it (needs Chrome 155 or newer), so the diary will say layout "unknown".') +
    ' Version ' + chrome.runtime.getManifest().version + '.';
}
load(); env();
