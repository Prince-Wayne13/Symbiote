# Symbiote work log

Newest first. One entry per change set: what changed, why, how it was checked.

## 2026-12-03: folder picker, installers, HUD skin

**Why:** Add folder must work like the Save As window, install must be one click, and the page must look like a clean sci-fi HUD (inspirations supplied), minimisable down to just the brain. The brain itself is not touched.

**Changed**
- `symbiote_watch.py`: new `POST /api/pick-folder`. Windows uses the Explorer folder dialog (IFileOpenDialog) opened over the browser, with tkinter then WinForms as fallbacks. Mac uses osascript. Linux uses zenity, kdialog, then tkinter. The response says whether the person cancelled or the dialog failed.
- `symbiote-brain.html`: Add folder calls the system dialog first. If it fails, the page says why in the feed and then opens the built-in browser. New HUD skin: neutral black glass, hairline white edges, square corners, monospace labels, corner frame. New BRAIN ONLY button (and `H`) hides every panel, with a SHOW PANELS button to return.
- `install.bat` (Windows Desktop and Start Menu shortcut) and `install.sh` (Mac/Linux `symbiote` command).

**Checked**
- 42 automated tests pass.
- Page rendered in headless Chromium with no script errors, and the screenshot was reviewed.

**Not checked:** the native folder dialog on a real Windows, Mac or Linux desktop (no display in the build environment). Needs a manual test.

**Still open:** line-by-line check of the page against `docs/What I want to see now.md` (zoom, clusters, phone layout).
