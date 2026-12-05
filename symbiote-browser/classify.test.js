// Run:  node symbiote-browser/classify.test.js
const { classify } = require('./classify.js');
const assert = require('assert');
const t = (url, title, extra) => classify(Object.assign({ url, title }, extra || {}), RULES);
let RULES = [];

assert.strictEqual(t('https://www.youtube.com/watch?v=1', 'Lecture 3').kind, 'video');
assert.strictEqual(t('https://gemini.google.com/app', 'Gemini').kind, 'ai_chat');
assert.strictEqual(t('https://example.edu/notes/week1.pdf?x=1', 'week1.pdf').kind, 'pdf');
assert.strictEqual(t('https://mail.google.com/mail/u/0/', 'Inbox').kind, 'mail');
// pdfs: web, local file, and addresses with /pdf/ in them or a title ending .pdf
assert.strictEqual(t('file:///C:/Users/me/Study/week1.pdf', 'week1.pdf').kind, 'pdf');
assert.strictEqual(t('file:///C:/Users/me/Study/week%201.PDF', 'week 1.PDF').kind, 'pdf');
assert.strictEqual(t('https://arxiv.org/pdf/2401.00001', 'Some paper').kind, 'pdf');
assert.strictEqual(t('https://files.example.com/download?id=7', 'report.pdf').kind, 'pdf');
assert.strictEqual(t('file:///C:/Users/me/notes.txt', 'notes.txt').kind, 'other');
assert.strictEqual(t('file:///C:/x/a.pdf', 'a.pdf').domain, '');
assert.strictEqual(t('https://github.com/a/b', 'repo').kind, 'code');
assert.strictEqual(t('https://www.google.com/search?q=x', 'x - Google Search').kind, 'search');
assert.strictEqual(t('https://www.google.com/maps', 'Maps').kind, 'other');
assert.strictEqual(t('https://some.unknown.site/', 'Hi').kind, 'other');
assert.strictEqual(t('https://m.youtube.com/', 'x').kind, 'video');            // sub-domain counts
assert.strictEqual(t('https://notyoutube.com/', 'x').kind, 'other');           // look-alike does not

// pages that are not websites say nothing
assert.strictEqual(t('chrome://settings', 'Settings'), null);
assert.strictEqual(t('edge://newtab', 'New tab'), null);
assert.strictEqual(t('', ''), null);

// playing comes from the browser's own "tab is making sound" flag
assert.strictEqual(t('https://www.youtube.com/watch?v=1', 'x', { audible: true }).playing, true);
assert.strictEqual(t('https://www.youtube.com/watch?v=1', 'x').playing, false);

// the person's own tags: matched on site name or title
RULES = [{ match: 'canvas', tag: 'my course' }, { match: 'invoice', tag: 'invoices' }];
let r = t('https://canvas.school.edu/c/1', 'Week 3');
assert.strictEqual(r.tag, 'my course');
r = t('https://app.example.com/', 'Invoice #4521 - Acme');
assert.strictEqual(r.tag, 'invoices');
assert.strictEqual(r.title, 'Invoice #4521 - Acme');
assert.strictEqual(t('https://example.com/', 'plain').tag, '');

// output has exactly these fields
assert.deepStrictEqual(Object.keys(r).sort(), ['domain', 'kind', 'playing', 'tag', 'title', 'url']);
// PDFs in every form we have seen
assert.strictEqual(t('https://lms.uni.test/files/Week%204.pdf?forcedownload=1', 'Week 4').kind, 'pdf');   // .pdf before the ?
assert.strictEqual(t('https://x.test/get?file=notes.pdf&dl=0', 'Notes').kind, 'pdf');                      // .pdf inside the query
assert.strictEqual(t('blob:https://web.whatsapp.com/1234-abcd', 'Lecture.pdf').kind, 'pdf');                // blob made by a site
assert.strictEqual(t('blob:https://web.whatsapp.com/1234-abcd', 'Lecture.pdf').domain, 'web.whatsapp.com');
assert.strictEqual(t('chrome-extension://mhjfbmdgcfjbbpaeojofohoefgiehjai/index.html', 'x').kind, 'pdf');   // Chrome's PDF viewer page
assert.strictEqual(SymbioteClassify.classify({ url: 'https://x.test/view?id=7', title: 'Week 4' }, [], { pdf: true }).kind, 'pdf'); // server said application/pdf
assert.strictEqual(t('https://x.test/view?id=7', 'Week 4').kind, 'other');
assert.strictEqual(t('chrome://extensions', 'x'), null);
console.log('classify: all checks passed');
