# Symbiote

A free, offline helper that watches how you work on your own computer, learns your habits from your own answers, and shows them back to you with a small mascot.

**Start here: [`docs/MASTER.md`](docs/MASTER.md).** It is the one file that says what is decided today, which document to open for each topic, and which decisions replaced which. If two documents disagree, the most recent decision wins, and MASTER.md says which one that is.

## What is in this folder

| Path | What it is |
|---|---|
| `symbiote_watch.py` | The watcher and local API. Writes the diary (`events.jsonl`). Start it with `symbiote.bat` (Windows) or `symbiote`. |
| `symbiote-brain.html` | The page you see (the "living memory"). |
| `symbiote_mascot.py`, `assets/` | The floating C-BOT mascot (with hands) and the Symbiote icon (`symbiote-icon*.png`, `symbiote.ico`), also used by the brain page, the browser extension and the shortcuts. |
| `symbiote_front.py`, `symbiote_input.py`, `symbiote_device.py` | The readers: front window, keys and mouse, sound and lock. |
| `symbiote-setup.html` | The setup page (open `/setup` while Symbiote runs). |
| `symbiote_browser.py`, `symbiote-browser/` | Receiver and the Chrome/Edge extension. Install steps are in `symbiote-browser/README.md`. |
| `learning/` | Learning layer prototypes (`symbiote_algos.py` habit facts, `symbiote_me.py` learns you) and `perf_check.py`, the monthly diary speed check. The watcher runs the daily loop (`symbiote_cycle.py`) by itself. `symbiote_measure.py` (time table), `symbiote_clues.py`, `symbiote_combine.py`, `symbiote_guess.py` (first guess and receipts), `symbiote_checkin.py`, `symbiote_learn.py` (counting learner), `symbiote_review.py` (what looks wrong in a real stretch of data), `symbiote_filefacts.py`, `symbiote_timetable.py`, `title_words.py` and `title_words.json`. |
| `requirements.txt` | `numpy`, and on Windows `pycaw` (sound). |
| `tools/` | `keep_running.py` (the same restart loop in a console window; `symbiote_keep.bat` on Windows; the normal start already restarts the watcher without a window) and test programs: `live_signals_test.py`, `s0_measure.py` (the model run that worked: `python tools/s0_measure.py --no-pull --model qwen3:4b-instruct-2507-q4_K_M --words 600`). |
| `tests/` | Automated tests: `python -m pytest tests`. Extension tests: `node symbiote-browser/classify.test.js` and `node symbiote-browser/background.test.js`. |
| `docs/` | Five current documents; start with `docs/MASTER.md`. Old ones are in `docs/archive/`. |
| `results/` | Saved results from test runs on your PC. |
| `legacy/`, `vendor/` | Old first versions, and the bundled three.js. |

The test scripts write their newest result into the folder you run them in (ignored by git); the saved snapshots are in `results/`.
