"""Receives the browser tag from the Symbiote Browser Tag extension and saves it.

What is kept: time (from this PC, not from the browser), kind, your own tag, playing yes/no, browser name,
site name, tab title and address (decision R-11: no privacy limits), and the layout (split / single / unknown)
with the other pages on screen when split. Unknown fields are still dropped, so the file stays a known shape.
"""
import os, re, json, threading
import symbiote_paths

EXTENSION_ID = 'hkpgfimpkaepekakfeilhlnnbbpnpaco'          # fixed by the "key" in symbiote-browser/manifest.json
KINDS = ('video', 'ai_chat', 'docs', 'mail', 'social', 'code', 'search', 'pdf', 'other')
BROWSERS = ('chrome', 'edge', 'other')
HERE = os.path.dirname(os.path.abspath(__file__))   # the folder symbiote_watch.py lives in
LOG_DIR = symbiote_paths.data_dir()                  # SH8: the user's folder; tests point this somewhere else
_lock = threading.Lock()


def allowed_origin(origin):
    return origin == 'chrome-extension://' + EXTENSION_ID


def _pane(body):
    """One page: kind, your tag, sound, site name, title, address. None if the kind is not one we know."""
    if not isinstance(body, dict) or body.get('kind') not in KINDS:
        return None
    tag = body.get('tag', '')
    tag = re.sub(r'[\x00-\x1f\x7f]', '', tag).strip()[:40] if isinstance(tag, str) else ''
    p = {'kind': body['kind'], 'tag': tag, 'playing': body.get('playing') is True}
    d = body.get('domain')
    if isinstance(d, str) and re.fullmatch(r'[a-z0-9.-]{1,80}', d):
        p['domain'] = d
    for k, cap in (('title', 300), ('url', 2000)):
        v = body.get(k)
        if isinstance(v, str) and v:
            p[k] = re.sub(r'[\x00-\x1f\x7f]', '', v)[:cap]
    return p


def clean(body, now):
    """The page in front, plus (when the browser is in split view) the other pages on screen. Unknown fields are dropped."""
    p = _pane(body)
    if p is None:
        return None
    rec = {'t': round(now, 3), 'kind': p['kind'], 'tag': p['tag'], 'playing': p['playing'],
           'browser': body.get('browser') if body.get('browser') in BROWSERS else 'other'}
    for k in ('domain', 'title', 'url'):
        if k in p:
            rec[k] = p[k]
    rec['split'] = body.get('split') is True
    # split = two pages side by side, single = one page, unknown = this Chrome cannot say (Chrome 155+ can)
    rec['layout'] = body.get('layout') if body.get('layout') in ('split', 'single', 'unknown') else ('split' if rec['split'] else 'single')
    others = [q for q in (_pane(o) for o in (body.get('others') or [])[:3]) if q]
    if others:
        rec['others'] = others
    return rec


def log_path():
    return os.path.join(LOG_DIR, 'browser_tabs.jsonl')


def append(rec):
    os.makedirs(LOG_DIR, exist_ok=True)
    with _lock, open(log_path(), 'a', encoding='utf-8') as f:
        f.write(json.dumps(rec, ensure_ascii=False) + '\n')
