"""Builds small copies of the shapes of Prince's folders (a vault with duplicate course folders, a messy Downloads)."""
import os, time, json

DAY = 86400


def w(path, text='', mtime=None, data=None):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'wb') as f:
        f.write(data if data is not None else text.encode('utf-8'))
    if mtime is not None:
        os.utime(path, (mtime, mtime))


def make_vault(root, now=None):
    now = now or time.time()
    old = now - 30 * DAY
    # the same course folder exists twice, as in the real vault
    for course in ('05 School/05 Numerical methods', '05 School/Num'):
        w(f'{root}/{course}/What to check.md', '# What to check\n- [ ] Romberg 📅 2026-10-11\n- [x] Trapezoid done 📅 2026-10-01\n', old if course.endswith('Num') else now - DAY)
        w(f'{root}/{course}/Ask sir.md', '# Ask sir\nThird taylor polynomial???\n', old if course.endswith('Num') else now - DAY)
    for course in ('05 School/06 PPS', '05 School/PPS'):
        w(f'{root}/{course}/Exam check.md', '# Exam check\n- [ ] Units for every parameter must be checked 📅 2026-10-31\n- [ ] Know the parameters 📅 2026-10-31\n', old if course.endswith('/PPS') else now - DAY)
    w(f'{root}/Start here.md', '# Start\nSee [[What to check]], [[Ask sir|sir]] and [[Missing note]].\n```\n- [ ] inside a code fence is ignored\n```\n', now - 2 * DAY)
    w(f'{root}/02 Projects/Symbiote.md', '# Symbiote\nTODO: write the viewer\n', now - 3 * DAY)
    w(f'{root}/Tax notes.md', '- [ ] file taxes 📅 2026-01-01\n', now - 3 * DAY)  # sensitive name: must never be read
    w(f'{root}/.obsidian/app.json', '{}')
    w(f'{root}/_symbiote/ignore.md', 'x')
    return root


def make_downloads(root, now=None):
    now = now or time.time()
    same = b'A' * 1000
    w(f'{root}/a.pdf', data=same, mtime=now - 5 * DAY)
    w(f'{root}/a (1).pdf', data=same, mtime=now - 4 * DAY)
    w(f'{root}/sub/a.pdf', data=same, mtime=now - 5 * DAY)
    w(f'{root}/passport scan.jpg', data=same, mtime=now - 5 * DAY)           # same bytes, but sensitive: never hashed
    w(f'{root}/report.docx', data=b'one' * 100, mtime=now - 3 * DAY)
    w(f'{root}/report (1).docx', data=b'two' * 100, mtime=now - 2 * DAY)     # copy-pattern name only
    w(f'{root}/big.iso', data=os.urandom(3 * 1024 * 1024), mtime=now - 10 * DAY)
    w(f'{root}/setup.exe', data=b'MZ' * 400, mtime=now - 60 * DAY)
    w(f'{root}/old.zip', data=b'PK' * 300, mtime=now - 20 * DAY)
    w(f'{root}/old/readme.txt', data=b'hello', mtime=now - 20 * DAY)
    w(f'{root}/movie.mp4.crdownload', data=b'x' * 5000, mtime=now - 3 * DAY)  # leftover
    w(f'{root}/fresh.crdownload', data=b'x' * 100, mtime=now - 60)            # still downloading
    w(f'{root}/National ID.pdf', data=b'ID' * 50, mtime=now - 40 * DAY)
    w(f'{root}/bank_statement_march.pdf', data=b'BS' * 50, mtime=now - 40 * DAY)
    w(f'{root}/Receipt-2024.pdf', data=b'RC' * 50, mtime=now - 40 * DAY)
    w(f'{root}/ancient.txt', data=b'old' * 10, mtime=now - 200 * DAY)
    return root
