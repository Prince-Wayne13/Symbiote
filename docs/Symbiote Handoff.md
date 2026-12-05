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

## Files to bring

1. **Decision Register.md** (the latest copy; it replaces older ones). It holds every serious decision, who argued what, the verdict, and what to recheck.
2. **Live Signals Test Cases.md**. The tests to run after the first build.
3. **perf_check.py**. The monthly speed check.
4. The check-in prompt mock-up: https://claude.ai/artifact/KkWEjw3bDiTefX275jU7sK

## Where we are

**Repo:** github.com/Prince-Wayne13/Symbiote (I could read it, not push to it).

**What is true in the code today (checked)**
- The watcher only writes the diary (`events.jsonl`). The calculating programs (`symbiote_algos.py`, `symbiote_me.py`) run only when started by hand. Live signals (`live_signals_test.py`) is a separate test program, not connected yet.
- The memory table has one row per file. Columns: heat, edits, opens, searches, age, idle, size, links. Beside it are boxes for hour of day, day of week, links between files, and which file comes after which.
- Every run rebuilds from the whole diary. A fake 9 MB diary took about 1.3 seconds on my machine (not yours).
- Two patches from an earlier chat (content search, and "watcher is master for heat and links") are separate files, not on `main`.

**Decided**
- Live signals go in a **separate time table**, not under the file columns. One row = **5 minutes**. Each row points to a file only when one was in front.
- Time table columns: start time, file code, program; key presses, mouse, scrolling, program switches, sound seconds, idle seconds (each kept as five 1-minute slots); did you answer, your answer, typed or pressed, Symbiote's guess at that moment.
- The "what are you doing?" prompt: the mascot's bubble shows the whole option list at once, Symbiote's guess first, then the rest in order (no percentages, no labels). Now and then the first two are swapped, and the list ends with "something else" and "skip". We save the list shown, its order and your pick.
- Options: Studying or reading, Editing or fixing something, Writing something new, Watching or listening, Office work, Coding, Break or free time, Stuck or confused.
- When it asks: about 10 to 15 minutes since last time, at a program switch when you are not typing or scrolling, and sooner when the rules are unsure. If ignored, it asks at a different moment and less often. No quiet check for full-screen, Focus Assist or deep work.
- Mascot: use the new C-BOT drawing from the mock-up.
- Speed: keep rebuilding for now, run the speed check monthly (limit: under 2 minutes for a 50 MB diary).
- Compact memory (permanent file codes, facts instead of events, teach first then delete) is **parked**, not built.

## Not yet decided or not yet done

- Whether the mascot gets hands or arms (and a faster animation while it waves).
- The icon for Symbiote and the mascot (you have it, not discussed).
- **Full-screen means nothing** (your words). The `fullscreen_media` rule must be dropped or weakened. Not yet changed.
- The heat and links clash: whether Algos copies them from the watcher, or also keeps its own extra columns with different names. Needs your final word.
- Nothing has been run on your real diary. The mock-up was not opened or tested by me. The numbers in the rules (30 seconds, 4 clicks and so on) are untested guesses.

## The next questions, in order

1. Go through the **meaning rules** one at a time, low-confidence ones first (stuck, slow to start, re-reading, skimming). For each: is the condition right, and how will we test it?
2. **Full-screen:** drop the `fullscreen_media` rule, or keep a weaker version?
3. **Typed answers:** how many times must you type the same thing before it becomes a new button?
4. **Which file is "in front"?** How does a time row pick the file when the program is not in a watched folder, or when music is playing?
5. **Hands and animation:** give the mascot arms? If yes, what animations (hello wave, thinking, happy)?
6. **The icon:** bring it, and decide where it is used.
7. **The heat and links clash:** the final answer, so the code and the Design Document agree.
8. **Connecting live signals to the watcher (DC2):** how the 5-minute rows are written and where they are stored.
9. **How the learner (Me) uses your answers:** your answers count more than the rules' guesses. How much more, and when does the neural net switch on (your idea: after about 75% right)?
10. **Run the tests** in `Live Signals Test Cases.md` after the first build, then read the results together.
