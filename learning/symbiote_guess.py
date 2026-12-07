"""First guess and receipts (GU1, stages C to E and I). Reads time_table.jsonl, runs the clues and the combiner on every
1-minute slot, and writes one receipt per 5-minute row to receipts.jsonl. Nothing is asked and nothing is learned yet:
`shown` and `answer` stay null until the check-in bubble exists (CK1).

    python learning/symbiote_guess.py run [data_dir] [--out receipts.jsonl] [--weights w.json] [--app-lists lists.json]
    python learning/symbiote_guess.py explain receipts.jsonl [N]     # plain words for receipt N (default: the last)

Data movement: time_table.jsonl -> clues (per slot) -> combine (per slot) -> mean of the slots with data = the row's
spread -> receipts.jsonl. Averaging slots is averaging Symbiote's own guesses, which R-17.6 allows.
The receipt keeps the raw measure of EVERY clue (silent ones and no-data ones too) so a past row can be re-scored.
"""
import os, sys, json, argparse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import symbiote_clues as sc
import symbiote_combine as sb

RECEIPT_VERSION = 'gu1-2'
MIN_SLOTS = 3         # starting guess (B-12): a row needs data in at least 3 of its 5 minutes before it may give a guess; a shorter stretch is noise
TIE_MARGIN = 0.02     # starting guess (B-10): when the top two chances are closer than this there is no guess, only an order


def read_rows(path):
    rows = []
    with open(path, encoding='utf-8') as f:
        for ln in f:
            try:
                r = json.loads(ln)
            except ValueError:
                continue
            if isinstance(r, dict) and 'slots' in r and isinstance(r.get('t'), (int, float)):
                rows.append(r)
    return sorted(rows, key=lambda r: r['t'])


def guess_row(row, ctx=None, weights=None, weights_version='start', base=None):
    """One receipt for one 5-minute row."""
    slots, chances_by_slot = {}, []
    for m in sorted(row['slots'], key=int):
        slot = row['slots'][m]
        recs = sc.evaluate(slot, ctx, weights)
        res = sb.combine(recs, base)
        slots[m] = {'clues': recs, 'combine': res}
        if res['has_data']:
            chances_by_slot.append(res['chances'])
    if chances_by_slot:
        row_ch = {o: round(sum(c[o] for c in chances_by_slot) / len(chances_by_slot), 4) for o in sc.OPTIONS}
        order = sorted(row_ch, key=row_ch.get, reverse=True)
        margin = round(row_ch[order[0]] - row_ch[order[1]], 4)
        top = order[0] if (margin >= TIE_MARGIN and len(chances_by_slot) >= MIN_SLOTS) else None     # a tie is not a guess (first in the list is not a reason)
    else:
        row_ch, order, top, margin = None, [], None, None
    prog = {}
    for s in row['slots'].values():
        for k, v in (s.get('front_secs') or {}).items():
            prog[k] = prog.get(k, 0.0) + v
    return {'t': row['t'], 'type': 'receipt', 'version': RECEIPT_VERSION, 'clues_version': sc.CLUES_VERSION,
            'combine_version': sb.COMBINE_VERSION, 'weights_version': weights_version,
            'program': max(prog, key=prog.get) if prog else None,
            'file': next((s['files']['front_file'] for s in row['slots'].values()
                          if s.get('files') and s['files'].get('front_file')), None),
            'slots_with_data': len(chances_by_slot), 'chances': row_ch, 'order': order, 'margin': margin, 'thin': len(chances_by_slot) < MIN_SLOTS, 'guess': top,
            'slots': slots, 'shown': None, 'answer': None}


def run(data_dir, out=None, weights_path=None, lists_path=None, base=None):
    rows = read_rows(os.path.join(data_dir, 'time_table.jsonl'))
    weights, wv = sc.load_weights(weights_path)
    ctx = {}
    if lists_path:
        with open(lists_path, encoding='utf-8') as f:
            ctx['app_lists'] = json.load(f)
    if base is None and weights_path:                     # the learner also saves your past rate of each answer
        with open(weights_path, encoding='utf-8') as f:
            base = (json.load(f) or {}).get('base')
    receipts = [guess_row(r, ctx, weights, wv, base) for r in rows]
    out = out or os.path.join(data_dir, 'receipts.jsonl')
    tmp = out + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        for r in receipts:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')
    os.replace(tmp, out)
    return receipts, out


def explain(rc):
    """Plain words, bottom up (the error ladder): data -> measures -> clues -> families -> chances."""
    L = ['Receipt for the 5 minutes starting at t=%s (program %s, file %s)' % (rc['t'], rc['program'], rc['file']),
         'Versions: clues %s, combine %s, weights %s' % (rc['clues_version'], rc['combine_version'], rc['weights_version'])]
    if not rc['slots_with_data']:
        return '\n'.join(L + ['No guess: none of the clues had data in these minutes.'])
    for m, s in sorted(rc['slots'].items(), key=lambda kv: int(kv[0])):
        res = s['combine']
        if not res['has_data']:
            L.append('Minute %s: no data from any clue.' % m)
            continue
        L.append('Minute %s: top %s, chances %s' % (m, res['top'], ', '.join('%s %d%%' % (o, round(100 * v)) for o, v in res['chances'].items())))
        for r in s['clues']:
            if r['fired']:
                lean = ', '.join('%s %+g' % (o, v) for o, v in r['lean'].items() if v)
                L.append('   on:  %s (family %s) measure=%s, n=%s/%s, strength %s, leans %s' % (
                    r['name'], r['family'], r['measure'], r['n'], r['full_n'], r['strength'], lean))
        quiet = [r['name'] for r in s['clues'] if not r['fired'] and r['measure'] is not None]
        nodata = [r['name'] for r in s['clues'] if r['measure'] is None]
        L.append('   quiet (had data, did not fire): %s' % (', '.join(quiet) or 'none'))
        L.append('   no data: %s' % (', '.join(nodata) or 'none'))
        L.append('   family winners: %s; pulled toward base by %d%% (thin data)' % (res['family_winner'], round(100 * (1 - res['pull']))))
    why = ''
    if not rc['guess']:
        why = ' (too little data: %d of 5 minutes, need %d)' % (rc['slots_with_data'], MIN_SLOTS) if rc.get('thin') else ' (too close to call)'
    L.append('Row guess: %s%s. Order: %s. Chances: %s' % (rc['guess'] or 'none', why, ' > '.join(rc['order']), rc['chances']))
    L.append('Shown to you: %s. Your answer: %s.' % (rc['shown'], rc['answer']))
    return '\n'.join(L)


def main(argv=None):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    r = sub.add_parser('run')
    r.add_argument('data_dir', nargs='?', default=os.path.dirname(HERE))
    r.add_argument('--out')
    r.add_argument('--weights')
    r.add_argument('--app-lists')
    e = sub.add_parser('explain')
    e.add_argument('path')
    e.add_argument('n', nargs='?', type=int, default=-1)
    a = ap.parse_args(argv)
    if a.cmd == 'run':
        receipts, out = run(a.data_dir, a.out, a.weights, a.app_lists)
        g = {}
        for rc in receipts:
            g[rc['guess']] = g.get(rc['guess'], 0) + 1
        print('%d rows -> %s; guesses: %s' % (len(receipts), out, g))
        return 0
    rcs = [json.loads(x) for x in open(a.path, encoding='utf-8') if x.strip()]
    if not rcs:
        print('no receipts')
        return 1
    print(explain(rcs[a.n]))
    return 0


if __name__ == '__main__':
    sys.exit(main())
