"""Japanese in dots, for names the 1984 fonts can't spell. The Mac learned it in 1986, with KanjiTalk.

The letters are X11's 14-dot k14, which is in the public domain ("Share and enjoy"), kept in data/kanji.npz.
Those are for small print. For reading from across the room there's large(): Noto Sans JP, drawn at the very size it's shown."""
import functools
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from paint import plain
from screen import DATA, font


@functools.lru_cache(None)
def _letters():
    with np.load(os.path.join(DATA, "kanji.npz")) as z:
        return dict(zip(z["codes"].tolist(), np.unpackbits(z["pictures"], axis=2)[:, :, :14].astype(bool)))


def needed(text):
    """Is there any Japanese in it?"""
    return any(0x3040 <= ord(c) <= 0x30ff or 0x4e00 <= ord(c) <= 0x9fff for c in text)


def picture(text, f=None, width=9999, times=1):
    """A line of text, True where there's ink, in f as far as f can. Cut short to fit the width."""
    f = f or font(12)
    if not needed(text):
        text = plain(text)
        while text and f.getlength(text) > width:
            text = text[:-2].rstrip() + "\u2026"
        return f.picture(text or " ")
    tall = max(14, f.height)
    parts, wide = [], 0
    for c in text:
        lit = _letters().get(ord(c)) if ord(c) > 0x2e80 or c in "\u30fb\u3000" else None
        if lit is None:
            c = plain(c) if c.strip() else " "
            lit = f.picture(c)[:, :int(f.getlength(c))] if c else np.zeros((1, 0), bool)
        elif c == "\u30fb":                                 # the dot between words needn't take a whole space
            lit = lit[:, 4:10]
        cell = np.zeros((tall, lit.shape[1]), bool)
        top = (tall - len(lit)) // 2
        cell[top:top + len(lit)] = lit
        if (wide + cell.shape[1]) * times > width:
            break
        parts.append(cell)
        wide += cell.shape[1]
    return np.hstack(parts).repeat(times, 0).repeat(times, 1) if parts else np.zeros((tall, 1), bool)


def write(f, x, y, text, type=None, width=9999, ink=True, align=0):
    """Write it on a frame. align: 0 starts at x, .5 is centred on it, 1 ends there."""
    lit = picture(text, type, width)
    x = round(x - lit.shape[1] * align)
    f[y:y + len(lit), x:x + lit.shape[1]][lit] = ink


@functools.lru_cache(None)
def _outlines(size):
    return ImageFont.truetype(os.path.join(DATA, "japanese.otf"), size, layout_engine=ImageFont.Layout.BASIC)


def wide(text, size):
    return int(np.ceil(_outlines(size).getlength(text)))


@functools.lru_cache(400)
def large(text, size):
    """A line of the lessons' Japanese, size dots tall, True where there's ink. Smooth: nothing's blown up."""
    im = Image.new("L", (max(wide(text, size), 1), round(size * 1.12)), 0)
    ImageDraw.Draw(im).text((0, round(size * .92)), text, 255, _outlines(size), anchor="ls")
    lit = np.asarray(im) > 120
    lit.flags.writeable = False
    return lit
