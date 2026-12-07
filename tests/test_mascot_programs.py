"""SH12 in the mascot: the question about a program follows a tapped answer, and only that."""
import os, sys, json
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, 'src', 'learning'))
import symbiote_mascot as m
import symbiote_checkin as ck
import symbiote_programs as pr


def bot(d, monkeypatch):
    monkeypatch.setattr(m, 'DATA_DIR', str(d))
    (d / 'program_uses.json').write_text(json.dumps({'uses': {'figma.exe': 5}}))
    b = m.Mascot.__new__(m.Mascot)
    b.flow_after, b.checkin_mod, b.sched = None, ck, ck.Scheduler()
    b.shown, b.opened = [], []
    b.show_checkin = lambda: b.shown.append(b.flow.question())
    b.destroy_bubble = lambda: None
    b.arm_checkin = lambda s: None
    b.open_page = b.opened.append
    b.flow = ck.CheckinFlow(str(d))
    return b


def test_asked_after_a_tap_and_something_new_opens_setup(tmp_path, monkeypatch):
    b = bot(tmp_path, monkeypatch)
    b.checkin_tap('doing')
    assert b.shown and 'Figma 5 times' in b.shown[-1] and b.flow.exe == 'figma.exe'
    b.checkin_tap('something_else')
    assert b.flow is None and b.opened == ['setup?program=figma.exe']
    assert len(ck.read_jsonl(str(tmp_path / 'answers.jsonl'))) == 1      # a program answer is not a check-in answer


def test_not_asked_after_skip_or_a_timeout(tmp_path, monkeypatch):
    b = bot(tmp_path, monkeypatch)
    b.checkin_tap('skip')
    assert b.flow is None and not b.shown
    b.flow = ck.CheckinFlow(str(tmp_path))
    b.finish_checkin()
    assert b.flow is None and not b.shown and pr.pending(str(tmp_path))
