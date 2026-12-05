# Symbiote Browser Tag

Tells Symbiote what KIND of page is in front. Tag only.

**Install (Chrome or Edge):**
1. Open `chrome://extensions` (or `edge://extensions`).
2. Turn on Developer mode.
3. Click "Load unpacked" and pick this `symbiote-browser` folder.
4. Start Symbiote (`symbiote_watch.py`). Open the extension's Options to see "Last result: ok".

**What it sends:** kind (video, pdf, ai_chat, docs, mail, social, code, search, other), your own tag (optional), whether the tab is making sound, which browser, the site name, the tab title and the address. Private windows are ignored. Page text is not read yet. In Chrome's split view (Chrome 155 and newer) it sends both pages. Local PDFs need "Allow access to file URLs" switched on in the extension's details if they do not show up.
**Where it goes:** only to Symbiote on this PC (127.0.0.1). Saved in `browser_tabs.jsonl`, in the same folder as `symbiote_watch.py`.

Tests: `node symbiote-browser/classify.test.js` and `python -m pytest tests/test_browser.py`
