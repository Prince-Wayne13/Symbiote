# Symbiote Browser Tag

Tells Symbiote what KIND of page is in front. Tag only.

**Install (Chrome or Edge):**
1. Open `chrome://extensions` (or `edge://extensions`).
2. Turn on Developer mode.
3. Click "Load unpacked" and pick this `symbiote-browser` folder.
4. Start Symbiote (`symbiote_watch.py`). Open the extension's Options to see "Last result: ok".

**What it sends:** kind (video, pdf, ai_chat, docs, mail, social, code, search, other), your own tag (optional), whether the tab is making sound, which browser. The site name only if you switch it on.
**What it never sends:** page text, the tab title, the address. Private windows are ignored.
**Where it goes:** only to Symbiote on this PC (127.0.0.1). Saved in `~/.symbiote/browser_tabs.jsonl`.

Tests: `node symbiote-browser/classify.test.js` and `python -m pytest tests/test_browser.py`
