# Symbiote: Emergent Pipeline (v0.2, 2026-12-04)

**What this is:** the order of work after S0, split into two tracks that run at the same time. Track A is code (no model needed). Track B is the model (you, in parallel). They meet at marked join points.

**Why "emergent":** the first plan was built around asking questions. Your real aim is different: Symbiote learns your study and work habits and shows them back to you. So the pipeline grows from the data Symbiote already collects, not from a chat window.

> **Update, 2026-12-04 (v0.2).** Three prototypes now exist beside the watcher: `symbiote_algos.py` (memory: the activity record turned into a multidimensional table and the weekly facts list), `symbiote_me.py` (learns you: small learning programs on your own history) and `window_probe.py` (which allowed editor file is in front, and for how long). They meet the rest only through the activity record (`events.jsonl`). The watcher does not call them yet, they have not been run on your real history, and nothing in this pipeline was removed. Stage 3 below is what Algos is meant to cover; stage 3b is new. Steps LP1 and FW1 are added to Track A. See Design Document 5.14.

## The one rule

**Code makes the facts. The model only puts them into words.**
The model does not judge you, diagnose anything, or give health, finance or career advice. It words facts the code computed, and it summarises content you saved yourself, with the source shown. (This is design rule D-6, extended.)

## The data flow

| # | Stage | What happens | Model? | Status |
|---|---|---|---|---|
| 1 | **Watch** | Folders are watched. Edits, opens, heat, links, open loops and Downloads reports are recorded. | No | Built (milestone 1) |
| 1b | **Front window** | Which allowed editor file is in front of you, and for how long, idle time left out. Written to the same record as `front` lines. | No | Tested on your PC (read VS Code, Chrome, Task Manager, PowerShell); not connected |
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
| LP1 | **First real run of the learning layer.** Run Algos and Me on your real record; compare with what you did for one week; list what they get wrong. | A readout you have checked by hand, and your list of mistakes. | A2, A3 prototypes |
| FW1 | **Front-window reading in the pipeline.** Write `front` lines to the record; add seconds-in-front to Algos and Me; add the off switch. | Time per file appears in the facts list, idle time left out. Scrolling in a PDF stays invisible. | LP1 |
| A4 | **S2b: embeddings and hybrid search.** | A changed slide re-embeds one chunk. | A1, model B2 |
| A5 | **W1: weekly reflection job.** Builds the facts block, asks the model to word it, runs the check, saves the note. | A note appears; a made-up number is blocked. | A3, join J2 |
| A6 | **W2: lazy summaries.** Only for files that are hot, often opened together, or clicked. | Unopened files get an outline, not a summary. | A1, join J3 |
| A7 | **W3: flashcards and quiz questions** from summarised study files. | Questions cite the source passage. | A6 |
| A8 | **V1: viewer panels** for reflection and summaries. | You can read them in the page. | A5 |
| A9 | **C1: chat window,** answering only from the facts and passages given. Last. | Passages show first, written answer after. | A1, A4 |

## Track B: the model (you, at the same time)

| Step | What you do | Done when |
|---|---|---|
| B1 | Plug in, set Windows to **Best performance**, close other apps. Re-run `python s0_measure.py`. | New `s0_results.json` saved. |
| B2 | Pull and test the non-thinking build: `ollama pull qwen3:4b-instruct-2507-q4_K_M`, then `python s0_measure.py --no-pull --model qwen3:4b-instruct-2507-q4_K_M --words 600`. If the pull fails, try the `q8_0` tag. | No thinking text in the reply. Real-question time recorded. |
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

## Safety rules that carry over

- Sensitive-named files are never opened, never sent to the model, never exported.
- The model only gets data the profile marks as shareable.
- Everything stays on your machine (`~/.symbiote`). Nothing is changed, moved or deleted inside your folders.
- Health, finance and career: the model never gives verdicts. It words your own facts, or summarises material you saved, and shows the source.

## Decisions for you

1. **What counts as "study"?** Opening or editing a file in which folders? Without this, the habit facts mean nothing.
2. **Reflection rhythm:** weekly, daily, or both?
3. **Chat wait limit:** how long will you wait for a written answer?
4. **Downloads:** read its files too, or keep it to reports only? (Off by default.)
5. **Which habits are off limits** to track? Everything stays local, but you choose.
6. **Where is the multidimensional table saved?** Rebuilt from the record on every run today and saved nowhere. Inside `memory.db` later, in its own small file, or not saved: not decided.
7. **Which heat and links are the master**, the watcher's or Algos' own? Not decided.
8. **How much of the front-window reading is on?** Which editors, and the off switch.

## Honest limits

- **Not promised:** "20% more productive". If it happens, it comes from seeing your own pattern and making small changes. The model does not create it.
- **Habit facts depend on opens being detected correctly.** You report that Symbiote is noticing what you open on your real machine, so the Windows recent-files reader works in practice. It has not been measured: A2 should still compare the facts with what you actually did for one week, to catch missed or doubled opens.
- **Model results so far:** only `qwen3:4b` (the thinking build) has been measured on your machine: about 17 tokens/s reading, 2.5 to 4.4 tokens/s writing, CPU only (i5-6300U, no usable GPU). Everything about 1.7B, the non-thinking build, and other families is untested.
- **Design documents were updated on 2026-12-04** for the learning layer and the front-window reading (Design Document 1.4, Build Plan 0.5). Stage 5 (reflection and flashcards) and the new time limits are still not written into them.

- **Learning layer limits:** groups are rough on small data. Unusual days need about 14 days of events. Routines need a few dozen opens. The chooser stays the plain heat ranking until about 20 outcomes. All tests so far used a made-up student.
- **Front window limits:** a window title shows the app and file name only. Scrolling, reading and thinking leave no mark except time with the file in front. Only VS Code's title format has been seen on your machine.

## Parked (not now)

- **Local API for passing data between parts.** The Build Plan already has this as S8 (local API, with hands needing approval). Parked until Track A reaches the viewer panels. If something needs data sooner, it reads it from the daemon's existing local interface rather than a new one.
