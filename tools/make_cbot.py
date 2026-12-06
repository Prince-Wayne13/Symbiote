#!/usr/bin/env python3
"""Draws the C-BOT pictures (assets/c-bot.png and assets/c-bot-blink.png). Needs Pillow. Run: python tools/make_cbot.py"""
import os
from PIL import Image, ImageDraw

W, H, K = 96, 132, 8          # drawing size and supersampling
SCALE = 0.87                  # final size: 13% smaller
OUT, WHITE, VIS, VIS_E = '#a9b4d6', '#ffffff', '#0b1226', '#2c3a63'
ICE, ICE_D, TEAL, SH = '#7fd8ff', '#3b9eee', '#1ae6cc', '#b4bdd2'
ASSETS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'assets')


def build(blink):
    im = Image.new('RGBA', (W * K, H * K), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    E = lambda b, fill, line=None, w=0: d.ellipse([v * K for v in b], fill=fill, outline=line, width=int(w * K))
    L = lambda p, fill, w: d.line([v * K for v in p], fill=fill, width=int(w * K), joint='curve')

    def hand(cx, cy, side):
        """Three-finger hand: round palm, three short rounded fingers fanning outward and down."""
        for ang_x, ang_y in ((side * 8.0, -1.5), (side * 7.0, 3.6), (side * 3.6, 7.6)):
            fx, fy = cx + ang_x, cy + ang_y
            L((cx, cy, fx, fy), ICE_D, 5.0)          # finger rim
        for ang_x, ang_y in ((side * 8.0, -1.5), (side * 7.0, 3.6), (side * 3.6, 7.6)):
            fx, fy = cx + ang_x, cy + ang_y
            L((cx, cy, fx, fy), ICE, 3.2)            # finger fill
            E((fx - 1.6, fy - 1.6, fx + 1.6, fy + 1.6), ICE)
        E((cx - 5.4, cy - 5.4, cx + 5.4, cy + 5.4), ICE, ICE_D, 1.4)   # palm

    E((16, 121, 80, 129), SH)                                        # ground shadow
    L((48, 4, 48, 22), OUT, 2.2)                                     # antenna
    E((42, 0, 54, 12), TEAL, '#e8fffb', 1)
    L((27, 95, 15, 102), OUT, 3.2)                                   # arms
    L((69, 95, 81, 102), OUT, 3.2)
    hand(12, 104, -1)
    hand(84, 104, 1)
    E((22, 70, 74, 120), WHITE, OUT, 2.4)                            # body
    s = [(0, 3), (9, -1), (9, 2), (3, 6), (3, 8), (9, 5), (12, 7), (12, 13), (3, 18), (3, 15), (9, 12), (9, 10), (2, 13), (0, 12)]
    d.polygon([((48 + (x - 6) * 0.78) * K, (101 + (y - 9) * 0.78) * K) for x, y in s], fill=ICE_D)   # chest S
    E((8, 22, 88, 86), WHITE, OUT, 2.6)                              # head
    E((15, 32, 81, 76), VIS, VIS_E, 1.4)                             # visor
    if blink:
        L((30, 57, 38, 57), ICE, 2.2)
        L((58, 57, 66, 57), ICE, 2.2)
    else:
        E((30, 50, 38, 63), ICE)                                     # small, cute eyes
        E((58, 50, 66, 63), ICE)
        E((32, 52, 35, 56), '#e9fbff')
        E((60, 52, 63, 56), '#e9fbff')
    return im.resize((round(W * SCALE), round(H * SCALE)), Image.LANCZOS)


if __name__ == '__main__':
    build(False).save(os.path.join(ASSETS, 'c-bot.png'))
    build(True).save(os.path.join(ASSETS, 'c-bot-blink.png'))
