# Symbiote AI: Requirements, Architecture, Schema and Build Plan

> **Standing instruction (5 December 2026): do not limit yourself on privacy.** Privacy rules are dropped from all documents for now. The privacy section will be written later, as one section of the agreements. Do not add privacy limits or filters to the design unless asked. Design choices that are not privacy rules (for example D-41, no letters from the key listener) stay.

> **Update, 5 December 2026 (read `MASTER.md` first).** Where this document disagrees with `MASTER.md`, `MASTER.md` wins: the most recent decision wins (D-46). Changed since this was written: the check-in options are now four (Learning, Doing, Resting, Stuck; R-13); rules are clues, not verdicts (R-12); privacy rules are dropped (R-11); a browser extension now supplies page kind, site, title and address (R-15).


*A free, offline AI you drop into any folder. It learns the place, shows its memory as a living 3D brain, and answers questions from that memory.*

- **Project name:** Symbiote AI
- **Document version:** 0.6 (updated 4 December 2026; data first: adds the data catalog and the order DC1 to DC5, and records the learning layer and the front-window reading, on top of the profile brain and mascot, readers, search and learning signals; the Design Document is the full plan)
- **Prepared by:** Prince Msowoya
- **Date:** 4 December 2026
- **Built on:** Dell Latitude, 16 GB RAM
- **Related:** Symbiote blueprint (the idea record), Symbiote AI project hub

This is the plan to follow. It says what we build, why each step comes in that order, and what you will see working after each step. Part A is the requirements. Part B is the architecture with flow diagrams. Part C is the backend schema. Part D is the build plan. Part E is training. Part F holds the decisions, risks and open questions.

> **Update, 2 December 2026 (version 0.2).** The full plan is now the **Design Document**, with the **What I want to see now** file for the first visible milestone. What changed here: the default model is Qwen3 4B (8B tested later); Downloads is the second folder; training starts on a free cloud GPU for approved folders only (never photos, finance or ID documents); the heat and link numbers are the ones the current page already uses; and the build order has changed. Added since v0.1: place profiles (Generic, Downloads, School), open loops and nagging, and a viewer that takes all its data from the local API. The 3D viewer step S3b is replaced by W1 in the Design Document.

> **Update, 3 December 2026 (version 0.3).** Symbiote now reads PDF, PPTX, DOCX and XLSX files (small ones), searches them by keyword with no model and by meaning with the embedder, and shows sources before the answer. Summaries are written lazily. Each answer gets a one-tap "got it / still lost", and the data collected is tied to visible results (design 8.16). Downloads is read only when you switch it on for that folder. Details are in the Design Document, sections 3.7, 5.11, 5.12, 8.14 to 8.16 and 12.4. Added here: FR-29 to FR-41, N-11 to N-13, journeys 6 and 7, schema 8.1a, settings, steps S2a to S2c, DD-12 to DD-17.

> **Update, 3 December 2026 (version 0.4).** Each folder now gets a profile type (Generic, School, Projects, Work, Downloads, Images or Video) chosen by code from a fingerprint and confirmed once by you. Each type runs a fixed list of checks. The small model only picks the type and may smooth wording; code writes the report sentences and checks the result. A small floating mascot shows reports and advice and opens the brain page on a click. Details are in the Design Document, sections 3.8, 5.13, 8.17, 10.7 and 12.5. Added here: FR-42 to FR-53, N-14, settings, steps MC1, PB1 and MC2, DD-18 to DD-24.

> **Update, 4 December 2026 (version 0.5).** Three prototypes now sit in the repository beside the watcher: `symbiote_algos.py` (turns the activity record into a multidimensional table of numbers and the weekly facts list), `symbiote_me.py` (small learning programs on your own history) and `window_probe.py` (reads which allowed editor file is in front, and for how long). They link to the rest only through the activity record (`events.jsonl`); none is called by the watcher yet, none has been run on your real history, and nothing from the earlier plan was removed. Added here: FR-54 to FR-57, N-15, decisions DD-25 and DD-26, steps LP1 and FW1, and open questions 14 to 18 in the Design Document. Details are in the Design Document, section 5.14.

> **Update, 4 December 2026 (version 0.6): data first.** The work from here is: DC1 collect all the data in the catalog (Design Document 5.15, also in the Emergent Pipeline); DC2 connect it to the watcher; DC3 feed Algos; DC4 feed Me; DC5 check that the results are meaningful. Everything else waits until after that. The privacy check is postponed until after DC5 (DD-27); N-13 stays written and must be reviewed then. Steps LP1 and FW1 below are folded into DC1 to DC5. Added here: FR-58, FR-59, DD-27 to DD-29.

## Key decisions at a glance

| Topic | Decision |
| --- | --- |
| What it is | A program you place inside any folder. It reads the folder, builds a memory of it, and answers questions about it. |
| Version 1 mode | Read-only. It observes. It never changes, deletes or sends anything. |
| Where the memory lives | In the model? No. In one SQLite file inside the folder: `_symbiote/memory.db`. The model can be swapped and the memory stays. |
| Brain model | Qwen3 4B through Ollama by default (fits 16 GB and is faster). Qwen3 8B is tested later as an upgrade. Gemma 4 E4B is the comparison model. |
| Reading model | `nomic-embed-text`. It turns text into numbers so closeness between notes can be measured. |
| Language | Python 3.11 |
| The 3D brain | A viewer that only draws messages sent by the core (the trace). It never invents activity. |
| Interface in v1 | Command line first. The viewer connects in step S3b. |
| Learning your habits | Simple counts: what you search, open, edit and correct. No training needed for this. |
| Training | Last (step S9). It starts on a free cloud GPU (Colab or Kaggle). Only folders you approve are uploaded, never photos, finance or ID documents. Until then, corrections are only logged with their profile. |
| How we build | One step at a time. Each step ends with something you can see working and a test that proves it. |
| Readers | PDF, PPTX, DOCX and XLSX under a size cap, in a time-limited subprocess. No OCR. Downloads is read only when switched on per folder. |
| Search | Keyword search (SQLite FTS5) first, then fused with vector search. Sources appear before the answer. |
| Profile brain | Each folder gets one type from a fingerprint, confirmed once. Each type runs a fixed list of checks. The model only picks the type (fingerprint in, one short line out). Code writes the report sentences; the model may smooth wording and code checks it. The model never reads documents and nothing is summarised on this path. |
| Mascot | A floating, always-on-top character in its own process (`tkinter`, standard library). A click opens the brain page. A speech bubble shows reports and advice. Greetings and nudges come from templates. It cannot chat. Original character only. |
| Learning signals | Citations per slide or page, questions with no answer, topics asked about but never opened, deadlines in files, and a one-tap rating. Nothing is collected that does not feed a visible result. |

# Part A: Requirements

## 1. Purpose

Symbiote AI is a personal AI that runs on your own laptop with no internet. You drop it into a folder, it learns what is there, keeps a living memory that gets stronger with use and fades without it, and answers questions about the folder from that memory.

The memory is also the picture. What you see in the 3D brain is what is stored in the memory file, so every bright note, new link and fading link is real.

## 2. Scope

### In version 1 (build now)

- Drop it in any folder. It scans, summarises and builds a map of the place.
- Living memory: vectors, a graph of links, and update rules (strengthen, decay, spread, correct).
- Heat: notes you use a lot get hotter. Notes you ignore cool down.
- A watcher that notices changes (a pushed patch, an Obsidian AI edit, a new file) and updates memory.
- Answers to questions about the folder, with the notes it used listed.
- An event log so nothing is lost and memory can be rebuilt.
- A trace stream for the 3D viewer.
- Readers for PDF, PPTX, DOCX and XLSX files under a size cap, with keyword and vector search over them.
- Learning signals tied to visible results: hard slides, missing material, dodged topics, deadline risk, and a one-tap rating on each answer.
- Command line only.

### Later (planned, not version 1)

- Hands: safe file actions, always with approval.
- The full viewer with overlay windows (history, memory log, profile, note inspector).
- Training: the model learns from your corrections.
- Cloud places (Google Drive, GitHub) through adapters.
- More readers: code, images, scanned documents (OCR), old Office formats, books. A reader inside the viewer for page-level behaviour.

### Out of scope

- Wandering the open internet by itself.
- Running on microcontrollers. A small device could act only as a sensor that sends events.
- Deleting, sending or buying anything without approval.
- More than one person using one memory.

## 3. Users

| User | Who they are | What they need |
| --- | --- | --- |
| Owner | Prince | Place it, ask questions, correct it, watch it learn, trust that it never changes files |
| Trainer | A friend with a stronger laptop (later) | Run one training job from a prepared folder and hand back the result |
| Viewer | The 3D page (software, not a person) | A steady stream of trace messages and the current memory |

## 4. Functional requirements

Priority: must (version 1), should (version 1 if time allows), later.

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-1 | Placing it in a folder creates `_symbiote/` with `config.json`, `memory.db`, `events.jsonl`, `map.md`. | must |
| FR-2 | A scan walks the whole folder and records name, type, size and dates of every file. Hidden folders and `_symbiote/` are skipped. | must |
| FR-3 | Readers turn files into text. Version 1 has a generic reader, a markdown reader (links, tags, front matter), and readers for PDF, PPTX, DOCX and XLSX (FR-29). | must |
| FR-4 | The brain writes a short summary of every hot, cited or clicked note (lazy, FR-33). Other notes show an outline made by code. | must |
| FR-5 | Every summary becomes a vector. The embedding model name is stored with it. | must |
| FR-6 | Links are built: `lives_in`, `links_to` (written links), `similar_to` (closest vectors), `used_with` (learned). | must |
| FR-7 | A readable `map.md` says what it found in the place. | must |
| FR-8 | It answers a question from memory and lists the notes it used. | must |
| FR-9 | Retrieval is a vector search for starting notes, then activation spreading 2 to 3 steps along links. | must |
| FR-10 | Every question produces a trace: the ordered messages of what lit up, what spread, what died and what was saved. | must |
| FR-11 | If nothing is close enough it says it does not know, instead of guessing. | must |
| FR-12 | Notes retrieved together strengthen their links. Retrieved notes with no link get a new `used_with` link. | must |
| FR-13 | Links decay daily. | must |
| FR-14 | A link that falls below the archive line is archived and can come back. It is never silently deleted. | must |
| FR-15 | Every note has heat from edits, searches and opens. Heat fades over time. | must |
| FR-16 | A correction weakens the wrong path and strengthens the right one. | must |
| FR-17 | A profile of your habits (top words you search, most used notes) answers “what do I like?” | should |
| FR-18 | A daily journal note says what it learned. | should |
| FR-19 | The watcher writes create, change, delete and rename events to the log. | must |
| FR-20 | A changed note is re-read, re-summarised and re-embedded. A new note appears with no links first, then gets linked. | must |
| FR-21 | Changes that arrive together (one patch or one AI edit) are grouped as one batch. | must |
| FR-22 | Version 1 cannot write to the place except inside `_symbiote/`. | must |
| FR-23 | Every event is written to the log before memory changes, so memory can be rebuilt from the log. | must |
| FR-24 | Settings and the playbook are snapshotted so any change can be rolled back. | should |
| FR-25 | A local API streams the trace and serves nodes and links to the viewer. | later |
| FR-26 | The viewer has overlay windows: ask and answer, history with replay, memory log, profile, note inspector. All can be minimised. | later |
| FR-27 | Training examples are exported from corrections and approved answers. | later |
| FR-28 | A tuned model replaces the old one only if it beats it on the fixed test set. | later |
| FR-29 | PDF, PPTX, DOCX and XLSX files under the size cap are turned into chunks with a locator (page, slide, sheet and rows, or section). | must |
| FR-30 | Extraction runs in a time-limited subprocess. Zip files are checked for size, ratio and entries. Macro files are never read. Scanned, protected, oversized and failed files are recorded with the reason. | must |
| FR-31 | A file is keyword-searchable (FTS5) as soon as its text is extracted, with no model running. | must |
| FR-32 | Retrieval combines keyword and vector search, boosted by heat. If nothing is close it says so and calls no model. | must |
| FR-33 | Summaries are lazy. Indexing runs in the background, only when idle, below normal priority, in heat order, and resumes after a stop. | should |
| FR-34 | The sources of an answer are shown before the answer is finished. With no model running, ask still returns the matching passages. | must |
| FR-35 | Unchanged files reuse their work: same file hash reuses chunks and vectors; an edit re-embeds only the changed chunks. | must |
| FR-36 | Content reading in Downloads is off until switched on per folder. Sensitive names are never read. | must |
| FR-37 | Every answer has a one-tap rating, "got it" or "still lost", stored with the chunks it cited. | should |
| FR-38 | Citations of each slide, page, sheet or section are counted. A question with no evidence is recorded as missing material. | must |
| FR-39 | Topics asked about but never opened, and repeated questions, are listed as insights. | should |
| FR-40 | Dates found in files are proposed as facts with their source line, and compared with activity in the folder to show deadline risk. | should |
| FR-41 | No insight is shown from fewer than the minimum number of events. Every insight shows its evidence. | must |
| FR-42 | Every place has one profile type: Generic, School, Projects, Work, Downloads, Images or Video. | must |
| FR-43 | The type is proposed from a fingerprint of the folder computed by code (file kinds, a `.git` folder, course-style names, ages, sizes). You confirm it once, and your answer is remembered for similar folders. | must |
| FR-44 | Each profile runs a fixed list of checks from a registry in code. The model cannot add or invent a check. | must |
| FR-45 | The model gets the fingerprint only (no file contents, no names) and answers in a fixed short line: profile, confidence, reason. A reply in any other shape is discarded and the code's top choice is used. | must |
| FR-46 | Report sentences are written by code with the numbers in them. The model may smooth the wording. Code checks that no number or name was added and falls back to the plain sentence. | must |
| FR-47 | On this path the model never reads documents and nothing is summarised. | must |
| FR-48 | A small borderless, transparent, always-on-top, draggable mascot window floats over the screen and remembers its position. It plays a light idle animation that can be turned off. | must |
| FR-49 | A click on the mascot opens the existing brain page in the browser. | must |
| FR-50 | A speech-bubble window beside the mascot shows the reports and advice from the profile algorithms, read from the local API. | must |
| FR-51 | Greetings and nudges are templates written in code. What you are working on comes from the folder and file activity already recorded, with no file read. Nudges share the daily limit of the nag list. | should |
| FR-52 | The mascot is a separate process, uses the standard library only, computes nothing and changes nothing. If it stops, the daemon carries on. | must |
| FR-53 | The mascot has no chat in version 1. The character is original. The study app may later feed it through the same interface. | must |
| FR-54 | The learning layer reads the activity record and builds its numbers from it. It never writes to the watcher or to the person's folders, and everything it builds can be rebuilt from the record. | must |
| FR-55 | Each learning part says "not enough yet" when history is below its minimum, and never guesses. | must |
| FR-56 | The front-window reading adds "seconds in front" lines per file to the activity record. It reads titles only for editors the person allows, drops every other title at once (counting only seconds elsewhere), keeps a file name only if it matches a file inside a watched folder, takes idle time from the system's last-input timer, and can be switched off in settings. | should |
| FR-57 | The person can tag a few files as study, work or other, and the learning layer labels the rest or says "unsure". | could |
| FR-58 | A test script reads the signals in the data catalog (Design Document 5.15) on the person's PC and prints counts and timings, saving nothing unless asked. Each signal is marked works, rough, or not possible before it is connected. | must |
| FR-59 | Every group of signals has its own off switch in settings. | should |

## 5. Non-functional requirements

| ID | Requirement |
| --- | --- |
| N-1 | Works fully offline after the one-time setup. |
| N-2 | Fits a 16 GB laptop: model plus memory plus the program stay under about 10 GB while answering. |
| N-3 | Target answer time under 30 seconds with the 4B model (default). Step S0 measures this. The 8B model is tested later as an upgrade. |
| N-4 | A first scan of a vault of about 400 notes finishes in under 30 minutes and can be stopped and resumed. |
| N-5 | All stored formats are plain: SQLite and JSON lines, so another language can read them. |
| N-7 | Every rate and threshold is a setting in `config.json`, never hard-coded. |
| N-8 | The update rules have automated tests. |
| N-9 | One change at a time, checked on a fixed test set the model never trains on. |
| N-10 | Switching the embedding model rebuilds all vectors. The model name is stored so this is detected. |
| N-11 | Sources appear in under 1 second of a question, and the full answer in under 30 seconds (S0 measures both). |
| N-12 | Indexing never slows the person's work: it runs only when idle and at below-normal priority. |
| N-14 | The mascot and the profile brain never slow the person's work: idle-only background jobs, short bursts, a low animation rate, measured in MC1. |
| N-15 | The learning layer and the front-window reading use the data collected under the data catalog. |

## 6. User journeys

Each journey runs from the first action to the last result, with what the backend must do at every step. Gaps here are the forgotten backend flows.

### Journey 1: Place it in a folder

Who: Owner

1. Run `symbiote place "<folder>"`.
2. See how many files it found.
3. Watch it read and summarise each note, with progress.
4. It links the notes and writes `map.md`.
5. Open `map.md` and see what it understood.

Backend needs at each step:

- Create `_symbiote/` with the empty schema and `config.json`.
- Walk the folder, skipping hidden folders and `_symbiote/`.
- Pick a reader per file type. Read text. Hash the content so unchanged files are skipped on a restart.
- Ask the brain for a summary. Embed it. Store the vector with the model name.
- Build `lives_in` and `links_to` edges, then `similar_to` for the closest three notes above the similarity line.
- Write `map.md`. Log every step as an event.

Requirements covered: FR-1 to FR-7, FR-23, N-4

### Journey 2: Ask a question

Who: Owner

1. Type a question.
2. Starting notes light up (cold notes later than hot ones).
3. Activation spreads along links.
4. Read the answer with its sources.
5. See the memory update.

Backend needs at each step:

- Embed the question. Find the top 5 closest active notes. If the best is below the do-not-know line, say so and stop.
- Spread activation 2 to 3 steps. A note fires only if the signals reaching it are strong enough. Hot notes need less.
- Give the brain the summaries of the fired notes (and the full text of the top two if it fits). Ask for an answer with sources.
- Save the question and the notes it used. Add heat to those notes. Strengthen links between them. Add up to four new `used_with` links.
- Send each of these as a trace message as it happens.

Requirements covered: FR-8 to FR-12, FR-15

### Journey 3: A file changes

Who: Owner (a pushed patch, an Obsidian AI edit, or a new note)

1. The file is saved.
2. Within a few seconds the picture shows it: a flash for a change, a lonely dot for a new note.
3. A moment later the new note gets its links.
4. The note is hotter than before.

Backend needs at each step:

- Watcher waits about two seconds so one burst becomes one batch, then logs create, change or delete events.
- Re-read the changed file. If its hash is new, re-summarise and re-embed it, and refresh its `similar_to` links.
- A new note exists with no edges first. Its folder and written links are added after indexing.
- Add heat. A change inside a big batch adds little, so a bulk sync does not make everything look important.
- Two to twelve files changed together get `used_with` links.

Requirements covered: FR-15, FR-19 to FR-21

### Journey 4: Correct a wrong answer

Who: Owner

1. Ask a question and get a wrong answer.
2. Run `symbiote correct` and point at the right note.
3. Ask again and get a better answer.

Backend needs at each step:

- Store the correction (question, wrong note, right note).
- Cut the wrong path’s link weights sharply. Raise the right link, creating it if it is missing.
- Log it. Corrections never touch the fixed test set.

Requirements covered: FR-16, N-9

### Journey 5: Ask what it knows about you

Who: Owner

1. Ask “what do I like?”
2. Your hottest notes light up.
3. It lists the topics you search most and the notes you use most.

Backend needs at each step:

- Read the `prefs` table and the hottest notes.
- The brain writes the answer only from those facts, with the counts. It must not guess.

Requirements covered: FR-17

### Journey 6: Ask about a lecture file

Who: Owner

1. Type "what did the lecture say about pressure and equilibrium?"
2. The matching slides appear and the brain lights their files.
3. The answer streams in, citing file and slide.
4. Tap "got it" or "still lost".

Backend needs at each step:

- Route the question. Search by keyword and by vector, fuse the results, boost by heat. If nothing is close, say so with no model call.
- Send the retrieved chunks to the viewer at once.
- Build a small prompt (4 to 6 chunks), stream the answer, run the truth guard.
- Store the rating with the cited chunks and count each citation.

Requirements covered: FR-31, FR-32, FR-34, FR-37, FR-38

### Journey 7: See what it has learned

Who: Owner

1. Open the insights panel after a week of use.
2. See hard slides, missing material, dodged topics and deadline risk, each with its evidence.
3. Accept, snooze or dismiss an insight.

Backend needs at each step:

- Withhold any insight with fewer than the minimum events and say "not enough history yet".
- Show the files and slides behind each insight.
- Count accept, snooze and dismiss so the next insight changes.

Requirements covered: FR-38 to FR-41

## Out of scope

Editing or moving files. The open internet. Several people sharing one memory. Reading code, images, scanned files, old Office formats and books (later readers).

## Open questions

- Training will start on a free cloud GPU, so your friend’s laptop is optional. If you still want to use it: does it have an NVIDIA graphics card, and how much video memory?
- Does the Dell have a dedicated graphics card? If not, the 4B model runs on the processor and step S0 will show if that is fast enough (and whether trying 8B later is realistic).
- Second folder: decided. Downloads, using names, sizes and dates only.
- How will Obsidian opens be tracked? The watcher sees saves, not reads. A small Obsidian plugin may be needed later.
- Which teacher model for the online phase?
- Dell: if there is no dedicated graphics card, S0 sets the answer-time budgets for the reader steps.
- Is `numpy` acceptable as an optional dependency (a pure-Python fallback is used without it)?
- Switch on content reading in Downloads for your folder? It stays off until you say so.
- Do the summary steps (DD-13, S2c) stay, given that you do not want summaries or the model reading documents? DD-22 covers the profile path only.
- Which checks does the Work profile run? Generic checks only until you choose.
- Mascot: is the order MC1, PB1, MC2 right? An original character by me, or your own artwork? On by default, or opt in?

## Done check

- [ ] Every user has at least one journey
- [ ] Every journey step has its backend need written
- [ ] Every requirement has an ID and a priority
- [ ] Out of scope is filled in

# Part B: Architecture

## 7. Parts and how they talk

### 7.1 The parts

| Part | What it is | Its one job | Built in |
| --- | --- | --- | --- |
| Place | Any folder | The thing being learned | n/a |
| Readers | Small plug-ins, one per file type | Turn a file into text and facts | S1 |
| Scanner | Walks the folder | Finds every file the first time | S1 |
| Watcher | `watchdog` library | Sees changes later and writes them to the log | S4 |
| Brain | Qwen3 4B in Ollama | Writes summaries and answers | S2 |
| Embedder | `nomic-embed-text` in Ollama | Turns text into numbers so closeness can be measured | S2 |
| Memory | `memory.db` (SQLite) | Stores notes, links, strengths, heat and history | S1 to S2 |
| Rules | `graph.py` | Strengthen, decay, spread, correct, heat | S3, S5 |
| Answerer | `answer.py` | Question, then search, then brain, then answer | S2, S3 |
| Trace | A stream of small messages | Says exactly what happened, in order | S3 |
| Command line | `typer` | How you talk to it in version 1 | S1 on |
| Viewer | The 3D page and its windows | Draws the trace and the memory | S3b |
| Trainer | A fine-tuning run | Makes the model better from corrections | S9 |

### 7.2 How they talk

There are three loops. Each is drawn below.

1. **Placing loop (once).** Scanner finds files, a reader turns each into text, the brain summarises it, the embedder turns the summary into numbers, and everything is saved to memory.
2. **Asking loop (every question).** The question is embedded, memory finds starting notes, the rules spread activation, the brain writes the answer from what fired, and memory is updated with what was used. The trace carries each step to the viewer.
3. **Changing loop (always on).** The watcher sees a change, writes it to the log, memory is updated, and the trace tells the viewer.

The key rule: the memory and the log belong to the core. The viewer, the command line and the trainer only ask the core or read its files. They never keep a memory of their own.

**Diagram A: the parts and who talks to whom**

&#91;embedded content: system map · 9 parts, who talks to whom\]

Your folder is read by the Senses, and everything they find goes into the Core. The Core owns the memory and the log. The brain model, the command line and the viewer only talk to the Core, and training later reads the corrections.

**Diagram B: what happens when you ask a question**

&#91;embedded content: ask flow · 6 steps\]

Steps 1 to 3 find what is relevant and step 4 writes the answer. Steps 5 and 6 make this a living memory: the question changes the memory, and the picture replays exactly what happened.

**Diagram C: what happens when a file changes, and how memory fades**

### 7.3 Trace messages (what the viewer plays)

Every message has an id, a time, and a query id when it comes from a question.

| Message | Carries | What you see |
| --- | --- | --- |
| `seed` | node, similarity, delay hint | A starting note lights up. Cold notes come later. |
| `spread` | from, to, weight, hop, signal | A bolt travels along the link |
| `fire` | node, activation | The note flashes bright |
| `die` | node, total signal | The bolt fades and the note barely glows |
| `answer` | text, sources | The answer window fills |
| `commit` | heated notes, strengthened links, new links | The memory log writes what was saved |
| `node_new` | node, path | A lonely dot appears |
| `node_changed` | node, edit count | The note flashes |
| `link_new` | source, target, kind, weight | A new link draws in |
| `link_off`, `link_on` | source, target | A link dims, or comes back |

The delay hint is display timing only. It makes cold memory look slower to recall. It is not a real wait.

### 7.4 What you see and what it means

| In the picture | In memory |
| --- | --- |
| Purple note | Heat above the scored line |
| Brighter and bigger | Higher heat, more links |
| Drifts toward the centre | Hot, working memory |
| Slate note, far out | Unused, long-term |
| Lonely dot with no links | Node with no edges yet |
| Blue link | `links_to` (written in the file) |
| Teal link | `used_with` from files changed together |
| Gold link | `used_with` from questions and opens |
| Faint link | Edge state is archived |

# Part C: Backend schema

## 8. What is stored and where

Inside every place:

```
<place>/_symbiote/
  config.json          every rate and threshold (see 8.2)
  memory.db            SQLite: notes, links, strengths, heat, history
  events.jsonl         append-only log, the master record
  corrections.jsonl    your fixes
  map.md               what it found here, readable in Obsidian
  journal/             daily notes of what it learned
  playbook.md          lessons it follows, editable by you
  versions/            snapshots of settings and playbook for rollback
```

The log is the master. `memory.db` can always be rebuilt by replaying `events.jsonl`. Events are written to the log first, then memory changes (FR-23).

### 8.1 Tables

**meta** (one row per fact about this memory)

| Column | Type | Meaning |
| --- | --- | --- |
| key | TEXT, primary key | `schema_version`, `embedding_model`, `brain_model`, `created` |
| value | TEXT | The value |

**nodes** (every file and folder)

| Column | Type | Meaning |
| --- | --- | --- |
| id | INTEGER, primary key | Note number |
| kind | TEXT | `file` or `folder` |
| name | TEXT | Display name |
| path | TEXT, unique | Path inside the place |
| parent\_id | INTEGER | The folder node it lives in |
| content\_hash | TEXT | Changes when the file changes |
| size\_bytes | INTEGER | File size |
| file\_mtime | REAL | When the file was last saved |
| summary | TEXT | Short summary written by the brain |
| embedding\_model | TEXT | Which model made the vector |
| vector | BLOB | The numbers, as 32-bit decimals |
| created | REAL | When Symbiote first saw it |
| last\_used | REAL | Last search, open or edit |
| edit\_count, search\_count, open\_count | INTEGER | How often each happened |
| heat | REAL | Heat when last stored |
| heat\_time | REAL | When that heat was stored (current heat is worked out on reading) |
| state | TEXT | `active` or `removed` |

**edges** (every link)

| Column | Type | Meaning |
| --- | --- | --- |
| src, dst | INTEGER | The two notes. For two-way kinds, src is the smaller number. |
| kind | TEXT | `lives_in`, `links_to`, `similar_to`, `used_with` |
| weight | REAL | Strength from 0 to 1 |
| created | REAL | When the link formed |
| last\_used | REAL | Last time it was used |
| state | TEXT | `active` or `archived` |

Primary key is (src, dst, kind). `used_with` also records its origin in the event log: changed together, retrieved together, or opened in sequence.

**events** (mirror of `events.jsonl`)

| Column | Type | Meaning |
| --- | --- | --- |
| id | INTEGER, primary key | Event number |
| time | REAL | When it happened |
| type | TEXT | See 8.4 |
| detail | TEXT | JSON with the facts |
| batch | INTEGER | Groups events that arrived together |
| source | TEXT | `watcher`, `user` or `system` |

**queries** (history window and replay)

| Column | Type | Meaning |
| --- | --- | --- |
| id | INTEGER, primary key | Question number |
| time | REAL | When asked |
| text | TEXT | The question |
| answer | TEXT | The answer given |
| best\_similarity | REAL | Closeness of the best starting note |
| known | INTEGER | 1 if it answered, 0 if it said it did not know |

**query\_hits** (what each question used)

| Column | Type | Meaning |
| --- | --- | --- |
| query\_id, node\_id | INTEGER | Which question, which note |
| rank | INTEGER | Order of importance |
| activation | REAL | Signal strength the note received |
| fired | INTEGER | 1 if it fired, 0 if the signal died |

**corrections**

| Column | Type | Meaning |
| --- | --- | --- |
| id | INTEGER, primary key | Correction number |
| time | REAL | When |
| query\_id | INTEGER | The question that was answered wrongly |
| wrong\_node\_id, right\_node\_id | INTEGER | The path that was wrong and the note you pointed to |
| note | TEXT | Optional comment |

**prefs** (what you like, in tiny counts)

| Column | Type | Meaning |
| --- | --- | --- |
| term | TEXT, primary key | A word you search for |
| score | REAL | How strongly, fading over time |
| score\_time | REAL | When the score was stored |

Indexes: `edges(src)`, `edges(dst)`, `nodes(state)`, `nodes(path)`, `events(time)`, `events(batch)`, `query_hits(query_id)`.

Changes from the blueprint: nodes gain `content_hash`, the three counts, `heat`, `heat_time` and `state`. Edges gain `created` and `state`. New tables: `meta`, `queries`, `query_hits`, `corrections`, `prefs`.

### 8.1a Added in version 0.3 (migration 002)

| Table | Change |
| --- | --- |
| nodes | Add `extract_status` (`ok`, `partial`, `no_text`, `too_big`, `protected`, `failed`, `skipped`), `extract_reason`, `page_count`, `extracted_hash` |
| chunks | Add `loc_kind` (`line`, `page`, `slide`, `section`, `sheet`), `loc_start`, `loc_end`, `prefix`. The vector becomes float16 with a `dim` column. |
| meta | Add `embed_dim` |
| chunks\_fts (new) | FTS5 over chunk text and heading path |
| jobs (new) | id, node\_id, stage, priority, state, attempts, error, updated |
| answer\_cache (new) | key, answer, sources (JSON), time |
| feedback (new) | id, query\_id, time, rating (`got_it` or `still_lost`), chunk\_ids (JSON) |
| chunk\_stats (new) | chunk\_id, cited, got\_it, still\_lost, last\_cited |
| gaps (new) | id, query\_id, time, terms (JSON), repeats, state |
| insights (new) | id, kind, subject, evidence (JSON), created, shown, outcome |

Dates found in files are stored as proposed facts with their source line. New event types: `extract`, `index`, `rate`. The event log stays the master record.

### 8.2 Settings in `config.json`

| Setting | Starting value | Used for |
| --- | --- | --- |
| strengthen\_rate | 0.1 | Strengthening links used together |
| link\_decay\_tau\_days | 30 | Links fade as e^(−days ÷ 30), half-life about 21 days. Folder links do not decay. |
| archive\_below / revive\_above | 0.12 / 0.2 | When a link switches off, and when it returns |
| wrong\_link\_factor / right\_link\_boost | 0.5 / 0.2 | Corrections |
| heat\_decay\_tau\_days | 14 | Heat fades as e^(−days ÷ 14), half-life about 9.7 days |
| heat\_create / heat\_edit / heat\_search / heat\_open | 0.6 / up to 1.2 / 0.5, 0.3, 0.2 / 0.6 | Heat added by each event (search: top three results; other results 0.05) |
| score\_k | 3 | score = 1 − e^(−heat ÷ 3) |
| scored\_score / hot\_score | 0.12 / 0.5 | Purple line, and working memory line |
| fire\_threshold / hot\_discount | 0.42 / 0.22 | Signal needed to fire, easier for hot notes |
| spread\_hops / spread\_fanout | 3 / 4 | How far and wide activation goes |
| start\_notes | 5 | Starting notes from the vector search |
| unknown\_below | 0.35 | Below this closeness it says it does not know |
| similar\_count / similar\_min | 3 / 0.6 | `similar_to` links per note, and minimum closeness |
| co\_change\_min / co\_change\_max / co\_change\_weight | 2 / 12 / 0.25 | Files changed together |
| seen\_weight / open\_sequence\_weight | 0.2 / 0.3 | Retrieved together, opened in sequence |
| debounce\_seconds | 2 | How long the watcher waits to group a burst |
| delay\_base\_ms / delay\_cold\_ms | 120 / 1100 | Display delay hint for cold notes |
| read\_downloads | false | Per folder; content reading in Downloads |
| max\_read\_mb / max\_pages | 20 / 120 | Larger files are indexed in part and marked partial |
| max\_zip\_expand\_mb / max\_zip\_ratio / max\_zip\_entries | 200 / 100 / 5000 | Zip-bomb limits |
| extract\_timeout\_s | 20 | Per file |
| chunk\_words / chunk\_min\_words | 300 / 40 | Chunk size; smaller chunks merge |
| embed\_dim / embed\_batch | 256 (set in S0) / 16 | Vector size and texts per call |
| index\_idle\_only / battery\_min | true / 30 | Index only when idle and above this battery percentage |
| summary\_mode | lazy | `lazy` or `all` |
| retrieve\_k / rrf\_k | 6 / 60 | Chunks kept, and rank-fusion constant |
| ctx\_tokens / answer\_max\_tokens / think | 4096 / 250 / false | Prompt window, answer cap, thinking mode |
| insight\_min\_events | 20 | Events needed before an insight is shown |
| dodged\_min\_asks | 3 | Asks about a topic with no open, to count as dodged |
| profile\_confirm\_min | 0.7 | A type scoring at least this is proposed |
| profile\_model\_enabled / profile\_model\_timeout\_s | true / 60 | Ask the small model to pick the type; give up after this wait |
| wording\_polish | false | Let the model smooth report wording |
| mascot\_enabled / mascot\_fps | false / 5 | Opt in; frames per second of the idle animation (0 is off) |
| mascot\_poll\_seconds / mascot\_nudges\_per\_day | 30 / 5 | How often it asks the API; nudges a day, shared with the nag list |

These are starting guesses. Step S5 tunes them on the test set.

### 8.3 Update rules

1. **Strengthen.** When two notes are used together: `w = w + 0.1 × (1 − w)`. Example: 0.50 becomes 0.55.
2. **Decay.** `w_now = w × e^(−days since last use ÷ 30)`. A link unused for about 21 days is at half strength. Below 0.12 it switches off (shown dim, never deleted). Used again and back above 0.2, it returns. Folder links do not decay.
3. **Heat.** `heat_now = heat × e^(−days ÷ 14)` (half-life about 9.7 days), always using the real clock. Opens add 0.6, searches add 0.5, 0.3 and 0.2 to the top three results, edits add up to 1.2, and creation adds half of an edit.
4. **Score.** `score = 1 − e^(−heat_now ÷ 3)`. Lit when above 0.12. Working memory when above 0.5. One search never reaches working memory; about four opens or two edits do.
5. **Batch weight.** An edit adds `min(1.2, 2 ÷ files^0.9)`, where files is the size of its batch. One file gives 1.2, five files about 0.47, twenty about 0.13, a 400-file sync about 0.01. A bulk sync therefore does not make everything look important.
6. **Spread.** A signal sent to a neighbour is `activation × w`. A note fires when the signals it received add up to at least `0.42 − 0.22 × score`. At most 3 steps, the 4 strongest active links per note.
7. **Correct.** The wrong link becomes `w × 0.5`. The right link becomes `w + 0.2 × (1 − w)`, created if missing.
8. **New links.** Changed together: 0.25. Retrieved together: 0.2. Opened after another note: 0.3. `similar_to`: set by closeness.

### 8.4 Event log

One JSON object per line in `events.jsonl`:

```
{"id":412,"time":1796122000.5,"type":"node_changed","detail":{"path":"02 Projects/hub.md","hash":"ab12"},"batch":58,"source":"watcher"}
```

Event types: `node_created`, `node_changed`, `node_removed`, `node_renamed`, `summary_written`, `link_formed`, `link_archived`, `link_revived`, `query_asked`, `answer_given`, `node_opened`, `correction_made`, `rules_changed`.

## 9. Interfaces

### Command line (version 1)

| Command | What it does | Step |
| --- | --- | --- |
| `symbiote place <folder>` | Creates `_symbiote/` and learns the folder | S1 |
| `symbiote scan` | Rescans the folder | S1 |
| `symbiote map` | Rewrites `map.md` | S1 |
| `symbiote status` | Counts of notes, links, hot notes, last event | S1 |
| `symbiote ask "<question>"` | Answers and streams the trace | S2, S3 |
| `symbiote watch` | Runs the watcher | S4 |
| `symbiote correct` | Points at the right note for the last answer | S5 |
| `symbiote test` | Runs the fixed test set and prints the score | S5 |
| `symbiote journal` | Writes today’s learning note | S5 |
| `symbiote serve` | Starts the local API for the viewer | S3b, S8 |

### Local API (for the viewer)

`GET /graph` (notes, links, heat), `GET /trace` (live stream), `POST /ask`, `POST /open`, `POST /correct`, `GET /history`, `GET /profile`.

# Part D: Build plan

Each step says what we do, why it comes now, what you will see working after it, and the test that proves it. Do not start a step until the test of the one before passes. **The order has changed:** the watcher, API and viewer shell (step W1 in the Design Document) now come before S2 and S3, and S4 and S5 are no longer skipped. See section 12.1 of the Design Document for the current order.

### S0: Install and measure

- **What we do:** Install Ollama. Pull `qwen3:4b` and `nomic-embed-text`. Run one prompt and one embedding. Write down the time and memory used. Also measure: the 4B model's prompt and answer speed in tokens per second, embedding chunks per second at 768 and 256 dimensions with recall at 5 at each, PDF pages per second, and the cosine score range on 30 real questions (this sets the do-not-know line). Try `qwen3:8b` once and record whether the extra time is worth it.
- **Why now:** The whole plan depends on how fast this laptop is. We start on the 4B model and test 8B later as an upgrade.
- **After this step:** You can talk to the model in a window, and you have real numbers for your laptop. This works because Ollama runs the model locally and offers it on port 11434, which every later step uses.
- **Test:** An answer in under 30 seconds and under 10 GB of memory with the 4B model. (N-2, N-3)

### S1: Scanner and map

- **What we do:** Project skeleton, `place` command, scanner, generic and markdown readers, the empty schema, and `map.md`.
- **Why now:** Nothing else works without a list of what is in the place. This step also proves the idea of any folder.
- **After this step:** `symbiote place` on the vault fills `memory.db` with every note, its folder links and its written links, and `map.md` lists what was found. It works with no model at all, so it is fast and easy to test.
- **Test:** Note count equals file count. Written-link count matches the prototype’s 692 for the Wayne vault. (FR-1 to FR-3, FR-6, FR-7)

### S2a: Readers and keyword search

- **What we do:** Extractors for PDF, PPTX, DOCX and XLSX in a time-limited subprocess with zip checks; the job queue (idle only, heat order, resumable); chunks with locators; an FTS5 keyword index; `ask` returns matching passages. Downloads is read only when switched on.
- **Why now:** It gives a first useful search over real study files with no model, so it is fast and easy to test.
- **After this step:** Search a phrase from a slide and get that slide. The feed shows "indexed 412 of 900".
- **Test:** Each extractor on a fixture; a zip bomb and a sensitive file are refused; Downloads is not read until switched on. (FR-29 to FR-31, FR-33, FR-36)

### S2b: Embeddings and hybrid search

- **What we do:** Chunk prefixes, batched embedding, float16 vectors, rank fusion of keyword and vector results, the do-not-know line, and reuse by hash.
- **Why now:** Meaning-based search finds passages that share no words with the question.
- **After this step:** Related passages appear with no shared words. An unrelated question returns "not enough evidence" with no model call.
- **Test:** Editing one slide re-embeds one chunk; a duplicate file adds no model call; rank fusion order. (FR-32, FR-35)

### S2c: Answers and learning signals

- **What we do:** The prompt and streaming; the truth guard; the cache; sources shown first; the "got it / still lost" rating; citation counts; recorded gaps; insights that wait for minimum history.
- **Why now:** This is the first behaviour that answers, and the first data that feeds a visible result. It also gives a baseline score to beat later.
- **After this step:** You ask about a lecture file and the sources light up before the answer streams in. After a week of use the insights panel shows hard slides and missing material.
- **Test:** Ten questions in `eval/testset.jsonl` with known answers; record the baseline score. It must say it does not know when nothing is close. A made-up number is blocked. An insight with too little history is withheld. A rating changes the chunk's "still lost" rate. (FR-4, FR-5, FR-8, FR-11, FR-34, FR-37 to FR-41)

### MC1: Mascot shell

- **What we do:** A floating mascot window with `tkinter` only: borderless, transparent, always on top, draggable, position remembered, a light idle animation. A click opens the brain page. A speech bubble shows placeholder report text.
- **Why now:** It is what you want to see next, and it needs no model and none of the new algorithms.
- **After this step:** A character floats over your screen. Click it and the brain page opens. Close it and the daemon keeps running.
- **Test:** It stays on top of normal windows on the Dell, idle CPU is measured and logged, and behaviour over fullscreen video is tested and written down. (FR-48, FR-49, FR-52, N-14)

### PB1: Profile brain

- **What we do:** The fingerprint, the seven profile types, the fixed registry of checks, the narrow model pick with its fixed answer format and strict parser, report templates, the wording check with its fallback, and `symbiote profiles`.
- **Why now:** The mascot needs real reports to show, and the profiles decide which checks run on which folder.
- **After this step:** Each folder shows a proposed type with a confidence and a one-line reason. You confirm once.
- **Test:** The same folder gives the same fingerprint and the same sentences. A reply in the wrong shape is thrown away. A smoothed sentence with an added number is rejected. It works with the model off. No fingerprint field holds a file or folder name. (FR-42 to FR-47)

### MC2: Mascot connected

- **What we do:** A small `now` call on the local API, the real report sentences in the bubble, and greeting and nudge templates by profile.
- **Why now:** It joins the two earlier steps.
- **After this step:** The mascot greets you by name, says which folder you are in with real minutes, and shows that folder's report.
- **Test:** The text matches the report and the activity log, and no file was opened to produce it. (FR-50, FR-51)

### DC1: Collect all the data

- **What we do:** One test script on your PC reads the signals in the catalog (Design Document 5.15): mouse and cursor, scrolling, screen and view, keys (kind and time only), windows and focus, idle and sleep, time, device. It prints counts and timings for two minutes. You run it and send what it printed. It also tests which page you are on with your PDF program.
- **Why now:** The system is built around the data, and only two kinds of data have run on your PC (the Watcher's file data and the window probe).
- **After this step:** A list showing, for every signal, whether it works, is rough, or is not possible.
- **Test:** Each signal printed a believable number during a short session you ran on purpose. (FR-58)

### DC2: Connect the data to the watcher

- **What we do:** Add the working signals to the activity record. The window reading (`front` lines) goes first. Add an off switch per group.
- **After this step:** The record holds the new lines beside the file lines.
- **Test:** With a group switched off, none of its lines are written. (FR-56, FR-59)

### DC3: Feed Algos

- **What we do:** Add the new columns to the table in `symbiote_algos.py` and run it on your real record. This includes the first real run of the habit facts.
- **After this step:** A weekly facts list built from all the data, checked by hand against a real week.
- **Test:** The same record gives the same list. (FR-54, FR-55)

### DC4: Feed Me

- **What we do:** Add the new columns to the fingerprint in `symbiote_me.py` and run it on your real record.
- **After this step:** Habit groups, unusual days and routines that use the new data, or "not enough yet".

### DC5: Meaningful results

- **What we do:** Read what Algos and Me produce for your real week. List what is wrong or useless. Fix the data or the columns first.
- **After this step:** A short list of results you trust, and a list of what to fix. The rest of the plan is built from here.

### S3: Graph and spreading activation

- **What we do:** Build `similar_to` links. Add activation spreading. Print the trace as lines of JSON.
- **Why now:** This is the brain. Links let it find related notes the question never mentions.
- **After this step:** Questions pull in connected notes, and the trace shows exactly which notes lit up and in what order. It works because spreading follows strong links outward from the starting notes.
- **Test:** Spreading scores at least as well as the S2 baseline on the test set, and the trace order is correct. (FR-6, FR-9, FR-10)

### S3b: Connect the viewer and add the windows

- **What we do:** Start a small local API that streams the trace and serves the graph. Point the 3D viewer at it. Add the overlay windows: ask and answer, history, memory log, profile, note inspector, all minimisable.
- **Why now:** Seeing the real brain early exposes wrong behaviour while it is cheap to fix. History also needs stored queries to replay.
- **After this step:** The 3D brain shows your real notes. You ask in a window and the lightning is the real trace. Past questions sit in the history window and replay on the brain.
- **Test:** Every trace message in 7.3 draws correctly, and a replayed question looks the same as the live one. (FR-25, FR-26)

### S4: Event log and watcher

- **What we do:** The watcher, batching, the event log, re-reading changed files, and the lonely-dot-then-links behaviour.
- **Why now:** Memory must follow the folder without re-scanning it, including pushed patches and AI edits.
- **After this step:** Save a note in Obsidian and it flashes in the brain within seconds. A new note appears alone, then gets linked. It works because every change becomes a logged event before memory is touched.
- **Test:** One edited file makes one event. A patch of 20 files makes one batch. Stop the program mid-update and restart: nothing is lost. (FR-19 to FR-21, FR-23)

### S5: Update rules, corrections and tests

- **What we do:** Strengthen, decay, archive, heat, corrections, `prefs`, the journal, snapshots, and automated tests for each formula in 8.3.
- **Why now:** These rules change memory over time, so they must be proven before they are trusted.
- **After this step:** After a week of use, notes you use gather purple in the centre, idle links dim, and a correction fixes the next answer. It works because every use leaves a trace in the numbers.
- **Test:** A unit test for every formula. The fixed test set is not worse after a week of use. (FR-12 to FR-18, FR-24, N-8)

### S6: A second folder

- **What we do:** Place Symbiote in the Downloads folder (names, sizes and dates only) without changing core code.
- **Why now:** Needing to change the core means the design is not universal yet. Better to learn that early.
- **After this step:** The second folder has its own map, memory and brain picture.
- **Test:** Zero core changes. Ten new questions answered correctly.

### S7: Freeze the formats

- **What we do:** Write `docs/SPEC.md` with the tables, event fields, trace messages and formulas.
- **Why now:** Other languages and the viewer need formats that do not shift under them.
- **After this step:** Another program can read `memory.db` using only the spec.
- **Test:** A small reader written outside the core reads notes and links using only `SPEC.md`.

### S8: Local API and hands with approval

- **What we do:** The full API, and safe file actions that always ask first.
- **Why now:** The viewer and any actions need a stable doorway that does not change.
- **After this step:** The viewer does everything through the API. Any action waits for your approval.
- **Test:** An action without approval is refused.

### S9: Online catch-up and first training

- **What we do:** Export corrections and approved answers. A teacher model cleans them. Fine-tune the brain. Compare with the old one on the fixed test set.
- **Why last:** It needs weeks of real corrections, and every earlier step must be solid first.
- **After this step:** Either a tuned model that repeats fewer of your mistakes, or the old one kept because the new one did not win.
- **Test:** The tuned model beats the old one on the fixed test set. (FR-27, FR-28)

# Part E: Training

Training changes how the brain behaves (how it summarises, picks the right note, writes answers). It does not store your files. Memory does that, which is why memory comes first.

**Where.** Your Dell with 16 GB runs the model but is not suited to training. Training starts on a free cloud GPU (Colab or Kaggle). Only folders you approve are uploaded, never photos, finance or ID documents. Your friend’s laptop is an optional alternative if it has an NVIDIA graphics card with enough video memory (roughly 8 GB or more for the 4B model). We confirm the exact needs at S9 because the tools change.

**The routine.**

1. Export examples from `corrections.jsonl` and approved answers, only from folders you approve.
2. A teacher model cleans them. Check its terms before training on its output.
3. Run the fine-tune (Unsloth or Hugging Face `trl`) to make a small add-on, called a LoRA.
4. Load the result into Ollama.
5. Test it against the old model on the fixed test set, which was never trained on.
6. Keep it only if it wins. Otherwise roll back.

The test set has right answers, so the model cannot learn only to please you.

# Part F: Decisions, risks and open items

## Decisions log

| ID | Decision | Reason |
| --- | --- | --- |
| DD-01 | Memory lives outside the model | Models change often. Memory must survive swaps. |
| DD-02 | One database file per place | Moves with the folder, easy to back up, easy to reset |
| DD-03 | SQLite tables, not a graph database | Built into Python, readable from C# and C++, enough for thousands of notes |
| DD-04 | Brute-force vector search first | Thousands of notes need no special database. `sqlite-vec` later if needed. |
| DD-05 | Read-only in version 1 | Trust first. Actions come with approval in S8. |
| DD-06 | Qwen3 4B by default | Fits 16 GB, is faster, and code computes the numbers so a small model is enough. Test 8B later as an upgrade. |
| DD-07 | The trace is the only link to the viewer | The picture can never show something that did not happen |
| DD-08 | Links decay and notes cool separately | A note can be hot while one of its links is idle |
| DD-09 | Big batches add little heat | Bulk syncs would otherwise make everything look important |
| DD-10 | Archive links, never delete | A forgotten link can come back, and nothing is silently lost |
| DD-11 | Training last | It needs real corrections and a solid base |
| DD-12 | Keyword search comes before embeddings | Instant, free, works with no model |
| DD-13 | Summaries are lazy | A 4B model cannot summarise a whole folder in reasonable time |
| DD-14 | Downloads content reading is opt-in per folder | Attachments land there, but trust comes first |
| DD-15 | Extraction runs in a time-limited subprocess with zip checks | One bad file must not stop the daemon |
| DD-16 | The one-tap rating is the learning-outcome signal | Activity is not learning; this is the cheapest honest measure |
| DD-17 | No insight without minimum history and its evidence | Early patterns from a few events mislead |
| DD-18 | Profile types are Generic, School, Projects, Work, Downloads, Images and Video, chosen from a fingerprint and confirmed once | One folder, one meaning, one list of checks |
| DD-19 | Each profile's checks are a fixed list in code; the model only picks the profile | No invented analysis |
| DD-20 | The model gets the fingerprint only and answers in a fixed short line; any other reply is discarded | Small model, short job, cannot ramble |
| DD-21 | Code writes the report sentences; the model may only smooth wording and code checks it | The chat model invented numbers |
| DD-22 | On the profile path the model never reads documents and nothing is summarised | You do not want it. Effect on lazy summaries (DD-13) is an open question |
| DD-23 | The mascot is a viewer in its own `tkinter` process, standard library only; a click opens the brain page; a bubble shows reports | No new install; the study app can feed it later |
| DD-24 | Greetings and nudges are templates; "you are studying X" comes from recorded activity, not file contents; original character only | Instant, honest, no copying |
| DD-25 | Add the front-window reading to the pipeline as `front` lines in the same activity record | Saves cannot show reading, thinking or time in a file; the test on your PC read your VS Code file and other apps correctly |
| DD-26 | The learning layer only reads the activity record; where its multidimensional table is saved (inside `memory.db` or its own file) is not decided | Matches how the prototypes are built; the table is rebuilt from the record on every run today |
| DD-27 | Privacy rules are dropped from all documents. They will be written later as one section of the agreements | Your instruction, 5 Dec 2026 |
| DD-28 | Data first: DC1 collect, DC2 connect to the watcher, DC3 feed Algos, DC4 feed Me, DC5 check the results. Everything else waits | Your focus is the data |
| DD-29 | The key listener keeps only the kind of key and the time, never which letter | A design choice: letters would capture passwords and add nothing about habits |

## Risks

| Risk | What we do about it |
| --- | --- |
| Small-model summaries can be wrong | Corrections, re-reads, and the fixed test set |
| Update rules drift over time | Tests, a reset button, snapshots in `versions/` |
| Answers are too slow on this laptop | Measure in S0 with the 4B model. If it is still too slow, shorten the prompts (code already does the numbers) before changing model. |
| Doing too much at once | Finish S1 to S6 before any training or extra windows |
| Spreadsheets retrieve badly | Rows written with their headers, keyword fusion, figures computed by code |
| Activity is mistaken for learning | The rating is the outcome signal; insights say what they measure |

Open questions are listed in Part A.
