const $ = id => document.getElementById(id);
const DEFAULTS = { port: 8765, sendDomain: false, paused: false, rules: [] };

function parseRules(text) {
  return text.split('\n').map(l => l.trim()).filter(Boolean).map(l => {
    const i = l.indexOf('=');
    return i < 0 ? null : { match: l.slice(0, i).trim(), tag: l.slice(i + 1).trim() };
  }).filter(r => r && r.match && r.tag);
}

async function load() {
  const s = Object.assign({}, DEFAULTS, await chrome.storage.local.get(DEFAULTS));
  $('port').value = s.port;
  $('sendDomain').checked = s.sendDomain;
  $('paused').checked = s.paused;
  $('rules').value = s.rules.map(r => r.match + ' = ' + r.tag).join('\n');
  const { lastStatus } = await chrome.storage.local.get('lastStatus');
  $('status').textContent = 'Last result: ' + (lastStatus ? lastStatus.msg + ' (' + new Date(lastStatus.at).toLocaleTimeString() + ')' : 'nothing sent yet');
}

$('save').onclick = async () => {
  await chrome.storage.local.set({
    port: parseInt($('port').value, 10) || 8765,
    sendDomain: $('sendDomain').checked,
    paused: $('paused').checked,
    rules: parseRules($('rules').value)
  });
  $('saved').textContent = 'Saved.';
};
load();
