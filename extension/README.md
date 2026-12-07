# Symbiote Browser Tag

Tells Symbiote what KIND of page is in front. Tag only.

**Install (Chrome or Edge):**
1. Open `chrome://extensions` (or `edge://extensions`).
2. Turn on Developer mode.
3. Click "Load unpacked" and pick this `extension` folder.
4. Start Symbiote (`run\symbiote.bat`). Open the extension's Options to see "Last result: ok".

**What it sends:** kind (video, pdf, ai_chat, docs, mail, social, code, search, other), your own tag (optional), whether the tab is making sound, which browser, the site name, the tab title and the address. Private windows are ignored. Page text is not read yet. Each record has `layout`: split, single, or unknown (Chrome older than 155 cannot report split view). In split view it sends both pages. PDFs are recognised by address, by Chrome's PDF viewer page, by `blob:` addresses, and by the server saying `application/pdf` (that is why it asks for the `webRequest` permission and all http/https sites). After updating the files, press the reload button on `chrome://extensions`. Local PDFs need "Allow access to file URLs" switched on in the extension's details if they do not show up.
**Where it goes:** only to Symbiote on this PC (127.0.0.1). Saved in `browser_tabs.jsonl`, in Symbiote's data folder (`.symbiote` in your user folder).

Tests: `node extension/classify.test.js` and `python -m pytest tests/test_browser.py`
