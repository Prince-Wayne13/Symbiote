"""The daily loop, so nobody has to run commands: measure -> learn -> guess.

The watcher calls start() and a background thread runs the loop once a day (the first time it is awake on a new day,
R-17: learning runs at the end of each day). Every step is guarded on its own: a failure is written, with its traceback,
to symbiote_data.log, recorded in cycle_status.json, and the later steps still run where they can. A step that failed
is tried again an hour later.

    python learning/symbiote_cycle.py [data_dir]          run it now and print what happened

Files in data_dir:  time_table.jsonl, weights.json, receipts.jsonl (written by the steps), cycle_status.json
(when it last ran and how each step went: the first file to ask a tester for, with symbiote_data.log).
"""
import os, sys, json, time, datetime, threading, logging

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.environ.get('SYMBIOTE_HOME') or os.path.join(os.path.expanduser('~'), '.symbiote')     # the data folder (SH8), not the program folder
if HERE not in sys.path:
    sys.path.insert(0, HERE)

CHECK_SECONDS = 600          # how often the thread looks whether today's run is still owed
RETRY_SECONDS = 3600         # after a failed run
FIRST_DELAY = 90             # let the watcher settle before the first run
STATUS_FILE = 'cycle_status.json'


def logger(data_dir):
    lg = logging.getLogger('symbiote_data')
    if not lg.handlers:
        lg.setLevel(logging.INFO)
        try:
            h = logging.FileHandler(os.path.join(data_dir, 'symbiote_data.log'), encoding='utf-8')
            h.setFormatter(logging.Formatter('%(asctime)s %(levelname)s %(message)s'))
            lg.addHandler(h)
        except OSError:
            lg.addHandler(logging.StreamHandler())
    return lg


def read_status(data_dir):
    try:
        with open(os.path.join(data_dir, STATUS_FILE), encoding='utf-8') as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _measure(data_dir):
    import symbiote_measure as M
    local = os.path.join(data_dir, 'events.jsonl')
    M.main([data_dir] + (['--events', local] if os.path.exists(local) else []))
    return 'time table rebuilt'


def _learn(data_dir):
    import symbiote_learn as L
    _, _, summ = L.run(data_dir)
    return '%d answers used' % summ['answers_used']


def _guess(data_dir):
    import symbiote_guess as G
    receipts, _ = G.run(data_dir)
    return '%d rows guessed' % len(receipts)


STEPS = (('measure', _measure), ('learn', _learn), ('guess', _guess))


def run_once(data_dir=ROOT, now=None, steps=STEPS):
    """Run every step. Returns the status dict that was also saved."""
    lg = logger(data_dir)
    now = now or time.time()
    done = {}
    for name, fn in steps:
        if name != 'measure' and not os.path.exists(os.path.join(data_dir, 'time_table.jsonl')):
            done[name] = {'ok': False, 'message': 'skipped: no time table yet'}
            continue
        try:
            done[name] = {'ok': True, 'message': fn(data_dir)}
        except Exception as ex:
            lg.exception('daily loop: %s failed', name)
            done[name] = {'ok': False, 'message': '%s: %s' % (type(ex).__name__, ex)}
    status = {'at': now, 'day': datetime.date.fromtimestamp(now).isoformat(),
              'ok': all(v['ok'] for v in done.values()), 'steps': done}
    try:
        tmp = os.path.join(data_dir, '%s.%d.tmp' % (STATUS_FILE, os.getpid()))
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump(status, f, indent=1)
        os.replace(tmp, os.path.join(data_dir, STATUS_FILE))
    except OSError:
        lg.exception('daily loop: could not save %s', STATUS_FILE)
    lg.info('daily loop %s: %s', 'done' if status['ok'] else 'had problems',
            '; '.join('%s: %s' % (k, v['message']) for k, v in done.items()))
    return status


def due(data_dir, now=None):
    """True on a new day, or an hour after a run that had a problem."""
    now = now or time.time()
    s = read_status(data_dir)
    if s.get('day') != datetime.date.fromtimestamp(now).isoformat():
        return True
    return not s.get('ok') and now - (s.get('at') or 0) >= RETRY_SECONDS


class Cycle:
    def __init__(self, cfg_fn=lambda: {}, data_dir=ROOT):
        self.cfg_fn, self.data_dir = cfg_fn, data_dir
        self.stop = threading.Event()
        self.thread = None

    def run(self):
        wait = FIRST_DELAY
        while not self.stop.wait(wait):
            wait = CHECK_SECONDS
            try:
                if self.cfg_fn().get('cycle_enabled', True) and due(self.data_dir):
                    run_once(self.data_dir)
            except Exception:                  # the thread must outlive any surprise
                logger(self.data_dir).exception('daily loop thread')

    def start(self):
        self.thread = threading.Thread(target=self.run, name='cycle', daemon=True)
        self.thread.start()
        return self

    def close(self):
        self.stop.set()


def start(cfg_fn, data_dir=ROOT):
    return Cycle(cfg_fn, data_dir).start()


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    status = run_once(argv[0] if argv else ROOT)
    for name, v in status['steps'].items():
        print('%-8s %s  %s' % (name, 'ok    ' if v['ok'] else 'FAILED', v['message']))
    return 0 if status['ok'] else 1


if __name__ == '__main__':
    sys.exit(main())
