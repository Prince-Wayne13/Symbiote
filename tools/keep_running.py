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


def run(cmd, wait=5.0, quick=20.0, max_quick=5, max_runs=None, log_dir=ROOT, sleep=time.sleep):
    """Run `cmd` over and over. A run shorter than `quick` seconds counts as a quick crash; after `max_quick`
    quick crashes in a row it stops and says so. Returns the number of runs made."""
    lg = logging.getLogger('symbiote_keep')
    if not lg.handlers:
        lg.setLevel(logging.INFO)
        try:
            h = logging.FileHandler(os.path.join(log_dir, 'symbiote_data.log'), encoding='utf-8')
            h.setFormatter(logging.Formatter('%(asctime)s %(levelname)s keep_running: %(message)s'))
            lg.addHandler(h)
        except OSError:
            pass
        lg.addHandler(logging.StreamHandler())
    runs, bad = 0, 0
    while max_runs is None or runs < max_runs:
        runs += 1
        t0 = time.time()
        lg.info('starting the watcher (run %d)', runs)
        try:
            rc = subprocess.call(cmd)
        except KeyboardInterrupt:
            lg.info('stopped by you (Ctrl+C); not restarting')
            return runs
        took = time.time() - t0
        lg.warning('the watcher stopped after %.0f s (exit code %s)', took, rc)
        bad = bad + 1 if took < quick else 0
        if bad >= max_quick:
            lg.error('the watcher crashed %d times in a row within %.0f s each; not restarting. Look at the log above.', bad, quick)
            return runs
        sleep(wait)
    return runs


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--wait', type=float, default=5.0)
    ap.add_argument('--cmd', nargs=argparse.REMAINDER, help='run this instead of the watcher (for tests)')
    a = ap.parse_args(argv)
    cmd = a.cmd or [sys.executable, os.path.join(ROOT, 'symbiote_watch.py')]
    run(cmd, wait=a.wait)
    return 0


if __name__ == '__main__':
    sys.exit(main())
