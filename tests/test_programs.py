"""SH12: counting separate uses of programs, and the one question about a program Symbiote does not know."""
import os, sys, json, pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, 'src', 'learning'))
import symbiote_procs as sp
import symbiote_programs as pr
import symbiote_checkin as ck


class PC:
    def __init__(self, d, boot=1000.0):
        self.t, self.running, self.front, self.boot, self.d = 5000.0, set(), None, boot, str(d)
        self.watcher = self.new_watcher()

    def new_watcher(self):
        return sp.ProgramWatcher(lambda: self.front, lambda: set(self.running), lambda: self.boot, self.d, now=lambda: self.t)

    def step(self, running=(), front=None, secs=3):
        self.t += secs
        self.running, self.front = set(running), front
        self.watcher.tick()

    def uses(self):
        return sp.read_uses(self.d)['uses']


def test_switching_away_and_back_is_one_use(tmp_path):
    pc = PC(tmp_path)
    for front in ('figma.exe', 'code.exe', 'figma.exe', 'code.exe', 'figma.exe'):
        pc.step({'figma.exe', 'code.exe'}, front)
    assert pc.uses() == {'figma.exe': 1, 'code.exe': 1}


def test_close_and_open_again_is_a_new_use(tmp_path):
    pc = PC(tmp_path)
    for _ in range(3):
        pc.step({'figma.exe'}, 'figma.exe')
        pc.step(secs=3)
        pc.step(secs=20)
    assert pc.uses() == {'figma.exe': 3}
    kinds = [r['type'] for r in ck.read_jsonl(str(tmp_path / 'programs.jsonl'))]
    assert kinds == ['use', 'close'] * 3


def test_a_quick_self_restart_is_not_a_new_use(tmp_path):
    pc = PC(tmp_path)
    pc.step({'a.exe'}, 'a.exe')
    pc.step(secs=3)
    pc.step({'a.exe'}, 'a.exe', secs=3)
    assert pc.uses() == {'a.exe': 1}


def test_background_programs_never_count(tmp_path):
    pc = PC(tmp_path)
    pc.step({'updater.exe', 'code.exe'}, 'code.exe')
    pc.step({'updater.exe'}, None)
    assert 'updater.exe' not in pc.uses()


def test_watcher_restart_does_not_count_the_same_run_twice_but_a_reboot_does(tmp_path):
    pc = PC(tmp_path)
    pc.step({'a.exe'}, 'a.exe')
    pc.watcher = pc.new_watcher()
    pc.step({'a.exe'}, 'a.exe')
    assert pc.uses() == {'a.exe': 1}
    pc.boot = 9000.0
    pc.watcher = pc.new_watcher()
    pc.step({'a.exe'}, 'a.exe')
    assert pc.uses() == {'a.exe': 2}


def test_front_of_ignores_away():
    class S:
        last_key = ('a.exe', 't', False)
    assert sp.front_of(S()) == 'a.exe'
    S.last_key = ('a.exe', 't', True)
    assert sp.front_of(S()) is None
    assert sp.front_of(None) is None


def setup_dir(d, uses, labels=None, **extra):
    (d / 'program_uses.json').write_text(json.dumps({'uses': uses}))
    labels = [{'name': 'logo design', 'kind': 'doing', 'apps': ['photoshop.exe']}] if labels is None else labels
    ck.save_setup(str(d / 'setup.json'), dict(labels=labels, **extra))


def test_only_unknown_programs_with_five_uses_wait(tmp_path):
    setup_dir(tmp_path, {'figma.exe': 5, 'rare.exe': 4, 'photoshop.exe': 30, 'chrome.exe': 40, 'explorer.exe': 50,
                         'python.exe': 9, 'sumatrapdf.exe': 9, 'blender.exe': 8}, pdf_program='sumatrapdf.exe')
    assert pr.pending(str(tmp_path)) == [('blender.exe', 8), ('figma.exe', 5)]
    assert pr.next_program(str(tmp_path), 'figma.exe') == ('figma.exe', 5)        # the one in front goes first
    assert pr.next_program(str(tmp_path), 'chrome.exe') == ('blender.exe', 8)


def test_picking_a_thing_adds_the_program_and_never_asks_again(tmp_path):
    setup_dir(tmp_path, {'figma.exe': 6})
    flow = pr.ProgramFlow(str(tmp_path), 'figma.exe', 6)
    assert [t for _, t in flow.buttons()] == ['logo design', 'Something new', 'Skip']
    assert 'Figma 6 times' in flow.question()
    assert flow.tap('not a button') == 'program'
    assert flow.tap('label:logo design') == 'done'
    assert ck.load_setup(str(tmp_path / 'setup.json'))['labels'][0]['apps'] == ['figma.exe', 'photoshop.exe']
    assert pr.pending(str(tmp_path)) == []


@pytest.mark.parametrize('key,answer', [('skip', 'skip'), ('something_else', 'new'), (None, None)])
def test_skip_new_and_no_tap_ask_only_once(tmp_path, key, answer):
    setup_dir(tmp_path, {'figma.exe': 6})
    flow = pr.ProgramFlow(str(tmp_path), 'figma.exe', 6)
    flow.shown()
    if key:
        flow.tap(key)
    flow.expire()
    assert pr.pending(str(tmp_path)) == []
    assert pr.history(str(tmp_path))['figma.exe']['answer'] == answer
    assert ck.load_setup(str(tmp_path / 'setup.json'))['labels'][0]['apps'] == ['photoshop.exe']
