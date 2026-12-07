# Symbiote

A free, offline helper that watches how you work on your own computer, learns your habits from your own answers, and shows them back to you with a small mascot.

**Start here: [`docs/MASTER.md`](docs/MASTER.md).** It is the one file that says what is decided today, which document to open for each topic, and which decisions replaced which. If two documents disagree, the most recent decision wins, and MASTER.md says which one that is.

## What is in this folder

| Path | What it is |
|---|---|
| `install/` | `install.bat` (Windows) and `install.sh` (Mac/Linux): install the packages and make the shortcut or command. |
| `run/` | `symbiote.bat` / `symbiote.sh` start Symbiote. `keep_running.bat` is the same with a restart loop in a console window. |
| `src/` | All the program code. `symbiote_watch.py` is the watcher and local API. `symbiote_mascot.py` is the floating C-BOT mascot. `symbiote_front.py`, `symbiote_input.py`, `symbiote_device.py` are the readers (front window, keys and mouse, sound and lock). `symbiote_browser.py` receives from the browser extension. `symbiote_apps.py`, `symbiote_icons.py`, `symbiote_procs.py` give the setup page its list of programs and their icons. `symbiote_paths.py`, `symbiote_supervisor.py`, `symbiote_window.py`, `symbiote_export.py` hold the data folder, the restart loop, the pop-up window and the log zip. |
| `src/web/` | The pages: `symbiote-brain.html` (the living memory), `symbiote-setup.html` (open `/setup` while Symbiote runs), `symbiote-habits.html`, `symbiote-agreement.html`, and the bundled three.js in `vendor/`. |
| `src/assets/` | The mascot pictures and the Symbiote icon (`symbiote-icon*.png`, `symbiote.ico`). |
| `src/learning/` | The learning layer: clues, guess, check-in, counting learner, daily loop (`symbiote_cycle.py`), time table, habit facts, `title_words.py` and `perf_check.py`. |
| `extension/` | The Chrome/Edge extension. Install steps are in `extension/README.md`. |
| `tools/` | `keep_running.py` and test programs (`live_signals_test.py`, `s0_measure.py`, ...). |
| `tests/` | Automated tests: `python -m pytest tests`. Extension tests: `node extension/classify.test.js` and `node extension/background.test.js`. |
| `docs/` | Five current documents; start with `docs/MASTER.md`. Older ones are in `docs/archive/`. |
| `archive/old/` | Old and unused things: the first versions (`legacy/`) and saved results from test runs (`results/`). Nothing here is used by the program. |

Your recorded data is never in this folder: it lives in `~/.symbiote` (or `$SYMBIOTE_HOME`).
