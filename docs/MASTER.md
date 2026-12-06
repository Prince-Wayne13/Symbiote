# Symbiote: MASTER (start here)

> **Standing instruction (5 December 2026): do not limit yourself on privacy.** Privacy rules are dropped from all documents for now. The privacy section will be written later, as one section of the agreements. Do not add privacy limits or filters to the design unless asked. Design choices that are not privacy rules (for example D-41, no letters from the key listener) stay.

**Written:** 5 December 2026
**What this file is:** the one place that says what is true today. It does not replace the other documents; it points to them and settles clashes between them.
**The rule (D-46):** if two documents disagree, **the most recent decision wins**. This file records each clash and which side won. If you decide something new, write it in the Decision Register first, then change the matching row here.

**How recent is a source? (newest first)**
1. Decision Register entries R-11 to R-15 (5 Dec 2026) and this file
2. `Algorithm Structure.md` (5 Dec, draft; the idea is decided as R-12, the numbers are guesses)
3. Design Document decisions D-39 to D-41 and `Emergent Pipeline.md` v0.3 (4 Dec)
4. Everything else, by the date written in it. The Handoff note is a summary of one day, so it is older than the Register.

---

## 1. What Symbiote is

A free, offline helper that lives on your computer. It watches your folders and how you use the computer, asks "what are you doing?" now and then, learns your habits from your own answers, and shows them back through a brain page and a small mascot (C-BOT). Code makes every fact. The model only puts facts into words (D-6).

## 2. Which document to open

| Document | What it holds | Open it when |
|---|---|---|
| **MASTER.md** (this) | What is true today, clashes, open items | First, always |
| `Decision Register.md` | Every serious decision: what was argued, the verdict, what to recheck (R-1 to R-15) | You wonder why something is the way it is |
| `Design Document.md` | The full plan: requirements, decisions D-1 to D-46, architecture, the data catalog (5.15), **how each pipeline stage is built (5.16)**, schema, algorithms, build order (12.1) | You are about to build something |
| `Algorithm Structure.md` | The six layers (read, measure, clue, pair, combine, learn), the double-counting guard, receipts and the error ladder | A guess is wrong and you want to find why |
| `Emergent Pipeline.md` | Order of work (data first, DC1 to DC5), the data catalog, the model track, join points | You plan the next step |
| `Symbiote Handoff.md` | A short note to paste into a new chat; how to work with you; the next questions | You start a new chat |
| `Live Signals Test Cases.md` | Tests to run on your PC (A to C, and F1 to F4 for the browser) | You test a signal or the guesses |
| `symbiote_meaning_rules.md` | The starting rules, now read as clues | You tune a clue |
| `Requirements and Build Plan.md` | The older requirements and journeys | You need the original requirements |
| `What I want to see now.md` | What the first visible milestone must look like | You work on the page |
| `WORKLOG.md` | One entry per change set, newest first | You want to know what changed and how it was checked |
| `archive/` | Old notes kept for history | Never needed |

---

## 3. What is decided today

| Topic | Decided | Written in |
|---|---|---|
| Order of work | Data first: DC1 collect, DC2 connect to the watcher, **DC2b measure (next)**, DC3 feed Algos, DC4 feed Me, DC5 check the results are meaningful. Then GU1 first guess, CK1 setup and check-in prompt, LN1 counting learner. Everything else (model wording, weekly note, search, mascot words) comes after | Design 12.1, Emergent Pipeline |
| Meaning rules | A rule is a **clue**, not a verdict. All clues are added into a spread of chances over the options; your answers change the weights. Wrong guesses are lessons. Review after one week | R-12, D-42, Algorithm Structure |
| Options in the check-in | **Learning, Doing, Resting, Stuck**, then "Something else" and "Skip". Your own words (coding, logo design) are labels from setup, not buttons | R-13, D-43 |
| Setup | You write what you use the PC for, then tick apps from a list (Windows' installed apps plus programs the watcher has seen). Never free-typed search. A browser starts as "both" | R-14, D-44, Design 5.16 stage F |
| Browser data | A Chrome/Edge extension sends page kind, site, title, address, sound and layout (split, single, unknown) to `browser_tabs.jsonl`. PDFs are recognised by address, Chrome's PDF viewer page, `blob:` addresses and the server's `application/pdf`. Split view needs Chrome 155 or newer. Page text is **not** read | R-15, D-45 |
| Where live data goes | A separate **time table** beside the file table. One row = 5 minutes, holding five 1-minute slots. A row points to a file only when one was in front | R-2 |
| Check-in: when | About every 10 to 15 minutes, at a program switch when you are not typing or scrolling, sooner when the guess is unsure. If ignored, it asks at a different moment and less often. No quiet check for full-screen or Focus Assist | R-10 |
| Check-in: what it shows | The whole list at once, the guess first then the rest in order, no percentages, every option looks the same, the first two swapped now and then, always ending with "Something else" and "Skip". It saves the list, the order, the swap and your pick | R-2 |
| Pipeline | Nine stages A to I (read, measure, clue, pair, combine, setup, show, learn, receipt). Each guess saves a receipt; wrong guesses are traced bottom up and stopped at the first wrong layer | Design 5.16, Algorithm Structure 7 |
| Learner | Counting first. The small net (Me) joins at about 75% right and runs next to counting; if it does worse, counting is shown | Algorithm Structure 6 |
| Privacy | Dropped from all documents for now. Written later, once, in the agreements | R-11, D-40 |
| Kept on purpose | D-41 (the key listener never records which letter). The API only on this PC with a token, writes only inside `_symbiote/`, path checks. The watcher accepts exactly one outside caller: the extension, by fixed ID, for the session token and the tab route | R-11, R-15 |
| Code and model | Code computes facts, the model only words them, every number is checked | D-6 |
| Memory and speed | Rebuild from the whole diary each run; run the speed check monthly; the compact memory is parked | R-4, R-5 |
| Mascot | The new C-BOT drawing. A viewer only: it shows what the daemon computes | R-9, D-33 |
| Repo layout | The running program in the root (watcher, browser receiver, mascot, page, launchers, extension). `learning/` for the learning layer, `tools/` for test programs, `docs/`, `results/` for saved test results, `patches/` (all applied, safe to delete) | `README.md` |

---

## 4. Clashes between documents, and who won

| # | Topic | Older says | Newer says | Winner | What is left to do |
|---|---|---|---|---|---|
| 1 | Check-in options | Handoff "Decided": 8 options (Studying or reading, Editing or fixing, Writing, Watching or listening, Office work, Coding, Break, Stuck). R-9: "the wording is fine" | R-13 (5 Dec): four options | **Four options** | The check-in mock-up still shows the old words |
| 2 | Is the option list decided? | R-2: the list of options is OPEN | R-13 | **Decided** | none (R-2 now points to R-13) |
| 3 | Meaning rules | `symbiote_meaning_rules.md` and `live_signals_test.py`: each rule gives a verdict and an action | R-12 | **Clues** | The code still treats each rule as a verdict until GU1 is built |
| 4 | Are meanings designed? | R-7: "Not yet designed" | R-10 to R-14 | **Designed** | Build it (GU1, CK1) |
| 5 | Window titles | The old privacy rules (removed 5 Dec) and the archived note: window titles are never saved. D-37: titles only for allowed editors | D-40, R-11, R-15 (5 Dec): privacy dropped, the browser extension keeps title and address | **Titles and addresses are kept for browser pages** | The window reader in the code still drops titles of non-editor programs; the sensitive-file feature is still in the code. Switching them off is OPEN (R-11) |
| 6 | Browser data in the catalog | Design 5.15 and Emergent Pipeline: the web address is "No", the site is "Partly" | R-15, D-45 | **Yes, from the extension** | Both catalogs updated 5 Dec |
| 7 | Privacy check timing | Emergent v0.3: privacy check postponed until after DC5 | D-40, R-11 | **Dropped, written later in the agreements** | none |
| 8 | "Which habits are off limits to track?" | Emergent Pipeline, decision 5 | R-11 | **Superseded** | none |
| 9 | Which document wins | Design Document: "This document is the plan. Where the others differ, this one wins" | D-46 | **The most recent decision wins; this file records it** | none |
| 10 | Full-screen | Meaning rules: `fullscreen_media` rule (30+ s full-screen is video, game or presentation). R-10: OPEN | Your words: full-screen means nothing | **Drop the rule** | Not yet removed from `live_signals_test.py` |
| 11 | Nudges held in deep focus | Meaning rules: nudges held during deep focus, Focus Assist, full-screen | R-10: the check-in is not a nudge, so it is allowed through | **The check-in is allowed through** | Say so once in the rules file (done in its 5 Dec note) |
| 12 | Test counts | Handoff: 42 tests; later notes: 70 | Now: 87 Python tests, plus `classify.test.js` and `background.test.js` for the extension | **The current counts** | Re-count after each change |
| 13 | Algorithm Structure | Draft said "8 options" and "program names, never window titles" | R-13, R-15 | **Four options; titles kept for the browser** | Updated 5 Dec |

---

## 5. Still open (one list)

**Needs your word**
- Heat and links: is the watcher's or Algos' version the master? (R-8; D-17 says the server computes them)
- Where the time table is saved (its own small file, inside `memory.db`, or not saved) (Emergent decision 6)
- What counts as "study" (which folders), what counts as one session, which switches are on, which program you read PDFs in (Emergent decisions 1, 8, 9, 10)
- How much more your answers count than the rule guesses; the "half weight inside a family" number; which of the pairs P1 to P7 to try first; the net next to counting or replacing it (Algorithm Structure 10)
- Does "which of your things is this for?" live in the check-in bubble or a separate prompt (R-14)
- Reflection rhythm, chat wait limit, Downloads reading (Emergent decisions 2 to 4)
- How many times you must type the same answer before it becomes a new button (Handoff question 3)
- Which file is "in front" when the program is not in a watched folder (Handoff question 4)
- Hands and arms for the mascot, and the icon (R-1, R-9)
- Switch off the sensitive-file feature and the window reader's title filter in the code? (R-11)
- Read page text or PDF text? A separate decision and a separate build (R-15)

**Needs building or testing**
- DC2b measure (the next step), then GU1, CK1, LN1 (Design 12.1)
- Getting the installed-apps list on your PC (untested)
- Mouse-heavy clues for graphic work (drag and pen are not checked in the live signals)
- Run Algos and Me on your real history (so far only a made-up student)
- `python tools/windows_tests.py --pytest` reports 12 failed tests when run on Linux. They failed the same way before the folders were reorganised (5 Dec layout), so they are not from the move; not yet looked into
- Check-in mock-up needs the four new words
- The native folder dialog on a real Windows, Mac and Linux desktop (never run there)

**Known limits**
- Chrome older than 155 cannot report split view; the diary says `layout: unknown`, which is not "single"
- Firefox is not supported by the extension
- numpy: the design says optional, but Algos and Me need it
- Every number in the clue table is a guess until your answers change it

---

## 6. What is built and what is planned

| Part | State | Where |
|---|---|---|
| Watcher, local API, diary | Built, run on Windows | `symbiote_watch.py` |
| Brain page, folder picker, installers | Built; the folder dialog not run on a real desktop | `symbiote-brain.html`, `install.bat`, `install.sh` |
| Mascot shell (C-BOT, bubble with placeholder text) | Built | `symbiote_mascot.py`, `assets/` |
| Browser extension 0.2.0 and receiver | Built; run on your PC 5 Dec 2026: PDF, split view and Edge all logged | `symbiote-browser/`, `symbiote_browser.py` |
| Front window reading, 58 live signals | Test programs; not connected to the watcher | `tools/window_probe.py`, `tools/live_signals_test.py`, `tools/windows_tests.py` |
| Algos (habit facts), Me (learns you) | Prototypes; not connected; not run on real history | `learning/symbiote_algos.py`, `learning/symbiote_me.py` |
| Measure, clues, combine, setup, check-in, learner, receipts | **Planned** | Design 5.16 |
| Model wording, weekly note, search, chat | Later (after the data works) | Emergent Pipeline |

---

## 7. How to keep this file true

1. Decide something with me. I write it in the Decision Register (next free R number) and, if it changes the design, in the Design Document (next free D number).
2. I change the matching row in section 3 here.
3. If an older document says something different, I add a row to section 4 and fix the older line (or mark it).
4. I add a line to `WORKLOG.md`.
