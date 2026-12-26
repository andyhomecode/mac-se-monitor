"""What moves on the Notice Board: an engraved hand and the things it holds, and the odd ways that pictures arrive.

The hand is the one that holds the card, from the Franklin Type Foundry's book of 1889, without its card. The pen, the stamp, the handkerchief and the magnifying glass are ours, in the same lines."""
import functools
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import art
from screen import DATA, H, W, atkinson

# Round the hand, in dots of the engraving
HAND = [(541, 255), (544, 244), (552, 235), (572, 227), (590, 220), (600, 214), (620, 203), (640, 193), (670, 181), (695, 166), (705, 160), (740, 155), (780, 152), (800, 152), (830, 149), (850, 150), (870, 154), (890, 162), (910, 175), (940, 193),
        (960, 205), (990, 227), (1010, 241), (1030, 257), (1050, 276), (1062, 287), (1074, 274), (1090, 272), (1105, 279), (1125, 291), (1145, 304), (1165, 311), (1181, 322), (1187, 350), (1186, 390), (1180, 430), (1165, 465), (1155, 510), (1149, 520),
        (1142, 568), (1125, 572), (1118, 582), (1100, 583), (1085, 595), (1062, 592), (1048, 572), (1039, 545), (1039, 500), (1036, 466), (1030, 461), (1000, 457), (960, 452), (910, 445), (870, 438), (850, 428), (820, 411), (795, 396), (775, 392),
        (750, 391), (700, 400), (670, 410), (640, 420), (620, 419), (611, 409), (615, 400), (630, 385), (650, 366), (658, 356), (650, 349), (638, 320), (625, 300), (615, 280), (611, 274), (600, 281), (580, 282), (560, 277), (546, 268)]
SHEET, OFF = (1560, 1240), (300, 360)                       # the paper it's all drawn on, and where the engraving's corner is
SIZE = dict(pen=.36, stamp=.46, cloth=.44, lens=.4)
TIP = dict(pen=(392, 494), stamp=(585, 560), cloth=(560, 560), lens=(330, 330))                      # what's put where it's wanted: the nib, the stamp's foot, the middle of the cloth and of the glass
RING = 172                                                  # the glass is this far across, half


def _shade(d, outline, lines, wide=5):
    d.polygon(outline, 255); d.line([*outline, outline[0], outline[1]], 0, wide + 1, "curve")
    for a, b, w in lines:
        d.line((*a, *b), 0, w)


def _pen(d, sway):
    """A steel nib in a wooden holder."""
    (x0, y0), (x1, y1) = (392, 494), (1010, 0)
    long = np.hypot(x1 - x0, y1 - y0)
    ux, uy = (x1 - x0) / long, (y1 - y0) / long
    at = lambda along, out: (x0 + ux * along - uy * out, y0 + uy * along + ux * out)
    _shade(d, [at(0, 0), at(44, -11), at(92, -13), at(92, 13), at(44, 11)], [(at(2, 0), at(52, 0), 4)])
    d.ellipse((*(v - 6 for v in at(56, 0)), *(v + 6 for v in at(56, 0))), 0)
    _shade(d, [at(88, -15), at(150, -17), at(150, 17), at(88, 15)], [(at(k, -14), at(k, 14), 4) for k in range(96, 150, 9)])
    _shade(d, [at(150, -15), at(300, -19), at(long - 40, -9), at(long, 0), at(long - 40, 9), at(300, 19), at(150, 15)], [(at(160, o), at(long - 30 - 5 * o, o * .5), w) for o, w in ((3, 3), (8, 5), (12, 6))])


def _stamp(d, sway):
    """A rubber stamp with a turned handle."""
    x = 585
    _shade(d, [(x - 30, 470), (x - 20, 410), (x - 34, 370), (x - 30, 340), (x - 17, 318), (x - 24, 290), (x + 24, 290), (x + 17, 318), (x + 30, 340), (x + 34, 370), (x + 20, 410), (x + 30, 470)],
           [((x + o, 296), (x + o * 1.4, 466), w) for o, w in ((4, 3), (10, 5), (16, 7))])
    for y, r in ((343, 32), (373, 35)):
        d.line((x - r, y, x + r, y), 0, 5)
    d.ellipse((x - 62, 176, x + 62, 306), 255, 0, 6)
    for k in range(9):
        d.arc((x - 56 + k * 5, 182 + k, x + 56 - k, 300 - k), 292, 60, 0, 4)
    _shade(d, [(x - 150, 470), (x - 110, 440), (x + 170, 440), (x + 130, 470)], [((x - 130 + k, 458 - k % 3 * 4), (x - 60 + k, 458 - k % 3 * 4), 3) for k in range(0, 230, 41)])
    _shade(d, [(x - 150, 470), (x + 130, 470), (x + 130, 536), (x - 150, 536)], [((x - 142 + k, 478 + k * 7 % 5), (x - 142 + k, 530), 4) for k in range(0, 268, 11)])
    _shade(d, [(x + 130, 470), (x + 170, 440), (x + 170, 502), (x + 130, 536)], [((x + 132 + k, 470 - k * .75), (x + 132 + k, 532 - k * .8), 6) for k in range(0, 40, 8)])
    d.polygon([(x - 142, 538), (x + 126, 538), (x + 162, 506), (x + 162, 528), (x + 126, 560), (x - 142, 560)], 0)


def _cloth(d, sway):
    """A spotted handkerchief, by one corner. sway: which way it's swinging, -1 to 1."""
    top = np.array([628, 296.])
    q = np.linspace(0, 1, 13)
    left = [top + (-215 * a - 70 * sway * a * a + 12 * np.sin(a * 13), 330 * a + 16 * np.sin(a * 9)) for a in q]
    right = [top + (95 * a - 95 * sway * a * a + 14 * np.sin(a * 11 + 1), 350 * a - 14 * np.sin(a * 8)) for a in q]
    hem = [left[-1] * (1 - a) + right[-1] * a + (0, 26 * np.sin(a * 15 + sway)) for a in q]
    edge = [tuple(p) for p in (*left, *hem[1:], *right[::-1])]
    d.polygon(edge, 255); d.line([*edge, edge[0]], 0, 6, "curve")
    for k in range(1, 6):                                   # folds, from the fingers down
        foot = hem[2 * k]
        d.line([tuple(top + (foot - top) * a + (9 * np.sin(a * 7 + k) * a, 0)) for a in np.linspace(.12, (.93, .55, .8)[k % 3], 9)], 0, 4 + k % 2 * 3, "curve")
    for a in (.42, .62, .82):
        for k in range(1, 10, 2):
            x, y = top + (left[int(a * 12)] - top) * (1 - k / 10) + (right[int(a * 12)] - top) * (k / 10)
            d.ellipse((x - 9, y - 9, x + 9, y + 9), 0)


def _lens(d, sway):
    """A magnifying glass, with nothing in it: that's for whoever's drawing."""
    _shade(d, [(488, 334), (500, 318), (690, 292), (694, 324), (504, 350)], [((506, 342 - k), (690, 318 - k), 5) for k in (0, 7)])
    x, y = TIP["lens"]
    d.ellipse((x - RING - 16, y - RING - 16, x + RING + 16, y + RING + 16), 255, 0, 6)
    for a in range(20, 100, 5):                             # the shaded side of its rim
        c, s = np.cos(np.radians(a)), np.sin(np.radians(a))
        d.line((x + (RING - 1) * c, y + (RING - 1) * s, x + (RING + 14) * c, y + (RING + 14) * s), 0, 5)
    d.ellipse((x - RING, y - RING, x + RING, y + RING), 255, 0, 5)


THINGS = dict(pen=_pen, stamp=_stamp, cloth=_cloth, lens=_lens)


def _cut(name):
    return Image.open(os.path.join(DATA, "cuts", name + ".png")).convert("L")


@functools.lru_cache(1)
def _hand():
    """(the engraving, where the hand is), on the sheet."""
    im, hole = Image.new("L", SHEET, 255), Image.new("L", SHEET, 0)
    im.paste(_cut("hand_with_card"), OFF)
    ImageDraw.Draw(hole).polygon([(x + OFF[0], y + OFF[1]) for x, y in HAND], 255)
    return im, hole


@functools.lru_cache(40)
def held(thing, sway=0):
    """The hand with something in it: ((ink, mask), where in that its tip is). sway: tenths, for the handkerchief."""
    paper = Image.new("L", SHEET, 128)                      # 128: nothing there
    layer = Image.new("L", SHEET, 128)
    big = Image.new("L", SHEET, 128)
    THINGS[thing](_Moved(ImageDraw.Draw(layer)), sway / 10)
    big.paste(layer)
    a = np.array(big)
    cover = a != 128
    ink = np.where(cover, a, 255).astype(np.uint8)
    hand, hole = _hand()
    where = np.asarray(hole) > 0
    ink[where], cover = np.asarray(hand)[where], cover | where
    if thing == "lens":
        y, x = np.mgrid[:SHEET[1], :SHEET[0]]
        cover &= np.hypot(x - TIP["lens"][0] - OFF[0], y - TIP["lens"][1] - OFF[1]) > RING
    k = SIZE[thing]
    small = round(SHEET[0] * k), round(SHEET[1] * k)
    mask = np.asarray(Image.fromarray(cover).convert("L").resize(small, Image.BOX)) > 110
    white = np.where(mask, np.asarray(Image.fromarray(ink).resize(small, Image.LANCZOS)) / 255., 1.)
    ys, xs = np.flatnonzero(mask.any(1)), np.flatnonzero(mask.any(0))
    top, left = ys[0], xs[0]
    at = np.s_[top:ys[-1] + 1, left:xs[-1] + 1]
    x, y = TIP[thing]
    return (atkinson(white[at]), mask[at]), (round((x + OFF[0]) * k) - left, round((y + OFF[1]) * k) - top)


class _Moved:
    """A pen for the sheet that takes the engraving's own places."""

    def __init__(self, d):
        self.d = d

    def __getattr__(self, name):
        def draw(points, *how):
            flat = np.array([v for p in points for v in p] if hasattr(points[0], "__len__") else points, float)
            flat[::2] += OFF[0]; flat[1::2] += OFF[1]
            getattr(self.d, name)(flat.tolist(), *how)
        return draw


def put(f, thing, x, y, sway=0):
    """Draw the hand so what it's holding is at x, y."""
    pic, (tx, ty) = held(thing, sway)
    art.stamp(f, pic, round(x) - tx, round(y) - ty)


def solid(white):
    """What a cut covers: all that's inside its lines, so it can go in front of something."""
    edge = Image.fromarray(np.pad(white, 5, constant_values=True)).convert("L").filter(ImageFilter.MinFilter(5))
    ImageDraw.floodfill(edge, (0, 0), 128)
    out = Image.fromarray(np.asarray(edge) == 128).convert("L").filter(ImageFilter.MaxFilter(3))
    return np.asarray(out)[5:-5, 5:-5] == 0


# -- ways to arrive ----------------------------------------------------------------
# Each is a function of k, 0 to 1: (how far right of its place, how far down, how far it's turned in degrees, how large)

def ease(k):
    return 1 - (1 - k) ** 3


def _loop(k):
    q, a = ease(k), 2 * np.pi * ease(k)
    return -330 * (1 - q) + 95 * np.sin(a), 95 * (np.cos(a) - 1), -360 * q + 360, 1


def _bounce(k):
    for start, long, high in ((0, .34, 300), (.34, .3, 90), (.64, .2, 34), (.84, .16, 10)):
        if k < start + long:
            q = (k - start) / long
            return 0, -high * (1 - q * q) if not start else -high * 4 * q * (1 - q), 0, 1
    return 0, 0, 0, 1


def _spiral(k):
    q = ease(k)
    a = 9 * (1 - q)
    return 170 * (1 - q) * np.cos(a), 150 * (1 - q) * np.sin(a), 720 * (1 - q), .12 + .88 * q


def _pendulum(k):
    a = 80 * np.cos(k * 15) * (1 - k) ** 1.4 * (k < 1)
    r = np.radians(a)
    return 330 * np.sin(r), 330 * (np.cos(r) - 1) - 300 * max(.12 - k, 0) / .12, -a, 1


def _roll(k):
    q = ease(k)
    return -240 * (1 - q), 0, 540 * (1 - q), 1


def _hop(k):
    q = k * 5
    return -200 * (1 - k), -44 * abs(np.sin(q * np.pi)), 13 * np.sin(q * np.pi) * (-1) ** int(q) * (k < 1), 1


def _shy(k):
    """Has a look round the corner, twice, before it's sure."""
    out = np.interp(k, (0, .12, .25, .36, .48, .62, .7, .86, 1), (-190, -120, -120, -190, -95, -95, -190, 14, 0))
    return out, 0, np.interp(k, (0, .12, .36, .48, .7, 1), (0, 14, 0, 18, 0, 0)), 1


def _boomerang(k):
    """Right across the card, round, and back to its place."""
    a = 2 * np.pi * k
    return 200 * (1 - np.cos(a)) - 150 * (1 - min(k * 6, 1)), -60 * np.sin(a), 900 * (1 - ease(k)), .5 + .5 * abs(np.cos(a / 2))


def _leaf(k):
    """Down like a dead leaf."""
    return 60 * np.sin(k * 13) * (1 - k), -310 * (1 - k), 28 * np.cos(k * 13) * (1 - k), 1


def _pop(k):
    return 0, 0, 14 * np.sin(k * 19) * (1 - k), max(1 + np.sin(k * 14) * (1 - k) * .5 - (1 - min(k * 5, 1)), .05)


def _rocket(k):
    """Up from below, too far, and back."""
    return 0, np.interp(k, (0, .4, .55, .8, .9, 1), (320, -250, -250, 24, -6, 0)), np.interp(k, (0, .4, .55, 1), (0, 0, 180, 360)), 1


def _drunk(k):
    return -190 * (1 - k) + 34 * np.sin(k * 21) * (1 - k), 22 * np.sin(k * 13) * (1 - k), 17 * np.sin(k * 16) * (1 - k), 1


WAYS = dict(loop=_loop, bounce=_bounce, spiral=_spiral, pendulum=_pendulum, roll=_roll, hop=_hop, shy=_shy, boomerang=_boomerang, leaf=_leaf, pop=_pop, rocket=_rocket, drunk=_drunk)


def turned(pic, degrees, size=1.):
    """A picture and what it covers, turned and made larger or smaller, dot by dot: ((ink, mask), half its new width, half its new height)."""
    if abs(degrees % 360) < .5 and abs(size - 1) < .01:
        return pic, pic[0].shape[1] / 2, pic[0].shape[0] / 2
    out = []
    for a in pic:
        im = Image.fromarray(np.where(a, 255, 0).astype(np.uint8))
        if abs(size - 1) > .01:
            im = im.resize((max(round(im.width * size), 2), max(round(im.height * size), 2)), Image.NEAREST)
        out.append(np.asarray(im.rotate(degrees, Image.NEAREST, expand=True)) > 127)
    return tuple(out), out[0].shape[1] / 2, out[0].shape[0] / 2


def arrive(f, pic, x, y, way, k):
    """A picture whose middle belongs at x, y, on its way there."""
    dx, dy, turn, size = WAYS[way](min(max(k, 0.), 1.)) if k < 1 else (0, 0, 0, 1)
    p, w, h = turned(pic, turn, size)
    art.stamp(f, p, round(x + dx - w), round(y + dy - h))
