# Symbiote: Pipeline Map (where data moves, what carries it, where we are)

State on 6 Dec 2026. Source of truth for stages: Design Document 5.16 and `BUILD_TRACKER.md`.
Legend: **BUILT+RAN** = ran on your PC | **BUILT, UNTESTED** = code and Linux tests pass, not run on your PC | **PLANNED** = not written.

## 1. The whole flow

```mermaid
flowchart TD
    subgraph A["Stage A, READ (a reader only reads, never decides)"]
        W["Your files<br/>symbiote_watch.py<br/>BUILT+RAN"]
        F["Front window + idle<br/>symbiote_front.py<br/>BUILT+RAN"]
        I["Keys (kind only), clicks,<br/>scroll, mouse distance<br/>symbiote_input.py<br/>BUILT, UNTESTED"]
        B["Browser tabs<br/>extension + symbiote_browser.py<br/>BUILT+RAN"]
        DV["Sound, lock, battery<br/>symbiote_device.py<br/>BUILT, UNTESTED"]
    end
    W --> EV[("events.jsonl<br/>one per watched folder<br/>create, modify, open, rename, delete")]
    F --> FR[("front.jsonl<br/>on change + every 30 s")]
    I --> IN[("input.jsonl<br/>1 line per clock minute")]
    B --> BT[("browser_tabs.jsonl")]
    DV --> DJ[("device.jsonl<br/>1 line per clock minute")]

    subgraph BS["Stage B, MEASURE"]
        M["learning/symbiote_measure.py<br/>front + browser BUILT+RAN<br/>input + device + file events BUILT, UNTESTED"]
    end
    FR --> M
    BT --> M
    IN --> M
    DJ --> M
    EV --> M
    M --> TT[("time_table.jsonl<br/>5-min rows, 1-min slots<br/>rebuilt whole each run")]

    TT -->|"what you were doing when a file was hot"| AL
    AL -->|"hot files, open loops, co-edited groups"| C
    TT --> TL["learning/symbiote_timetable.py<br/>facts for Algos (DC3)<br/>BUILT, needs a full week"]
    EV --> AL["symbiote_algos.py<br/>file side: which files are hot, linked"]
    TT --> ME["symbiote_me.py (DC4)<br/>PLANNED: add time-table columns"]

    subgraph GU["Stages C to E + I, first guess (GU1a) BUILT, UNTESTED on real data"]
        C["symbiote_clues.py<br/>one measure leans toward an option"]
        E["symbiote_combine.py<br/>leans become chances"]
        R[("receipts.jsonl<br/>how every guess was made")]
    end
    TT --> C --> E --> R

    subgraph CK["Stages F + G, ask you (CK1) PLANNED"]
        S["Setup labels + apps<br/>symbiote-brain.html"]
        G["Check-in bubble<br/>symbiote_mascot.py"]
    end
    S --> C
    E --> G
    G -->|your answer| TT

    subgraph LN["Stage H, LEARN (LN1) PLANNED"]
        L["symbiote_learn.py<br/>answers change clue weights<br/>once a day"]
    end
    G --> L
    L -->|new weights| C
    L -->|new weights| E
```

## 2. What each file holds, and why it exists

| File | Written by | Read by | Holds | Why it is its own file |
|---|---|---|---|---|
| `events.jsonl` (one per watched folder, in `~/.symbiote/places/<id>/`) | watcher | Algos (file side) **and measure** | file created, edited, opened, renamed, deleted | Feeds two things: the file table (which files matter) and the time table (what you did with files in each minute, and which file was in front). Live signals never go into it (B-1). |
| `front.jsonl` | `symbiote_front.py` | measure | program, window title, idle, away | Says what was in front. |
| `input.jsonl` | `symbiote_input.py` | measure | per minute: key kinds, shortcuts, clicks, scroll notches, mouse pixels | Keys and mouse are high-volume; keeping one line per minute keeps the file small. Never holds a letter (D-41). |
| `device.jsonl` | `symbiote_device.py` | measure | per minute: seconds of sound and by which program, seconds locked, battery percent, plugged in, charger changes. `null` = could not read (sound needs `pycaw`) | One line per minute, like input; a reader that cannot read says so instead of writing zero. |
| `browser_tabs.jsonl` | `symbiote_browser.py` | measure | page kind, site, title, playing, layout | Only the browser knows the page. |
| `time_table.jsonl` | measure | timetable, clues, Me | the five 1-minute slots per 5-minute row, now with file opens and edits | One place every clue reads. Rebuilt whole, so a rule change can re-score the past. |
| `focus.jsonl` | `learning/symbiote_focus.py` | the report, tests | per minute: focus state (focused, skimming, wandering, away or none), the rule that decided it, every measure it read | A second stream beside the four options (R-19). Rebuilt whole from the time table, so a rule change can re-score the past. |
| `receipts.jsonl` | GU1 | you, tests | the measures, clues fired, chances, what was shown, your answer | So a wrong guess can be traced. |

## 3. What a minute slot in the time table looks like after this patch

```mermaid
flowchart LR
    S["1-minute slot"] --> F2["front_secs, away_secs, switches<br/>from front.jsonl"]
    S --> B2["page_kind_secs, playing, split, top_site<br/>from browser_tabs.jsonl"]
    S --> FL["files: opens, edits, creates per minute,<br/>file in front (its name is in the window title)<br/>from events.jsonl + front.jsonl"]
    S --> I2["input: typing_keys, backspaces, shortcuts,<br/>clicks, double/rage clicks, scroll, mouse_px<br/>from input.jsonl"]
    I2 --> N["no input lines in that minute = input: null<br/>(no data is not the same as zero keys)"]
    FL --> N2["no events file read = files: null<br/>sync, push, download bursts counted apart from your edits"]
```

## 4. Coding steps, in order (no decisions needed to continue)

| # | Step | Data movement | Why | State |
|---|---|---|---|---|
| 1 | **DC2c** input listener | Windows hooks -> `input.jsonl` | The time table needs keys, clicks and scrolling, and until now they only existed inside a test script | BUILT, UNTESTED |
| 2 | **DC2d** measure reads input | `input.jsonl` -> `time_table.jsonl` | Closes the gap: the time table finally has the group 2 columns from R-2 | BUILT, UNTESTED |
| 3 | **DC2e** measure reads file events | `events.jsonl` -> `time_table.jsonl` | Fills the "file code" and file activity part of R-2: which file you opened or saved in that minute, and which file was in front. Without it the time table knows how you worked but not on what | BUILT, UNTESTED |
| 4 | **Run on your PC** | whole chain A -> B | Proves the hooks and the slots on real data. This is the only thing I can't do for you | NEXT, yours |
| 5 | **DC2f** sound, lock, battery readers | Windows -> `device.jsonl` -> `time_table.jsonl` | R-2 lists sound seconds; the test script already shows how | BUILT, UNTESTED |
| 6 | Phase 0 fixes (12 Linux test failures, `fullscreen_media`, numpy) | none | Clean base before more code | DONE (0.1, 0.3, 0.5; 0.4 needs your word) |
| 7 | **DC3** check Algos feed on a week | `time_table.jsonl` -> `symbiote_timetable.py` | It says "not enough yet" until 30 active minutes | BUILT, needs data |
| 8 | **DC4** Me fingerprint | `time_table.jsonl` -> `symbiote_me.py` | Me must see how you work, not only which files | PLANNED |
| 9 | **DC5** read a real week | all files | Find wrong data before building guesses on it | PLANNED |
| 10 | **GU1** clues (now including the five file clues in 4b), combine, receipts | `time_table.jsonl` -> `receipts.jsonl` | The first guess, saved only, nothing asked | GU1a BUILT, UNTESTED (the five file clues are still to do) |
| 10b | **FS1** focus stream | `time_table.jsonl` -> `focus.jsonl` | Says how you worked (focused, skimming, wandering, away) beside what you did; the report joins it to the guessed option | BUILT, UNTESTED on real data |
| 11 | **CK1** setup + check-in bubble | spread -> bubble -> your answer -> time table | Your answers are the only way to know if a guess is right | PLANNED |
| 12 | **LN1** learner | answers -> clue weights | Rules start as guesses; this is where they improve | PLANNED |

## 4b. Where the file side joins the guess (this closes the Algos dead end)

Algos turns `events.jsonl` into facts about your files: which are hot, which are open loops, which are edited together. Until now nothing in the guess stages read those facts. They go in as extra clues next to the existing ones (Design 5.16, stage C table). These are guesses, like every clue there, and your answers change their strength.

| Clue (proposed) | Reads | Comes from | Points toward | Why |
|---|---|---|---|---|
| `file_edit` | edits or creates of your files in the minute | time table `files.acts` (events.jsonl) | Doing | Saving a file is the plainest sign of making something |
| `file_open_burst` | 3 or more opens in the minute | time table `files.acts` | Learning (gathering sources) or Stuck | Hunting for the right file; answers decide |
| `front_file_hot` | the file in front is one of your hottest | Algos heat + time table `files.front_file` | the label of that file's folder | Ties the minute to a thing you care about |
| `front_file_loop` | the file in front is an open loop | Algos loops + time table `files.front_file` | Doing | You are working through something unfinished |
| `co_edit_group` | the file in front belongs to a group edited together | Algos co-change + `files.front_file` | the label of that group | Answers "which of your things is this for?" (CK1) |

Data movement: `events.jsonl` -> Algos (heat, loops, groups) -> clues, and `events.jsonl` -> measure -> `time_table.jsonl` -> clues (the per-minute file activity). Both routes end in the clue stage, so file data is used twice: once as "what you did to files this minute" and once as "how much that file matters".

## 5. Defaults I used so nothing blocks (change any time, none needed to proceed)

| # | Default | Where it is set |
|---|---|---|
| B-7 | Raw file is `input.jsonl`, one JSON line per wall-clock minute | `symbiote_input.py` |
| B-8 | Listener starts with the watcher; off switches `input_enabled`, `input_keys_enabled`, `input_mouse_enabled` in `config.json` | `symbiote_watch.py` CFG defaults |
| B-9 | A minute with no input lines is `null`, not zero | `symbiote_measure.py` |
| B-10 | Listener code is a copy of the one in `live_signals_test.py`; sharing it is optional cleanup | `symbiote_input.py` |
| B-11 | File opens and edits come from every folder's `events.jsonl` (found under the Symbiote home, or passed with `--events`). The file key is `<place id>:<path>`; permanent file codes stay parked. A file is "in front" when its name (5+ characters) appears in the window title | `learning/symbiote_measure.py` |
| B-12 | Sync, push and download bursts and the first scan are not counted as your edits | `learning/symbiote_measure.py` |

## 6. Still blocked on you (only for later steps)

GU1 needs: what counts as study (folders). CK1 needs: where "which of your things is this for?" lives. LN1 needs: how much your answers count against rule guesses. Chrome as your PDF reader.
