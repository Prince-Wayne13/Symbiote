"""SH12, the question about a program Symbiote does not know. Logic only; the mascot draws it.

After a program has had ASK_AFTER_USES separate uses (symbiote_procs.py) and it is not on any of your lists, the next
check-in that you answer is followed by "Which of your things is this for?". One program at a time, once per program.
  - one of your things: the program is added to that thing's program list in setup.json, so the app_label clue sees it
  - Something new: remembered; the setup page opens so you can write what it is
  - Skip, or no tap: never asked again (you can still tick it on the setup page)
program_answers.jsonl keeps one line when the question is shown and one for your tap.
"""
import os, time

import symbiote_checkin as ck
import symbiote_clues as sc

ASK_AFTER_USES = 5
ANSWERS_FILE = 'program_answers.jsonl'
USES_FILE = 'program_uses.json'

# Windows' own windows, Symbiote's own parts and installers: never worth asking about.
NOT_ASKED = {
    'explorer.exe', 'searchhost.exe', 'searchapp.exe', 'startmenuexperiencehost.exe', 'shellexperiencehost.exe',
    'shellhost.exe', 'applicationframehost.exe', 'lockapp.exe', 'logonui.exe', 'textinputhost.exe', 'taskmgr.exe',
    'systemsettings.exe', 'dwm.exe', 'consent.exe', 'openwith.exe', 'rundll32.exe', 'msiexec.exe', 'snippingtool.exe',
    'screenclippinghost.exe', 'pickerhost.exe', 'credentialuibroker.exe',
    'python.exe', 'pythonw.exe', 'py.exe', 'symbiote.exe', 'msedgewebview2.exe',
}


def friendly(exe):
    stem = exe[:-4] if exe.lower().endswith('.exe') else exe
    return stem.replace('_', ' ').replace('-', ' ').strip().title() or exe


def uses(data_dir):
    import json
    try:
        with open(os.path.join(data_dir, USES_FILE), encoding='utf-8') as f:
            d = json.load(f).get('uses')
        return {str(k): int(v) for k, v in d.items()} if isinstance(d, dict) else {}
    except (OSError, ValueError, AttributeError, TypeError):
        return {}


def history(data_dir):
    """{exe: {'asked_at', 'answer': a label name, 'new', 'skip' or None when you did not tap}}"""
    out = {}
    for r in ck.read_jsonl(os.path.join(data_dir, ANSWERS_FILE)):
        exe = r.get('exe')
        if not exe:
            continue
        h = out.setdefault(exe, {'asked_at': r.get('t'), 'answer': None})
        if r.get('type') == 'program_answer':
            h['answer'] = r.get('answer')
    return out


def known_programs(setup):
    known = {a for lb in setup.get('labels', []) for a in lb['apps']}
    pdf = (setup.get('pdf_program') or '').lower()
    return known | ({pdf} if pdf else set())


def pending(data_dir):
    """Programs ready to be asked about: [(exe, uses)], most used first."""
    setup = ck.load_setup(os.path.join(data_dir, 'setup.json'))
    skip = known_programs(setup) | NOT_ASKED | sc.BROWSERS | set(history(data_dir))
    out = [(e, n) for e, n in uses(data_dir).items() if n >= ASK_AFTER_USES and e not in skip]
    return sorted(out, key=lambda x: (-x[1], x[0]))


def next_program(data_dir, front=None):
    """The one to ask about now: the program in front if it is waiting, else the most used one. None if nothing waits."""
    p = pending(data_dir)
    if not p:
        return None
    return next((x for x in p if x[0] == (front or '').lower()), p[0])


class ProgramFlow:
    """Same shape as CheckinFlow (question, buttons, tap, expire, stage), so the mascot draws both the same way."""

    def __init__(self, data_dir, exe, count, now=time.time):
        self.data_dir, self.exe, self.count, self.now = data_dir, exe, count, now
        self.setup = ck.load_setup(os.path.join(data_dir, 'setup.json'))
        self.stage, self.answer = 'program', None
        self.shown_at = None

    def shown(self):
        """Call when the question is on screen: from now on this program counts as asked."""
        if self.shown_at is None:
            self.shown_at = self.now()
            ck.append_line(os.path.join(self.data_dir, ANSWERS_FILE),
                           {'t': self.shown_at, 'type': 'program_shown', 'exe': self.exe, 'uses': self.count})

    def question(self):
        return 'You have opened %s %d times. Which of your things is it for?' % (friendly(self.exe), self.count)

    def buttons(self):
        if self.stage != 'program':
            return []
        return [('label:' + lb['name'], lb['name']) for lb in self.setup['labels']] + \
               [('something_else', 'Something new'), ('skip', 'Skip')]

    def tap(self, key):
        if key not in dict(self.buttons()):
            return self.stage
        self.shown()
        if key.startswith('label:'):
            self.answer = key[len('label:'):]
            path = os.path.join(self.data_dir, 'setup.json')
            setup = ck.load_setup(path)                      # read again: the setup page may have changed it
            for lb in setup['labels']:
                if lb['name'] == self.answer:
                    lb['apps'] = lb['apps'] + [self.exe]
            ck.save_setup(path, setup)
        else:
            self.answer = 'new' if key == 'something_else' else 'skip'
        ck.append_line(os.path.join(self.data_dir, ANSWERS_FILE),
                       {'t': self.now(), 'type': 'program_answer', 'exe': self.exe, 'answer': self.answer})
        self.stage = 'done'
        return self.stage

    def expire(self):
        self.stage = 'done'
        return None
