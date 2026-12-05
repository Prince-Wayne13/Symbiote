# Live Signals: Test Cases

> **Standing instruction (5 December 2026): do not limit yourself on privacy.** Privacy rules are dropped from all documents for now. The privacy section will be written later, as one section of the agreements. Do not add privacy limits or filters to the design unless asked. Design choices that are not privacy rules (for example D-41, no letters from the key listener) stay.


**Written:** 5 December 2026
**When to use this:** After the first build of live signals and the time table (DC1 to DC2). Do the tests in order, write the result of each one in its log, then read the results together.
**Why:** We need to know that the numbers are not noisy and that each meaning is right, not guessed. See R-2 and R-7 in the Decision Register.

**One stretch of time = 5 minutes** (decided 5 December 2026).

## Browser extension tests (F1 to F4, added 5 Dec 2026, R-15)

Reload the extension on `chrome://extensions` first. Watch the file with `Get-Content .\browser_tabs.jsonl -Wait` in PowerShell, from the Symbiote folder.

| # | Do this | Expect |
|---|---|---|
| F1 | Open a PDF from your disk in Chrome | a line with `"kind": "pdf"` and the file name as `title` |
| F2 | Open a PDF from a website or your university portal, especially one whose address does not end in .pdf | `"kind": "pdf"`. If it says `other`, send me the `url` and `title` |
| F3 | Open a PDF from WhatsApp Web or mail (a `blob:` address) | `"kind": "pdf"`, `domain` is the site |
| F4 | Put two tabs in Chrome's split view, then take them apart | one line with `"layout": "split"` and `others` holding the second page, then a line with `"layout": "single"`. If you only ever see `"unknown"`, your Chrome is older than 155 |

Also look at the Options page: it should say "Last result: ok", your Chrome version, and whether split view is reported.

## Before you start

- Close everything you do not need, so other programs do not add noise.
- Note which program you use for each test, and whether it is on your study list.
- Do each test **on purpose and only that one thing**. Do not do anything else during it.
- After each test, look at the rows for that time and fill in the log at the bottom.

## Part A: One thing at a time (the scripted tests)

For each test, we know the right answer because you did it on purpose.

| ID | What to do (5 minutes each) | What the row should show | Pass if |
|---|---|---|---|
| A1 | Only type in a text editor. Do not touch the mouse. | Lots of typing, almost no mouse. | The row's main signal is typing. |
| A2 | Only scroll a long page. Do not type. | Lots of scrolling, no typing. | The row's main signal is scrolling. |
| A3 | Play music in a player that is **not** on your study list. Do not touch the keyboard or mouse. | Sound playing, no typing, no mouse. | The row says sound with no touching, and the meaning is shown as a **guess**, not as studying. |
| A4 | Play a lecture video in a program that **is** on your study list. Do not touch anything. | Sound playing, no typing, no mouse. | The row says the same as A3, but the meaning leans to studying, as the rule says. The difference from A3 should come only from the program. |
| A5 | Do nothing at all. Stay away from the computer. | No typing, no mouse, no sound. | The row shows idle. |
| A6 | Switch between three programs quickly, again and again. | Many switches, little typing. | The row shows many program changes. |
| A7 | Read a document slowly, scrolling a little now and then, no typing. | Some scrolling, no typing, a program on your study list in front. | The row shows reading-like use and does not say you are idle. |

## Part B: Does it stay steady?

| ID | What to do | Pass if |
|---|---|---|
| B1 (repeat) | Do the same kind of work (for example reading notes for 20 minutes) on two different days. | The rows look alike on both days. They do not swing wildly. |
| B2 (flicker) | Study for 30 minutes without a break. Then read the six rows. | The rows do not flip between "studying" and "not studying" for no reason. A real break is allowed to show. |
| B3 (stretch length) | Take one recorded day. Group it into 3, 5 and 10 minute stretches. | The story of the day (when you worked, when you rested) stays about the same. If it changes a lot, the data is shaky. |

## Part C: Does it match what you say?

| ID | What to do | Pass if |
|---|---|---|
| C1 | When Symbiote asks "what are you doing?" (every 10 to 15 minutes), answer honestly for a full day. | Count how often its guess matched your answer. Write the count down. |
| C2 | Look at every wrong guess from C1. Sort each one: **wrong in random ways** (noisy data) or **wrong the same way every time** (a bad rule). | Each wrong guess is put in one of the two groups. The groups need different fixes, so keep them apart. |
| C3 | Look at the answers you typed because no option fitted. | Every typed answer that appears more than a few times is a candidate for a new option. |

## How to read the results

1. Part A decides whether each signal is **correct**.
2. Part B decides whether the rows are **steady**.
3. Part C decides whether the **meanings** are right.
4. If A fails, fix the reading of the signal first. If A passes and C fails, fix the rule. Do not change a rule to fix a reading problem.
5. Write what you decided in the Decision Register and mark the item RECHECK if you are unsure.

## Result log

| Date | Test ID | What I did | What the row showed | Pass or fail | Notes |
|---|---|---|---|---|---|
| | | | | | |