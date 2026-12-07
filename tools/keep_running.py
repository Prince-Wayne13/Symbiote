"""Keep Symbiote running. Starts the watcher and starts it again if it stops by itself.

    python tools/keep_running.py                 (Windows: symbiote_keep.bat)

Why: on 6 Dec 2026 the watcher was off for 29 minutes (15:53 to 16:22) and the diary had a hole.
What it does:
  * runs symbiote_watch.py; if it exits, waits a few seconds and starts it again
  * writes every start, stop and restart to symbiote_data.log (so a hole in the data has a reason)
  * gives up for a while if the watcher crashes again and again within seconds (so a broken patch is not hidden)
  * Ctrl+C (or closing this window) stops both for good. Stop it before you apply a patch, start it after.
It does not edit anything and does not touch the watcher's files.
"""
import os, sys, time, logging, argparse, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, 'src')
DATA = os.environ.get('SYMBIOTE_HOME') or os.path.join(os.path.expanduser('~'), '.symbiote')     # SH8: the data folder


def run(cmd, wait=5.0, quick=20.0, max_quick=5, max_runs=None, log_dir=DATA, sleep=time.sleep):
    """The restart loop now lives in symbiote_supervisor.py (it is what the background start uses); same behaviour."""
    sys.path.insert(0, SRC)
    import symbiote_supervisor
    return symbiote_supervisor.supervise(cmd, wait=wait, quick=quick, max_quick=max_quick, max_runs=max_runs,
                                         log_dir=log_dir, sleep=sleep)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--wait', type=float, default=5.0)
    ap.add_argument('--cmd', nargs=argparse.REMAINDER, help='run this instead of the watcher (for tests)')
    a = ap.parse_args(argv)
    if not a.cmd:
        sys.path.insert(0, SRC)
        import symbiote_paths
        symbiote_paths.migrate_legacy()      # SH8: before the log is opened in the data folder
    if not a.cmd:
        import symbiote_supervisor
        symbiote_supervisor.clear_stop(DATA)
    cmd = a.cmd or [sys.executable, os.path.join(SRC, 'symbiote_watch.py'), 'serve']      # 'serve': the watcher itself, not the launcher
    run(cmd, wait=a.wait)
    return 0


if __name__ == '__main__':
    sys.exit(main())
