"""Keeps the watcher alive without any window, and says so when it cannot (SH5).

  * self_command(): how this program starts itself again. Works from source (python symbiote_watch.py ...) and once the
    program is bundled (Symbiote.exe ...), where there is no separate python to launch.
  * quiet_streams(): a program with no window has no stdout/stderr, and print() would crash it. This gives it harmless ones.
  * supervise(): runs the watcher, starts it again if it stops, gives up after several quick crashes in a row.
  * watcher_status.json (in the data folder): what the mascot reads to tell the person "I stopped" when the watcher
    itself cannot answer. The deliberate stop (Symbiote's "stop" command) is the file stop_requested: with it the
    supervisor ends instead of restarting.
"""
import os, sys, json, time, logging, subprocess

STATUS_FILE = 'watcher_status.json'
STOP_FILE = 'stop_requested'
CREATE_NO_WINDOW = 0x08000000
GAVE_UP_TEXT = ('Symbiote stopped and could not start itself again. Open Symbiote again. '
                'If it keeps happening, send your logs from the setup page.')
RESTARTING_TEXT = 'Symbiote stopped and is starting again.'


def frozen():
    return bool(getattr(sys, 'frozen', False))


def program_dir():
    return os.path.dirname(os.path.abspath(__file__))


def self_command(*args):
    """The command line that starts this program again with `args` (for example 'serve')."""
    if frozen():
        return [sys.executable] + list(args)
    return [background_python(), os.path.join(program_dir(), 'symbiote_watch.py')] + list(args)


def background_python(executable=None, on_windows=None):
    """On Windows, pythonw.exe (the Python that never opens a console window) when it is there."""
    executable = executable or sys.executable
    if (os.name == 'nt') if on_windows is None else on_windows:
        folder, name = os.path.split(executable)
        if name.lower() == 'python.exe':
            quiet = os.path.join(folder, 'pythonw.exe')
            if os.path.isfile(quiet):
                return quiet
    return executable


def quiet_streams():
    """Without a window, sys.stdout and sys.stderr are None and print() raises. Give them somewhere to go."""
    for name in ('stdout', 'stderr'):
        if getattr(sys, name, None) is None:
            setattr(sys, name, open(os.devnull, 'w', encoding='utf-8'))
    if getattr(sys, 'stdin', None) is None:
        sys.stdin = open(os.devnull, 'r', encoding='utf-8')


def no_window_flags():
    return CREATE_NO_WINDOW if os.name == 'nt' else 0


def set_app_id():
    """Windows groups taskbar buttons by this; without it Symbiote's windows get Python's icon."""
    if os.name == 'nt':
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('Symbiote.App')
        except Exception:
            pass


def _data_dir():
    import symbiote_paths
    return symbiote_paths.data_dir()


def _atomic(path, text):
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        f.write(text)
    os.replace(tmp, path)


def write_status(data_dir, state, message='', **extra):
    rec = dict(extra, state=state, message=message, t=time.time())
    try:
        _atomic(os.path.join(data_dir, STATUS_FILE), json.dumps(rec))
    except OSError:
        pass
    return rec


def read_status(data_dir):
    try:
        with open(os.path.join(data_dir, STATUS_FILE), encoding='utf-8') as f:
            rec = json.load(f)
        return rec if isinstance(rec, dict) else None
    except (OSError, ValueError):
        return None


def request_stop(data_dir):
    try:
        _atomic(os.path.join(data_dir, STOP_FILE), str(time.time()))
    except OSError:
        pass


def stop_requested(data_dir):
    return os.path.exists(os.path.join(data_dir, STOP_FILE))


def clear_stop(data_dir):
    try:
        os.remove(os.path.join(data_dir, STOP_FILE))
    except OSError:
        pass


def _logger(log_dir):
    lg = logging.getLogger('symbiote_keep')
    if not lg.handlers:
        lg.setLevel(logging.INFO)
        try:
            h = logging.FileHandler(os.path.join(log_dir, 'symbiote_data.log'), encoding='utf-8')
            h.setFormatter(logging.Formatter('%(asctime)s %(levelname)s keep_running: %(message)s'))
            lg.addHandler(h)
        except OSError:
            pass
    return lg


def supervise(cmd, wait=5.0, quick=20.0, max_quick=5, max_runs=None, log_dir=None, sleep=time.sleep, popen_kw=None):
    """Run `cmd` over and over. A run shorter than `quick` seconds counts as a quick crash; after `max_quick` quick
    crashes in a row it stops, records that in watcher_status.json and the log, and returns. A stop requested on purpose
    (the stop_requested file) ends it at once. Returns the number of runs made."""
    log_dir = log_dir or _data_dir()
    lg = _logger(log_dir)
    runs, bad = 0, 0
    while max_runs is None or runs < max_runs:
        runs += 1
        t0 = time.time()
        lg.info('starting the watcher (run %d)', runs)
        write_status(log_dir, 'running', '', runs=runs)
        try:
            rc = subprocess.call(cmd, **(popen_kw or {}))
        except KeyboardInterrupt:
            lg.info('stopped by you (Ctrl+C); not restarting')
            write_status(log_dir, 'stopped', 'Symbiote was stopped.', runs=runs)
            return runs
        except OSError as ex:
            rc = 'could not start: %s' % ex
        took = time.time() - t0
        if stop_requested(log_dir):
            lg.info('stopped on request; not restarting')
            write_status(log_dir, 'stopped', 'Symbiote was stopped.', runs=runs)
            return runs
        lg.warning('the watcher stopped after %.0f s (exit code %s)', took, rc)
        bad = bad + 1 if took < quick else 0
        if bad >= max_quick:
            lg.error('the watcher crashed %d times in a row within %.0f s each; not restarting. Look at the log above.', bad, quick)
            write_status(log_dir, 'gave_up', GAVE_UP_TEXT, runs=runs, last_exit=str(rc))
            return runs
        write_status(log_dir, 'restarting', RESTARTING_TEXT, runs=runs, last_exit=str(rc))
        sleep(wait)
        if stop_requested(log_dir):
            lg.info('stopped on request; not restarting')
            write_status(log_dir, 'stopped', 'Symbiote was stopped.', runs=runs)
            return runs
    return runs


def run_watcher():
    """What the background start runs: no window, watcher under supervision, output to daemon.log."""
    import symbiote_paths
    quiet_streams()
    symbiote_paths.migrate_legacy()
    d = symbiote_paths.data_dir()
    clear_stop(d)
    with open(os.path.join(d, 'daemon.log'), 'a') as out:
        return supervise(self_command('serve'), log_dir=d,
                         popen_kw={'stdout': out, 'stderr': out, 'stdin': subprocess.DEVNULL,
                                   'creationflags': no_window_flags()} if os.name == 'nt' else
                                  {'stdout': out, 'stderr': out, 'stdin': subprocess.DEVNULL})
