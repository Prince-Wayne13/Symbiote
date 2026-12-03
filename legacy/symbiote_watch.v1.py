#!/usr/bin/env python
"""Symbiote watcher: python symbiote_watch.py /path/to/Wayne  ->  http://localhost:8765/symbiote-brain.html"""
import os, re, sys, json, time, subprocess, threading, functools, http.server

vault = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else '.')
here = os.path.dirname(os.path.abspath(__file__))
log_path = os.path.join(here, 'events.jsonl')
port = int(os.environ.get('PORT', 8765))

def scan():
    out = {}
    for dp, dn, fn in os.walk(vault):
        dn[:] = [d for d in dn if not d.startswith('.')]
        for f in fn:
            if f.endswith('.md'):
                p = os.path.join(dp, f)
                try:
                    out[os.path.relpath(p, vault).replace(os.sep, '/')] = os.stat(p).st_mtime
                except OSError:
                    pass
    return out

def head():
    try:
        return subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=vault, text=True, stderr=subprocess.DEVNULL).strip()
    except Exception:
        return ''

def links(rel):
    try:
        txt = open(os.path.join(vault, rel), encoding='utf-8', errors='ignore').read()
    except OSError:
        return []
    return sorted({re.split(r'[|#]', m)[0].split('/')[-1].strip() for m in re.findall(r'\[\[([^\]]+)\]\]', txt)})

class H(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header('Cache-Control', 'no-store')
        super().end_headers()
    def log_message(self, *a):
        pass

open(log_path, 'a').close()
srv = http.server.ThreadingHTTPServer(('127.0.0.1', port), functools.partial(H, directory=here))
threading.Thread(target=srv.serve_forever, daemon=True).start()
print(f'watching {vault}\nopen http://localhost:{port}/symbiote-brain.html')

state, last_head, batch = scan(), head(), int(time.time())
while True:
    time.sleep(1)
    cur = scan()
    evs = [('create', p) for p in cur if p not in state] + \
          [('modify', p) for p in cur if p in state and cur[p] != state[p]] + \
          [('delete', p) for p in state if p not in cur]
    if evs:
        time.sleep(1.5)  # let a patch or AI write finish, so one burst = one batch
        cur = scan()
        h = head()
        src = 'push' if h != last_head else 'edit'
        batch += 1
        with open(log_path, 'a', encoding='utf-8') as f:
            for ty, p in evs:
                f.write(json.dumps({'t': int(time.time() * 1000), 'type': ty, 'path': p, 'batch': batch, 'src': src,
                                    'links': links(p) if ty != 'delete' else []}) + '\n')
        print(f'{src}: {len(evs)} change(s)')
        state, last_head = cur, h
