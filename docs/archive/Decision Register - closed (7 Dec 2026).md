# Decision Register: closed entries (archived 7 December 2026)

Decided and built, nothing left to recheck, or replaced by a later decision. Not current: if this disagrees with `../Decision Register.md` or `../MASTER.md`, this is wrong. Kept so the reasons are not lost.

### R-1: When do the calculating programs run?
- **Now (R-22, 7 Dec 2026):** the watcher runs measure, learn and guess once a day.
- **Verdict (FACT):** Only when you start them by hand. The watcher only writes the diary. It never starts them.
- **Touches:** `symbiote_watch.py`, `symbiote_algos.py`, DC2 and DC3.

### R-7: Which meanings are only guesses?
- **Now:** designed and built (R-10 to R-14).
- **Raised by you:** Sound with no typing or mouse could be music, not studying.
- **Facts from the code:** Live signals does not use the microphone. It asks Windows which program is playing sound. "Sound with no touching" is marked in the code as a medium-confidence guess, and counts as studying only if the program is on your study list.
- **Verdict (OPEN):** Every guessed meaning must be labelled as a guess until your own answers confirm it. Your wish: ask "what are you doing?" every 10 to 15 minutes with tappable options plus a typed answer, and use the answers to check and train. Not yet designed.
- **Recheck:** After the first real live signals run (DC1).

### R-9: The mascot's look
- **Verdict (DECIDED, 5 Dec 2026):** Use the new C-BOT drawing from the check-in mock-up instead of the old one. The wording of the options is fine as it is.
- **OPEN:** Whether it gets hands or arms, so it can wave hello and do other animations. Its animation speed (5 frames a second by default in `symbiote_mascot.py`) would make a wave look jerky unless it speeds up while waving.
- **LATER:** An icon for Symbiote and the mascot, which you already have. Not discussed yet.
- **Touches:** `symbiote_mascot.py`, the `assets` folder.

### R-11: Privacy rules dropped
- **Now (R-20, 7 Dec 2026):** the code items below are switched off.
- **You said (5 Dec 2026):** Drop privacy rules entirely from all documents. They will be reviewed later, and the full privacy section (what data not to get, what not to save and why, what not to export) will be written once, in the agreements.
- **Verdict (DECIDED):** All privacy rules are removed from the documents. Each document starts with the standing line "do not limit yourself on privacy". Safety rules that are not privacy (the API only on this PC with a token, writes only inside `_symbiote/`, path checks) stay.
- **Still in the code, not yet changed:** the name rules that mark files as sensitive and never open them (`symbiote_watch.py`, `symbiote_algos.py`, their tests and the schema columns), and the window reader that drops titles of non-editor programs. The documents no longer require these. Whether to switch them off in the code is OPEN.
- **Kept on purpose:** D-41 (the key listener never records which letter). It is a design choice, not a privacy rule.
- **Touches:** every document in `docs/`; the browser tag receiver (now keeps title and address).

### R-14: Setup lists what you use the PC for, and which apps
- **You said (5 Dec 2026):** Setup should ask what you use your PC for, then which apps you use for each thing; when a program name arrives from the signals it is matched to that list. Searching by typing could do the wrong thing, so let Windows list the apps and you choose. Other people study in Edge, so browsers need a proper fix.
- **Verdict (DECIDED):**
  1. Setup asks what you use the PC for, in your own words (these are the labels in R-13).
  2. For each label you tick apps from a **list**, never free typing. The list is the apps Windows reports as installed plus the programs the watcher has actually seen running (most used first). Typing only filters the list. Nothing is fuzzy-matched.
  3. A program on a label's list becomes one more clue ("this app belongs to this thing you do"). A program on two labels starts with equal weight for each; your answers shift it. The list is a hint, not a rule.
  4. Chrome, Edge, Firefox and Brave count as one browser group. A browser starts as "both" (leans neither way). The browser extension (R-15) supplies the real clue.
  5. Setup stays editable. When a program keeps showing up and is on no list, it asks once "which of your things is this for?".
- **DECIDED (R-19, 6 Dec 2026):** that question lives inside the normal check-in bubble, as a second row after your first tap.
- **Built later (SH3, `symbiote_apps.py`):** the list is the Windows Start Menu and App Paths plus programs the watcher has seen; used on your PC.
- **Built later:** the `mouse_heavy` clue (drags and pixels); pen use is not measured separately.

### R-19: Labels are choices in the same check-in bubble; Doing means making things (6 Dec 2026)
- **You said:** Put "which of your things is this for?" in the same bubble (option 1). At setup, explain each option clearly. Subdivide the answer into your own options (studying, work and so on) plus "Other". Studying stays under Learning (your answer "A").
- **Verdict (DECIDED):**
  1. **Two taps at most.** First tap: Learning, Doing, Resting or Stuck (R-13). If you have labels of that kind, a second row of buttons appears in the same bubble: your labels of that kind, then "Other". If you have none of that kind, there is no second row and the answer is saved as it is.
  2. **Every label has a kind.** At setup each label is placed under Learning, Doing, Resting or Stuck. Learning = taking something in (studying, reading, lectures, revision). Doing = making or finishing something (work, invoices, logo design, coding). The same kind decides which apps count as that kind (R-14, clue `app_label`).
  3. **Setup explains each option** in plain words with examples before you write your labels. The words for the four options do not change.
  4. **The second tap may be skipped.** If you ignore the second row, the first tap still counts as your answer; the label is saved as "no label". Only a missing first tap is an ignored bubble (R-10).
  5. **"Other"** saves the pick without a label and counts toward the question "which of your things is this for?" for later setup suggestions.
- **Supersedes:** R-13 "Your own words ... are not buttons. The prompt stays one tap" and the OPEN item in R-14 about where the label question lives.
- **Risk:** a busier bubble may be ignored more often (R-10 asks less after ignores). **Recheck** after the first week: count first-tap answers against ignored bubbles, and how often the second row is skipped.
- **Touches:** `learning/symbiote_checkin.py` (new), the mascot bubble (not built yet), the setup page (not built yet), MASTER section 3.

### R-20: The sensitive-file feature is removed (7 Dec 2026)
- **You said:** "0.4 sensitive drop."
- **Verdict (DECIDED, built):** No file is treated differently because of its name: it is shown, searched, read (if it is a note) and compared for duplicates like any other. The Downloads profile still reads no file text. The old window probe that dropped titles moved to `legacy/` (the live reader already kept all titles).
- **Cost, said plainly:** names such as "passport scan" or "bank statement" now appear on screen. This matters once other people test it (agreement text, SH8).

### R-22: The loop runs itself, and a guess is only about now (7 Dec 2026)
- **Found:** nothing ran measure, guess or learn unless started by hand; the check-in ignored what had been learned; on 7 Dec it showed a guess made from data 14 hours old.
- **Verdict (built; my choice, change if wrong):** the watcher runs the loop once a day. The guess and the learning both use the 5 full minutes before the question. No data there means no guess.
- **Cost:** an answer given with no data recorded just before it teaches nothing.

### R-23: Setup asks the three blockers (7 Dec 2026)
- **You said:** the setup page should ask them, so no one has to answer in chat.
- **Verdict (DECIDED, built):** study folders (path or folder name), the PDF program (or the browser), and how fast answers change Symbiote (slow, normal, fast = 1.5, 3, 6 votes). All optional. This closes B-9 and the "what counts as study" and "PDF program" items for each tester separately.
