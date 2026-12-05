"""Receives the browser tag from the Symbiote Browser Tag extension and saves it.

What is kept: time (from this PC, not from the browser), kind, your own tag, playing yes/no, browser name,
site name, tab title and address (decision R-11: no privacy limits). Unknown fields are still dropped, so the
file stays a known shape.
"""
import os, re, json, threading

EXTENSION_ID = 'hkpgfimpkaepekakfeilhlnnbbpnpaco'          # fixed by the "key" in symbiote-browser/manifest.json
KINDS = ('video', 'ai_chat', 'docs', 'mail', 'social', 'code', 'search', 'pdf', 'other')
BROWSERS = ('chrome', 'edge', 'other')
HERE = os.path.dirname(os.path.abspath(__file__))   # the folder symbiote_watch.py lives in
LOG_DIR = HERE                                        # tests point this somewhere else
_lock = threading.Lock()


def allowed_origin(origin):
    return origin == 'chrome-extension://' + EXTENSION_ID


def clean(body, now):
    """Keep only the allowed fields. Returns None when the kind is not one we know."""
    if not isinstance(body, dict) or body.get('kind') not in KINDS:
        return None
    tag = body.get('tag', '')
    tag = re.sub(r'[\x00-\x1f\x7f]', '', tag).strip()[:40] if isinstance(tag, str) else ''
    rec = {'t': round(now, 3), 'kind': body['kind'], 'tag': tag, 'playing': body.get('playing') is True,
           'browser': body.get('browser') if body.get('browser') in BROWSERS else 'other'}
    d = body.get('domain')
    if isinstance(d, str) and re.fullmatch(r'[a-z0-9.-]{1,80}', d):
        rec['domain'] = d
    for k, cap in (('title', 300), ('url', 2000)):
        v = body.get(k)
        if isinstance(v, str) and v:
            rec[k] = re.sub(r'[\x00-\x1f\x7f]', '', v)[:cap]
    return rec


def log_path():
    return os.path.join(LOG_DIR, 'browser_tabs.jsonl')


def append(rec):
    os.makedirs(LOG_DIR, exist_ok=True)
    with _lock, open(log_path(), 'a', encoding='utf-8') as f:
        f.write(json.dumps(rec, ensure_ascii=False) + '\n')
