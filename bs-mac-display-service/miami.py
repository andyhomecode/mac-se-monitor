"""Miami in fat dots, for a game that fell through a time machine (scenes/gta.py): the sets, who's in them, the city from above, and the lettering.

It's all drawn at half the screen's size, as the adventure games of 1987 were, and doubled. A drawing is an "L" image, 0 to 255:
gray turns into dots at the very end, and black and white stay what they are, so a line is always a line."""
import functools
import math

import numpy as np
from PIL import Image, ImageDraw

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

def person(p, x, foot, way, step=None, who="jason", s=1., arm=None):
    """Somebody from the side. way: 1 looks right. step: how far into a stride, or None, standing. arm: where the near hand is, from the shoulder. s: how big."""
    P = lambda a, b: (x + way * a * s, foot - b * s)
    lucia, stride = who == "lucia", 0 if step is None else math.sin(step)
    lift = 0 if step is None else abs(math.cos(step)) * 1.5
    skin, legs, shirt = 1., .5 if lucia else 1., .85 if lucia else .35
    if who == "barry":
        shirt = legs = 1.
    elif who == "guard":
        shirt = legs = .4
    B = lambda a, b: P(a, b + lift)
    if lucia:                                               # her ponytail, behind everything
        sway = 2 * math.sin(step or 0)
        p.poly([B(-3, 62), B(-8, 62), B(-12 - sway, 52), B(-10 - sway, 43), B(-7 - sway, 50), B(-4, 55)], .1, 0)
    for k in (-1, 1):                                       # legs, the far one first
        knee, ankle = 7 * stride * k + (1.5 if step is None else 0) * k, 10 * stride * k + (3 if step is None else 0) * k
        bend = 3 if step is not None and stride * k < 0 else 0
        up = 3 * max(-math.cos(step) * k, 0) if step is not None else 0
        p.limb([B(0, 30), P(knee + 1.5, 16 + up), P(ankle - bend, 3 + up)], legs * (.7 if k < 0 else 1), 6.5 * s)
        p.poly([P(ankle - bend - 3, 4 + up), P(ankle - bend + 2, 4 + up), P(ankle - bend + 7, 1 + up), P(ankle - bend + 7, up), P(ankle - bend - 3, up)], 1 if who != "guard" else .1)
    far = [B(0, 48), B(-5 * stride - 1, 40), B(-8 * stride + 2, 32)]
    p.limb(far, skin * .8, 3.5 * s)
    if who == "jason":                                      # a loose shirt, open over a white one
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
    p.oval(*B(-5.5, 66), *B(5.5, 53), skin)
    p.poly([B(5, 60), B(7.5, 57.5), B(5, 57)], skin, skin)
    p.line([B(5, 60.5), B(7.5, 57.5), B(5, 56.7)], 0)
    hair = .1 if who != "barry" else .3
    if lucia:
        p.poly([B(-6, 58), B(-6.5, 64), B(-3, 68), B(3, 68), B(6, 64), B(1, 64.5), B(-1, 60), B(-3, 56)], hair)
        p.disc(*B(-1.5, 56.2), 1.2 * s, 1., 0)
    elif who == "guard":
        p.poly([B(-7, 64), B(-6, 70), B(6, 71), B(6, 65)], .3); p.poly([B(3, 65.5), B(10, 64), B(10, 63), B(3, 63.5)], 0)
    elif who == "barry":                                    # not much of it, combed over
        p.poly([B(-6, 58), B(-6.5, 64), B(-2, 67.5), B(3, 67), B(-2, 64.5), B(-3, 58)], hair)
    else:
        p.poly([B(-6, 57), B(-6.5, 64), B(-3, 68.5), B(4, 68.5), B(6.5, 64.5), B(1, 64), B(-1, 61), B(-3, 56)], hair)
        p.poly([B(-2, 57), B(1, 55.5), B(5, 55.8), B(4, 53), B(0, 52.5), B(-3, 54.5)], .4, .4)                # he hasn't shaved
    if who == "guard":
        p.line([B(1.5, 60.5), B(4.5, 60.5)], 0)
    else:                                                   # dark glasses, even at night
        p.poly([B(.5, 62.3), B(6, 62.3), B(5.5, 59.2), B(1.5, 59.2)], 0); p.line([B(-4, 61.8), B(3, 61.8)], 0, s * .7)
        if s > 1.4:
            p.line([B(2, 61.3), B(3.3, 61.3)], 1.)
    if s > 1.4:
        p.line([B(2.2, 55.6), B(4.8, 56.1)], 0, s * .5)
    near = [B(-1, 48), B(5 * stride - 3, 39), B(9 * stride + 1, 31)] if arm is None else [B(-1, 48), B(arm[0] * .5 + 1, 48 + arm[1] * .5 - 4), B(arm[0], 48 + arm[1])]
    sleeve = (near[0][0] + near[1][0]) / 2, (near[0][1] + near[1][1]) / 2
    p.limb(near, skin, 3.5 * s)
    if not lucia:
        whole = who in ("barry", "guard")
        p.limb([near[0], near[1], near[2]] if whole else [near[0], sleeve], shirt, 4.5 * s)
        if whole:
            p.disc(*near[2], 2 * s, 1.)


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


def _beach_moves(p, t):
    for k in range(9):                                      # the sun on the water
        y = 94 + k * 2.6
        x, long = 92 + 9 * math.sin(t * 1.4 + k * 2.1), 24 - k * 1.7 + 4 * math.sin(t * 2 + k)
        p.line([(x - long, y), (x + long, y)], 1.)
    p.poly([(122, 141), (128, 128), (158, 134), (166, 141)], .5)                          # he's on a towel, or a chair
    gator(p, 146, 140, -1, t, .75)
    flamingo(p, 46, 140, 1, .85); flamingo(p, 66, 137, -1, .7)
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


def _lounge():
    im = sheet(.12); p = Ink(im)
    for x in range(0, w, 16):                               # the wallpaper
        p.line([(x, 0), (x, 118)], .25, 5)
    im.paste(int(.3 * 255), (0, 124, w, h))
    for x in range(-60, w + 60, 26):
        p.line([(128 + (x - 128) * .7, 124), (x * 1.5 - 64, h)], 0)
    p.box(66, 30, 186, 82, 0, 1.)                           # what's behind the bar
    rng = np.random.default_rng(8)
    for y in (54, 78):
        p.line([(68, y), (184, y)], 1.)
        x = 74
        while x < 178:
            tall = int(rng.integers(9, 17)); g = float(rng.choice([1., .7, .4]))
            p.box(x, y - tall, x + 5, y - 1, g); p.box(x + 2, y - tall - 4, x + 3, y - tall, g, g)
            x += int(rng.integers(8, 12))
    p.poly([(52, 100), (200, 100), (206, 105), (46, 105)], 1.); p.box(54, 105, 198, 140, .4)
    for x in range(66, 198, 18):
        p.box(x, 110, x + 11, 134, .6)
    for x in (72, 178):                                     # stools
        p.box(x - 1, 122, x + 1, 143, 1.); p.oval(x - 8, 117, x + 8, 122, .3, 1.); p.line([(x - 7, 144), (x + 7, 144)], 1., 2)
    p.poly([(214, 146), (214, 92), (220, 80), (234, 74), (248, 80), (254, 92), (254, 146)], .3, 1.)            # the jukebox
    p.box(221, 92, 247, 108, 1.); p.box(221, 118, 247, 140, .6)
    for y in range(120, 140, 4):
        p.line([(222, y), (246, y)], 0)
    p.box(10, 60, 44, 124, 0, 1.); p.box(12, 62, 42, 124, .5); p.disc(37, 96, 1.5, 1.); p.say("EXIT", 27, 48, 1.)
    return im


def _lounge_moves(p, t):
    flick = 1. if math.sin(t * 5) + math.sin(t * 13) < 1.4 else .35
    p.say("THE", 126, 8, flick); p.say("LAST DISCO", 126, 18, flick)
    p.line([(38, 0), (38, 18)], 1.); p.disc(38, 27, 11, 1., 0)                           # the ball
    for k in range(-2, 3):
        p.line([(38 - 10, 27 + k * 4), (38 + 10, 27 + k * 4)], 0); a = 38 + 9 * math.sin((t * .6 + k * .63) % 3.14 - 1.57)
        p.line([(a, 18), (a, 36)], 0)
    for k in range(16):                                     # and what it does to the walls
        x, y = (k * 47 + t * 22 * (1 + k % 3 * .3)) % (w + 20) - 10, 6 + (k * 37) % 110
        p.box(x, y, x + 2, y + 1, 1., 1.)
    person(p, 118, 139, 1 if int(t / 3) % 2 else -1, None, "guard", .95, (9, -14 + 3 * math.sin(t * 5)))                    # who tends the bar
    p.poly([(52, 100), (200, 100), (206, 105), (46, 105)], 1.); p.box(54, 105, 198, 140, .4)
    for x in range(66, 198, 18):
        p.box(x, 110, x + 11, 134, .6)
    for x in (72, 178):
        p.box(x - 1, 122, x + 1, 143, 1.); p.oval(x - 8, 117, x + 8, 122, .3, 1.); p.line([(x - 7, 144), (x + 7, 144)], 1., 2)
    p.poly([(90, 90), (100, 90), (95, 97)], 1.); p.line([(95, 96), (95, 100)], 1.); p.line([(97, 92), (101, 84)], 1.)
    person(p, 178, 147, -1, None, "barry", 1., (10, -6 + 4 * max(math.sin(t * 1.3), 0)))
    for k in range(5):                                      # the jukebox is playing
        y = 3 + 8 * abs(math.sin(t * 4 + k * 1.7))
        p.box(223 + k * 5, 106 - y, 226 + k * 5, 106, 0)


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


SETS = {"beach": (_beach, _beach_moves), "hotel": (_hotel, _hotel_moves), "lounge": (_lounge, _lounge_moves), "mart": (_mart, _mart_moves), "bank": (_bank, _bank_moves)}


@functools.lru_cache(None)
def _set(name):
    return SETS[name][0]()


def on_set(name, t):
    """(the drawing, a pen for it)"""
    im = _set(name).copy()
    p = Ink(im)
    SETS[name][1](p, t)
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
XS, YS = [60 + ACROSS * k for k in range(7)], [60 + DOWN * k for k in range(6)]
CITY_W, CITY_H = 1200, YS[-1] + 60
SEA = 1086                                                  # where the water starts
PLAN = ["SABAHH", "SBVBPH", "SLBCBH", "PABBLH", "SSBDPH"]    # a letter for each block, between the roads
SIGNS = {"V": "VIDEO", "D": "DISKS", "C": "CUBAN"}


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
        im.paste(0, (5, 5, wide - 5, high - 5)); p.say(SIGNS[kind], wide / 2, high / 2 - 7, 1., 2)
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
def _ground():
    im = sheet(.35, CITY_W, CITY_H); p = Ink(im)
    rng = np.random.default_rng(6)
    im.paste(0, (XS[0] - HALF, 0, XS[-1] + HALF, CITY_H))
    im.paste(int(.8 * 255), (XS[-1] + HALF, 0, SEA, CITY_H)); im.paste(int(.2 * 255), (SEA, 0, CITY_W, CITY_H))
    p.line([(SEA, 0), (SEA, CITY_H)], 1., 3); p.box(XS[-1] + HALF, 0, XS[-1] + HALF + 6, CITY_H, 1.)
    for x, y in zip(rng.integers(XS[-1] + HALF + 8, SEA - 3, 260), rng.integers(0, CITY_H, 260)):
        p.d.point((int(x), int(y)), 0)
    for _ in range(26):                                     # umbrellas on the sand
        x, y = int(rng.integers(XS[-1] + 48, SEA - 12)), int(rng.integers(10, CITY_H - 10))
        p.disc(x + 2, y + 2, 7, 0); p.disc(x, y, 7, 1.)
        for a in range(0, 180, 45):
            p.line([(x - 6 * math.cos(math.radians(a)), y - 6 * math.sin(math.radians(a))), (x + 6 * math.cos(math.radians(a)), y + 6 * math.sin(math.radians(a)))], 0)
    for _ in range(80):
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
