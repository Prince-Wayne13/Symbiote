"""DC3: the time table, read for Algos. Standalone so it never conflicts with symbiote_algos.py.

    python learning/symbiote_timetable.py facts time_table.jsonl

Reads time_table.jsonl (written by symbiote_measure.py): one numeric row per minute, and plain weekly
facts from the live data. Says "not enough yet" under 30 active minutes (FR-55). Needs numpy.
"""
import json, sys, datetime, math
import numpy as np

DAY = 86400.0


# ───────────────────────── 3b. the time table (DC3) ─────────────────────────
def load_time_table(path):
    """Read time_table.jsonl written by symbiote_measure.py. Returns a list of (minute_start, slot dict),
    one per 1-minute slot that holds data, sorted by time."""
    out = []
    with open(path, encoding='utf-8') as f:
        for line in f:
            try:
                r = json.loads(line)
            except ValueError:
                continue
            for k, sl in (r.get('slots') or {}).items():
                out.append((r['t'] + 60 * int(k), sl))
    return sorted(out, key=lambda x: x[0])


def time_table_matrix(slots):
    """Numeric table, one row per minute: the new columns for the Algos / Me fingerprint.
    Columns: see TT_COLS. Time spent in Symbiote's own page is kept apart and not counted as active."""
    rows = []
    for t, sl in slots:
        fs = sl.get('front_secs') or {}
        own = fs.get('(symbiote)', 0.0)
        active = sum(v for k, v in fs.items() if k != '(symbiote)')
        pk = sl.get('page_kind_secs') or {}
        d = datetime.datetime.fromtimestamp(t)
        rows.append([t, d.hour, d.weekday(), active, own, sl.get('away_secs', 0.0), sl.get('switches', 0),
                     pk.get('pdf', 0.0), pk.get('video', 0.0), pk.get('ai_chat', 0.0), pk.get('docs', 0.0),
                     pk.get('code', 0.0), pk.get('social', 0.0), pk.get('mail', 0.0), pk.get('search', 0.0),
                     sl.get('playing_secs', 0.0), sl.get('split_secs', 0.0), sl.get('page_changes', 0)])
    return np.array(rows, dtype=float).reshape(-1, len(TT_COLS))


TT_COLS = ['t', 'hour', 'weekday', 'active_s', 'own_page_s', 'away_s', 'switches', 'pdf_s', 'video_s', 'ai_chat_s',
           'docs_s', 'code_s', 'social_s', 'mail_s', 'search_s', 'playing_s', 'split_s', 'page_changes']


def time_table_facts(slots, week_end=None, min_minutes=30):
    """Plain facts from the live data for the weekly block. Says 'not enough yet' under min_minutes of active time."""
    if not slots:
        return {'enough': False, 'why': 'no time table rows'}
    M = time_table_matrix(slots)
    end = M[-1, 0] + 60 if week_end is None else week_end
    M = M[(M[:, 0] >= end - 7 * DAY) & (M[:, 0] <= end)]
    c = {n: i for i, n in enumerate(TT_COLS)}
    active_min = float(M[:, c['active_s']].sum()) / 60
    if active_min < min_minutes:
        return {'enough': False, 'why': 'only %.0f active minutes seen, need %d' % (active_min, min_minutes)}
    prog = {}
    for t, sl in slots:
        if end - 7 * DAY <= t <= end:
            for k, v in (sl.get('front_secs') or {}).items():
                if k != '(symbiote)':
                    prog[k] = prog.get(k, 0.0) + v
    top_prog = sorted(prog.items(), key=lambda kv: -kv[1])[:5]
    hours = np.zeros(24)
    for h, a in zip(M[:, c['hour']].astype(int), M[:, c['active_s']]):
        hours[h] += a
    return {
        'enough': True,
        'active_minutes': round(active_min, 1),
        'away_minutes': round(float(M[:, c['away_s']].sum()) / 60, 1),
        'own_page_minutes': round(float(M[:, c['own_page_s']].sum()) / 60, 1),
        'top_programs_min': [(k, round(v / 60, 1)) for k, v in top_prog],
        'pdf_minutes': round(float(M[:, c['pdf_s']].sum()) / 60, 1),
        'video_minutes': round(float(M[:, c['video_s']].sum()) / 60, 1),
        'ai_chat_minutes': round(float(M[:, c['ai_chat_s']].sum()) / 60, 1),
        'split_minutes': round(float(M[:, c['split_s']].sum()) / 60, 1),
        'switches_per_active_hour': round(float(M[:, c['switches']].sum()) / max(active_min / 60, 1e-9), 1),
        'peak_active_hour': int(hours.argmax()) if hours.sum() else None,
    }


# ───────────────────────── DC4: one row per day for Me ─────────────────────────
LIVE_DAY_DIMS = [f'hour_{h}' for h in range(24)] + ['active_min', 'away_share', 'pdf_share', 'video_share', 'ai_chat_share',
                                                    'typing_per_hour', 'switches_per_hour', 'sound_share']


def day_matrix(slots, min_active_s=300.0):
    """One row per calendar day from the live data, the same idea as Me's file-event day matrix but from the time
    table: when you were active (24 hour shares), how long, how much of the day you were away, the share of active
    time on PDFs, videos and AI chats, typing and switching per active hour, and the share of active time with sound.
    Days with under `min_active_s` of active time are left out (a day of 40 seconds says nothing about you).
    Returns (days, matrix, dims). Minutes with no input line or no device line add nothing to those columns."""
    by = {}
    for t, sl in slots:
        by.setdefault(datetime.date.fromtimestamp(t), []).append((t, sl))
    days, rows = [], []
    for d in sorted(by):
        h = np.zeros(24)
        act = away = pdf = vid = ai = keys = sw = snd = 0.0
        for t, sl in by[d]:
            fs = sl.get('front_secs') or {}
            a = sum(v for k, v in fs.items() if k != '(symbiote)')
            h[datetime.datetime.fromtimestamp(t).hour] += a
            act += a
            away += sl.get('away_secs', 0.0)
            pk = sl.get('page_kind_secs') or {}
            pdf += pk.get('pdf', 0.0); vid += pk.get('video', 0.0); ai += pk.get('ai_chat', 0.0)
            keys += (sl.get('input') or {}).get('typing_keys', 0)
            sw += sl.get('switches', 0)
            snd += min(a, (sl.get('device') or {}).get('sound_secs') or 0.0)
        if act < min_active_s:
            continue
        hrs = act / 3600.0
        days.append(d)
        rows.append(np.r_[h / max(h.sum(), 1e-9), math.log1p(act / 60), away / max(act + away, 1e-9),
                          min(1.0, pdf / act), min(1.0, vid / act), min(1.0, ai / act),
                          math.log1p(keys / hrs), math.log1p(sw / hrs), min(1.0, snd / act)])
    return days, np.array(rows).reshape(-1, len(LIVE_DAY_DIMS)), LIVE_DAY_DIMS


if __name__ == '__main__':
    if len(sys.argv) >= 3 and sys.argv[1] == 'facts':
        print(json.dumps(time_table_facts(load_time_table(sys.argv[2])), indent=2, ensure_ascii=False))
    else:
        print(__doc__)
