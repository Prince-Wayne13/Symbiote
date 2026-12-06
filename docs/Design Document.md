# Symbiote AI: Design Document

> **Standing instruction (5 December 2026): do not limit yourself on privacy.** Privacy rules are dropped from all documents for now. The privacy section will be written later, as one section of the agreements. Do not add privacy limits or filters to the design unless asked. Design choices that are not privacy rules (for example D-41, no letters from the key listener) stay.


*A free, offline AI that lives in your folders, learns how you work in each one, and helps: it reminds you, advises you, and shows its memory honestly.*

- **Document:** Design (scope, requirements, architecture, schema, algorithms, profiles, build plan)
- **Version:** 1.8 draft, 6 December 2026, later (status brought up to date: stages A to E and I are built, the file-side clues and Algos are not connected; see 5.14, 5.16 and 12.1; no new decisions). Earlier: 1.7 draft, 6 December 2026 (adds decisions D-47 to D-50: title words, clue strength and groups, the two-sided brain; Decision Register R-16, R-17). Earlier: 1.6 draft, 5 December 2026 (adds the pipeline build specification, section 5.16; decisions D-42 to D-46; build steps DC2b, GU1, CK1, LN1 in 12.1; the browser rows in 5.15). Earlier: 1.5 draft, 4 December 2026 (data catalog, D-39 to D-41, data-first order DC1 to DC5).
- **Owner:** Prince Msowoya
- **Status (6 December 2026):** design plus built code. **Live data (stage A)**: the watcher, the front-window sampler, the input listener, the device reader (sound, lock, battery) and the browser extension. Of these, the watcher, front window and browser have run on your PC; the input listener and device reader are written and pass Linux tests but **have not run on your PC**. **Measure (stage B)** is built and ran on your real front and browser data (input, device and file events are joined in but not yet run on real files). **First guess (stages C to E, I, step GU1a)** is built and tested on made-up data only. **Not built:** the file-side clues, the check-in bubble (CK1), the learner (LN1). **Algos and Me are not connected to anything that runs** (5.14). Also built: the brain page, the opens reader and the mascot shell (MC1). See `BUILD_TRACKER.md` (the live status) and `WORKLOG.md`.
- **Builds on:** "Requirements, Architecture, Schema and Build Plan" (now v0.2, updated to match), and the merged "Personal Intelligence and Profiles" v0.4. This document is the plan. **Where documents differ, the most recent decision wins (D-46), and `MASTER.md` lists which one that is.**
- **Companion file:** "What I want to see now" (the acceptance scenarios for the first visible milestone)

## How to read this

| Part | Contents |
| --- | --- |
| 1 to 4 | Purpose, scope, requirements, decisions |
| 5 | Architecture: parts, places, watcher, API, viewer |
| 6 and 7 | Schema and settings |
| 8 and 9 | Every algorithm in depth, and how they work together |
| 10 | Profiles: Generic (open loops), Downloads, School |
| 11 | Tech stack and repository layout |
| 12 | Build plan with the first steps spelled out |
| 13 | Risks and open items |

## Where the numbers come from

- **This document is the plan.** There was no separate updated plan: the changes you pasted (4B model by default, Downloads as the second folder, training on a free cloud GPU for approved folders only, the new heat behaviour) are written into this document and into the v0.2 update of the original plan.
- **Heat and link numbers** are taken from the page you already use, `symbiote-brain.html`, which I have now read. You have seen them work, so the server will compute exactly these and the page will only draw what the server sends. See 8.2, 8.3 and Part 7.
- **The page's look and feel** (glass agent windows, colours, red for new files, zoom and focus) is specified in the companion file "What I want to see now", Part 2, and is part of step W1.

---

# 1. Purpose and vision

Symbiote is a personal AI that you place on any folder. It reads the folder, keeps a living memory of it, notices when it changes, and uses that memory to help you: answer questions about it, remind you about what you left hanging, tell you how the folder should be arranged, and show you honestly what it has learned.

Four ideas hold the design together:

1. **Universal core, specific profiles.** The core never knows what a "course" or a "movie" is. A folder is recognised as a kind of place, and a profile for that kind supplies the specific meaning and algorithms.
2. **It learns you from counts, not magic.** What you open, edit, finish, accept, snooze and ignore are counted and shape what it does next.
3. **Truth over fluency.** Code computes every number. The model only words the result. Every claim shows its source. With no data, it says so.
4. **It watches by itself.** You should not type a folder path to make it work. It finds places, asks once, and then follows them.

# 2. Scope

## 2.1 In version 1

| Area | What v1 delivers |
| --- | --- |
| Places | Automatic discovery and one-click confirmation; drop-in (the program placed in a folder watches that folder); a folder picker in the viewer; many places at once |
| Watcher | One background process, event-driven, batching, crash-safe, covering all confirmed places |
| Memory | Notes and files, summaries, vectors, links, heat that follows real time, history |
| Open loops | Overdue tasks, undated tasks, questions, promises and empty sections, found by plain rules |
| Nagging | A short daily list with escalation, snooze, and learning from what you act on |
| Downloads profile | Analysis from names, sizes and dates; content is never interpreted (raw bytes of non-sensitive files are hashed only to find exact duplicates); proposals, never actions |
| School profile | Outline coverage, how deep your own notes go, empty sections, exam countdown |
| Hygiene and Shape | Duplicate folders and clutter as proposals; a clearer layout for a long paragraph as a suggestion file (your note is never edited) |
| Readers | PDF, PPTX, DOCX and XLSX files under a size cap are read into searchable text with page, slide, sheet or section markers (8.14). Downloads is read only when you switch it on for that folder (D-20). |
| Ask | Questions answered from memory with sources and a "not enough evidence" answer. Keyword search works with no model; sources appear before the answer (8.15). |
| Learning signals | Which slides and pages you keep needing, what you ask that no file answers, topics asked about but never opened, deadlines found in files, and a one-tap "got it / still lost" on each answer (8.16) |
| API and viewer | A local API; a viewer that is entirely data-driven and switches between places |
| Habits and progress | Counts of what you do, and a progress report that also shows where it was wrong |
| Profile brain | Each folder gets a profile type chosen from a fingerprint, confirmed once by you. Each type runs a fixed list of checks. The small model only picks the type and may smooth wording (8.17, 10.7) |
| Mascot | A small floating character that greets you, says what folder you are active in, shows reports and advice in a speech bubble, and opens the brain page on a click (5.13) |

## 2.2 Committed profiles

Three are built first, in this order: **Generic** (open loops, nagging, hygiene), **Downloads**, **School**. Four more profile types are now named and recognised from a fingerprint: **Projects**, **Work**, **Images** and **Video** (D-28, 10.7). Their lists of checks are registered at once, but each is built only after the first three work. Everything else in the catalogue stays parked (Part 10.6).

## 2.3 Out of version 1

- Any action that changes your files (moves, renames, deletes). Proposals only until the "hands" step.
- A grade range (held until you have past papers with marks).
- Model training (only the logging for it).
- Reading photos, music, scanned PDFs (no OCR), old Office formats (.doc, .ppt, .xls), macro files, books, finance and ID documents.
- Extra viewer polish. (The mascot is no longer out of scope: see 5.13 and D-33 to D-36.)
- The model reading document text, or writing summaries, on the profile path (D-32).
- A mascot that holds a conversation.
- More than one person using one memory; the open internet.

# 3. Requirements

Priority: **M** must, **S** should, **L** later.

## 3.1 Places and discovery

| ID | Requirement | P |
| --- | --- | --- |
| PL-1 | `symbiote` with no arguments starts everything and opens the viewer. No folder path is needed. | M |
| PL-2 | Place resolution order: explicit path, then the folder the program sits in (drop-in), then the current folder, then the saved places. | M |
| PL-3 | On first run it suggests candidate places (standard folders, Obsidian vaults, git repositories). Nothing is watched until you confirm. | M |
| PL-4 | The viewer has "Add folder" with a server-side folder browser, so no path is ever typed. | M |
| PL-5 | A place can be paused or removed without touching its files. | M |
| PL-6 | System folders (AppData, Windows, Program Files) are never offered. | M |
| PL-7 | Each place stores its memory either inside (`<place>/_symbiote/`) or centrally; Downloads and system-adjacent folders default to central. | M |

## 3.2 Watcher

| ID | Requirement | P |
| --- | --- | --- |
| WT-1 | Event-driven (operating system notifications), not a repeating full scan. | M |
| WT-2 | A burst of changes becomes one batch (default wait 2 s). | M |
| WT-3 | Files still being written (partial downloads, temp files) are ignored until stable. | M |
| WT-4 | Create, change, delete and rename are all detected; a rename keeps the note's history. | M |
| WT-5 | Every event is written to the log before memory changes; on restart the log and the folder are reconciled, so nothing is lost. | M |
| WT-6 | It handles all file types, not only `.md`. Content is read only where the profile allows. | M |
| WT-7 | Source of a change (push, edit, download, sync) is recorded when it can be told, and "unknown" when it cannot. | S |

## 3.3 Memory, heat and ask

| ID | Requirement | P |
| --- | --- | --- |
| MEM-1 | Every note has a summary, a vector (with the model name) and links. | M |
| MEM-2 | Heat follows the real clock at all times. A note untouched for a year reads as cold. | M |
| MEM-3 | One search lights a note faintly but never puts it in working memory; about four opens or two edits do. | M |
| MEM-4 | A big batch adds little heat per file. | M |
| MEM-5 | Links strengthen with use, decay with time, archive below a line, and can return. | M |
| ASK-1 | Answers come with the notes and lines used. | M |
| ASK-2 | Every figure in an answer must appear in the facts given to the model; otherwise it is blocked. | M |
| ASK-3 | If nothing is close enough, or there is no data for advice, it says what is missing. | M |
| ASK-4 | A correction weakens the wrong path and strengthens the right one. | S |

## 3.4 Loops, nagging and profiles

| ID | Requirement | P |
| --- | --- | --- |
| LOOP-1 | Open loops are found by plain rules (not by the model): tasks, dates, questions, promises, empty sections. | M |
| LOOP-2 | Identical loops in duplicate copies of a note are shown once, with where else they appear. | M |
| NAG-1 | A daily list of at most 5, ranked by urgency. | M |
| NAG-2 | Ignored items escalate, then offer to plan a time slot. | M |
| NAG-3 | Snooze and done are one action. | M |
| NAG-4 | It learns when you act and which loop types you ignore. | S |
| HYG-1 | Duplicate folders, near-identical files, stuck items, naming drift and orphans are reported as proposals with reasons. | S |
| SHP-1 | A long or deeply indented block gets a suggested layout in `suggestions/`; the original is never edited; accept and reject are learned. | S |
| DL-1 | The Downloads profile uses names, sizes and dates. It never interprets content unless you switch reading on for that folder (D-20); then only PDF, PPTX, DOCX and XLSX under the size cap are read, and sensitive names are still never opened. Raw bytes of non-sensitive files may be hashed, only to find exact duplicates. | M |
| DL-2 | Files with sensitive names are counted and listed to you. They are never opened (size and dates only), never sent to the model, never exported. | M |
| DL-3 | Every proposed action is stored as a proposal; none is executed in v1. | M |
| SCH-1 | Outline notes are parsed into topics; your notes are matched to topics. | M |
| SCH-2 | Collected material is told apart from your own notes, with reasons shown, and you can override. | M |
| SCH-3 | No grade estimate without topic weights and at least two timed attempts with marks. | M |

## 3.5 API and viewer

| ID | Requirement | P |
| --- | --- | --- |
| API-1 | A local API on 127.0.0.1 only, protected by a session token. | M |
| API-2 | The API streams events live and serves the current graph with heat computed at request time. | M |
| VW-1 | The viewer contains no baked-in data, folder paths or thresholds. Everything comes from the API. | M |
| VW-2 | The viewer switches between places and shows the profile report of the selected place. | M |
| VW-3 | It shows clear empty, loading and "daemon not running" states. | M |
| PRIV-2 | Version 1 writes only inside `_symbiote/` or the central store. | M |

## 3.6 Non-functional

| ID | Requirement |
| --- | --- |
| N-1 | Fully offline after setup. |
| N-2 | Model plus memory plus program under about 10 GB on a 16 GB laptop. |
| N-3 | Default model is Qwen3 4B. Answer time target under 30 s; the 8B model is tested later as an upgrade. |
| N-4 | A first scan of about 400 notes finishes in under 30 minutes and can be stopped and resumed. A metadata-only scan (Downloads) of 5,000 files finishes in under 1 minute. |
| N-5 | Plain formats: SQLite and JSON lines. |
| N-6 | Every rate and threshold is a setting, never hard-coded. |
| N-7 | One clock abstraction. Tests can set the time. |
| N-8 | Every formula in Part 8 has an automated test. |

## 3.7 Readers, search and learning signals

| ID | Requirement | P |
| --- | --- | --- |
| RD-1 | PDF, PPTX, DOCX and XLSX files under the size cap are turned into text with a locator (page, slide, sheet and row range, or section). | M |
| RD-2 | Extraction runs in a time-limited subprocess. Zip files are checked for size, ratio and entry count. Macro files are never read. One bad file never stops the daemon. | M |
| RD-3 | Sensitive names are never read. Content reading in Downloads is off until switched on per folder (D-20). | M |
| RD-4 | A file is keyword-searchable as soon as its text is extracted, with no model running. | M |
| RD-5 | Indexing runs in the background, only when idle, at below-normal priority, in heat order, and resumes after a stop. | M |
| RD-6 | A file with the same hash reuses its chunks and vectors. An edit re-embeds only the chunks that changed. | M |
| RD-7 | Summaries are written lazily: only for hot, cited or clicked files. Others show a code-made outline. | S |
| RD-8 | Scanned, protected, oversized and failed files are recorded with the reason and shown in the report. | M |
| ASK-5 | Retrieval combines keyword and vector search. Heat boosts the result. | M |
| ASK-6 | The sources of an answer are shown, and the brain lights them, before the answer is finished. | M |
| ASK-7 | If the model or embedder is not running, ask still returns the matching passages and says why there is no written answer. | M |
| ASK-8 | An unchanged question over unchanged chunks returns the cached answer. | S |
| LRN-1 | Every answer has a one-tap rating, "got it" or "still lost", stored with the chunks it cited. | S |
| LRN-2 | Every citation of a slide, page, sheet or section is counted. | M |
| LRN-3 | A question that ends in "not enough evidence" is recorded as missing material, with its key terms. | M |
| LRN-4 | Repeated questions on the same topic are detected. | S |
| LRN-5 | Topics asked about often but never opened are listed as dodged topics. | S |
| LRN-6 | Dates found in files are proposed as facts with their source line, then compared with activity in that folder to show deadline risk. | S |
| LRN-7 | Version families (`final_v2_REAL.pdf`) are grouped and reported. | S |
| LRN-8 | Heat is also counted by hour and day per folder, to find peak windows. | S |
| LRN-9 | No insight is shown from fewer than the minimum number of events. Until then it says "not enough history yet". Every insight shows the evidence behind it. | M |
| LRN-10 | Only derived numbers and short chunks are stored. Never keystrokes, screenshots or audio. | M |

## 3.8 Profile brain and mascot

| ID | Requirement | P |
| --- | --- | --- |
| PB-1 | Every place has one profile type: Generic, School, Projects, Work, Downloads, Images or Video. | M |
| PB-2 | The type is proposed from a fingerprint computed by code: file kinds, a `.git` folder, course-style names, ages and sizes. The fingerprint holds counts, flags and buckets only. | M |
| PB-3 | You confirm the type once. Your answer is stored with the fingerprint and moves the score for similar folders later (D-16). | M |
| PB-4 | Each profile's checks come from a fixed registry in code. The model cannot add, change or invent a check. | M |
| PB-5 | The model is given the fingerprint only. It never sees file contents, and never sees file or folder names. | M |
| PB-6 | The model answers in one fixed short line: profile, confidence and a one-line reason. Anything else is discarded and the type code scored highest is used. | M |
| PB-7 | Report sentences are written by code from templates, with the numbers already in them. | M |
| PB-8 | The model may smooth the wording of a report sentence. The result must pass the truth guard (8.6): every number and name must already be in the template text. Otherwise the plain template is shown. | S |
| PB-9 | With no model running, type detection still works (code score only) and every report is shown from templates. | M |
| PB-10 | On this path the model never reads documents and nothing is summarised. | M |
| PB-11 | Background work for this path runs at low priority, in short bursts, and only when idle. | M |
| MS-1 | The mascot is a small borderless window with a transparent background that stays on top of other windows, can be dragged, and remembers where you left it. | M |
| MS-2 | It plays a gentle idle animation of a few frames or a slow bob. The animation can be turned off. | M |
| MS-3 | A click on the mascot opens the existing brain page (`symbiote-brain.html`) in the browser. | M |
| MS-4 | A speech-bubble window next to the mascot shows the reports and advice that the profile algorithms produce, read from the daemon's API. | M |
| MS-5 | Greetings and nudges come from templates written in code, for example "Hi Prince. You've been in your Anatomy folder for 40 minutes." | S |
| MS-6 | What you are working on is taken from the folder and file activity the watcher already records. No file is read. The wording says what was seen. | M |
| MS-7 | Nudges share the daily limit of the nag list (8.8), so there is one limit. | S |
| MS-8 | The mascot is a viewer. It computes no report, changes no file, and runs as its own process using the standard library only (D-24). If it stops, the daemon carries on. | M |
| MS-9 | The mascot cannot hold a conversation in version 1. | M |
| MS-10 | The character is an original design, drawn simply, or your own artwork. No existing character is copied. | M |
| MS-11 | The study app may later feed it "you are studying X" through the same interface, with no change to the mascot. | S |

# 4. Decisions

| ID | Decision | Reason |
| --- | --- | --- |
| D-1 | Memory lives outside the model | Models change; memory must survive |
| D-2 | One database per place, plus a small global registry | The place stays portable; places are listed centrally |
| D-3 | SQLite in WAL mode, not a graph database | Built in, readable from other languages, enough for tens of thousands of items |
| D-4 | Brute-force vector search first | Thousands of vectors need nothing special |
| D-5 | Qwen3 4B default, 8B tested later | Fits 16 GB and is faster; code computes the numbers so a small model is enough |
| D-6 | Code computes, the model words | Truth and testability |
| D-7 | Rules before models for finding dates, tasks and sections | Predictable, testable, no hallucination |
| D-8 | Read-only in v1 | Trust first; actions come with approval |
| D-9 | Heat uses the real clock | The old frozen clock stopped cooling; one clock abstraction prevents a repeat |
| D-10 | Place discovery is suggested, never automatic | You stay in control of what is watched |
| D-11 | Three profiles only, until they work | Avoids a wish list |
| D-12 | Downloads is the second folder, replacing the "messy downloads or repo" question | Metadata-only and very visible |
| D-13 | Obsidian plugin moved early | Saves are not use; opens are the real signal |
| D-14 | Training starts on a free cloud GPU, approved folders only | Hardware |
| D-15 | Grade range held | No honest estimate without past papers and marks |
| D-16 | Corrections are logged with their profile from day one | Training data later |
| D-17 | Heat and link numbers are the ones the current page already uses; the server computes them and the page only draws | You have seen them work, so nothing changes visibly when the server takes over |
| D-18 | New files are red until indexed and linked (at least 10 minutes); purple means heat only | One colour, one meaning |
| D-19 | Detect changes with the operating system's own change notifications first, called directly on Windows with no extra library; polling only as a fallback | Notifications cost almost nothing while idle. Rescanning a large folder every second wastes CPU and disk (see 5.4.1) |
| D-20 | Downloads content reading is opt-in per folder, limited to PDF, PPTX, DOCX and XLSX, with sensitive names still blocked | Attachments arrive there, but trust comes first |
| D-21 | Keyword search (SQLite FTS5) is built before embeddings and fused with them later | Instant, free, and works with no model |
| D-22 | Summaries are lazy | A 4B model cannot summarise a whole folder in reasonable time |
| D-23 | Extraction runs in a time-limited subprocess with zip-bomb checks | One bad file must not stop the daemon |
| D-24 | Standard library, plus a vendored `pypdf` and an optional `numpy`. Where Part 11 and the built code differ, the code wins. | Matches the program as built (D-19) |
| D-25 | Sources are shown before the answer | Perceived speed, and the brain stays honest |
| D-26 | The one-tap "got it / still lost" rating is the learning-outcome signal until quizzes exist | Activity is not learning; this is the cheapest honest measure |
| D-27 | No insight is shown without a minimum amount of history and its evidence | Early patterns from a few events mislead |
| D-28 | Profile types are Generic, School, Projects, Work, Downloads, Images and Video. Code works out the type from a fingerprint of the folder, you confirm it once, and your corrections are remembered for similar folders. This amends D-11: the types are named now, but their checks are built one profile at a time. | One folder, one meaning, one list of checks. The fixed lists keep it from becoming a wish list |
| D-29 | Each profile's checks come from a fixed registry in code. The model only picks the profile and never invents, adds or reorders a check. | No invented analysis; every check can be tested |
| D-30 | The model's job is narrow. It gets the fingerprint only (never file contents, never file or folder names) and answers in a fixed short format: profile, confidence and a one-line reason. A reply in any other shape is thrown away and code's top choice is used. | A small model on a CPU is fast enough for one short line, and cannot ramble |
| D-31 | Code writes the report sentences with the numbers already in them. The model may only smooth the wording. Code checks the result against the template (8.6) and falls back to the plain template if it fails. | The chat model rambled and invented numbers |
| D-32 | On the profile path the model never reads documents and nothing is summarised. Whether this also changes the lazy summaries of D-22 is an open item (Part 13). | You do not want summaries or the model reading your documents |
| D-33 | The mascot is a viewer. It shows what the daemon computes and reads it from the local API. It computes nothing and changes nothing. | The study app can feed it later without changing it |
| D-34 | The mascot is a floating borderless, transparent, always-on-top, draggable window made with Python's built-in `tkinter`, in its own process, with no new install. Windows first. | Fits the standard-library rule (D-24); the daemon already uses `tkinter` for the folder picker |
| D-35 | Clicking the mascot opens the existing brain page in the browser (`webbrowser.open` on the daemon's URL). Reports and advice appear in a small speech-bubble window beside the mascot. | The brain is not rebuilt inside the mascot; the report window needs no model |
| D-36 | Greetings and nudges are code templates. "You are studying X" is known from folder and file activity the watcher already sees, without reading any file. The model is optional wording polish only. The character is an original design. The study app will later bundle the profile brain and the mascot as parts. | Instant, no fan noise, and honest about how little it knows |
| D-37 | Add the front-window reading (`window_probe.py`) to the pipeline. It adds "this file was in front of you for N seconds" lines to the same activity record the watcher writes. It reads window titles only for the editors you allow and only keeps file names inside a watched folder; every other title is dropped at once. | You asked for it after the test showed your VS Code file, Chrome, Task Manager and PowerShell correctly. Saves alone cannot show reading, thinking or time in a file. |
| D-38 | The learning layer (Algos and Me) only reads the activity record and never writes to the watcher or to your folders. The activity record stays the master copy, so everything the layer builds can be rebuilt from it (as D-1 and 6.5 already say). | Matches how the prototypes are built today: both read the record and neither saves a file. |
| D-39 | Data first. The work from here is: DC1 collect all the data in the catalog (5.15); DC2 connect it to the watcher; DC3 feed it to Algos; DC4 feed it to Me; DC5 check that the results are meaningful. Everything else (reports, model wording, mascot words, search) is built after that and does not come before it. | Your instruction: build the system around all the data that can be had. |
| D-40 | Privacy rules are dropped from all documents (5 Dec 2026). They will be written later as one section of the agreements. Do not limit the design on privacy grounds. | Your instruction. Replaces the earlier "deferred, review after DC5" decision. |
| D-41 | The key listener keeps only the kind of key and the time, never which letter. | A design choice, not a privacy rule: letters would capture passwords and add nothing about habits. |
| D-42 | A meaning rule is a **clue**, not a verdict. Symbiote adds up all clues into a spread of chances; your check-in answers change how much each clue counts. (Decision Register R-12; structure in `Algorithm Structure.md`.) | Linked data gives better odds than any one rule, and a wrong guess is a lesson, not a failure. |
| D-43 | The check-in options are four plain kinds: **Learning, Doing, Resting, Stuck**, then "Something else" and "Skip". Your own words (coding, logo design, invoices) are labels from setup, not buttons. (R-13; replaces the 8 options.) | The words must fit anyone, and fewer options means more taps per option, so it learns faster. |
| D-44 | Setup asks what you use the PC for and which apps for each thing. You tick apps from a list (Windows' installed apps plus programs the watcher has seen), never free typing. A browser starts as "both". (R-14.) | Nothing is guessed from typing, and it fixes the cold start. |
| D-45 | The browser extension sends the page kind, site, title, address, sound and layout (split, single, unknown) for Chrome and Edge. A PDF is recognised by its address, Chrome's PDF viewer page, a `blob:` address, or the server saying `application/pdf`. Split view needs Chrome 155 or newer. (R-15.) | The window title alone cannot tell a PDF from YouTube inside one browser. |
| D-46 | `docs/MASTER.md` is the entry point. Where two documents disagree, **the most recent decision wins**, and MASTER.md records each clash and which side won. Older "this document wins" lines no longer apply. | Documents kept drifting apart. One place says what is true today. |
| D-47 | Page kind is a fact; what it leans toward is a guess. Title words are a clue: learning words lean Learning, music words and radio-mix addresses lean Resting, no match leans zero. No artist lists. They need their own family or a pair (OPEN), not the halved Browser family. (R-16.) | A PDF is a PDF, but a video page needs its title to tell a lecture from music. |
| D-48 | The four options are the one target. Groups of signals (two, four or more that move together) each give evidence toward them. Clues have different strengths. A group with no data adds zero. Folder and file data is a group too. Your answer is never rejected and never averaged with the guess: it wins for that stretch and adds weight to the clues that were on. Learning runs at the end of each day. (R-17.) | Some data is obvious and means more than other data; averaging would dilute the groups that know something. |
| D-49 | Me is not only about files. It also gives a second opinion on the four outputs and turns answered days into habits. The brain page has two sides with a flip: Files (as today) and Habits (links, heat, the whys, times, summaries). (R-17.) | Files are the main data but not the only data. Algos and Me are unconnected, so they may be redesigned. |
| D-50 | The title-word list exists now as `learning/title_words.json`, unscored. Every receipt and time table slot saves the raw measure of every clue (also silent ones), the matched words with tier and side, why a match was silenced, and the list version, so a past day can be re-scored with new weights. Video pages that matched nothing are saved for review. Scores stay `null` until scoring is built. (R-18.) | Scoring comes later; it only works if the data it needs was saved. |
| D-51 | Focus is a second stream beside the four options, not a fifth option. Each minute gets an option (what) and a focus state (how: focused or not focused). First version built as `learning/symbiote_focus.py` (FS1); every rule is a starting guess. PROPOSED, see R-19 | Claude, from your words, 6 Dec 2026 |

# 5. Architecture

## 5.1 The parts

| Part | Job |
| --- | --- |
| **Daemon** | One background process: runs the watcher for every confirmed place, runs jobs, serves the API |
| **Registry** | Global database of places, settings and discovery candidates |
| **Place memory** | Per-place database and files (schema in Part 6) |
| **Watcher** | Operating-system file events per place, batching, stability checks |
| **Readers** | Turn a file into text and facts; the profile decides which readers run |
| **Profiles** | Detect kind of place, extract entities, run analysis, give advice, supply layouts |
| **Brain** | Qwen3 4B in Ollama: summaries and wording only |
| **Embedder** | `nomic-embed-text` in Ollama |
| **Scheduler** | Daily jobs: decay sweep, loop refresh, nag list, journal |
| **API** | Local HTTP: reads, a live event stream, and a few user actions |
| **Viewer** | Static page, data from the API only |
| **CLI** | `symbiote` commands for the same actions |
| **Obsidian plugin** | Sends "opened" events (small, built early) |

The rule from v0.1 stands: the memory and log belong to the core. The viewer, CLI and plugin only ask the API or send events.

## 5.2 Process model

```
 symbiote (CLI)  ->  starts or contacts the daemon
 daemon:
    watcher threads (one observer per place)
    job runner (summaries, embeddings, analysis)    <- uses Ollama
    scheduler (daily jobs)
    API server on 127.0.0.1:<port>  ->  serves viewer + /api/...
 Obsidian plugin ->  POST /api/p/<id>/open
```

A single daemon avoids many scripts each with its own state. If the daemon is not running, the CLI starts it; the viewer shows a "not running" state with the one command to start it.

## 5.3 Place resolution and discovery

**Resolution order** (first that applies):

1. An explicit path (`symbiote place D:\Study`).
2. **Drop-in:** the program sits in a folder, so that folder is the place. This is the original "drop it into any folder" idea.
3. The current folder, when run from a terminal inside it.
4. The saved places in the registry.

**Discovery** runs on first start and from "Find places" in the viewer. It proposes candidates only:

| Candidate | How found |
| --- | --- |
| Standard folders | Downloads, Documents, Desktop, Pictures, Videos, Music (the operating system's known-folder locations) |
| Obsidian vaults | Folders containing `.obsidian`, searched to a limited depth under your home folder |
| Code repositories | Folders containing `.git`, same depth limit |

Excluded always: AppData, Windows, Program Files and similar. Each candidate shows the reason it was suggested and buttons **Watch** and **Skip**. Skips are remembered. Candidates are not watched until confirmed (PL-3, D-10).

**Add folder** in the viewer opens a folder browser served by the API (it lists directories on the laptop, limited to your home and drives, bound to localhost). This is how you add a folder without typing a path.

**Storage location per place:** `inside` puts `_symbiote/` in the folder (right for vaults and repos, and it moves with the folder). `central` stores the same files under the user's app-data directory, keyed by place id (right for Downloads, so nothing is added to a folder you clear out often). Both use the same layout, and PRIV-2 holds for both.

## 5.4 The watcher

### What the current `symbiote_watch.py` does

It takes one folder path on the command line, scans the whole folder every second with `os.walk`, and watches only `.md` files. It writes events next to the script, labels a change a "push" if the git HEAD moved, and serves the HTML from its own directory. It handles one place, polls the whole tree each second, and cannot see any file type except Markdown.

### What the new watcher does

| Concern | New design |
| --- | --- |
| Detection | `watchdog` observers (event-driven). A slow reconcile scan (default every 10 minutes) catches anything missed, and runs at start to catch changes made while off. |
| Places | One observer per confirmed place, from the registry. No command-line path. |
| File types | All types are recorded (name, kind, size, times). Content is read only when the place's profile allows it. |
| Batching | Events collect for `debounce_seconds` (2); a quiet period closes the batch. The wait does not block other places. |
| Partial files | A file whose size is still changing, or with a partial name (`.crdownload`, `.part`, `.tmp`, `~$`), is held until stable for 2 checks. |
| Renames | Native move events, plus a hash match for rename-by-copy, so a note keeps its history. |
| Ignored | Hidden folders, `_symbiote`, `node_modules`, `.git` internals, temp files. The list is a setting. |
| Source | `push` when a git HEAD changed in the batch, `sync` when more than 50 files changed in 5 seconds, `download` in a download place, else `edit`; `unknown` when unsure. |
| Order of work | Append to the log, then update memory (WT-5). On start, replay unapplied log entries, then reconcile with the folder. |
| Event size | Events carry paths and metadata; link extraction and reading happen in the job runner, not the watcher. |

### 5.4.1 D-19: change notifications first, polling as fallback

**Status:** built (3 December 2026) and tested with a stand-in for the Windows notifier. **Not yet run on a real Windows machine.** Recorded 3 December 2026.

**Where the code is today.** `symbiote_watch.py` does not follow the table above yet. It rescans the whole folder (names, sizes, modified times) about once a second. That is simple and safe, but the cost grows with the number of files. A small notes folder is fine. A Downloads folder with tens of thousands of files would rescan constantly. This has not been measured, so the point where it becomes slow is unknown.

**Decision.** Use the operating system's change notifications as the main way to detect changes (on Windows, the `ReadDirectoryChangesW` interface, called directly from Python with the built-in `ctypes`). Keep polling, but only as a fallback. The choice is made per place, at start, and shown in the AGENT window ("Detecting changes: notifications" or "Detecting changes: polling, and why").

| Rule | Detail |
| --- | --- |
| Primary | Notifications for each watched place. The program does nothing between events. |
| Safety net | A slow reconcile scan (default every 10 minutes, a setting) and one scan at start and when the laptop wakes, to catch anything missed or changed while off. |
| Fallback to polling | If the Windows call is not available (Mac and Linux for now), if starting it fails, if the observer reports an error, if the place is on a network or removable drive where notifications are unreliable, or if a start-up self-test fails (see below). The reason is written to the log and shown in the AGENT window. Nothing is lost, it is only slower and heavier. |
| Self-test | When a place starts, the program checks that notifications actually arrive (it creates a tiny hidden marker file, `.symbiote-selftest-<random>`, in the watched folder, waits for its notification, then deletes it; if the folder cannot be written to, polling is used). If no event arrives within a few seconds, it falls back to polling for that place. This is the "if it works" test: notifications are used only when proven on this machine. |
| Stability | Unchanged. A change is accepted only after the file looks the same on 2 checks, so half-finished downloads and saves stay quiet. Events trigger the check, and the check reads size and modified time only. |
| Batching | Unchanged. Events collect for `debounce_seconds` (2). 20 saves at once are still one batch. |
| Ordering | Unchanged. Append to the log first, then update memory (WT-5). |
| Opens | Unaffected. Opens come from the recent-files list (separate thread), not from change notifications. |

**Why the direct Windows call and not the `watchdog` library.**
- Both use the same Windows mechanism underneath, so idle cost is the same (near zero). The difference is the layer on top.
- Calling it directly removes the library's extra threads, event objects and queue. Less work per event, and the biggest saving is when thousands of files change at once.
- We choose the buffer size (large, to avoid dropped events) and ask only for the change types we use (name, size, modified time), so Windows reports less.
- No dependency to install, nothing to break when a library updates, and the installers stay as they are.
- This has not been benchmarked. The expected gain over `watchdog` is small in everyday use and larger in bursts. The first build should include a simple measurement (CPU and events per second while 5,000 files change) so the choice is confirmed with numbers, not assumed.

**Cost and trade-offs.**
- Expected result: edits appear within about 2 to 3 seconds (the debounce), with near-zero idle CPU and disk.
- More code to write and test than using a library, and it is Windows-only. Mac and Linux stay on polling until a notification backend is added for them (a later decision, and `watchdog` can be used there without affecting Windows).
- Risk: notifications can overflow or drop events when thousands of files change at once. The reconcile scan after a large batch, and the 10-minute scan, cover this.
- The tests must cover both modes, and must prove that a file the program should not read is still never opened in either mode.

**Not decided here.** Whether to build it now. That needs your approval before any patch is made.

## 5.5 Data flows

**Placing a folder (once):** confirm place, create memory, walk the folder recording metadata, run the profile detector, readers produce text for allowed files, jobs write summaries and vectors, links are built, a report is written. Metadata is visible immediately; summaries arrive later as jobs finish.

**Watching (always):** event, batch, log, memory update, heat added, loop refresh for changed text, trace message to the stream.

**Asking:** embed the question, start notes from vector search, spread activation, collect facts, the model words an answer, the answer is checked (sources exist, every number is in the facts), memory updates with what was used.

**Daily:** decay sweep (links archive or revive), loop refresh, urgency recompute, nag list for today, progress snapshot, journal note.

## 5.6 The local API

All under `http://127.0.0.1:<port>`; every request carries the session token; `p` is the place id.

| Endpoint | Purpose |
| --- | --- |
| `GET /api/health` | Daemon status, versions, model reachable or not |
| `GET /api/config` | Thresholds and colour rules the viewer must use |
| `GET /api/places` | Places with status, profile, counts |
| `GET /api/discover` | Candidate places and reasons |
| `POST /api/places` | Confirm a candidate or add a folder |
| `PATCH /api/places/{p}` | Pause, resume, change storage, remove |
| `GET /api/browse?path=` | Folder browser for Add folder |
| `GET /api/p/{p}/graph` | Nodes, links, heat computed now |
| `GET /api/p/{p}/stream` | Server-sent events: batches, heat changes, new links, jobs |
| `GET /api/p/{p}/report` | The profile's report, as sentences made from templates (Downloads, School, and the other profile types as they are built) |
| `GET /api/p/{p}/now` | New, for the mascot: the folder you are active in, minutes of recent activity, the profile type, and the next nudge. Names, counts and minutes only; never file contents |
| `GET /api/p/{p}/loops` | Open loops with urgency |
| `POST /api/p/{p}/loops/{id}` | Done, snooze |
| `POST /api/p/{p}/ask` | Ask a question |
| `POST /api/p/{p}/open` | "Note opened" (from the plugin or the viewer) |
| `POST /api/p/{p}/correct` | A correction |
| `GET /api/p/{p}/progress` | Progress report |

## 5.7 Event types

Existing: `node_created`, `node_changed`, `node_removed`, `node_renamed`, `summary_written`, `link_formed`, `link_archived`, `link_revived`, `query_asked`, `answer_given`, `node_opened`, `correction_made`, `rules_changed`. New: `place_added`, `place_paused`, `profile_proposed`, `profile_confirmed`, `fact_proposed`, `fact_confirmed`, `loop_found`, `loop_closed`, `nudge_sent`, `nudge_outcome`, `suggestion_made`, `suggestion_outcome`, `analysis_run`.

**As built (4 December 2026):** the activity record the watcher writes uses short types such as `create`, `modify`, `delete`, `rename`, `open`, `co`, `search`, `index`, `scan_done`, `forget` and `loop_action`. `symbiote_algos.py` reads only `create`, `modify`, `open`, `co`, `search` and `delete`. The names above are the design names. Proposed new type for the window reading: `front` (see 5.14).

## 5.8 The viewer contract

The viewer is a thin client. It must:

1. Contain **no data, no folder paths and no thresholds**. On load it calls `/api/config`, `/api/places`, then the selected place's graph and report.
2. Colour and size every note from the `score` and `state` fields the server sends, using the colour rules in `/api/config`. Change a setting and the picture changes with no edit to the page.
3. Keep a place switcher and an Add folder control.
4. Update live from the event stream, with no full reload.
5. Show the selected profile's report panel (for Downloads: kinds, age, duplicates, biggest, installers; for School: coverage and empty sections), plus the open-loops panel.
6. Show honest states: no places yet, scanning (with progress), daemon not running, model not reachable, and "not enough evidence".
7. Present its explanations in minimisable glass windows (Agent, Memory, Report, Loops, Ask, Tools) whose text is built from computed facts, each line with a source.
8. Show a new file as a red dot until it is indexed and linked (at least `new_file_red_minutes`); purple is used for heat only.
9. Let any dot be reached: zoom toward the cursor, pan, focus, go to a note by name, and group far dots into clusters that open as you zoom.
10. Serve its own three.js file, so the page works offline.

The brain drawing is kept as it is. The surrounding look and feel is specified in the companion file, Part 2, and belongs to step W1.

### 5.8.1 What the current page does (read from `symbiote-brain.html`)

| Fact | Consequence for the design |
| --- | --- |
| About 50 KB of data (notes, written links, git history) is embedded in the page as one constant, and the search suggestions are typed in. | Replaced by the API; suggestions come from the place's hottest notes and most-searched words. |
| New events arrive by the page fetching `events.jsonl` from the folder it is served from, every 1.5 seconds, and it keeps only `.md` files. | Replaced by the event stream (5.6); all file types are shown. |
| Your searches and opens are kept in the browser's own storage. | They become `open` and search events on the server, so they survive a change of browser or device. |
| Heat, link strength and decay are computed in the page. | The server computes them (8.2, 8.3); the page draws `score` and `state`. |
| The clock follows real time (the old freeze is already fixed in this page). | Kept; the server uses the same single clock (8.1). |
| Caps: starting notes plus 300 new ones, 7,000 links, 600 light bolts. | Replaced by drawing limits in settings plus clusters (Part 7). |
| The camera moves only along one line (distance 90 to 700), cannot pan, and a click picks within 18 pixels. | Replaced by the navigation in the companion file, 2.5. |

## 5.9 Safety boundaries

| Boundary | Rule |
| --- | --- |
| Network | The API binds to 127.0.0.1 only; a session token is required; cross-origin requests are rejected. |
| Writes | Only inside `_symbiote/` or the central store (PRIV-2). |
| Path safety | Every path in an API call is resolved and must sit inside a registered place. |

## 5.10 Failure handling

| Failure | Behaviour |
| --- | --- |
| Daemon crashes mid-update | On restart, replay the log from the last applied event, then reconcile with the folder. |
| Ollama not running | Metadata, heat, loops and Downloads reports keep working; summaries and ask wait, and the viewer says why. |
| Folder disappears (drive removed) | Place marked offline; nothing is deleted from memory; resumes when it returns. |
| Huge batch | Batch factor limits heat; jobs queue with a cap on parallel model work. |
| Unreadable file | Recorded with the reason; skipped by readers; shown in the report. |

## 5.11 Reader and index pipeline

Each file moves through stages on its own. A file is searchable after E2.

| Stage | What it does | Model needed | Cost |
| --- | --- | --- | --- |
| E0 Metadata | Name, size, times, kind (exists) | No | Tiny |
| E1 Extract | Text with locators, in a time-limited subprocess | No | Low to medium |
| E2 Keyword index | Chunks go into an FTS5 table | No | Low |
| E3 Embed | One vector per chunk, in batches | Embedder only | Medium |
| E4 Summary | Short summary of the file | The 4B model | High, so lazy |

A `jobs` table holds one row per file and stage, so a stop or a crash loses nothing. One worker runs only when idle and at below-normal priority. The algorithms are in 8.14.

## 5.12 Ask path

```
question -> route (code) -> hybrid retrieval (8.15) -> evidence gate
         -> sources sent to the viewer at once
         -> prompt (fixed start, 4 to 6 chunks) -> 4B model, streamed
         -> truth guard (8.6) -> answer, cache, rating prompt (8.16)
```

| Failure | Behaviour |
| --- | --- |
| Ollama down | Keyword passages shown; the viewer says the model is offline |
| Embedder missing | Keyword only; embedding jobs wait |
| Index not finished | Answers from what is indexed and says how many files are done |
| Extraction failed | Reason in the report; the file stays name-searchable |

## 5.13 The mascot

**What it is:** a small character that floats over your screen. It greets you, says which folder you are active in, shows the reports and advice the algorithms produce, and opens the brain page when you click it.

**How it is built**

| Part | Design |
| --- | --- |
| Process | `symbiote_mascot.py`, started by the daemon or by its own shortcut. A separate process, so a crash never stops the watcher (MS-8). |
| Window | `tkinter`, borderless, transparent background, always on top, draggable, position remembered (D-34). Windows first. Mac and Linux are not tested. |
| Animation | A few frames or a slow bob at a low frame rate (`mascot_fps`). It can be turned off. It stops while the speech bubble is closed and the screen is idle. |
| Click | Opens the brain page in the browser by calling `webbrowser.open` on the daemon's address, the same way the daemon already opens the page (D-35). |
| Speech bubble | A second small borderless window beside the mascot. It reads `GET /api/p/{p}/report` and `GET /api/p/{p}/now` and shows the text. It needs no model. |
| Data | The mascot gets the port and session token from the daemon that starts it. It only reads. It never opens a folder. |

**What it says**

- Greeting on start and nudges during the day come from code templates, for example "Hi Prince. You've been in your Anatomy folder for 40 minutes."
- The wording follows the profile: in a School folder it may say "studying"; in Projects and Work, "working on"; in Downloads, Images and Video it only reports (cleanup, duplicates, space used).
- Nudges come from the nag list (8.8) and share its limit of 5 a day.
- Reports and advice are the sentences code made for the profile's checks (8.17). The model may smooth the wording, never the numbers.

**What it cannot do (be honest about these)**

| Limit | Why |
| --- | --- |
| It knows which folder and files you are active in, not what you are really doing | A PDF left open while you watch videos still looks like study. The wording says what was seen, and only minutes with real events are counted |
| It cannot chat | The 4B model on this CPU is too slow for conversation (MS-9) |
| Habit insights are basic | Time spent, streaks, topics gone cold, open loops, and LRN-9 still applies: no insight from too little history |
| Fullscreen video and games can hide it | An always-on-top window does not always stay above them. To be tested on the Dell. No fix is promised |
| Animation costs CPU | Few frames, low rate, off switch. Measure before adding anything |
| Characters | Original design only (MS-10) |

**Where it fits in the study app:** the mascot stays a viewer. When the study app exists it supplies "you are studying X" and its own advice through the same API, and the mascot does not change (D-33, MS-11).

---

## 5.14 The learning layer and the window reading (built as prototypes, not yet connected)

**Status, 4 December 2026:** `symbiote_algos.py`, `symbiote_me.py` and `window_probe.py` are in the repository. None of them is called by `symbiote_watch.py` or the mascot. They meet the rest of the system only through the activity record (`events.jsonl`). Nothing from the earlier design has been removed.

**Update 6 December 2026 (R-17, D-49):** the text below says Algos and Me are about files. That is how they were built, not how they must stay. They are not connected and have not run on real history, so they may be redesigned. Me gets a second job: a second opinion on the four outputs, and habits learned from answered days. The brain page gets a Habits side next to the Files side.

**Update 6 December 2026, later (checked in the code): where Algos output goes.** Algos output does not reach anything that runs today. What reads what:

- `symbiote_watch.py` does not import Algos or Me. The watcher computes its own heat and links (8.2, 8.3).
- `symbiote_me.py` imports Algos (for `TensorMemory`). That is the only link inside the product.
- `symbiote_clues.py`, `symbiote_combine.py` and `symbiote_guess.py` do not read Algos. Of the file clues, `file_edit` and `file_open_no_edit` are built (they read the time table's `files` block). The three that need Algos (`front_file_hot`, `front_file_loop`, `co_edit_group`) are listed there as not built because Algos is not connected.
- `symbiote_timetable.py` (DC3) is standalone. It turns the time table into facts for Algos, but Algos does not call it, so those facts only print from its command line.
- No model words the facts list yet (stage 4 above), and the brain page has no Habits side yet.

So Algos is a prototype whose results are only printed. The meaningful destinations, all still to build: (1) the file clues in 5.16 and `PIPELINE_MAP.md` section 4b, which turn heat, open loops and co-edited groups into clues for the guess; (2) the habit facts for the weekly report; (3) Me's fingerprint (DC4). Until step (1) is done, nothing the user does to a file reaches the guess through Algos; the guess sees files only through the time table's per-minute `files` block. This is tracked as DC3b in `BUILD_TRACKER.md`.

### The chain

| Stage | Part | What it does | State |
| --- | --- | --- | --- |
| 1 | Watcher (`symbiote_watch.py`) | Writes saves, opens, files used together, searches and deletes to the activity record | Built, run on Windows |
| 1b | Window reading (`window_probe.py`) | Reads which allowed editor window and file is in front, and for how long, with idle time left out | Built as a test and run once on the real PC (it read VS Code, Chrome, Task Manager and PowerShell correctly). **Now connected** as `symbiote_front.py` (DC2), which writes `front.jsonl`; ran on your PC 6 Dec |
| 2 | Algos (`symbiote_algos.py`) | Reads the record and builds the multidimensional memory (below), then the algorithms and the weekly facts list on top of it | Written, not yet run on real history |
| 3 | Me (`symbiote_me.py`) | Small learning programs (plain numpy, trained only on your history): file fingerprints, habit groups, study / work / other labels from a few tags, unusual days, routines, and a chooser for which file the slow model works on next | Written, not yet run on real history |
| 4 | Model | Words the facts list. Nothing plugs it in yet | Model tests done (S0), nothing connected |
| 5 | Page and mascot | Show the words. The mascot still shows placeholder text (MC1) | Built, placeholder text |

### What "the multidimensional memory" is

It is the first of Algos' four layers (`TensorMemory`): one row per file, with columns for heat, saves, opens, searches, age, idle days, size and how many files it is linked to. It also holds an hour-of-day table, a weekday table, a table of which files are used together, and a table of which file is opened after which. It exists only in the running program. It is rebuilt from the whole activity record every time Algos runs, and nothing writes it to disk. `memory.db` (Part 6) is not built, so it does not hold this table either. Where this table is saved is an open decision (Part 13, item 14).

### What the record carries today, and what Algos understands

Algos reads these event types from the record as built: `create`, `modify`, `open`, `co` (files used together), `search` and `delete`. It ignores any other type, including `rename`, `index`, `forget`, `loop_action` and `scan_done`. The names in 5.7 are the design names; where they differ from the record as built, the built record wins (D-24). The window reading would add a new type, proposed name `front`, with the file path, seconds in front and the hour. Algos would ignore it until a new column (seconds in front, plus by hour) is added to the table. Me builds each file's fingerprint from five scalar columns (heat, saves, opens, idle days, links) plus the hour and weekday tables, so Me would also need the new column added to its list before it uses it.

### Overlaps and conflicts to settle (none removed yet)

- **Two versions of heat and links.** The watcher already computes heat and links (8.2, 8.3, D-17). Algos rebuilds heat and links from the record in its own way. Until one is named the master there are two versions of the same idea. D-17 says the server's numbers are the ones the page draws; Algos' numbers are used only by Algos and Me.
- **numpy.** D-24 and open item 7 treat numpy as optional with a pure-Python fallback. Algos and Me need numpy and have no fallback.
- **What the window cannot see.** Scrolling in a PDF or in any app leaves no trace in the title. Only the open file's name and the time it is in front can be known.

### What this is for

The facts list from Algos is the input to stage 5 of the Emergent Pipeline (the model words the facts, code checks every number). Me supplies the answer to "what counts as study" without a fixed folder list: you tag a few files and it labels the rest, or says "unsure". Where there is too little history, each part must say "not enough yet" and not guess. Unusual days need about 14 days of events, routines need a few dozen opens, and the chooser stays the plain heat ranking until about 20 outcomes are seen.

### Not checked

All earlier tests of Algos and Me used a made-up student. They have not been run on your real record. The test files written for them (`test_algos.py`, `test_me.py`, `test_window_probe.py`) are not in the repository's `tests` folder, so test counts reported in earlier chats were not rechecked for this update.

## 5.15 The data catalog (everything we can try to collect)

**Purpose:** this is the full list of data Symbiote can try to collect from the computer, taken from your list of habit signals. The work is focused on this data first. Everything else (reports, the model, the mascot's words) is built after the data is collected, connected and giving meaningful results.

**Status, 4 December 2026:** only two kinds of data have run on your PC. (1) File data from the Watcher: saves, opens, files used together, searches, deletes. (2) From `window_probe.py`: which program is in front, how long, idle time, and switches. Everything else below is **untested**: "Yes" means Windows lets a program read it, not that it has worked here. Each item must be tested on your PC before it is relied on.

**How the listening works (design choice D-41):** a small background listener reads mouse movement, clicks, wheel turns and key presses as they happen. For keys it keeps only the kind of key (letter, backspace, shortcut, arrow, page key) and the time. It never keeps which letter was pressed. It keeps counts and timings, not raw events, as far as that is possible.

**Key:** Yes = Windows gives it directly. Partly = depends on the program, or comes out rough. No = cannot be had this way.

### Group 1. Mouse and cursor

| Signal | Can we? | How |
| --- | --- | --- |
| Cursor speed, smoothness, wandering path, tiny shaking | Yes | Read the cursor position many times a second and work out distance over time |
| Cursor parked on the document or at the edge | Yes | Compare the cursor position with the front window's position and size |
| Cursor drifting toward the taskbar, tabs or close button | Yes | Same positions, checked against the window's edges |
| Hovering still over the page | Yes | The cursor stays inside the window and barely moves for a few seconds. Which word: no |
| Following text with the cursor | Partly | Slow, steady sideways movement across the page is a rough sign |
| Rage clicks, right-clicks, double-clicks | Yes | Listen for clicks and count them in a short time |
| Selecting text | Partly | A double-click or click-and-drag is visible; whether text was really selected is not |

### Group 2. Scrolling and navigation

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

### Group 3. Screen and view

| Signal | Can we? | How |
| --- | --- | --- |
| Window resize, split screen, fullscreen, which monitor | Yes | Read the window's position and size and compare with the screen sizes |
| Zoom changes | Partly | Count Ctrl with wheel, plus and minus. The zoom level itself: no |
| Dark mode | Partly | Windows keeps a setting for it |
| Brightness, font size, reader mode | No | Depends on the program |

### Group 4. Content (slides, pages, PDFs)

The words on each page come from the file itself. The hard part is knowing **which page you are on**.

| Signal | Can we? | How |
| --- | --- | --- |
| Which page you are on | Partly | Some programs show it in the window title. Otherwise it is guessed from how far you scrolled and the file's page count, which drifts. Must be tested with your PDF program |
| Time per page, time per word, skipped pages, repeat visits, exit page, last page reached | Partly | All need the page number above. Time per word then comes from the file's text |
| Slowing on equations, tables and code | Partly | Needs the page number and the file's text to know what is on that page |
| Ctrl+F being used | Yes | Count the key combination. The words searched for: not available, because letters are not kept |
| Copying, and where it is pasted | Yes | See Ctrl+C, then which window is in front at Ctrl+V. The copied text is not read |
| Highlights and notes | Partly | If your program saves them into the file, the Watcher sees the file change |

### Group 5. Keyboard (kinds of key and times only)

| Signal | Can we? | How |
| --- | --- | --- |
| Typing speed, change over a session, pauses between bursts | Yes | Key times only |
| Backspace share | Yes | Count backspace against all keys |
| Alt+Tab, Ctrl+Tab and similar shortcuts | Yes | Count by key combination |
| How long a key is held, gap between keys | Yes | The press and release times |

### Group 6. Windows, apps and focus

| Signal | Can we? | How |
| --- | --- | --- |
| Time in each program, switches, which program to which | Yes | Done by the probe |
| Time before coming back to study | Yes | From the switch lines |
| First distraction in each session | Yes | You give a list of study programs and distraction programs |
| Number of windows open | Yes | Count them |
| Number of browser tabs | Partly | The browser extension (D-45) can count the tabs in the front window; not sent yet. The web address of the front tab: **Yes**, from the extension (Chrome and Edge only) |
| Which site, kind of page (video, PDF, AI chat, mail, ...), split view | **Yes** | From the browser extension (D-45): site name, tab title, address, page kind, sound and layout. Built and checked on your PC on 5 Dec 2026 |
| Notifications arriving | Hard | Left for later |
| Music or video playing | Partly | Windows knows which program is making sound; the song name only shows if that program puts it in its title |

### Group 7. Presence, idle and sleep

| Signal | Can we? | How |
| --- | --- | --- |
| Idle time in short, medium and long bands | Yes | Done by the probe (last-input timer) |
| Screen lock, sleep, wake, lid closing | Yes | Windows announces these |
| Time from waking to the first real action | Yes | Wake time to the next input |
| Who locked it (you or the timeout) | Partly | A timeout shows up as a lock after a long idle time |
| Video playing with no input | Partly | Sound from a program, with no input |
| Phone pickups | No | Needs an app on the phone |

### Group 8. Time context

| Signal | Can we? | How |
| --- | --- | --- |
| Time of day, weekday, day of month, time since first activity of the day | Yes | The computer's clock |
| Exam or deadline dates, planned start time | Yes | You tell Symbiote the dates |
| Power cuts | Partly | A laptop switching to battery suggests one |
| Internet down | Yes | Check whether the connection works |
| Weather | Partly | Needs an internet weather service |
| Time since your last meal | No | Only if you log it |

### Group 9. Session structure

Worked out from the signals above, so **yes** once they exist: session length, how focus fades, breaks, warm-up, the order of things you open, switching between subjects, how a session ends, and streaks. What counts as one session must be decided; the earlier gap guess was shaky.

### Group 10. Files and folders

The Watcher already covers most of this. **Yes:** open counts, time of day per folder, files used together, what is opened after what, edited versus only-read files, renames and deletes, abandoned files, file age, versions like "final_v2" (from names), files opened and closed within 10 seconds (now that the window reading shows how long a file was in front), downloads never opened (if Downloads is watched). **Partly:** folder depth. **No:** searches typed in File Explorer.

### Group 11. Learning results

| Signal | Can we? | How |
| --- | --- | --- |
| Quiz and flashcard scores | No, not yet | Symbiote has no quiz. The study cards site would have to send them. The plan only has a "got it / still lost" tap |
| One-tap mood or energy prompt | Yes | Through the mascot |

### Group 12. Device

| Signal | Can we? | How |
| --- | --- | --- |
| Battery, charging, connected Wi-Fi name, external monitor, laptop or desktop, computer load | Yes | Windows reports these |
| Headphones connected | Partly | Depends on how they connect |
| Microphone noise level | Possible, low value | Left until last |

### The eight algorithms on top of the data (built after the data works)

Focus score per minute; confusion detector; exit predictor; peak-window finder; personal forgetting curve; workflow miner; avoidance detector; anomaly detection. Three are close already: "what is opened after what" is in Algos, unusual days are in Me, and the focus score needs only the new columns. Confusion, exit prediction and avoidance need the page number. The forgetting curve needs quiz scores, which do not exist yet.


## 5.16 The pipeline build specification (how each stage is made)

**Status, 6 December 2026:** stage A is built (the input listener and device reader have not run on your PC yet). Stage B is built and ran on your real front and browser data. Stages C to E and I are built as step GU1a and tested on made-up data only; their title-word, browser-tag, split-layout, sound, time-of-day, mouse-heavy and file clues are not built yet (listed in `NOT_BUILT` in `symbiote_clues.py`). Stages F, G and H, and stage D, are planned. Earlier status, 5 December 2026: only stage A was built. **Every number below is a guess until your answers change it.** The rules for each layer (what it may and may not do) are in `Algorithm Structure.md`; this section says how each stage will be made, with which file, and how it is tested.

```
Windows and the browser
  A READ     files, front window, keys, mouse, scroll, sound, idle, browser tabs     -> events.jsonl, browser_tabs.jsonl
  B MEASURE  clean numbers per minute, with how many events are behind each           -> time table (5-minute rows of 1-minute slots)
  C CLUE     one measure alone leans toward the four options                          -> leans
  D PAIR     two measures together, only if the pair earns its place (at most 5)      -> leans
  E COMBINE  add the leans, guard against counting one event twice                    -> a spread of chances
  F SETUP    your labels and apps (feeds clue app_label)
  G SHOW     the check-in bubble, order only                                          -> your answer
  H LEARN    your answers change the clue weights (counting first, the net later)     -> new weights, back into C to E
  I RECEIPT  every guess saves how it was made                                        -> receipts.jsonl
```

| Stage | How it will be made | Reads | Writes | Tested by | State |
| --- | --- | --- | --- | --- | --- |
| **A Read** | Files: `symbiote_watch.py`. Front window and program: the `window_probe.py` reading, connected in DC2. Keys (kind only, D-41), mouse, scroll, sound, idle, switches: one background listener, the signals proved in `live_signals_test.py`, with an off switch per group (DC2). Browser: the extension and `symbiote_browser.py`. A reader only reads. It never decides a meaning, and a bad reading is fixed here, never in a rule. | Windows, the browser | `events.jsonl`, `browser_tabs.jsonl` | Part A and the browser tests F1 to F4 in `Live Signals Test Cases.md`; `tests/test_browser.py` | Files, browser, front window (`symbiote_front.py`): **built and ran**. Input listener (`symbiote_input.py`) and device reader (`symbiote_device.py`: sound, lock, battery, written to `device.jsonl`): **built, Linux tests only, not run on your PC** |
| **B Measure** | `symbiote_measure.py` reads the two files and writes the time table: one row per 5 minutes holding five 1-minute slots (R-2). Each number carries how many events are behind it. Browser rules, see below. Stored in its own small file; where is still OPEN (Emergent Pipeline, decision 6). | A | time table | Synthetic files with known answers; then Part B (steady over repeats). First real test: your 5 Dec sample | **Built** (DC2b ran on your real front and browser data: 34 rows from 330 front and 46 browser lines). Input, device and file-event joins (DC2d, DC2e, DC2f): built, not yet run on real files |
| **C Clue** | `symbiote_clues.py`: a list of tiny programs, each with a name, one measure, a lean for each option (plus, minus or zero) and a strength that falls when little data is behind the measure. Starting table below. | B | leans | Part C: for each clue, how often it was on when you answered each option | **Built** (GU1a) with 16 clues; the rest are in `NOT_BUILT`. Strengths are starting guesses |
| **D Pair** | The same file. A pair exists only if it passes the pair test: on real data it must give a different answer from the two clues added separately. Start with at most 5 of P1 to P7. A small test program compares them on your data. | B | leans | The pair test, after the first real week | Planned (after GU1) |
| **E Combine** | `symbiote_combine.py`: every option starts at your past rate (equal at first); each clue and pair adds or subtracts its lean times its strength; scores turn into chances that add to 100%. **Families:** inside a family only the strongest clue counts in full, the others count half (guess). Thin data pulls the answer toward the base chances. "Something else" can win. Output: a spread. | C, D | spread | Count answers where your real answer was in the top 2 (test C) | **Built** (GU1a), made-up data only |
| **F Setup** | A setup page in `symbiote-brain.html` plus a watcher route. Step 1: you write what you use the PC for (these are the labels). Step 2: for each label you tick apps from a list: the apps Windows reports as installed plus the programs the watcher has actually seen (most used first). Typing only filters the list. A program on a label's list becomes clue `app_label`. Stored in the settings (Part 7). Getting the installed-apps list on your PC is **untested**. | A | labels, app ticks | Tick an app, check the clue fires; edit the setup | Planned (CK1) |
| **G Show** | The mascot bubble (`symbiote_mascot.py`, placeholder text today). Asked by the three checks in R-10. Shows the guess first, then the rest in order, with no percentages; every option looks the same; the first two are swapped now and then; the list always ends with "Something else" and "Skip". The guess line can use your label: "Doing (invoices)". Saves the list shown, its order, whether swapped, and your pick. | E, F | your answer in the time table | Test C1 and C2; count ignored bubbles after day one | Bubble shell built; asking and saving planned (CK1) |
| **H Learn** | `symbiote_learn.py`, counting first: each answer is a mark ("these clues were on, you said X"). A clue's weight for X goes up when it was on and you said X, down when it was on and you said something else. Your answers count more than the rule guesses (by how much is OPEN). Only answers where the prompt was shown properly are used. Later `symbiote_me.py` (the small net) reads the same measures; it switches on at about 75% right and runs **next to** the counting version. If the net does worse on your recent answers, the counting version is the one used. H never changes A or B. **Learning runs once at the end of each day (R-17):** replay the day's answers (predict first, then learn), update the weights, save a receipt, keep the previous weights for a week. | G | weights | Does accuracy rise week by week? Does the net beat counting? | Planned (LN1). Me exists as a prototype |
| **I Receipt** | Every guess writes one line to `receipts.jsonl`: time, file code, program, the measures used (with how many events; **also the measures of clues that did not fire, and for title words the matched phrases, tier, side, silenced reason and list version, R-18**), clues and pairs that fired, which clue won each family, the chances before and after the thin-data pull, the weights version, what was shown, your answer. A small command prints one receipt in plain words and walks the error ladder (bottom up, stop at the first wrong layer). | B to H | `receipts.jsonl` | Pick 20 wrong guesses at random; each must be placeable on the ladder in under 2 minutes | **Built** (GU1a; `explain` prints a receipt). Not yet run on a real time table |

### Stage B: the browser rules (the first thing to build)

The extension writes a line when something changes and every 30 seconds while the browser is in front. It says nothing when the browser is not in front. So:

1. **A line holds until the next line, but for at most 90 seconds.** No line for longer than that means the browser left the front (other program in front, locked, closed). Use the front-window lines to say which.
2. **Per 1-minute slot, count:** seconds on each page kind (`pdf`, `video`, `ai_chat`, `docs`, `mail`, `social`, `code`, `search`, `other`), seconds playing sound, seconds in split view, seconds where the layout was `unknown`, number of page changes, the site with the most seconds, your own tag with the most seconds, and which browser.
3. **Split view:** the seconds go to the focused page's kind. The other pane's kind is stored beside it (`other_pane_kind`). Revisit after looking at real data.
4. **Clean up before counting:** ignore Symbiote's own page (the watcher's address); strip a leading "(52) " from titles; count lines with the same page, title, sound and layout as one stretch.
5. **Layout `unknown` (Chrome older than 155) is not "single".** It adds nothing to split seconds.
6. **Title words (R-16):** per 1-minute slot also count seconds on a page whose title has learning words, seconds with music words, and a flag for a radio-mix address. The word lists live in a file outside the code. Old rows have no value here; "no data" is stored differently from zero.
7. **Test it on your own sample first:** the 20 lines you sent on 5 Dec. The PDF stretch must give PDF seconds, the two `127.0.0.1` lines must give none, and the 7 split lines count as one stretch.

### Stage C: the starting clue table for the four options

All of this is a **guess**. The "Likely" column says where the clue points; strength starts at medium and falls with little data. Your answers change it.

| Clue | Reads | Points toward | Points away | Note |
| --- | --- | --- | --- | --- |
| `app_label` | the program is on one of your setup lists | the label's kind (Doing or Learning) | Resting a little | The strongest day-one clue. A browser is "both" and leans neither way |
| `page_pdf` | seconds on a PDF page | Learning | Resting | With slow scrolling and no typing it is stronger |
| `page_video_sound` | video page with sound | Learning or Resting | none | The tag cannot tell a lecture from music; answers decide |
| `page_ai_chat` | AI chat page | Learning or Doing | Resting | Hard to separate from a PDF; typing in bursts |
| `page_social` / `page_mail` | social or mail page | Resting / Doing | Learning | |
| `page_title_learning` | seconds on a page with learning words in the title (lecture, tutorial, chapter, revision, lesson) | Learning | none | Weak. No match leans zero, never against. Own family or a pair (R-16, OPEN) |
| `page_title_music` | seconds with music words (official music video, lyrics, official audio, mix, playlist) or a radio-mix address | Resting | Learning a little | Weak. Needs the page kind: a video page with music words is the case that matters |
| `browser_tag_mine` | page matches one of your own tags | the label you gave it | | |
| `layout_split` | two pages side by side | adds both pages' clues | | `unknown` says nothing |
| `typing_share` | share of the minute with typing | Doing | Resting | |
| `backspace_heavy` | backspace share of typing | Doing (fixing), a little Stuck | | Does NOT mean stuck alone |
| `scroll_slow` | slow scrolling | Learning | Resting | |
| `scroll_back` | scrolling up again | Learning (re-reading), Stuck | Resting | Low confidence |
| `cursor_still` | cursor still, no typing | Learning, Stuck | Doing | Reading, thinking and video look the same; weak alone |
| `switch_many` | program switches per minute | Stuck, Resting | Learning | Low confidence |
| `sound_on` | a program is playing sound | Resting | none | Says nothing about which program |
| `idle_long` | idle seconds | Resting | everything else | Strong, but see pair P2 |
| `click_burst` | 4 or more clicks on one spot in 1.5 s | Stuck | Doing | Medium |
| `time_of_day` | the hour | learned habit only | | Weak at first |
| `mouse_heavy` | lots of clicking and dragging, little typing | Doing | Resting | **Not built:** the live signals have not been checked for drag or pen use (R-14). Needed for graphic work |

Families (one event seen several ways, so only the strongest counts in full): Typing, Stillness, Scrolling, Switching, Sound, Program (app_label and app lists), **Browser** (`page_pdf`, `page_video_sound`, `page_ai_chat`, `page_social`, `page_mail`, `browser_tag_mine`, `layout_split`), Time. **Title words** (`page_title_*`) are not in Browser: their family is OPEN (R-16). A **Files and folders** group (R-17) is new, with proposed clues `file_edited_recently` (Doing) and `file_opened_not_edited` (Learning).

**Strength and silence (R-17, D-48):** clues are not equal. Each has its own strength, higher for obvious facts, lower when little data is behind it. A group with no data adds zero; it does not vote for equal chances. Your answer is never rejected and never averaged with the guess (stage H).

**Doing and Resting look alike** when scrolling messages. What separates them: the app lists, what came just before (ten minutes of Doing makes the next five more likely Doing), time of day, and the check-in itself when the two are close.

### Stage C2: the focus stream (D-51, R-19, built as FS1)

The four options say what you were doing; this stream says how, in two states: `focused` or `not_focused` (the simple version, chosen 6 Dec). It reads the same time table and writes `focus.jsonl`, one line per 5-minute row, each 1-minute slot holding its state, the rule that decided it, and every measure it looked at (also the ones that did not fire). Command: `python learning/symbiote_focus.py report` (plain words, per option, using `receipts.jsonl`).

| Minute is... | Starting rule (a guess) | Reads |
| --- | --- | --- |
| not focused, kind `away` | 30 s or more of the minute away or locked | front `away_secs`, device `locked_secs` |
| not focused, kind `wandering` | 15 s or more away; or 3 or more program switches; or 20 s or more on a social page; or the top program holds under 60% of the minute | front switches and seconds, browser page kinds |
| not focused, kind `skimming` | 20 or more wheel notches with no typing; or 3 or more page changes | input, browser |
| focused | none of the above | |
| no state | under 30 s of front-window data: counted apart, never counted as not focused | |

The report gives, per option: minutes focused and not focused, the focused share, the longest unbroken focus, and how many times focus broke. The `kind` is saved but not reported, so splitting "not focused" into away, wandering and skimming later needs no new data. **Not built:** reading the guessed option inside the rules (reading a PDF without touching the mouse is focus when learning but not when resting); a per-PDF-page skim measure (needs the page number); asking you "were you focused?" (CK1); learning the thresholds from your answers (LN1).

# 6. Schema

## 6.1 Storage layout

**Global registry** (one per user, in the app-data directory):

```
symbiote/
  registry.db          places, settings, discovery candidates
  places/<place-id>/   central-storage places only (same layout as below)
  logs/                daemon log
```

**Per place** (inside `<place>/_symbiote/` or `places/<place-id>/`):

```
config.json        settings that override the defaults (Part 7)
memory.db          SQLite (WAL): notes, chunks, links, heat, loops, history
events.jsonl       append-only log, the master record
corrections.jsonl  your fixes, tagged with the profile
report.md          the profile's latest report, readable in Obsidian
map.md             what it found here
journal/           daily notes of what it learned
suggestions/       proposals (restructuring, tidy-up), never applied automatically
versions/          snapshots of settings for rollback
```

The log is the master. `memory.db` can be rebuilt by replaying `events.jsonl`.

## 6.2 Registry tables

| Table | Columns | Meaning |
| --- | --- | --- |
| `places` | id, path, storage (`inside` or `central`), db_path, profile, profile_status, status (`active`, `paused`, `offline`), added, last_seen | Every place Symbiote knows |
| `candidates` | path, reason, kind, state (`new`, `skipped`, `accepted`), time | Discovery suggestions |
| `settings` | key, value | Global settings (port, model names, quiet hours) |

## 6.3 Place tables (core)

**meta:** key, value. Keys: `schema_version`, `embedding_model`, `brain_model`, `created`, `place_id`.

**nodes** (every file and folder)

| Column | Type | Meaning |
| --- | --- | --- |
| id | INTEGER PK | Item number |
| kind | TEXT | `file` or `folder` |
| name, ext | TEXT | Display name, lower-case extension |
| path | TEXT unique | Path inside the place |
| parent_id | INTEGER | Containing folder |
| group_kind | TEXT | `document`, `image`, `video`, `audio`, `archive`, `installer`, `code`, `data`, `partial`, `other` |
| content_hash | TEXT | Hash for files that are read or compared |
| size_bytes, file_mtime, file_ctime | INTEGER, REAL | From the file system |
| sensitive | INTEGER | 1 if a sensitive-name rule matched |
| sensitive_reason | TEXT | Which rule (never the content) |
| evidence_class | TEXT | `own_notes`, `collected` or `unknown` (School profile writes it) |
| summary, summary_hash | TEXT | Short summary and the content hash it was written from |
| embedding_model, vector | TEXT, BLOB | Model name and 32-bit float vector |
| created, last_used | REAL | First seen, last open, edit or search |
| edit_count, open_count, search_count | INTEGER | Counts |
| heat, heat_time | REAL | Heat as stored and when (current heat is computed on read) |
| state | TEXT | `active` or `removed` |

**chunks** (parts of a note, so claims can cite lines)

| Column | Meaning |
| --- | --- |
| id, node_id, ord | Chunk number, owning note, order |
| heading_path | The headings above it, as text |
| start_line, end_line | Line range in the file |
| word_count | Size |
| text_hash | Detects change |
| vector, embedding_model | Vector and model name |

**edges:** src, dst, kind (`lives_in`, `links_to`, `similar_to`, `used_with`), weight (0 to 1), created, last_used, state (`active` or `archived`). Primary key (src, dst, kind).

**events:** id, time, type, detail (JSON), batch, source (`watcher`, `user`, `system`, `plugin`).

**queries:** id, time, text, answer, best_similarity, known. **query_hits:** query_id, node_id, rank, activation, fired. **corrections:** id, time, query_id, wrong_node_id, right_node_id, note, profile.

**habits:** key, window, count, updated. Keys look like `open:hour:14`, `nag:done:overdue_task`, `suggest:accepted:cause_chain`.

## 6.4 Place tables (profile support, still core)

| Table | Columns | Purpose |
| --- | --- | --- |
| `profiles` | path, profile, score, reasons (JSON), status (`proposed`, `confirmed`, `rejected`) | Which profile applies to which folder |
| `entities` | id, kind, name, node_id, attrs (JSON), source_node_id, source_line | Typed things a profile finds |
| `facts` | id, entity_id, key, value, source_node_id, source_line, status (`proposed`, `confirmed`, `rejected`) | Claims about the place, proposed then confirmed |
| `evidence` | id, entity_id, node_id, type, strength, time | Why an entity scores what it does |
| `loops` | id, node_id, line, text, kind (`task`, `question`, `promise`, `gap`, `todo`), due, start, priority, created, state (`open`, `done`, `snoozed`, `dismissed`), snoozed_until, dedupe_key, also_in (JSON), confidence | Open loops |
| `nudges` | id, loop_id, time, level (0 to 3), channel, outcome (`done`, `snoozed`, `ignored`, `pending`) | What was sent and what happened |
| `suggestions` | id, kind, target_node_id, text, sources (JSON), time, outcome (`pending`, `accepted`, `rejected`) | Proposals, never actions |
| `progress` | date, metric, value | Daily snapshots for the progress report |

Profile-only tables are created by the profile and named `p_<profile>_...`:

| Table | Columns |
| --- | --- |
| `p_downloads_runs` | id, time, files, bytes, summary (JSON) |
| `p_downloads_findings` | run_id, kind (`duplicate`, `partial`, `installer`, `archive_twin`, `stale`, `big`, `sensitive`), node_ids (JSON), bytes, detail (JSON) |
| `p_school_topics` | id, entity_id, outline_node_id, title, level, weight, parent_id |
| `p_school_assessments` | id, course_entity_id, kind (`past_paper`, `test`, `final`), date, marks_got, marks_total, time_limit_min |

**Indexes:** nodes(path), nodes(state), nodes(group_kind), edges(src), edges(dst), events(time), events(batch), chunks(node_id), loops(state, due), nudges(loop_id), query_hits(query_id).

## 6.4b Reader, ask and learning tables (migration 002)

| Table | Change |
| --- | --- |
| `nodes` | Add `extract_status` (`ok`, `partial`, `no_text`, `too_big`, `protected`, `failed`, `skipped`), `extract_reason`, `page_count`, `extracted_hash` |
| `chunks` | Add `loc_kind` (`line`, `page`, `slide`, `section`, `sheet`), `loc_start`, `loc_end`, `prefix`. Keep `start_line` and `end_line` for text files. The vector becomes float16 with a `dim` column. |
| `meta` | Add `embed_dim` |
| `chunks_fts` (new) | FTS5 over chunk text and heading path |
| `jobs` (new) | id, node_id, stage, priority, state, attempts, error, updated |
| `answer_cache` (new) | key, answer, sources (JSON), time |
| `feedback` (new) | id, query_id, time, rating (`got_it` or `still_lost`), chunk_ids (JSON) |
| `chunk_stats` (new) | chunk_id, cited, got_it, still_lost, last_cited |
| `gaps` (new) | id, query_id, time, terms (JSON), repeats, state (`open`, `covered`, `dismissed`) |
| `insights` (new) | id, kind, subject, evidence (JSON), created, shown, outcome |

Dates found in files go into `facts` (key `date`, status `proposed`) with their source line. Version families are stored as `p_downloads_findings` rows of kind `version_family`. New event types: `extract`, `index`, `rate`. The event log stays the master record.

## 6.5 Rebuild and migration

- Schema version is in `meta`; migrations are numbered scripts that run in order and never drop data.
- Rebuild: delete `memory.db`, replay `events.jsonl`, re-run jobs for summaries and vectors. Vectors store the embedding model; if it changes, all vectors are rebuilt.

# 7. Settings

All are in `config.json` with these defaults. Every one can be changed without editing code.

| Group | Setting | Default | Meaning |
| --- | --- | --- | --- |
| Heat | heat_decay_tau_days | 14 | Heat fades as e^(-days / 14); half-life about 9.7 days |
| | heat_open | 0.6 | Added by an open |
| | heat_search_top3 / heat_search_other | 0.5, 0.3, 0.2 / 0.05 | Added to the top three results of a search, and to the rest |
| | heat_create_factor | 0.5 | A new file adds this share of one edit's heat |
| | batch_cap / batch_exponent / batch_numerator | 1.2 / 0.9 / 2 | Heat of an edit: min(cap, numerator / files^exponent) |
| | score_k | 3 | score = 1 - e^(-heat / 3) |
| | scored_score / hot_score | 0.12 / 0.5 | Lit line (heat 0.38), and working-memory line (heat 2.08) |
| Links | strengthen_rate | 0.1 | Used together |
| | link_decay_tau_days | 30 | Links fade as e^(-days / 30); half-life about 21 days. Folder links do not decay. |
| | written_link_start / folder_link_weight | 0.6 / 0.5 | Starting strength |
| | archive_below / revive_above | 0.12 / 0.2 | A link switches off below the first and back on above the second |
| | wrong_link_factor / right_link_boost | 0.5 / 0.2 | Corrections |
| Retrieval | start_notes | 5 | Seeds from the vector search |
| | unknown_below | 0.35 | Below this, say not enough evidence |
| | spread_hops / spread_fanout | 3 / 4 | How far and wide activation goes |
| | fire_threshold / hot_discount | 0.42 / 0.22 | Signal needed, easier for hot notes |
| | similar_count / similar_min | 3 / 0.6 | `similar_to` links per note |
| | seen_weight / co_change_weight / open_sequence_weight | 0.2 / 0.25 / 0.3 | New `used_with` weights |
| Watcher | debounce_seconds | 2 | Batch quiet period |
| | stable_checks | 2 | Checks before a growing file counts |
| | reconcile_minutes | 10 | Safety scan interval |
| | sync_burst_files | 50 | Files in 5 s that count as a sync |
| | ignore_patterns | list | Hidden, `_symbiote`, `node_modules`, temp |
| Loops | promise_min_confidence | 0.6 | Below this, a promise is not nagged |
| | urgency_weights | see 8.9 | Overdue, priority, profile boost, age |
| Nagging | nag_max_per_day | 5 | List length |
| | nag_escalate_after | 2 | Ignores before the next level |
| | nag_default_hours | 09:00, 14:00, 19:00 | Until it has learned |
| | nag_learn_min_samples | 10 | Actions before hours are learned |
| | quiet_hours | 22:00 to 07:00 | No nudges |
| Downloads | stale_days | 90 | "Untouched" |
| | big_file_mb | 500 | Highlight threshold |
| | partial_old_hours | 24 | A partial file this old is a leftover |
| | sensitive_patterns | list | Name rules (Part 5.9) |
| School | match_min | 0.55 | Chunk to topic closeness |
| | depth_levels_words | 80 | Own-notes words for "deep" |
| | evidence_scores | collected 0.15, own_notes 0.35, recall 0.55, practice 0.80, timed 1.00 | Priors |
| | readiness_decay_per_day | 0.97 | Fading since last evidence |
| Shape | shape_min_words | 120 | Block length that triggers advice |
| Viewer | new_file_red_minutes | 10 | Minimum time a new file stays red |
| | delay_base_ms / delay_cold_ms | 120 / 1100 | Display delay hint: hot notes recall at once, cold ones later (display only) |
| | max_dots_drawn / max_links_drawn / max_bolts | 3000 / 7000 / 600 | Drawing limits; beyond them far dots group into clusters |
| Readers | readable_extensions | adds .pdf, .pptx, .docx, .xlsx | Formats the readers accept |
| | read_downloads | false | Per folder; content reading in Downloads (D-20) |
| | max_read_mb / max_pages | 20 / 120 | Larger files are indexed in part and marked `partial` |
| | max_zip_expand_mb / max_zip_ratio / max_zip_entries | 200 / 100 / 5000 | Zip-bomb limits |
| | extract_timeout_s | 20 | Per file |
| Index | chunk_words / chunk_min_words | 300 / 40 | Chunk size; smaller chunks merge into a neighbour |
| | embed_dim / embed_batch | 256 (set in S0) / 16 | Vector size and texts per call |
| | index_idle_only / battery_min | true / 30 | Run only when idle and above this battery percentage |
| | summary_mode | lazy | `lazy` or `all` |
| Ask | retrieve_k / rrf_k | 6 / 60 | Chunks kept and rank-fusion constant |
| | ctx_tokens / answer_max_tokens / think | 4096 / 250 / false | Prompt window, answer cap, model thinking mode |
| | unknown_below | 0.35 | Recalibrated in S0 for the embedding model |
| Learning | insight_min_events | 20 | Events needed before an insight is shown |
| | repeat_question_days | 7 | Window for repeated questions |
| | dodged_min_asks | 3 | Asks about a topic with no open, to count as dodged |
| | deadline_window_days | 14 | How far ahead a found date matters |
| Profile brain | profile_confirm_min | 0.7 | A type scoring at least this is proposed; below it the folder stays Generic (as in 10.2) |
| | profile_model_enabled / profile_model_timeout_s | true / 60 | Ask the small model to pick the type; give up and use code's score after this wait |
| | profile_model_temperature | 0 | Keeps the one-line answer steady |
| | wording_polish | false | Let the model smooth report wording (PB-8). Off by default to spare the CPU |
| Mascot | mascot_enabled | false | Opt in; the first run offers it |
| | mascot_fps | 5 | Frames per second of the idle animation; 0 turns it off. A starting guess to measure |
| | mascot_poll_seconds | 30 | How often it asks `/api/p/{p}/now` while visible |
| | mascot_always_on_top / mascot_hello_on_start | true / true | Stay above other windows; greet when it starts |
| | mascot_dpi_aware | true | Windows: draw the mascot and its right-click menu sharply instead of stretched. Turn off if the mascot looks wrong on your screen |
| | mascot_nudges_per_day | 5 | Shared with the nag list (8.8), never above it |

# 8. Algorithms

Each entry says what it achieves, what goes in and out, the steps, and how it is tested.

## 8.1 Clock

**Achieves:** one source of "now", so nothing can freeze.
**Steps:** every component calls `clock.now()`, which returns the wall-clock time. Tests replace it with a fake clock they can move forward.
**Test:** set heat 1.0, move the clock forward 365 days, read: below 0.001.

## 8.2 Heat

**Achieves:** a measure of how alive a note is for you right now. Heat rises when you use a note and fades when you do not. These are the numbers the current page already uses.

**Stored:** `heat` and `heat_time`. **Read:** `heat_now = heat × e^(−days since heat_time ÷ 14)` (half-life about 9.7 days).
**Score:** `score = 1 − e^(−heat_now ÷ 3)`. **Lit** above 0.12 (heat above about 0.38). **Working memory** above 0.5 (heat above about 2.08).
**On an event:** first bring heat to now, then add the event's amount, then store with `heat_time = now`.

| Event | Heat added | Notes |
| --- | --- | --- |
| open | 0.6 | From the plugin or the viewer; the real signal |
| edit (save) | w | w is the batch weight below, at most 1.2 |
| create | 0.5 × w | A new item |
| search hit | 0.5, 0.3, 0.2 for the top three results, 0.05 for others | A result appearing is a weak signal |

**Batch weight:** `w = min(1.2, 2 ÷ files^0.9)`, where files is the number of files in the batch. 1 file: 1.2. 5 files: 0.47. 20 files: 0.13. 400 files: 0.01. A bulk sync or a pushed patch therefore does not make everything important.

**What this gives (within a day unless stated):**

| You do | Score | Result |
| --- | --- | --- |
| 1 search, top result | 0.15 | Lit, faint |
| 1 search, second result | 0.10 | Fading, not lit |
| 1 open | 0.18 | Lit |
| 1 edit | 0.33 | Lit |
| 3 opens | 0.45 | Lit |
| 4 opens | 0.55 | Working memory |
| 2 edits | 0.55 | Working memory |
| 4 opens, one a day for 4 days | 0.51 | Still just in working memory |
| An edit inside a 20-file batch | 0.04 | Fading |
| Any of the above, untouched for 1 year | 0.00 | Cold |

**Tests:** each row above; the one-year row with the fake clock; batch weight values.

## 8.3 Links: strengthen, decay, archive, correct

**Achieves:** relationships that follow your use. Notes used together become closely linked; neglected links fade but are never lost.

- **Strengthen:** when two notes are used together, `w = w + 0.1 × (1 − w)`.
- **Decay:** `w_now = w × e^(−days since last use ÷ 30)`. A link unused for about 21 days is at half strength. Folder (`lives_in`) links do not decay.
- **Archive and revive:** below 0.12, state becomes `archived` (shown dim, never deleted). If used again and back above 0.2, it becomes `active`.
- **Starting strengths:** written link 0.6, folder link 0.5.
- **New `used_with`:** changed together 0.25, retrieved together 0.2, opened in sequence 0.3 (from `open` events within a short window).
- **Correct:** wrong link `w × 0.5`; right link `w + 0.2 × (1 − w)`, created if missing.

**Test:** one unit test per formula, with the worked examples from the settings.

## 8.4 Chunking and summaries

**Achieves:** pieces small enough for a 4B model, and line ranges for citing sources.

1. **Chunk** Markdown by headings (a chunk is a heading and its body, up to about 400 words; longer bodies split on paragraph breaks). Non-Markdown text splits on blank lines. PDF, PPTX, DOCX and XLSX are chunked by their own structure (8.14).
2. Each chunk stores its `heading_path`, line range and a hash.
3. **Summarise** (lazily, see 8.14: only hot, cited or clicked notes; the others show a code-made outline) each note from its heading outline plus the first lines of its biggest chunks (not the whole note), so the 4B model gets a bounded prompt. Long notes are summarised per chunk, then the chunk summaries are combined once.
4. Store `summary_hash`. A summary is rewritten only when the content hash changes.
5. Vectors: embed the summary (node level) and each chunk (chunk level).

**Test:** a changed line re-embeds only the chunk it is in; an unchanged file triggers no model call.

## 8.5 Retrieval and spreading activation

**Achieves:** finds notes related to a question even when the question does not mention them.

1. Embed the question. Compare with node vectors (brute force), and with the keyword index (8.15). Take the top 5 `active` notes as seeds with their similarity.
2. If the best similarity is below 0.35, stop: "not enough evidence".
3. **Spread:** each seed starts with activation equal to its similarity. A signal sent to a neighbour is `activation × weight`. A note fires when the signals it received add up to at least `0.42 − 0.22 × score` (hot notes need less). At most 3 hops and the 4 strongest active links per note.
4. Collect fired notes ranked by activation. Take the best chunks of the top few (by chunk similarity) as the context.
5. Every step emits a trace message (`seed`, `spread`, `fire`, `die`, `commit`).

**Test:** the trace order is correct; on the test set, spreading scores at least as well as plain vector search.

## 8.6 The truth guard

**Achieves:** answers that cannot invent figures or sources.

1. **Facts block.** For any answer that includes numbers (counts, dates, percentages), code builds a facts block first (for example, "overdue tasks: 3; Romberg: 52 days; source note and line"). The model receives only the facts block and the context chunks.
2. **Citation check.** The answer must cite chunk or note ids from the context. Any citation not in the context is removed and the answer is flagged.
3. **Number guard.** Every number in the answer text is extracted and must occur in the facts block or the context. If one does not, the answer is regenerated once with the instruction to use only the given figures; if it still fails, the figure is replaced with "[not in the data]" and the answer is flagged.
4. **No-evidence path.** If the profile cannot compute the thing asked (for example a grade with no marks), code returns a "not enough evidence" result that names the missing data, and the model words only that.
5. **Sensitive filter.** Facts and context never include items marked sensitive. For those, only counts appear.

**Test:** a prompt that tempts the model to invent a figure is blocked; a missing-data question returns the missing-data message.

## 8.7 The open-loop finder (plain rules)

**Achieves:** collects everything you left hanging, with no model involved, so it is predictable and testable.

Rules per line of text, with the line number kept:

| Rule | Matches | Becomes |
| --- | --- | --- |
| Checkbox | `- [ ] text` (open) | `task` |
| Done | `- [x] text` | ignored (counted as closed) |
| Task dates | `📅` due, `🛫` start, `⏳` scheduled, `➕` created, `✅` done, `🔼 🔽 ⏫` priority, `🔁` repeat, each followed by `YYYY-MM-DD` | fills due, start, priority |
| Marker | `TODO`, `FIXME`, `XXX`, `???`, `ask <name>`, `to check`, `check ` at line start | `question` or `todo` |
| Promise | phrases such as "I should", "I need to", "I will", "next I will", "must" in your own notes | `promise`, confidence 0.3 to 0.6, not nagged below the setting |
| Gap | a heading with no body and no sub-headings | `gap` (a parent heading with children is not a gap) |

**Duplicates:** loops get `dedupe_key = hash(normalised text + due)`. If the same loop appears in several notes (for example two copies of a course folder), one loop is kept and the others go in `also_in`.
**Refresh:** only changed notes are re-parsed. A loop whose line is gone, or turned `[x]`, becomes `done` with the time it was seen closed.

**Test on your vault:** finds Romberg (52 days overdue), the two PPS items (32 days), and "Third taylor polynomial???" once each, not twice.

## 8.8 Urgency and the nag list

**Achieves:** a short list of what to look at today, in a sensible order, that gets better with your behaviour.

**Urgency (0 to 1), starting weights, tuned later:**

```
urgency = 0.45 × overdue + 0.20 × priority + 0.20 × profile_boost + 0.15 × age
overdue = min(days overdue, 30) ÷ 30        (0 if not yet due; small ramp as the date nears)
priority = 1 for ⏫, 0.6 for 🔼, 0.3 normal, 0.1 for 🔽
profile_boost = supplied by the profile (School: exam closeness × topic weight)
age = min(days since created, 60) ÷ 60
```

**Daily list:** the top `nag_max_per_day` open loops by urgency, skipping snoozed ones and low-confidence promises.

**Escalation:** each time an item is shown and ignored, its level rises: 0 plain note, 1 reminder, 2 firm, 3 "plan it": offers a concrete 20-minute slot instead of repeating. Done or snooze resets it.

**Learning when to nag:** a histogram of `done` actions by hour per loop kind (in `habits`). After `nag_learn_min_samples` actions it schedules that kind at the hours you act most; before that it uses the default hours. Loop kinds with near-zero done rate over 20 nudges are quietened and reported in the weekly progress.

**Delivery:** a desktop notification from the daemon, plus the `today` list in the viewer. The notification method is chosen once the operating system is confirmed.

**Test:** ranking order on a fixed set; escalation levels; quiet hours; the learned hour moves after 10 recorded actions.

## 8.9 Hygiene and structure advice (Generic profile)

**Achieves:** tells you how the place should be arranged, from evidence about the place.

| Check | Method | Proposal |
| --- | --- | --- |
| Duplicate folders | Compare folder pairs by name similarity and the overlap of file hashes | "Num and 05 Numerical methods share 6 of 6 files. Keep the numbered one?" |
| Near-identical files | Same hash, or same normalised name | List with sizes |
| Stuck items | Files in an inbox-like folder older than 14 days | Propose a target from your README rules |
| Naming drift | Mixed patterns (all caps, a date inside a title, "Untitled") | Propose one pattern from the majority |
| Orphans | Notes with no links | List |
| Missing outline | A folder of study notes with no outline note | Ask |

Proposals go to `suggestions/` and the `suggestions` table. A later step turns an approved proposal into an action.

**Behavioural advice** (where you actually look, what you open together) needs `open` events. It stays off until the plugin has provided enough of them (default: 200 opens).

## 8.10 Shape: restructuring long paragraphs

**Achieves:** helps you present a long block of thought in a clearer form, learning the layouts you prefer.

1. **Detect:** a block over `shape_min_words` words, or an indented chain more than 4 levels deep.
2. **Classify the idea** by rules first: a chain of "so", "hence", "causes", "therefore", "leads to" is a cause chain; "vs", "whereas", "compared with" is a comparison; numbered or "first, then" is a procedure; "is defined as" is a definition; numbers and units with a result is a worked example. The 4B model decides only when rules disagree.
3. **Propose a layout** for that type: cause chain as one line per step with arrows; comparison as a small table; procedure as numbered steps; definition as one sentence plus "typical question". The layout set comes from the profile and from layouts you accepted.
4. **Use only your own words.** The proposal rearranges and shortens what you wrote; it adds no new facts. Each line points to the source line.
5. **Output** goes to `suggestions/<note>.md`. The original is untouched. Accepting or rejecting is logged and shifts which layout is offered first for that kind of idea.

**Test:** a fixed paragraph (the induction-motor torque note) produces a chain with every line mapped to a source line and no added facts.

## 8.11 Downloads analysis (names, sizes, dates only)

**Achieves:** a clear picture of a messy folder and a list of safe proposals, without interpreting any file's content.

Inputs are name, extension, size and times. The only time bytes are read is to hash non-sensitive files when looking for exact duplicates; sensitive-named files are never opened. Steps:

| Analyzer | Method |
| --- | --- |
| Kind | Extension to `group_kind` using a settings map |
| Age | Buckets by modified time: under 7 days, under 30, under 90, older. (Last-opened time is not used: it is unreliable on many systems.) |
| Exact duplicates | Group by size; for groups with more than one file, compare a hash of the first 64 KB, then a full hash for the remaining candidates |
| Copy-pattern duplicates | Names like `file (1).pdf`, `file - Copy.pdf`, `file(2).pdf` grouped with `file.pdf` |
| Partial leftovers | `.crdownload`, `.part`, `.tmp`, `.download` older than 24 h |
| Installers | `.exe`, `.msi`, `.pkg`, `.dmg`, `.apk` older than 30 days (a proxy for "probably installed"; an installed-program check is a later refinement) |
| Archive twins | A `.zip` whose name matches a sibling folder; the archive's file list (metadata only) is compared with the folder's names |
| Biggest | Top 20 by size, with the cumulative share of space |
| Sensitive | Name rules flag files that look like IDs, receipts, statements, and so on. They are counted and listed to you, **never opened (size and dates only), not sent to the model, not exported** |
| Space | Reclaimable space is the sum of sizes of the proposed items, computed by code |

**Output:** a `p_downloads_runs` row, findings in `p_downloads_findings`, `report.md`, and `GET /report` for the viewer. Proposals such as "move 38 school-looking files to School" (name match against known place names) are stored as pending; none is executed.

**Test:** a prepared folder with known duplicates, partials, installers and sensitive-named files produces exactly the expected findings; no content is interpreted, and a guard test fails if any sensitive-named file is opened or if any code other than the duplicate hasher reads a file.

## 8.12 School: outline, evidence and coverage

**Achieves:** an honest picture of how much of each course your own notes cover, and where the holes are.

1. **Find the outline note.** Candidates: a title with outline, syllabus, framework, topics, module, or a course code pattern; a note with many headings and few words each. You confirm one per course.
2. **Parse topics.** Headings of level 2 to 3 become topics in `p_school_topics`. Default weights are equal and labelled "equal weights, low confidence". Facts such as "final exam is 60%" or "finals start 9 Nov" are proposed with their source line and need your confirmation.
3. **Classify notes by evidence** (`own_notes` or `collected`), with reasons shown:
   - created in one burst with large size and few later edits points to collected;
   - structured, polished, repeated "Typical questions" or LaTeX-heavy style points to collected;
   - many small edits over several days, informal or fragmentary text, personal asides point to own notes;
   - a front-matter field `source:` or your mark `#mine` overrides everything.
   Classification is a proposal; your override is stored and teaches the weights.
4. **Match to topics.** Each chunk is compared with each topic (heading plus first lines). A chunk joins its top 2 topics when similarity is at least 0.55; an exact heading match counts as a strong match.
5. **Depth per topic:** 0 none; 1 collected material only; 2 own notes under 80 words; 3 own notes of 80 words or more.
6. **Readiness per topic** is the highest evidence score available (`collected` 0.15, `own_notes` 0.35, `recall` 0.55, `practice` 0.80, `timed` 1.00), times `0.97^(days since that evidence)`. Course readiness is the weighted sum.
7. **Gaps:** empty headings, topics at depth 0 or 1, topics fading, listed with the exam countdown.
8. **Grade range (held):** unavailable until topic weights are confirmed and there are at least two `p_school_assessments` with marks. Then readiness at the time of each attempt is compared with the mark, and the range is widened by the observed error plus a margin. Fewer than two, and the answer is the missing-data message.

**Test on your vault:** Numerical methods shows mostly collected material with 4 own-note files; PPS Topic 9 shows 22 of 27 headings as gaps; asking for a grade returns the missing-data message.

## 8.13 Habits, progress and calibration

**Achieves:** it learns you from counts, and shows you the learning, including where it was wrong.

- **Habits:** every open, edit, search, accept, reject, snooze and ignore increments a counter by hour, kind and place.
- **Progress:** each day, snapshot open loops, closed loops, suggestions accepted, reminders acted on, and (School) coverage per course. `GET /progress` compares now with 7 and 30 days ago.
- **Calibration log:** every prediction (urgency order, estimates when unlocked) is stored with its outcome, so errors are visible, and ranges widen or narrow from them.

**Built as a prototype:** the habit facts, the first learning programs and the backtest of the "which file next" model are in `symbiote_algos.py` and `symbiote_me.py` (5.14). They are not yet connected to the watcher and not yet checked against a real week.

## 8.14 Readers and indexing

**Achieves:** turns PDF, PPTX, DOCX and XLSX into searchable chunks with locators, quickly, safely and without repeating work.

1. **Gate.** Skip sensitive names, protected files, macro files, and (in Downloads) any folder not switched on (D-20). Every read is added to the audit list.
2. **Queue.** One job per file and stage. Priority = heat score, plus 0.3 if modified in the last day, plus 0.2 if opened in the last day. The worker runs only when idle (no ask running, no scan running, charging or battery above `battery_min`) at below-normal process priority.
3. **Extract** in a subprocess with a timeout and a memory cap. For zip formats reject an expanded size over `max_zip_expand_mb`, a ratio over `max_zip_ratio`, or more than `max_zip_entries` entries.

| Format | How | Locator |
| --- | --- | --- |
| PDF | `pypdf`, text per page | page |
| PPTX | slide XML text in order, plus speaker notes; the slide title is the heading | slide |
| DOCX | paragraphs; heading styles build the heading path; table rows flattened | section |
| XLSX | shared strings and cached values (no recalculation); per sheet the name, the header row, then rows as "Header: value" | sheet and row range |
| DOC, PPT, XLS | not read; name only | none |

4. **Clean.** Remove lines that repeat on more than half the pages (headers, footers, slide numbers). A PDF with under 20 words per page on average has no text layer: mark `no_text` and skip (no OCR). Over `max_pages`: index the first pages and mark `partial`.
5. **Chunk by structure, then size.** One slide is one chunk (consecutive slides under `chunk_min_words` merge). DOCX splits by heading up to `chunk_words`. PDF splits each page on paragraph breaks, short pages merge. XLSX uses blocks of 20 rows.
6. **Index.** Write chunks and locators, then the FTS5 rows (E2). The file is now searchable.
7. **Embed** each chunk as `search_document: <file> > <section> > <text>`, in batches of `embed_batch`. Questions use `search_query: `. Store vectors as float16 at `embed_dim` (256 only if the S0 test shows recall at 5 drops by 2 points or less against 768).
8. **Never repeat work.** Same file hash: copy chunks and vectors from the twin. Same chunk text hash: keep the vector. Same content hash: keep the summary.
9. **Lazy summary.** Write a model summary only if the file's score is above the lit line, or it is cited for the first time, or you click it. Otherwise show title plus heading outline, made by code.

**Test:** each extractor on a small fixture; a zip bomb is rejected; a sensitive file is never opened (audit list); editing one slide re-embeds one chunk; a duplicate file makes no model call; Downloads is not read until switched on; with Ollama off, files still reach E2.

## 8.15 Hybrid retrieval and the answer path

**Achieves:** finds the right passages fast, and calls the model only when needed.

1. **Route (code).** "Where is" and "find" questions return a ranked file list. Counts, loops and overdue items get a facts block built by code. Grade and marks questions return the missing-data message. The rest are content questions.
2. **Retrieve.** Top 30 by keyword (FTS5 BM25) and top 30 by cosine. Fuse with reciprocal rank fusion, score = sum of 1 / (`rrf_k` + rank). Multiply by (1 + heat score). Keep `retrieve_k` chunks, at most 2 per file. If the question names a file, course or folder, restrict to it. Spreading activation (8.5) then adds related notes.
3. **Evidence gate.** No keyword hit and best cosine under `unknown_below`: answer "not enough evidence", list the nearest files, record a gap (8.16). No model call.
4. **Sources first.** Send the chunks to the viewer at once (trace `seed`, `fire`), so file and slide or page appear while the answer is written.
5. **Prompt.** A fixed instruction block first (identical every time, so the model reuses it), then the chunks (about 1,200 words), then the question. Context `ctx_tokens`, thinking off, answer capped at `answer_max_tokens`, low temperature. Stream the tokens.
6. **Truth guard** (8.6, unchanged). The regenerate-once rule applies only when the answer contains numbers.
7. **Cache.** Key = normalised question + chunk hashes + model name.
8. **Log** the query and hits, add search heat to the top three (8.2), and show the rating prompt (8.16).

**Test:** rank fusion order; the no-evidence path makes no model call; a made-up number is blocked; with Ollama off, ask returns passages; a changed chunk invalidates the cache.

## 8.16 Learning signals: what is collected and what it is for

**Achieves:** every piece of data gathered here feeds a visible result. If a signal feeds nothing, it is not collected.

| Data | Comes from | Feeds | Shown as |
| --- | --- | --- | --- |
| Citations per chunk | Answers (LRN-2) | Hard parts | "Slides most cited in Chemistry" |
| Not-enough-evidence questions | The evidence gate (LRN-3) | Missing material | "You asked about X four times; no file covers it" |
| Topics asked vs. files opened | Queries and opens (LRN-5) | Dodged topics | "Asked about equilibrium 5 times, never opened the file that covers it" |
| Repeated questions | Queries (LRN-4) | Confusion | "Asked this twice this week; it did not land" |
| Got it / still lost | Rating (LRN-1) | Real outcome | Per-chunk and per-topic "still lost" rate |
| Corrections | You (ASK-4, D-16) | Wrong paths, later training | Already logged by profile |
| Dates in files | Rules (LRN-6) | Deadline risk | "Assignment due in 5 days; no activity in this folder for 9 days" |
| Version families | Names and hashes (LRN-7) | Tidy-up proposals | "6 copies of the same report; newest is X" |
| Heat by hour and day per folder | Watcher (LRN-8) | Peak windows | "Your Math folder is hottest 07:00 to 09:00" |

**Rules.**
1. An insight needs at least `insight_min_events` events behind it. Before that it says "not enough history yet" (LRN-9, D-27).
2. Every insight shows its evidence and links to the files and slides it came from.
3. Insights join the nag list through urgency (8.8); a dodged topic close to a deadline ranks high. Accepting, dismissing or snoozing an insight is counted (8.13).
4. Only derived numbers and short chunks are stored (LRN-10).

**Limit.** Citations and ratings measure what you asked and what helped, not whether you learned. Page-level reading behaviour (scroll reversals, time per page) needs a reader inside the viewer. That reader is planned after S2c and is not part of this version.

**Test:** an insight with too few events is withheld; each table row produces its output on a fixture; a rating changes the chunk's "still lost" rate; dismissing an insight lowers its kind's weight.

## 8.17 The profile brain: fingerprint, registry, narrow model job, report sentences

**Purpose:** give every folder one profile type and a fixed list of checks, and write reports that cannot carry an invented number.

**1. The fingerprint (code, no model).** Built from the metadata scan the watcher already does (names, sizes, dates). Only counts, flags and buckets are kept:

| Field | Meaning |
| --- | --- |
| kinds | Count of files by kind: documents, slides, sheets, code, images, video, archives, installers, other |
| has_git | A `.git` folder is present |
| course_share | Share of names that match course-style patterns (a module code, words such as exam, lesson, topic, syllabus). Only the share is kept, not the names |
| age_buckets | Files by last change: within 7 days, 30 days, 90 days, older |
| size_buckets | Total size, and the share held by the largest 20 files |
| shape | Depth of the tree, and flat or nested |
| is_downloads | The folder is the system Downloads location |

**2. Scoring (code).** Each profile type gets a rule score from the fingerprint (the signals in 10.2 and 10.7). The model's pick is added as in 10.7. The best score at or above `profile_confirm_min` is proposed; you confirm once (PB-3).

**3. The registry (fixed, in code).** Each profile's `profile.json` lists check IDs from this table. The model never touches it (D-29).

| Profile | Checks that run |
| --- | --- |
| Generic | Open loops (8.7), nagging (8.8), hygiene (8.9), shape (8.10), habits (8.13) |
| School | Study coach: cramming, spacing, avoidance. Open loops (8.7). With readers on, coverage and gaps (8.12) |
| Projects | Activity streaks, stale work, TODOs (open loops from `TODO` and `FIXME`) |
| Work | Not decided yet. Generic checks until you choose (Part 13) |
| Downloads | Cleanup, duplicates, stale installers (8.11) |
| Images | Duplicates, space used, old large files |
| Video | Duplicates, space used, old large files |

Images and Video use names, sizes and dates, and hash only to find exact duplicates, as Downloads does (10.4). They never open a picture or a video.

**First-draft meanings of the study coach checks** (thresholds are settings; each is held back until LRN-9's minimum history is met; they build on the habit facts of the Emergent Pipeline, step A2):

| Check | What it looks for |
| --- | --- |
| Cramming | Most of a folder's activity packed into a few days before a date found in it, or into one long burst |
| Spacing | Gaps between sessions on the same files or topic: even gaps, or one long gap and then a rush |
| Avoidance | Files or topics that were asked about or have open loops but are never opened (builds on LRN-5) |

**4. The narrow model job.** The model is called only to pick a type, and only when the code's top two scores are close or the top is below `profile_confirm_min`.

- Input: the candidate type names and the fingerprint as plain `field: value` lines. No file contents, no file or folder names, no sensitive names.
- Settings: thinking off, temperature `profile_model_temperature`, answer cap of about 40 tokens, wait limit `profile_model_timeout_s`.
- Required answer, one line: `profile: <type> | confidence: <0 to 1> | reason: <one line>`
- Code parses it strictly. The type must be in the candidate list, the confidence a number from 0 to 1, the reason one line of at most 120 characters. Anything else is discarded and code's top score is used.
- The answer is stored with the fingerprint, and your confirmation or correction is stored beside it (D-16).

**5. Report sentences.** Each check has a template. Code fills in the numbers and the names, and the sentence is complete before any model sees it. Example: "Anatomy: 6 sessions in 14 days; 4 of them in the last 3 days."

- If `wording_polish` is on, the model may smooth the sentence. Check (the truth guard of 8.6, applied to the text): every number and every name in the smoothed sentence must already be in the template sentence, no new number or name may appear, and its length must stay close to the template's. If it fails, the template is shown. The check is code, so it needs no model.
- With no model running, or the setting off, the templates are the report (PB-9).

**6. Cost.** No document is opened and no vector is computed. The fingerprint comes from the existing metadata scan. The model is called rarely, for one short line. Everything runs idle only, at low priority, in short bursts (PB-11).

**Test:** the same folder gives the same fingerprint and the same report text every time; an answer in the wrong shape is rejected and code's choice is used; a smoothed sentence with an added number is rejected; with the model switched off, detection and reports still work; no field in the fingerprint contains a file or folder name.

# 9. How the algorithms work together

**When a file changes (the watching loop):**

```
file event
  -> watcher batches it (5.4: debounce, stable checks)
  -> log event written first
  -> node updated (hash, size, times, sensitive flag)
  -> heat added with batch factor (8.2)
  -> profile decides what may be read
       allowed: extract (8.14) -> chunk (8.4) -> keyword index -> loops refreshed (8.7)
                -> vectors (queued) -> summary (lazy, 8.14)
       not allowed (sensitive): metadata only
  -> links updated (8.3: changed together, similar_to refresh)
  -> trace message to the viewer stream
```

**When you ask a question:**

```
question -> route and hybrid retrieval (8.15) -> spreading (8.5) -> facts block by code (8.6)
        -> model words the answer from facts + context
        -> truth guard checks citations and numbers (8.6)
        -> answer with sources
        -> heat (search/open), links strengthened (8.3), habits counted (8.13)
        -> citations counted, rating asked, gaps recorded (8.16)
```

**Each day:**

```
decay sweep (8.3) -> loops refreshed -> urgency (8.8) -> nag list
   -> hygiene and profile reports (8.9, 8.11, 8.12) -> progress snapshot (8.13) -> journal note
```

**Why they fit:** heat says what is alive, loops and urgency say what needs attention, profile analyses say what the place lacks, and the truth guard makes sure anything said about those is backed by code. Habits close the circle: what you do with each suggestion changes the next one.

---

# 10. Profiles

## 10.1 What a profile is

A profile is a folder of code and settings inside Symbiote that gives meaning to one kind of place. The core calls it only through these entry points:

| Entry point | Job |
| --- | --- |
| `detect(folder)` | Score 0 to 1 how well this folder fits, with reasons |
| `readers()` | Which readers may run |
| `extract(node)` | Entities and facts, each with a source line |
| `analyze()` | The profile's algorithms; writes a report |
| `advise()` | Suggestions, each with sources; "not enough evidence" when data is missing |
| `loops()` | Extra open-loop rules and the urgency boost |
| `shapes()` | Layouts for Shape |

A profile owns tables named `p_<profile>_...` and cannot alter core tables. It lists `shareable` fields (what the model may see). Everything else stays out of prompts.

## 10.2 Detection

For each top-level folder (and each project-looking subfolder), every installed profile returns a score. The Generic profile is the fallback.

```
score = 0.5 × rule_signals + 0.3 × meaning + 0.2 × your_history
meaning = closeness between the folder's summary centroid and the profile's description vector
your_history = how you answered for similar folders before (accept / reject)
```

A score of 0.7 or more is proposed ("This looks like school work. Use the School profile?"). Lower scores stay Generic. Your answer is stored in `profiles` and moves `your_history` for similar folders.

| Profile | Strong signals |
| --- | --- |
| Downloads | The folder is the system Downloads location; mixed file kinds; many installers, archives and partial files; flat structure; many different dates |
| School | Mostly Markdown; words such as exam, lesson, topic, outline, syllabus, module, tutorial; a module code pattern (for example three letters, three letters, three digits); many headings per note |
| Generic | Anything else; also the base layer under every other profile |

(Projects, Work, Images and Video are detected from a fingerprint, see 10.7. Music and the rest are parked, see 10.6. A repository today gets Generic: open loops from `TODO` and `FIXME`, hygiene, and heat.)

## 10.3 Generic profile (open loops, nagging, hygiene, shape)

**Scope:** works on any place, and runs underneath every other profile.

**What it achieves:**

| Feature | What you get |
| --- | --- |
| Open loops (8.7) | One list of everything you left hanging, from any note, with source lines |
| Nagging (8.8) | At most 5 items a day, ranked, escalating, learning your hours |
| Hygiene (8.9) | Duplicate folders, strays, naming drift, orphans, as proposals |
| Shape (8.10) | A clearer layout for a long paragraph, as a suggestion file |
| Habits and progress (8.13) | Counts of what you do and a report of what changed |

**Readers allowed:** Markdown and plain text only, in confirmed places. Files marked sensitive are never read.
**First visible result:** `symbiote today` and the viewer's loops panel on your vault, showing the 3 overdue items and the "Ask sir" question once each.

## 10.4 Downloads profile (second folder, v0)

**Scope (v0):** names, sizes and dates. It never interprets content unless you switch reading on for that folder (D-20, 8.14). It hashes the raw bytes of non-sensitive files only to find exact duplicates, and never opens a sensitive-named file.

**What it achieves:** shows what is in a messy folder and what is safe to tidy, with the space you would regain, computed by code.

**The report you see:**

| Section | Content |
| --- | --- |
| Overview | Files, total size, by kind, by age bucket |
| Duplicates | Groups, copies, wasted space |
| Leftovers | Partial and temp files older than 24 hours |
| Installers | Older than 30 days, size |
| Archive twins | A zip beside its extracted folder |
| Biggest | Top 20 and their share of the space |
| Stale | Untouched for 90 days |
| Sensitive (not read) | A count and your own list of names that look like IDs, receipts, statements |
| Proposals | Each tidy-up as a pending suggestion with the space gained |

**Readers allowed:** none by default. With the per-folder switch on: PDF, PPTX, DOCX and XLSX under the size cap. **Model sees:** counts and group names only, never sensitive file names; with reading on, also the chunks of files you allowed.
**Actions:** none in v1. The "hands" step (S8) will add approved moves.

**Later refinements (not v0):** compare installers with the list of installed programs; route files to other places by name; read non-sensitive documents for better routing.

## 10.5 School profile

**Scope:** Markdown, PDF, PPTX, DOCX and XLSX study material (8.14). Scanned past papers need OCR and are not read.

**What it achieves:** the honest map between your course outline and what you have actually written, plus the gaps and the exam countdown. It also feeds urgency (a topic that is weak and heavily weighted close to an exam rises in the nag list).

| Output | Content |
| --- | --- |
| Course coverage | Per course: topics, depth 0 to 3, evidence class, empty headings |
| Evidence report | Which notes were classed as collected or your own, with reasons and a button to override |
| Gaps list | Empty headings, topics at depth 0 or 1, topics fading |
| Facts to confirm | Exam date, exam weight, topic weights, each with its source line |
| Countdown | Days to each confirmed exam |
| Grade range | Locked, with the message naming what is missing (weights and two timed attempts with marks) |

**Readers allowed:** Markdown, text, PDF, PPTX, DOCX and XLSX. **Model sees:** the topic names, coverage numbers computed by code, and your note chunks (only non-sensitive).
**First visible result:** Numerical methods mostly collected material; PPS Topic 9 with 22 of 27 headings empty.

## 10.6 Parked profiles

Projects, Work, Images and Video moved out of this list when they became named profile types (D-28, 10.7). Photos is narrowed to Images and Movies and TV to Video, both from names, sizes and dates only. The rest are kept in the catalogue and not built until the first three work: Code, Music, Notes and journal, Finance, Books and papers, Projects, Recordings, Design assets, Data files, Identity and admin documents, Backups. Each needs a reader or a profile of its own; the shared algorithm toolkit (name parser, duplicate finder, version chains, time clustering, gap finder, staleness, interval detector, extractor, similarity grouping, taste profile, anomaly check, router) is in the earlier catalogue and stays valid.

## 10.7 Profile types by fingerprint (Projects, Work, Images, Video, and the rest)

**Scope:** how a folder gets its type, and what each new type is for. Algorithms are registered in 8.17 and built one profile at a time after Generic, Downloads and School.

**Signals from the fingerprint** (a first draft, to be tuned from your own folders):

| Type | Strong signals |
| --- | --- |
| School | As in 10.2, plus a high `course_share` |
| Projects | `has_git` is true; code files; nested; recent changes |
| Work | Documents, slides and sheets with recent changes; no course-style names; not Downloads |
| Downloads | As in 10.2 |
| Images | Mostly image files, by count and by size |
| Video | Mostly video files, by count and by size |
| Generic | Anything else |

**How the type is chosen**

```
score = 0.5 × fingerprint_rules + 0.3 × model_pick + 0.2 × your_history
model_pick = the model's confidence if it picked this type, else 0 (0 for every type when no model ran)
your_history = how you answered for similar folders before (accept / reject)
```

This replaces the `meaning` term of 10.2 for every type, because the profile path no longer builds summaries (D-32). With no model, the model term is zero and the code's rules and your history decide. The weights are starting guesses. A score of `profile_confirm_min` or more is proposed, and your answer is stored (PB-3, D-16).

**What each new type is for**

| Type | What you get | Reads |
| --- | --- | --- |
| Projects | Streaks of days with activity, work gone stale, and the TODOs found in it | Names, sizes, dates; `TODO` and `FIXME` lines only where Generic already reads them (10.3) |
| Work | Generic checks until you choose its list | As Generic |
| Images | Duplicates, space used, old large files | Names, sizes, dates, hashes |
| Video | Duplicates, space used, old large files | Names, sizes, dates, hashes |

---

# 11. Technology

| Area | Choice | Why |
| --- | --- | --- |
| Language | Python 3.11 | Already the plan; runs on your Dell |
| Store | SQLite (`sqlite3`, WAL mode) | Built in, one file per place, readable from other languages |
| Vectors | NumPy brute force | Thousands of vectors need no special store |
| File events | `watchdog` | Native operating-system notifications |
| API | FastAPI with Uvicorn; server-sent events for the stream | Simple, async, one process |
| CLI | Typer | Matches the plan |
| Config and validation | Pydantic | Settings with defaults and checks |
| Model calls | HTTP to Ollama (`httpx`) | Local, replaceable |
| Brain | Qwen3 4B (default); 8B tested later | Fits 16 GB; code does the numbers |
| Embedder | `nomic-embed-text` | Already chosen |
| Keyword index | SQLite FTS5 | Built in, instant, needs no model (D-21) |
| Extractors | Standard library for PPTX, DOCX and XLSX (zip and XML); vendored `pypdf` for PDF | Few dependencies (D-24) |
| Tests | pytest with a fake clock | Every formula in Part 8 |
| Viewer | Static HTML and JavaScript served by the API; keeps whichever 3D library the current page uses | Thin client, data from the API only |
| Obsidian plugin | TypeScript, Obsidian plugin API | Sends "opened" events |
| Notifications | Chosen at the step that builds nagging, once the operating system is confirmed | Depends on Windows |
| Autostart | A Windows startup entry or scheduled task (if Windows) | So the watcher runs without you starting it |

**Built-code note (D-24):** the program as built uses only the standard library (`http.server`, `ctypes`). Where this table lists FastAPI, watchdog or pydantic, the built code and D-19 and D-24 win. Allowed additions: a vendored `pypdf` and an optional `numpy` (a pure-Python fallback is used without it).

Exact package versions are pinned during S0 and S1 after checking what installs cleanly on your machine; I have not pinned them here because I cannot verify current versions from this document.

## Repository layout

```
symbiote/
  pyproject.toml
  src/symbiote/
    core/        clock.py config.py db.py migrations/ events.py heat.py links.py
                 chunker.py retrieve.py truth.py loops.py nag.py habits.py progress.py
    places/      registry.py resolve.py discover.py storage.py
    watch/       watcher.py batcher.py stability.py reconcile.py
    readers/     markdown.py text.py pdf.py pptx.py docx.py xlsx.py worker.py
    index/       queue.py fts.py embed.py rate.py insights.py
    brain/       ollama.py prompts.py
    profiles/    base.py detect.py
                 generic/   profile.json shapes.json ...
                 downloads/ profile.json analyze.py schema.sql ...
                 school/    profile.json analyze.py schema.sql ...
    api/         app.py routes/ stream.py browse.py auth.py
    cli.py
  viewer/        index.html app.js style.css   (no data inside)
  obsidian-plugin/
  tests/         unit/ fixtures/ (small copies of your folders' shapes)
  docs/          SPEC.md (written at S7)
```

**As built, 6 December 2026:** the repository is small and flat, not the layout above. The program that runs sits at the top level: `symbiote_watch.py` (watcher, API and page server), `symbiote_browser.py` (browser receiver), `symbiote_mascot.py`, `symbiote-brain.html`, the launchers (`symbiote`, `symbiote.bat`, `install.bat`, `install.sh`) and the extension folder `symbiote-browser/`. Beside them: `learning/` (`symbiote_algos.py`, `symbiote_me.py`, `perf_check.py`; the planned measure, clue, combine and learn files of 5.16 go here too), `tools/` (the test programs for Windows data and the model: `window_probe.py`, `windows_tests.py`, `live_signals_test.py`, `s0_measure.py`), `tests/`, `docs/`, `results/`, `patches/`, `assets/`, `vendor/` and `legacy/`. The layout above is the target. The split into `src/symbiote/` happens when the code is reorganised; no step for that is scheduled.

---

# 12. Build plan

## 12.1 Order

This follows the advice you pasted, with **one change**: the watcher, API and viewer come before summaries and the graph, because that is what you asked to see now, and none of it needs a model. Everything that needs the model (S2, S3) waits behind it.

**State of the data and guess steps, 6 December 2026:** DC1 done. DC2 (front window) done and ran on your PC; DC2c (input listener) and DC2f (device reader) built, not run on your PC. DC2b (measure) built and ran on your real front and browser data; DC2d and DC2e (input and file events in measure) built, not run on real files. DC3 built as a standalone command (`symbiote_timetable.py`), says "not enough yet" under 30 active minutes; **Algos does not call it and nothing reads Algos output (5.14), tracked as DC3b.** DC4 and DC5 not started. GU1: GU1a built (saved only, nothing asked); the three Algos-based file clues are not built. CK1 and LN1 not started. Phase 0 housekeeping 0.1, 0.3, 0.5 done; 0.4 waits for your word.

| # | Step | What it builds | You will see | Depends on |
| --- | --- | --- | --- | --- |
| 1 | **S0** Install and measure | Ollama, Qwen3 4B, `nomic-embed-text`; time one prompt and one embedding; the four reader measurements in 12.4 | Real speed and memory numbers; 8B tried once | none (parallel with 2 to 5) |
| 2 | **S1** Foundations | Repo, clock, config, schema and migrations, registry, place resolution, discovery, metadata scanner, Markdown reader, `symbiote` with no arguments | `symbiote` finds places, asks once, scans, shows counts | none |
| 3 | **W1** Watcher, API, viewer shell | Event-driven watcher, event log, simple heat (create, edit, open), API, event stream, data-driven viewer | Change a file and see it in the viewer within seconds; switch places; add a folder without typing a path | 2 |
| 4 | **P0** Profile framework | Loader, detection, confirm flow, Generic profile | Each place gets a proposed profile and asks you once | 3 |
| 4a | **MC1** Mascot shell | `symbiote_mascot.py`: floating window, drag, remembered position, idle animation, click opens the brain page, speech bubble with placeholder report text (5.13) | A character floats over your screen, a click opens the brain, and the bubble shows placeholder text | 3 |
| 4b | **PB1** Profile brain | Fingerprint, the seven profile types, the fixed registry, the narrow model pick with its fixed answer format, report templates, the check and the fallback (8.17, 10.7) | `symbiote profiles` lists each folder with a proposed type, confidence and one-line reason; you confirm once; the same folder gives the same report sentences every time | 4 |
| 4c | **MC2** Mascot connected | `GET /api/p/{p}/now`, real report sentences in the bubble, greetings and nudges from templates | The bubble shows the real report for the folder you are in, and it greets you by name with minutes from real activity | 4a, 4b |
| 4d | **DC1** Collect all the data | One test script on your PC that reads the signals in 5.15 (groups 1 to 8, 12) and prints counts and timings for two minutes, saving nothing unless asked. You run it, send what it printed, and it is fixed until each signal works or is marked not possible. Includes testing which page you are on with your PDF program | A list showing, for every signal in 5.15, one of: works, rough, not possible | 3 |
| 4e | **DC2** Connect the data to the watcher | Add the working signals to the activity record (the window reading, as `front` lines, is the first); an off switch per group in settings | The record holds the new data lines alongside the file lines | 4d |
| 4e2 | **DC2b** Measure: per-minute facts from the live data and the browser | Build `symbiote_measure.py` (5.16, stage B). It turns the activity record and `browser_tabs.jsonl` into per-minute numbers and 5-minute rows with browser columns: seconds on each page kind (PDF, video, AI chat, ...), seconds playing, seconds in split view, page changes, top site, your own tag. It ignores Symbiote's own page and treats repeats as one stretch. **Start with your 5 Dec sample (20 lines) as the first test.** | The time table has rows; the PDF stretch shows PDF seconds, the two `127.0.0.1` lines show none | 4e |
| 4f | **DC3** Feed Algos | Add the new columns to the table in Algos and run it on your real record. Includes the first real run of the habit facts (the old LP1) | A weekly facts list built from all the data, checked by hand against a real week | 4e |
| 4g | **DC4** Feed Me | Add the new columns to Me's fingerprint and run it on your real record | Habit groups, unusual days and routines that use the new data | 4f |
| 4h | **DC5** Meaningful results | Read what Algos and Me produce for your real week and list what is wrong or useless; fix the data or columns first. | A short list of results you trust, and a list of what to fix | 4g |
| 4i | **GU1** First guess: clues, combine, receipts | `symbiote_clues.py`, `symbiote_combine.py` and the receipt file (5.16 stages C to E, I). Four options. Nothing is asked yet; the guess and its receipt are only saved. | A spread of chances for each 5-minute row, and a receipt that lets you trace a wrong guess in under 2 minutes | 4h, 4e2 |
| 4j | **CK1** Setup labels and the check-in prompt | The setup page (labels, app ticks from a list) and the mascot bubble that asks (R-10), shows the order only, swaps the top two now and then and saves your answer (5.16 stages F, G) | You answer in one tap; the answer is saved with the list shown | 4i |
| 4k | **LN1** Counting learner | `symbiote_learn.py` (5.16 stage H). Your answers change the clue weights. The net (Me) joins at about 75% right. | Accuracy per week is printed; the counting version beats the plain rule guess | 4j |
| 5 | **D0** Downloads v0 | The analyzers in 8.11, report, API route | Open Downloads and see the report | 4 |
| 6 | **L1** Open loops | Rules in 8.7, `symbiote today`, loops panel | Your 3 overdue tasks and the question, each once | 4 |
| 7 | **PL** Obsidian plugin | Sends `open` events | Opening a note raises its heat | 3 |
| 8a | **S2a** Readers and keyword search | Extractors, safety checks, queue, FTS5, `ask` over chunks (8.14) | Ask "pressure equilibrium" and get slide 7 of a lecture file, with no model; the feed shows "indexed 412 of 900" | 1 and S0 |
| 8b | **S2b** Embeddings and hybrid | Chunk prefixes, batching, vectors, rank fusion, evidence gate (8.15) | Related passages found with no shared words; "not enough evidence" when nothing is close | 8a |
| 8c | **S2c** Answer and learning signals | Prompt, streaming, truth guard, cache, sources first, rating, citation counts, gaps (8.15, 8.16) | A cited answer streams in while the brain lights its sources; a "got it / still lost" tap | 8b |
| 9 | **S3** Graph and spreading | `similar_to` links, activation, trace | Related notes surface; trace order correct | 8c |
| 10 | **S5** Update rules | Full heat, link strengthen, decay, archive, corrections, habits, tests | Heat and links follow use over days | 3, 9 |
| 11 | **N1** Nagging | Urgency, daily list, escalation, snooze, notification, learned hours | A real notification at a sensible time | 6, 10 |
| 12 | **SC** School profile | Outline, evidence, coverage, gaps, countdown | Honest coverage per course | 8c, 6 |
| 13 | **H1** Hygiene and Shape | 8.9 and 8.10 | Duplicate-folder report; a suggested layout for a long paragraph | 6, 8c |
| 14 | **S7** Freeze formats | `docs/SPEC.md` | Another program can read the data | all above |
| 15 | **S8** Hands with approval | Approved moves and renames | Any action waits for you | 14 |
| later | Training | Corrections are already logged per profile; fine-tune on a free cloud GPU, approved folders only | | weeks of data |
| held | Grade range | Unlocks with weights and two timed attempts | | past papers |

## 12.2 First steps in detail

### S1 Foundations (the first thing to build)

| Task | Done when |
| --- | --- |
| 1. Create the repo layout and `pyproject.toml`; `symbiote --help` runs | The command exists |
| 2. `clock.py` and a fake clock for tests | A test moves time forward a year |
| 3. `config.py` with the defaults in Part 7 and per-place overrides | Defaults load; override test passes |
| 4. `db.py` and migration 001 with the core tables of Part 6 | A new `memory.db` has every table and index |
| 5. `registry.py` with `places`, `candidates`, `settings` | A place can be added, paused, removed |
| 6. `resolve.py`: explicit path, drop-in, current folder, saved places | One test per rule, in that order |
| 7. `discover.py`: standard folders, `.obsidian`, `.git`, depth limit, exclusions | Finds your vault and Downloads; never offers AppData or Windows |
| 8. Metadata scanner: name, ext, size, times, `group_kind`, sensitive flag; resumable | 5,000 files in under a minute; note count equals file count |
| 9. Markdown reader (headings, links, tags, front matter) | Written-link count matches your vault (692) |
| 10. `symbiote` with no arguments: start, discover, ask to confirm, scan, print counts | Runs with no folder path |

### W1 Watcher, API, viewer shell

| Task | Done when |
| --- | --- |
| 1. `watcher.py`: one `watchdog` observer per active place from the registry | Starts with no path argument |
| 2. `batcher.py`: 2-second quiet period closes a batch; the batch factor is attached | 20 files saved together make one batch |
| 3. `stability.py`: ignore partial names and growing files | A simulated download is recorded once, when complete |
| 4. Rename detection (move event plus hash match) | A renamed note keeps its id and history |
| 5. Event log first, then memory; startup replay and reconcile scan | Kill the process mid-batch, restart, nothing lost |
| 6. `heat.py` with 8.2 (create, edit, open, search) | Test table from 8.2 passes; one-year test passes |
| 7. API: health, config, places, discover, browse, graph, stream, token and localhost binding | Another machine cannot connect; a request without the token is refused |
| 8. Viewer shell: place switcher, Add folder (browser panel), live updates from the stream, honest states | The page has no paths, data or thresholds in its source |
| 9. Change colours by editing a setting | Edit `hot_score`, reload, the picture changes with no page edit |
| 10. Look and feel from the companion file, Part 2: glass agent windows, red new files, zoom and focus, clusters, offline three.js | The UI checklist in that file passes |

### D0 Downloads v0

| Task | Done when |
| --- | --- |
| 1. Fixture folder with known duplicates, partials, installers, archive twins, sensitive-named files | Fixture committed |
| 2. Analyzers one by one (8.11) | Each has a test that matches the fixture exactly |
| 3. A guard test that fails if a sensitive-named file is opened, or if code other than the duplicate hasher reads a file | Passes |
| 4. Report, API route, viewer panel, `report.md` | Open Downloads in the viewer and read the report |
| 5. Proposals stored as pending | None executed; reclaimable space matches the sum of listed items |

## 12.3 Definition of done for every step

1. The test named in the table passes.
2. The thing in "You will see" works on your laptop with your own folders.
3. Settings, not code, hold every number.
4. The step is written into the progress log with what changed.

## 12.4 Reader, search and learning steps in detail

**S0 additions (measure before tuning anything):** (a) the 4B model's prompt-reading and writing speed in tokens per second; (b) embedding chunks per second at 768 and 256 dimensions, and recall at 5 at each; (c) `pypdf` pages per second; (d) the cosine score range on 30 real questions, to set `unknown_below`.

**Targets (to be checked against the S0 numbers):** sources visible in under 1 s; first answer token under 10 s; full answer under 30 s (N-3); keyword search over 20,000 chunks under 50 ms; first index of about 100 student files in under 15 minutes in the background, resumable. If 30 s cannot be met, cut the context to 4 chunks first, then shorten the answer cap. Do not switch to 8B for speed.

| Step | Tasks | Done when |
| --- | --- | --- |
| S2a | Migration 002; extractors for the four formats; subprocess and zip checks; `jobs` queue with idle and priority rules; FTS5; `ask` returns passages with locators; Downloads switch | Searching a phrase from a slide finds that slide with no model running; a zip bomb and a sensitive file are refused |
| S2b | Chunk prefixes; batched embedding; float16 vectors; rank fusion; evidence gate; reuse by hash | Editing one slide re-embeds one chunk; a duplicate file adds no model call; an unrelated question returns "not enough evidence" |
| S2c | Prompt and streaming; truth guard; cache; sources first; rating; citation counts; gaps; insights with minimum history | A cited answer streams after the sources appear; rating an answer changes the chunk's "still lost" rate; an insight with too little history is withheld |

## 12.5 Mascot and profile brain steps in detail

The order MC1, then PB1, then MC2 follows your last message (see the mascot first, with placeholders). It is proposed, not yet confirmed.

| Step | Tasks | Done when |
| --- | --- | --- |
| MC1 | `symbiote_mascot.py` with `tkinter` only; borderless, transparent, always on top, draggable; position saved; a few frames or a slow bob at `mascot_fps`; click calls `webbrowser.open` on the daemon's URL; a speech-bubble window with placeholder text | It floats over other windows on the Dell; a click opens `symbiote-brain.html`; closing it leaves the daemon running; CPU is measured while idle and written into the log. Behaviour over fullscreen video is tested and written down |
| PB1 | Fingerprint builder from the metadata scan; the seven profile types; `profiles/registry` with check IDs; the model call with the fixed answer format and the strict parser; templates for each registered check that already exists; the wording check and fallback; `symbiote profiles` | Same folder, same fingerprint and same sentences; a bad model answer is thrown away; a smoothed sentence with an added number is rejected; works with the model off; no fingerprint field holds a name |
| MC2 | `GET /api/p/{p}/now`; the bubble reads `report` and `now`; greeting and nudge templates by profile; nudges share the nag limit | The bubble shows the real report; the greeting uses real minutes; no file was opened to produce either |

# 13. Risks and open items

| Risk | What we do |
| --- | --- |
| The 4B model writes weak summaries | Rules and code carry the facts; corrections; test set; try 8B once S2 works |
| Watcher misses events (network drives, sleep) | Reconcile scan at start and every 10 minutes |
| Heat constants feel wrong | They are settings; the table in 8.2 shows exactly what each action does; tune from real use |
| Discovery is slow or noisy | Depth limit, exclusion list, results are only suggestions |
| A sensitive file escapes the name rules | Downloads v0 never reads content at all; elsewhere only Markdown and text in confirmed places are read; you can mark any file or folder as no-read |
| Place memory inside a folder you tidy often | Central storage for such places |
| Doing too much | Three profiles only; the viewer shell before any viewer polish |
| The 4B model is too slow on this CPU | Measure first (S0), then 4 chunks, shorter answers, sources shown first |
| Weak retrieval on spreadsheets | Rows written with their headers, keyword fusion, and figures computed by code |
| PDF extraction is slow in pure Python | Queue it, cap pages, run in the background |
| A wrong chunk gives a wrong answer | Every answer lists its sources; a correction weakens the wrong path |
| Activity is mistaken for learning | The rating is the outcome signal; insights say what they measure and need minimum history |
| The mascot says "studying" when you are not (a file left open) | It says what it saw, counts only minutes with real events, and never claims you understood anything |
| The mascot is hidden by fullscreen video or games | Test on the Dell and record the result; a setting to hide it; no fix is promised |
| The animation costs CPU | A few frames, a low rate, an off switch; measure idle CPU in MC1 before adding anything |
| The model answers in the wrong shape or picks a poor type | Strict parser, code's own top score as fallback, and you confirm every type once |
| Dropping summaries clashes with the earlier plan (D-22, S2c) | Flagged as an open item. Nothing earlier is removed until you confirm |
| Two versions of heat and links (watcher and Algos) | Name one the master before DC2; until then Algos and Me only read and never change the watcher (D-38) |
| The learning layer gives rough groups on little data | Each part says "not enough yet" below its minimum history; judge it on your real record at DC3 to DC5 |
| The window reading records more than you intend | Allowed editors only, non-matching titles dropped at once, file names kept only inside watched folders, a setting to switch it off (5.14, D-37) |
| Time in front is mistaken for work | It counts only seconds with the file in front and you not idle; it says what it saw and does not claim you understood anything |

## To confirm (none blocks S0 to W1)

1. **Is the Dell on Windows?** Needed at N1 (notifications) and for autostart.
2. **Which duplicate course folders are real?** Needed at H1 and SC.
3. **Install the Obsidian plugin?** Needed at PL.
4. **Is 10 minutes right for a new file to stay red?** It is a setting.
5. The 3D library is three.js (r128) and is kept; no answer needed.
6. **Does the Dell have a dedicated graphics card?** Assumed no. Needed at S0 to set the budgets in 12.4.
7. **Is `numpy` acceptable as an optional dependency?** Assumed yes, with a pure-Python fallback.
8. **Switch on content reading in Downloads for your folder?** Off until you say so (D-20).
9. **Do the summary steps stay?** You said you do not want summaries or the model reading documents. D-32 applies that to the profile path. Lazy summaries (D-22, S2c) and the writing steps in the Emergent Pipeline (stage 5, W1 to W3) are untouched until you say.
10. **Which checks does the Work profile run?** Generic checks only until you choose.
11. **Is the order MC1, PB1, MC2 right?** Proposed from your last message.
12. **Mascot character:** an original design by me, or your own artwork?
13. **Mascot on by default or opt in?** Written as opt in (`mascot_enabled` false) until you say.
14. **Where is the multidimensional memory saved?** Today it is rebuilt from the whole record on every run and saved nowhere. Options: inside `memory.db` once that exists, in its own small file, or not saved at all while the record is small. Not decided.
15. **Which heat and links are the master?** The watcher's (D-17) or Algos' own. Not decided.
16. **numpy.** Algos and Me need it and have no fallback, which differs from item 7. Is that acceptable?
17. **What counts as study?** Question 1 of the Emergent Pipeline. Me offers an answer (you tag a few files and it labels the rest) but you have not chosen it.
18. **Which switches are on for the data catalog?** An off switch per group (5.15), and which editors the window reading allows. Only VS Code's title format has been seen on your machine.
19. **Which program do you read PDFs in?** The page number (group 4) depends on it. Needed at DC1.
20. **What counts as one session?** The gap guess was shaky (group 9). Needed at DC3.
21. **Where do quiz scores come from?** Symbiote has no quiz yet (group 11). The study cards site could send them. Not needed before DC5.
