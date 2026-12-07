# Symbiote: MASTER (start here)

What is true today. Last cleaned: 7 December 2026. **Phase 2 (guess, ask, learn) is closed in code; Phase 4 (shipping) is next.**

**Rule (D-46):** the newest decision wins. Decide, write it in the Decision Register, then change the matching row here.

> **Privacy:** rules are dropped from the design for now (R-11) and will be written once, in the agreements. This must happen before testers other than you get the program (BUILD_TRACKER, SH8).

## 1. What Symbiote is

A free, offline helper on your computer. It sees which program is in front, how you type and scroll (never which letters, D-41), browser pages, sound, and files in folders you add. Now and then it asks what you are doing, learns from your answers, and shows what it learned. Code makes every fact; a model may only put facts into words (D-6).

## 2. The documents

| Document | Holds |
|---|---|
| `MASTER.md` (this) | What is true today, open items, how the parts connect |
| `BUILD_TRACKER.md` | What is built, what is checked, what is next |
| `Decision Register.md` | Why: an index of every R number, the recheck list, and the live entries. Closed entries are in `archive/` |
| `Design Document.md` | The long reference: requirements, D decisions, schema, algorithms. Its status notes may be old; the tracker has the state |
| `WORKLOG.md` | One entry per change, newest first |
| `archive/` | Old documents. Not current |

## 3. Decided

| Topic | Decided | Where |
|---|---|---|
| Meaning rules | Every signal is a **clue**, never a verdict. Clues add up to a spread over four options. Clues have different strengths; no data adds zero. A page tag you chose counts when it matches one of your labels | R-12, R-17, R-24 |
| Options | **Learning, Doing, Resting, Stuck**, then Something else and Skip. Your own labels are a second row in the same bubble | R-13, R-19 |
| Your answer | Never rejected or averaged with the guess. It teaches the clues that were on. A labelled answer counts more than an unlabelled one | R-17, R-21 |
| When to ask | About every 10 to 15 minutes, at a program switch when you are not typing; less often if ignored | R-10 |
| What a guess may use | Only the 5 full minutes before the question. No data there means no guess | R-22 |
| Learning | Once a day, by itself. Plain counting first; the small net joins only if it does better | R-17, R-22 |
| Setup | Your labels and programs, study folders, PDF program, how fast answers change things. All editable | R-14, R-23 |
| Time table | One row is 5 minutes holding five 1-minute slots, in its own file | R-2 |
| Browser | A Chrome/Edge extension sends page kind, site, title, address, sound, split layout. Page text is not read | R-15, R-16 |
| Sensitive files | The feature is removed: every file name and note is treated the same | R-20 |
| Safety (not privacy) | The API answers only on this PC with a token; writes stay inside `_symbiote/`; the watcher accepts one outside caller, the extension | R-11, R-15 |
| Shipping | One program with Python inside, Windows first; the extension in the Chrome Web Store, unlisted first | BUILD_TRACKER SH2, SH10 |
| Mascot | C-BOT; a viewer only | R-9, D-33 |

## 4. How the parts connect

```
readers (watcher process)                    files they write
  symbiote_front.py    front window     ->   front.jsonl
  symbiote_input.py    keys, mouse      ->   input.jsonl
  symbiote_device.py   sound, lock      ->   device.jsonl
  symbiote_browser.py  browser pages    ->   browser_tabs.jsonl
  symbiote_watch.py    your files       ->   ~/.symbiote/places/<id>/events.jsonl

learning/
  measure  + filefacts   raw files + setup.json     ->  time_table.jsonl
  clues -> combine -> guess   time table + weights  ->  receipts.jsonl
  checkin  (in the mascot)    last 5 minutes        ->  answers.jsonl
  learn    answers + time table                     ->  weights.json
  cycle    runs measure, learn, guess once a day    ->  cycle_status.json
```

Every error goes, with its traceback, to `symbiote_data.log`. From a tester, ask for that file and `cycle_status.json` first.

## 5. Open

**Needs your word**
- Which files are the master for heat and links: the watcher's or Algos'? (R-8). The file-history clues use Algos' heat today.
- Starting numbers to confirm after a week: the table in `BUILD_TRACKER.md`.
- What the brain page's Habits side draws (R-17).
- Whether Phase 3 (search and ask your files) is part of version 1.
- Away minutes (screen locked or no input) lean Resting and were about half of all minutes in your 6 Dec data. Keep them in the weekly totals as Resting, or leave them out? (Decision Register, recheck list)
- The unmerged branch `polish-dpi-focus` (sharper mascot menu, a "focused / not focused" stream): merge it, or drop it?

**Not checked on a real PC**
- The daily loop, the device reader from this repo, the setup questions, the file clues.
- Any learning from real answers.

## 6. How to work with me (from the old handoff note)

Plain, simple English. One step at a time, at most one question at the end. Say what is a guess and what was checked. Push back kindly and say what it costs.
