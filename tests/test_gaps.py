"""Watcher-off gaps (measure) and the keep-running tool."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'src', 'learning'))
import symbiote_measure as M

def test_gaps_are_found_and_are_not_away():
    base = 1_800_000_000
    front = [{'t': base + i * 30, 'exe': 'code.exe'} for i in range(10)]                 # steady heartbeat
    front += [{'t': base + 270 + 1800 + i * 30, 'exe': 'code.exe'} for i in range(3)]   # 30 minutes silent, then back
    gaps = M.find_gaps(front)
    assert len(gaps) == 1
    s, e = gaps[0]
    assert abs((e - s) - (1800 - M.HOLD + 30)) < 40
    away = [{'t': base + i * 30, 'exe': 'lockapp.exe', 'away': True} for i in range(40)]  # away is written, so no gap
    assert M.find_gaps(away) == []


def test_gap_running_to_the_end_of_the_data_is_reported_with_now():
    base = 1_800_000_000
    front = [{'t': base + i * 30} for i in range(5)]
    assert M.find_gaps(front) == []
    assert len(M.find_gaps(front, now=base + 4 * 30 + 600)) == 1


def test_keep_running_restarts_and_gives_up_on_a_crash_loop(tmp_path):
    sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'tools'))
    import keep_running as KR
    import logging
    logging.getLogger('symbiote_keep').handlers.clear()
    # a program that exits at once, three times: restarted each time, no sleeping in the test
    n = KR.run([sys.executable, '-c', 'pass'], wait=0, quick=20, max_quick=99, max_runs=3, log_dir=str(tmp_path), sleep=lambda s: None)
    assert n == 3
    log = (tmp_path / 'symbiote_data.log').read_text()
    assert log.count('starting the watcher') == 3 and 'stopped after' in log
    logging.getLogger('symbiote_keep').handlers.clear()
    n = KR.run([sys.executable, '-c', 'raise SystemExit(3)'], wait=0, quick=20, max_quick=2, max_runs=10, log_dir=str(tmp_path), sleep=lambda s: None)
    assert n == 2                                   # gave up after 2 quick crashes in a row
    assert 'not restarting' in (tmp_path / 'symbiote_data.log').read_text()
