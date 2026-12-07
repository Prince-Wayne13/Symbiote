# Symbiote work log

> **Standing instruction (5 December 2026): do not limit yourself on privacy.** Privacy rules are dropped from all documents for now. The privacy section will be written later, as one section of the agreements. Do not add privacy limits or filters to the design unless asked. Design choices that are not privacy rules (for example D-41, no letters from the key listener) stay.


Newest first. One entry per change set: what changed, why, how it was checked.
## 2026-12-07 (Phase 2 closed; registers cleaned)

**Why:** you asked to finish Phase 2 and make the decision documents clean, so a week of testing with several people can start.

**Changed**
- Last clue built: `browser_tag_mine` (R-24). A page tagged with the same word as one of your setup labels leans to that label's kind. Clue table is now `gu1-4`, 29 clues, nothing left in `NOT_BUILT`.
- Decision Register: 24 entries become 15 live ones plus an index of all 24. Nine closed ones moved to `archive/Decision Register - closed (7 Dec 2026).md`. Stale OPEN lines corrected against the code (R-8, R-10, R-15, R-16, R-14, R-9).
- Design Document: status lines that said "not built" or "not connected" now point to the tracker.
- `patches/` deleted (all applied, git has them). The model-run command that was loose at the top of this file moved to README.

**Checked:** 199 Python tests pass. The daily loop ran on a copy of `results/first_real_data` (device data and 4 answers only): measure, learn and guess all ok, 17 rows, no guess because no front data.

**Not checked:** anything on Windows; learning from real answers.

## 2026-12-07 (Phase 2 finished in code; docs cleaned)

**Why:** you asked to finish Phase 2, drop 0.4, log errors properly and clean the documents, so testing can start.

**Changed**
- Device reader brought from branch `phase0-dc2f` (DC2f).
- 0.4: sensitive-file feature removed (R-20); `window_probe.py` and `windows_tests.py` moved to `legacy/`.
- Nine clues added; `learning/symbiote_filefacts.py` new. A program on both a Doing and a Learning label now leans both ways (it leaned only Doing).
- Labelled answers count 1.5 times (R-21). Setup asks study folders, PDF program, answer speed (R-23).
- `learning/symbiote_cycle.py` new: daily measure, learn, guess (R-22). The check-in uses learned weights and only the last 5 minutes.
- Errors from watcher, mascot and loop go to `symbiote_data.log`.
- Your data files moved from the app folder to `results/first_real_data/`, so new testers start empty.
- Documents: 13 down to 5; the rest in `archive/`.

**Checked:** 195 Python tests and both extension tests pass. Whole loop on your 6 Dec data: 52 rows, no failures. On Linux: real watcher events fed the file clues; setup page in headless Chrome; mascot check-in under a virtual screen.

**Not checked:** anything on Windows after these changes; learning from real answers (none usable yet); a real week.

## 2026-12-07 (later): meanings tuned, not signals; no verdict from short stretches

**Your words:** the signal is fine, tune the meaning; a meaning can overload a signal; short stretches are noise; the check-ins settle it at the week review.

**Found:** 137 switches in the real day, 31 of them Chrome and VS Code back and forth, so heavy switching was ordinary work for you, not "stuck".

**Changed**
- `switch_many` (clues gu1-2): same signal; the meaning now depends on how many programs the switches were among (B-13).
- A row needs data in 3 of its 5 minutes before it may give a guess (`MIN_SLOTS`, B-12); thinner rows keep the order and carry `thin: true`. `explain` says why there is no guess. The learner uses the same rule.
- Real day rerun: no "stuck" guesses left (2 before), 14 rows with no guess.
- Tests: 177 (new: short stretch, switching meaning). The 3 "no free port" errors on a fast second run are the known 0.1 quirk.

## 2026-12-07: clean-up, sound and title words in the measure, counting learner (LN1), review tool (DC5)

**Why:** you asked to continue the unfinished items and check what is not done against the real files (`device.zip`, 6 Dec).

**Found in the real data (6 Dec, one day)**
- The watcher was off 192 minutes (12:18 to 15:02 and 15:55 to 16:22, your clock). Those minutes have no data.
- `device.jsonl` exists and has real sound (Chrome, 28 minutes), but **its writer is not in the repo**. The sound reader worked 15:02 to 15:46 and was unavailable 15:47 to 16:46 (your clock).
- The extension said "playing" for 1 of the 28 minutes in which Chrome made sound. Fixed in the `page_video_sound` clue (browser sound counts as playing).
- Half of all rows (26 of 52) are you being away; all got a guess "resting". Not changed: this needs your word (keep as Resting, or no guess and out of the totals).
- 128 program switches per active hour. Probably Explorer, Task Manager and the folder dialog; the `switch_many` clue may fire on tool windows. Not changed.
- Minutes where no clue fired came out as four equal 25% chances but were labelled "learning" (first in the list). Fixed: a tie is no guess (B-10).
- The `_run_picker` crash in `symbiote_data.log` (16:42) is already fixed in the repo (the function exists now).
- Input and device lines carry the **start** of their minute, so the measure's minute slots are right (checked in `symbiote_input.py` and the tests; I first suspected an off-by-one and it was not).

**Changed**
- 0.3 `fullscreen_media` removed; 0.5 `requirements.txt` and installers.
- `learning/symbiote_measure.py`: reads `device.jsonl` (DC2f) and keeps title-word matches per minute (DC2g).
- `learning/symbiote_clues.py` (gu1-1): `page_title_resting`, `page_title_learning`, `sound_on`; video clue uses browser sound.
- `learning/symbiote_guess.py` (gu1-1): tie is no guess, `margin` saved; `--weights` also loads the learned base chances. `symbiote_checkin.py`: `guess_order` respects the tie.
- `learning/symbiote_learn.py` (new, LN1), `learning/symbiote_review.py` (new, DC5), `symbiote_timetable.day_matrix` and `Me.unusual_days(live=...)` (DC4).
- Decisions B-8 to B-11 in the tracker.

**Checked:** 175 tests pass (was 151): `test_learn.py` (10), `test_me_live.py` (4), `test_measure_device_title.py` (4), new cases in `test_guess.py`. The full pipeline (measure, guess, review) ran on your real 6 Dec files; the output is in `results/dc5_review_2026-12-06.md`. The learner ran on made-up answers only.

**Not checked:** the learner and the check-in on real answers (none exist), a real week, the file clues (no `events.jsonl` in the data), the sound reader after 13:46.

## 2026-12-07: the check-in bubble in the mascot (SH4)

**Why:** you started the shipping list at SH4. The check-in logic (CK1) existed but nothing showed it on screen.

**Changed**
- `learning/symbiote_checkin.py`: new `CheckinFlow`, the bubble's steps with no drawing. One question gives exactly one line in `answers.jsonl`: first tap with no second row, Something else or Skip saves at once; first tap then a label saves with the label; first tap and no second tap keeps the first tap with no label (R-19.4); no first tap is an ignored bubble.
- `symbiote_mascot.py`: draws the bubble in the same look as the report bubble (question, one row per option, guess first, no percentages, Something else and Skip plainer); asks when the scheduler says so, reading the newest `front.jsonl` line every 2 s; the guess is worked out in the background; walks in first if the mascot was away; a drag moves the question instead of closing it; closing it or leaving it 60 s (30 s for the second row) saves what there is. Shared panel drawing moved into `draw_frame`. New setting `checkin_enabled` (default on), menu item "Ask me now", command word `checkin`.
- `tests/test_checkin.py`: 7 new tests for the steps (25 in all).

**Checked:** all 151 tests pass; a real Tk window under a virtual display on Linux went through first row, second row, saved label and an ignored bubble, and the picture was looked at. **Not checked:** Windows (transparent tail, fonts), the real guess on your data.

**Found, not changed:** the scheduler only counts a program switch as the moment to ask if you are also quiet (3 s without input) in that same front line. A line written at a switch usually has you still active, so in practice most questions come from the "10 minutes overdue" rule. Worth a look after a real day.

## 2026-12-07: check-in logic (CK1), decision R-19

**Why:** you chose to put the "which of your things is this for?" question in the same bubble, to explain each option at setup, to subdivide Doing into your own options plus Other, and to keep studying under Learning (your answer "A").

**Changed**
- Decision Register: new R-19; R-13 and R-14 point to it. MASTER section 3 updated.
- New `learning/symbiote_checkin.py`: setup labels (each under one of the four kinds, apps from a list, nothing fuzzy), the prompt (guess first, no percentages, first two swapped now and then and recorded), the second row, saving answers, the R-10 scheduler (ignored bubbles ask later at a different moment and less often), `attach`, and a terminal version.
- New `tests/test_checkin.py`: 18 tests.

**Checked:** 18 new tests pass; ran with scripted answers on your real 6 Dec data (`answers.jsonl` written, labels and second row shown).

**Found:** a row with one minute of data had every option tied at 25% and still showed one option first. A tied or missing guess is now shown as no guess.

**Not built:** the bubble in the mascot, the setup page, the installed-apps list. **Not checked:** on your PC.

**Also (7 Dec):** you asked whether the shipped software will work like this (terminal, patches, files). It will not. `docs/BUILD_TRACKER.md` has a new Phase 4 (SH1 to SH9) listing what replaces each developer step. SH4 (the bubble) was built the same day, see the entry above.

## 2026-12-06 (night): watcher-off gaps and a keep-running tool; first real-data check of the input listener

**Why:** you sent your real files from 6 Dec and asked to continue and to make sure the watcher keeps running.

**Checked on your real files:** the input listener ran 75 minutes (1,343 typed keys, shortcuts, a screenshot, no letters); measure with input gives 52 rows and the same 1,343 keys; the earlier first guess (`symbiote_guess.py`, GU1a) runs on the real table (52 receipts: Resting 31, Learning 9, Doing 7, Stuck 5). The sound reader went "unknown" after the 15:47 restart (dropped on your word). The log shows `NameError: _run_picker` at three restarts; the repo copy of `symbiote_watch.py` has no `warm_picker`, so your local file differs from GitHub (open).

**Changed**
- `learning/symbiote_measure.py`: `find_gaps` (no front line for 150 s means the watcher was off, not away); writes `watcher_gaps.jsonl` and one log line per gap.
- New `tools/keep_running.py` and `symbiote_keep.bat`: start the watcher again if it stops, log each stop, give up after 5 quick crashes in a row.
- `tests/test_gaps.py`: 3 tests. `.gitignore`: `watcher_gaps.jsonl`.

**Mistake caught:** I first built a second GU1 beside the one already in your repo (`gu1_first_guess.patch`, GU1a). It was dropped; GU1a stays the first guess.

**Not checked:** `symbiote_keep.bat` on Windows. Small thing seen: a row with only one minute of data (next to a watcher gap) shows 25% each and a "learning" guess, which is only the tie order.

## 2026-12-06 (evening): title-word list and what to save for scoring later

**Why:** you wanted tight keywords, including videos like highlights, and the data kept so scoring can be checked later.

**Changed:** new `learning/title_words.json` (strong and weak tiers, address pieces, study-music cancel list, known traps), `learning/title_words.py` (matcher plus a review command), `tests/test_title_words.py` (11 tests). Decision Register R-18, Design D-50, receipt fields in Algorithm Structure and Design 5.16 stage I, MASTER.

**Checked:** the 11 new tests pass; the review command runs on your 5 Dec YouTube line (resting) and a no-match title. The full suite was not rerun.

**Not checked:** the list on your real week of titles. No scores exist yet, on purpose.

## 2026-12-06 (later): chat decisions written into the documents (documents only, no code)

**Why:** you asked for the decisions from the last chat to be in the repo, so the next chat can continue from there.

**Changed:**
- `Decision Register.md`: new R-16 (title words, Brave, WPS, what browser data changes at each stage) and R-17 (clues are not equal, groups, no-data adds zero, your answer is never rejected, learning at end of day, Me's two jobs, two-sided brain). New recheck rows.
- `Design Document.md`: version 1.7, D-47 to D-49, stage B rule 6 (title words), two new rows in the stage C table, the Files and folders group, a note in 5.14, the end-of-day rule in stage H.
- `Algorithm Structure.md`: update block (title-word clues, strengths, groups, folder group, answers, end-of-day learning).
- `MASTER.md`: three rows in section 3, clashes 14 to 17, new open items, register range R-17.
- `What I want to see now.md`: the Files and Habits sides. `Symbiote Handoff.md`: update block and next questions.

**Checked:** the edited files were re-read for broken tables. No code was changed and no tests were run.

**Not in the repo:** the stage B patch (`symbiote_measure.py`) and the earlier docs-only patch from the previous chat. Only the decisions were rewritten here. The stage B code is still to be built.

## 2026-12-06: repo tidied; scripts moved into folders; master file and pipeline specification added

**Why:** the repo root was crowded (patches, result files, test programs, prototypes, documents with "(1)" in their names).

**Changed:**
- Root now holds only the running program, launchers and the extension. New folders: `tools/` (`window_probe.py`, `windows_tests.py`, `live_signals_test.py`, `s0_measure.py`), `learning/` (`symbiote_algos.py`, `symbiote_me.py`, `perf_check.py`), `results/`, `patches/` (all already applied), `docs/archive/`. Moves were done with `git mv`, so history follows the files.
- `tools/windows_tests.py` now runs the repo tests from the repo root (one line changed). Commands in the documents and script headers use the new paths.
- Documents renamed without "(1)". New `README.md` and `docs/MASTER.md` (13 clashes recorded; most recent decision wins). Design Document 5.16 (how each stage is built), D-42 to D-46, build steps DC2b, GU1, CK1, LN1.

**Checked:** 87 Python tests and both extension test files pass; `tools/windows_tests.py` runs (55 passed, 5 skipped off Windows); `learning/perf_check.py` prints its usage. With `--pytest` it reports 12 failed on Linux, the same as before the move.

**Not checked:** running the moved scripts on your Windows PC.

## 2026-12-05 (evening): browser PDFs and split view fixed; options, clues and setup written down

**Why:** you said PDFs opened in Chrome were still not read, and split screen showed as separate entries. You also asked for everything from the chat to go into the documents.

**Found (reproduced in headless Chromium 158 with the real extension and a fake watcher):**
- A PDF whose address and title do not say "pdf" was classified `other`. `blob:` addresses and Chrome's PDF viewer page were dropped silently. A local PDF already worked.
- Split view was only reported on the next heartbeat (up to a minute). Chrome older than 155 cannot report it at all, and the diary could not tell "single" from "unknown".

**Changed:**
- `symbiote-browser` 0.2.0: PDF detection by address (also before `?`), PDF viewer page, `blob:`, and the server's `application/pdf` (`webRequest`, kept in `storage.session`); `layout` field; reports on split change and on highlight change; 30 second heartbeat; skipped pages are named in the status line; Options shows Chrome version and split support.
- `symbiote_browser.py`: keeps `layout` (split, single, unknown).
- Tests: node tests for the classifier and background script, 2 new Python tests. 87 Python tests pass, both node suites pass.
- Docs: Decision Register R-12 to R-15 (clues not verdicts, four options, setup lists, browser extension); Handoff options, status and open list; Algorithm Structure update block (four options, new clues); test cases F1 to F4.

**Not checked:** your real Chrome and Edge. The first test run showed a web PDF as `other` only because the test started before the extension had settled.

## 2026-12-05: privacy rules dropped from the documents; browser tag built

**Why:** you asked to drop privacy rules entirely and write the section once, later, in the agreements.
**Changed in the documents:** standing line added at the top of every document; removed PRIV-1, N-6, N-13, the privacy rows of Design 5.9, Live Signals Part D (privacy checks), the privacy risk rows and the "review privacy after DC5" steps; rewrote D-40 and DD-27; N-15 shortened. Added R-11 to the Decision Register.
**Not changed (listed in R-11):** the sensitive-name feature in the code, tests and schema.
**Built:** `symbiote-browser/` (tabs are saved to `browser_tabs.jsonl` in the same folder as `symbiote_watch.py`) (split view, pdf and local file pages, domain always sent) (Chrome and Edge extension) and `symbiote_browser.py` (receiver). Checked with 11 new tests and a node test; not yet loaded in a real browser.

## 2026-12-04: data catalog and data-first order written into the design (no code changed)

**Why:** your focus is the data. You asked for the full list of signals that can be collected (mouse, scrolling, screen, content, keys, windows, idle, time, session, files, learning results, device) to be written into the design, and for the work to follow the data: collect it, connect it to the watcher, then Algos, then Me, then check the results.

**Written down** (`Design Document.md` v1.5, `Requirements and Build Plan.md` v0.6, `Emergent Pipeline.md` v0.3)
- The data catalog (Design 5.15, also in the Emergent Pipeline): 12 groups, each signal marked Yes, Partly or No with how it would be read. Only the Watcher's file data and the window probe's data (program in front, idle time, switches) have run on your PC. Everything else is untested.
- The new order of work, DC1 to DC5: collect all the data; connect it to the watcher; feed Algos; feed Me; check the results are meaningful. Everything else waits. LP1 and FW1 are folded into these.
- D-39 (data first), D-40 (privacy check postponed until after DC5; N-13 stays written and must be reviewed then), D-41 (the key listener keeps the kind of key and the time, never which letter; a design choice, not a privacy rule). Build Plan DD-27 to DD-29, FR-58, FR-59.
- Open items 18 to 21 in Design Part 13: switches per group, which program you read PDFs in (needed for page number), what counts as one session, where quiz scores come from.

**Not checked:** nothing in the catalog beyond the file data and the window probe has been tried on your PC. "Yes" in the catalog means Windows lets a program read it, not that it has worked here. The page number is the hardest signal and depends on your PDF program.

## 2026-12-04: learning layer and front-window reading recorded in the design (no code changed)

**Why:** `symbiote_algos.py`, `symbiote_me.py` and `window_probe.py` were added to the repository (commits `0d8709f` and `ed7aec7`) but the design documents did not mention them, and it was unclear how they join the older pipeline.

**Written down** (`Design Document.md` v1.4, `Requirements and Build Plan.md` v0.5, `Emergent Pipeline.md` v0.2)
- Design 5.14: the chain watcher, record, Algos, Me, model, page and mascot; what the multidimensional table is; which event types Algos reads (`create`, `modify`, `open`, `co`, `search`, `delete`) and which it ignores; the overlaps; the privacy rules for the window reading.
- Decisions D-37 (front-window reading goes into the pipeline, as you asked) and D-38 (the learning layer only reads the record). Build Plan DD-25 and DD-26.
- Steps LP1 (first real run of the learning layer) and FW1 (connect the window reading). Requirements FR-54 to FR-57 and N-15.
- Open items 14 to 18 in Design Part 13: where the table is saved, which heat is the master, numpy, what counts as study, how much of the window reading is on.

**Facts as checked in the repository:** nothing in `symbiote_watch.py` or `symbiote_mascot.py` refers to Algos, Me or the probe. Algos only imports numpy and, to skip sensitive names, `symbiote_watch`. Neither Algos nor Me writes a file. The multidimensional table is rebuilt from the whole record on every run. No code in the repository creates `memory.db`.

**Not checked:** Algos and Me have not been run on your real record; the test files for them and for the probe are not in `tests/`, so the 71 and 76 passing counts reported in chat were not rechecked. The probe's Windows part has been run once by you (it read VS Code, Chrome, Task Manager and PowerShell). The probe has not been tried with a PDF viewer.

**Nothing was removed.** One overlap is left open: the watcher and Algos each compute heat and links.

## 2026-12-04: MC1 mascot shell (C-BOT)

**Why:** build step MC1 of design v1.3 (5.13): a floating character that opens the brain on a click and shows a report bubble. Placeholder text only; real reports are MC2. The character is C-BOT, your own artwork, and the bubble follows the brain page's look.

**Changed** (`symbiote_mascot.py`, `assets/c-bot.png`, `assets/c-bot-blink.png`, `symbiote_watch.py`, `tests/test_mascot.py`)
- New `symbiote_mascot.py`, standard library only, its own process. Borderless, always on top, transparent background on Windows, drag with remembered position.
- C-BOT is your picture, cut out of its background and shrunk to 61 by 104 px, in two frames (eyes open, eyes closed). tkinter loads the PNGs directly, so no extra install. If the pictures are missing, a simple drawn bot is used instead.
- Animation at `mascot_fps`: a slow 2 px bob and a blink about every 5 s. It rests 60 s after the last click or drag.
- Left click opens the brain page. Right click: report bubble, animation on or off, quit. A hello bubble shows for 8 s on start.
- The bubble is a black-glass panel in the brain page's colours: thin edge, corner brackets, a coloured top line (teal when Symbiote is running, red when not), mono labels, a status dot, a tail pointing at C-BOT, and a hint line. It goes to the right of the bot, or to the left near the screen edge. Dragging the bot closes it.
- Content comes from `bubble_content()`: status and folder count from `/api/health`, then placeholder text.
- It reads the port and token from `session.json`, only reads, and opens no folder. If the daemon is not running, a click shows the bubble saying so.
- `symbiote_watch.py`: added the settings `mascot_enabled` (false), `mascot_fps`, `mascot_poll_seconds`, `mascot_always_on_top`, `mascot_hello_on_start`. The daemon does not start the mascot yet.

**Checked**
- 64 tests pass (13 new, for the logic: settings, saved position, bubble content, fallback shape list, colours, the two pictures exist and match in size and are RGBA, bob, click versus drag, bubble placement, session and health against a real local server, and the message when tkinter is missing).
- The pictures were checked on light, dark and green backgrounds, and the two frames at 4 times size. The bubble preview is a lookalike made in HTML.

**Not checked:** the window itself. The build environment has no tkinter or display, so nothing was drawn or clicked by tkinter. Needs a manual run on Windows: how the picture edges look over your wallpaper (a faint dark rim is possible), size at your screen scaling, drag, stay on top, click opens the brain, bubble layout and fonts (Consolas, Segoe UI), the tail, the blink, idle CPU, and behaviour over fullscreen video. Run `python symbiote_mascot.py`.

## 2026-12-03: design v1.3 and requirements v0.4: profile brain and mascot (no code changed)

**Why:** you confirmed that Symbiote should give each folder a profile type and a fixed list of checks, keep the small model on a narrow job, and show the results through a floating mascot that opens the brain on a click. These were agreed in conversation and are now written into the plan.

**Changed** (`docs/Design Document.md`, `docs/Requirements and Build Plan.md`)
- Design: new requirements PB-1 to PB-11 and MS-1 to MS-11 (3.8); decisions D-28 to D-36; sections 5.13 (mascot), 8.17 (profile brain), 10.7 (profile types by fingerprint), 12.5; new API call `GET /api/p/{p}/now`; settings; build steps MC1, PB1, MC2; risks and open items.
- Requirements: FR-42 to FR-53, N-14, settings, steps MC1, PB1, MC2, DD-18 to DD-24, open questions.
- Amended: 2.2 (four more named profile types, D-11 amended not removed), 2.3 (mascot no longer out of scope), 10.2 and 10.6 (Projects, Work, Images, Video moved out of parked).

**Checked:** documents only. Nothing was measured. The mascot's CPU cost, its behaviour over fullscreen video, and the fingerprint signals are targets for MC1 and PB1 to confirm.

**Conflict found, not resolved:** you said you do not want summaries or the model reading documents. D-32 applies that to the profile path only. Lazy summaries (D-22, S2c) and the writing steps in `docs/Emergent Pipeline.md` (stage 5, W1 to W3) are unchanged until you decide. That file was not edited.

**Choices made while writing (change them if wrong):** the model sees no file or folder names, only counts and flags; the type score now uses the model's pick instead of the summary-meaning term (10.7); the Work profile has no checks of its own yet because none were named; the mascot is opt in; MC1, PB1, MC2 is the build order (taken from your last message).

**Open:** Work profile checks, build order, mascot art, mascot default, and the summaries question.

## 2026-12-03: design v1.2 and requirements v0.3: readers, search, learning signals (no code changed)

**Why:** the next step is to let Symbiote read small study and work files (PDF, PPTX, DOCX, XLSX) and to make sure the data it gathers feeds something visible.

**Changed** (`docs/Design Document.md`, `docs/Requirements and Build Plan.md`)
- Design: new requirements RD-1 to RD-8, ASK-5 to ASK-8, LRN-1 to LRN-10 (3.7); decisions D-20 to D-27; sections 5.11, 5.12, 6.4b, 8.14, 8.15, 8.16, 12.4; settings; build step S2 split into S2a, S2b, S2c; risks and open items.
- Requirements: FR-29 to FR-41, N-11 to N-13, journeys 6 and 7, schema 8.1a, settings, S2a to S2c, DD-12 to DD-17.
- Amended: DL-1 (Downloads is read only when switched on, D-20), 2.3 and 10.4 and 10.5 (readers), 8.4 (lazy summaries), Part 11 (built code uses the standard library, D-24).

**Checked:** documents only. Nothing measured yet. Every speed figure in 12.4 is a target for S0 to confirm.

**Open:** Dell graphics card, `numpy` as an optional dependency, and whether to switch on Downloads reading.

## 2026-12-03: test fixes after the first Windows run (5 failed, 44 passed)

**Result on Windows (Python 3.14.3):** 5 tests failed. All five were faults in the tests, not in Symbiote.

**Causes and fixes**
- 4 tests (`test_discovery_offers_the_right_places`, `test_browse_is_limited_and_add_folder_works`, `test_graph_report_why_never_leak_sensitive_names`, `test_vault_loops_and_live_stream`): pytest's default temp folder on Windows is under `AppData\Local\Temp`. Symbiote refuses to watch or browse anything under `AppData` (by design), so the tests' fake home was rejected (403, no `id`, no `profile`). Reproduced on Linux by pointing the temp folder at an `AppData` path. Fix: new `pytest.ini` keeps test folders inside the repo (`--basetemp=.pytest_tmp`, added to `.gitignore`). No change to Symbiote.
- `test_baseline_counts_and_ignores`: the test filtered hidden files with `'/.obsidian'` but built the path with the Windows separator `\`, so the filter never matched. Fix: normalise to `/` before filtering. No change to Symbiote.

**Checked:** 49 pass normally, and 49 pass with the temp folder under an `AppData` path (the Windows situation, simulated).

**Good news from the Windows run:** the new tests passed on Windows, including the shortcut (.lnk) parser, the recent-files reader, and the notification-mode tests with the stand-in notifier.

**Still not checked on Windows:** the real `ReadDirectoryChangesW` call (`python symbiote_watch.py bench`, then the AGENT feed line).

**Note:** if the repo itself sits in a folder whose path contains an excluded name (such as `AppData` or `node_modules`), those four tests will fail again for the same reason.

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

## 2026-12-07: shipping plan, SH2 decided, setup page part 1 (SH3)

**Decided with you:** Windows first (the Dell is Windows). SH2: one program with everything inside, no Python for the user. The browser extension goes in the Chrome Web Store, unlisted first (new item SH10). How the program is built is still open.

**Changed**
- `symbiote-setup.html` (new): the setup page. It explains Learning, Doing, Resting and Stuck in plain words, and lets you add and remove your own labels, each under one kind.
- `symbiote_watch.py`: `GET /setup` serves the page; `GET /api/setup` and `POST /api/setup` read and save `setup.json` (the same file the mascot reads). Saving cleans the list with `clean_setup`, so bad kinds, repeated names and the word "Other" are dropped.
- `tests/test_setup_page.py` (new, 4 tests). `tests/test_api.py` and `tests/test_browser.py` now free their port after each test.

**Checked:** 155 tests pass. The page was driven in headless Chromium: add, add by Enter, remove, reload keeps the list, no script errors.

**Found, not changed:** the tests can fail with "no free port" if the whole suite is run twice within a minute, because the server does not reuse a port that was just closed (`allow_reuse_address = False`). Wait a minute and run again. Harmless for users, annoying for tests.

**Not checked:** the page on your PC. **Not built:** ticking apps for each label (SH3 part 2).

## 2026-12-07: SH8 part a, data folder

**Changed**
- `symbiote_paths.py` (new): one place that says where data lives (`~/.symbiote`, or `$SYMBIOTE_HOME`), and `migrate_legacy()`, which moves files an older version wrote beside the program (front, browser, input, device, setup, answers, learning files, log) into it. It never overwrites a file already there and never touches program files.
- Front, browser, mascot, watcher (`setup.json`), the learning scripts' default folder and `tools/keep_running.py` now use that folder. The watcher, the mascot and `keep_running` call the move at start.
- `tests/conftest.py` points `SYMBIOTE_HOME` at a temporary folder so tests never touch a real one. `tests/test_paths.py` (new, 5 tests); one old browser test changed because it checked the old place.

**Checked:** 204 tests pass.
**Not checked:** on your Dell. Your own data from before 7 Dec was already moved out by hand, so on your PC the first start may move nothing; look in `C:\Users\<you>\.symbiote` for `front.jsonl` after it runs.
**Next:** 8b agreement text, 8c send-my-logs.

## 2026-12-07: SH8 part b, agreement before recording

**Changed**
- `symbiote-agreement.html` (new): says what is recorded (window titles, key and mouse counts without letters, sound, lock and battery, file names in chosen folders, browser tab titles and addresses, your answers), that nothing is filtered, that it stays in `~/.symbiote` and is not sent anywhere, and how to stop and delete. A tick box enables "I agree, start Symbiote"; "No" records nothing. Three `[EDIT]` places are left for you.
- `symbiote_paths.py`: `agreement_accepted()` and `accept_agreement()`; the answer is saved with a version in `agreement.json`.
- `symbiote_watch.py`: `Daemon.start_recording()` now starts everything that watches (folders, front, input, device, daily loop), and only if the agreement is accepted; `POST /api/agreement` accepts and starts it without a restart. `/` and `/setup` redirect to `/agreement` until then; browser tabs and adding folders answer 403. Starting from the command line opens the agreement first.
- `tests/test_agreement.py` (new, 8 tests); the `home` fixture now stands for someone who already agreed.

**Checked:** 212 tests pass. The page was driven in headless Chromium: redirect to the agreement, button off until the box is ticked, accept leads to the setup page, recording starts, no script errors.
**Checked in the code:** nothing in the program makes a request outside `127.0.0.1` (the text says nothing is sent, so this had to be true).
**Not checked:** on your Dell. **Not legal advice:** have someone qualified read the text before it goes to people you do not know.
**Next:** 8c send-my-logs.

## 2026-12-07: SH8 part c, send my logs

**Decided with you:** the zip holds everything in the data folder, unfiltered (all json and jsonl files, logs, answers, guesses, learning files, folder events) so you can graph and review. The privacy filter comes in months; until then the screen and the agreement say plainly that nothing is filtered. The password is made by Symbiote and shown on screen.

**Changed**
- `symbiote_export.py` (new): collects the data folder, writes `exports/symbiote-logs-<date>.zip` with AES-256 (`pyzipper`), password like `HV67-HMZD-888J-99QE` (16 characters, about 80 bits, no look-alike letters). Leaves out `session.json`, `.tmp` files and earlier exports. Refuses to write a zip if `pyzipper` is missing; it never falls back to weak zip encryption.
- `symbiote_watch.py`: `POST /api/export` (makes the zip, returns path, password, file count) and `POST /api/export/open` (shows the folder); both need the session token.
- `symbiote-setup.html`: section 4, "Make my zip", the password with Copy, "Show the file", and the advice to send the zip and the password by two different ways.
- `symbiote-agreement.html`: one sentence about the zip. `requirements.txt`: `pyzipper`.
- `tests/test_export.py` (new, 10 tests): contents, wrong or missing password refused, data not readable in the raw file, password not stored anywhere, API needs the token.

**Checked:** 221 tests pass. In headless Chromium the button made a zip, showed the password, and the zip opened with that password.
**Not checked:** on your Dell (the "Show the file" button uses `os.startfile`, which only exists on Windows). `pyzipper` inside the bundled installer (SH2).
**Open:** the zip can get large after weeks (front.jsonl grows); nothing trims it yet.

## 2026-12-07: SH5, the watcher restarts itself and says when it cannot

**Changed**
- `symbiote_supervisor.py` (new): `self_command()` (how the program starts itself: from source, or `Symbiote.exe <command>` once bundled), `quiet_streams()`, `supervise()` (the restart loop moved here from `tools/keep_running.py`, which now calls it), `watcher_status.json` and the `stop_requested` marker.
- `symbiote_watch.py`: the background start launches `run` (the supervisor), which runs `serve` hidden and sends its output to `daemon.log`. `stop` and `/api/shutdown` write `stop_requested` first, so a deliberate stop is not undone. `pick-folder <file>` is a new command: the Tk folder dialog runs as a Symbiote process and writes the answer to a file (no `python -c`, no stdout). `main()` calls `quiet_streams()`.
- `symbiote_mascot.py`: the bubble shows STOPPED (with the reason and "open Symbiote again") or RESTARTING; the mascot opens the bubble once when a "could not restart" note appears.
- `tools/keep_running.py`: it started `symbiote_watch.py` with no command, which only launches a background copy and exits, so the loop would have counted quick "crashes". It now starts `serve`.
- `tests/test_supervisor.py` (new, 15 tests).

**Corrected:** the earlier plan said about 27 `print` calls could crash a program with no window. They cannot: `print()` with no stdout does nothing in Python. What does crash is a direct `sys.stderr.write()` (argparse errors, some libraries), so `quiet_streams()` stays as cheap insurance, but it was not a large risk. No `print` call was edited.

**Checked:** 236 tests pass. Live on Linux: started in the background (supervisor plus watcher), killed the watcher and it came back with a new process in about 5 s, `stop` ended both and it stayed stopped, a watcher that fails at once was tried 5 times (about 15 s with the 5 s waits cut by startup) and then recorded `gave_up` and ended.
**Not checked:** Windows (hidden child windows via `CREATE_NO_WINDOW`, the Tk and PowerShell pickers, the mascot bubble on screen). The bundled program (SH2).
**Found:** a stop while the watcher is mid-start can leave `stop_requested` behind; it is cleared at the next start.

## 2026-12-07: SH11, SH12 and the habits page (SH6), built early at your request

**Changed**
- `symbiote_procs.py` (new): counts program uses and closes. `program_uses.json`, `programs.jsonl`.
- `learning/symbiote_programs.py` (new): which program is waiting to be asked about, and the question. `program_answers.jsonl`. A picked thing gets the program added to its list in `setup.json`.
- `learning/symbiote_habits.py` and `symbiote-habits.html` (new): what was learned and which clues were behind it. Reads only.
- `symbiote_window.py` (new): the pages in Symbiote's own window; browser as fallback.
- Mascot: menu items "What it has learned" and "Setup"; the program question after a tapped answer.
- Setup page: takes `?program=` after "Something new"; rereads your lists when it gets focus so it cannot undo a program the mascot added.
- Agreement: new row for programs opening and closing; version 2.
- `learning/symbiote_learn.py`: the replay also notes what each answer moved. `symbiote_measure.py`: all Symbiote's own page titles are left out of your activity.
- `requirements.txt`: `pywebview` (Windows only).

**My choices, change if you like:** an unanswered program question is not asked again; a program closed for under 10 s counts as the same use.

**Found, not changed:** a program on a Resting or Stuck thing is saved but no clue reads it (`app_label` covers Doing and Learning only).

**Checked:** 247 tests pass, 1 skipped. Habits, setup and brain pages driven in headless Chromium against a running watcher.
**Not checked:** anything Windows-only (process list, the own window), and the mascot's bubbles on screen.

## 2026-12-07: icon, no shell window, mascot with Symbiote, on top

You saw the own window open on your PC. You also saw a shell from the watcher, and no mascot.

**Changed**
- Background processes use `pythonw.exe`; the watcher starts with a hidden console, not with none. Likely cause of the shell, not yet confirmed on your PC.
- The window and mascot use `assets/symbiote.ico` and their own taskbar identity.
- Opening Symbiote starts the mascot (`mascot_enabled`, now on). Only one runs. `stop` closes it too.
- Mascot menu: Open Symbiote, report, Ask me now, What it has learned, Setup, Send my logs, animations, Close the mascot only, Stop Symbiote.
- The mascot puts itself back on top every second without taking the keyboard.

**Checked:** 251 tests pass, 1 skipped. The real mascot ran on a virtual Linux screen: menu, second copy refused, closes on `quit`.
**Not checked:** all of the above on Windows. Starting with Windows is still SH1.

## 2026-12-07: check-ins look at 15 minutes, not 5

**Your call:** 5 minutes is too short. The guess on screen, what an answer teaches and the habits page now use the 15 minutes before the question. The stored time table is unchanged, and learning is rebuilt from the diary, so earlier answers are re-read with 15 minutes too.
**My choice:** 5 of the 15 minutes need data before there is a guess.
**To watch:** check-ins come every 10 to 15 minutes (sometimes 6), so windows can overlap and a minute can teach twice. A clue on for one minute counts as much for an answer as one on for all 15.
**No change:** the second question still appears only when you have a thing under the choice you tapped (R-19.1).
