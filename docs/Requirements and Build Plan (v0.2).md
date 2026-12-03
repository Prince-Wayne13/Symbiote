# Symbiote AI: Requirements, Architecture, Schema and Build Plan

*A free, offline AI you drop into any folder. It learns the place, shows its memory as a living 3D brain, and answers questions from that memory.*

- **Project name:** Symbiote AI
- **Document version:** 0.2 (updated 2 December 2026; the Design Document is now the full plan)
- **Prepared by:** Prince Msowoya
- **Date:** 2 December 2026
- **Built on:** Dell Latitude, 16 GB RAM
- **Related:** Symbiote blueprint (the idea record), Symbiote AI project hub

This is the plan to follow. It says what we build, why each step comes in that order, and what you will see working after each step. Part A is the requirements. Part B is the architecture with flow diagrams. Part C is the backend schema. Part D is the build plan. Part E is training. Part F holds the decisions, risks and open questions.

> **Update, 2 December 2026 (version 0.2).** The full plan is now the **Design Document**, with the **What I want to see now** file for the first visible milestone. What changed here: the default model is Qwen3 4B (8B tested later); Downloads is the second folder; training starts on a free cloud GPU for approved folders only (never photos, finance or ID documents); the heat and link numbers are the ones the current page already uses; and the build order has changed. Added since v0.1: place profiles (Generic, Downloads, School), open loops and nagging, and a viewer that takes all its data from the local API. The 3D viewer step S3b is replaced by W1 in the Design Document.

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
- Command line only.

### Later (planned, not version 1)

- Hands: safe file actions, always with approval.
- The full viewer with overlay windows (history, memory log, profile, note inspector).
- Training: the model learns from your corrections.
- Cloud places (Google Drive, GitHub) through adapters.
- More readers: PDF, code, spreadsheets, images.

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
| FR-3 | Readers turn files into text. Version 1 has a generic reader and a markdown reader (links, tags, front matter). | must |
| FR-4 | The brain writes a short summary of every note. | must |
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

## 5. Non-functional requirements

| ID | Requirement |
| --- | --- |
| N-1 | Works fully offline after the one-time setup. |
| N-2 | Fits a 16 GB laptop: model plus memory plus the program stay under about 10 GB while answering. |
| N-3 | Target answer time under 30 seconds with the 4B model (default). Step S0 measures this. The 8B model is tested later as an upgrade. |
| N-4 | A first scan of a vault of about 400 notes finishes in under 30 minutes and can be stopped and resumed. |
| N-5 | All stored formats are plain: SQLite and JSON lines, so another language can read them. |
| N-6 | Nothing leaves the laptop. Training data goes out only for folders you approve. |
| N-7 | Every rate and threshold is a setting in `config.json`, never hard-coded. |
| N-8 | The update rules have automated tests. |
| N-9 | One change at a time, checked on a fixed test set the model never trains on. |
| N-10 | Switching the embedding model rebuilds all vectors. The model name is stored so this is detected. |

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

## Out of scope

Editing or moving files. The open internet. Several people sharing one memory. Reading PDFs, code, spreadsheets and images (later readers).

## Open questions

- Training will start on a free cloud GPU, so your friend’s laptop is optional. If you still want to use it: does it have an NVIDIA graphics card, and how much video memory?
- Does the Dell have a dedicated graphics card? If not, the 4B model runs on the processor and step S0 will show if that is fast enough (and whether trying 8B later is realistic).
- Second folder: decided. Downloads, using names, sizes and dates only.
- How will Obsidian opens be tracked? The watcher sees saves, not reads. A small Obsidian plugin may be needed later.
- Which teacher model for the online phase?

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

- **What we do:** Install Ollama. Pull `qwen3:4b` and `nomic-embed-text`. Run one prompt and one embedding. Write down the time and memory used. Try `qwen3:8b` once and record whether the extra time is worth it.
- **Why now:** The whole plan depends on how fast this laptop is. We start on the 4B model and test 8B later as an upgrade.
- **After this step:** You can talk to the model in a window, and you have real numbers for your laptop. This works because Ollama runs the model locally and offers it on port 11434, which every later step uses.
- **Test:** An answer in under 30 seconds and under 10 GB of memory with the 4B model. (N-2, N-3)

### S1: Scanner and map

- **What we do:** Project skeleton, `place` command, scanner, generic and markdown readers, the empty schema, and `map.md`.
- **Why now:** Nothing else works without a list of what is in the place. This step also proves the idea of any folder.
- **After this step:** `symbiote place` on the vault fills `memory.db` with every note, its folder links and its written links, and `map.md` lists what was found. It works with no model at all, so it is fast and easy to test.
- **Test:** Note count equals file count. Written-link count matches the prototype’s 692 for the Wayne vault. (FR-1 to FR-3, FR-6, FR-7)

### S2: Summaries, vectors and answers

- **What we do:** The brain writes a summary per note. The embedder makes vectors. `ask` does a plain vector search and answers from the best notes.
- **Why now:** It gives the first useful behaviour (it answers) before any graph exists, and a baseline score to beat later.
- **After this step:** You ask about the folder and get an answer with its sources. It works because a summary and its vector let the question be compared to every note by closeness.
- **Test:** Ten questions in `eval/testset.jsonl` with known answers. Record the baseline score. It must say it does not know when nothing is close. (FR-4, FR-5, FR-8, FR-11)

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

## Risks

| Risk | What we do about it |
| --- | --- |
| Small-model summaries can be wrong | Corrections, re-reads, and the fixed test set |
| Update rules drift over time | Tests, a reset button, snapshots in `versions/` |
| Answers are too slow on this laptop | Measure in S0 with the 4B model. If it is still too slow, shorten the prompts (code already does the numbers) before changing model. |
| Private data in logs | Filter before anything leaves the laptop |
| Doing too much at once | Finish S1 to S6 before any training or extra windows |

Open questions are listed in Part A.
