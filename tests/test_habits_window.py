"""SH6 (the habits report) and SH11 (the own window, with the browser as the fallback)."""
import os, sys, json, time, pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, 'src', 'learning'))
import symbiote_habits as hb
import symbiote_clues as sc
import symbiote_checkin as ck
import symbiote_measure as sm
import symbiote_window as win


def typing_day(d, t0, minutes=40):
    """Real-shaped reader lines: Code in front, steady typing."""
    import symbiote_input as si
    with open(d / 'front.jsonl', 'w') as f, open(d / 'input.jsonl', 'w') as g:
        for i in range(minutes * 4):
            f.write(json.dumps({'t': t0 + 15 * i, 'type': 'front', 'exe': 'code.exe', 'title': 'a.py', 'idle': 1, 'away': False}) + '\n')
        for i in range(minutes):
            a = si.Aggregator()
            a.keys[si.TYPING[0]] = 80
            g.write(json.dumps(a.flush(t0 + 60 * i, 60)) + '\n')


def test_every_clue_has_plain_words():
    assert set(hb.CLUE_WORDS) == set(sc.CLUES)


def test_empty_folder_gives_an_honest_report(tmp_path):
    r = hb.report(str(tmp_path))
    assert r['history'] == [] and r['programs'] == [] and r['answers']['used'] == 0
    assert r['now']['guess'] is None and r['now']['why_none']


def test_answers_show_what_was_seen_and_what_moved(tmp_path):
    now = time.time()
    typing_day(tmp_path, now - 40 * 60)
    for ago in (20 * 60, 5 * 60):
        ck.record_answer(str(tmp_path / 'answers.jsonl'), ck.build_prompt(None), 'doing', None, now - ago, now - ago + 2)
    ck.record_ignored(str(tmp_path / 'answers.jsonl'), ck.build_prompt(None), now - 60)
    r = hb.report(str(tmp_path), now)
    assert r['answers'] == {'given': 2, 'skipped': 0, 'ignored': 1, 'used': 2}
    first = r['history'][-1]
    assert first['you'] == 'doing' and any(c['words'] == 'You were typing' for c in first['clues'])
    moved = {c['words']: (c['from'], c['to']) for c in first['changes']}
    assert moved['You were typing'][1] > moved['You were typing'][0]
    assert any(c['agreed'] == 2 for c in r['learned']['clues'])
    assert r['now']['guess'] == 'doing' and r['now']['clues']
    json.dumps(r)
    assert not os.path.exists(tmp_path / 'weights.json')        # looking changes nothing


def test_symbiotes_own_pages_and_window_are_not_your_activity():
    for title in (win.TITLE, 'Symbiote · habits - Google Chrome', 'Symbiote · setup',
                  'Symbiote · living memory', 'Symbiote: before you start'):
        assert title.startswith(sm.OWN_TITLES), title
    assert not 'Symbiote - Visual Studio Code'.startswith(sm.OWN_TITLES)


def test_only_known_pages_are_opened():
    assert win.clean_page('habits') == 'habits'
    assert win.clean_page('/setup?program=my app.exe') == 'setup?program=my%20app.exe'
    for bad in ('http://example.com/x', '../etc', 'api/shutdown', None):
        assert win.clean_page(bad) == ''


def test_window_falls_back_to_the_browser(monkeypatch):
    seen = []
    session = lambda: {'port': 1234}
    assert win.show('habits', session, loader=lambda: (None, 'no WebView2'), browser=seen.append) == 'browser'
    assert seen == ['http://127.0.0.1:1234/habits']

    class Broken:
        def create_window(self, *a, **k):
            raise RuntimeError('boom')
    assert win.show('', session, loader=lambda: (Broken(), None), browser=seen.append) == 'browser'

    class Good:
        def create_window(self, title, url, **k):
            seen.append((title, url))

        def start(self, gui, icon):
            assert os.path.isfile(icon)
            seen.append(gui)
    assert win.show('setup', session, loader=lambda: (Good(), None), browser=seen.append) == 'window'
    assert seen[-2:] == [(win.TITLE, 'http://127.0.0.1:1234/setup'), 'edgechromium']


def test_launch_starts_this_program_again():
    got = []
    win.launch('habits', popen=lambda cmd, **kw: got.append(cmd))
    assert got[0][-2:] == ['window', 'habits'] and got[0][1].endswith('symbiote_watch.py')
    win.launch_mascot(popen=lambda cmd, **kw: got.append(cmd))
    assert got[1][-1] == 'mascot'
    assert win.clean_page('setup#logs') == 'setup#logs'


def test_setting_the_window_icon_never_raises_when_it_cannot():
    logged = []
    class NoWindow: pass                                          # no .native, as off Windows
    assert win.set_window_icon(NoWindow(), log=lambda *a: logged.append(a)) is False and logged
