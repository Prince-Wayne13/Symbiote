"""Stage E, COMBINE (GU1). Turns the clue records of one minute into a spread of chances over the four options.

1. Every option starts at its base chance (your past rate; equal at first).
2. Each fired clue adds its lean times its strength. Inside a FAMILY only the strongest clue counts in full and the
   others count half (one event seen several ways must not be counted twice).
3. The scores become chances that add to 100% (softmax over ln(base) + GAIN * evidence).
4. Thin data pulls the answer toward the base chances. A clue with no data adds nothing.
Everything it used is returned so the receipt can show it (Design 5.16, stage I).
"""
import math
from collections import defaultdict

import symbiote_clues as sc

COMBINE_VERSION = 'gu1-1'
GAIN = 1.5            # starting guess: how hard evidence moves the chances
FAMILY_REST = 0.5     # starting guess: weight of the non-strongest clues in a family
FULL_DATA = 2.0       # starting guess: summed data-fullness of the clues that had data, for no pull to the base


def equal_base():
    return {o: 1.0 / len(sc.OPTIONS) for o in sc.OPTIONS}


def softmax(logits):
    m = max(logits.values())
    e = {k: math.exp(v - m) for k, v in logits.items()}
    z = sum(e.values())
    return {k: v / z for k, v in e.items()}


def combine(records, base=None):
    base = dict(base or equal_base())
    z = sum(base.values())
    base = {o: max(base.get(o, 0.0), 1e-6) / z for o in sc.OPTIONS}
    fam = defaultdict(list)
    for r in records:
        if r['fired'] and r['strength'] > 0:
            fam[r['family']].append(r)
    evidence = {o: 0.0 for o in sc.OPTIONS}
    used, winners = [], {}
    for f, rs in sorted(fam.items()):
        rs = sorted(rs, key=lambda r: -r['strength'])
        winners[f] = rs[0]['name']
        for i, r in enumerate(rs):
            w = 1.0 if i == 0 else FAMILY_REST
            used.append({'name': r['name'], 'family': f, 'weight': w})
            for o in sc.OPTIONS:
                evidence[o] += w * r['strength'] * r['lean'][o]
    before = softmax({o: math.log(base[o]) + GAIN * evidence[o] for o in sc.OPTIONS})
    real = [r for r in records if not r.get('context')]       # the time of day is not data about what you are doing
    fullness = sum(min(1.0, r['n'] / r['full_n']) for r in real if r['measure'] is not None and r['full_n'])
    pull = min(1.0, fullness / FULL_DATA)
    after = {o: pull * before[o] + (1 - pull) * base[o] for o in sc.OPTIONS}
    has_data = any(r['measure'] is not None for r in real)
    return {'base': {o: round(v, 4) for o, v in base.items()}, 'evidence': {o: round(v, 4) for o, v in evidence.items()},
            'before_pull': {o: round(v, 4) for o, v in before.items()}, 'pull': round(pull, 3),
            'chances': {o: round(v, 4) for o, v in after.items()}, 'used': used, 'family_winner': winners,
            'has_data': has_data, 'top': max(after, key=after.get) if has_data else None}
