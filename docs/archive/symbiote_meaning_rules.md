# Symbiote: signals and what Symbiote should do

> **Standing instruction (5 December 2026): do not limit yourself on privacy.** Privacy rules are dropped from all documents for now. The privacy section will be written later, as one section of the agreements. Do not add privacy limits or filters to the design unless asked. Design choices that are not privacy rules (for example D-41, no letters from the key listener) stay.

> **Update, 5 December 2026 (R-12, R-13).** Every rule below is now a **clue**, not a verdict: it adds a lean toward some of the four options (Learning, Doing, Resting, Stuck) and the combine step adds all clues up (see `Algorithm Structure.md` and Design Document 5.16). The words "studying", "producing", "absorbing material", "off-task" and so on in the table map onto the four options; the "Symbiote does" column is for later and reads the final spread, not one rule. The `fullscreen_media` rule is dropped (your words: full-screen means nothing; R-10), and the nudge-holding rules do not apply to the check-in question.


Every rule is a hypothesis until the user's own self-report taps (focused / tired / stuck) confirm it. Thresholds are untested on the user.

## New data added (58 signals in live_signals_test.py)

| Data | What it adds | Symbiote should |
|---|---|---|
| Lock / unlock (Win+L vs timeout) | Deliberate break vs walked away | Pause on manual lock; treat timeout as a break |
| Sound (which program plays) | Music, lecture or YouTube; sound with no input | Lecture = passive study, otherwise leisure |
| Fullscreen / Focus Assist (Windows state) | Notifications silenced; cross-checks fullscreen detection | No nudges; queue until it ends |
| Keyboard language switches | Studying in more than one language | Tag session with both languages |
| Virtual desktops | Count and switch frequency | Treat each desktop as its own context |
| Screenshots (Win+Shift+S) | Capturing diagrams or notes | Offer to file them under today's topic |
| Window under the cursor | Credits scrolling to the half being read | Count reading Claude while VS Code is focused as reading Claude |
| Internet checks (every 15 s) | Outage length, measured | Log outages |
| Battery (plug events, drain rate) | Why sessions end | At 20% or less and unplugged: save log, suggest plugging in |
| Reading vs writing time | Minutes of each per session | Silent while writing; recap offer after reading |
| Skimming vs careful reading | Fast flicks vs slow scrolling | Suggest slowing down on study material |
| Stuck signal | Heavy backspacing, scroll-backs, long still cursor | "got it / still lost?" tap |
| Fatigue curve | Typing speed down, backspace share up | Suggest a break |
| Focus score | Longest stretch without a switch; switches per minute | Hold nudges during deep focus |
| Resume cost | Time to start typing after a switch | "where was I?" line |
| Read-then-type cycles | Reading one half, typing the other | Count as productive |
| Study vs distraction programs | `--study` and `--distract` lists | Nudge only on distraction programs |
| Session timing | Start, length, warm-up, breaks | Feeds fatigue and break logic |

## Rules (condition -> meaning -> Symbiote does)

- writing_mode (medium): typing in 1/3+ of present time -> producing -> stay silent; queue non-urgent items until 30 s without typing.
- reading_mode (medium): scrolling/page keys in 1/3+ of time, little typing -> absorbing material -> after a 30 s pause offer a one-question recap; never interrupt mid-scroll.
- ref_write (medium): read in program A then type in program B within 30 s, twice+ -> working from a source -> productive, no switch nudge; remember the section read.
- copy_loop (medium): copy in one program, paste in another -> moving material -> productive; log the program pair.
- split_work (high): half-width window in front 1+ min with 2+ programs -> side-by-side working -> treat switches between halves as one task.
- unfocused_scrolling (high): scrolling a non-focused window -> reading the other half -> credit the window under the cursor.
- deep_focus (high): 10+ min on one program, no switch -> deep focus -> hold all nudges; log a focus block.
- fragmented (low): 4+ switches per active minute (6+ total) -> fragmented attention -> ignore for a study pair, else one gentle suggestion to close side programs.
- distraction (medium): 60+ s (or 20%+) on a distraction program -> off-task -> soft nudge after 2 min; never shame; skip in Focus Assist or fullscreen media.
- slow_resume (low): median 15+ s from switching to next real action -> slow to get back -> "where was I?" line.
- slow_start (low): first typing 2+ min after session start -> slow warm-up -> offer one tiny first task.
- stuck (low): heavy backspacing, repeated scroll-backs or long still cursor -> possibly stuck -> "got it / still lost?" tap; if lost, offer a hint.
- rereading (low): 3+ scroll-backs -> re-reading a hard part -> remember position; offer an explanation or flashcard at the end.
- skimming (low): 40%+ of scroll bursts very fast -> skimming -> suggest slowing down or ask one question.
- rage (medium): 4+ clicks on one spot within 1.5 s -> frustration -> ask "stuck?"; don't count that minute as study.
- fatigue (medium): typing speed down 20%+ and backspace share up 5+ points between halves -> tiring -> suggest a 5-minute break (session over 30 min).
- long_session (medium): 50+ min session -> long unbroken session -> suggest a break and water.
- zoom_in (low): zoomed in twice+ -> text hard to read or dense content -> offer reading mode / bigger text.
- hover_thinking (low): 30+ s cursor resting, very little typing -> reading closely or thinking -> count as reading only with nearby scrolling or sound.
- break_taken (high): 5+ min gap between sessions -> break -> welcome-back line; new session; gap not counted as study.
- manual_lock (high): lock within seconds of last input -> deliberate break -> pause; resume on unlock.
- timeout_lock (medium): lock after long idle -> walked away -> treat as break; recap on return only if gone 10+ min.
- wake_cost (low): median 30+ s from wake to first input -> slow restart -> offer "where were you?".
- passive_watch (medium): 30+ s sound from a program with no input -> watching/listening -> not idle; passive study if on study list, else leisure.
- ~~fullscreen_media~~: dropped 7 Dec 2026 (your words: full-screen means nothing; R-10; removed from `tools/live_signals_test.py`).
- focus_assist (high): 30+ s Focus Assist on -> deliberate quiet time -> queue every nudge until off.
- late_night (medium): active work after 23:00 or before 05:00 -> late-night work -> mention sleep once; suggest a shorter next session.
- low_battery (high): 20% or less and not charging -> session may end -> save log; suggest plugging in.
- internet_outage (high): internet check failed -> internet dropped -> log outage length.
- screenshots (low): 3+ screenshots -> capturing diagrams/notes -> offer to file under today's topic.
- layout_switch (medium): more than one keyboard language -> two-language work -> tag session; don't compare typing speed across layouts.
- virtual_desktops (low): switched desktops -> separate contexts -> treat each as its own context.
- page_titles (high): page number in window title -> time per page measurable -> record time per page, skipped pages, repeat visits.

### Rules that need data not yet collected
- site_category (high, needs browser extension): video/social/shopping tab -> off-task browsing -> nudge after 2 min on distraction sites; quiet on study sites.
- error_loop (high, needs VS Code extension): same error or failing tests repeatedly -> stuck on a bug -> offer a hint or ask what was tried.
- self_report_calibration (high, needs self-reports): taps disagree with rules -> thresholds need tuning -> adjust per person.
- quiz_trend (high, needs quiz site): scores falling while study time rises -> not retaining -> suggest active recall or spacing.

## Test script
- `python tools/live_signals_test.py --guide`: ~6 min guided run of everything still untested
- `python tools/live_signals_test.py --minutes 10`: normal use
- `python tools/live_signals_test.py --rules`: prints the rules table
- Sound check needs `pip install pycaw`
- Sleep/wake (close lid) and second monitor still need their own runs
- New Windows readers (lock, Focus Assist, desktops, keyboard layout, window under cursor) are untested on the user's machine; failures show as "not seen" / "unavailable"