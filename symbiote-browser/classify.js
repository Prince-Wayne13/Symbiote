// Turns "what tab is in front" into a small tag. Pure function: no network, no storage, easy to test.
// Output: kind, your own tag, site name, title, address, and whether the tab is making sound.
(function (root) {
  const SETS = {
    video:  ['youtube.com', 'youtu.be', 'vimeo.com', 'netflix.com', 'twitch.tv', 'dailymotion.com', 'primevideo.com', 'disneyplus.com'],
    ai_chat: ['gemini.google.com', 'chatgpt.com', 'chat.openai.com', 'claude.ai', 'copilot.microsoft.com', 'perplexity.ai', 'poe.com'],
    docs:   ['docs.google.com', 'drive.google.com', 'notion.so', 'office.com', 'onedrive.live.com', 'sharepoint.com', 'dropbox.com'],
    mail:   ['mail.google.com', 'outlook.live.com', 'outlook.office.com', 'mail.yahoo.com', 'proton.me'],
    social: ['facebook.com', 'instagram.com', 'x.com', 'twitter.com', 'tiktok.com', 'reddit.com', 'snapchat.com', 'linkedin.com', 'whatsapp.com', 'web.whatsapp.com', 'telegram.org', 'web.telegram.org'],
    search: ['google.com', 'bing.com', 'duckduckgo.com'],
    code:   ['github.com', 'gitlab.com', 'stackoverflow.com', 'developer.mozilla.org', 'codepen.io', 'replit.com']
  };
  const ORDER = ['video', 'ai_chat', 'docs', 'mail', 'social', 'code', 'search'];

  function hostOf(url) {
    try { return new URL(url).hostname.toLowerCase().replace(/^www\./, ''); } catch (e) { return ''; }
  }
  function pathOf(url) {
    try { return new URL(url).pathname.toLowerCase(); } catch (e) { return ''; }
  }
  function hostMatches(host, site) { return host === site || host.endsWith('.' + site); }

  // "rules" is the person's own list: [{match: 'canvas', tag: 'my course'}]. A match on the site name or on a word in the title gives the tag.
  // hints.pdf = the background script saw "application/pdf" come back for this exact address.
  const PDF_VIEWER = /^chrome-extension:\/\/mhjfbmdgcfjbbpaeojofohoefgiehjai\//i;
  function classify(tab, rules, hints) {
    const url = (tab && tab.url) || '';
    const viewer = PDF_VIEWER.test(url);                      // Chrome's own PDF viewer page
    if (!viewer && !/^(https?|file|blob):/i.test(url)) return null;   // chrome:// pages and the new-tab page say nothing
    const inner = /^blob:/i.test(url) ? url.slice(5) : url;   // blob:https://site/id -> the site that made it
    const host = viewer ? '' : hostOf(inner), path = viewer ? '' : pathOf(inner), title = ((tab && tab.title) || '').toLowerCase();
    let tag = '';
    for (const r of (rules || [])) {
      const m = (r.match || '').toLowerCase().trim();
      if (m && (host.includes(m) || title.includes(m))) { tag = String(r.tag || '').trim(); break; }
    }
    let kind = 'other';
    if (viewer || (hints && hints.pdf) || /\.pdf(?:$|[?#&;])/i.test(inner) || /\/pdf\//.test(path) || title.endsWith('.pdf')) kind = 'pdf';
    else {
      for (const k of ORDER) {
        if (SETS[k].some(s => hostMatches(host, s))) { kind = k; break; }
      }
      // google.com/search is search; other google.com pages are not
      if (kind === 'search' && !/^\/(search|webhp|$)/.test(path)) kind = 'other';
    }
    return { kind: kind, tag: tag, domain: host, title: (tab && tab.title) || '', url: url, playing: !!(tab && tab.audible) };
  }

  const api = { classify: classify };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  root.SymbioteClassify = api;
})(typeof self !== 'undefined' ? self : globalThis);
