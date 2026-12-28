"""A label out of a Dymo gun: capitals punched white into a plastic tape, and stuck on by hand, so never quite straight."""
import functools

import numpy as np
from PIL import Image, ImageDraw

from screen import bayer
from vector import _STROKES

BIG = 6                                                     # drawn this much larger first
GAP, THIN = 1.9, .84                                        # between letters, on vector.py's grid of 4 by 6, and how much narrower than that they are
OURS = dict(_STROKES, A=[[(0, 6), (2, 0), (4, 6)], [(.8, 4), (3.2, 4)]], M=[[(0, 6), (0, 0), (2, 3.6), (4, 0), (4, 6)]])
DIGITS = {c: _STROKES[c] for c in "23456789"} | {"0": _STROKES["O"], "1": [[(1, 1), (2, 0), (2, 6)]]}


def rounded(run):
    """The same stroke with its slanting corners rounded off. The square ones stay."""
    for _ in range(2):
        out = [run[0]]
        for a, b, c in zip(run, run[1:], run[2:]):
            u, v = np.subtract(b, a), np.subtract(c, b)
            if u @ v > .5 * np.hypot(*u) * np.hypot(*v):
                out += [tuple(np.subtract(b, u * .3)), tuple(np.add(b, v * .3))]
            else:
                out.append(b)
        run = out + [run[-1]]
    return run


def _wide(c):
    """How far a letter goes, and where it starts."""
    xs = [x for run in OURS.get(c, ()) for x, _ in run]
    return (max(xs) - min(xs), min(xs)) if xs else (1.6, 0)


@functools.lru_cache(None)
def label(text, tall=16, tilt=0., tape=.3, stroke=2.5, margin=6):
    """The label as (picture, where it covers what's under it). tall: its capitals. tilt: in degrees, up to the right."""
    k, pad = tall / 6 * BIG, margin * BIG
    long = sum(_wide(c)[0] + GAP for c in text) - GAP
    size = int(long * k * THIN + 2 * pad), int((tall + 13) * BIG)
    plastic, letters, dent = (Image.new("L", size) for _ in range(3))
    ImageDraw.Draw(plastic).rectangle((0, 0, *size), 255)
    inks = [(ImageDraw.Draw(letters), stroke * BIG / 2), (ImageDraw.Draw(dent), (stroke + 4) * BIG / 2)]
    rng, x = np.random.default_rng(len(text) * 7 + ord(text[0])), pad
    for c in text:
        w, first = _wide(c)
        y = 6.5 * BIG + rng.uniform(-.5, .5) * BIG          # each one's a squeeze of the hand
        for run in OURS.get(c, ()):
            pts = [(x + (a - first) * k * THIN, y + b * k) for a, b in rounded(run)]
            for d, r in inks:
                d.line(pts, 255, round(2 * r))
                for a, b in pts:
                    d.ellipse((a - r, b - r, a + r, b + r), 255)
        x += (w + GAP) * k * THIN
    turned = [np.asarray((im := i.rotate(tilt, Image.BICUBIC, expand=True)).resize((im.width // BIG, im.height // BIG), Image.BOX), float) / 255 for i in (plastic, letters, dent)]
    on, lit, low = turned[0] > .5, turned[1] > .5, turned[2] > .5
    inside = np.pad(on, 1)
    inside = on & inside[:-2, 1:-1] & inside[2:, 1:-1] & inside[1:-1, :-2] & inside[1:-1, 2:]
    return (bayer(np.full(on.shape, tape)) & ~low | lit | ~inside) & on, on


def stick(f, x, y, text, *how, **more):
    """Put one on a picture, with its middle there."""
    lit, on = label(text, *how, **more)
    top, left = round(y - len(lit) / 2), round(x - lit.shape[1] / 2)
    there = f[top:top + len(lit), left:left + lit.shape[1]]
    there[on] = lit[on]
