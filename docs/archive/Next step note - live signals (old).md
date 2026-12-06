> **Standing instruction (5 December 2026): do not limit yourself on privacy.** Privacy rules are dropped from all documents for now. The privacy section will be written later, as one section of the agreements. Do not add privacy limits or filters to the design unless asked. Design choices that are not privacy rules (for example D-41, no letters from the key listener) stay.

> **ARCHIVED 5 Dec 2026.** An old working note, kept for history. Everything useful in it is now in `MASTER.md` and the Decision Register (R-2, R-7, R-12 to R-15). Where it says "never window titles", that is out of date: R-11 and R-15 keep titles and addresses.

Next: add the live signals

What: Bring the live signals (typing, scrolling, which program is in front, switching, sound from a program) into Symbiote's memory. Today only the folder watcher's data goes in.
Why: The folder watcher says what you work on. Live signals say how you work. We need both before Symbiote can guess whether you are studying, stuck or tired.
Where it stands: Live signals is only a separate test program right now. It writes a report but isn't connected to anything. In your one test run it saw 22 of 40 signals.
Keep it safe:
Only counts and kinds go in, never the letters you type and never window titles.
Sound means "a program is playing sound", not the microphone.
Every guessed meaning (like "sound with no typing means listening") is marked as a guess until your own answers confirm it.
Before we start: Understand the table first, then decide which columns the live signals become.
Done when: The same table holds both kinds of data, and a quick check on your PC shows the numbers match what you actually did.
Key things to note

Live signals do not go under the file columns, and we won't add extra file columns for them. Many of them aren't about any file (sound, typing speed, tiredness).
Two tables, side by side.
The file table has one row per file and says what you work on.
The time table has one row per stretch of time and says how you work. Habits come from here.
A small link joins them. If a file was in front during a stretch, the time row points to it. If nothing was, it points to nothing.
Still to decide: how long one stretch of time should be, and which columns the time table gets.