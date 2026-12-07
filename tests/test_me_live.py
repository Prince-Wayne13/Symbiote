import os, sys, datetime
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'src', 'learning'))
import numpy as np
import symbiote_timetable as tt
import symbiote_me as me


def day_slots(date, hour=14, minutes=60, pdf=0.0, keys=0, sound=0.0):
    out = []
    base = datetime.datetime.combine(date, datetime.time(hour)).timestamp()
    for m in range(minutes):
        out.append((base + 60 * m, {'front_secs': {'code.exe': 60.0}, 'away_secs': 0.0, 'switches': 1,
                                    'page_kind_secs': {'pdf': pdf}, 'input': {'typing_keys': keys},
                                    'device': {'sound_secs': sound}}))
    return out


def test_day_matrix_has_one_row_per_busy_day_and_skips_tiny_days():
    d0 = datetime.date(2026, 11, 1)
    slots = day_slots(d0) + day_slots(d0 + datetime.timedelta(days=1), minutes=2)   # 2 minutes = 120 s, under the floor
    days, M, dims = tt.day_matrix(slots)
    assert days == [d0] and M.shape == (1, len(dims)) and abs(M[0, :24].sum() - 1.0) < 1e-9


def test_minutes_without_input_or_device_add_nothing_to_those_columns():
    d0 = datetime.date(2026, 11, 1)
    slots = [(t, {k: v for k, v in sl.items() if k not in ('input', 'device')}) for t, sl in day_slots(d0)]
    days, M, dims = tt.day_matrix(slots)
    assert M[0, dims.index('typing_per_hour')] == 0.0 and M[0, dims.index('sound_share')] == 0.0


def test_me_reads_live_days_and_says_not_enough_under_14_days():
    d0 = datetime.date(2026, 11, 1)
    slots = sum([day_slots(d0 + datetime.timedelta(days=i)) for i in range(5)], [])
    r = me.Me(None).unusual_days(live=tt.day_matrix(slots))
    assert r['enough_data'] is False and r['days_seen'] == 5


def test_me_finds_a_day_that_is_unlike_your_other_days():
    d0 = datetime.date(2026, 11, 1)
    slots = []
    for i in range(20):
        rng = np.random.default_rng(i)
        slots += day_slots(d0 + datetime.timedelta(days=i), hour=14 + int(rng.integers(0, 2)), minutes=int(55 + rng.integers(0, 10)),
                           pdf=float(rng.integers(0, 5)), keys=int(8 + rng.integers(0, 4)), sound=0.0)
    odd = d0 + datetime.timedelta(days=20)
    slots += day_slots(odd, hour=2, minutes=200, pdf=55.0, keys=0, sound=58.0)       # 3 a.m., all PDF and sound, no typing
    r = me.Me(None).unusual_days(live=tt.day_matrix(slots))
    assert r['enough_data'] and r['days_seen'] == 21
    assert r['unusual'] and r['unusual'][0][0] == odd.isoformat()
