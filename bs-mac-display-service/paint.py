"""Shortcuts for drawing on a frame: pens, words, MacPaint's patterns."""
import contextlib
import functools
import re

import numpy as np
from PIL import Image, ImageDraw

from screen import H, W, bayer, font
from scenes.gazette import plain, wrap

# MacPaint's own kind of patterns, 8 x 8, X black
_PATTERNS = {
    "bricks": "XXXXXXXX X....... X....... X....... XXXXXXXX ....X... ....X... ....X...",
    "waves": "........ .XX..... X..X..X. ....XX.. ........ .....XX. .X..X..X ..XX....",
    "dirt": "X....... ....X... ........ ..X....X ........ .X...... .....X.. ........",
    "stripes": "X...X... .X...X.. ..X...X. ...X...X X...X... .X...X.. ..X...X. ...X...X",
    "gravel": ".XX..... X..X.XX. X..XX..X .XX.X..X ..X..XX. .X.X.... .X.X.XX. ..X.X..X",
    "clay": "XXXXXXXX ........ ........ XXX.XXXX ........ ........ XXXXXXX. ........",
    "grass": "X...X... X.X.X.X. ..X...X. ........ ..X...X. X.X.X.X. X...X... ........",
}


@contextlib.contextmanager
def pen(f):
    """Something to draw on a frame with. The frame changes when you're done: with pen(f) as d: ..."""
    im = Image.fromarray(f)
    d = ImageDraw.Draw(im)
    d.fontmode = "1"
    yield d
    f[:] = np.asarray(im)


def black():
    return np.zeros((H, W), bool)


def words(d, x, y, text, f=None, ink=1, align=0):
    """One line. align: 0 starts at x, .5 is centred on it, 1 ends there. Returns where it ends."""
    f, text = f or font(12), plain(str(text))
    w = f.getlength(text)
    x = round(x - w * align)
    d.text((x, round(y)), text, ink, f)
    return x + int(w)


def lines(d, x, y, width, text, f=None, ink=1, most=20, step=None, align=0):
    """A paragraph. Returns where the next line would go."""
    f = f or font(12)
    for line in wrap(d, plain(text), f, width, most):
        words(d, x, y, line, f, ink, align)
        y += step or f.line
    return y


@functools.lru_cache(None)
def pattern(name):
    """The whole screen in a pattern. A number, 0 to 1, is that much gray."""
    if not isinstance(name, str):
        return bayer(np.full((H, W), float(name)))
    tile = np.array([[c == "." for c in row] for row in _PATTERNS[name].split()])
    return np.tile(tile, (H // 8 + 1, W // 8))[:H, :W]


def shape(points, kind="polygon", radius=0):
    """Where a shape is, True inside. kind: polygon, ellipse, rectangle, rounded_rectangle."""
    im = Image.new("1", (W, H), 0)
    d = ImageDraw.Draw(im)
    if kind == "polygon":
        d.polygon([tuple(p) for p in points], 1, 1)
    elif kind == "rounded_rectangle":
        d.rounded_rectangle(points, radius, 1, 1)
    else:
        getattr(d, kind)(points, 1, 1)
    return np.array(im)


def fill(f, where, pat, edge=None):
    """Paint a pattern where a mask says. edge: draw its outline too, 0 or 1."""
    f[where] = pattern(pat)[where]
    if edge is not None:
        p = np.pad(where, 1)
        inner = p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:]
        f[where & ~inner] = bool(edge)


def ago(t, now):
    """"3 hours ago" and so on."""
    s = max(now - t, 0)
    for size, name in ((86400, "day"), (3600, "hour"), (60, "minute")):
        if s >= size:
            n = int(s // size)
            return f"{n} {name}{'s' * (n != 1)} ago"
    return "just now"


def large(d, x, y, text, width, sizes=(72, 48, 36, 24), ink=1, align=0, name="New York", style=""):
    """One line, as large as fits: this is seen from across a room. Returns how tall its line is."""
    f = next((font(s, name, style) for s in sizes if font(s, name, style).getlength(plain(str(text))) <= width), font(sizes[-1], name, style))
    text = plain(str(text))
    if f.getlength(text) > width:
        while text and f.getlength(text + "\u2026") > width:
            text = text[:-1].rstrip()
        text += "\u2026"
    words(d, x, y, text, f, ink, align)
    return f.line


def paragraph(d, x, y, text, width, height, sizes=(36, 24), ink=1, align=0, name="New York"):
    """Several lines, as large as they fit in a box. Returns where they end."""
    for s in sizes:
        f = font(s, name)
        rows = wrap(d, plain(text), f, width, 99)
        if len(rows) * f.line <= height and all(f.getlength(r) <= width for r in rows):
            break
    return lines(d, x, y, width, text, f, ink, max(height // f.line, 1), align=align)


def halo(f, g, wide=3):
    """Put white words, g, on a picture, with black around them so they can be read over anything."""
    fat = g.copy()
    for _ in range(wide):
        p = np.pad(fat, 1)
        fat = p[1:-1, 1:-1] | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
    f[fat] = False
    f[g] = True


def turn_page(a, b, k, spine, edge, top, bottom):
    """A leaf turning, k (0 to 1) of the way from picture a to b. It's fixed at spine and reaches to edge.

    What's to the left of the spine changes only when the leaf comes down on it: a book. With nothing there, it's a stapled paper."""
    f, wide = b.copy(), edge - spine
    book = spine - wide >= 0
    c = 1 - 2 * k if book else 1 - k                         # how wide the leaf looks, 1 flat on the right to -1 flat on the left
    if book:
        f[top:bottom, spine - wide:spine] = a[top:bottom, spine - wide:spine]
    long = round(abs(c) * wide)
    if long < 2:
        return f
    if c > 0:
        at = np.arange(long) * wide // long + spine
        f[top:bottom, spine:spine + long] = a[top:bottom, at]
        f[top:bottom, spine + long:spine + long + 3] = False
    else:
        at = spine - wide + np.arange(long) * wide // long
        f[top:bottom, spine - long:spine] = b[top:bottom, at]
        f[top:bottom, max(spine - long - 3, 0):spine - long] = False
    return f


_SHORT = {"mr", "mrs", "ms", "dr", "st", "jr", "sr", "vs", "no", "inc", "gen", "sen", "gov", "rep", "lt", "col", "sgt", "capt", "c", "ca", "co", "mt"}


def sentences(text, most, f=None, width=0, rows=0):
    """The first sentence or two of something long, in its own words: up to most of them, or as many as fit in rows of a font. Always at least one."""
    text, ends = plain(text), []
    for m in re.finditer(r"""[.!?]["'\u201d\u2019)]*(?=\s+["'\u201c\u2018(]?[A-Z0-9])""", text):
        word = text[:m.start()].split()[-1:] or [""]
        word = word[0].strip("(\"'\u201c\u2018").lower()
        if m.group()[0] == "." and (word in _SHORT or re.fullmatch(r"[a-z]([.][a-z])*", word)):
            continue                                        # an initial, or U.S., or Dr.
        ends.append(m.end())
    if not ends or re.search(r"""[.!?\u2026]["')\u201d\u2019]*$""", text):
        ends.append(len(text))                              # otherwise it was cut off in the middle of the last one
    best = ends[0]
    for e in ends[1:most]:
        if f and len(wrapped(text[:e], f, width)) > rows:
            break
        best = e
    return text[:best].strip()


def clause(text, f, width, rows):
    """A sentence too long for its place stops at the last comma that fits, if that keeps most of it. Otherwise it's left as it is."""
    if len(wrapped(text, f, width)) <= rows:
        return text
    for m in reversed(list(re.finditer(r"[,;:] ", text))):
        if m.start() < 40:
            break
        if len(wrapped(text[:m.start()] + ".", f, width)) <= rows:
            return text[:m.start()] + "."
    return text


def wrapped(text, f, width):
    """A paragraph's lines."""
    return wrap(_RULER, plain(text), f, width, 99)


_RULER = ImageDraw.Draw(Image.new("1", (1, 1)))
