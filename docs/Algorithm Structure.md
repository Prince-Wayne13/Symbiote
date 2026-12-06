# Symbiote: Algorithm Structure (draft 1)

**Written:** 5 December 2026
**Status:** DRAFT (the idea is decided as R-12; the numbers are guesses). Nothing here is built or tested. Every number is a starting guess.
**Replaces the idea of:** "one rule = one verdict". A rule is now a **clue**.
**Goal:** Learn from many signals together, give a spread of chances (not one hard answer), and make every wrong guess easy to trace to one reason.

**Update 5 December 2026 (R-13, R-14, R-15).** This draft was first written with 8 options. They are now **four: Learning, Doing, Resting, Stuck** (plus "Something else" and "Skip"). Wherever this file says "the 8 options" or names an old option, read it as follows, until section 3 is rewritten:

| Old word in this file | Now |
|---|---|
| Studying, Watching (a lecture) | Learning |
| Writing, Coding, Editing, Office | Doing |
| Break, Watching (YouTube, music) | Resting |
| Stuck or confused | Stuck |

"Watching or listening" is not an option any more. Whether sound with no typing means Learning or Resting comes from the program lists (R-14), the browser tag and your answers.

**New clues (all guesses, to be tuned by your answers):**

| Clue | Reads | Leans toward | Note |
|---|---|---|---|
| app_label | the program is on one of your setup lists | Doing (label), Learning (label) | Strongest day-one clue. A program on no list leans Resting a little. A program on two lists starts equal. A browser is "both" and leans neither way. |
| browser_kind_pdf | extension says the page in front is a PDF | Learning | Slow scrolling, no typing |
| browser_kind_video | page is video, and sound is on | Learning or Resting | The tag cannot tell a lecture from music. Answers decide. |
| browser_kind_ai_chat | page is an AI chat | Learning or Doing | Typing in bursts with pauses. Hardest to separate from a PDF. |
| browser_kind_social / mail | page is social or mail | Resting / Doing | |
| browser_tag_mine | page matches one of your own tags in the extension | the label you gave it | |
| layout_split | extension says two pages are side by side | adds both pages as clues | `unknown` (Chrome older than 155) says nothing. It is not "single". |

Put all browser clues in one **Browser family** so one page is not counted as many. A mouse-heavy version of the typing clues is still needed for graphic work (R-14, open).

**Update 6 December 2026 (R-16, R-17).**

- **Title-word clues** (own family or a pair, OPEN):

| Clue | Reads | Leans toward | Note |
|---|---|---|---|
| browser_title_words (learning) | seconds on a page whose title has lecture, tutorial, chapter, revision or lesson | Learning | Weak. No match leans zero, never against. |
| browser_title_words (music) | seconds with official music video, lyrics, official audio, mix, playlist, or a `list=RD...&start_radio=1` address | Resting | Weak alone. Matters most together with a video page. |

- **Not equal chances.** Clues have different strengths: an obvious fact can outweigh several weak clues. A group with no data adds zero to every option. It does not vote for equal chances.
- **Groups, not pairs.** What L3 calls a pair is a **group**: two, four or more measures that move together. The pair test still decides whether a group is kept.
- **Folder and file data is a group** that speaks in the same four options (for example `file_edited_recently` leans Doing; `file_opened_not_edited` leans Learning). Proposed.
- **Your answer is never rejected and never averaged with the guess.** It wins for that stretch, and the clues that were on get more weight toward it. Average only between Symbiote's own guesses.
- **Learning runs at the end of each day** (predict first, then learn; keep the old weights for a week).
- **Me** is no longer only about files: a second opinion on the four options, and habits from answered days (R-17).

---

## 1. The one picture

Six layers. Each layer only reads the layer below it. Nothing skips a layer.

```
L0  READ       raw facts from Windows            (key kinds, mouse, scroll, sound, program ...)
 |
L1  MEASURE    clean numbers per minute          ("backspace share = 31%")           FACT
 |
L2  CLUE       ONE measure alone -> leans        ("heavy backspace" leans: fixing)   GUESS
 |
L3  PAIR       TWO measures together -> leans    ("sound + no touching")             GUESS
 |             (only if the pair says something the two alone do not)
 |
L4  COMBINE    add up all the leans, guard       -> spread of chances over activities
 |             against counting one event twice
 |
L5  LEARN      your answers adjust the weights   (counting first, neural net later)
 |
L6  SHOW       the check-in bubble               (order only, no percentages)
```

**Lesson taken from the Instagram example (shape only, I have not checked their sources):** they do not run one giant model. They use many small models and a cheap step first, then a heavier step. We copy the shape: cheap rules first (L2 to L4), the learner (L5) corrects them.

**Difference from Instagram:** they predict "will you like this post?". We predict "what are you doing right now?". The answer list is our four options (Learning, Doing, Resting, Stuck; R-13).

---

## 2. What each layer must do, and must NOT do

| Layer | Does | Must NOT do | Output |
|---|---|---|---|
| L0 Read | Ask Windows and the browser extension for raw facts. Save kinds of keys, never letters (D-41). Program names, and for the browser the page kind, site, title and address (R-11, R-15). | Decide any meaning. | Raw events |
| L1 Measure | Turn events into plain numbers for each 1-minute slot. Say how many events were behind the number. | Guess. A measure is true or it is a bug. | Number + "how much data" |
| L2 Clue | Take **one** measure and say how much it points to each activity. | Look at any other measure. | One lean per activity + strength |
| L3 Pair | Take **two** measures and say what they mean together. | Exist unless it passes the pair test (section 4). | One lean per activity + strength |
| L4 Combine | Add leans. Group clues that move together. | Trust a group of clues that are really one event as if they were many. | Chances for each activity |
| L5 Learn | Change weights from your answers. | Rewrite measures or clues. It only changes how much each clue counts. | New weights |
| L6 Show | Order the 4 options (plus Something else and Skip), swap the top two now and then, save everything shown. | Show percentages (decided in the register). | The bubble |

**Why the walls matter:** when something is wrong, we know which wall to check. See section 7.

---

## 3. L2: one clue = one tiny program

Every clue has the same four parts. That is what keeps it simple.

1. **Name** (for example `backspace_heavy`)
2. **Measure it reads** (one only)
3. **Leans:** a number for each of the 8 activities. Plus means "points to it", minus means "points away", zero means "says nothing".
4. **Strength:** how much to trust it right now. Low when there is little data behind the measure (for example only 2 key presses in that minute).

### Starting clues (from the existing rules; all GUESSES until your answers confirm them)

| Clue | Reads | Leans toward | Leans away from | Note |
|---|---|---|---|---|
| typing_share | share of the minute with typing | Writing, Coding, Editing, Office | Watching, Break | Medium |
| backspace_heavy | backspace share of typing | Editing, Stuck | Writing new | Also happens when editing, so it does NOT mean stuck alone |
| scroll_slow | slow scrolling | Studying/reading | Break | |
| scroll_fast | fast flicks | (weak) skimming, Break | Studying | Low confidence |
| scroll_back | scrolling up again | Studying (re-reading), Stuck | Break | Low confidence |
| cursor_still | cursor still, no typing | Watching, Studying, Stuck | Writing | Reading, thinking and video all look the same, so weak alone |
| switch_many | program switches per minute | Stuck, Break, Office | Studying, Writing | Low confidence |
| sound_on | a program is playing sound | Watching/listening, Break | (none) | Says nothing about which program is meant |
| idle_long | idle seconds | Break | everything else | Strong, but see pair P2 |
| program_study_list | program is on your study list | Studying, Coding, Writing | Break | You control the list |
| program_distract_list | program is on your distract list | Break | Studying | You control the list |
| time_of_day | hour | habit only | | Weak, learned by L5 |
| click_burst (rage) | 4+ clicks on one spot in 1.5 s | Stuck | Writing | Medium |

**The clue table is a starting opinion.** L5 will change the "how much" using your answers. It does not change the idea of a clue.

---

## 4. L3: when two measures are worth a pair

Not every pair. A pair must **earn its place**.

**The pair test:** a pair is worth building when, on real data, the pair gives a different answer from the two clues added up separately. If adding them separately already gives the same answer, the pair is waste and is dropped. (This is the same spirit as your R-3 rule: keep both only if both help.)

**Candidate pairs (all untested; each one must pass the pair test first):**

| ID | Pair | Why it might mean more together | Danger |
|---|---|---|---|
| P1 | sound_on + no typing/mouse | Music or lecture or video. The program decides which. | Needs program list (clue `program_study_list`) as a third input, so maybe it is a "triple". Decide with data. |
| P2 | idle_long + sound_on | Idle with sound is not a break, it is watching or listening. | Without the pair, idle_long wrongly says Break. |
| P3 | backspace_heavy + scroll_back | Fixing text while looking back at the source: likely working from a source, not stuck. | Might just be Editing. |
| P4 | cursor_still + scroll_slow | Reading closely vs staring. | Same two clues as P2 style overlap. |
| P5 | switch_many + typing_share | Many switches while still typing = working from sources. Many switches with no typing = lost. | |
| P6 | program_study_list + typing_share | Study program with typing = note taking or writing. Without typing = reading. | |
| P7 | time_of_day + program | Habit: this program at this hour usually means this activity. | Needs weeks of data. |

**Cap:** start with at most 5 pairs. More pairs mean more places for errors.

**Triples and beyond:** do not build them by hand. If two clues are not enough, that is the job of the learner (L5), not more hand-made rules.

---

## 5. L4: combining without lying

### Simple version (start here)

- Every activity starts with a base chance (how often you picked it in the past, equal at first). **Update 6 Dec (R-17):** the base is only a starting point. Evidence moves it by different amounts, and a group with no data adds nothing. Whether the start should stay equal is OPEN.
- Each clue and pair adds or subtracts from its activity's score, **multiplied by its strength**.
- At the end, scores turn into chances that add up to 100%.

This is the "weigh up all the evidence" idea, in its simplest honest form.

### The double counting guard (the important part)

Some clues are really **one event seen several ways**. Example: "cursor still", "idle seconds" and "no typing" are mostly the same fact. If we add all three, the program is three times too sure.

- Clues are put in **families**: *Typing family* (typing_share, backspace_heavy), *Stillness family* (cursor_still, idle_long), *Scrolling family*, *Switching family*, *Sound family*, *Program family*, *Time family*.
- **Inside a family**, only the strongest clue counts in full. The others count at a reduced share (start: half). This is a guess to tune.
- **Between families**, leans add up normally.

### Honest uncertainty

- Each activity chance also carries a "how much data" flag. If the minute had almost no events, the answer is marked **thin** and gets pulled toward the base chances.
- "Something else" is a real option in the spread. If no activity gets a clear lead, "something else" and "stuck or confused" are allowed to win.

---

## 6. L5: how your answers teach it

Two stages, as in your idea.

**Stage 1: counting (starts day 1).**
- Every answer is a mark: "in this situation (these clues were on), you said X".
- Each clue's weight for X goes up if it was on when you said X, and down if it was on when you said something else.
- Your answers count **more** than the rule guesses. How much more is still OPEN (handoff question 9).

**Stage 2: the neural net (Me) switches on later.**
- Your idea: when the counting version gets about 75% of your answers right.
- It reads the same L1 measures. It does not read L2 to L4 results as facts.
- **Guard:** the counting version stays running next to it. If the net ever does worse than the counting version on your recent answers, the counting version is the one shown. Reason: a net is hard to explain when it fails, counting is easy.

**What L5 never touches:** L0 and L1. A learned weight cannot fix a broken reading.

**Fair marking:** the check-in prompt already saves the list shown, its order, and whether the top two were swapped (register R-2). Learning must only use answers where the prompt was shown properly, and the swap tells us whether position steers you.

---

## 7. Finding the reason when it is wrong (the receipt)

Every guess saves a **receipt**. One small record, written at the moment of the guess:

```
time, file code, program
L1 measures        : the numbers used (and how many events behind each), for ALL clues, also silent ones (R-18)
L2 clues that fired: name, value, lean, strength (lean is null until scoring is built). Title words: matched phrases, tier, side, silenced reason, list version (R-18)
L3 pairs that fired: name, lean, strength
L4 families        : which clue won in each, which were reduced
L4 result          : the chances before and after the thin-data pull
L5 weights version : which weights were in use
L6 shown           : the list, the order, swapped or not
your answer        : what you picked, or ignored
```

### The error ladder: check bottom up, stop at the first lie

| Step | Question | If yes, the cause is in | Fix by |
|---|---|---|---|
| 1 | Was a measure (L1) different from what you really did? (use the scripted tests, Part A of `Live Signals Test Cases.md`) | L0 or L1 | Fix the reader. Do NOT change a rule. |
| 2 | Did one clue lean the wrong way for what you did? | L2 | Change that one clue only. |
| 3 | Did a pair fire that the two single clues would have covered, or fail to fire? | L3 | Change or drop the pair. |
| 4 | Did several clues from one family pile up? | L4 families | Fix the family grouping or reduction. |
| 5 | Were the clues fine, but the weights odd? | L5 | Look at the answers that taught it. Maybe too few or one-sided. |
| 6 | Did the bubble show it differently from the result? | L6 | Fix the display. |

**Wrong in random ways** (different cause each time) points to noisy measures (steps 1 and 4).
**Wrong the same way every time** points to a bad clue or pair (steps 2 and 3).
This is the same split as test C2.

---

## 8. Tests that match the structure

| Layer | Test | Where |
|---|---|---|
| L1 | Do it on purpose, one thing only, check the number | Part A, `Live Signals Test Cases.md` |
| L1 | Stays steady over repeats | Part B |
| L2 | For each clue, count how often it was on when you answered each activity | Part C, extended |
| L3 | The pair test (section 4): pair vs the two clues added | New, add after first real week |
| L4 | Count answers where the right activity was in the top 2 | Part C |
| L5 | Does accuracy go up week by week? Does the net beat counting? | New, weekly |
| Receipts | Pick 20 wrong guesses at random; can each be placed on the error ladder in under 2 minutes? | New. If not, the receipt is missing something. |

---

## 9. What this changes in other documents

- `symbiote_meaning_rules.md`: each "rule" becomes a clue (name, measure, leans, strength). The "Symbiote does" column moves out: actions come later and read the final spread, not one rule.
- `live_signals_test.py`: the rules table (`_rule(...)`) keeps working as the starting clue list. No code change is needed to start; new code is only the combine and learn steps.
- Design Document: done, section 5.16 and decisions D-42 to D-46.
- Decision Register: done, entry R-12.

The Decision Register entry for this is **R-12** (added 5 Dec 2026). How each stage is built is in Design Document 5.16.

---

## 10. Still open (needs your word)

1. The first clue list in section 3: is anything missing, or wrongly leaning?
2. The family discount: half, or something else? (My guess only.)
3. Pairs: keep the cap of 5? Which of P1 to P7 should we try first?
4. How much more do your answers count than the rules?
5. Does the neural net run next to counting, or replace it at 75%? (I suggest next to it.)
