# Decision Register

**Started:** 5 December 2026. **Cleaned:** 7 December 2026.
**Why this file exists:** one entry per serious question: what was proposed, what was argued, what we decided. If a document and this file disagree, fix both on the same day. Decisions that are decided, built and have nothing left to recheck were moved to `archive/Decision Register - closed (7 Dec 2026).md`; the index below says where each one went.

## How to read the status

| Status | Meaning |
|---|---|
| FACT | Checked in the code. Not an opinion. |
| DECIDED | Agreed. Build it this way. |
| PARKED | Direction agreed, but we build it later. |
| RECHECK | Decided for now. Look at it again on the date given, with real numbers. |
| OPEN | Raised but not decided yet. |

## Index (every R number, one line)

| R | Topic | Status | Where |
|---|---|---|---|
| R-1 | When the calculating programs run | closed: now R-22, the watcher runs the daily loop | archive |
| R-2 | Where live signals go (file table, time table, check-in prompt) | DECIDED, built; recheck 5-minute length | here |
| R-3 | Links box vs "what comes after what" box | RECHECK after a real week | here |
| R-4 | Rebuild from the whole diary or save notes | RECHECK monthly | here |
| R-5 | Compact memory | PARKED | here |
| R-6 | What can go wrong once notes are saved | warnings for R-5 | here |
| R-7 | Which meanings are guesses | closed: answered by R-10 to R-14, R-17 | archive |
| R-8 | Heat and links calculated in two places | **OPEN, needs your word** | here |
| R-9 | The mascot's look (C-BOT, with hands) | closed, built | archive |
| R-10 | When the mascot asks | DECIDED, built; recheck after first day | here |
| R-11 | Privacy rules dropped | closed: code part removed by R-20; standing line stays | archive |
| R-12 | Clues, not verdicts | DECIDED, built; recheck after a week | here |
| R-13 | Four options | DECIDED, built; recheck after a week | here |
| R-14 | Setup lists the PC's uses and apps | closed, built (list = Windows Start Menu and App Paths plus programs the watcher has seen) | archive |
| R-15 | Browser extension | DECIDED, built; recheck on real Chrome | here |
| R-16 | Page kind is a fact, title words a clue | DECIDED, built (title words own family) | here |
| R-17 | Unequal clues, answers never rejected, two-sided brain | DECIDED direction; **brain page Habits side OPEN** | here |
| R-18 | Keep the word list now, score later, save what is needed | DECIDED, built | here |
| R-19 | Labels are a second row in the same bubble | closed, built; recheck is in the list below | archive |
| R-20 | Sensitive-file feature removed | closed, built | archive |
| R-21 | A labelled answer counts more | DECIDED, built; recheck B-14 | here |
| R-22 | The loop runs itself; a guess is only about now | closed, built | archive |
| R-23 | Setup asks study folders, PDF program, answer speed | closed, built | archive |
| R-24 | Your own page tag counts when it matches a setup label | DECIDED, built; my choice | here |

## Recheck list (look here first)

| When | What to recheck | Item |
|---|---|---|
| Every month | Run `learning/perf_check.py` on the real diary and add a line to the speed log below | R-4 |
| After the first real week | Do the "links" box and the "what comes after what" box both help? | R-3 |
| After the first real week | Is 5 minutes the right length for one row? (test B3 in `archive/Live Signals Test Cases.md`) | R-2 |
| When the diary passes 50 MB, or the speed check says TOO SLOW | Time to build the compact memory | R-4, R-5 |
| Before any saving of notes is built | Read the safety list in R-6 | R-6 |
| After the first week of answers | Are clues-not-verdicts working? Clues that are really one event? "Stuck" with too few answers? | R-12 |
| After the first week of answers | Do Learning / Doing / Resting / Stuck fit? Is "Doing" too flat? | R-13 |
| After the first week of answers | Count first-tap answers against ignored bubbles, and how often the second (label) row is skipped | R-10, R-19 |
| After the first week of answers | Does the browser data help? PDF mostly Learning and AI chat mostly Doing means yes. Spread evenly means build no more on it | R-16 |
| After the first week of answers | Do title words help or confuse? Run `python learning/title_words.py browser_tabs.jsonl` and read every match and every video that matched nothing | R-16, R-18 |
| After the first week of answers | Are clue strengths right? Any obvious clue too weak or weak clue too loud? Does a labelled answer at 1.5 times help or tilt? Does your own tag ever fire? | R-17, R-21, R-24 |
| After the first week of answers | Does the second opinion from Me beat counting? | R-17 |
| After the first week of answers | Away minutes lean Resting and make up about half of all minutes: keep them in the weekly totals, or leave them out? **Needs your word** | R-12 |
| Before any scoring change | Can saved data re-score a past day with new weights? | R-18 |
| On real Chrome and Edge (and Brave once) | Does a PDF show as `pdf`, does split view show `layout: split`? (tests F1 to F4) | R-15, R-16 |

## The register (open and live entries)

### R-2: Where do live signals go?
- **Proposed:** Add them under the file table or as extra file columns.
- **You argued:** Many signals are not about any file, and they are also needed for habits.
- **Verdict (DECIDED):** Two tables side by side. The **file table** has one row per file. The **time table** has one row per stretch of time and holds how you work. A time row points to a file only when one was in front, and to nothing otherwise.
- **Stretch length (DECIDED, 5 Dec 2026):** One row covers 5 minutes. Recheck after the first real live signals run (DC1) with test B3 in `archive/Live Signals Test Cases.md`.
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
- **Still OPEN inside this:** any other columns. (The list of options is now decided: R-13.)
- **Tests:** `archive/Live Signals Test Cases.md` holds the tests to run after the first build.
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

### R-8: Heat and links calculated in two places
- **From the earlier chat:** The watcher and Algos each computed heat and links, with different numbers. A patch made Algos copy them from the watcher, and a plan was raised to let Algos also keep its own extra columns with different names.
- **Verdict (OPEN):** Your final word is still needed. The old patch files are gone (applied or dropped). Today the file-history clues use Algos' heat (BUILD_TRACKER, GU1). Which program owns heat and links is still undecided.
- **Touches:** `symbiote_algos.py`, `symbiote_watch.py`, Design Document.

### R-10: When the mascot decides to ask
- **Verdict (DECIDED, 5 Dec 2026):** Three checks, all must say yes:
  1. Enough time has passed (about 10 to 15 minutes since the last question).
  2. It is a good moment: you just switched to another program and you are not scrolling or typing.
  3. It is worth asking: if the rules are unsure what you are doing, it can ask sooner.
- **Dropped on purpose:** The "quiet in full-screen, Focus Assist or deep focus" check. You said pressing a button is fine even in deep work. Risk to remember: it can appear over a full-screen video or a presentation. Easy to add back later as a setting.
- **If you ignore it:** The bubble goes away after about a minute and is saved as "no answer". The next ask comes at a different kind of moment, the next program switch with no typing or scrolling, not the same moment again. After several ignores in a row, it asks less often.
- **Numbers are guesses:** How long a pause counts, how long to wait, how many ignores. Tune them on real days.
- **Recheck:** After the first real day of answers, count how many were ignored and at what moments.
- **Full-screen (DECIDED, built 7 Dec 2026):** You said full-screen does not mean anything. The `fullscreen_media` rule was removed (tracker 0.3).
- **Old rules file:** `archive/symbiote_meaning_rules.md` held nudges during deep focus and full-screen. It is archived; the check-in is not a nudge and is allowed through.

### R-12: Rules are clues, not verdicts
- **You said (5 Dec 2026):** The reason we collect lots of data is not just to use pairs. We want linked data to build better probability spreads. If a guess is wrong that is fine, it should learn. Check after a week.
- **Verdict (DECIDED):** A meaning rule no longer says "you are stuck". It is one **clue**. Symbiote adds up all the clues that are on and gives a **spread of chances** over the options (for example 45% Learning, 25% Resting, 15% Stuck). Thin data gives a flat spread, so it does not pretend to know. Your check-in answers are the marks that change how much each clue counts. The old thresholds (8 backspaces, 20 s still cursor and so on) are only the starting opinion.
- **Structure:** six layers (Read, Measure, Clue, Pair, Combine, Learn). Each layer reads only the one below. Every guess saves a receipt (measures, clues that fired, weights used) so a wrong guess is traced bottom up and stopped at the first wrong layer. Full text: `archive/Algorithm Structure.md`.
- **Costs, said plainly:** the first days are close to guessing; clues that are one event (still cursor + no typing + sound) can make it too sure, so they are grouped in families; rare answers like "stuck" need many taps.
- **Still true:** the bubble shows the order only, not percentages, until tests show the percentages are honest.
- **Open (guess):** the "half weight inside a family" number.
- **Replaces:** the question "should stuck need two of three signals?". The answer is now: every signal is a clue and the learner decides.

### R-13: The prompt options are four plain kinds (supersedes the 8 options in the Handoff and the OPEN item in R-2)
- **You said (5 Dec 2026):** The wording must apply to anyone (coders, graphic editors, office workers). Not "working" and not "hobby". Fewer top-level options.
- **Verdict (DECIDED):** **Learning** (taking something in: reading, lectures, revision), **Doing** (getting a task done: coding, editing, emails, spreadsheets, designing), **Resting** (break or free time), **Stuck** (lost or confused), then **Something else** and **Skip**. Rejected words: Working (you said no), Making (sounds like a craft), Producing (stiff), Tasks (sounds like a to-do list), Studying (sounds like school).
- **Why four:** each option gets more of your taps, so it learns faster. "Watching or listening" is gone as an option: it can be Learning (a lecture) or Resting (YouTube), and the program list and your answers decide.
- **Your own words:** coding, logo design, exam revision and so on are second-level **labels** set once in setup (R-14). They are not buttons (superseded by R-19: they are a second row in the same bubble). The guess line can read "Doing (logo design)".
- **Weak spots:** "Doing" says little by itself; Doing and Resting can look alike in the data (scrolling messages). The program lists, what came just before, time of day and the check-in itself are what separate them.
- **Recheck:** after the first week of answers (see the Recheck list).
- **Touches:** `archive/Symbiote Handoff.md` (Options line), `archive/Algorithm Structure.md`, the check-in mock-up (needs the new words).

### R-15: Browser extension (Symbiote Browser Tag)
- **You said (5 Dec 2026):** Make a plugin so that when you use Chrome or any browser we get the tab title and the content. You use Chrome for PDFs (to understand), YouTube and Gemini. Then: PDFs you open in Chrome are not read, and split screen should show as split screen in Chrome, not as separate entries. The PDF problem is the real issue.
- **Built:** `symbiote-browser/` (Chrome and Edge, Firefox not supported) and `symbiote_browser.py` (the watcher's receiver). Per page it sends: kind (video, pdf, ai_chat, docs, mail, social, code, search, other), your own tag, site name, tab title, address, sound playing, browser, and the layout. It saves to `browser_tabs.jsonl` next to `symbiote_watch.py`. Private windows are ignored. Page **text** is not read yet.
- **PDF fix (0.2.0, checked in a real Chromium 158 against a fake watcher):** a PDF is now recognised four ways: `.pdf` anywhere in the address (also before a `?`), Chrome's own PDF viewer page, a `blob:` address made by a site (WhatsApp Web, mail), and the server saying `application/pdf` for that exact page (the new `webRequest` permission). Local PDFs worked in the test without the "Allow access to file URLs" switch, but if one does not show up on your PC, turn that switch on in the extension's details. Pages the extension cannot classify (not http, https, file or blob) are no longer silent: the Options page says what was skipped.
- **Split view fix (0.2.0):** each record now has `layout`: `split`, `single` or `unknown`. `unknown` means this Chrome cannot report split view. Chrome only reports it from **version 155** (`tabs.Tab.splitViewId`); older versions cannot say, and nothing in the extension can work around that. Splitting or unsplitting now sends a record straight away (it used to wait up to a minute), and the heartbeat is 30 seconds. In split view the record is the focused page plus `others` (the other pane). The Options page shows your Chrome version and whether it reports split view.
- **Not checked:** your real Chrome and Edge. In the test the first web PDF writes two records (the title changes from the address to the file name); that is expected.
- **Still open:** reading page text or PDF text (a separate decision, a separate build); whether the learner uses the tags (it does: title words and your own tags are clues, R-16, R-24); a Windows-side check of the watcher's own window reader for PDFs opened in non-browser programs.
- **Security kept:** the watcher accepts exactly one outside caller, this extension by its fixed ID, for the session token and the tab route only.
- **Touches:** `symbiote-browser/*`, `symbiote_browser.py`, `symbiote_watch.py`, `tests/test_browser.py`.

### R-16: Page kind is a fact, title words are a clue, and what browser data means for the pipeline (6 Dec 2026)
- **You said:** Browser data should help, but will it? Key words in titles could give some probability to lectures and some to music. A PDF is a PDF, an AI chat is an AI chat, and your app switches add to the meaning. Can the extension work on Brave? Other people study in other apps (WPS), so setup should tell it which apps are for documents. These only add to the probability score and never say "you are studying".
- **Verdict (DECIDED):**
  1. **The page kind is a fact. What it leans toward is a guess.** A PDF is a PDF. It leans toward Learning, not with certainty. Your app switches and your answers push it up or down.
  2. **Title words are a cheap clue.** Learning words (lecture, tutorial, chapter, revision, lesson) lean Learning. Music words (official music video, lyrics, official audio, mix, playlist) and a radio-mix address (`list=RD...&start_radio=1`, taken from your own sample) lean Resting. No artist-name lists, because they never end. A title with no matching word leans **zero**, not "against". Most titles match nothing.
  3. **Brave** is probably fine, because it is built on the same base as Chrome. **Untested** (load unpacked in developer mode; split view and PDF detection are not promised). It is already in the same browser group as Chrome and Edge (R-14).
  4. **Other apps like WPS** come in through the setup lists (R-14) as the `app_label` clue. They add to the score and never decide it. An app used for both starts with equal weight on both labels.
  5. **Does the browser data help at all?** Test after a week of answers (recheck list). Until then, keep what exists and do **not** build more on it (page text, PDF text).
- **What it changes, stage by stage (traced 6 Dec 2026):**

| Stage | Changes? | What changes |
|---|---|---|
| A Read (extension, receiver) | No | The title and address already arrive. |
| B Measure | Yes | Each layer reads only the layer below, so a clue cannot read raw titles. B turns titles into numbers per minute: seconds on a page with learning words, seconds with music words, a flag for a radio-mix address. The word lists live in a file outside the code. |
| Time table | Yes | Three new columns. Old rows have none, so "no data" must be marked differently from zero. |
| C Clue | Yes | New clues `page_title_learning` and `page_title_music` read those columns. |
| E Combine | One fix | See the family question below. |
| H Learn | Yes, the big one | **Version 1:** the two fixed word lists are ordinary clues and only their weights are learned. **Version 2:** a table of words with counts per option, taught by your answers, switched on only after enough answers. With few answers, one odd title would teach nonsense. |
| I Receipt | Yes | The receipt saves which words matched, so a wrong guess can be traced to a bad word. |
| Algos, Me | Almost none | Algos works on files. Me reads time table columns, so a saved net must be retrained when columns are added (R-6). |

- **DECIDED (built, 7 Dec 2026): title words sit in their own small family** (fix a). The page kind says "video" and the title says "music", and they need each other, so inside the Browser family the title words would be halved exactly when they matter.
- **Risk to watch:** common site words ("claude", "youtube") can be learned as habits. Useful, but it can confuse.
- **Touches:** Design Document 5.16 (stage B rules and stage C table), `learning/symbiote_measure.py`, `learning/symbiote_clues.py`.

### R-17: Clues are not equal, groups add evidence, your answer is never rejected, and the brain has two sides (6 Dec 2026)
- **You said:** The four outputs must be clearly defined, so that groups of signals (two, four, or more, as long as they move together) each give a probability over those outputs. The live data includes the browser data. Folder and file data feed the same four outputs if they have anything to say. Then your own input adds weight. Do not give equal chances: some data is obvious and means more than other data. Me must not be only about files. The brain page needs a habits side as well as a files side. Learning must happen at the end of the day.
- **Verdict (DECIDED, direction):**
  1. **The four outputs are the one target** (Learning, Doing, Resting, Stuck; R-13). Every group of signals speaks in those four words and nothing else.
  2. **Groups, not pairs.** A group is a set of measures that move together: two, four or more. This is the same idea as the "family" in Algorithm Structure; the pair layer (L3) becomes a special case of a group. The pair test still applies: a group is kept only if it says something its parts added separately do not.
  3. **Clues have different strengths.** An obvious fact (the screen was locked right after your last key, a PDF page in front) can carry far more than a weak clue (cursor still). Strength also falls when little data is behind a measure. The starting strengths are my guess. They are the first thing your answers should change.
  4. **A group with no data says nothing.** It adds zero. It does not vote "equal chances", which would dilute the groups that do know something. Add the evidence; do not average it.
  5. **Folder and file data is a group too.** For example "you edited a file in the last minute" leans Doing, and "you opened a document and did not edit it" leans Learning. These two are my examples, not yours; they are proposed until you confirm them.
  6. **Your answer is never rejected and never averaged with the guess.** It wins for that stretch (those minutes are marked with what you said). The guess is kept beside it only to measure how well it did. Every clue that was on in those minutes gets more weight toward your answer. The minutes nearest the question count most, because one answer covers 10 to 15 minutes. If your answer strongly disagrees with the data, it is flagged for later and never overruled. Averaging belongs only between Symbiote's own guesses.
  7. **Predict first, then learn.** Each answer first tests the guess, and only then teaches it. Otherwise the accuracy score is flattering.
  8. **Learning runs at the end of each day.** It replays the day's answers, updates the weights, saves a receipt, and keeps the previous weights for a week so we can go back if accuracy drops.
  9. **Me is not only about files.** The design may be changed freely, because Algos and Me are not connected and have not run on real history. Me gets two jobs: **(a)** a second opinion on the four outputs, reading the same measures, used only if it does better than counting on your recent answers (as in Algorithm Structure 6); **(b)** turning answered days into habits and recommendations (when you focus best, which file next, when to take a break). Habits and recommendations must come from your answers, not from guesses, and the card must say which is which.
  10. **The brain page gets two sides with a flip between them.** The **Files side** is what it is today (files, heat, links). The **Habits side** shows how habits are being learned from the data: links, heat, the whys (which clues and answers support a habit), the times, and the summaries.
- **OPEN:** exactly what the Habits side draws and how it flips (a tab, or a card that turns over); what counts as "obvious" and how much more it weighs; whether the Algos "equal at first" starting chance should stay equal (my reading: the base chance is only the starting point and the evidence moves it; you may mean it should start unequal); the exact folder clues.
- **Costs, said plainly:** a clue marked "obvious" that is wrong will be too sure, so every clue strength is a guess to check after a week; habits shown from few answers can look like facts, so each habit must say how many answers are behind it; a second learner next to counting is more to build and watch.
- **Touches:** `archive/Algorithm Structure.md` (L3, L4, L5), Design Document 5.14, 5.16, 8.13, 8.17 and the viewer contract (5.8), `symbiote_me.py`, `symbiote_algos.py`, `symbiote-brain.html`, `archive/What I want to see now.md`.

### R-18: Keep the word list now, score it later, and save what is needed to score it (6 Dec 2026)
- **You said:** The keywords must be tight, because a mistake is costly. Think of videos like highlights too. Make the list now and score it later, as long as we collect the data on what each clue scored, so performance can be checked.
- **Verdict (DECIDED):**
  1. **The list exists now, unscored:** `learning/title_words.json` (version `title_words_v1`) with a strong tier, a weak tier, address pieces and a study-music cancel list. Matcher: `learning/title_words.py`; tests: `tests/test_title_words.py`. The matcher only says which phrases matched. It gives no scores.
  2. **Tightness rules:** whole words only; a title that matches both sides says nothing; a study-music phrase silences music matches; a weak word counts only when a second clue agrees; one match counts once per page stretch; no match leans zero, never against; the list is a versioned file you can edit (changing it is a rule change, see R-6).
  3. **Save the measures, not only the scores.** If only the final score is saved, we cannot re-score the past once the weights change. So every receipt and every time table slot must hold what is needed to recompute: the raw measure of every clue (including clues that were silent or did not fire), the clue's name and list version, the matched words with their tier and side, and why a match was silenced (`both_sides`, `study_music`) or held back (`needs_second_clue`).
  4. **Save the misses.** A video page that matched nothing is saved with its title, so the misses can be read later. Without it we never find the words we are missing.
  5. **Scores are saved as `null` until scoring is built.** Later, scoring runs on saved data, so a past week can be re-scored with new weights and compared with your answers.
  6. **For every answer, save beside it:** the guess and its spread, each clue's lean and strength, the weights version, and the list version. Then for each clue we can count how often it was on when you said each option, and whether it helped.
  7. **Performance questions the saved data must answer:** per clue, how often it fired; how often it was on when you said each option; how often it was on and the guess was right or wrong; per phrase, the same; and how many answers each number rests on.
- **Not decided here:** the weights, and which family the title words sit in (R-16, still OPEN).
- **Risk:** saving titles for the misses is more data on disk; it is a review log, separate from the time table, and you said privacy rules are dropped for now (R-11).
- **Not checked:** the list has not been run on your real week of titles. The 11 tests use titles I wrote, plus your 5 Dec YouTube sample.
- **Touches:** `learning/title_words.json`, `learning/title_words.py`, `tests/test_title_words.py`, Algorithm Structure section 7 (receipt), Design 5.16 stage I.

### R-21: A labelled answer counts more (7 Dec 2026)
- **You said:** your idea: an answer with a label should count more than one without.
- **Verdict (DECIDED, built):** when you tap one of your own labels, that answer counts 1.5 times for the clues that were on. "Other" is not a label. The past rate of each option counts every answer once, so having labels for Doing but not Resting does not tilt it. The 1.5 is a guess (B-14).

### R-24: Your own page tag counts when it matches one of your setup labels (7 Dec 2026)
- **Why:** the last clue not built (`browser_tag_mine`) needed a place to say what a tag means. Setup already holds your labels and their kind, and the extension already sends your tag per page.
- **Verdict (built; my choice, change if wrong):** a page whose tag is the same word as one of your labels (not case sensitive, no fuzzy matching) leans toward that label's kind. A tag with no matching label says nothing. A label name used under two kinds says nothing. The clue has its own family ("My tags") so it is not halved against other browser clues.
- **Cost:** you must type the tag exactly like the label. A mismatch is silent, so the setup page should show the extension tags you could use; not built.
- **Recheck:** after a week of answers, does it ever fire? If never, tags and labels are not meeting and one of them needs to change.
- **Touches:** `learning/symbiote_clues.py`, `learning/symbiote_checkin.py` (`tag_kinds`), `learning/symbiote_guess.py` (`context_for`).

## Monthly speed log

Run `python learning/perf_check.py path/to/events.jsonl` from your Symbiote folder and paste the line it prints here. The limit is 120 s for read plus rebuild.

| Date | Events | Diary size (MB) | Read (s) | Rebuild (s) | Total (s) | Result |
|---|---|---|---|---|---|---|
| 2026-12-05 | 100000 | 9.4 | 0.8 | 0.5 | 1.3 | OK (fake diary, my machine, not yours) |
