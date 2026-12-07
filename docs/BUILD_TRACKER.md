# Symbiote: BUILD TRACKER

Updated in the same change as the code. [x] checked on real data | [~] built and tested, not yet proven on your PC | [ ] not started

## Phase 0: housekeeping
- [x] 0.1 Port-busy test failures: fixed
- [x] 0.3 `fullscreen_media` rule removed
- [x] 0.4 Sensitive-file feature removed (R-20). Old window probe moved to `legacy/`
- [x] 0.5 `requirements.txt` (numpy; pycaw on Windows). Not run on a clean PC (SH9)
- [~] 0.6 `tools/keep_running.py`: not yet run on your PC

## Phase 1: data pipeline (proof on a real week comes during testing, your call of 7 Dec)
- [x] DC1, DC2, DC2b collect, connect, measure: ran on your PC
- [~] DC2c, DC2d input listener: ran 6 Dec; horizontal scroll, scrollbar drag, back/forward, right click not checked
- [~] DC2e file events: checked against events written by the real watcher (7 Dec, Linux). No real `events.jsonl` from your PC yet
- [~] DC2f device reader: it was only on branch `phase0-dc2f`; now in `main`. Your 6 Dec `device.jsonl` was read
- [~] DC2g title words per minute
- [~] DC3 facts for Algos: needs 30 active minutes (had 7)
- [~] DC4 Me: needs 14 days (had 1)
- [~] DC5 review: run on 6 Dec only (`results/dc5_review_2026-12-06.md`); rerun on a real week

## Phase 2: guess, ask, learn. CLOSED in code (7 Dec); waiting for real use
Nothing is left to build in Phase 2. What remains is proof on real answers, which comes during the test week.
- [~] **GU1** 29 clues. Added 7 Dec: `file_open_burst`, `study_file`, `front_file_hot`, `front_file_loop`, `co_edit_group`, `pdf_reader`, `layout_split`, `mouse_heavy`, `time_of_day`. File facts use only what happened before each minute. On your 6 Dec data: split fired 1 minute, mouse 3; the file clues had no data (no events file). Built last: `browser_tag_mine` (a page you tagged with the same word as one of your labels leans to that label's kind; R-24). Open about it: the setup page does not yet list the tags you could use
- [~] **CK1 / SH4** check-in bubble. Ran on your PC 7 Dec: 3 taps and 1 ignored. None can be learned from: nothing was recorded in the minutes before them, and the guess shown came from 6 Dec 16:45. Fixed: only the last 5 minutes count
- [~] **LN1** counting learner. A labelled answer counts 1.5 times (R-21). Time-of-day habit learned after 5 answers in that part of the day. Not run on real answers
- [~] **SH3** setup page: the four choices, your labels, programs per label, study folders, PDF program, answer speed (R-23). Checked in headless Chrome; the programs list was used on your PC
- [~] **Daily loop** `learning/symbiote_cycle.py`, started by the watcher: measure, learn, guess once a day; retries after an hour if a step fails (R-22)
- [~] **Errors** from watcher, mascot and daily loop go to `symbiote_data.log`

## Phase 3: second brain (not started; not needed to ship the habit helper)
S2a readers and search, PB1 profile brain, MC2 mascot connected and weekly note, S3 graph, S5 update rules, S7 freeze formats, S8 local API and hands.

## Phase 4: shipping (NEXT; this is what stands between you and several testers)
Order I suggest: SH8 (data folder, agreement text, send-my-logs), then SH5 and the no-console fixes together with SH2 and SH1 (the installer, built by GitHub), then SH9 on a clean PC. SH6, SH11 and SH12 were built early (7 Dec, your call). Next: the setup page's look, then SH2 and SH1. SH7 and SH10 wait.
- [ ] **SH1** One-step Windows install that starts with Windows, including the mascot (today it is started separately)
- [ ] **SH2** One program with Python inside (decided). Open: built by hand or by GitHub
- [x] **SH5** Watcher restarts itself without a window, and says when it cannot. `python symbiote_watch.py` now starts a supervisor (`run`) that runs the watcher (`serve`) and starts it again after 5 s; 5 quick crashes in a row and it stops, writes `watcher_status.json`, and the mascot says so (once). A stop on purpose (`stop`, or the shutdown call) is the file `stop_requested` and is never restarted. The program starts itself through one function (`self_command`), so it also works once bundled; the folder picker no longer runs `python -c` and answers through a file. Run live on Linux (kill, restart, stop, crash loop); not run on Windows
- [~] **SH6** See what was learned without opening files: the page `/habits` (mascot menu, "What it has learned"). Shows the guess now and the clues behind it, each answer with what Symbiote would have said and which clue strengths it moved, time-of-day habits, and program uses. "Why" means the clues seen, not your reasons. Checked in headless Chromium with sample data; not on your PC or on real answers
- [ ] **SH7** Updates that arrive on their own (how: open)
- [x] **SH8** Three parts (all done; the privacy filter is a separate later item):
  - [x] **8a** Data kept in the user's folder (`~/.symbiote`, or `$SYMBIOTE_HOME`), not beside the program. One shared `symbiote_paths.py`; files an older version left beside the program are moved once at start, never over an existing file. Tested with 204 tests; not run on your Dell yet
  - [x] **8b** Agreement page `symbiote-agreement.html`, shown first; until it is accepted nothing is recorded (no front, input, device, daily loop, folders or browser tabs), and the pages redirect to it. The acceptance and its version are saved in `agreement.json` in the data folder; raising `AGREEMENT_VERSION` in `symbiote_paths.py` asks everyone again. The text is a draft: you edit the three `[EDIT]` places and anything that is not true for you
  - [x] **8c** "Send my logs" on the setup page (section 4): one AES-encrypted zip of everything in the data folder (all `.json` and `.jsonl` files, the logs, answers, guesses, learning files, each folder's events), not filtered. Left out: `session.json` (a live token), `.tmp` files, earlier exports. The password is made fresh each time, shown once with a copy button, never saved. Nothing is sent: the tester sends the zip, and the password by a different way. Needs `pyzipper` (in `requirements.txt`). The privacy filter is for later: until then the zip holds window titles, file names and tab addresses as recorded
- [ ] **SH9** First-run check on a clean Windows PC
- [ ] **SH10** Extension in the Chrome Web Store, unlisted
- [~] **SH11** Pages open in a window Symbiote owns (`symbiote_window.py`, pywebview). Without WebView2 or pywebview they open in the browser and the reason goes to `symbiote_data.log`. The window itself has never been run: no Windows here
- [~] **SH12** Ask about programs it does not know. `symbiote_procs.py` sees programs open and close (no window); a use is one run you had in front. After 5 uses, the next check-in you answer by tapping is followed by "Which of your things is this for?" (your things, Something new, Skip), once per program. The Windows process list has never been run: no Windows here. The agreement is now version 2, so you are asked to accept again

## Starting numbers (guesses; confirm or change after a week of answers)
| # | Number | Where |
|---|---|---|
| B-4 | A front or browser line holds 90 s at most; away after 120 s idle | measure, front |
| B-6 | Weekly facts need 30 active minutes | timetable |
| B-7 | The first two options swap about 1 time in 5 | check-in |
| B-9 | The starting rule is worth 6 votes; an answer 1.5, 3 or 6 (you choose in setup) | learn |
| B-10 | Top two within 2 points: no guess | guess |
| B-12 | A check-in looks at the 15 minutes before it (your call, 7 Dec) and needs data in 5 of them for a guess. The stored table rows stay 5 minutes (3 needed) | guess |
| B-13 | Many switches among 2 programs lean Doing; among 3 or more lean Stuck | clues |
| B-14 | A labelled answer counts 1.5 times | learn |
| B-15 | Hot file: top 5 with heat 2.0 or more. Tied files: link 0.6 or more. Burst: 3 opens a minute | filefacts, clues |
| B-16 | Mouse heavy: 4 drags or 8,000 pixels a minute with under 10 keys | clues |
| B-17 | Time of day speaks after 5 answers in that part of the day | learn |
| B-18 | Every clue's starting strength and lean | `learning/symbiote_clues.py` |

Settled by earlier work: live data has its own files, not `events.jsonl`; titles are saved for every program; the lock screen counts as away; title words are their own clue family.
