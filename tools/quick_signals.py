#!/usr/bin/env python3
"""quick_signals: the live signals test, cut to about 100 seconds, only the signals the last run did NOT see.

    python tools/quick_signals.py               run it, do the STEP lines as they appear
    python tools/quick_signals.py --simulate    fake run, any computer (shows the report format)

Reuses tools/live_signals_test.py (same hooks, same report). Keys are kept as a category only, never which
letter (D-41). Result file: quick_signals_results.json in the folder you run it from. Send me that file.
Windows only for the live run.
"""
import os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import live_signals_test as L

QUICK = [
    (20, 'TYPE two sentences in VS Code. Make a typo and fix it with Backspace.'),
    (10, 'Alt+Tab to another program and back. Then press Ctrl+Tab in the browser.'),
    (10, 'Press PageDown, PageUp, Home and End. Swipe SIDEWAYS with two fingers.'),
    (10, 'Press Ctrl+F. Copy (Ctrl+C) in one program, paste (Ctrl+V) in another.'),
    (10, 'Hold Ctrl and use the mouse wheel to zoom. Right-click once.'),
    (10, 'Press F11 in the browser, wait 4 seconds, press F11 again. Drag a window edge to resize.'),
    (10, 'Open a PDF or slides whose title shows a page number, and turn two pages.'),
    (15, 'STOP. Do nothing for 15 seconds.'),
]


def main(argv):
    L.GUIDE[:] = QUICK
    args = ['--guide']
    if '--out' not in argv:
        args += ['--out', 'quick_signals_results.json']
    return L.main(args + list(argv))


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]) or 0)
