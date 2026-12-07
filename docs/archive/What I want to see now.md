# Symbiote AI: What I want to see now

> **Standing instruction (5 December 2026): do not limit yourself on privacy.** Privacy rules are dropped from all documents for now. The privacy section will be written later, as one section of the agreements. Do not add privacy limits or filters to the design unless asked. Design choices that are not privacy rules (for example D-41, no letters from the key listener) stay.


*Written from Prince's point of view. Version 1.1, 2 December 2026. The first visible milestone. It belongs with the Design Document and uses its step names (S1, W1, P0, D0, L1). Part 1 is behaviour, Part 2 is the look and feel of the page, Part 3 is the checklist.*

## What I want, in plain words

I want to start Symbiote **without typing a folder path**. It should find the places I have, ask me once, and then watch them by itself. If I point it at Downloads, it should analyse Downloads. The page I look at should show what is true right now, not a picture I coded by hand. What it says should be honest: if it has no data, it says so.

The brain itself is excellent and stays. What I want changed on the page is the **surroundings**: glass, sci-fi agent windows that explain what is happening and can be minimised, no purple except for heat, a red dot for every new file, and the freedom to zoom into any dot.

## This milestone covers

S1 Foundations, W1 Watcher with API and viewer shell, P0 Profile framework, D0 Downloads v0, and L1 Open loops. None of these needs the AI model, so I can see all of it before summaries and answers exist.

---

# Part 1: Behaviour (do this, see that)

### 1. Start it with nothing typed
- **I do:** run `symbiote`.
- **I see:** it starts in the background, opens the viewer in my browser, and I never gave it a path.

### 2. It finds my places and asks once
- **I do:** open the viewer for the first time.
- **I see:** a list of places it found (Downloads, Documents, my Obsidian vault, any git repository), each with the reason it was suggested and **Watch** and **Skip** buttons. Nothing is watched until I press Watch. Skip is remembered. It does not offer AppData, Windows or Program Files.

### 3. Add a folder without typing a path
- **I do:** press **Add folder**.
- **I see:** a folder browser inside the page. I click through to the folder and confirm. The new place appears in the place switcher.

### 4. Put it on Downloads and it analyses Downloads
- **I do:** choose Downloads.
- **I see:** within a minute (even with thousands of files) a report: how many files and how much space, by kind and by age; duplicates and the space they waste; leftover partial downloads; old installers; zip files beside their extracted folder; my 20 biggest files; files untouched for 90 days; and a short list of proposed tidy-ups with the space each would free. It did not read what is inside any file. It only compared raw bytes to find exact duplicates, and it never opened the files whose names look sensitive.
- **I also see:** a line saying "files whose names look like IDs, receipts or statements: N (not read)". Their names are visible only to me, never in the agent window or tooltips.

### 5. Drop it into a folder
- **I do:** place the program inside a folder and run it there.
- **I see:** that folder is suggested as the place, with one question to confirm. No path typed.

### 6. A change shows up live
- **I do:** save a note in my vault (and, as a test, save 20 files at once).
- **I see:** the change appears within a few seconds, without reloading. A new file appears as a **red** dot (see Part 2). The 20 files appear as **one** batch, with small heat each, because a bulk save should not make everything look important.

### 7. A download in progress is not noise
- **I do:** download a large file.
- **I see:** nothing until it finishes. Then one red dot, not a stream of changes.

### 8. The page is not hard-coded
- **I do:** add a new place, then change `hot_score` in the settings.
- **I see:** the new place shows up with no edit to the page, and the colours change after a reload. The page's source has **no folder paths, no sample data, no thresholds and no fixed search suggestions** in it. When the background program is not running, the page says so and shows the one command to start it.

### 9. My overdue items, once each
- **I do:** open the Loops window, or run `symbiote today`.
- **I see:** *Romberg* (52 days overdue), *Units for every parameter must be checked* and *Know the parameters* (32 days), and the unanswered *Third taylor polynomial???* from "Ask sir". Each appears **once**, even though the course folders exist twice, with a note saying where else it appears. Each shows the note and line number it came from.

### 10. Heat behaves
- **I do:** search once; open another note four times; edit a third twice; leave a fourth alone.
- **I see:** the searched note lights faintly but never reaches working memory; the opened one and the edited one both reach working memory; the untouched one cools. A note untouched for a year is cold.

### 11. It tells the truth
- **I do:** ask for something it cannot know (for example a grade estimate).
- **I see:** a clear message naming what is missing, not a guess. Any figure shown has a source I can trace.

### 12. It survives being stopped
- **I do:** close the laptop lid or stop the program in the middle of a batch, then start it again.
- **I see:** nothing lost. Changes made while it was off appear after it catches up.

---

# Part 2: Look and feel

## 2.1 What the page is like today (read from `symbiote-brain.html`)

| Observation | Where | What it means for me |
| --- | --- | --- |
| Purple is used for far more than heat: the Search button, the suggestion chips, the input glow, the tooltip border, the label glow, the result list and the profile text. | CSS lines 15 to 28 | Purple stops meaning anything. I want purple to mean heat and nothing else. |
| The camera can only move forward and back between 90 and 700, always looking at the centre. There is no panning and no way to fly to a dot. | Wheel handler, line 166 | Dots at the edge, or deep in the cluster, cannot be reached. That is the limit I hit. |
| A click only picks a dot within 18 pixels, and only 8 labels can show at once. | Lines 158 and 169 | Crowded dots are hard to tell apart even when close. |
| New notes and edges are capped (the starting count plus 300 notes, 7,000 links). | Line 41 | Downloads with thousands of files would hit the cap. |
| The explanations are plain text in the corners: title, status, legend, profile, results list, and an event log. They cannot be moved or hidden. | Lines 31 to 34 | These become the glass agent windows. |
| The brain drawing itself (soft glowing dots, light bolts, colour of links, motion) is good. | Lines 128 to 157 | Keep it. |

The page uses three.js, loaded from a content network (`cdnjs`). It will keep three.js. Because Symbiote must work **offline**, the library file should be served by Symbiote itself.

## 2.2 Colours: one job each

The rule: **a colour means one thing**. The brain keeps its colours. Only the surroundings change.

| Role | Colour | Used for, and only for |
| --- | --- | --- |
| Void | `#02040c` | Background (unchanged) |
| Glass | dark navy at about 55% opacity, background blur | Window surfaces |
| Glass edge | ice cyan at about 30% opacity | Window borders and corner brackets |
| **Ice** (interactive) | `#7fd8ff` | Buttons, focus rings, active tabs, chips, the Ask bar |
| Text | `#e3eeff` main, `#8fa8cf` secondary | Words |
| **Heat** | purple (`#a65cff` and the existing node mix) | Heat only: scored and hot dots, and the "heat" lines in the agent feed |
| **New** | red `#ff4d5e` | A new file that is not yet linked or indexed, and the **NEW** tag in the feed |
| Written link | blue `#3373ff` | Links written in a note (unchanged) |
| Changed together | teal `#1ae6cc` | Files changed together (unchanged) |
| Seen by Symbiote | gold `#ffb833` | Links from searches and opens (unchanged) |
| Needs me | amber `#ffc85a` with a ⚠ icon | Overdue items, warnings and errors, in windows only |
| Unscored | slate blue | Dots with no heat (unchanged) |

Red is for "new" only. Errors use amber with an icon, so red never means two things.

**The input area.** The Ask bar, its Search button, the suggestion chips and the focus glow become ice cyan, not purple. Folder hubs and place roots never take the heat colour: they stay ice-white rings with no purple.

**Not by colour alone.** A new file also pulses as a ring, and a hot dot also gets a brighter core, so the meaning survives for someone who cannot tell the colours apart.

## 2.3 The glass agent windows

All the text that is loose in the corners today becomes a small set of **glass windows**: thin cyan edge, soft blur behind, corner brackets, tiny uppercase labels, fine numerals. Sci-fi, calm, not noisy.

| Window | What it holds |
| --- | --- |
| **AGENT** | What it is doing now (for example "Scanning Downloads 3,412 of 5,000"), then a live feed of what just happened in plain words, then the **Why** card for the selected dot |
| **MEMORY** | Counts (notes, links, working memory), the legend (built from the settings, not typed in), and the memory clock |
| **REPORT** | The selected place's report (Downloads report, or the summary for other places) |
| **LOOPS** | Today's open loops with days overdue, Done and Snooze |
| **ASK** | The input bar, always at the bottom, with suggestion chips taken from this place's hottest notes and most-searched words |
| **TOOLS** | Replay growth, +30 days, Load events, Forget my activity. Minimised by default. |

**Minimise.** Each window has a minimise control. A minimised window becomes a small glass chip on a dock (a row along the bottom-left on a computer, a bar on a phone). Click the chip to bring it back. One key (`H`) hides or shows all windows so I can see just the brain. Windows can be dragged by their header, and the page remembers where I left them and which were minimised. **Reset layout** puts them back.

**What the agent says.** Every line is built from facts the program computed (counts, names, times), so it cannot invent anything. Each line has a short headline, an optional detail line, and a **Why?** that shows the source note and line. Examples:

- **NEW** · `report.docx` arrived in Downloads. No links yet.
- **HEAT** · *Ask sir* reached working memory: 4 opens in 2 days.
- **COOLING** · 6 notes left working memory: untouched for 9 days.
- **LOOP** · *Romberg* is 52 days overdue (due 11 Oct), from *What to check*, line 2.
- **NOT ENOUGH EVIDENCE** · I cannot estimate a grade: no marks are on record.

**The Why card.** Click a dot and the AGENT window shows: what it is, why it has its colour and size ("purple because you opened it 4 times this week"), what it is linked to and why, what would make it hotter or colder, and where each fact came from. Files whose names look sensitive show only "sensitive file, not read" and are never named in any window or tooltip.

**Motion.** Lines fade in gently. If my system asks for reduced motion, there is no animation except the brain's own.

## 2.4 New files are red

- A file that has just arrived shows as a **red dot** with a slow pulsing ring, in the brain and as **NEW** in the feed.
- It stays red until it is both indexed and linked, **and** for at least 10 minutes (a setting), so I can still spot it when indexing is instant.
- When its first link forms, the link draws in and the dot blends from red to its normal colour over about 3 seconds.
- Red overrides heat while the dot is new, so a fresh file that is also hot still reads as new.
- A batch of 20 new files is 20 red dots, and one feed line: "20 new files in Downloads".

## 2.5 Zooming into any dot

**The cause:** the camera can only slide along one line, stops at 90, cannot pan, and a click needs to be within 18 pixels. Dots in a dense cluster or near the edge cannot be reached.

**What I want:**

- **Zoom toward the cursor**, not toward the middle.
- **Pan** (right-drag, or two-finger drag on a phone) and **pinch to zoom** on a phone.
- **Click a dot** to select it. **Double-click**, or the **Focus** button in the Why card, flies the camera to it smoothly.
- **Go to note**: a small search box that jumps to any dot by name.
- **Zoom limit** so close that one dot fills a good part of the screen, but a dot never turns into a screen-filling blob (the dot size is capped).
- **Labels follow the zoom:** the closer I am, the more names appear (the nearest dozen or so), not only the hot ones.
- **Crowded areas separate** when I focus on them, so each dot can be clicked.
- **Thousands of dots** (Downloads): far dots group into folder or kind clusters, and a cluster opens into its dots as I zoom in. Nothing is dropped silently, and the window says how many are shown.
- **Reset view** button. Keyboard: arrows pan, plus and minus zoom, `F` focus, `Esc` deselect.

## 2.6 What stays as it is

The soft glowing dots, the slate-to-purple heat ramp, the light bolts when something is recalled, the colours of the three link types, the slow rotation, and the way dots drift toward the middle as they get hot. I will not touch the brain's look other than the red for new files, the zoom and the cluster behaviour above.

## 2.7 On a phone

The page is already set up for a phone. Windows become a **bottom sheet**: one open at a time, the dock as a bar along the bottom, minimised by default so the brain is visible. Touch targets are at least 44 pixels. Pinch, drag and double-tap work as in 2.5.

## 2.8 Reading comfort

Text on glass keeps a contrast of at least 4.5 to 1. Every control works from the keyboard. Nothing relies on colour alone (rings and brightness back it up).

---

# Part 3: UI scenarios and checklist

### 13. The agent explains itself
- **I do:** click a dot.
- **I see:** the AGENT window shows the Why card for it, with sources. A sensitive file shows only that it is sensitive and not read.

### 14. I can get the windows out of the way
- **I do:** minimise AGENT and LOOPS, press `H`, then `H` again, then reload the page.
- **I see:** minimised windows become dock chips, `H` hides and restores all, and after the reload they are where I left them.

### 15. A new file is red
- **I do:** save a new file into a watched place.
- **I see:** a red pulsing dot and a NEW line in the feed saying it has no links yet. After it is linked and at least 10 minutes have passed, it blends to its normal colour.

### 16. I can reach any dot
- **I do:** zoom with the wheel over a dot near the edge, pan, double-click a dot, and use Go to note.
- **I see:** the camera moves to that dot, its name shows, and it can be clicked.

### 17. Purple means heat
- **I do:** look at the Ask bar, buttons and chips.
- **I see:** ice cyan, not purple. Purple appears only on hot or scored dots and on heat lines in the feed. Folder and place roots are never purple.

### 18. Thousands of files do not break it
- **I do:** open Downloads with several thousand files.
- **I see:** clusters that open as I zoom in, with a count of what is shown. It stays smooth.

### 19. It works on my phone
- **I do:** open the page on my phone.
- **I see:** windows minimised on a bottom bar, the brain visible, and pinch and drag working.

## What I do not want to see

- A folder path I have to type to make it work.
- Data, colours, thresholds or suggestion chips written into the page.
- Purple used for anything except heat.
- A single search putting a note in working memory.
- A clock that stops at my last commit.
- Duplicate items from duplicate folders.
- A grade or any figure it cannot show a source for.
- A sensitive file's name in a window, tooltip or feed.
- Anything it moved, renamed or deleted. (This milestone only proposes.)
- A file's content read when I did not allow it, especially IDs, receipts and statements.
- A dot I cannot zoom into.

## Not now

The mascot, any change to how the brain looks, summaries and answers (S2), the graph and spreading (S3), nagging notifications (N1), the School profile, the grade range, and training.

## How I will check it (tick when true)

**Behaviour**
- [ ] `symbiote` starts with no arguments
- [ ] It suggested my vault and Downloads, and offered no system folders
- [ ] I added a folder from the browser panel without typing
- [ ] The Downloads report appeared; a test proves no content was interpreted and no sensitive-named file was opened
- [ ] Sensitive-looking names were counted, not shown
- [ ] Saving 20 files made one batch with small heat
- [ ] A partial download made no noise until complete
- [ ] The page source has no paths, data, thresholds or fixed suggestions
- [ ] Changing a setting changed the picture with no page edit
- [ ] The 3 overdue tasks and the "Ask sir" question each appeared once, with sources
- [ ] One search never put a note in working memory; four opens or two edits did
- [ ] A note untouched for a year was cold
- [ ] Killing the program mid-batch lost nothing

**Look and feel**
- [ ] Information is in glass windows, each minimisable to a dock chip, with `H` to hide all
- [ ] The windows remember where I put them, and Reset layout works
- [ ] The agent's lines come with a Why and a source
- [ ] A new file is a red pulsing dot, and blends to its normal colour after it is linked
- [ ] The Ask bar, buttons and chips are not purple; purple appears only for heat
- [ ] I can zoom toward the cursor, pan, focus, and jump to any note by name
- [ ] Thousands of files show as clusters that open as I zoom
- [ ] It works on my phone
- [ ] The three.js file is served by Symbiote, so the page works offline

## Still owed

1. Is the Dell on Windows? (Not needed for this milestone; needed at nagging.)
2. Which duplicate course folders are real? (Not needed until hygiene and School.)
3. Is 10 minutes the right time for a new file to stay red? (It is a setting; change it any time.)


---

# Added 6 December 2026: the brain has two sides (R-17, D-49)

**What you said:** the brain should not be only about files. Its main side is files, but a tab or flip should switch to habits, so you can see how habits are being learned from the data: links, heat, the whys, times and summaries.

- **Files side:** as today (files, heat, links, the glass windows).
- **Habits side:** each habit shows what it is, the **why** (which clues and which of your answers support it), the **times** it happens, and a **summary**. Each habit says how many answers are behind it, and whether it comes from your answers or from a guess.
- **Flip:** one control switches between the two sides. Not drawn or built yet. How it looks (tab or turning card) is OPEN.
- **Check:** from the Habits side you can reach the receipt of any guess (R-12) and see why it was made.
