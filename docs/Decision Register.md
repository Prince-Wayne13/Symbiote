# Decision Register: storage, live signals and speed

**Started:** 5 December 2026
**Why this file exists:** The other documents keep growing and may start to disagree with each other. This file keeps one short line per serious question: what was proposed, what was argued, and what we decided. If a document and this file disagree, fix both on the same day.

## How to read the status

| Status | Meaning |
|---|---|
| FACT | Checked in the code. Not an opinion. |
| DECIDED | Agreed. Build it this way. |
| PARKED | Direction agreed, but we build it later. |
| RECHECK | Decided for now. Look at it again on the date given, with real numbers. |
| OPEN | Raised but not decided yet. |

## Recheck list (look here first)

| When | What to recheck | Item |
|---|---|---|
| Every month | Run `perf_check.py` on the real diary and add a line to the speed log below | R-4 |
| After DC5 (real week of data) | Do the "links" box and the "what comes after what" box both help? | R-3 |
| After DC1 (first real live signals run) | Which signals really showed up, and does each meaning match what you did? Run the tests in `Live Signals Test Cases.md`. | R-7 |
| After DC1 (first real live signals run) | Is 5 minutes the right length for one row? (test B3) | R-2 |
| When the diary passes 50 MB, or the speed check says TOO SLOW | Time to build the compact memory | R-4, R-5 |
| Before any saving of notes is built | Read the safety list in R-6 | R-6 |

## The register

### R-1: When do the calculating programs run?
- **Verdict (FACT):** Only when you start them by hand. The watcher only writes the diary. It never starts them.
- **Touches:** `symbiote_watch.py`, `symbiote_algos.py`, DC2 and DC3.

### R-2: Where do live signals go?
- **Proposed:** Add them under the file table or as extra file columns.
- **You argued:** Many signals are not about any file, and they are also needed for habits.
- **Verdict (DECIDED):** Two tables side by side. The **file table** has one row per file. The **time table** has one row per stretch of time and holds how you work. A time row points to a file only when one was in front, and to nothing otherwise.
- **Stretch length (DECIDED, 5 Dec 2026):** One row covers 5 minutes. Recheck after the first real live signals run (DC1) with test B3 in `Live Signals Test Cases.md`.
- **Time table columns agreed so far (5 Dec 2026):**
  - Group 1, when and where: start time, file code (empty when no file was in front), program name.
  - Group 2, how you used the computer: key presses (kind of key only), mouse moves and clicks, scrolling, program switches, sound seconds, idle seconds.
  - **Per-minute slots (DECIDED):** each group 2 number is kept as five 1-minute slots inside the 5-minute row, so the order inside a row is not lost. Recent weeks keep the slots.
  - **Proposed, not yet confirmed:** a small count of "which activity came after which" for the long run, and squashing old rows back to one total per 5 minutes.
  - Group 3, your own answers (agreed 5 Dec 2026): did you answer (yes or no), your answer, whether it was typed or pressed, and Symbiote's guess at that moment (saved as it was, even if the rules change later). One answer covers two or three rows, and those rows are marked "covered by an answer".
- **Question prompt, when it asks (DECIDED, 5 Dec 2026):** A mix. It asks on a timer every 10 to 15 minutes, but waits for a gap (a pause or a program switch) before it appears, and it asks sooner when the rules are unsure. Reason: a timer alone gives a fair sample of the whole day. Asking only about unsure cases would make the "how often is it right?" test unfair.
- **Question prompt, what it shows (DECIDED, 5 Dec 2026):** First what Symbiote thinks you are doing, then the other options in order of likelihood, most likely first, so you can see how well it is doing before you answer. The whole list is shown at once, with no labels and no "more options" step. It appears as a bubble from the mascot (C-BOT), in the mascot's own look. Every option has the same look, so the guess is not highlighted. Mock-up: "Symbiote check-in prompt" (3 screens became 2: the list and the typed answer).
- **Question prompt, protections (DECIDED, 5 Dec 2026):**
  1. Save the list it showed, in what order, whether the first two were swapped, and what you picked, so we can count how often the top guess was right.
  2. Now and then swap the first two options. The order still means "more likely first", but the top guess may show up as number two. This checks whether position alone steers your answer.
  3. Show the order only, never percentages, until tests show its percentages are honest.
  4. Always end the list with "something else" (you type) and "skip".
- **Limit of the swap check:** it only tests position between the top two. It cannot tell whether seeing a guess at all steers you. Recheck after the first real day of answers (test C1 and C2).
- **Still OPEN inside this:** the list of options, and any other columns.
- **Tests:** `Live Signals Test Cases.md` holds the tests to run after the first build.
- **Touches:** Design Document (data catalog, 5.15), Emergent Pipeline (DC2 to DC4).

### R-3: Are the "links" box and the "what comes after what" box the same thing?
- **Proposed:** They overlap but are not the same. Links ignore order and fade. The other box keeps order.
- **You asked:** Are they redundant?
- **Verdict (RECHECK):** Keep both for now. After real data, test whether the links box adds anything. If it does not, drop it.

### R-4: Rebuild from the whole diary every time, or save the notes?
- **Proposed:** Save the notes and read only the new lines.
- **You argued:** What matters is that it stays fast and small however many years pass. Your limit: rebuilding a 50 MB diary is fine if it takes under 2 minutes.
- **Measured (5 Dec 2026, on my machine, fake diary of 100,000 events over 2,000 files, 9.4 MB):** reading 0.8 s, rebuilding 0.5 s. A 50 MB diary would be about 7 s. Real files and your PC will differ.
- **Verdict (RECHECK monthly):** Keep rebuilding for now. Run the speed check every month. If read plus rebuild passes 120 s, do R-5.
- **Warning:** The test that checks "how well does it guess the next file" rebuilds many times, so it is much slower than a normal run. That is a known cost, not a bug.

### R-5: The compact memory (PARKED)
- **Proposed:** Save the notes and add only new events.
- **You argued, and we agreed on the direction:**
  - Every file gets a permanent code number. Its name is written once in one list.
  - A deleted file keeps its row, marked "gone". A new file gets a new row. A rename changes the name in that one list only.
  - Keep the facts (counts, times), not the raw events. Facts, never guesses.
  - Each file keeps small totals plus a short list of recent notes (a few weeks). Old notes are folded into the totals and then deleted.
  - Teach first, delete second: Me learns from an event before its note can be deleted.
  - Keep only the strongest links in the two big grids.
  - Back up online as several dated copies (not one copy that gets overwritten), locked so only you can open them.
- **Size estimate for one year (rough, rounded up):** about 25 MB, so plan for 50 MB. The two big grids would be the real danger if every file were linked to every other file.
- **Verdict (PARKED):** Build it when R-4 says it is needed.

### R-6: What can go quietly wrong once notes are saved?
Remember these before building R-5.
- A saved fading number (heat, links) must be cooled down for the time that passed before new events are added.
- The bookmark of "read up to here" can be off by one, so one event is counted twice.
- A rename must not create a second row for the same file.
- A power cut during saving can leave half a file. Write to a new file first, then swap.
- A hand-edited diary breaks the bookmark.
- Changing a rule (for example how fast heat fades) makes the saved notes out of date. Save a rules version and rebuild once when it changes.
- A wrong lesson learnt by Me stays even after the note is deleted. Check Me against the recent notes before they go.
- Do a full rebuild now and then and compare it with the saved version.

### R-7: Which meanings are only guesses?
- **Raised by you:** Sound with no typing or mouse could be music, not studying.
- **Facts from the code:** Live signals does not use the microphone. It asks Windows which program is playing sound. "Sound with no touching" is marked in the code as a medium-confidence guess, and counts as studying only if the program is on your study list.
- **Verdict (OPEN):** Every guessed meaning must be labelled as a guess until your own answers confirm it. Your wish: ask "what are you doing?" every 10 to 15 minutes with tappable options plus a typed answer, and use the answers to check and train. Not yet designed.
- **Recheck:** After the first real live signals run (DC1).

### R-8: Heat and links calculated in two places
- **From the earlier chat:** The watcher and Algos each computed heat and links, with different numbers. A patch made Algos copy them from the watcher, and a plan was raised to let Algos also keep its own extra columns with different names.
- **Verdict (OPEN):** Your final word is still needed. The patches are separate files and are not part of `main`. The design document on `main` does not yet record the decision, so the code and the documents may disagree until that is settled.
- **Touches:** `symbiote_algos.py`, `symbiote_watch.py`, Design Document.

### R-9: The mascot's look
- **Verdict (DECIDED, 5 Dec 2026):** Use the new C-BOT drawing from the check-in mock-up instead of the old one. The wording of the options is fine as it is.
- **OPEN:** Whether it gets hands or arms, so it can wave hello and do other animations. Its animation speed (5 frames a second by default in `symbiote_mascot.py`) would make a wave look jerky unless it speeds up while waving.
- **LATER:** An icon for Symbiote and the mascot, which you already have. Not discussed yet.
- **Touches:** `symbiote_mascot.py`, the `assets` folder.

### R-10: When the mascot decides to ask
- **Verdict (DECIDED, 5 Dec 2026):** Three checks, all must say yes:
  1. Enough time has passed (about 10 to 15 minutes since the last question).
  2. It is a good moment: you just switched to another program and you are not scrolling or typing.
  3. It is worth asking: if the rules are unsure what you are doing, it can ask sooner.
- **Dropped on purpose:** The "quiet in full-screen, Focus Assist or deep focus" check. You said pressing a button is fine even in deep work. Risk to remember: it can appear over a full-screen video or a presentation. Easy to add back later as a setting.
- **If you ignore it:** The bubble goes away after about a minute and is saved as "no answer". The next ask comes at a different kind of moment, the next program switch with no typing or scrolling, not the same moment again. After several ignores in a row, it asks less often.
- **Numbers are guesses:** How long a pause counts, how long to wait, how many ignores. Tune them on real days.
- **Recheck:** After the first real day of answers, count how many were ignored and at what moments.
- **Full-screen (OPEN, 5 Dec 2026):** You said full-screen does not mean anything. The `fullscreen_media` rule (30+ s full-screen = video, game or presentation, no nudges, not idle) should be dropped or weakened. Not yet changed in the rules file.
- **Possible clash:** `symbiote_meaning_rules.md` says nudges are held during deep focus (deep_focus), Focus Assist (focus_assist) and full-screen media (fullscreen_media). Those rules are about nudges. The check-in question is not a nudge, so it is allowed through. Say so in that file so the two documents do not read as contradicting each other.

### R-11: Privacy rules dropped
- **You said (5 Dec 2026):** Drop privacy rules entirely from all documents. They will be reviewed later, and the full privacy section (what data not to get, what not to save and why, what not to export) will be written once, in the agreements.
- **Verdict (DECIDED):** All privacy rules are removed from the documents. Each document starts with the standing line "do not limit yourself on privacy". Safety rules that are not privacy (the API only on this PC with a token, writes only inside `_symbiote/`, path checks) stay.
- **Still in the code, not yet changed:** the name rules that mark files as sensitive and never open them (`symbiote_watch.py`, `symbiote_algos.py`, their tests and the schema columns), and the window reader that drops titles of non-editor programs. The documents no longer require these. Whether to switch them off in the code is OPEN.
- **Kept on purpose:** D-41 (the key listener never records which letter). It is a design choice, not a privacy rule.
- **Touches:** every document in `docs/`; the browser tag receiver (now keeps title and address).

## Monthly speed log

Run `python perf_check.py path/to/events.jsonl` from your Symbiote folder and paste the line it prints here. The limit is 120 s for read plus rebuild.

| Date | Events | Diary size (MB) | Read (s) | Rebuild (s) | Total (s) | Result |
|---|---|---|---|---|---|---|
| 2026-12-05 | 100000 | 9.4 | 0.8 | 0.5 | 1.3 | OK (fake diary, my machine, not yours) |