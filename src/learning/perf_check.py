"""Monthly speed check for Symbiote.

Put this file in your Symbiote folder (next to symbiote_algos.py) and run:

    python learning/perf_check.py path/to/events.jsonl

It times two things: reading the diary, and rebuilding the memory from it.
It prints one line you can paste into the "Monthly speed log" table in
Decision Register.md. The limit we agreed is 120 seconds for both together.
"""
import os
import sys
import time
import datetime

import symbiote_algos as A

LIMIT_SECONDS = 120


def main():
    if len(sys.argv) < 2:
        print("Usage: python learning/perf_check.py path/to/events.jsonl")
        return
    path = sys.argv[1]
    size_mb = os.path.getsize(path) / 1e6

    t = time.time()
    events = A.load_events(path)
    read_s = time.time() - t

    t = time.time()
    mem = A.TensorMemory()
    mem.load(events)
    replay_s = time.time() - t

    total = read_s + replay_s
    verdict = "OK" if total < LIMIT_SECONDS else "TOO SLOW - time to revisit R-4"
    today = datetime.date.today().isoformat()
    print(f"| {today} | {len(events)} | {size_mb:.1f} | {read_s:.1f} | {replay_s:.1f} | {total:.1f} | {verdict} |")


if __name__ == "__main__":
    main()