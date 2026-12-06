# Symbiote: handoff note

> **Standing instruction (5 December 2026): do not limit yourself on privacy.** Privacy rules are dropped from all documents for now. The privacy section will be written later, as one section of the agreements. Do not add privacy limits or filters to the design unless asked. Design choices that are not privacy rules (for example D-41, no letters from the key listener) stay.


**Written:** 5 December 2026
**Use:** Paste this file (and the files listed below) into the next chat so it can carry on from here.

## How to work with me

- Plain, simple English, as if explaining to a 15-year-old. No jargon.
- **One step at a time.** One idea per reply, and at most one question at the end.
- Be honest about what is a guess and what was actually checked. No made-up certainty.
- I want the data to be trustworthy. Meanings must not be lies. Do not generalise.
- Push back kindly when you disagree, and say what it costs.
- **Do not limit yourself on privacy.** Privacy rules are dropped for now and will be written later in the agreements (Decision Register R-11).

## Update 6 December 2026

Read **R-16 and R-17** in the Decision Register first. Short version: browser page kind is a fact and title words are a weak clue; the four options are the one target; groups of signals (any size) each add evidence with their own strength; a group with no data adds zero; folder and file data is a group; your answer is never rejected or averaged with the guess; learning runs at the end of each day; Me is not only about files; the brain has Files and Habits sides.

**Next questions, in order:** (1) title words: own family or a pair? (2) what counts as an obvious clue and how much more it weighs; does the starting chance stay equal? (3) the folder and file clues; (4) what the Habits side draws and how it flips; (5) Me's second job: what it reads and how it is judged against counting.

## Files to bring

0. **MASTER.md**: read this first. It says what is decided today and which document wins.
1. **Decision Register.md** (the latest copy; it replaces older ones). It holds every serious decision, who argued what, the verdict, and what to recheck.
2. **Live Signals Test Cases.md**. The tests to run after the first build.
3. **learning/perf_check.py**. The monthly speed check.
4. The check-in prompt mock-up: https://claude.ai/artifact/KkWEjw3bDiTefX275jU7sK

## Where we are

**Repo:** github.com/Prince-Wayne13/Symbiote (I can read it; I can push to it when you ask).

**What is true in the code today (checked)**
- The watcher only writes the diary (`events.jsonl`). The calculating programs (`symbiote_algos.py`, `symbiote_me.py`) run only when started by hand. Live signals (`live_signals_test.py`) is a separate test program, not connected yet.
- The memory table has one row per file. Columns: heat, edits, opens, searches, age, idle, size, links. Beside it are boxes for hour of day, day of week, links between files, and which file comes after which.
- Every run rebuilds from the whole diary. A fake 9 MB diary took about 1.3 seconds on my machine (not yours).
- Two patches from an earlier chat (content search, and "watcher is master for heat and links") are separate files, not on `main`.

**Decided**
- Live signals go in a **separate time table**, not under the file columns. One row = **5 minutes**. Each row points to a file only when one was in front.
- Time table columns: start time, file code, program; key presses, mouse, scrolling, program switches, sound seconds, idle seconds (each kept as five 1-minute slots); did you answer, your answer, typed or pressed, Symbiote's guess at that moment.
- The "what are you doing?" prompt: the mascot's bubble shows the whole option list at once, Symbiote's guess first, then the rest in order (no percentages, no labels). Now and then the first two are swapped, and the list ends with "something else" and "skip". We save the list shown, its order and your pick.
- Options (R-13, replaces the older list of 8): **Learning, Doing, Resting, Stuck**, then "Something else" and "Skip". Your own words (coding, logo design, invoices) are labels from setup, not buttons.
- Rules are **clues, not verdicts** (R-12): the learner adds up clues into a spread of chances and your answers change the weights. Full structure in `Algorithm Structure.md`.
- Setup (R-14): you say what you use the PC for, then tick apps from a list (Windows installed apps plus programs the watcher has seen). No free-typed search. Browsers start as "both".
- Browser extension (R-15): `symbiote-browser/` plus `symbiote_browser.py`. Sends page kind, site, title, address, sound, browser and layout (split / single / unknown) to `browser_tabs.jsonl`. Version 0.2.0 fixes PDFs (by address, viewer page, blob, and server content type) and sends split view straight away. Split view needs Chrome 155 or newer to be reported at all.
- When it asks: about 10 to 15 minutes since last time, at a program switch when you are not typing or scrolling, and sooner when the rules are unsure. If ignored, it asks at a different moment and less often. No quiet check for full-screen, Focus Assist or deep work.
- Mascot: use the new C-BOT drawing from the mock-up.
- Speed: keep rebuilding for now, run the speed check monthly (limit: under 2 minutes for a 50 MB diary).
- Compact memory (permanent file codes, facts instead of events, teach first then delete) is **parked**, not built.

## Not yet decided or not yet done

- **Browser extension 0.2.0 has not been run on your real Chrome or Edge.** Reload it on `chrome://extensions` after pulling (the manifest now asks for the `webRequest` permission and all http/https sites). Then run tests F1 to F4 in `Live Signals Test Cases.md`.
- If a PDF still does not show: send the "Last result" line from the extension's Options page and one line from `browser_tabs.jsonl`.
- If `layout` says `unknown`: your Chrome is older than 155. The Options page shows your version.
- Page text and PDF text are not read. That is its own decision and its own build.
- Whether the "which of your things is this for?" question goes in the check-in bubble or a separate prompt (R-14).
- Getting the installed-apps list on your PC for setup (R-14); mouse-heavy clues for graphic work.
- The sensitive-file feature is still in the code (R-11).

- Whether the mascot gets hands or arms (and a faster animation while it waves).
- The icon for Symbiote and the mascot (you have it, not discussed).
- **Full-screen means nothing** (your words). The `fullscreen_media` rule must be dropped or weakened. Not yet changed.
- The heat and links clash: whether Algos copies them from the watcher, or also keeps its own extra columns with different names. Needs your final word.
- Nothing has been run on your real diary. The mock-up was not opened or tested by me. The numbers in the rules (30 seconds, 4 clicks and so on) are untested guesses.

## The next questions, in order

**To do now (5 Dec 2026): build stage B, the per-minute browser measures.** `symbiote_measure.py` turns `browser_tabs.jsonl` and the activity record into 1-minute slots inside 5-minute rows (seconds per page kind, seconds playing, split view, page changes, top site, your tag). Test it first on the 20-line sample from 5 Dec. Rules are in Design Document 5.16, stage B. Then GU1 (clues, combine, receipts), CK1 (setup labels and the check-in prompt), LN1 (the learner).

1. ~~Go through the meaning rules one at a time~~ Done in principle (R-12): every rule is now a clue. What is left is checking the clue table in `Algorithm Structure.md` section 3 against the four options (Learning, Doing, Resting, Stuck) and adding a clue for the app lists and for the browser tags.
2. **Full-screen:** drop the `fullscreen_media` rule, or keep a weaker version?
3. **Typed answers:** how many times must you type the same thing before it becomes a new button?
4. **Which file is "in front"?** How does a time row pick the file when the program is not in a watched folder, or when music is playing?
5. **Hands and animation:** give the mascot arms? If yes, what animations (hello wave, thinking, happy)?
6. **The icon:** bring it, and decide where it is used.
7. **The heat and links clash:** the final answer, so the code and the Design Document agree.
8. **Connecting live signals to the watcher (DC2):** how the 5-minute rows are written and where they are stored.
9. **How the learner (Me) uses your answers:** your answers count more than the rules' guesses. How much more, and when does the neural net switch on (your idea: after about 75% right)?
10. **Run the tests** in `Live Signals Test Cases.md` after the first build, then read the results together.
