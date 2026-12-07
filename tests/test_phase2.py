"""The rest of Phase 2: the new clues, the setup answers, label weight, the window guess and the daily loop."""
import os, sys, json, time
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, 'src', 'learning'))
import symbiote_clues as sc
import symbiote_combine as sb
import symbiote_guess as sg
import symbiote_learn as sl
import symbiote_checkin as ck
import symbiote_measure as sm
import symbiote_filefacts as ff
import symbiote_cycle as cy

DAY = 86400.0


def inp(**kw):
    d = dict(seconds=60.0, typing_keys=0, backspaces=0, mouse_px=500, drags=0, rage_clicks=0, scroll_events=0,
             notches_down=0.0, notches_up=0.0)
    d.update(kw)
    return d


def slot(**kw):
    d = dict(front_n=3, front_secs={'code.exe': 60.0}, switches=0, away_secs=0.0, browser_n=0, page_kind_secs={},
             playing_secs=0.0, split_secs=0.0, other_pane_secs={}, input=None, files=None, device=None, title_words=None)
    d.update(kw)
    return d


def clue(s, name, ctx=None):
    return next(r for r in sc.evaluate(s, ctx) if r['name'] == name)


def files(**kw):
    d = dict(acts={}, front_file=None, front_facts=None, study=None)
    d.update(kw)
    return d


def test_file_clues():
    assert not clue(slot(files=files(acts={'open': 2})), 'file_open_burst')['fired']
    assert clue(slot(files=files(acts={'open': 3})), 'file_open_burst')['fired']
    facts = {'hot': True, 'loop': True, 'group': 2, 'group_study': 1.0, 'study': True}
    s = slot(files=files(front_file='p:a.md', front_facts=facts, study=True))
    assert clue(s, 'front_file_hot')['lean']['learning'] > 0 and clue(s, 'front_file_loop')['lean']['doing'] > 0
    assert clue(s, 'co_edit_group')['lean']['learning'] > 0 and clue(s, 'study_file')['fired']
    s = slot(files=files(front_file='p:a.py', front_facts=dict(facts, study=None, group_study=None)))
    assert clue(s, 'front_file_hot')['lean']['doing'] > 0 and clue(s, 'co_edit_group')['lean']['doing'] > 0
    assert clue(s, 'study_file')['measure'] is None
    assert clue(slot(), 'front_file_hot')['measure'] is None and clue(slot(files=files()), 'co_edit_group')['measure'] is None


def test_split_mouse_and_pdf_program():
    s = slot(browser_n=2, split_secs=40.0, other_pane_secs={'pdf': 40.0})
    assert clue(s, 'layout_split')['lean']['learning'] > 0
    assert not clue(slot(browser_n=2, split_secs=5.0, other_pane_secs={'pdf': 5.0}), 'layout_split')['fired']
    assert clue(slot(input=inp(drags=6)), 'mouse_heavy')['fired']
    assert not clue(slot(input=inp(drags=6, typing_keys=50)), 'mouse_heavy')['fired']
    s = slot(front_secs={'sumatrapdf.exe': 50.0})
    assert clue(s, 'pdf_reader', {'pdf_program': 'sumatrapdf.exe'})['fired']
    assert clue(s, 'pdf_reader', {'pdf_program': 'browser'})['measure'] is None


def test_program_on_two_lists_leans_equally():
    r = clue(slot(front_secs={'obsidian.exe': 60.0}), 'app_label',
             {'app_lists': {'doing': ['obsidian.exe'], 'learning': ['obsidian.exe']}})
    assert r['lean']['doing'] == r['lean']['learning'] > 0


def test_time_of_day_alone_is_not_data():
    recs = sc.evaluate(slot(front_n=0, front_secs={}), {'hour': 9, 'tod': {'morning': {'learning': 1.0}}})
    assert next(r for r in recs if r['name'] == 'time_of_day')['fired']
    assert sb.combine(recs)['has_data'] is False


def test_setup_keeps_the_three_answers_and_drops_nonsense():
    s = ck.clean_setup({'labels': [], 'study_folders': [' School ', 'School', '', 5], 'pdf_program': 'Acrobat.EXE',
                        'answer_speed': 'fast'})
    assert s == {'labels': [], 'study_folders': ['School'], 'pdf_program': 'acrobat.exe', 'answer_speed': 'fast'}
    assert ck.clean_setup({'pdf_program': 'rm -rf', 'answer_speed': 'warp', 'study_folders': 'x'}) == {'labels': []}


def test_study_folder_matching():
    assert ff.in_folders('C:\\Users\\a\\School\\Maths\\n.md', ['school'])
    assert ff.in_folders('C:/Users/a/School/n.md', ['C:\\Users\\a\\School'])
    assert not ff.in_folders('C:/Users/a/Schoolwork/n.md', ['School', 'C:/Users/a/School'])


def write_events(path, events):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        for e in events:
            f.write(json.dumps(e) + '\n')


def test_file_facts_use_only_the_past(tmp_path):
    p = str(tmp_path / 'places' / 'p1' / 'events.jsonl')
    t = 1_000_000.0
    ev = [{'t': t - 100, 'type': 'create', 'path': 'a.md', 'src': 'scan', 'base': 1}]
    for i in range(3):
        ev += [{'t': t + i, 'type': 'modify', 'path': 'a.md'}, {'t': t + i + 0.2, 'type': 'modify', 'path': 'b.md'},
               {'t': t + i + 0.4, 'type': 'co', 'paths': ['a.md', 'b.md']}]
    ev.append({'t': t + 10, 'type': 'index', 'path': 'a.md', 'loops': [{'text': 'finish it', 'due': None}]})
    write_events(p, ev)
    facts = ff.FileFacts([p], {'p1': '/home/x/School'}, ['School'])
    assert facts.at('p1:a.md', t - 50) == {'hot': False, 'group': 0, 'group_study': None, 'loop': False, 'study': True}
    later = facts.at('p1:a.md', t + 60)
    assert later['hot'] and later['loop'] and later['group'] == 1 and later['group_study'] == 1.0
    write_events(p, ev + [{'t': t + 20, 'type': 'loop_action', 'key': ff.loop_key('finish it', None), 'action': 'done'}])
    assert ff.FileFacts([p]).at('p1:a.md', t + 60)['loop'] is False


def test_loop_key_matches_the_watcher():
    import symbiote_watch as W
    assert ff.loop_key('Finish: the thing!', '2026-01-02') == W.loop_key('Finish: the thing!', '2026-01-02')


def front_lines(path, start, minutes, exe='code.exe', title='a.md - Visual Studio Code'):
    with open(path, 'a', encoding='utf-8') as f:
        for s in range(0, minutes * 60, 30):
            f.write(json.dumps({'t': start + s, 'type': 'front', 'exe': exe, 'title': title, 'idle': 1, 'away': False}) + '\n')


def input_lines(path, start, minutes, typing=60):
    with open(path, 'a', encoding='utf-8') as f:
        for m in range(minutes):
            f.write(json.dumps(dict(inp(typing_keys=typing), t=start + 60 * m, type='input', keys={}, shortcuts={}, clicks={})) + '\n')


NOW = 1_800_000_000.0 // 300 * 300 + 7       # a few seconds into a minute, on a 5-minute edge


def test_guess_uses_the_last_fifteen_minutes_and_never_old_data(tmp_path):
    d = str(tmp_path)
    m0 = NOW // 60 * 60
    front_lines(os.path.join(d, 'front.jsonl'), m0 - 300, 5)
    input_lines(os.path.join(d, 'input.jsonl'), m0 - 300, 5)
    rc = ck.current_guess(d, now=NOW)
    assert rc['slots_with_data'] == 5 and rc['guess'] == 'doing' and rc['t'] == m0 - 900
    later = ck.current_guess(d, now=NOW + 14 * 3600)                       # the bug of 7 Dec: 14-hour-old guess
    assert later['slots_with_data'] == 0 and later['guess'] is None and ck.guess_order(later) is None
    assert not os.path.exists(os.path.join(d, 'time_table.jsonl'))



def test_the_check_in_window_is_fifteen_minutes(tmp_path):
    d = str(tmp_path)
    m0 = NOW // 60 * 60
    front_lines(os.path.join(d, 'front.jsonl'), m0 - 1500, 25)
    input_lines(os.path.join(d, 'input.jsonl'), m0 - 1500, 25)
    rc = ck.current_guess(d, now=NOW)
    assert rc['slots_with_data'] == 15 and rc['window_minutes'] == 15 and rc['t'] == m0 - 900

def answer(d, at, pick, label=None):
    ck.record_answer(os.path.join(d, 'answers.jsonl'), ck.build_prompt(None), pick, label, at, at + 5)


def test_labelled_answer_counts_more():
    a, b = sl.Counts(), sl.Counts()
    a.learn({'typing_share': 1}, 'doing', labelled=False)
    b.learn({'typing_share': 1}, 'doing', labelled=True)
    assert b.hits['typing_share'] == sl.LABEL_FACTOR > a.hits['typing_share'] == 1
    assert b.weights()['typing_share'] > a.weights()['typing_share']
    assert a.base() == b.base()                                            # the past rate counts each answer once


def test_time_of_day_is_silent_until_enough_answers():
    c = sl.Counts()
    for i in range(sl.TOD_MIN - 1):
        c.learn({}, 'learning', hour=9)
        c.learn({}, 'doing', hour=15)
    assert c.tod() == {}
    c.learn({}, 'learning', hour=9)
    assert c.tod()['morning']['learning'] > 0 > c.tod()['morning']['doing']


def test_daily_loop_end_to_end(tmp_path, monkeypatch):
    monkeypatch.setenv('SYMBIOTE_HOME', str(tmp_path / 'home'))
    d = str(tmp_path)
    m0 = NOW // 60 * 60
    front_lines(os.path.join(d, 'front.jsonl'), m0 - 300, 5)
    input_lines(os.path.join(d, 'input.jsonl'), m0 - 300, 5)
    ck.save_setup(os.path.join(d, 'setup.json'), {'labels': [{'name': 'Coding', 'kind': 'doing', 'apps': ['code.exe']}], 'answer_speed': 'fast'})
    answer(d, NOW, 'doing', 'Coding')
    assert cy.due(d)
    status = cy.run_once(d)
    assert status['ok'], status
    w = json.load(open(os.path.join(d, 'weights.json')))
    assert w['answer_weight'] == 6.0 and w['hits']['typing_share'] == sl.LABEL_FACTOR
    assert w['weights']['typing_share'] > sc.CLUES['typing_share'][1]
    assert w['hits']['app_label'] == sl.LABEL_FACTOR                        # clues that need setup learn too
    assert ck.current_guess(d, now=NOW)['weights_version'] == w['version']    # the learned strengths are used
    assert not cy.due(d)


def test_daily_loop_logs_a_failed_step_and_tries_again(tmp_path):
    d = str(tmp_path)

    def boom(_):
        raise RuntimeError('disk on fire')
    status = cy.run_once(d, now=1000.0, steps=(('measure', boom), ('learn', boom)))
    assert not status['ok'] and 'disk on fire' in status['steps']['measure']['message']
    assert status['steps']['learn']['message'].startswith('skipped')
    assert not cy.due(d, now=1000.0 + 60) and cy.due(d, now=1000.0 + cy.RETRY_SECONDS)


def test_damaged_weights_fall_back_to_the_rules(tmp_path):
    (tmp_path / 'weights.json').write_text('{broken')
    assert sg.model_for(str(tmp_path))['version'] == 'start'


# ---- browser_tag_mine: your own page tag matches one of your setup labels
def test_browser_tag_mine_leans_to_the_label_kind():
    ctx = {'tag_kinds': ck.tag_kinds({'labels': [{'name': 'Studying', 'kind': 'learning', 'apps': []},
                                                 {'name': 'Coding', 'kind': 'doing', 'apps': []}]})}
    r = clue(slot(browser_n=2, top_tag='studying'), 'browser_tag_mine', ctx)
    assert r['fired'] and r['lean']['learning'] > 0 and r['strength'] > 0
    r = clue(slot(browser_n=2, top_tag='Coding'), 'browser_tag_mine', ctx)
    assert r['fired'] and r['lean']['doing'] > 0


def test_browser_tag_mine_silent_without_a_match_or_data():
    ctx = {'tag_kinds': {'studying': ['learning']}}
    assert not clue(slot(browser_n=2, top_tag='music'), 'browser_tag_mine', ctx)['fired']       # no label of that name
    r = clue(slot(browser_n=0, top_tag='studying'), 'browser_tag_mine', ctx)                     # no browser data
    assert r['measure'] is None and r['strength'] == 0
    r = clue(slot(browser_n=2, top_tag=None), 'browser_tag_mine', ctx)
    assert r['measure'] is None
    assert clue(slot(browser_n=2, top_tag='studying'), 'browser_tag_mine', None)['measure'] is None   # no setup at all


def test_browser_tag_mine_two_kinds_for_one_name_says_nothing():
    kinds = ck.tag_kinds({'labels': [{'name': 'Reading', 'kind': 'learning', 'apps': []},
                                     {'name': 'reading', 'kind': 'resting', 'apps': []}]})
    r = clue(slot(browser_n=2, top_tag='reading'), 'browser_tag_mine', {'tag_kinds': kinds})
    assert not r['fired']
    assert all(v == 0 for v in r['lean'].values())


def test_nothing_is_left_unbuilt():
    assert sc.NOT_BUILT == {}
