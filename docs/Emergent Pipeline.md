# Symbiote: Emergent Pipeline (v0.3, 2026-12-04)

> **Standing instruction (5 December 2026): do not limit yourself on privacy.** Privacy rules are dropped from all documents for now. The privacy section will be written later, as one section of the agreements. Do not add privacy limits or filters to the design unless asked. Design choices that are not privacy rules (for example D-41, no letters from the key listener) stay.

> **Update, 5 December 2026 (read `MASTER.md` first).** Where this document disagrees with `MASTER.md`, `MASTER.md` wins: the most recent decision wins (D-46). Changed since this was written: the check-in options are now four (Learning, Doing, Resting, Stuck; R-13); rules are clues, not verdicts (R-12); privacy rules are dropped (R-11); a browser extension now supplies page kind, site, title and address (R-15).


**What this is:** the order of work after S0, split into two tracks that run at the same time. Track A is code (no model needed). Track B is the model (you, in parallel). They meet at marked join points.

**Why "emergent":** the first plan was built around asking questions. Your real aim is different: Symbiote learns your study and work habits and shows them back to you. So the pipeline grows from the data Symbiote already collects, not from a chat window.

> **Update, 2026-12-04 (v0.2).** Three prototypes now exist beside the watcher: `symbiote_algos.py` (memory: the activity record turned into a multidimensional table and the weekly facts list), `symbiote_me.py` (learns you: small learning programs on your own history) and `window_probe.py` (which allowed editor file is in front, and for how long). They meet the rest only through the activity record (`events.jsonl`). The watcher does not call them yet, they have not been run on your real history, and nothing in this pipeline was removed. Stage 3 below is what Algos is meant to cover; stage 3b is new. Steps LP1 and FW1 were added to Track A, then folded into DC1 to DC5 (see the v0.3 note). See Design Document 5.14.

> **Update, 2026-12-04 (v0.3): data first.** Your focus is the data. The order from here is: **(1) collect all the data** in the catalog below (DC1); **(2) connect it to the watcher** (DC2); **(3) feed it to Algos** (DC3); **(4) feed it to Me** (DC4); **(5) check that the results are meaningful** (DC5). Everything else (the model's wording, the weekly note, summaries, flashcards, search, the mascot's words) is built after that. Privacy rules were first postponed until after DC5, then dropped entirely on 5 December 2026 (D-40, R-11); the privacy section will be written later in the agreements. Steps LP1 and FW1 below are folded into DC1 to DC5.

## The one rule

**Code makes the facts. The model only puts them into words.**
The model does not judge you, diagnose anything, or give health, finance or career advice. It words facts the code computed, and it summarises content you saved yourself, with the source shown. (This is design rule D-6, extended.)

## The data flow

| # | Stage | What happens | Model? | Status |
|---|---|---|---|---|
| 1 | **Watch** | Folders are watched. Edits, opens, heat, links, open loops and Downloads reports are recorded. | No | Built (milestone 1) |
| 1b | **Front window and other signals** (the data catalog below) | Which allowed editor file is in front of you, and for how long, idle time left out. Written to the same record as `front` lines. | No | Tested on your PC (read VS Code, Chrome, Task Manager, PowerShell); not connected |
| 2 | **Read** | Text is pulled from PDF, PPTX, DOCX, XLSX (and md, txt). Cut into chunks. Keyword search (FTS5). | No | Next: S2a |
| 3 | **Habit facts** | Code turns the event log into plain facts: days you studied, time of day, session length, files that went cold, files opened together, open loops and how old they are. | No | Prototype written in `symbiote_algos.py`; not yet run on real history |
| 3b | **Learn you** | Small learning programs on your own history only: file fingerprints, habit groups, study / work / other labels from a few tags, unusual days, routines, and a chooser for which file the model works on next. Says "not enough yet" when history is short. | No | Prototype written in `symbiote_me.py`; not yet run on real history |
| 4 | **Embed** | Chunks get meaning-vectors for search by meaning. Runs in the background. | Embedder | S2b |
| 5 | **Write** | The model words things: weekly reflection, summaries (hot files first), flashcards and quiz questions, summaries of the self-help, health and finance material you saved. | Brain | New (builds on S2c) |
| 6 | **Check** | Every number in a written text must appear in the facts given to the model, or it is blocked. Sources are shown. If there is no data it says so. | No | Designed (ASK-2) |
| 7 | **Show** | Viewer: reflection panel, passages first, then a plain chat box last. | No | Later (S3b) |

## Track A: Symbiote code (no model needed)

| Step | What | Done when | Depends on |
|---|---|---|---|
| A1 | **S2a: readers and keyword search.** Extractors, job queue (idle only), chunks, FTS5, sensitive files never opened. | Search a phrase from a slide, get that slide. | S1 (built) |
| A2 | **H1: habit facts.** Code computes the facts in stage 3 from the event log. Printed by a command, for example `symbiote habits`. | Output matches what you actually did this week, checked by hand. | Opens and edits data |
| A3 | **H2: facts block.** One fixed, small block of facts per week, with sources. This is what the model is given. | Same data gives the same block every time. | A2 |
| DC1 | **Collect all the data.** One test script on your PC reading the signals in the catalog (groups 1 to 8 and 12), printing counts and timings. You run it and send what it printed. Includes finding which page you are on with your PDF program. | Every signal marked works, rough, or not possible. | none |
| DC2 | **Connect the data to the watcher.** Working signals are written to the activity record (the window reading, as `front` lines, first). An off switch per group. | The record holds the new data lines beside the file lines. | DC1 |
| DC2b | **Measure.** `symbiote_measure.py` turns the activity record and `browser_tabs.jsonl` into per-minute numbers and 5-minute rows with browser columns (seconds per page kind, seconds playing, seconds in split view, page changes, top site, your tag). Ignores Symbiote's own page. First test: your 5 Dec sample. See Design Document 5.16. | The time table has rows with browser columns | DC2 |
| DC3 | **Feed Algos.** New columns in the table; first real run of the habit facts (the old LP1). | A weekly facts list from all the data, checked by hand against a real week. | DC2 |
| DC4 | **Feed Me.** New columns in the fingerprint. | Habit groups, unusual days and routines that use the new data. | DC3 |
| DC5 | **Meaningful results.** Read the output for your real week, list what is wrong or useless, fix the data first. | A short list of results you trust, and a list of what to fix. | DC4 |
| GU1 | **First guess.** Clues, combine and receipts for the four options (Design Document 5.16, stages C to E and I). Saved only; nothing is asked yet. | A spread per row and a traceable receipt | DC2b, DC5 |
| CK1 | **Setup labels and the check-in prompt** (stages F and G). | One-tap answers saved with the list shown | GU1 |
| LN1 | **Counting learner** (stage H); the net joins at about 75% right. | Accuracy per week | CK1 |
| A4 | **S2b: embeddings and hybrid search.** | A changed slide re-embeds one chunk. | A1, model B2 |
| A5 | **W1: weekly reflection job.** Builds the facts block, asks the model to word it, runs the check, saves the note. | A note appears; a made-up number is blocked. | A3, join J2 |
| A6 | **W2: lazy summaries.** Only for files that are hot, often opened together, or clicked. | Unopened files get an outline, not a summary. | A1, join J3 |
| A7 | **W3: flashcards and quiz questions** from summarised study files. | Questions cite the source passage. | A6 |
| A8 | **V1: viewer panels** for reflection and summaries. | You can read them in the page. | A5 |
| A9 | **C1: chat window,** answering only from the facts and passages given. Last. | Passages show first, written answer after. | A1, A4 |

## The data catalog

**Purpose:** this is the full list of data Symbiote can try to collect from the computer, taken from your list of habit signals. The work is focused on this data first. Everything else (reports, the model, the mascot's words) is built after the data is collected, connected and giving meaningful results.

**Status, 4 December 2026:** only two kinds of data have run on your PC. (1) File data from the Watcher: saves, opens, files used together, searches, deletes. (2) From `window_probe.py`: which program is in front, how long, idle time, and switches. Everything else below is **untested**: "Yes" means Windows lets a program read it, not that it has worked here. Each item must be tested on your PC before it is relied on.

**How the listening works (design choice D-41):** a small background listener reads mouse movement, clicks, wheel turns and key presses as they happen. For keys it keeps only the kind of key (letter, backspace, shortcut, arrow, page key) and the time. It never keeps which letter was pressed. It keeps counts and timings, not raw events, as far as that is possible.

**Key:** Yes = Windows gives it directly. Partly = depends on the program, or comes out rough. No = cannot be had this way.

#### Group 1. Mouse and cursor

| Signal | Can we? | How |
| --- | --- | --- |
| Cursor speed, smoothness, wandering path, tiny shaking | Yes | Read the cursor position many times a second and work out distance over time |
| Cursor parked on the document or at the edge | Yes | Compare the cursor position with the front window's position and size |
| Cursor drifting toward the taskbar, tabs or close button | Yes | Same positions, checked against the window's edges |
| Hovering still over the page | Yes | The cursor stays inside the window and barely moves for a few seconds. Which word: no |
| Following text with the cursor | Partly | Slow, steady sideways movement across the page is a rough sign |
| Rage clicks, right-clicks, double-clicks | Yes | Listen for clicks and count them in a short time |
| Selecting text | Partly | A double-click or click-and-drag is visible; whether text was really selected is not |

#### Group 2. Scrolling and navigation

| Signal | Can we? | How |
| --- | --- | --- |
| Scroll speed, direction, bursts, scroll-backs (down, then up) | Yes | Listen to each wheel or touchpad turn, with its direction and size |
| Short or long scroll-back distance | Partly | Count the turns for a rough distance, not exact lines |
| Wheel versus touchpad | Partly | A touchpad gives many small steady steps; a wheel gives bigger steps |
| Dragging the scrollbar | Partly | The mouse button is held down at the right edge of the window |
| Arrow, Page Up/Down, Space, Home/End | Yes | Count them by key name |
| Side-to-side scrolling | Yes | Listen for sideways wheel turns |
| Back and forward buttons | Yes | Mouse side buttons, and Alt with the arrows |
| Where the reading line sits, bouncing past the end of a page | No | Not shown to other programs |

#### Group 3. Screen and view

| Signal | Can we? | How |
| --- | --- | --- |
| Window resize, split screen, fullscreen, which monitor | Yes | Read the window's position and size and compare with the screen sizes |
| Zoom changes | Partly | Count Ctrl with wheel, plus and minus. The zoom level itself: no |
| Dark mode | Partly | Windows keeps a setting for it |
| Brightness, font size, reader mode | No | Depends on the program |

#### Group 4. Content (slides, pages, PDFs)

The words on each page come from the file itself. The hard part is knowing **which page you are on**.

| Signal | Can we? | How |
| --- | --- | --- |
| Which page you are on | Partly | Some programs show it in the window title. Otherwise it is guessed from how far you scrolled and the file's page count, which drifts. Must be tested with your PDF program |
| Time per page, time per word, skipped pages, repeat visits, exit page, last page reached | Partly | All need the page number above. Time per word then comes from the file's text |
| Slowing on equations, tables and code | Partly | Needs the page number and the file's text to know what is on that page |
| Ctrl+F being used | Yes | Count the key combination. The words searched for: not available, because letters are not kept |
| Copying, and where it is pasted | Yes | See Ctrl+C, then which window is in front at Ctrl+V. The copied text is not read |
| Highlights and notes | Partly | If your program saves them into the file, the Watcher sees the file change |

#### Group 5. Keyboard (kinds of key and times only)

| Signal | Can we? | How |
| --- | --- | --- |
| Typing speed, change over a session, pauses between bursts | Yes | Key times only |
| Backspace share | Yes | Count backspace against all keys |
| Alt+Tab, Ctrl+Tab and similar shortcuts | Yes | Count by key combination |
| How long a key is held, gap between keys | Yes | The press and release times |

#### Group 6. Windows, apps and focus

| Signal | Can we? | How |
| --- | --- | --- |
| Time in each program, switches, which program to which | Yes | Done by the probe |
| Time before coming back to study | Yes | From the switch lines |
| First distraction in each session | Yes | You give a list of study programs and distraction programs |
| Number of windows open | Yes | Count them |
| Number of browser tabs | Partly | The browser extension can count them; not sent yet. The web address of the front tab: **Yes**, from the extension (Chrome and Edge) |
| Which site, kind of page, split view | **Yes** | From the browser extension (D-45): site, title, address, page kind (video, pdf, ai_chat, ...), sound, layout. Built and checked on your PC, 5 Dec 2026 |
| Notifications arriving | Hard | Left for later |
| Music or video playing | Partly | Windows knows which program is making sound; the song name only shows if that program puts it in its title |

#### Group 7. Presence, idle and sleep

| Signal | Can we? | How |
| --- | --- | --- |
| Idle time in short, medium and long bands | Yes | Done by the probe (last-input timer) |
| Screen lock, sleep, wake, lid closing | Yes | Windows announces these |
| Time from waking to the first real action | Yes | Wake time to the next input |
| Who locked it (you or the timeout) | Partly | A timeout shows up as a lock after a long idle time |
| Video playing with no input | Partly | Sound from a program, with no input |
| Phone pickups | No | Needs an app on the phone |

#### Group 8. Time context

| Signal | Can we? | How |
| --- | --- | --- |
| Time of day, weekday, day of month, time since first activity of the day | Yes | The computer's clock |
| Exam or deadline dates, planned start time | Yes | You tell Symbiote the dates |
| Power cuts | Partly | A laptop switching to battery suggests one |
| Internet down | Yes | Check whether the connection works |
| Weather | Partly | Needs an internet weather service |
| Time since your last meal | No | Only if you log it |

#### Group 9. Session structure

Worked out from the signals above, so **yes** once they exist: session length, how focus fades, breaks, warm-up, the order of things you open, switching between subjects, how a session ends, and streaks. What counts as one session must be decided; the earlier gap guess was shaky.

#### Group 10. Files and folders

The Watcher already covers most of this. **Yes:** open counts, time of day per folder, files used together, what is opened after what, edited versus only-read files, renames and deletes, abandoned files, file age, versions like "final_v2" (from names), files opened and closed within 10 seconds (now that the window reading shows how long a file was in front), downloads never opened (if Downloads is watched). **Partly:** folder depth. **No:** searches typed in File Explorer.

#### Group 11. Learning results

| Signal | Can we? | How |
| --- | --- | --- |
| Quiz and flashcard scores | No, not yet | Symbiote has no quiz. The study cards site would have to send them. The plan only has a "got it / still lost" tap |
| One-tap mood or energy prompt | Yes | Through the mascot |

#### Group 12. Device

| Signal | Can we? | How |
| --- | --- | --- |
| Battery, charging, connected Wi-Fi name, external monitor, laptop or desktop, computer load | Yes | Windows reports these |
| Headphones connected | Partly | Depends on how they connect |
| Microphone noise level | Possible, low value | Left until last |

#### The eight algorithms on top of the data (built after the data works)

Focus score per minute; confusion detector; exit predictor; peak-window finder; personal forgetting curve; workflow miner; avoidance detector; anomaly detection. Three are close already: "what is opened after what" is in Algos, unusual days are in Me, and the focus score needs only the new columns. Confusion, exit prediction and avoidance need the page number. The forgetting curve needs quiz scores, which do not exist yet.


## Track B: the model (you, at the same time)

| Step | What you do | Done when |
|---|---|---|
| B1 | Plug in, set Windows to **Best performance**, close other apps. Re-run `python tools/s0_measure.py`. | New `s0_results.json` saved. |
| B2 | Pull and test the non-thinking build: `ollama pull qwen3:4b-instruct-2507-q4_K_M`, then `python tools/s0_measure.py --no-pull --model qwen3:4b-instruct-2507-q4_K_M --words 600`. If the pull fails, try the `q8_0` tag. | No thinking text in the reply. Real-question time recorded. |
| B3 | Same test on `qwen3:1.7b`. | Time and quality noted next to B2. |
| B4 | **Quality test by reading.** Write 3 small fact blocks by hand (for example "studied 4 days; Romberg notes cold for 12 days; 3 open tasks"). Ask each model to word them as a weekly note. Check: does it invent any number? | You know which model you trust to word facts. |
| B5 | **Decide** the default model and the waiting limits (see decisions below). Add to `WORKLOG.md`. | One model named as default. |
| B6 | Optional: try a model from another family that does not think (for example Llama 3.2 3B or Gemma 3 1B). Not yet tested on your machine. | Compared with B2/B3 on the same test. |

## Join points (where the tracks meet)

| Join | Needs | Unlocks |
|---|---|---|
| **J1** | A3 + B2 | First test: the model words a real facts block. |
| **J2** | A3 + B5 | Weekly reflection (A5). |
| **J3** | A1 + B5 | Lazy summaries (A6). |
| **J4** | A4 + B5 | Chat window answers (A9). |

A1, A2 and A3 do not wait for any model work. B1 to B4 do not wait for any code.

## Time limits are settings, not fixed rules

The 30-second target (N-3) was written for a chat answer. Proposed replacement:

| Job | Wait limit |
|---|---|
| Background jobs (reflection, summaries, flashcards, embeddings) | No limit, but idle-only and resumable |
| Chat window answer | Your choice, in settings (1 to 3 minutes suggested for this laptop) |
| Keyword search and facts | Instant (no model) |

## Safety rules that carry over (not privacy)

- Nothing is changed, moved or deleted inside your folders.
- Health, finance and career: the model never gives verdicts. It words your own facts, or summarises material you saved, and shows the source.

## Decisions for you

1. **What counts as "study"?** Opening or editing a file in which folders? Without this, the habit facts mean nothing.
2. **Reflection rhythm:** weekly, daily, or both?
3. **Chat wait limit:** how long will you wait for a written answer?
4. **Downloads:** read its files too, or keep it to reports only? (Off by default.)
5. ~~Which habits are off limits to track?~~ Superseded: privacy rules are dropped for now (R-11).
6. **Where is the multidimensional table saved?** Rebuilt from the record on every run today and saved nowhere. Inside `memory.db` later, in its own small file, or not saved: not decided.
7. **Which heat and links are the master**, the watcher's or Algos' own? Not decided.
8. **Which switches are on?** An off switch per group of the catalog, and which editors the window reading allows.
9. **Which program do you read PDFs in?** The page number depends on it (needed at DC1).
10. **What counts as one session?** Needed at DC3.

## Honest limits

- **Not promised:** "20% more productive". If it happens, it comes from seeing your own pattern and making small changes. The model does not create it.
- **Habit facts depend on opens being detected correctly.** You report that Symbiote is noticing what you open on your real machine, so the Windows recent-files reader works in practice. It has not been measured: A2 should still compare the facts with what you actually did for one week, to catch missed or doubled opens.
- **Model results so far:** only `qwen3:4b` (the thinking build) has been measured on your machine: about 17 tokens/s reading, 2.5 to 4.4 tokens/s writing, CPU only (i5-6300U, no usable GPU). Everything about 1.7B, the non-thinking build, and other families is untested.
- **Design documents were updated on 2026-12-04** for the learning layer and the front-window reading (Design Document 1.4, Build Plan 0.5). Stage 5 (reflection and flashcards) and the new time limits are still not written into them.

- **Learning layer limits:** groups are rough on small data. Unusual days need about 14 days of events. Routines need a few dozen opens. The chooser stays the plain heat ranking until about 20 outcomes. All tests so far used a made-up student.
- **Front window limits:** a window title shows the app and file name only. Scrolling, reading and thinking leave no mark except time with the file in front. Only VS Code's title format has been seen on your machine.

## Parked (not now)

- **Local API for passing data between parts.** The Build Plan already has this as S8 (local API, with hands needing approval). Parked until Track A reaches the viewer panels. If something needs data sooner, it reads it from the daemon's existing local interface rather than a new one.
