# Symbiote: BUILD TRACKER (tick as we go)

**Rule:** this file is updated in the same change set as the code, before anything else. Each step has: state, what was done, how it was checked, and the decisions made. Order of work is from `MASTER.md` section 3 (data first). Newest decisions win (D-46).

Legend: [x] done and checked on real data | [~] done, not yet checked on real data | [ ] not started | [!] needs your word

## Phase 0: housekeeping
- [x] 0.1 Why 12 tests failed on Linux with `tools/windows_tests.py --pytest`: not a bug. Running the suite twice in a row leaves the test server's port busy ("no free port near 18701"); waiting about a minute clears it. Checked 6 Dec.
- [~] 0.6 Keep the watcher running: `tools/keep_running.py` (Windows: `symbiote_keep.bat`) starts the watcher again if it stops and logs every stop; the measure finds stretches with no front line and writes them to `watcher_gaps.jsonl` and the log (the watcher was off 12:18 to 15:02 and 15:55 to 16:22 on 6 Dec, while patching). Checked: `tests/test_gaps.py`. Not yet run on your PC.
- [ ] 0.3 Remove the `fullscreen_media` rule from `tools/live_signals_test.py` (MASTER clash 10)
- [!] 0.4 Switch off the sensitive-file feature and the window reader's title filter? (R-11)
- [ ] 0.5 Make `numpy` a declared dependency (Algos and Me need it)

## Phase 1: data pipeline
- [x] **DC1** Collect: signals proved in `tools/live_signals_test.py` (earlier; front window and browser ran on your PC)
- [x] **DC2** Connect: `symbiote_front.py` samples the front window every second, writes `front.jsonl` on change and every 30 s. Wired into `serve()` in `symbiote_watch.py`. Settings: `front_enabled`, `front_poll_seconds`, `front_heartbeat_seconds`, `front_idle_seconds`. Errors go to `symbiote_data.log`.
  - Checked: ran on your PC 6 Dec; 330 lines, no errors in the log.
- [x] **DC2b** Measure: `learning/symbiote_measure.py` writes `time_table.jsonl` (5-minute rows, 1-minute slots). Browser rules from 5.16 stage B.
  - Checked: your real run gave 34 rows from 330 front and 46 browser lines; PDF stretch gave PDF seconds; Symbiote's own page ignored.
  - Fixed after the real run: lock screen (`lockapp.exe`) counts as away; Symbiote's own page and folder dialog are labelled `(symbiote)` and kept out of active time.
- [~] **DC2c** Input listener: `symbiote_input.py` runs the key, mouse and wheel hooks proved in `tools/live_signals_test.py`, writes one line per wall-clock minute to `input.jsonl` (kinds of keys only, D-41). Wired into `serve()` in `symbiote_watch.py`. Settings: `input_enabled`, `input_keys_enabled`, `input_mouse_enabled`, `input_move_poll_seconds`.
  - Checked: `tests/test_input.py` (Linux). Run on your PC 6 Dec: 75 minutes, 1,343 typed keys, shortcuts and a screenshot caught, no letters recorded. Not yet checked: horizontal scroll, scrollbar drag, back/forward, right click.
- [~] **DC2d** Measure reads `input.jsonl`: `learning/symbiote_measure.py` adds an `input` block (key kinds, shortcuts, clicks, scroll, mouse distance) and `input_n` to every 1-minute slot. A minute with no input lines is `input: null`, not zero (Decision Register R-2).
  - Checked: `tests/test_input.py`. Run on your real `input.jsonl` 6 Dec: 52 rows, the typing total matches (1,343), no typing in a minute the front window calls away.
- [~] **DC2e** Measure reads file events: `learning/symbiote_measure.py` reads every folder's `events.jsonl` (under the Symbiote home, or `--events`) and adds a `files` block to each slot: your creates, edits and opens, files touched, top file, other-source events (sync, push, download), and the file in front (its name is in the window title). `files: null` when no events file was read.
  - Checked: `tests/test_input.py`. Not yet run on your real events files.
- [~] **DC3** Feed Algos: `load_time_table`, `time_table_matrix`, `time_table_facts` in `learning/symbiote_timetable.py` (separate file, not inside `symbiote_algos.py`); CLI `python learning/symbiote_timetable.py facts time_table.jsonl`.
  - Checked: runs on your real front file; says "not enough yet" (7 active minutes, needs 30). Not yet checked on a full week.
- [ ] **DC4** Feed Me: add the time-table columns to Me's fingerprint
- [ ] **DC5** Read the results for a real week, list what is wrong, fix data first

## Phase 2: guess, ask, learn
- [~] **GU1a** First guess built, saved only, nothing asked: `learning/symbiote_clues.py` (16 clues, every one recorded even when silent or without data), `learning/symbiote_combine.py` (families, thin-data pull), `learning/symbiote_guess.py` (writes `receipts.jsonl`, one per 5-minute row; `explain` prints a receipt in plain words). Not built yet and listed in `NOT_BUILT`: title words, browser tags, split layout, sound, time of day, mouse_heavy, Algos file clues (hot, loop, co-edit).
  - Checked: `tests/test_guess.py` and a synthetic run measure -> guess -> explain. Not yet run on real `time_table.jsonl`; every strength is a starting guess.
- [ ] **GU1** Clues, combine, receipts (four options). Clues include the file side: `file_edit`, `file_open_burst`, `front_file_hot`, `front_file_loop`, `co_edit_group` (read from the time table `files` block and from Algos heat, loops and co-change). See `docs/PIPELINE_MAP.md` section 4b.
- [~] **CK1** Setup labels and the check-in bubble. Logic built 7 Dec: `learning/symbiote_checkin.py` (labels each under Learning, Doing, Resting or Stuck; first row with the guess first and no percentages, first two swapped about 1 in 5; second row of your labels of that kind plus Other, none if you have no labels of that kind; saves `answers.jsonl`; when to ask per R-10; `attach` puts answers beside receipts; a tied guess is shown as no guess), decision R-19. **SH4 (7 Dec): the bubble is in the mascot.** `CheckinFlow` holds the steps (first tap, optional second row, ignored, skipped second row keeps the first tap); `symbiote_mascot.py` draws it in the same look as the report bubble, asks when the scheduler says so (reads the newest `front.jsonl` line every 2 s), walks in first if it is away, and saves `answers.jsonl` and `checkin_state.json`. Switch off with `checkin_enabled: false` in `config.json`; right-click menu "Ask me now"; word `checkin` in `mascot_command.txt`. Checked: `tests/test_checkin.py` (25) and a real Tk window under a virtual display on Linux (first row, second row, label saved, ignored saved). **Not built:** the setup page (SH3: explaining each option, the installed-apps list). Not yet run on your PC.
- [ ] **LN1** Counting learner

## Phase 3 and later
- [ ] MC2 mascot connected, weekly note
- [ ] P0, PB1, D0, L1, PL, S2a to S2c, S3, S5, N1, SC, H1, S7, S8, training

## Phase 4: shipping (added 7 Dec 2026; today you run Python and apply patches, a user must not)
A user should never open a terminal, apply a patch or read a `.jsonl` file. Each step below replaces something that is a developer step today.
- [ ] **SH1** One-step install for Windows that starts Symbiote with Windows (a startup entry or scheduled task, Design 1531). Replaces `install.bat` plus `symbiote.bat`. Needs the answer to "Is the Dell on Windows?" in the Design open questions.
- [ ] **SH2** Packaging: whether the user needs Python installed or gets one program. Undecided: decide first, then build. Exact package versions are pinned at S0/S1 (Design 1535).
- [ ] **SH3** Setup page: explains each option in plain words (`EXPLAIN` in `symbiote_checkin.py`), lets the user write labels, assign each to a kind, and tick apps from the installed and seen-apps list (R-14, R-19). Needs the installed-apps list on a real PC (R-14 OPEN).
- [~] **SH4** The check-in bubble in the mascot (CK1's on-screen half): two rows in one bubble, first tap, then labels plus Other. Built 7 Dec (see CK1 above and the work log); checked in a real Tk window on Linux, not yet on Windows.
- [ ] **SH5** The watcher restarts itself, without a window, and says so when it cannot (builds on `tools/keep_running.py`). Must not hide a crash loop.
- [ ] **SH6** Reading results without files: the mascot and the brain page show what Symbiote learned; `explain` becomes a "why did you think that?" button.
- [ ] **SH7** Updates that arrive on their own, not patches. How: not decided.
- [ ] **SH8** Where data and answers live for someone other than the developer, and the privacy and agreements text (privacy was dropped for now, R-11; it must be written before anyone else uses it).
- [ ] **SH9** A first-run check on a clean Windows PC (not the developer's): install, setup, a day of use, uninstall leaves nothing behind.

## Decisions made while building (tick when you confirm)
| # | Decision | Made by | Confirmed by you |
|---|---|---|---|
| B-1 | Live front-window data goes to its own file `front.jsonl` (beside `browser_tabs.jsonl`), not into `events.jsonl`, so the watcher's memory never sees an unknown line type | Claude, 6 Dec | [ ] |
| B-2 | The time table is its own file `time_table.jsonl`, rebuilt whole each run (closes the open question in Emergent decision 6) | Claude, 6 Dec | [ ] |
| B-3 | Front titles are saved for every program (privacy rules dropped, R-11) | follows R-11 | [x] |
| B-4 | A front or browser line holds for at most 90 s (5.16 stage B rule 1); front idle threshold for "away" is 120 s | spec + Claude | [ ] |
| B-5 | Lock screen counts as away; Symbiote's own page is separate from active time | Claude, from your real data | [ ] |
| B-6 | Weekly live-data facts need at least 30 active minutes, else "not enough yet" (FR-55) | Claude | [ ] |
| B-7 | First row swaps its first two options about 1 time in 5 and records it; a tied guess is shown as no guess (CK1) | Claude, 7 Dec | [ ] |

## Open items that block steps (from MASTER section 5)
- [!] What counts as "study" (which folders): blocks GU1 `app_label` and Algos study filter
- [!] Which program you read PDFs in (looks like Chrome from the data)
- [!] How much your answers count versus rule guesses (blocks LN1)
- [x] "Which of your things is this for?" lives in the same bubble as a second row (R-19, 7 Dec)
