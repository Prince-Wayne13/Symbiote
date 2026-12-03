# Symbiote work log

Newest first. One entry per change set: what changed, why, how it was checked.

## 2026-12-03: D-19 built, change notifications first

**Changed** (`symbiote_watch.py`, `tests/test_notify.py`)
- `WinNotifier`: calls `ReadDirectoryChangesW` directly through `ctypes` (256 KB buffer, name/size/last-write/creation changes, whole tree). Stopped cleanly with `CancelIoEx`.
- Notifications only wake the existing scan/stability/batching code. When idle the watcher sleeps (5 s tick for the cooling sweep) and does not scan. A full safety-net scan runs every 10 minutes (`reconcile_seconds`).
- Start-up self-test with a hidden marker file. Falls back to polling, with a reason, if: not Windows, network or removable drive, `use_notifications` off, notifier cannot start, no event arrives in 4 s, or Windows reports an error later.
- Each place reports `detect` (mode and reason) in the places API, plus an AGENT feed line.
- New command: `python symbiote_watch.py bench`.
- New settings: `use_notifications`, `reconcile_seconds`, `notify_selftest_seconds`.

**Measured** (Linux build machine, 5,000 files): one rescan = 70 ms (65 ms CPU). Polling once a second therefore costs about 6.5% of a CPU core all day while idle. Windows is likely slower. The notification half of `bench` only runs on Windows and has **not** been run yet.

**Checked:** 49 tests pass, including a stand-in notifier: idle means zero scans for 7 s; a new file is picked up and confirmed on repeated checks; a failed self-test, and a failure mid-run, both fall back to polling and keep working.

**Not checked:** the real Windows call (`ctypes`). Needs a run on Windows: `python symbiote_watch.py bench`, then watch the AGENT feed for "Detecting changes: notifications".

**Known test quirk:** running the whole suite many times in a row can fail with "no free port near 18700" because the server does not reuse ports still in TIME_WAIT. Waiting about a minute clears it. It happens without these changes too. Not changed (reusing ports is risky on Windows).

## 2026-12-03: design decision D-19 recorded (no code changed)

**Decision:** detect changes with the operating system's change notifications first, and fall back to polling only if they are not installed, fail, or fail a start-up self-test. Reason: avoid the CPU and disk cost of rescanning large folders every second. Details are in `docs/Design Document.md`, section 5.4.1 and row D-19.

**Found while writing it:** the Design Document already described an event-driven watcher with a slow reconcile scan, but the built code polls. D-19 closes that gap on paper. The code is not changed yet.

**Chosen:** call the Windows interface directly (`ReadDirectoryChangesW` through `ctypes`) rather than the `watchdog` library: fewer layers, less cost per event, no dependency. Mac and Linux stay on polling for now. First build must include a measurement.

**Open:** whether to build it now.

## 2026-12-03: opens from the operating system (watched folder only)

**Why:** heat only came from edits and from opens pressed inside the page. Playing a video or opening an image in Windows was invisible. Scope must stay inside the folder the person chose.

**Changed** (`symbiote_watch.py`, `tests/test_opens.py`)
- Each place now runs an opens thread. It reads the OS recent-files list (Windows: `%APPDATA%\Microsoft\Windows\Recent` shortcuts, parsed in Python with no commands run; Linux: `recently-used.xbel`).
- Only entries pointing inside that place's folder are kept. Everything else is dropped immediately and never stored.
- Sensitive-looking names, folders and unknown files are never recorded.
- Same file counts at most once per 20 s. History that existed before start is not replayed.
- The feed line reads "opened ... (seen by the operating system)".
- New settings: `watch_opens` (default on), `opens_poll_seconds`, `opens_min_gap_seconds`.

**Checked**
- 44 tests pass (2 new: .lnk parsing with a synthetic shortcut, recent-list reading and only-new-events).
- End to end on Linux: a simulated open of a file inside the folder raised its open count and heat; a file outside the folder never appeared.

**Not checked:** a real Windows Recent folder (the .lnk parser is tested on a synthetic shortcut only). Mac is not supported yet.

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
