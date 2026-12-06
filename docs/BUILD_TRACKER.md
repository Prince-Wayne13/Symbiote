# Symbiote: BUILD TRACKER (tick as we go)

**Rule:** this file is updated in the same change set as the code, before anything else. Each step has: state, what was done, how it was checked, and the decisions made. Order of work is from `MASTER.md` section 3 (data first). Newest decisions win (D-46).

Legend: [x] done and checked on real data | [~] done, not yet checked on real data | [ ] not started | [!] needs your word

## Phase 0: housekeeping
- [x] 0.1 Find why 12 tests fail on Linux with `tools/windows_tests.py --pytest`
  - Cause: the local server refused to reuse a port in TIME_WAIT (`allow_reuse_address = False`), so repeat runs ran out of the 20-port window ("no free port"). Now reuse is on except on Windows, where it stays off on purpose (another program could share the port). The test fixtures also close their sockets. Checked: 5 pytest runs in a row and the Windows runner give 0 failures.
- [x] 0.3 Remove the `fullscreen_media` rule from `tools/live_signals_test.py` (MASTER clash 10)
  - Checked: `--selftest` passes.
- [!] 0.4 Switch off the sensitive-file feature and the window reader's title filter? (R-11)
- [x] 0.5 Make `numpy` a declared dependency (Algos and Me need it)
  - `requirements.txt`; `install.sh` and `install.bat` install it if missing.

## Phase 1: data pipeline
- [x] **DC1** Collect: signals proved in `tools/live_signals_test.py` (earlier; front window and browser ran on your PC)
- [x] **DC2** Connect: `symbiote_front.py` samples the front window every second, writes `front.jsonl` on change and every 30 s. Wired into `serve()` in `symbiote_watch.py`. Settings: `front_enabled`, `front_poll_seconds`, `front_heartbeat_seconds`, `front_idle_seconds`. Errors go to `symbiote_data.log`.
  - Checked: ran on your PC 6 Dec; 330 lines, no errors in the log.
- [x] **DC2b** Measure: `learning/symbiote_measure.py` writes `time_table.jsonl` (5-minute rows, 1-minute slots). Browser rules from 5.16 stage B.
  - Checked: your real run gave 34 rows from 330 front and 46 browser lines; PDF stretch gave PDF seconds; Symbiote's own page ignored.
  - Fixed after the real run: lock screen (`lockapp.exe`) counts as away; Symbiote's own page and folder dialog are labelled `(symbiote)` and kept out of active time.
- [~] **DC2c** Input listener: `symbiote_input.py` runs the key, mouse and wheel hooks proved in `tools/live_signals_test.py`, writes one line per wall-clock minute to `input.jsonl` (kinds of keys only, D-41). Wired into `serve()` in `symbiote_watch.py`. Settings: `input_enabled`, `input_keys_enabled`, `input_mouse_enabled`, `input_move_poll_seconds`.
  - Checked: `tests/test_input.py` (Linux). Not yet run on your PC.
- [~] **DC2d** Measure reads `input.jsonl`: `learning/symbiote_measure.py` adds an `input` block (key kinds, shortcuts, clicks, scroll, mouse distance) and `input_n` to every 1-minute slot. A minute with no input lines is `input: null`, not zero (Decision Register R-2).
  - Checked: `tests/test_input.py`. Not yet run on real `input.jsonl`.
- [~] **DC2e** Measure reads file events: `learning/symbiote_measure.py` reads every folder's `events.jsonl` (under the Symbiote home, or `--events`) and adds a `files` block to each slot: your creates, edits and opens, files touched, top file, other-source events (sync, push, download), and the file in front (its name is in the window title). `files: null` when no events file was read.
  - Checked: `tests/test_input.py`. Not yet run on your real events files.
- [~] **DC2f** Device reader: `symbiote_device.py` writes one line per clock minute to `device.jsonl` (sound seconds and programs, seconds locked, battery percent, plugged in, charger changes). Wired into `serve()`. Measure adds a `device` block and `device_n` to every 1-minute slot; `device: null` = no line, and a `null` number inside = that reader could not read (sound needs `pip install pycaw`). Settings: `device_enabled`, `device_poll_seconds`, `device_sound_enabled`.
  - Checked: `tests/test_device.py` (Linux, fake readers). Not yet run on your PC.
- [~] **DC3** Feed Algos: `load_time_table`, `time_table_matrix`, `time_table_facts` in `learning/symbiote_timetable.py` (separate file, not inside `symbiote_algos.py`); CLI `python learning/symbiote_timetable.py facts time_table.jsonl`.
  - Checked: runs on your real front file; says "not enough yet" (7 active minutes, needs 30). Not yet checked on a full week.
- [ ] **DC3b** Connect Algos to something that runs. Checked in the code on 6 Dec: nothing reads Algos output. The watcher does not import it, the clues and combine step do not read it, and `symbiote_timetable.py` is standalone (its facts only print from the command line). Only `symbiote_me.py` imports Algos. Planned destinations: the five file clues in GU1 (`PIPELINE_MAP.md` 4b), the weekly habit facts, and Me (DC4). Until then the guess sees files only through the time table's per-minute `files` block.
- [ ] **DC4** Feed Me: add the time-table columns to Me's fingerprint
- [ ] **DC5** Read the results for a real week, list what is wrong, fix data first

## Phase 2: guess, ask, learn
- [~] **GU1a** First guess built, saved only, nothing asked: `learning/symbiote_clues.py` (16 clues, every one recorded even when silent or without data), `learning/symbiote_combine.py` (families, thin-data pull), `learning/symbiote_guess.py` (writes `receipts.jsonl`, one per 5-minute row; `explain` prints a receipt in plain words). Not built yet and listed in `NOT_BUILT`: title words, browser tags, split layout, sound, time of day, mouse_heavy, Algos file clues (hot, loop, co-edit).
  - Checked: `tests/test_guess.py` and a synthetic run measure -> guess -> explain. Not yet run on real `time_table.jsonl`; every strength is a starting guess.
- [ ] **GU1** Clues, combine, receipts (four options). Clues include the file side: `file_edit`, `file_open_burst`, `front_file_hot`, `front_file_loop`, `co_edit_group` (read from the time table `files` block and from Algos heat, loops and co-change). See `docs/PIPELINE_MAP.md` section 4b.
- [~] **FS1** Focus stream (R-19, proposed): `learning/symbiote_focus.py` gives each 1-minute slot a focus state (focused, not focused, or none) beside the four options; the reason (away, wandering, skimming) is saved but not reported, writes `focus.jsonl`, and reports per option ("Learning 3 h 15: focused 2 h 35 (80%), not focused 40 min; focus broke 4 times"). Command: `python learning/symbiote_focus.py report`.
  - Checked: `tests/test_focus.py` on made-up minutes. Not yet run on a real time table; every threshold is a starting guess. Not built: the option inside the rules, the check-in question "were you focused?" (CK1), learning the thresholds (LN1).
- [~] **UI1** Sharper pictures and a faster folder dialog (Windows): the mascot process is now DPI aware (setting `mascot_dpi_aware`), so its right-click menu is drawn sharply. The Add folder dialog is DPI aware too, and the C# behind it is compiled once into a cached DLL (`~/.symbiote/cache/`) and warmed in the background when Symbiote starts, instead of on every click.
  - Checked: the script text and the setting on Linux. **Not run on Windows.** If the mascot looks the wrong size or the dialog still lags, tell me what you see.
- [ ] **CK1** Setup labels and the check-in bubble
- [ ] **LN1** Counting learner

## Phase 3 and later
- [ ] MC2 mascot connected, weekly note
- [ ] P0, PB1, D0, L1, PL, S2a to S2c, S3, S5, N1, SC, H1, S7, S8, training

## Decisions made while building (tick when you confirm)
| # | Decision | Made by | Confirmed by you |
|---|---|---|---|
| B-1 | Live front-window data goes to its own file `front.jsonl` (beside `browser_tabs.jsonl`), not into `events.jsonl`, so the watcher's memory never sees an unknown line type | Claude, 6 Dec | [ ] |
| B-2 | The time table is its own file `time_table.jsonl`, rebuilt whole each run (closes the open question in Emergent decision 6) | Claude, 6 Dec | [ ] |
| B-3 | Front titles are saved for every program (privacy rules dropped, R-11) | follows R-11 | [x] |
| B-4 | A front or browser line holds for at most 90 s (5.16 stage B rule 1); front idle threshold for "away" is 120 s | spec + Claude | [ ] |
| B-5 | Lock screen counts as away; Symbiote's own page is separate from active time | Claude, from your real data | [ ] |
| B-6 | Weekly live-data facts need at least 30 active minutes, else "not enough yet" (FR-55) | Claude | [ ] |
| B-13 | Focus is a second stream beside the four options, not a fifth option (R-19, D-51) | Claude, from your words, 6 Dec | [ ] |

## Open items that block steps (from MASTER section 5)
- [!] What counts as "study" (which folders): blocks GU1 `app_label` and Algos study filter
- [!] Which program you read PDFs in (looks like Chrome from the data)
- [!] How much your answers count versus rule guesses (blocks LN1)
- [!] Does "which of your things is this for?" live in the check-in bubble (blocks CK1)
