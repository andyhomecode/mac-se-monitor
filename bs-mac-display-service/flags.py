"""Flags in black and white, for a sleeve. Red and blue are black or a gray, whichever tells them apart."""
import functools

import numpy as np
from PIL import Image, ImageDraw

import art
from screen import bayer

# Stripes from the top, or from the left: how dark each one is, 0 white to 1 black
ACROSS = {"RU": (0, .5, 1), "DE": (1, .6, .2), "AT": (.8, 0, .8), "HU": (.8, 0, .5), "PL": (0, .8), "UA": (.6, .1), "NL": (.8, 0, .6), "LT": (.2, .6, .9), "BG": (0, .5, .8), "LU": (.8, 0, .4), "EE": (.5, 1, 0), "ID": (.8, 0)}
DOWN = {"FR": (.7, 0, .9), "IT": (.6, 0, .8), "BE": (1, .2, .7), "IE": (.5, 0, .3), "RO": (.7, .2, .9), "MX": (.6, 0, .8), "PE": (.8, 0, .8), "NG": (.6, 0, .6)}
NORDIC = {"SE": (.6, 0), "DK": (.8, 0), "NO": (.8, 0), "FI": (0, .8)}
W, H = 60, 40


def _star(d, x, y, r, ink, turn=-90):
    pts = [(x + (r if k % 2 == 0 else r * .4) * np.cos(np.radians(turn + k * 36)), y + (r if k % 2 == 0 else r * .4) * np.sin(np.radians(turn + k * 36))) for k in range(10)]
    d.polygon(pts, ink)


@functools.lru_cache(None)
def flag(country):
    """60 x 40, True where white, with a black edge. One we can't draw has the Earth on it."""
    gray = Image.new("L", (W, H), 255)
    d = ImageDraw.Draw(gray)
    some, down = ACROSS.get(country) or DOWN.get(country), country in DOWN
    if some:
        for k, dark in enumerate(some):
            a, b = k * (W if down else H) / len(some), (k + 1) * (W if down else H) / len(some)
            d.rectangle((a, 0, b, H) if down else (0, a, W, b), round(255 * (1 - dark)))
    elif country in NORDIC:
        field, cross = (round(255 * (1 - v)) for v in NORDIC[country])
        d.rectangle((0, 0, W, H), field); d.rectangle((18, 0, 26, H), cross); d.rectangle((0, 16, W, 24), cross)
    elif country == "US":
        for k in range(0, 13, 2):
            d.rectangle((0, round(k * H / 13), W, round((k + 1) * H / 13) - 1), 0)
        d.rectangle((0, 0, 27, 21), 0)
        for a in range(4, 26, 5):
            for b in range(4, 20, 6):
                d.rectangle((a, b, a + 1, b + 1), 255)
    elif country == "CN":
        d.rectangle((0, 0, W, H), 0)
        _star(d, 14, 13, 10, 255)
        for x, y in ((29, 5), (35, 11), (35, 19), (29, 25)):
            d.rectangle((x - 1, y - 1, x + 1, y + 1), 255)
    elif country == "CA":
        d.rectangle((0, 0, 14, H), 0); d.rectangle((W - 15, 0, W, H), 0)
        leaf = [(0, -15), (3, -9), (7, -11), (6, -3), (11, -7), (12, -3), (15, -2), (11, 3), (12, 6), (2, 5), (1, 14), (0, 14)]
        d.polygon([(30 + x, 20 + y) for x, y in leaf] + [(29 - x, 20 + y) for x, y in leaf[::-1]], 0)
    elif country == "JP":
        d.ellipse((19, 9, 41, 31), 0)
    elif country == "GB":
        d.rectangle((0, 0, W, H), 90)
        for wide, ink in ((9, 255), (3, 0)):
            d.line((0, 0, W, H), ink, wide); d.line((0, H, W, 0), ink, wide)
        d.rectangle((23, 0, 37, H), 255); d.rectangle((0, 13, W, 27), 255); d.rectangle((26, 0, 34, H), 0); d.rectangle((0, 16, W, 24), 0)
    elif country == "IN":
        d.rectangle((0, 0, W, 12), 120); d.rectangle((0, 27, W, H), 60); d.ellipse((24, 14, 36, 26), None, 0, 2)
    elif country == "CH":
        d.rectangle((0, 0, W, H), 0); d.rectangle((25, 7, 35, 33), 255); d.rectangle((17, 15, 43, 25), 255)
    elif country == "TR":
        d.rectangle((0, 0, W, H), 0); d.ellipse((10, 8, 34, 32), 255); d.ellipse((16, 11, 35, 30), 0); _star(d, 39, 20, 6, 255, 180)
    elif country == "IL":
        d.rectangle((0, 4, W, 9), 60); d.rectangle((0, 30, W, 35), 60); d.polygon([(30, 11), (38, 25), (22, 25)], None, 0); d.polygon([(30, 29), (38, 15), (22, 15)], None, 0)
    elif country == "KR":
        d.pieslice((20, 10, 40, 30), 180, 360, 0); d.pieslice((20, 10, 40, 30), 0, 180, 130)
    elif country == "BR":
        d.rectangle((0, 0, W, H), 90); d.polygon([(30, 4), (55, 20), (30, 36), (5, 20)], 230); d.ellipse((21, 11, 39, 29), 0)
    out = bayer(np.asarray(gray) / 255.)
    if out.all():                                           # nobody we know
        ink, mask = art.cairo("g", 1)
        h, w = ink.shape
        art.stamp(out, (ink, mask), (W - w) // 2, (H - h) // 2)
    out[[0, -1]] = False
    out[:, [0, -1]] = False
    return out
