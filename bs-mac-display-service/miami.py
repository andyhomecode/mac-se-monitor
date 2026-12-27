"""Miami in fat dots, for a game that fell through a time machine (scenes/gta.py): the sets, who's in them, the city from above, and the lettering.

It's all drawn at half the screen's size, as the adventure games of 1987 were, and doubled. A drawing is an "L" image, 0 to 255:
gray turns into dots at the very end, and black and white stay what they are, so a line is always a line."""
import functools
import math

import numpy as np
from PIL import Image, ImageDraw

import bigfoot
from screen import H, W, bayer

w, h = W // 2, H // 2                                       # what there is to draw on
FLOOR, STRIP = 149, 157                                     # where they stand, and where the score starts


# -- lettering ----------------------------------------------------------------------
# Five dots by seven, a byte for each column with its top dot last, as in the arcades. None of it is the Macintosh's.

_TYPE = """0000000000 00005F0000 0007000700 147F147F14 242A7F2A12 2313086462 3649562050 0000070000 001C224100 0041221C00 2A1C7F1C2A 08083E0808 0080603000 0808080808 0000606000 2010080402
3E5149453E 00427F4000 7249494946 2141494D33 1814127F10 2745454539 3C4A494931 4121110907 3649494936 464949291E 0000360000 0040340000 0008142241 1414141414 0041221408 0201590906
3E415D594E 7C1211127C 7F49494936 3E41414122 7F4141413E 7F49494941 7F09090901 3E41415173 7F0808087F 00417F4100 2040413F01 7F08142241 7F40404040 7F021C027F 7F0408107F 3E4141413E
7F09090906 3E4151215E 7F09192946 2649494932 03017F0103 3F4040403F 1F2040201F 3F4038403F 6314081463 0304780403 6159494D43 007F414100 0204081020 0041417F00 0402010204 4040404040
0000030700 2054547840 7F28444438 3844444428 384444287F 3854545418 00087E0902 18A4A49C78 7F08040478 00447D4000 2040403D00 7F10284400 00417F4000 7C04780478 7C08040478 3844444438
FC18242418 18242418FC 7C08040408 4854545424 04043F4424 3C4040207C 1C2040201C 3C4030403C 4428102844 4C9090907C 4464544C44""".split()
_SAME = str.maketrans("\u2019\u2018\u201c\u201d\u2013\u2014\u00f1", "''\"\"--n")


@functools.lru_cache(None)
def _letter(c):
    k = ord(c) - 32
    if c == " " or not 0 <= k < len(_TYPE):
        return np.zeros((9, 3), bool)
    cols = [b for b in bytes.fromhex(_TYPE[k])]
    while cols[0] == 0:
        cols.pop(0)
    while cols[-1] == 0:
        cols.pop()
    return np.array([[bool(b >> r & 1) if r < 8 else False for b in cols] for r in range(9)])


@functools.lru_cache(256)
def text(words, times=1, bold=False):
    """Words as dots, True where there's ink. times: how many of the screen's dots each one is, a number or (across, down)."""
    parts = []
    for c in words.translate(_SAME):
        parts += [_letter(c), np.zeros((9, 1), bool)]
    a = np.concatenate(parts[:-1] or [np.zeros((9, 1), bool)], 1)
    x, y = times if isinstance(times, tuple) else (times, times)
    a = a.repeat(y, 0).repeat(x, 1)
    if bold:
        a = np.pad(a, ((0, 0), (0, x // 2 or 1)))
        a = a | np.roll(a, x // 2 or 1, 1)
    return a


def rows(words, times, wide):
    """A paragraph's lines."""
    out = []
    for word in words.split():
        if out and text(out[-1] + " " + word, times).shape[1] <= wide:
            out[-1] += " " + word
        else:
            out.append(word)
    return out


def put(f, a, x, y, ink=True, align=0.):
    """Letters on a frame, cut off at its edges."""
    x, y = round(x - a.shape[1] * align), round(y)
    x0, x1, y0, y1 = max(x, 0), min(x + a.shape[1], f.shape[1]), max(y, 0), min(y + a.shape[0], f.shape[0])
    if x0 < x1 and y0 < y1:
        f[y0:y1, x0:x1][a[y0 - y:y1 - y, x0 - x:x1 - x]] = ink


def fatter(a, by=1):
    a = np.pad(a, by)
    for _ in range(by):
        p = np.pad(a, 1)
        a = p[1:-1, 1:-1] | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:] | p[:-2, :-2] | p[2:, 2:] | p[:-2, 2:] | p[2:, :-2]
    return a


def loud(f, a, x, y, align=.5, by=3):
    """White letters with black around them, to be read over anything."""
    put(f, fatter(a, by), x - by * (1 - 2 * align), y - by, False, align)
    put(f, a, x, y, True, align)


@functools.lru_cache(8)
def chrome(words, times):
    """The way everything was lettered on television then: leaning, with a horizon in it. (white, black)"""
    a = text(words, times, True)
    tall, wide = a.shape
    lean = tall // 4
    out = np.zeros((tall, wide + lean), bool)
    for y in range(tall):
        s = lean - y * lean // tall
        out[y, s:s + wide] = a[y]
    edge = fatter(out, 4)
    face = out.copy()
    for k in range(3):                                      # lines through it, lower and thicker
        y = round(tall * (.42 + k * .13))
        face[y:y + k + 1] = False
    return np.pad(face, 4), edge


@functools.lru_cache(None)
def six():
    """The number, as tall as the sun, and with the sunset in it. (white, black)"""
    im = Image.new("1", (230, 132), 0); d = ImageDraw.Draw(im)
    d.polygon([(4, 6), (52, 6), (76, 84), (100, 6), (146, 6), (94, 124), (56, 124)], 1)
    d.polygon([(160, 6), (206, 6), (206, 124), (160, 124)], 1)
    a = np.array(im)
    face = a & bayer(np.repeat(np.linspace(1.15, .3, 132)[:, None], 230, 1))
    inner = np.pad(a, 1)
    for _ in range(3):
        inner[1:-1, 1:-1] &= inner[:-2, 1:-1] & inner[2:, 1:-1] & inner[1:-1, :-2] & inner[1:-1, 2:]
    return np.pad(face | a & ~inner[1:-1, 1:-1], 5), fatter(a, 5)


# -- drawing --------------------------------------------------------------------------

class Ink:
    """A pen for an L image. Grays are 0 to 1."""

    def __init__(self, im):
        self.im, self.d = im, ImageDraw.Draw(im)
        self.d.fontmode = "1"

    @staticmethod
    def _g(v):
        return None if v is None else int(v * 255)

    def poly(self, pts, g=1., edge=0.):
        self.d.polygon([(round(x), round(y)) for x, y in pts], self._g(g), self._g(edge))

    def box(self, x0, y0, x1, y1, g=1., edge=0.):
        self.d.rectangle((round(min(x0, x1)), round(min(y0, y1)), round(max(x0, x1)), round(max(y0, y1))), self._g(g), self._g(edge))

    def oval(self, x0, y0, x1, y1, g=1., edge=0.):
        self.d.ellipse((round(min(x0, x1)), round(min(y0, y1)), round(max(x0, x1)), round(max(y0, y1))), self._g(g), self._g(edge))

    def disc(self, x, y, r, g=1., edge=0.):
        self.oval(x - r, y - r, x + r, y + r, g, edge)

    def line(self, pts, g=0., wide=1):
        self.d.line([(round(x), round(y)) for x, y in pts], self._g(g), max(round(wide), 1), joint="curve" if wide > 2 else None)

    def limb(self, pts, g, wide, edge=0.):
        """A thick line with an outline."""
        self.line(pts, edge, wide + 2)
        self.line(pts, g, wide)

    def say(self, words, x, y, g=1., times=1, align=.5):
        a = text(words, times)
        self.im.paste(self._g(g), (round(x - a.shape[1] * align), round(y)), Image.fromarray(a))


def sheet(g=0., wide=w, high=h):
    return Image.new("L", (wide, high), int(g * 255))


def dots(im, dx=0, dy=0):
    """The drawing as the screen shows it. dx, dy: how far it's scrolled, so that the grays go along with it."""
    g = np.asarray(im, np.float32) / 255
    a = bayer(np.pad(g, ((dy % 4, 0), (dx % 4, 0))))[dy % 4:, dx % 4:]
    return a.repeat(2, 0).repeat(2, 1)


def shade(im, x0, y0, x1, y1, top, bottom):
    """From one gray to another, downward."""
    for y in range(int(y0), int(y1)):
        im.paste(int(255 * (top + (bottom - top) * (y - y0) / max(y1 - y0 - 1, 1))), (int(x0), y, int(x1), y + 1))


# -- who's in it ------------------------------------------------------------------------

# From the shop: legs, sleeves and body, shoes, and whether it leaves their head as it is
COSTUMES = {"tux": (.3, .3, .1, True), "suit": (1., 1., .2, True), "king": (1., 1., 1., True), "astronaut": (1., 1., .7, False), "pirate": (.25, 1., .1, True), "knight": (.7, .7, .5, False),
            "ghost": (.5, 1., 1., False), "flamingo": (1., .8, .5, True), "gator": (.5, .5, .5, False), "bigfoot": (.35, .35, .35, False), "pineapple": (1., .7, 1., True), "disk": (.6, .6, 1., True), "police": (.4, .4, .1, True)}


def _glasses(p, B, s):
    p.poly([B(.5, 62.3), B(6, 62.3), B(5.5, 59.2), B(1.5, 59.2)], 0); p.line([B(-4, 61.8), B(3, 61.8)], 0, s * .7)
    if s > 1.4:
        p.line([B(2, 61.3), B(3.3, 61.3)], 1.)


def _costume(p, B, s, what, layer, way, sway=0.):
    """What a costume adds to somebody: behind them (back), over their body, on their head, or over all of it (front). The dark glasses stay on, whatever it is."""
    poly = lambda pts, g=1., edge=0.: p.poly([B(*q) for q in pts], g, edge)
    line = lambda pts, g=0., wide=1: p.line([B(*q) for q in pts], g, wide * s * .8)
    oval = lambda a, b, c, d, g=1., edge=0.: p.oval(*B(a, b), *B(c, d), g, edge)
    disc = lambda a, b, r, g=1., edge=0.: p.disc(*B(a, b), r * s, g, edge)
    if layer == "back":
        if what == "king":
            poly([(-3, 51), (-8, 50), (-17 - sway, 20), (-5, 22)], .6)
        elif what == "astronaut":
            poly([(-5, 54), (-15, 54), (-15, 31), (-5, 31)], .75)
        elif what == "gator":
            poly([(-3, 38), (-12, 28), (-19 - sway, 14), (-28 - sway, 7), (-15, 10), (-3, 26)], .5)
        elif what == "flamingo":
            poly([(-6, 48), (-19, 52), (-16, 45), (-23, 43), (-17, 39), (-21, 34), (-8, 32)])
    elif layer == "body":
        if what == "tux":
            poly([(1, 51), (6, 51), (7, 44), (5, 37)]); poly([(2, 51), (6, 52.5), (6, 48), (2, 49.5)], 0, 0)
        elif what == "suit":
            poly([(2, 51), (6, 50), (6, 39)], .1); line([(3, 45), (7, 38)])
        elif what == "king":
            poly([(1, 51), (6, 50), (6, 38)], .5); poly([(-7, 33), (7, 33), (7, 28), (-7, 28)], .3); disc(4, 30.5, 2.6)
            for a, b in ((-4, 46), (-5, 41), (-2, 38), (-3, 25), (-4, 20), (-3, 14)):          # rhinestones
                disc(a, b, .9, 0, None)
        elif what == "astronaut":
            poly([(0, 45), (7, 45), (7, 35), (0, 35)], .6); disc(3, 42, 1, 0); disc(5.5, 38, 1, 1.); line([(-7, 30), (7, 30)], .4, 2)
        elif what == "pirate":
            for b in (47, 42, 37):
                line([(-8, b), (7, b)], .1, 2)
            poly([(-8, 33), (7, 33), (7, 28), (-8, 28)], .3)
        elif what == "knight":
            line([(3, 51), (5, 40), (3, 30)]); line([(-8, 35), (7, 35)]); poly([(-8, 31), (7, 31), (9, 24), (-10, 24)], .85); line([(-1, 31), (-1, 24)])
        elif what == "police":
            disc(3.5, 45, 2); poly([(-7, 31), (7, 31), (7, 28), (-7, 28)], .1); line([(1, 51), (5, 48)], 1.)
        elif what == "gator":
            poly([(1, 51), (6, 51), (9, 42), (7, 28), (2, 28)])
            for b in (46, 41, 36, 31):
                line([(2, b), (8, b)])
        elif what == "flamingo":
            oval(-14, 54, 13, 26, .8); poly([(-11, 45), (4, 46), (6, 38), (-3, 31), (-14, 34), (-9, 37), (-15, 40)])
        elif what == "pineapple":
            oval(-13, 54, 13, 21, .7)
            for k in (-2, -1, 0, 1, 2):                     # it's all diamonds
                line([(k * 6 - 7 + abs(k), 49 - 3 * abs(k)), (k * 6 + 6 - abs(k), 26 + 2 * abs(k))]); line([(k * 6 + 7 - abs(k), 49 - 3 * abs(k)), (k * 6 - 6 + abs(k), 26 + 2 * abs(k))])
        elif what == "bigfoot":
            poly([(-6, 52), (6, 52), (10, 46), (8, 42), (11, 38), (8, 34), (10, 30), (7, 28), (8, 24), (4, 26), (0, 22), (-4, 26), (-8, 23), (-7, 29), (-11, 31), (-8, 36), (-11, 40), (-8, 45)], .35, 1.)
    elif layer == "head":
        if what == "king":                                  # there's a lot of hair, and a collar
            poly([(-7, 57), (-8, 65), (-4, 71), (5, 72), (10, 68), (8, 64), (1, 64.5), (0, 56), (-2, 54)], .1, .1); _glasses(p, B, s)
            poly([(-2, 51), (-9, 60), (-7, 50)])
        elif what == "astronaut":
            disc(0, 60, 10.5); oval(-3, 66.5, 9.5, 53.5, .1); line([(3, 64), (6, 63)], 1.); line([(-4, 70), (-6, 77)], 1.); disc(-6, 77, 1.5)
        elif what == "pirate":
            poly([(-13, 66), (-9, 73), (0, 77), (9, 73), (13, 66), (6, 68), (-6, 68)], .1, 1.); disc(0, 71.5, 2, 1.); line([(-3, 69), (3, 69)], 1.)
        elif what == "knight":
            poly([(-3, 70), (-8, 78), (-15 - sway, 76), (-13, 66), (-9, 70)], 1.)
            poly([(-6.5, 52), (-7, 64), (-3, 71), (4, 70), (8, 64), (9, 58), (5, 52)], .85); line([(1, 61), (8, 61)], 0, 3); line([(3, 57), (3, 53)]); line([(6, 57), (6, 53)])
        elif what == "police":
            poly([(-7, 64), (-8, 70), (0, 72), (7, 70), (6, 65)], .4); poly([(3, 65.5), (10, 64), (10, 63), (3, 63.5)], 0); disc(4, 68, 1.4)
        elif what == "flamingo":                            # the neck's a hat
            q = [(-2, 66), (-6, 73), (-4, 80), (3, 83), (8, 81)]
            line(q, 0, 7); line(q, .8, 5); disc(8, 80, 4.5, .8); poly([(11, 82), (17, 77), (15, 73), (11, 77)], .1, 1.); disc(8.5, 81.5, 1, 0)
        elif what == "gator":                               # looking out of its mouth
            disc(-1, 60, 8.5, .5); oval(-3, 66, 6.5, 53); poly([(5, 60), (7.5, 57.5), (5, 57)], 1., 1.); _glasses(p, B, s)
            poly([(-9, 64), (-7, 72), (-1, 73), (4, 70), (19, 69), (20, 65), (4, 64)], .5)
            for a in (6, 10, 14, 18):
                poly([(a - 1.6, 65), (a + 1.6, 65), (a, 61.5)])
            disc(-3, 73, 2.6); disc(-2.4, 73, 1, 0)
        elif what == "bigfoot":
            poly([(-8, 50), (-11, 54), (-8, 57), (-11, 61), (-8, 65), (-8, 70), (-3, 71), (0, 75), (3, 71), (7, 70), (7, 65), (9, 62), (7, 52), (3, 49), (-3, 48)], .35, 1.)
            oval(-1, 65.5, 7.5, 53.5); _glasses(p, B, s); line([(2.5, 56), (6, 56)])
        elif what == "pineapple":
            for a, b in ((-13, 74), (13, 74), (-8, 82), (8, 82), (0, 86)):
                poly([(-4, 66), (a, b), (4, 66)], .45, 1.)
    elif what == "ghost":                                   # over all of it
        hem = [(12, 9), (8, 12), (4, 8), (0, 12), (-4, 8), (-8, 12), (-13, 9)]
        poly([(0, 71), (6, 69), (9, 62), (10, 50), (12, 30), *[(a + sway * .6, b) for a, b in hem], (-12, 30), (-10, 50), (-9, 62), (-6, 69)])
        line([(-4, 44), (-6, 20)], .6); line([(3, 40), (4, 18)], .6)
        _glasses(p, B, s)
    elif what == "disk":                                    # it hangs from their shoulders
        poly([(-15, 53), (15, 53), (15, 22), (-15, 22)], 0, 1.); poly([(-10, 51), (10, 51), (10, 37), (-10, 37)]); disc(0, 30, 3.5); poly([(-2, 27), (2, 27), (2, 22), (-2, 22)], .7)
        big = text("6", 2 if s > 1.4 else 1, True)
        x, y = B(0, 44)
        p.im.paste(0, (round(x - big.shape[1] / 2), round(y - big.shape[0] / 2)), Image.fromarray(big))
    elif what == "pirate":                                  # it isn't a parrot
        flamingo(p, *B(-8, 50), -way, .34 * s)


def person(p, x, foot, way, step=None, who="jason", s=1., arm=None, other=None, feet=None, bob=0.):
    """Somebody from the side. way: 1 looks right. step: how far into a stride, or None, standing. arm: where the near hand is, from the shoulder. other: the far one.
    feet: where they are, the far one and the near one, if they're dancing. bob: how far down their knees have them. s: how big. who: "lucia", or "lucia:pirate", in a costume."""
    who, _, wear = who.partition(":")
    P = lambda a, b: (x + way * a * s, foot - b * s)
    lucia, stride = who == "lucia", 0 if step is None else math.sin(step)
    lift = 0 if step is None else abs(math.cos(step)) * 1.5
    lift -= bob
    skin, legs, shirt = 1., .5 if lucia else 1., .85 if lucia else .35
    if who == "barry":
        shirt = legs = 1.
    elif who == "disco":
        shirt, legs = 1., .25
    elif who == "perm":
        shirt, legs = .3, 1.
    elif who == "guard":
        shirt = legs = .4
    own, shoes = True, 1 if who != "guard" else .1
    if wear:
        legs, shirt, shoes, own = COSTUMES[wear]
    B = lambda a, b: P(a, b + lift)
    if wear:
        _costume(p, B, s, wear, "back", way, 2 * math.sin(step or 0))
    if lucia and own:                                       # her ponytail, behind everything
        sway = 2 * math.sin(step or 0)
        p.poly([B(-3, 62), B(-8, 62), B(-12 - sway, 52), B(-10 - sway, 43), B(-7 - sway, 50), B(-4, 55)], .1, 0)
    for k in (-1, 1):                                       # legs, the far one first
        knee, ankle = 7 * stride * k + (1.5 if step is None else 0) * k, 10 * stride * k + (3 if step is None else 0) * k
        bend = 3 if step is not None and stride * k < 0 else 0
        up = 3 * max(-math.cos(step) * k, 0) if step is not None else 0
        if feet:
            ankle, up = feet[k > 0]
            knee, bend = ankle * .5 + 2 + bob * .7, 0
        p.limb([B(0, 30), P(knee + 1.5, 16 + up - bob * .4), P(ankle - bend, 3 + up)], legs * (.7 if k < 0 else 1), 6.5 * s)
        p.poly([P(ankle - bend - 3, 4 + up), P(ankle - bend + 2, 4 + up), P(ankle - bend + 7, 1 + up), P(ankle - bend + 7, up), P(ankle - bend - 3, up)], shoes)
    far = [B(0, 48), B(-5 * stride - 1, 40), B(-8 * stride + 2, 32)] if other is None else [B(0, 48), B(other[0] * .5 + 2, 48 + other[1] * .5 - 3), B(other[0], 48 + other[1])]
    p.limb(far, shirt * .85 if wear else skin * .8, 3.5 * s)
    if wear:
        p.poly([B(-7, 51), B(5, 51), B(8, 42), B(7, 27), B(-7, 27), B(-8, 40)], shirt)
        _costume(p, B, s, wear, "body", way)
    elif who == "jason":                                      # a loose shirt, open over a white one
        p.poly([B(-7, 51), B(5, 51), B(7, 44), B(7, 28), B(-7, 27), B(-8, 40)], shirt)
        p.poly([B(3, 51), B(6, 48), B(7, 40), B(7, 29), B(3, 29)], 1.)
        for a, b in ((-4, 46), (-1, 40), (-5, 35), (0, 32), (0, 47)):                    # it has palms on it, or something
            p.box(*B(a - .5, b + .5), *B(a + .7, b - .7), 1., 1.)
    elif lucia:
        p.poly([B(-5, 51), B(4, 51), B(7, 44), B(5, 38), B(6, 29), B(-6, 29), B(-5, 38), B(-6, 45)], 1.)
        p.poly([B(-6, 32), B(6, 32), B(6, 28), B(-6, 28)], .2)
    else:
        p.poly([B(-7, 51), B(5, 51), B(8, 42), B(7, 27), B(-7, 27), B(-8, 40)], shirt)
        if who == "barry":
            p.poly([B(2, 51), B(6, 50), B(6, 39)], .1); p.line([B(3, 45), B(7, 38)], 0)
    p.limb([B(0, 53), B(0, 49)], skin, 3.5 * s)
    # the head
    if own:
        _head(p, B, s, who, skin)
    if wear:
        _costume(p, B, s, wear, "head", way, 2 * math.sin(step or 0))
    near = [B(-1, 48), B(5 * stride - 3, 39), B(9 * stride + 1, 31)] if arm is None else [B(-1, 48), B(arm[0] * .5 + 1, 48 + arm[1] * .5 - 4), B(arm[0], 48 + arm[1])]
    sleeve = (near[0][0] + near[1][0]) / 2, (near[0][1] + near[1][1]) / 2
    p.limb(near, skin, 3.5 * s)
    if wear or not lucia:
        whole = wear or who in ("barry", "guard")
        p.limb([near[0], near[1], near[2]] if whole else [near[0], sleeve], shirt, 4.5 * s)
        if whole:
            p.disc(*near[2], 2 * s, 1.)
    if wear:
        _costume(p, B, s, wear, "front", way, 2 * math.sin(step or 0))


def _head(p, B, s, who, skin):
    lucia = who == "lucia"
    if who in ("disco", "perm"):                            # hair took an hour
        p.disc(*B(-1.5, 62), (9.5 if who == "disco" else 8) * s, .15 if who == "disco" else .75, 0)
        if who == "perm":
            p.poly([B(-8, 62), B(-10, 50), B(-3, 51), B(-2, 60)], .75)
    p.oval(*B(-5.5, 66), *B(5.5, 53), skin)
    p.poly([B(5, 60), B(7.5, 57.5), B(5, 57)], skin, skin)
    p.line([B(5, 60.5), B(7.5, 57.5), B(5, 56.7)], 0)
    hair = .1 if who != "barry" else .3
    if lucia:
        p.poly([B(-6, 58), B(-6.5, 64), B(-3, 68), B(3, 68), B(6, 64), B(1, 64.5), B(-1, 60), B(-3, 56)], hair)
        p.disc(*B(-1.5, 56.2), 1.2 * s, 1., 0)
    elif who == "guard":
        p.poly([B(-7, 64), B(-6, 70), B(6, 71), B(6, 65)], .3); p.poly([B(3, 65.5), B(10, 64), B(10, 63), B(3, 63.5)], 0)
    elif who in ("disco", "perm"):
        p.poly([B(-6, 58), B(-6.5, 64), B(-3, 68), B(3, 68), B(6, 64), B(1, 64.5), B(-1, 60), B(-3, 56)], .15 if who == "disco" else .75, .15 if who == "disco" else .75)
    elif who == "barry":                                    # not much of it, combed over
        p.poly([B(-6, 58), B(-6.5, 64), B(-2, 67.5), B(3, 67), B(-2, 64.5), B(-3, 58)], hair)
    else:
        p.poly([B(-6, 57), B(-6.5, 64), B(-3, 68.5), B(4, 68.5), B(6.5, 64.5), B(1, 64), B(-1, 61), B(-3, 56)], hair)
        p.poly([B(-2, 57), B(1, 55.5), B(5, 55.8), B(4, 53), B(0, 52.5), B(-3, 54.5)], .4, .4)                # he hasn't shaved
    if who == "guard":
        p.line([B(1.5, 60.5), B(4.5, 60.5)], 0)
    else:                                                   # dark glasses, even at night
        _glasses(p, B, s)
    if s > 1.4:
        p.line([B(2.2, 55.6), B(4.8, 56.1)], 0, s * .5)


MOVES = 6


def dancer(p, x, foot, way, t, who, move, s=1.):
    """Somebody dancing, two beats a second. move: which one, of MOVES."""
    a = t * 2 * math.pi
    up, sway = math.sin(a), math.sin(a / 2)
    down = 2.5 * abs(math.sin(a))
    look = dict(bob=down, feet=((-7, 0), (6, 0)))
    if move == 0:                                           # to the ceiling, and to the floor, the way they do it in Brooklyn
        high = up > 0
        look.update(arm=(13, 17) if high else (-4, -15), other=(-9, -8), feet=((-8, 0), (8, 0)), bob=3 if high else 1)
    elif move == 1:                                         # both arms up, waving
        look.update(arm=(4 + 6 * up, 18), other=(-3 + 6 * up, 18))
    elif move == 2:                                         # the twist
        look.update(arm=(9 * up + 4, -9), other=(-9 * up + 4, -9), feet=((-5 + 3 * up, 0), (5 + 3 * up, 0)), bob=5 + 3 * sway)
    elif move == 3:                                         # a turn, and another
        way = way if math.sin(a) > 0 else -way
        look.update(arm=(8, 12), other=(-8, 12), feet=((-3, 0), (3, 2)), bob=0)
    elif move == 4:                                         # kicks
        look.update(arm=(9, 2 + 5 * up), other=(-8, 2 - 5 * up), feet=((-4, 0), (11, 9)) if up > 0 else ((-9, 8), (3, 0)), bob=1)
    else:                                                   # they glide backward
        x -= way * 16 * ((t / 2) % 1 - .5) * (1 if int(t / 2) % 2 == 0 else -1)
        look.update(arm=(7, -14), other=(-6, -13), feet=((-6 * up, 0), (6 * up, 2 * max(up, 0))), bob=1)
    person(p, x + 1.5 * sway, foot, way, None, who, s, **look)


def tall_guy(p, x, foot, t, dancing=False, way=1):
    """The one from New Paltz (bigfoot.py). It's his night off."""
    n = bigfoot.STAND
    if dancing:
        n = (0, 1, 2, 1)[int(t * 4) % 4]
        way = 1 if int(t) % 2 else -1
        foot -= 4 * abs(math.sin(t * 2 * math.pi))
    ink, mask = bigfoot.picture(n)
    if way < 0:
        ink, mask = ink[:, ::-1], mask[:, ::-1]
    p.im.paste(Image.fromarray(np.where(ink, 255, 0).astype(np.uint8)), (round(x) - mask.shape[1] // 2, round(foot) - mask.shape[0] + 1), Image.fromarray(mask))


def loot(p, x, y, what):
    """What they've got, much larger than life. (x, y): its middle. what: five, candy or bag."""
    if what == "five":
        p.box(x - 37, y - 16, x + 37, y + 16, 1.); p.box(x - 34, y - 13, x + 34, y + 13, None, 0); p.box(x - 32, y - 11, x + 32, y + 11, .8, .8)
        p.oval(x - 11, y - 11, x + 11, y + 11, 1.); flamingo(p, x - 1, y + 10, 1, .48)
        for a in (-22, 22):
            p.box(x + a - 7, y - 9, x + a + 7, y + 9, 1., 1.); p.say("5", x + a, y - 6, 0, 2)
    elif what == "candy":
        for side in (-1, 1):                                # the twists of its wrapper
            p.poly([(x + side * 34, y - 5), (x + side * 44, y - 13), (x + side * 42, y), (x + side * 44, y + 13), (x + side * 34, y + 5)], .8)
        p.box(x - 35, y - 12, x + 35, y + 12, .15); p.line([(x - 33, y - 9), (x + 33, y - 9)], 1.); p.line([(x - 33, y + 9), (x + 33, y + 9)], 1.)
        p.say("GATOR BAR", x, y - 3, 1.)
    else:
        p.poly([(x - 7, y - 14), (x - 12, y - 25), (x - 4, y - 21), (x, y - 26), (x + 5, y - 21), (x + 12, y - 25), (x + 7, y - 14)], 1.)
        p.poly([(x - 7, y - 15), (x + 7, y - 15), (x + 17, y - 5), (x + 23, y + 7), (x + 20, y + 18), (x + 9, y + 21), (x - 9, y + 21), (x - 20, y + 18), (x - 23, y + 7), (x - 17, y - 5)], 1.)
        p.line([(x - 9, y - 14), (x + 9, y - 14)], 0, 3); p.line([(x + 14, y - 3), (x + 18, y + 7), (x + 16, y + 14)], .4, 2)
        p.say("$", x + 1, y - 7, 0, 3)


SWEARING = "!!*#!?!@!$!%"


def brawl(p, x, y, t, tall=False):
    """Dust, in the same blobs as at the Pay 'n Spray, with somebody's fist or shoe coming out of it, and a lot of punctuation."""
    n = int(t * 10)                                         # it moves in jerks
    for k in range(4):                                      # what's coming out
        a = k * 1.57 + n * .37
        r = 42 + 7 * (-1) ** (n // 2 + k)
        q, u = x + r * math.cos(a), y + r * .66 * math.sin(a)
        p.limb([(x, y), (q, u)], .5 if k % 2 else 1., 8)
        if k % 2:
            p.box(q - 5, u - 4, q + 8, u + 4)
        else:
            p.box(q - 5, u - 5, q + 5, u + 5)
    if tall:                                                # he only wanted a quiet drink
        ink, mask = bigfoot.picture(bigfoot.STAND)
        q, u = x - 28 + 5 * (-1) ** n, y - 64 + 4 * (-1) ** (n // 2)
        p.im.paste(Image.fromarray(np.where(ink, 255, 0).astype(np.uint8)), (round(q), round(u)), Image.fromarray(mask))
    puffs = [(x + 30 * math.cos(k * 2.4 + n * .13) * (.35 + k % 3 * .32), y + 19 * math.sin(k * 2.4 + n * .13) * (.35 + k % 3 * .32), 12 + 5 * math.sin(k * 2.3 + n * .9), (.6, 1., .3, .8)[k % 4]) for k in range(15)]
    for a, b, r, _ in puffs:
        p.disc(a, b, r + 2, 0, None)
    for a, b, r, gray in puffs:
        p.disc(a, b, r, gray, None)
    for k in range(6):                                      # what they're saying, flying out
        q = t * 1.1 + k / 6
        turn, q = int(q), q % 1
        a = -math.pi / 2 + (((k * 2 + turn) % 5 - 2) or (3 if tall else 0)) * .62        # not over his face
        r = 14 + 56 * q
        said = text(SWEARING[(k * 5 + turn * 7) % len(SWEARING)], 2 if q < .2 else 3)
        at = round(x + r * 1.2 * math.cos(a) - said.shape[1] / 2), round(y - 4 + r * math.sin(a) - said.shape[0] / 2)
        p.im.paste(0, (at[0] - 2, at[1] - 2), Image.fromarray(fatter(said, 2)))
        p.im.paste(255, at, Image.fromarray(said))


def booked(t, me, you, flamingos=0):
    """Where it always ends. (t: since they got there)"""
    im = sheet(.72); p = Ink(im)
    for k, y in enumerate(range(146, 40, -13)):
        p.line([(0, y), (w, y)], 0, 2 if k % 2 == 0 else 1)
        if k % 2 == 0:
            p.say(f"{2 + k // 2}'", 10, y - 9, 0); p.say(f"{2 + k // 2}'", w - 10, y - 9, 0)
    im.paste(int(.25 * 255), (0, 150, w, h))
    turned = t > 1.7                                        # and now the other side
    for x, who, name in ((78, me, me.partition(":")[0].upper()), (178, you, you.partition(":")[0].upper())):
        way = (1 if x < 128 else -1) * (-1 if turned else 1)
        person(p, x, 176, way, None, who, 1.55, (9, -17), (7, -17))
        p.box(x - 32, 112, x + 32, 138, 1., 0); p.box(x - 30, 114, x + 30, 136, None, 0)
        p.say("MIAMI P.D.", x, 116, 0); p.say(name, x, 126, 0)
    for k in range(flamingos):                              # they booked it, too
        flamingo(p, 128 if k == 0 else 236, 168, 1 if turned else -1, 1.5)
    for flash in (.25, 1.6):
        if flash < t < flash + .14:
            im.paste(255, (0, 0, w, h))
    return im


def gator(p, x, foot, way, t, s=1.):
    """He's in everything, as they are there."""
    P = lambda a, b: (x + way * a * s, foot - b * s)
    jaw = 5 * max(math.sin(t * 2.2), 0) ** 3
    tail = 3 * math.sin(t * 2)
    for a in (-13, 11):
        p.limb([P(a, 7), P(a + 3, 1), P(a + 7, 1)], .45, 4 * s)
    p.poly([P(16, 8), P(41, 5 - jaw * .4), P(41, 3 - jaw * .4), P(16, 3)], .7)
    p.poly([P(-52, 4 + tail), P(-36, 9), P(-18, 14), P(8, 14), P(18, 13), P(22, 15), P(26, 13), P(43, 9 + jaw), P(43, 6 + jaw), P(22, 7), P(14, 3), P(-18, 3), P(-36, 4)], .45)
    for k in range(11):
        a = -38 + k * 5
        b = 9 + min((a + 38) * .3, 5)
        p.poly([P(a, b), P(a + 2.5, b + 4), P(a + 5, b)], .45)
    for k in range(6):                                      # teeth
        p.poly([P(24 + k * 3, 7.5 + jaw * (k + 2) / 8), P(25.5 + k * 3, 4.5 + jaw * (k + 2) / 8), P(27 + k * 3, 7.5 + jaw * (k + 2) / 8)], 1., 1.)
    p.disc(*P(22, 14), 2.4 * s, 1.); p.disc(*P(22.5, 14), .8 * s, 0)


def flamingo(p, x, foot, way=1, s=1., t=0., real=False):
    P = lambda a, b: (x + way * a * s, foot - b * s)
    p.line([P(0, 0), P(0, 17)], 0, 3 * s); p.line([P(0, 0), P(0, 17)], 1., s)
    p.line([P(2, 17), P(7, 10), P(2, 9)] if real else [P(4, 0), P(3, 17)], 0, 3 * s); p.line([P(2, 17), P(7, 10), P(2, 9)] if real else [P(4, 0), P(3, 17)], 1., s)
    bob = math.sin(t * 2) * 1.2
    neck = [P(8, 21), P(13, 27), P(8, 33 + bob), P(11, 39 + bob), P(15, 38 + bob)]
    p.line(neck, 0, 5 * s); p.line(neck, .8, 3 * s)
    p.poly([P(-12, 23), P(-6, 27), P(5, 27), P(11, 22), P(6, 16), P(-3, 16)], .8)
    p.line([P(-7, 22), P(1, 19), P(6, 21)], 0)
    p.disc(*P(14, 38 + bob), 3 * s, .8); p.poly([P(16, 39 + bob), P(21, 34 + bob), P(16, 36 + bob)], 0)
    p.disc(*P(14.5, 38.5 + bob), .7 * s, 0)


def palm(p, x, foot, tall, lean=6, g=0., t=0., s=1.):
    """g: how dark. Against the sky they're black."""
    top = x + lean, foot - tall
    pts = [(x + lean * (k / 6) ** 2, foot - tall * k / 6) for k in range(7)]
    p.line(pts, 1. if g else 0, 5 * s); p.line(pts, g, 3 * s)
    if g:
        for a, b in pts[1:-1]:
            p.line([(a - 2, b), (a + 2, b + 1)], 0)
    for k, a in enumerate((-2.95, -2.45, -1.9, -1.2, -.65, -.15, .35, 2.8)):
        long = (23 if k % 2 else 27) * s
        a += .04 * math.sin(t * 1.3 + k)
        out = []
        for j in range(7):
            q = j / 6
            out.append((top[0] + math.cos(a) * long * q, top[1] + math.sin(a) * long * q * .8 + 15 * s * q * q))
        under = [(px, py + 5.5 * s * math.sin(math.pi * min(j / 5, 1))) for j, (px, py) in enumerate(out)]
        p.poly(out + under[::-1], g, 0)
        for j in range(1, 6):                               # the leaves hang
            p.line([out[j], (out[j][0] + 1, under[j][1] + 3 * s)], 0 if not g else 0)
    for a, b in ((-2, 2), (2, 3)):
        p.disc(top[0] + a * s, top[1] + b * s, 2 * s, g or 0, 0)


def roadster(p, x, foot, way=1, s=1., t=0.):
    """A white convertible, the kind everybody had on television."""
    P = lambda a, b: (x + way * a * s, foot - b * s)
    p.poly([P(-6, 20), P(4, 20), P(14, 31), P(11, 31)], .3)            # the windshield
    p.poly([P(-30, 20), P(-32, 27), P(-24, 27), P(-21, 20)], .3); p.poly([P(-14, 19), P(-16, 26), P(-8, 26), P(-5, 19)], .3)      # its seats
    p.poly([P(-50, 9), P(-50, 20), P(-46, 22), P(8, 21), P(30, 18), P(52, 13), P(53, 7), P(50, 5), P(-48, 5)], 1.)
    p.line([P(-50, 12), P(52, 11)], 0)
    for k in range(5):                                      # the slats down its side
        p.line([P(-20, 19 - k * 1.6 - 1), P(20, 18 - k * 1.6 - 1)], 0) if k % 2 else None
    p.line([P(-4, 20), P(-6, 7)], 0); p.line([P(-24, 20), P(-23, 7)], 0)
    p.box(*P(44, 16), *P(50, 14), .3)
    for a in (-34, 34):
        p.disc(*P(a, 7), 8 * s, .1, 0); p.disc(*P(a, 7), 4 * s, 1.)
        for k in range(3):
            q = t + k * math.pi / 3
            p.line([P(a - 4 * math.cos(q), 7 - 4 * math.sin(q)), P(a + 4 * math.cos(q), 7 + 4 * math.sin(q))], 0)


# -- the sets ---------------------------------------------------------------------------
# Each: what never moves, drawn once, and what does, over it.

def _stars(p, n, down, seed=3):
    rng = np.random.default_rng(seed)
    for x, y in zip(rng.integers(0, w, n), rng.integers(0, down, n)):
        p.d.point((int(x), int(y)), 255)


def _sunset(p, sea, sun=(128, 60), r=36):
    shade(p.im, 0, 0, w, sea, .06, .62)
    p.disc(*sun, r, 1., 1.)
    for k in range(6):
        y = sun[1] + r * (-.05 + k * .19)
        p.box(sun[0] - r, y, sun[0] + r, y + 1 + k * .7, .4, .4)


def _beach():
    im = sheet(); p = Ink(im)
    _sunset(p, 92, (92, 62), 34)
    p.box(0, 92, w, 118, .25, .25)
    im.paste(int(.82 * 255), (0, 118, w, h))
    p.line([(0, 118), (60, 120), (140, 117), (w, 120)], 1., 3)
    rng = np.random.default_rng(5)
    for x, y in zip(rng.integers(0, w, 70), rng.integers(124, 157, 70)):
        p.d.point((int(x), int(y)), 0)
    p.poly([(186, 118), (192, 82), (196, 82), (192, 118)], 1.); p.poly([(232, 118), (226, 82), (222, 82), (226, 118)], 1.)       # where the lifeguard isn't
    p.line([(192, 116), (224, 86)], 0); p.line([(192, 86), (226, 116)], 0)
    p.box(184, 78, 234, 83, 1.); p.box(190, 56, 228, 78, .75)
    for x in range(194, 228, 6):
        p.line([(x, 57), (x, 78)], 0)
    p.box(203, 61, 216, 72, 0, 1.); p.poly([(182, 57), (190, 45), (228, 45), (236, 57)], .4); p.box(190, 34, 192, 46, 1.); p.poly([(192, 34), (206, 37), (192, 41)], 1.)
    palm(p, 14, 135, 88, 13, .55)
    return im


def _beach_moves(p, t, gone=0):
    for k in range(9):                                      # the sun on the water
        y = 94 + k * 2.6
        x, long = 92 + 9 * math.sin(t * 1.4 + k * 2.1), 24 - k * 1.7 + 4 * math.sin(t * 2 + k)
        p.line([(x - long, y), (x + long, y)], 1.)
    p.poly([(122, 141), (128, 128), (158, 134), (166, 141)], .5)                          # he's on a towel, or a chair
    gator(p, 146, 140, -1, t, .75)
    if gone < 2:
        flamingo(p, 46, 140, 1, .85)
    if gone < 1:
        flamingo(p, 66, 137, -1, .7)
    s = t * 9 % 330 - 30                                    # somebody's ad
    p.poly([(s + 40, 18), (s + 52, 14), (s + 60, 17), (s + 52, 20)], 1.); p.line([(s + 49, 11), (s + 52, 17)], 1.); p.line([(s + 27, 17), (s + 40, 17)], 1.)
    p.box(s - 34, 11, s + 27, 24, 1.); p.say("DISK 6 LATE", s - 3, 14, 0)


def _hotel():
    im = sheet(); p = Ink(im)
    _stars(p, 40, 60)
    p.box(0, 128, w, 140, .75, 0); p.box(0, 140, w, h, .12, 0)
    for x in range(0, w, 32):
        p.line([(x, 128), (x - 8, 140)], 0)
    # the one next door
    p.box(-4, 52, 40, 128, .35)
    for y in range(60, 124, 16):
        for x in (6, 23):
            p.box(x, y, x + 10, y + 9, 1. if (x + y) % 3 else 0, 0)
    # the hotel, all curves and eyebrows
    p.box(54, 38, 170, 128, .85); p.box(98, 12, 126, 128, 1.)
    for x in (104, 108, 112, 116, 120):
        p.line([(x, 14), (x, 36)], 0)
    for y in (48, 72, 96):
        p.box(50, y - 4, 98, y - 2, 1.); p.box(126, y - 4, 174, y - 2, 1.)
        for x in (60, 79, 132, 151):
            p.box(x, y, x + 13, y + 12, .12, 0); p.line([(x + 6, y), (x + 6, y + 12)], .85)
        if y < 90:
            p.disc(112, y + 5, 6, .12)
    p.poly([(84, 104), (140, 104), (146, 109), (78, 109)], 1.); p.box(100, 110, 124, 128, .12); p.line([(112, 110), (112, 128)], 1.); p.box(92, 110, 95, 128, 1.); p.box(129, 110, 132, 128, 1.)
    p.box(176, 20, 198, 118, 0, 1.)                         # its sign
    palm(p, 214, 130, 84, 12, .55)
    p.box(245, 112, 247, 130, .6); p.box(241, 101, 251, 113, 1.); p.box(243, 103, 249, 107, 0)                 # a parking meter
    return im


def _hotel_moves(p, t):
    for k, c in enumerate("FLAMINGO"):
        on = not (k == 4 and math.sin(t * 7) + math.sin(t * 17.3) > .7)
        p.say(c, 188, 24 + k * 11.5, 1. if on else .3)
    p.line([(54, 41), (170, 41)], 1. if int(t * 2) % 6 else .4, 2)


def car_out_front(p, t):
    roadster(p, 196, 153, 1, .95)


def _bar(p):
    p.poly([(2, 100), (108, 100), (113, 105), (-4, 105)], 1.); p.box(2, 105, 107, 140, .4)
    for x in range(6, 100, 17):
        p.box(x, 110, x + 11, 134, .6)
    for x in (24, 88):                                      # stools
        p.box(x - 1, 122, x + 1, 143, 1.); p.oval(x - 8, 117, x + 8, 122, .3, 1.); p.line([(x - 7, 144), (x + 7, 144)], 1., 2)


BALL = 164, 25


def _lounge():
    im = sheet(.1); p = Ink(im)
    for x in range(0, w, 16):                               # the wallpaper
        p.line([(x, 0), (x, 118)], .22, 5)
    im.paste(int(.3 * 255), (0, 124, w, h))
    p.box(8, 34, 100, 82, 0, 1.)                            # what's behind the bar
    rng = np.random.default_rng(8)
    for y in (57, 80):
        p.line([(10, y), (98, y)], 1.)
        x = 14
        while x < 92:
            tall = int(rng.integers(9, 16)); g = float(rng.choice([1., .7, .4]))
            p.box(x, y - tall, x + 5, y - 1, g); p.box(x + 2, y - tall - 4, x + 3, y - tall, g, g)
            x += int(rng.integers(8, 12))
    p.poly([(219, 146), (219, 92), (225, 80), (237, 74), (249, 80), (254, 92), (254, 146)], .3, 1.)            # the jukebox
    p.box(224, 92, 250, 108, 1.); p.box(224, 118, 250, 140, .6)
    for y in range(120, 140, 4):
        p.line([(225, y), (249, y)], 0)
    return im


def _lounge_moves(p, t, ours=False, brawl=False):
    beat = int(t * 2)
    bx, by = BALL
    for k in range(3):                                      # the lights go round
        a = 1.57 + .75 * math.sin(t * (.7 + k * .23) + k * 2.1)
        x, y = bx + math.cos(a) * 130, by + math.sin(a) * 118
        p.poly([(bx, by), (x - 17, y), (x + 17, y)], .38, .38)
    for x in (120, 208):                                    # it's loud
        r = 2 * (1 - t * 2 % 1)
        p.box(x - 9, 20, x + 9, 58, 0, 1.); p.disc(x, 29, 4 + r * .5, .4, 1.); p.disc(x, 45, 7 + r, .4, 1.); p.disc(x, 45, 2, 1.)
    tops = (122, 130, 141, 157)                             # the floor lights up
    for r in range(3):
        for c in range(6):
            at = lambda n, y: 162 + (n - 3) * (14 + (y - 122) * .13)
            on = ((c + beat) * 5 + (r + beat // 2) * 3) % 4
            p.poly([(at(c, tops[r]), tops[r]), (at(c + 1, tops[r]), tops[r]), (at(c + 1, tops[r + 1]), tops[r + 1]), (at(c, tops[r + 1]), tops[r + 1])], (1., .12, .55, .12)[on], .8)
    p.line([(bx, 0), (bx, by - 10)], 1.); p.disc(bx, by, 12, 1., 0)                                 # the ball
    for k in range(-2, 3):
        p.line([(bx - 11, by + k * 4), (bx + 11, by + k * 4)], 0)
        a = bx + 11 * math.sin((t * .9 + k * .63) % 3.14 - 1.57)
        p.line([(a, by - 9), (a, by + 9)], 0)
    for k in range(18):                                     # and what it does to the walls
        x, y = (k * 47 + t * 22 * (1 + k % 3 * .3)) % (w + 20) - 10, 6 + (k * 37) % 110
        p.box(x, y, x + 2, y + 1, 1., 1.)
    p.say("THE LAST DISCO", 55, 14, 1. if math.sin(t * 5) + math.sin(t * 13) < 1.5 else .35)
    p.line([(8, 24), (101, 24)], 1. if beat % 4 else .4)
    person(p, 50, 139, 1 if int(t / 3) % 2 else -1, None, "guard", .95, (9, -14 + 3 * math.sin(t * 5)))                    # who tends the bar
    _bar(p)
    p.poly([(63, 90), (73, 90), (68, 97)], 1.); p.line([(68, 96), (68, 100)], 1.); p.line([(70, 92), (74, 84)], 1.)
    if not brawl:                                           # he's in it
        person(p, 96, 147, -1, None, "barry", 1., (10, -6 + 4 * max(math.sin(t * 1.3), 0)))
    for k in range(5):                                      # the jukebox is playing
        y = 3 + 9 * abs(math.sin(t * 6.28 + k * 1.7))
        p.box(226 + k * 5, 106 - y, 229 + k * 5, 106, 0)
    for n, (x, who) in enumerate(((126 - 5 * ours, "perm"), (162, "disco"), (196 + 8 * ours, "lucia"))):              # everybody's here
        if ours and n == 1:                                 # they've been given the floor
            continue
        dancer(p, x, 137 + n % 2 * 2, 1 if n != 1 else -1, t + n * .5, who, (n * 2 + int(t / 4)) % MOVES, .92)


def _mart():
    im = sheet(.75); p = Ink(im)
    im.paste(int(.92 * 255), (0, 120, w, h))
    for x in range(-200, w + 200, 24):
        p.line([(128 + (x - 128) * .8, 120), (128 + (x - 128) * 1.35, h)], 0)
    for y in (126, 135, 147):
        p.line([(0, y), (w, y)], 0)
    for x in (34, 128, 214):                                # the lights buzz
        p.poly([(x - 26, 0), (x + 26, 0), (x + 20, 6), (x - 20, 6)], 1.)
    p.box(8, 28, 74, 122, 0, 1.)                            # the cooler
    rng = np.random.default_rng(4)
    for k in range(2):
        for y in range(34, 116, 20):
            p.line([(11 + k * 33, y + 16), (37 + k * 33, y + 16)], 1.)
            for x in range(12 + k * 33, 35 + k * 33, 5):
                p.box(x, y + 16 - int(rng.integers(8, 13)), x + 3, y + 15, float(rng.choice([1., .6, .35])), None)
    p.line([(41, 28), (41, 122)], 1., 2)
    p.box(88, 52, 166, 122, .5)                             # the shelves
    for y in range(58, 120, 16):
        p.box(88, y + 11, 166, y + 13, 1.)
        x = 91
        while x < 160:
            wide = int(rng.integers(5, 11)); p.box(x, y + 11 - int(rng.integers(6, 10)), x + wide, y + 11, float(rng.choice([1., .85, .25, .1]))); x += wide + 1
    p.box(90, 16, 166, 42, 0); p.say("GATOR MART", 128, 20, 1.); p.say("OPEN 25 HRS", 128, 31, 1.)
    return im


def _mart_moves(p, t):
    person(p, 226, 139, -1, None, "clerk", .95)
    p.poly([(186, 104), (w, 104), (w, 110), (182, 110)], 1.); p.box(188, 110, w, 146, 0)
    p.say("HOT DOGS", 222, 116, 1.); p.say("2 FOR $1", 222, 128, 1.)
    p.box(188, 90, 212, 104, .3); p.box(191, 84, 209, 91, 1.)                              # they go round and round
    for k in range(3):
        x = 192 + (k * 7 + t * 3) % 19
        p.line([(x, 93), (x, 101)], 1., 2)
    p.box(238, 88, 254, 104, 1.); p.box(240, 91, 252, 95, 0)
    gator(p, 116, 147, -1, t, .95)


def _shop():
    im = sheet(.8); p = Ink(im)
    for x in range(6, w, 22):                               # the wallpaper
        for y in range(10 + x % 4 * 4, 120, 24):
            p.box(x, y, x + 1, y + 1, .3, .3)
    im.paste(int(.45 * 255), (0, 122, w, h))
    for x in range(-200, w + 200, 40):
        p.line([(128 + (x - 128) * .8, 122), (128 + (x - 128) * 1.35, h)], .7)
    p.box(52, 4, 204, 24, 0, 1.); p.say("RENT-A-DISGUISE", 128, 6); p.say("NOBODY WILL KNOW", 128, 15)
    p.box(8, 34, 50, 124, .2)                               # the fitting room
    p.box(94, 56, 158, 59, 1.)                              # a rack
    p.box(96, 59, 98, 124, 1.); p.box(154, 59, 156, 124, 1.)
    rng, x = np.random.default_rng(5), 101
    while x < 148:
        g, long = float(rng.choice([1., .35, .6, .15])), int(rng.integers(34, 48))
        p.line([(x + 3, 58), (x + 3, 63)], 0); p.poly([(x + 3, 62), (x + 8, 67), (x + 7, 62 + long), (x - 1, 62 + long), (x - 2, 67)], g)
        x += 8
    p.box(60, 40, 84, 116, .3); p.box(63, 43, 81, 113, 1.); p.line([(66, 60), (74, 48)], .4); p.line([(68, 72), (78, 56)], .4)                 # the mirror
    p.box(186, 104, w, 110, 1.); p.box(190, 110, w, 146, .3)
    for k, y in enumerate((44, 66)):                        # hats, and a head or two
        p.box(196, y + 16, 250, y + 18, 1.)
        for x in (204, 222, 240):
            if k:
                p.disc(x, y + 9, 5, 1.); p.poly([(x + 1, y + 7), (x + 6, y + 7), (x + 5, y + 10), (x + 2, y + 10)], 0)
            else:
                p.oval(x - 8, y + 11, x + 8, y + 15, .2); p.box(x - 4, y + 3, x + 4, y + 12, .2)
    return im


def _shop_moves(p, t):
    for x in range(56, 202, 8):                             # the bulbs go round its sign
        for y in (2, 26):
            p.disc(x, y, 1.6, 1. if (x // 8 + int(t * 4)) % 3 else .2)
    for k in range(6):                                      # somebody's in there, and it's not going well
        x = 9 + k * 7 + 1.5 * math.sin(t * 7 + k) * (t % 5 < 2)
        p.poly([(x, 37), (x + 6, 37), (x + 7, 114), (x - 1, 114)], (.95, .65)[k % 2])
    if t % 5 < 2:
        p.limb([(28, 122), (28 + 4 * math.sin(t * 14), 116)], 1., 3)
    p.line([(8, 36), (50, 36)], 1., 2)
    person(p, 236, 139, -1, None, "perm", .95, (12, -10 + 2 * math.sin(t * 2)))
    p.box(186, 104, w, 110, 1.); p.box(190, 110, w, 146, 0); p.say("ALL SALES", 224, 116); p.say("DISGUISED", 224, 128)
    who = tuple(COSTUMES)[int(t / 6) % len(COSTUMES)]       # the one in the window changes when nobody's looking
    p.box(158, 142, 186, 146, 1.); person(p, 172, 141, -1, None, "jason:" + who, .95, (9, 3), (-8, -8))


def fitting(who, t, since):
    """Trying it on. who: "jason:pirate". since: how long ago it changed, because there's a curtain."""
    im = sheet(.55); p = Ink(im)
    im.paste(int(.3 * 255), (0, 146, w, h))
    p.box(10, 4, 118, 152, .8); p.box(15, 9, 113, 152, .92)
    for y in range(12, 150, 15):
        for x in (12, 115):
            p.disc(x, y, 2.4, 1. if (y // 15 + int(t * 3)) % 4 else .5)
    p.oval(24, 145, 104, 155, 1.)
    way = 1 if int(t / 2.4) % 2 == 0 else -1                # both sides of it
    person(p, 64, 151, way, None, who, 1.55, (10, 4 + 3 * math.sin(t * 2.6)), (-9, -9))
    shut = max(1 - since / .45, 0)
    if shut:
        for side in (0, 1):
            for k in range(5):
                wide = 50 * shut / 5
                x = 15 + k * wide if side == 0 else 113 - (k + 1) * wide
                p.box(x, 9, x + wide, 146, (.35, .6)[k % 2])
    return im


def _bank():
    im = sheet(.55); p = Ink(im)
    im.paste(int(.8 * 255), (0, 122, w, h))
    for x in range(-100, w + 100, 34):
        p.line([(128 + (x - 128) * .8, 122), (128 + (x - 128) * 1.3, h)], 0)
    p.line([(0, 134), (w, 134)], 0)
    p.poly([(20, 18), (236, 18), (236, 26), (20, 26)], 1.); p.box(20, 4, 236, 18, 0, 1.); p.say("SUNSHINE SAVINGS & LOAN", 128, 7, 1.)
    for x in (22, 86, 164, 224):
        p.box(x - 2, 26, x + 12, 31, 1.); p.box(x, 31, x + 10, 118, 1.); p.box(x - 3, 118, x + 13, 123, 1.)
        for k in (3, 5, 7):
            p.line([(x + k, 33), (x + k, 116)], 0)
    p.disc(130, 74, 30, .3); p.disc(130, 74, 25, 0)          # the vault. There's nothing in it
    p.line([(112, 92), (148, 92)], 1.); p.line([(118, 60), (142, 60)], .5)
    p.oval(151, 44, 163, 104, .8); p.disc(157, 74, 4, 1.)
    for a in range(0, 360, 60):
        p.line([(157, 74), (157 + 4 * math.cos(math.radians(a)), 74 + 14 * math.sin(math.radians(a)))], 0)
    p.box(38, 60, 78, 122, .15); p.box(42, 64, 74, 80, 1.); p.box(46, 86, 70, 90, 1.); p.say("24 HR", 58, 68, 0)                    # the money machine
    for k in range(9):
        p.box(48 + k % 3 * 7, 95 + k // 3 * 7, 52 + k % 3 * 7, 99 + k // 3 * 7, 1.)
    return im


def _bank_moves(p, t):
    p.box(186, 128, 218, 131, 1.); p.box(188, 131, 190, 147, 1.); p.box(214, 131, 216, 147, 1.); p.box(216, 100, 219, 131, 1.)       # he's asleep
    nod = 1.6 * math.sin(t * 1.2)
    P = lambda a, b: (204 + a, 128 - b)
    p.limb([P(2, 3), P(-14, 3), P(-15, -17)], .4, 7); p.poly([P(-22, -17), P(-13, -17), P(-13, -20), P(-22, -20)], .1)
    p.poly([P(-6, 26), P(8, 26), P(10, 0), P(-8, 0)], .4); p.disc(*P(-7, 22), 1.5, 1.)
    p.limb([P(3, 23), P(1, 10), P(-9, 7)], .4, 5)
    p.disc(*P(-2, 32 + nod), 6, 1.); p.poly([P(5, 35 + nod), P(4, 41 + nod), P(-8, 40 + nod), P(-14, 34 + nod), P(-7, 34 + nod)], .2)
    for k in range(3):
        q = (t * .5 + k / 3) % 1
        p.say("Z", 192 - q * 14 + 3 * math.sin(q * 9), 84 - q * 38, 0, 2 if q > .5 else 1)
    q = t * .35 % 1                                         # a moth, from the vault
    p.box(130 + 14 * math.sin(q * 6.28), 72 + 9 * math.sin(q * 12.56), 132 + 14 * math.sin(q * 6.28), 73 + 9 * math.sin(q * 12.56), 1., 1.)


WALL = 88, 24, 164, 114                                     # the one that needs painting
COATS = .95, .4, .85, .2                                    # what's on it, coat after coat
ROLLER = 11                                                 # half as wide as it is


def rolled(n, up):
    """Where the roller is after n clicks of STROKES, when up of them more were up than down. It turns around at the top."""
    x0, y0, x1, y1 = WALL
    return x0 + ROLLER + (x1 - x0 - 2 * ROLLER) * min(n, 1), y1 - 5 - (y1 - y0 - 10) * (1 - math.cos(up * math.pi / 4)) / 2


def _house():
    im = sheet(.68); p = Ink(im)
    im.paste(int(.5 * 255), (0, 122, w, h)); p.box(0, 118, w, 122, 1.)
    for x in range(-200, w + 200, 26):                      # floorboards
        p.line([(128 + (x - 128) * .8, 122), (128 + (x - 128) * 1.3, h)], .2)
    p.box(6, 34, 66, 86, 1., 0); shade(im, 9, 37, 64, 68, .15, .6); p.disc(44, 62, 11, 1., 1.); p.box(9, 68, 63, 83, .3, None); p.box(9, 78, 63, 83, .85, None)       # it has a view
    palm(p, 20, 83, 34, 4, 0, s=.55); p.line([(36, 37), (36, 83)], 1., 2); p.line([(9, 60), (63, 60)], 1., 2)
    p.box(182, 34, 222, 80, 1., 0); p.box(185, 37, 219, 77, .1, 0); flamingo(p, 201, 74, 1, .85)                       # it's on velvet
    p.box(172, 92, 236, 118, .35); p.d.rounded_rectangle((166, 98, 180, 126), 4, int(.45 * 255), 0); p.d.rounded_rectangle((228, 98, 242, 126), 4, int(.45 * 255), 0)
    p.box(180, 110, 204, 120, .6); p.box(204, 110, 228, 120, .6); p.box(176, 120, 232, 126, .3)                      # the couch
    p.line([(249, 72), (249, 126)], 0, 3); p.poly([(241, 72), (257, 72), (253, 56), (245, 56)], 1.); p.line([(243, 126), (255, 126)], 0, 3)
    p.box(68, 104, 86, 124, .3); p.box(67, 86, 87, 104, .15); p.line([(74, 86), (68, 76)], 0); p.line([(79, 86), (86, 77)], 0)               # the television
    return im


def _house_moves(p, t, coat=0, done=(), dirt=(), using=None):
    """coat: how many the wall's had. done: where the roller's been with the next one. dirt: where it is. using: what's in somebody's hands, not where it's kept."""
    x0, y0, x1, y1 = WALL
    p.box(x0, y0, x1, y1, COATS[coat % len(COATS)], 0)
    if done:
        for (a, b), (c, d) in zip(done, done[1:] or done):
            for k in range(7):
                x, y = a + (c - a) * k / 6, b + (d - b) * k / 6
                p.box(max(x - ROLLER, x0 + 1), max(y - 4, y0 + 1), min(x + ROLLER, x1 - 1), min(y + 4, y1 - 1), COATS[(coat + 1) % len(COATS)], None)
    elif not coat:                                          # it needs it
        for a, b in ((100, 40), (140, 70), (118, 96)):
            p.line([(a, b), (a + 6, b + 5), (a + 4, b + 11), (a + 11, b + 16)], 0)
    for k in range(4):                                      # a fan
        a = t * 5 + k * 1.57
        p.poly([(128, 13), (128 + 44 * math.cos(a), 13 + 5 * math.sin(a)), (128 + 44 * math.cos(a + .3), 14 + 5 * math.sin(a + .3))], .3)
    p.box(126, 0, 130, 13, 1.); p.disc(128, 14, 5, 1.)
    rng = int(t * 9)
    p.box(69, 88, 85, 102, (.9, .6, .75, 1.)[rng * 7 % 4]); p.disc(74 + rng % 3, 96, 3, 0); p.disc(81 - rng % 2, 95, 3, 0)            # two detectives
    if using != "paint":
        p.poly([(92, 116), (106, 116), (104, 126), (94, 126)], 1.); p.line([(92, 116), (99, 109), (106, 116)], 0)
    if using != "workout":
        barbell(p, 34, 141, .75)
    if using != "vacuum":
        vacuum(p, 154, 126, 157, 92, t, False)
    for x, y, *_ in dirt:
        p.box(x - 1, y - 1, x + 2, y + 1, 0, 0); p.d.point((int(x) + 3, int(y) - 2), 0)


def barbell(p, x, y, s=1.):
    p.line([(x - 34 * s, y), (x + 34 * s, y)], 0, 4); p.line([(x - 34 * s, y), (x + 34 * s, y)], 1., 2)
    for side in (-1, 1):
        for k, r in ((24, 11), (29, 8)):
            p.d.rounded_rectangle(tuple(round(v) for v in (x + side * k * s - 2, y - r * s, x + side * k * s + 2, y + r * s)), 2, int(.25 * 255), 255)


def vacuum(p, x, y, hx, hy, t, on=True):
    """(x, y): its nose, on the floor. (hx, hy): its handle."""
    shake = math.sin(t * 40) if on else 0
    p.line([(x, y - 5), (hx, hy)], 0, 4); p.line([(x, y - 5), (hx, hy)], 1., 2)
    a, b = x + (hx - x) * .42, y - 5 + (hy - y + 5) * .42
    r = 7 + (shake if on else -1)
    p.oval(a - r, b - 13, a + r, b + 11, .4)
    p.poly([(x - 9, y + 1), (x - 7, y - 7), (x + 7, y - 7), (x + 9, y + 1)], .9)
    p.box(x + 4, y - 5, x + 6, y - 3, 1. if on else 0)


SETS = {"house": (_house, _house_moves), "beach": (_beach, _beach_moves), "hotel": (_hotel, _hotel_moves), "lounge": (_lounge, _lounge_moves), "shop": (_shop, _shop_moves), "mart": (_mart, _mart_moves), "bank": (_bank, _bank_moves)}


@functools.lru_cache(None)
def _set(name):
    return SETS[name][0]()


def on_set(name, t, **also):
    """(the drawing, a pen for it)"""
    im = _set(name).copy()
    p = Ink(im)
    SETS[name][1](p, t, **also)
    return im, p


# -- the poster -----------------------------------------------------------------------------

@functools.lru_cache(None)
def _poster():
    im = sheet(); p = Ink(im)
    shade(im, 0, 0, w, 116, .04, .55)
    _stars(p, 30, 40)
    p.disc(128, 92, 46, 1., 1.)
    for k in range(6):
        p.box(80, 84 + k * 8, 176, 85 + k * 8 + k * .8, .35, .35)
    rng, x = np.random.default_rng(12), 52
    while x < 206:                                          # downtown
        wide, tall = int(rng.integers(8, 16)), int(rng.integers(8, 30))
        p.box(x, 116 - tall, x + wide, 116, 0, 0)
        for y in range(116 - tall + 3, 114, 4):
            for a in range(x + 2, x + wide - 1, 3):
                if rng.random() < .4:
                    p.d.point((a, y), 255)
        x += wide
    p.box(0, 116, w, h, .12, .12)
    palm(p, 6, 130, 96, 10); palm(p, 251, 130, 100, -9)
    return im


def poster(t):
    """What's on the box."""
    im = _poster().copy(); p = Ink(im)
    for k in range(10):
        y = 118 + k * 3.2
        x, long = 128 + 7 * math.sin(t * 1.4 + k * 2.1), 42 - k * 2 + 5 * math.sin(t * 2 + k)
        p.line([(x - long, y), (x + long, y)], 1.)
    person(p, 40, 176, 1, None, "lucia", 1.95, (9, -16)); person(p, 216, 176, -1, None, "jason", 1.95, (9, -18))
    flamingo(p, 82, 152, 1, 1.05, t, True)
    p.poly([(172, 116), (184, 116), (178, 123)], 1.); p.line([(178, 123), (178, 131)], 1.); p.line([(174, 131), (182, 131)], 1.); p.disc(181, 114, 1.8, 0, 1.)       # a drink, for the flamingo
    gator(p, 160, 153, -1, t, .62)
    return im


# -- the city from above ----------------------------------------------------------------------
# North's up. The roads are a grid, and everybody keeps to the right.

ACROSS, DOWN, HALF, LANE = 150, 130, 27, 14                 # from road to road, half of how wide one is, and how far from its middle they drive
XS, YS = [60 + ACROSS * k for k in range(10)], [60 + DOWN * k for k in range(8)]
CITY_W, CITY_H = XS[-1] + 240, YS[-1] + 60
SEA = XS[-1] + 126                                                  # where the water starts
PLAN = ["SSABBPBHH", "SBBVBBRYH", "SLBBPBBLH", "SBCBYGBPH", "PYBLBBDBH", "SBFBPBYLH", "SSBWBLBHH"]          # a letter for each block, between the roads
SIGNS = {"V": "VIDEO", "D": "DISKS", "C": "CUBAN", "R": "RADIO", "G": "GAS", "F": "FAXES", "W": "WIGS", "Y": "PAY N SPRAY"}
SPRAYS = [(c, r) for r, line in enumerate(PLAN) for c, kind in enumerate(line) if kind == "Y"]          # a new coat of paint, and nobody knows it's them


def garage(col, row):
    """Where a car stops to be painted: in off the street, in front of the doors."""
    x0, _, x1, y1 = block(col, row)
    return (x0 + x1) / 2, y1 - 13


def block(col, row):
    """(x0, y0, x1, y1), inside its sidewalk's edge"""
    return XS[col] + HALF, YS[row] + HALF, XS[col + 1] - HALF, YS[row + 1] - HALF


@functools.lru_cache(None)
def buildings():
    """[(where it stands, how much bigger its roof looks from up here, its roof)]"""
    rng, out = np.random.default_rng(1987), []
    for row, line in enumerate(PLAN):
        for col, kind in enumerate(line):
            if kind in "SPLA":
                continue
            x0, y0, x1, y1 = block(col, row)
            x0, y0, x1, y1 = x0 + 9, y0 + 9, x1 - 9, y1 - 9
            if kind == "Y":
                y1 -= 26
            parts = [(x0, y0, x1, y1)] if kind in SIGNS or rng.random() < .35 else [(x0, y0, x0 + 34, y1), (x0 + 42, y0, x1, y1)] if rng.random() < .6 else [(x0, y0, x1, y0 + 25), (x0, y0 + 32, x1, y1)]
            for part in parts:
                up = 1.12 if kind in SIGNS else float(rng.choice([1.16, 1.22, 1.3]))
                out.append((part, up, _roof(part, up, kind, rng)))
    return out


def _roof(part, up, kind, rng):
    wide, high = round((part[2] - part[0]) * up), round((part[3] - part[1]) * up)
    im = sheet(float(rng.choice([.72, .85, 1.])), wide, high); p = Ink(im)
    p.box(0, 0, wide - 1, high - 1, None, 0); p.box(2, 2, wide - 3, high - 3, None, 0)
    if kind in SIGNS:
        im.paste(0, (5, 5, wide - 5, high - 5)); lines = SIGNS[kind].replace("PAY N ", "PAY N|").split("|")
        for k, line in enumerate(lines):
            p.say(line, wide / 2, high / 2 - (7 if len(lines) == 1 else 13) + k * 13, 1., 2 if len(lines) == 1 else (2, 1) if high < 30 else (2, 2) if high > 44 else (2, 1))
    elif kind == "H" and min(wide, high) > 28:              # a pool, up here
        p.d.rounded_rectangle((8, 8, wide - 9, high - 9), 8, 255, 0); p.d.rounded_rectangle((11, 11, wide - 12, high - 12), 6, 64, 0)
        p.line([(14, high // 2), (wide - 15, high // 2)], 1.)
    elif rng.random() < .3 and min(wide, high) > 30:
        p.disc(wide / 2, high / 2, 12, 0, 0); p.disc(wide / 2, high / 2, 10, None, 1.); p.say("H", wide / 2 + 1, high / 2 - 3, 1.)
    else:
        for _ in range(3):
            x, y = int(rng.integers(5, max(wide - 14, 6))), int(rng.integers(5, max(high - 12, 6)))
            p.box(x + 2, y + 2, x + 10, y + 9, 0); p.box(x, y, x + 8, y + 7, 1.); p.line([(x, y), (x + 8, y + 7)], 0); p.line([(x + 8, y), (x, y + 7)], 0)
    return Image.fromarray(np.where(bayer(np.asarray(im, float) / 255), 255, 0).astype(np.uint8))


@functools.lru_cache(None)
def solid():
    """Where a car's middle can't be, for the buildings: [y, x]"""
    a = np.zeros((CITY_H, CITY_W), bool)
    for (x0, y0, x1, y1), _, _ in buildings():
        a[y0 - 8:y1 + 9, x0 - 8:x1 + 9] = True
    return a


def clear(a, b):
    """Is there nothing but street between two places?"""
    n = max(int(math.dist(a, b) / 7), 1)
    x = np.linspace(a[0], b[0], n + 1).astype(int).clip(0, CITY_W - 1)
    y = np.linspace(a[1], b[1], n + 1).astype(int).clip(0, CITY_H - 1)
    return not solid()[y, x].any()


@functools.lru_cache(None)
def _ground():
    im = sheet(.35, CITY_W, CITY_H); p = Ink(im)
    rng = np.random.default_rng(6)
    im.paste(0, (XS[0] - HALF, 0, XS[-1] + HALF, CITY_H))
    im.paste(int(.8 * 255), (XS[-1] + HALF, 0, SEA, CITY_H)); im.paste(int(.2 * 255), (SEA, 0, CITY_W, CITY_H))
    p.line([(SEA, 0), (SEA, CITY_H)], 1., 3); p.box(XS[-1] + HALF, 0, XS[-1] + HALF + 6, CITY_H, 1.)
    for x, y in zip(rng.integers(XS[-1] + HALF + 8, SEA - 3, 340), rng.integers(0, CITY_H, 340)):
        p.d.point((int(x), int(y)), 0)
    for _ in range(34):                                     # umbrellas on the sand
        x, y = int(rng.integers(XS[-1] + 48, SEA - 12)), int(rng.integers(10, CITY_H - 10))
        p.disc(x + 2, y + 2, 7, 0); p.disc(x, y, 7, 1.)
        for a in range(0, 180, 45):
            p.line([(x - 6 * math.cos(math.radians(a)), y - 6 * math.sin(math.radians(a))), (x + 6 * math.cos(math.radians(a)), y + 6 * math.sin(math.radians(a)))], 0)
    for _ in range(110):
        x, y = int(rng.integers(SEA + 8, CITY_W - 9)), int(rng.integers(0, CITY_H))
        p.line([(x, y), (x + 3, y - 1), (x + 6, y)], 1.)
    for x in XS:                                            # the lines down the middle
        for y in range(0, CITY_H, 16):
            if all(abs(y + 4 - b) > HALF + 2 for b in YS):
                p.box(x - 1, y, x, y + 8, 1., 1.)
    for y in YS:
        for x in range(XS[0], XS[-1], 16):
            if all(abs(x + 4 - a) > HALF + 2 for a in XS):
                p.box(x, y - 1, x + 8, y, 1., 1.)
    for a in XS:                                            # where to cross
        for b in YS:
            for k in range(-22, 24, 8):
                p.box(a + k, b - HALF - 1, a + k + 3, b - HALF + 6, .7, .7) if b > YS[0] else None
                p.box(a - HALF - 1, b + k, a - HALF + 6, b + k + 3, .7, .7) if a > XS[0] else None
    for row, line in enumerate(PLAN):
        for col, kind in enumerate(line):
            x0, y0, x1, y1 = block(col, row)
            p.d.rounded_rectangle((x0, y0, x1, y1), 5, int(.72 * 255), 255)
            if kind in "SP":
                p.d.rounded_rectangle((x0 + 7, y0 + 7, x1 - 7, y1 - 7), 5, int((.28 if kind == "S" else .4) * 255), 0)
                for x, y in zip(rng.integers(x0 + 12, x1 - 12, 24), rng.integers(y0 + 12, y1 - 10, 24)):
                    p.line([(x - 2, y - 3), (x, y), (x + 2, y - 3)], 1. if kind == "P" else .8)
                if kind == "S":                             # it's wet, and somebody lives there
                    p.oval(x0 + 18, y0 + 18, x1 - 16, y1 - 16, 0, 1.); gator(p, (x0 + x1) / 2, (y0 + y1) / 2 + 6, 1 if col + row & 1 else -1, 0, .55)
            elif kind == "L":
                im.paste(0, (x0 + 7, y0 + 7, x1 - 6, y1 - 6))
                for x in range(x0 + 10, x1 - 8, 15):
                    p.line([(x, y0 + 9), (x, y0 + 30)], 1.); p.line([(x, y1 - 30), (x, y1 - 9)], 1.)
                    if rng.random() < .55 and x + 15 < x1:
                        car(p, x + 7.5, y0 + 21, -math.pi / 2, float(rng.choice([.5, .85, 1.])), s=.8)
            elif kind == "Y":                               # drive right in
                c = (x0 + x1) // 2
                im.paste(0, (c - 19, y1 - 33, c + 20, y1 + 1)); p.line([(c - 19, y1 - 33), (c - 19, y1)], 1., 2); p.line([(c + 19, y1 - 33), (c + 19, y1)], 1., 2)
                for k in range(3):
                    p.line([(c - 8, y1 - 2 - k * 8), (c, y1 - 8 - k * 8), (c + 8, y1 - 2 - k * 8)], 1., 2)
            elif kind == "A":                               # the airport is one runway, and one plane
                im.paste(0, (x0 + 5, y0 + 5, x1 - 4, y1 - 4)); p.line([(x0 + 10, y1 - 14), (x1 - 10, y1 - 14)], 1., 3)
                q = lambda a, b: (x0 + 50 + a, y0 + 32 + b)
                p.poly([q(-6, 0), q(-20, 26), q(-13, 26), q(10, 0), q(-13, -24), q(-20, -24)], .7, 1.); p.poly([q(-32, -2), q(-40, -11), q(-35, -11), q(-22, 0), q(-35, 11), q(-40, 11)], .7, 1.)
                p.poly([q(-36, -4), q(26, -4), q(36, 0), q(26, 4), q(-36, 4)], 1.); p.line([q(24, -3), q(24, 3)], 0)
    return im


@functools.lru_cache(None)
def trees():
    """Where the palms are: on the corners, in the parks, and all along the beach."""
    rng, out = np.random.default_rng(9), [(XS[-1] + HALF + 9, y) for y in range(24, CITY_H, 66)]
    for row, line in enumerate(PLAN):
        for col, kind in enumerate(line):
            x0, y0, x1, y1 = block(col, row)
            if kind == "P":
                out += [(int(x), int(y)) for x, y in zip(rng.integers(x0 + 14, x1 - 14, 6), rng.integers(y0 + 14, y1 - 14, 6))]
            elif kind not in "SA":
                out += [(x0 + 4, y0 + 4), (x1 - 4, y1 - 4)]
    return out


def car(p, x, y, a, g=1., kind="", s=1., t=0.):
    """From above, heading for angle a."""
    c, n = math.cos(a) * s, math.sin(a) * s
    P = lambda *pts: [(x + u * c - v * n, y + u * n + v * c) for u, v in pts]
    if kind != "flat":
        p.poly([(q + 2, r + 2) for q, r in P((-15, -7), (13, -7), (13, 7), (-15, 7))], 0)
    for u in (-9, 8):                                       # wheels
        for v in (-7.5, 7.5):
            p.line(P((u - 3, v), (u + 3, v)), .3, 2 * s)
    p.poly(P((-14, -6.5), (-13, -7), (10, -7), (14, -5), (15, 0), (14, 5), (10, 7), (-13, 7), (-14, 6.5)), g)
    if kind == "ours":                                      # the top's down, and there are two in it
        p.poly(P((-9, -5), (3, -5), (3, 5), (-9, 5)), 0); p.poly(P((3, -5), (6, -5.5), (6, 5.5), (3, 5)), .4)
        for v in (-2.6, 2.6):
            q, r = P((-3, v))[0]
            p.disc(q, r, 2.2 * s, 1., 0)
            p.disc(*P((-4.4, v))[0], 1.6 * s, .1, 0)
        p.line(P((8, -2), (13, -1.5)), 0); p.line(P((8, 2), (13, 1.5)), 0)
        return
    if kind == "police":
        p.poly(P((-13, -6), (-7, -6), (-7, 6), (-13, 6)), .1); p.poly(P((7, -6), (13, -5), (13, 5), (7, 6)), .1)
    p.poly(P((3, -5), (7, -5.8), (7, 5.8), (3, 5)), 0); p.poly(P((-10, -5), (-8, -5), (-8, 5), (-10, 5)), 0)
    p.line(P((-7, -5.5), (2, -5.5)), 0); p.line(P((-7, 5.5), (2, 5.5)), 0)
    if kind == "police":
        on = int(t * 8) % 2
        p.poly(P((-3, -4), (0, -4), (0, 0), (-3, 0)), float(on)); p.poly(P((-3, 0), (0, 0), (0, 4), (-3, 4)), float(1 - on))
    elif kind == "taxi":
        p.poly(P((-4, -2.5), (0, -2.5), (0, 2.5), (-4, 2.5)), 1.); p.line(P((-2, -2), (-2, 2)), 0)


class View:
    """The city around (cx, cy). Things go down on the ground first, then what stands on it with tops()."""

    def __init__(self, cx, cy):
        self.x, self.y = round(min(max(cx, w / 2), CITY_W - w / 2)) - w // 2, round(min(max(cy, STRIP / 2), CITY_H - STRIP / 2 - 1)) - STRIP // 2
        self.im = _ground().crop((self.x, self.y, self.x + w, self.y + h))
        self.p = Ink(self.im)

    def at(self, x, y):
        return x - self.x, y - self.y

    def _up(self, x, y, k):
        """Where the top of something is, that tall. It leans away from the middle."""
        return w / 2 + (x - self.x - w / 2) * k, STRIP / 2 + (y - self.y - STRIP / 2) * k

    def tops(self):
        mx, my = self.x + w / 2, self.y + STRIP / 2
        near = [b for b in buildings() if b[0][0] - self.x < w + 4 and b[0][2] > self.x - 4 and b[0][1] - self.y < h + 4 and b[0][3] > self.y - 4]
        near.sort(key=lambda b: -abs((b[0][0] + b[0][2]) / 2 - mx) - abs((b[0][1] + b[0][3]) / 2 - my))
        for (x0, y0, x1, y1), k, roof in near:
            for a, b, seen, g in (((x0, y0), (x1, y0), y0 > my, .45), ((x0, y1), (x1, y1), y1 < my, .45), ((x0, y0), (x0, y1), x0 > mx, .62), ((x1, y0), (x1, y1), x1 < mx, .62)):
                if not seen:
                    continue
                foot, top = (self.at(*a), self.at(*b)), (self._up(*a, k), self._up(*b, k))
                self.p.poly([foot[0], foot[1], top[1], top[0]], g)
                mix = lambda p, q, j: (p[0] + (q[0] - p[0]) * j, p[1] + (q[1] - p[1]) * j)
                n = max(round(math.dist(a, b) / 8), 2)
                for j in range(1, n):                       # its windows
                    u, v = mix(*foot, j / n), mix(*top, j / n)
                    self.p.line([mix(u, v, .2), mix(u, v, .85)], 0, 2)
            q = self._up(x0, y0, k)
            self.im.paste(roof, (round(q[0]), round(q[1])))
        for x, y in trees():
            if -14 < x - self.x < w + 14 and -14 < y - self.y < h + 14:
                a, b = self.at(x, y)
                u, v = self._up(x, y, 1.14)
                self.p.line([(a, b), (u, v)], 0, 4); self.p.line([(a, b), (u, v)], 1., 2)
                for j in range(8):
                    q = j * math.pi / 4 + x
                    tip = u + 10 * math.cos(q), v + 10 * math.sin(q)
                    self.p.poly([(u, v), (u + 6 * math.cos(q - .35), v + 6 * math.sin(q - .35)), tip, (u + 6 * math.cos(q + .35), v + 6 * math.sin(q + .35))], .5)

    def dots(self):
        return dots(self.im, self.x, self.y)
