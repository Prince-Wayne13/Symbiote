#!/usr/bin/env python3
"""Draws every C-BOT picture into assets/ (idle, blink, wave, walk, jump, cheer, look). Needs Pillow.
Run: python tools/make_cbot.py"""
import os
import math
from PIL import Image, ImageDraw

W, H, K = 136, 132, 8         # drawing size and supersampling (wide, so raised hands have room)
OX = 20                       # the bot itself is drawn 20 px in from the left edge
SCALE = 0.87                  # final size
OUT, WHITE, VIS, VIS_E = '#a9b4d6', '#ffffff', '#0b1226', '#2c3a63'
ICE, ICE_D, TEAL, SH = '#7fd8ff', '#3b9eee', '#1ae6cc', '#b4bdd2'
EYE_SHINE = '#e9fbff'
ASSETS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'src', 'assets')
S_MARK = [(0, 3), (9, -1), (9, 2), (3, 6), (3, 8), (9, 5), (12, 7), (12, 13), (3, 18), (3, 15), (9, 12), (9, 10), (2, 13), (0, 12)]

LEFT_REST, RIGHT_REST = (6, 100), (90, 100)      # hands float beside the body, not joined to it


def _leaf(cx, cy, half_len, inner_w, outer_w, taper):
    """Outline of a smooth paddle: pointed ends, flatter inner edge, fuller outer edge, wider at the top."""
    left, right = [], []
    n = 40
    for i in range(n + 1):
        u = i / n
        s = math.sin(math.pi * u) ** 0.55 * (1 - taper * u)
        y = cy - half_len + 2 * half_len * u
        left.append((cx - inner_w * s, y))
        right.append((cx + outer_w * s, y))
    return left + right[::-1]


def hand_layer(flip):
    """One floating leaf-shaped arm (like a small wing, not joined to the body), tip pointing down, in a 30x30 tile."""
    t = Image.new('RGBA', (30 * K, 30 * K), (0, 0, 0, 0))
    d = ImageDraw.Draw(t)

    def leaf(cx, cy, half_len, half_wid, shift=0.0):
        pts = []
        for i in range(0, 41):                                   # one side, top to bottom
            u = i / 40
            pts.append((cx + shift + half_wid * math.sin(math.pi * u) ** 0.5, cy - half_len + 2 * half_len * u))
        for i in range(40, -1, -1):                              # other side, bottom to top
            u = i / 40
            pts.append((cx + shift - half_wid * math.sin(math.pi * u) ** 0.5, cy - half_len + 2 * half_len * u))
        return [(x * K, y * K) for x, y in pts]

    body = leaf(15, 15, 13, 6.4)
    d.polygon(body, fill=ICE)
    d.line(body + [body[0]], fill=ICE_D, width=int(1.5 * K), joint='curve')
    d.polygon(leaf(15, 14, 10, 2.2, shift=-2.2), fill='#c8f1ff')                         # soft highlight along the leaf
    return t.transpose(Image.FLIP_LEFT_RIGHT) if flip else t


def build(pose):
    p = dict(lh=LEFT_REST, rh=RIGHT_REST, la=-7, ra=7, eyes='open', dy=0, feet=None, shadow=1.0, squash=0)
    p.update(pose)
    im = Image.new('RGBA', (W * K, H * K), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    sh = lambda seq: [(v + OX) * K if i % 2 == 0 else v * K for i, v in enumerate(seq)]
    E = lambda b, fill, line=None, w=0: d.ellipse(sh(b), fill=fill, outline=line, width=int(w * K))
    L = lambda pts, fill, w: d.line(sh(pts), fill=fill, width=int(w * K), joint='curve')
    dy, sq = p['dy'], p['squash']

    if p['shadow']:
        sw = 32 * p['shadow']
        E((48 - sw, 121 + sq, 48 + sw, 129 + sq), SH)
    if p['feet']:                                                    # walking feet: (left lift, right lift)
        for cx, lift in ((36, p['feet'][0]), (60, p['feet'][1])):
            E((cx - 7, 116 - lift + dy, cx + 7, 125 - lift + dy), WHITE, OUT, 2)
    top = dy + sq
    L((48, 4 + top, 48, 22 + top), OUT, 2.2)                         # antenna
    E((42, 0 + top, 54, 12 + top), TEAL, '#e8fffb', 1)
    E((22, 70 + dy, 74, 120 + dy), WHITE, OUT, 2.4)                  # body
    d.polygon([((OX + 48 + (x - 6) * 0.78) * K, (101 + dy + (y - 9) * 0.78) * K) for x, y in S_MARK], fill=ICE_D)
    E((8, 22 + top, 88, 86 + dy + sq // 2), WHITE, OUT, 2.6)         # head
    E((15, 32 + top, 81, 76 + dy + sq // 2), VIS, VIS_E, 1.4)        # visor
    ey = 50 + top
    ex = {'left': -4, 'right': 4}.get(p['eyes'], 0)
    if p['eyes'] == 'blink':
        L((30, 57 + top, 38, 57 + top), ICE, 2.2); L((58, 57 + top, 66, 57 + top), ICE, 2.2)
    elif p['eyes'] == 'happy':                                       # ^ ^ eyes
        for cx in (34, 62):
            d.arc([(OX + cx - 5) * K, (54 + top) * K, (OX + cx + 5) * K, (64 + top) * K], 200, 340, fill=ICE, width=int(2.4 * K))
    else:
        for cx in (34, 62):
            E((cx - 4 + ex, ey, cx + 4 + ex, ey + 13), ICE)
            E((cx - 2 + ex, ey + 2, cx + 1 + ex, ey + 6), EYE_SHINE)
    for key, flip in (('lh', False), ('rh', True)):                  # floating arms, drawn on top
        (cx, cy), ang = p[key], p['la' if key == 'lh' else 'ra']
        tile = hand_layer(flip).rotate(ang, resample=Image.BICUBIC, center=(15 * K, 15 * K))
        im.alpha_composite(tile, (int((OX + cx - 15) * K), int((cy - 15 + dy) * K)))
    return im.resize((round(W * SCALE), round(H * SCALE)), Image.LANCZOS)


UP = 180
FRAMES = {
    'c-bot': {},
    'c-bot-blink': {'eyes': 'blink'},
    # wave: right hand up beside the head, swinging side to side
    'c-bot-wave-1': {'rh': (98, 60), 'ra': UP + 24, 'eyes': 'happy'},
    'c-bot-wave-2': {'rh': (100, 54), 'ra': UP + 6, 'eyes': 'happy'},
    'c-bot-wave-3': {'rh': (98, 60), 'ra': UP - 22, 'eyes': 'happy'},
    'c-bot-wave-4': {'rh': (100, 54), 'ra': UP + 6, 'eyes': 'happy'},
    # walk: feet step, arms swing opposite each other, eyes look the way it goes
    'c-bot-walk-left-1': {'feet': (4, 0), 'lh': (12, 95), 'rh': (84, 105), 'eyes': 'left'},
    'c-bot-walk-left-2': {'feet': (0, 4), 'lh': (12, 105), 'rh': (84, 95), 'eyes': 'left'},
    'c-bot-walk-right-1': {'feet': (4, 0), 'lh': (12, 95), 'rh': (84, 105), 'eyes': 'right'},
    'c-bot-walk-right-2': {'feet': (0, 4), 'lh': (12, 105), 'rh': (84, 95), 'eyes': 'right'},
    # jump: crouch, rise, peak
    'c-bot-jump-1': {'squash': 5, 'dy': 4, 'lh': (12, 108), 'rh': (84, 108), 'shadow': 1.15},
    'c-bot-jump-2': {'lh': (8, 86), 'rh': (88, 86), 'la': -24, 'ra': 24, 'shadow': 0.7, 'eyes': 'happy'},
    'c-bot-jump-3': {'lh': (-4, 56), 'rh': (100, 56), 'la': UP + 16, 'ra': UP - 16, 'shadow': 0, 'eyes': 'happy'},
    # cheer: both hands up, one then the other higher
    'c-bot-cheer-1': {'lh': (-4, 44), 'rh': (100, 58), 'la': UP + 16, 'ra': UP - 16, 'eyes': 'happy'},
    'c-bot-cheer-2': {'lh': (-4, 58), 'rh': (100, 44), 'la': UP + 16, 'ra': UP - 16, 'eyes': 'happy'},
    # look around
    'c-bot-look-left': {'eyes': 'left'},
    'c-bot-look-right': {'eyes': 'right'},
}

if __name__ == '__main__':
    for name, pose in FRAMES.items():
        build(pose).save(os.path.join(ASSETS, name + '.png'))
    print('wrote %d pictures' % len(FRAMES))
