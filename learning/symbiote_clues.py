"""Stage C, CLUE (GU1). Each clue reads ONE measure from a 1-minute slot of the time table and leans toward the four
options (learning, doing, resting, stuck; R-13). A clue never decides anything alone.

evaluate(slot, ctx) returns one record per clue, ALWAYS, also for silent clues and clues with no data (D-50), so a
past day can be re-scored when the weights change:
  {name, family, measure, n, full_n, fired, lean, strength, base_strength}
  measure   the raw number the clue looked at (None = no data in that minute)
  n         how many lines or seconds are behind the measure; strength falls when n < full_n (thin data)
  lean      {option: -1..+1}, only when fired, else all zero
  strength  base strength * min(1, n / full_n); 0 when there is no data (a group with no data adds zero, R-17.4)

Every number below is a STARTING GUESS (Design 5.16, stage C). Your answers change them (stage H).
"""
import json

CLUES_VERSION = 'gu1-4'
OPTIONS = ('learning', 'doing', 'resting', 'stuck')
BROWSERS = {'chrome.exe', 'msedge.exe', 'brave.exe', 'opera.exe', 'vivaldi.exe', 'firefox.exe', 'chromium.exe'}


def L(learning=0.0, doing=0.0, resting=0.0, stuck=0.0):
    return {'learning': learning, 'doing': doing, 'resting': resting, 'stuck': stuck}


ZERO = L()


def _inp(slot):
    return slot.get('input')


def _typing(slot):
    i = _inp(slot)
    return i['typing_keys'] if i else None


def _in_n(slot):
    i = _inp(slot)
    return (i.get('seconds') or 0.0, 45.0) if i else (0, 45.0)      # seconds of input listening behind the minute


def _front_n(slot):
    return slot.get('front_n', 0), 3


def _browser_n(slot):
    return slot.get('browser_n', 0), 2


# ───────────────────────── one function per clue: slot, ctx -> (measure, n, full_n, lean or None) ─────────────────────────
def _page(kind, lean, need=20.0, extra=None):
    def f(slot, ctx):
        n, full = _browser_n(slot)
        if n == 0:
            return None, 0, full, None
        secs = (slot.get('page_kind_secs') or {}).get(kind, 0.0)
        if secs < need:
            return secs, n, full, None
        out = dict(lean)
        if extra:
            out = extra(slot, out)
        return secs, n, full, out
    return f


def _pdf_extra(slot, lean):                # slow scrolling and no typing make a PDF page stronger (Design 5.16)
    i = _inp(slot)
    if i and i['typing_keys'] == 0 and i['scroll_events'] > 0:
        lean['learning'] = min(1.0, lean['learning'] + 0.3)
    return lean


def _video(slot, ctx):
    n, full = _browser_n(slot)
    if n == 0:
        return None, 0, full, None
    secs = (slot.get('page_kind_secs') or {}).get('video', 0.0)
    # the extension's "playing" misses a lot (real data 6 Dec: 27 minutes of Chrome sound the extension called not playing),
    # so sound from a browser program counts as playing too
    snd = ((slot.get('device') or {}).get('sound_programs')) or {}
    play = max(slot.get('playing_secs', 0.0), sum(v for k, v in snd.items() if k in BROWSERS))
    if secs < 20.0 or play < 20.0:
        return secs, n, full, None
    return secs, n, full, L(learning=0.3, resting=0.3)     # a lecture and music look the same; answers decide


def typing_share(slot, ctx):
    k = _typing(slot)
    n, full = _in_n(slot)
    if k is None:
        return None, 0, full, None
    return k, n, full, (L(doing=1.0, resting=-0.8, learning=-0.2) if k >= 10 else None)


def backspace_heavy(slot, ctx):
    i = _inp(slot)
    n, full = _in_n(slot)
    if not i:
        return None, 0, full, None
    k = i['typing_keys']
    share = round(i['backspaces'] / k, 3) if k else 0.0
    return share, n, full, (L(doing=0.5, stuck=0.3) if k >= 10 and share >= 0.15 else None)   # NOT stuck alone


def scroll_slow(slot, ctx):
    i = _inp(slot)
    n, full = _in_n(slot)
    if not i:
        return None, 0, full, None
    notches = i['notches_down'] + i['notches_up']
    ok = i['scroll_events'] >= 5 and notches <= 20 and i['typing_keys'] < 5
    return notches, n, full, (L(learning=0.6, resting=-0.4) if ok else None)


def scroll_back(slot, ctx):                  # proxy: scrolled both ways in the minute (low confidence)
    i = _inp(slot)
    n, full = _in_n(slot)
    if not i:
        return None, 0, full, None
    both = min(i['notches_down'], i['notches_up'])
    return both, n, full, (L(learning=0.4, stuck=0.4, resting=-0.3) if both >= 2 else None)


def cursor_still(slot, ctx):
    i = _inp(slot)
    n, full = _in_n(slot)
    if not i:
        return None, 0, full, None
    still = i['mouse_px'] < 30 and i['typing_keys'] < 3 and slot.get('away_secs', 0.0) < 30
    return i['mouse_px'], n, full, (L(learning=0.3, stuck=0.3, doing=-0.4) if still else None)


def switch_many(slot, ctx):
    """The SIGNAL is unchanged: program switches in the minute. Its MEANING depends on the spread (7 Dec, your rule:
    tune the meaning, not the signal). Four or more switches among at most two programs is going back and forth
    while working (Chrome and VS Code on your real day): a small lean to Doing and Learning, nothing against them.
    Four or more among three or more programs is churn: the old stuck / resting lean."""
    n, full = _front_n(slot)
    if n == 0:
        return None, 0, full, None
    sw = slot.get('switches', 0)
    if sw < 4:
        return sw, n, full, None
    progs = [k for k in (slot.get('front_secs') or {}) if k != '(symbiote)']
    if len(progs) <= 2:
        return sw, n, full, L(doing=0.3, learning=0.2, stuck=-0.2)
    return sw, n, full, L(stuck=0.5, resting=0.4, learning=-0.6)


def idle_long(slot, ctx):
    n, full = _front_n(slot)
    if n == 0:
        return None, 0, full, None
    a = slot.get('away_secs', 0.0)
    return a, n, full, (L(resting=1.0, learning=-0.8, doing=-0.8, stuck=-0.5) if a >= 30 else None)


def click_burst(slot, ctx):
    i = _inp(slot)
    n, full = _in_n(slot)
    if not i:
        return None, 0, full, None
    r = i['rage_clicks']
    return r, n, full, (L(stuck=1.0, doing=-0.5) if r >= 1 else None)


def file_edit(slot, ctx):
    f = slot.get('files')
    if f is None:
        return None, 0, 1, None
    k = f['acts'].get('modify', 0) + f['acts'].get('create', 0)
    return k, 1, 1, (L(doing=1.0, resting=-0.6) if k >= 1 else None)


def file_open_no_edit(slot, ctx):
    f = slot.get('files')
    if f is None:
        return None, 0, 1, None
    o = f['acts'].get('open', 0)
    k = f['acts'].get('modify', 0) + f['acts'].get('create', 0)
    return o, 1, 1, (L(learning=0.7, doing=-0.2) if o >= 1 and k == 0 else None)


def file_open_burst(slot, ctx):
    f = slot.get('files')
    if f is None:
        return None, 0, 1, None
    o = f['acts'].get('open', 0)
    return o, 1, 1, (L(learning=0.4, stuck=0.4, resting=-0.3) if o >= 3 else None)    # gathering sources, or hunting


def _facts(slot):
    return (slot.get('files') or {}).get('front_facts')


def front_file_hot(slot, ctx):
    x = _facts(slot)
    if x is None:
        return None, 0, 1, None
    if not x.get('hot'):
        return 0, 1, 1, None
    return 1, 1, 1, (L(learning=0.6, resting=-0.4) if x.get('study') else L(doing=0.6, resting=-0.4))


def front_file_loop(slot, ctx):
    x = _facts(slot)
    if x is None:
        return None, 0, 1, None
    return int(bool(x.get('loop'))), 1, 1, (L(doing=0.6, resting=-0.4) if x.get('loop') else None)


def co_edit_group(slot, ctx):
    x = _facts(slot)
    if x is None:
        return None, 0, 1, None
    k = x.get('group', 0)
    if k < 1:
        return k, 1, 1, None
    share = x.get('group_study')
    return k, 1, 1, (L(learning=0.5, resting=-0.3) if share is not None and share >= 0.5 else L(doing=0.5, resting=-0.3))


def study_file(slot, ctx):
    """A file in one of your study folders was in front or used (setup)."""
    f = slot.get('files')
    if f is None or f.get('study') is None:
        return None, 0, 1, None
    return int(f['study']), 1, 1, (L(learning=0.8, resting=-0.4) if f['study'] else None)


PAGE_LEANS = {'pdf': L(learning=0.7, resting=-0.6), 'video': L(learning=0.3, resting=0.3),
              'ai_chat': L(learning=0.4, doing=0.4, resting=-0.6), 'social': L(resting=0.8, learning=-0.5),
              'mail': L(doing=0.6, learning=-0.4)}


def layout_split(slot, ctx):
    """Two pages side by side: the OTHER pane's page kind adds its lean too (the front pane has its own page clue)."""
    n, full = _browser_n(slot)
    if n == 0:
        return None, 0, full, None
    secs = slot.get('split_secs', 0.0)
    other = {k: v for k, v in (slot.get('other_pane_secs') or {}).items() if k in PAGE_LEANS and v > 0}
    total = sum(other.values())
    if secs < 20.0 or total < 20.0:
        return secs, n, full, None
    return secs, n, full, {o: sum(PAGE_LEANS[k][o] * v for k, v in other.items()) / total for o in OPTIONS}


def mouse_heavy(slot, ctx):
    """Lots of mouse movement or dragging with little typing: drawing, design, arranging things."""
    i = _inp(slot)
    n, full = _in_n(slot)
    if not i:
        return None, 0, full, None
    busy = i['typing_keys'] < 10 and (i.get('drags', 0) >= 4 or i['mouse_px'] >= 8000)
    return i['mouse_px'], n, full, (L(doing=0.5, resting=-0.2) if busy else None)


HOUR_BLOCKS = ('night', 'morning', 'afternoon', 'evening')


def hour_block(hour):
    return HOUR_BLOCKS[int(hour) // 6]


def time_of_day(slot, ctx):
    """A habit learned only from your answers (stage H): silent until the learner has enough answers at this time of day.
    It says nothing about the minute itself, so it never counts as data (see 'context' in evaluate)."""
    hour = (ctx or {}).get('hour')
    if hour is None:
        return None, 0, 1, None
    lean = ((ctx or {}).get('tod') or {}).get(hour_block(hour))
    return hour, 1, 1, (dict(lean) if lean else None)


def app_label(slot, ctx):
    """The program in front is on one of your setup lists (stage F). Without lists there is no data. A browser is
    'both' and leans neither way."""
    lists = (ctx or {}).get('app_lists') or {}
    n, full = _front_n(slot)
    secs = slot.get('front_secs') or {}
    if not lists or not secs or n == 0:
        return None, 0, full, None
    exe = max(secs, key=secs.get)
    if exe in BROWSERS:
        return exe, n, full, None
    on = [opt for opt in ('doing', 'learning') if exe in [x.lower() for x in lists.get(opt, [])]]
    if not on:
        return exe, n, full, None
    if len(on) == 2:                        # on both lists: equal weight for each (R-14.3)
        return exe, n, full, L(doing=0.6, learning=0.6, resting=-0.3)
    return exe, n, full, (L(doing=1.0, resting=-0.3) if on[0] == 'doing' else L(learning=1.0, resting=-0.3))


def browser_tag_mine(slot, ctx):
    """Your own tag on the page in front (set in the extension's Options) matches one of your setup labels, e.g. a site
    you tagged \"Studying\" when you have a label of that name. The page then leans toward that label's kind. A tag that
    matches no label, or a name used under two different kinds, says nothing. Nothing is matched loosely."""
    kinds = (ctx or {}).get('tag_kinds') or {}
    n, full = _browser_n(slot)
    tag = (slot.get('top_tag') or '').strip().lower()
    if not kinds or n == 0 or not tag:
        return None, 0, full, None
    on = kinds.get(tag) or []
    if len(on) != 1:
        return tag, n, full, None
    k = on[0]
    lean = {'learning': L(learning=0.9, resting=-0.3), 'doing': L(doing=0.9, resting=-0.3),
            'resting': L(resting=0.9, learning=-0.3, doing=-0.3), 'stuck': L(stuck=0.6)}[k]
    return tag, n, full, lean


def pdf_reader(slot, ctx):
    """The program you said you read PDFs in (setup) is in front. A browser is left to page_pdf."""
    want = ((ctx or {}).get('pdf_program') or '').lower()
    n, full = _front_n(slot)
    if not want.endswith('.exe') or want in BROWSERS or n == 0:
        return None, 0, full, None
    secs = (slot.get('front_secs') or {}).get(want, 0.0)
    return secs, n, full, (L(learning=0.7, resting=-0.5) if secs >= 20.0 else None)


def _second_clue(slot):
    """A weak title word only counts when something else agrees: the page is playing, or the sound reader hears sound (R-18)."""
    d = slot.get('device') or {}
    return (slot.get('playing_secs') or 0.0) >= 20.0 or (d.get('sound_secs') or 0.0) >= 20.0


def _title(side, lean_strong, lean_weak, need=20.0):
    def f(slot, ctx):
        n, full = _browser_n(slot)
        tw = slot.get('title_words')
        if n == 0 or tw is None:
            return None, 0, full, None
        lean = tw.get('lean_secs') or {}
        strong, weak = lean.get(side, 0.0), lean.get(side + '_needs_second_clue', 0.0)
        if strong >= need:
            return strong, n, full, dict(lean_strong)
        if weak >= need and _second_clue(slot):
            return weak, n, full, dict(lean_weak)
        return max(strong, weak), n, full, None          # no match, or a weak word alone: says nothing, never against
    return f


def sound_on(slot, ctx):
    """Sound from any program with nobody typing: watching or listening (rule passive_watch). Alone it is a weak clue."""
    d = slot.get('device')
    if not d or d.get('sound_secs') is None:
        return None, 0, 45.0, None                          # no device line, or the sound reader was unavailable
    n = d.get('seconds') or 0.0
    secs = d['sound_secs']
    k = _typing(slot)
    return secs, n, 45.0, (L(resting=0.4, learning=0.2) if secs >= 30.0 and (k is None or k < 10) else None)


# name -> (family, base strength, function). Strength is higher for obvious facts, lower for weak clues (R-17.3).
CLUES = {
    'app_label':         ('Program',    1.0, app_label),
    'page_pdf':          ('Browser',    0.8, _page('pdf', L(learning=0.7, resting=-0.6), extra=_pdf_extra)),
    'page_video_sound':  ('Browser',    0.4, _video),
    'page_ai_chat':      ('Browser',    0.5, _page('ai_chat', L(learning=0.4, doing=0.4, resting=-0.6))),
    'page_social':       ('Browser',    0.6, _page('social', L(resting=0.8, learning=-0.5))),
    'page_mail':         ('Browser',    0.6, _page('mail', L(doing=0.6, learning=-0.4))),
    'page_title_resting':  ('Title words', 0.4, _title('resting', L(resting=0.7, learning=-0.3), L(resting=0.4))),
    'page_title_learning': ('Title words', 0.4, _title('learning', L(learning=0.7, resting=-0.3), L(learning=0.4))),
    'sound_on':          ('Sound',      0.3, sound_on),
    'typing_share':      ('Typing',     0.8, typing_share),
    'backspace_heavy':   ('Typing',     0.4, backspace_heavy),
    'scroll_slow':       ('Scrolling',  0.4, scroll_slow),
    'scroll_back':       ('Scrolling',  0.25, scroll_back),
    'cursor_still':      ('Stillness',  0.2, cursor_still),
    'idle_long':         ('Stillness',  1.0, idle_long),
    'switch_many':       ('Switching',  0.15, switch_many),
    'click_burst':       ('Clicking',   0.5, click_burst),
    'file_edit':         ('Files',      0.6, file_edit),
    'file_open_no_edit': ('Files',      0.4, file_open_no_edit),
    'file_open_burst':   ('Files',      0.3, file_open_burst),
    'study_file':        ('Files',      0.7, study_file),
    'front_file_hot':    ('File history', 0.3, front_file_hot),
    'front_file_loop':   ('File history', 0.3, front_file_loop),
    'co_edit_group':     ('File history', 0.25, co_edit_group),
    'pdf_reader':        ('Program',    0.7, pdf_reader),
    'browser_tag_mine':  ('My tags',    0.6, browser_tag_mine),
    'layout_split':      ('Browser',    0.3, layout_split),
    'mouse_heavy':       ('Clicking',   0.2, mouse_heavy),
    'time_of_day':       ('Habit',      0.3, time_of_day),
}

CONTEXT_CLUES = ('time_of_day',)     # they describe the moment, not the work: never count as data on their own

# Designed but not built yet (and why), so nothing is silently missing:
NOT_BUILT = {}


def load_weights(path=None):
    """Optional {clue: strength} file; clues not in it keep their starting strength. Returns (weights, version)."""
    w = {k: v[1] for k, v in CLUES.items()}
    version = 'start'
    if path:
        with open(path, encoding='utf-8') as f:
            d = json.load(f)
        w.update({k: float(v) for k, v in (d.get('weights') or d).items() if k in CLUES})
        version = str(d.get('version', 'custom')) if 'weights' in d else 'custom'
    return w, version


def evaluate(slot, ctx=None, weights=None):
    out = []
    for name, (family, base, fn) in CLUES.items():
        b = (weights or {}).get(name, base)
        measure, n, full, lean = fn(slot, ctx or {})
        fired = lean is not None
        thin = min(1.0, n / full) if full else 0.0
        out.append({'name': name, 'family': family, 'measure': measure,
                    'n': round(n, 1) if isinstance(n, float) else n, 'full_n': full, 'fired': fired,
                    'lean': {o: round(lean.get(o, 0.0), 3) for o in OPTIONS} if fired else dict(ZERO),
                    'base_strength': b, 'strength': round(b * thin, 3) if measure is not None else 0.0,
                    'context': name in CONTEXT_CLUES})
    return out


def load_model(path=None):
    """What a guess needs from the learner: strengths, base chances and the time-of-day habit. Missing or damaged
    file -> the starting rules (the caller logs it)."""
    weights, version = load_weights(path)
    base = tod = None
    if path:
        with open(path, encoding='utf-8') as f:
            d = json.load(f) or {}
        base, tod = d.get('base'), d.get('tod')
    return {'weights': weights, 'version': version, 'base': base, 'tod': tod}
