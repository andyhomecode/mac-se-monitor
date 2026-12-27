"""What can happen to the moon: the surprises in the Moon app. There are more in menagerie.py. A click there deals the next one, and now and then one comes by itself.

Each has a name, how many seconds it takes, and a function that draws it: (s, f, t), where s is the Stage, f is the picture so far (only the
stars) and t is the seconds since it began. It starts and ends with the moon as it was. Most have the moon step back first, and be full
for the occasion, so there's room around it and something to stand on whatever tonight's phase is."""
import datetime as dt
import functools
import random

import numpy as np
from PIL import Image, ImageDraw

import art
import engraved
import macui
from creatures import smooth
from engraved import turned
from paint import black, pattern, pen, shape, words
from scenes.visitors import PLANTS, ease, plant
from screen import H, W, atkinson, bayer, font

CX, CY, R = W // 2, H // 2, 160                             # the moon, filling the screen
STEP = .9                                                   # seconds it takes to step back
EGGS = {}                                                   # {name: (seconds, how it's drawn)}
SEASONS = dict(santa=12)                                    # the ones that only come in one month
TAU = 2 * np.pi
_Y, _X = np.mgrid[0:H, 0:W]


def egg(seconds):
    def keep(draw):
        EGGS[draw.__name__] = seconds, draw
        return draw
    return keep


def in_season(month=None):
    month = month or dt.date.today().month
    return [n for n in EGGS if SEASONS.get(n, month) == month]


class Deck:
    """All of them, shuffled. Each comes up before any comes up again, and never the same one twice in a row."""
    cards, last = [], None

    @classmethod
    def deal(cls):
        if not cls.cards:
            now = in_season()
            cls.cards = random.sample(now, len(now))
            if cls.cards[-1] == cls.last:
                cls.cards.reverse()
        cls.last = cls.cards.pop()
        return cls.last


def go(t, a, b):
    """0 before a, 1 after b, and smoothly from one to the other."""
    return ease((t - a) / (b - a))


def there(t, a, b, e=.5):
    """0, but 1 from a to b, taking e seconds to change."""
    return go(t, a, a + e) * (1 - go(t, b - e, b))


class Stage:
    """The moon and the sky, and ways to draw it other than as it is."""

    def __init__(self, bare, sky, now, full, side):
        """bare: the usual picture. sky: only the stars. now, full: the moon tonight and a full one, 0 to 1, 2R across. side: which one's lit, 1 or -1."""
        self.bare, self.sky, self.side = bare, sky, side
        self.now, self.full = (np.asarray(a * 255, np.uint8) for a in (now, full))
        self.kept = {}

    def orb(self, f, cx=CX, cy=CY, r=R, lit=1., turn=0, dim=1., tall=1., still=False, gray=None):
        """The moon, anywhere and any size. lit: 0 as it is tonight, 1 full. turn: degrees clockwise. tall: less than 1 is squashed.
        still: it's going to stay like that for a while, so it can have the finer dots. gray: something else instead of its face. Returns where it is."""
        r = max(r, 1)
        far = np.hypot(_X + .5 - cx, (_Y + .5 - cy) / tall)
        disc = far < r
        f[far < r + 3] = False
        key = (round(cx), round(cy), round(r), round(lit, 2), round(turn), round(dim, 2)) if still and gray is None else None
        if key not in self.kept or key is None:
            a = gray if gray is not None else self.now + (self.full.astype(float) - self.now) * lit
            im = Image.fromarray(np.clip(a * dim, 0, 255).astype(np.uint8))
            half = 2 if r < 80 else 1                       # smaller first, so it isn't all noise
            im = im.reduce(half) if half > 1 else im
            c, n, k = np.cos(np.radians(turn)), np.sin(np.radians(turn)), R / half
            m = c / r * k, n / (r * tall) * k, -n / r * k, c / (r * tall) * k
            im = im.transform((W, H), Image.AFFINE, (m[0], m[1], k - m[0] * cx - m[1] * cy, m[2], m[3], k - m[2] * cx - m[3] * cy), Image.BILINEAR)
            out = np.asarray(im) / 255.
            if key is None:
                f[disc] = bayer(out)[disc]
                return disc
            if len(self.kept) > 40:
                self.kept.clear()
            self.kept[key] = atkinson(np.where(disc, out, 0))
        f[disc] = self.kept[key][disc]
        return disc

    def back(self, f, t, name, cx=CX, cy=215, r=110, **how):
        """The moon steps back to there, and at the end it's where it was. Returns where it is now, and its size."""
        long = EGGS[name][0]
        k = go(t, 0, STEP) * (1 - go(t, long - STEP, long))
        if k <= 0:
            f[:] = self.bare
            return CX, CY, R
        at = CX + (cx - CX) * k, CY + (cy - CY) * k, R + (r - R) * k
        self.orb(f, *at, **{"lit": k, "still": k >= 1 and not how, **how})
        return at


class Brush:
    """Draws white things with a black edge, or black with a white one, standing at x, y. turn: degrees clockwise. u is along the ground and v is up."""

    def __init__(self, d, x, y, turn=0, s=1., flip=1):
        self.d, self.x, self.y, self.s, self.flip = d, x, y, s, flip
        self.c, self.n = np.cos(np.radians(turn)), np.sin(np.radians(turn))

    def at(self, u, v):
        u, v = u * self.s * self.flip, v * self.s
        return self.x + u * self.c + v * self.n, self.y + u * self.n - v * self.c

    def blob(self, points, ink=1, edge=2):
        points = [self.at(*p) for p in points]
        if edge:
            self.d.line([*points, *points[:2]], 1 - ink, 2 * edge + 1, joint="curve")
        self.d.polygon(points, ink, ink)

    def soft(self, points, ink=1, edge=2):
        self.blob(smooth(points, n=6), ink, edge)

    def line(self, points, w=3, ink=1, edge=2):
        points, w = [self.at(*p) for p in points], max(round(w * self.s), 1)
        for color, wide in ((1 - ink, w + 2 * edge), (ink, w)) if edge else ((ink, w),):
            self.d.line(points, color, wide, joint="curve")
            if wide > 3:
                for x, y in points:
                    self.d.ellipse((x - wide / 2 + .5, y - wide / 2 + .5, x + wide / 2 - .5, y + wide / 2 - .5), color)

    def oval(self, u, v, a, b=None, ink=1, edge=2, tilt=0):
        b, c, n = a if b is None else b, np.cos(np.radians(tilt)), np.sin(np.radians(tilt))
        self.blob([(u + a * np.cos(q) * c - b * np.sin(q) * n, v + a * np.cos(q) * n + b * np.sin(q) * c) for q in np.linspace(0, TAU, 33)[:-1]], ink, edge)

    def box(self, u0, v0, u1, v1, ink=1, edge=2):
        self.blob([(u0, v0), (u1, v0), (u1, v1), (u0, v1)], ink, edge)

    def arc(self, u, v, a, b, start, stop, w=3, ink=1, edge=0):
        self.line([(u + a * np.cos(q), v + b * np.sin(q)) for q in np.radians(np.linspace(start, stop, 17))], w, ink, edge)


def on(d, at, degrees, s=1., flip=1, lift=0):
    """A Brush for somebody standing on the edge of the moon. degrees: clockwise from the top."""
    cx, cy, r = at
    a = np.radians(degrees)
    return Brush(d, cx + (r + lift) * np.sin(a), cy - (r + lift) * np.cos(a), degrees, s, flip)


def stand(f, pic, at, degrees, lift=0, size=1.):
    """The same, for a picture."""
    cx, cy, r = at
    a, up = np.radians(degrees), r + lift + pic[0].shape[0] * size / 2
    p, w, h = turned(pic, -degrees, size)
    art.stamp(f, p, round(cx + up * np.sin(a) - w), round(cy - up * np.cos(a) - h))


def says(d, x, y, text, to=None, size=24, ink=0):
    """A balloon with its middle at x, y. to: whose words they are."""
    face, rows = font(size, "New York", "bold"), text.split("\n")
    wide, tall = max(face.getlength(r) for r in rows) / 2 + 14, len(rows) * face.line / 2 + 5
    x, y = min(max(x, wide + 4), W - wide - 4), max(y, tall + 4)
    if to:
        a = min(max(to[0], x - wide + 22), x + wide - 22)
        tail = [(a - 9, y), to, (a + 9, y)] if abs(to[1] - y) > tall else [(x, y - 9), to, (x, y + 9)]
        d.line([*tail, tail[0]], 0, 5); d.polygon(tail, 1, 1)
    d.rounded_rectangle((x - wide - 2, y - tall - 2, x + wide + 2, y + tall + 2), 14, 0)
    d.rounded_rectangle((x - wide, y - tall, x + wide, y + tall), 12, 1)
    for k, row in enumerate(rows):
        words(d, x, y - tall + 5 + k * face.line, row, face, ink, .5)


def fellow(b, t, up=1., left=(-17, 6), right=(17, 6), look=0, legs=False, wide=False):
    """One of those who live there. up: how far out of the ground, for which the moon has to be drawn after. left, right: its hands. look: -1 to 1. wide: with its eyes open wide."""
    v = -68 * (1 - up)
    if legs:
        v += 10
        for u in (-5, 5):
            b.line([(u, 4 + v), (u * 1.3, 0), (u * 1.3 + 3, 0)], 3)
    for side, hand in ((-1, left), (1, right)):
        b.line([(side * 6, 22 + v), (side * 6 + (hand[0] - side * 6) * .5 + side * 3, 22 + (hand[1] - 22) * .5 - 3 + v), (hand[0], hand[1] + v)], 3)
        b.line([(side * 7, 48 + v), (side * 13, 62 + v)], 2); b.oval(side * 13, 62 + v, 3)
    b.blob([(-7, 26 + v), (7, 26 + v), (9, v), (-9, v)])
    b.blob([(15 * np.cos(a) * (1 + .12 * np.sin(a)), 39 + v + 14 * np.sin(a)) for a in np.linspace(0, TAU, 29)[:-1]])
    if t % 3.1 > .15:
        for side in (-1, 1):
            b.oval(side * 6.5 + look * 3, 39 + v, 5.5 if wide else 4.6, 7.5 if wide else 6.5, 0, 0)
    b.line([(-3 + look * 2, 29 + v), (3 + look * 2, 29 + v)], 1, 0, 0)


def spaceman(b, left=(-15, 14), right=(15, 14), step=0.):
    """An astronaut, facing right. step: -1 to 1, for legs that walk."""
    b.box(-17, 18, -8, 44)                                  # what he breathes
    b.line([(-4, 18), (-5 - 6 * step, 2), (-1 - 6 * step, 2)], 8); b.line([(4, 18), (5 + 6 * step, 2), (9 + 6 * step, 2)], 8)
    b.line([(-7, 38), left], 6)
    b.blob([(-10, 16), (10, 16), (11, 40), (-11, 40)]); b.line([(-9, 24), (9, 24)], 1, 0, 0)
    b.line([(7, 38), right], 6)
    b.oval(0, 52, 14, 14); b.oval(4, 52, 9, 8, 0, 0); b.line([(1, 56), (5, 57)], 2, 1, 0)


def star(b, u, v, a, ink=1, edge=2):
    b.blob([(u + a * (1 if k % 2 == 0 else .42) * np.sin(k * np.pi / 5), v + a * (1 if k % 2 == 0 else .42) * np.cos(k * np.pi / 5)) for k in range(10)], ink, edge)


def burst(d, x, y, a, b, n=9, w=3, ink=1, turn=0.):
    """Lines all round: something hit something."""
    for q in np.linspace(0, TAU, n + 1)[:-1] + turn:
        c, s = np.cos(q), np.sin(q)
        d.line((x + a * c, y + a * s, x + b * c, y + b * s), 1 - ink, w + 4)
        d.line((x + a * c, y + a * s, x + b * c, y + b * s), ink, w)


def fat(mask, by):
    """A mask that reaches that many dots further."""
    for _ in range(by):
        p = np.pad(mask, 1)
        mask = p[1:-1, 1:-1] | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
    return mask


@functools.lru_cache(4)
def _fingers(tall):
    """The engraved hand that holds the notices, without anything in it: (ink, mask), and where the tips of its fingers are."""
    im, hole = engraved._hand()
    box = hole.getbbox()
    k = tall / (box[3] - box[1])
    size = round((box[2] - box[0]) * k), tall
    white = np.asarray(im.crop(box).resize(size, Image.LANCZOS)) / 255.
    mask = np.asarray(hole.crop(box).resize(size, Image.BOX)) > 128
    ink, mask = np.pad(atkinson(np.where(mask, white, 1.)), 4, constant_values=True), np.pad(mask, 4)
    big = fat(mask, 2)
    return (ink & mask | big & ~mask, big), (round((engraved.HAND[0][0] + engraved.OFF[0] - box[0]) * k) + 4, round((engraved.HAND[0][1] + engraved.OFF[1] - box[1]) * k) + 4)


def fingers(f, x, y, tall=150, turn=0):
    """It comes in from the right, holding on to something at x, y. turn: degrees clockwise, about what it's holding."""
    pic, (tx, ty) = _fingers(tall)
    u, v, a = pic[0].shape[1] / 2 - tx, pic[0].shape[0] / 2 - ty, np.radians(turn)
    p, w, h = turned(pic, -turn)
    art.stamp(f, p, round(x + u * np.cos(a) - v * np.sin(a) - w), round(y + u * np.sin(a) + v * np.cos(a) - h))


def spot(ellipse):
    return shape(ellipse, "ellipse")


def round_(x, y, r):
    return spot((x - r, y - r, x + r, y + r))


# -- somebody lives there -------------------------------------------------------------


@egg(PLANTS + 3)
def flag(s, f, t):
    f[:] = s.bare
    plant(f, t, (CX, CY), R, s.side)


@egg(9.5)
def moof(s, f, t):
    """The dogcow goes for a walk."""
    k = go(t, 0, STEP)
    a = -165 + 165 * min(max(t - 1, 0) / 3, 1) + 165 * min(max(t - 5.7, 0) / 2.7, 1)
    walking = 1 < t < 4 or 5.7 < t < 8.4
    at = CX, CY + (215 - CY) * k, R + (110 - R) * k
    pic = art.cairo("z", 3)
    if 1 < t < 8.4:
        stand(f, tuple(p[:, ::-1] for p in pic), at, a, 9 * abs(np.sin(t * 9)) if walking else 0)
    at = s.back(f, t, "moof")
    if 4.2 < t < 5.6:
        with pen(f) as d:
            says(d, 390, 40, "Moof!", (300, 62), 36)


@egg(10.5)
def landlord(s, f, t):
    """Somebody looks out, and then puts a sign up."""
    k = go(t, 0, STEP) * (1 - go(t, 9.6, 10.5))
    at = CX + (150 - CX) * k, CY + (235 - CY) * k, R + (125 - R) * k
    up = there(t, 1.1, 3, .5) + there(t, 3.7, 8, .5)
    sign, look = t > 3.7, np.sin((t - 1.7) * 4) if t < 3 else 0
    plant_ = go(t, 4.6, 5)
    with pen(f) as d:
        if up > 0:
            b = on(d, at, 14, 1.25)
            fellow(b, t, up, (-17, 6), (30, 30) if sign and t < 5.4 else (24, 46 + 6 * np.sin(t * 9)) if 6.2 < t < 7.4 else (17, 6), look, wide=t < 3)
        if sign and t < 9.7:
            sway = 3 * np.sin((t - 5) * 8) * np.exp(-max(t - 5, 0)) if t > 5 else 0
            b = Brush(d, 200 + 38 * plant_, 150 + 150 * (1 - go(t, 3.7, 4.2)) + 200 * go(t, 9.1, 9.7), 5 + sway)
            b.line([(4, 0), (4, 60)], 7)
            b.box(-14, 32, 238, 134); b.box(-8, 38, 232, 128, 1, 0)
            p = b.at(112, 124)
            face = font(36, "New York", "bold")
            if t < 6 or int(t * 5) % 4:                     # the "No" doesn't always light up
                words(d, p[0], p[1] + 4, "No", face, 0, .5)
            words(d, p[0], p[1] + 44, "Vacancy", face, 0, .5)
    s.back(f, t, "landlord", 150, 235, 125)


@egg(11)
def laundry(s, f, t):
    at = s.back(f, t, "laundry", CX, 262, 120)
    up = there(t, 1, 10, .6)
    if up <= 0:
        return
    with pen(f) as d:
        poles = [on(d, at, a) for a in (-62, 62)]
        for b in poles:
            b.line([(0, -4), (0, 118 * up)], 5)
        (x0, y0), (x1, y1) = (b.at(0, 112 * up) for b in poles)
        rope = lambda q: (x0 + (x1 - x0) * q, y0 + (y1 - y0) * q + 26 * 4 * q * (1 - q))
        for ink, wide in ((0, 6), (1, 2)):
            d.line([rope(q) for q in np.linspace(0, 1, 25)], ink, wide)
        for k, (kind, q) in enumerate((("sock", .1), ("shorts", .29), ("sweater", .56), ("sock", .82), ("sock", .92))):
            come = go(t, 1.9 + k * .75, 2.3 + k * .75)
            if come <= 0 or t > 9.6:
                continue
            x, y = rope(q)
            b = Brush(d, x, y - 60 * (1 - come), 7 * np.sin(t * 2.2 + k), 1.35)
            if kind == "sock":
                b.blob([(-7, 2), (7, 2), (7, -26), (20, -34), (18, -42), (2, -41), (-7, -30)]); b.line([(-6, -4), (6, -4)], 2, 0, 0); b.line([(-6, -9), (6, -9)], 2, 0, 0)
            elif kind == "shorts":
                b.blob([(-19, 2), (19, 2), (25, -36), (4, -36), (0, -16), (-4, -36), (-25, -36)])
                for u, v in ((-13, -8), (0, -7), (12, -10), (-15, -24), (15, -25)):
                    star(b, u, v, 5, 0, 0)
            else:                                           # it has three arms, as they must
                b.blob([(-15, 2), (15, 2), (38, -14), (31, -25), (17, -15), (17, -25), (38, -40), (30, -51), (17, -38), (17, -58), (-17, -58), (-17, -18), (-28, -34), (-38, -27)])
                b.arc(0, 2, 8, 6, 180, 360, 2, 0)
                for v in (-24, -30, -44, -50):
                    b.line([(-15, v), (15, v)], 2, 0, 0)
            b.line([(-6, 6), (-6, -3)], 3); b.line([(6, 6), (6, -3)], 3)
        for a, look in ((-34, 1), (36, -1)):
            b = on(d, at, a, 1, 1)
            fellow(b, t, 1, (-20, 34 + 8 * np.sin(t * 5)), (20, 34 + 8 * np.cos(t * 5)), look, True)


@egg(10)
def lights(s, f, t):
    """Everybody's home. Then it's bedtime."""
    dark = there(t, 0, 10, 1.2)
    if dark <= 0:
        f[:] = s.bare
        return
    s.orb(f, lit=0, dim=1 - dark)
    if dark < .9:
        return
    rng = np.random.default_rng(9)
    spots = [(x, y) for y in range(40, 310, 30) for x in range(110, 410, 26) if np.hypot(x - CX, y - CY) < 138 and rng.random() < .6]
    when, off = rng.uniform(1.4, 5, len(spots)), rng.uniform(6.2, 8, len(spots))
    last = min(range(len(spots)), key=lambda k: abs(spots[k][0] - 300) + abs(spots[k][1] - 160))
    when[last], off[last] = 1.3, 8.7
    with pen(f) as d:
        for k, (x, y) in enumerate(spots):
            if when[k] < t < off[k]:
                d.rectangle((x - 7, y - 10, x + 7, y + 10), 1); d.line((x, y - 10, x, y + 10), 0); d.line((x - 7, y - 1, x + 7, y - 1), 0)
                if k == last and 5.6 < t:                   # somebody comes to the window, last of all
                    d.ellipse((x - 5, y - 2, x + 5, y + 10), 0)
        for q in np.linspace(0, TAU, 90)[:-1]:              # where the moon is, meanwhile
            d.point((CX + R * np.cos(q), CY + R * np.sin(q)), 1)


@egg(11)
def fishing(s, f, t):
    at = s.back(f, t, "fishing", 340, 225, 125)
    if not 1 < t < 10.1:
        return
    pull, tug = go(t, 5.6, 8), (4 < t < 5.6) * np.sin(t * 28)
    with pen(f) as d:
        b = on(d, at, -28, 1.25, -1)
        cast = go(t, 1.4, 2.2)
        tip = (62, 74 - 12 * (4 < t < 5.6) + 2 * tug + 18 * pull)
        fellow(b, t, 1, (12, 24), (20, 28), .8, True, wide=4 < t < 6)
        b.line([(10, 22), (30, 40), tip], 3)
        x, y = b.at(*tip)
        deep = 40 + (150 * cast) - 128 * pull
        sx, sy = x + 7 * np.sin(t * 2) + 3 * tug, y + deep
        d.line((x, y, sx, sy - 18), 1, 1)
        if t > 3.6:                                         # it's a star that bites
            star(Brush(d, sx, sy, 14 * np.sin(t * (14 if t < 8 else 3))), 0, 0, 24 if t < 8 else 24 + 3 * np.sin(t * 9))
        else:
            d.arc((sx - 6, sy - 20, sx + 4, sy - 8), 0, 200, 1, 2)
        if t < 3.6 and t > 2.6:                             # here it comes
            q = go(t, 2.6, 3.6)
            star(Brush(d, 20 + (sx - 20) * q, H + 20 + (sy - H - 20) * q, 90 * q), 0, 0, 24)
        if 8 < t < 10:
            says(d, 400, 42, "Got one!", b.at(-20, 46), 36)


# -- the moon isn't what you think -----------------------------------------------------


@egg(11)
def cheese(s, f, t):
    """A mouse has heard about it."""
    at = s.back(f, t, "cheese", 200, CY, 140)
    bites = [(2.6, 338, 150, 34), (4.5, 322, 196, 36), (6.3, 306, 118, 36)]
    heal = 1 - go(t, 9.2, 10)
    for when, x, y, r in bites:
        if t > when and heal > 0:
            for a in (-60, -20, 20, 60):                    # each tooth
                hole = round_(x - (r - 14) * np.cos(np.radians(a)), y + (r - 4) * np.sin(np.radians(a)), 17 * heal) | round_(x + 6, y, r * heal)
                f[hole] = s.sky[hole]
    near = there(t, 1.1, 8.7, .9)
    if near <= 0:
        return
    gap = min((abs(t - when) for when, *_ in bites))
    _, x, y, _ = min(bites, key=lambda b: abs(t - b[0]))
    x, y = 400 + 190 * (1 - near) - 34 * (1 - ease(gap / .5)), y + (170 - y) * ease(gap / .9)
    chew = 5 * abs(np.sin(t * 11)) * (t > 2.7 and gap > .3 and t < 8)
    with pen(f) as d:
        b = Brush(d, x, y, 0, 1.15)
        b.oval(80, -100, 74, 86); b.oval(48, 62, 34, 36); b.oval(48, 60, 22, 25, 0, 0)
        b.oval(98, 54, 36, 38); b.oval(98, 52, 24, 27, 0, 0)
        b.soft([(-54, -8), (-20, 26), (30, 48), (92, 40), (112, -4), (90, -44), (30, -46 - chew), (-24, -26 - chew)])
        b.box(-28, -36 - chew * .3, -17, -18); b.oval(-52, -4, 10, 9, 0, 1)
        b.oval(8, 18, 7, 9, 0, 0); b.oval(6, 21, 2.5, 3, 1, 0)
        b.arc(-14, -14, 26, 10, 190, 320, 2, 0)
        for v in (-2, -10, -18):
            b.line([(-26, -10 + v * .2), (-72, 10 + v * 2)], 1, 1, 1)
        if 7 < t < 8.3:
            says(d, 150, 60, "Needs a\ncracker.", (x - 50, y - 6), 36)


@egg(10)
def hatch(s, f, t):
    """It's an egg."""
    long = 10
    full = there(t, 0, long, .8)
    g = f.copy()
    disc = s.orb(g, lit=full, still=full >= 1)
    rng = np.random.default_rng(4)
    xs = np.linspace(CX - R - 4, CX + R + 4, 19)
    ys = CY + 14 + np.where(np.arange(19) % 2, 13, -13) + rng.uniform(-7, 7, 19)
    rock = 4 * np.sin(t * 40) * (1 < t < 1.4 or 1.9 < t < 2.4)
    open_ = round(62 * go(t, 3, 3.9) * (1 - go(t, 7.6, 8)))
    level = np.interp(np.arange(W), xs, ys)[None, :]
    top = _Y < level
    if not open_:
        f[:] = np.roll(g, round(rock), 1) if rock else g
    else:                                                   # what's in there
        gap = disc & (_Y > level - open_) & (_Y < level + open_)
        f[gap] = False
        with pen(inside := black()) as d:
            look, wide = 34 * np.sin((t - 4.2) * 1.9) * (t > 4.2), 46 * go(t, 3.4, 4) * (1 - there(t, 5.5, 5.75, .1)) + 1
            b = Brush(d, CX, CY + 14)
            b.oval(0, 0, 96, wide)
            if wide > 12:
                b.oval(look, 0, min(33, wide), min(33, wide), 0, 0); b.oval(look, 0, min(26, wide * .8), min(26, wide * .8), 1, 0)
                b.oval(look, 0, 15, min(20, wide * .7), 0, 0); b.oval(look + 6, 8, 5, 6, 1, 0)
        f[gap] = inside[gap]
        for part, way in ((top, -1), (~top, 1)):
            m = np.roll(disc & part, way * open_, 0)
            m[(slice(-open_, None) if way < 0 else slice(0, open_))] = False
            f[m] = np.roll(g, way * open_, 0)[m]
    crack = go(t, 1, 2.8) * (1 - go(t, 8.4, 9))
    if crack > 0:
        n = max(round(crack * 19), 2)
        with pen(f) as d:
            for way in (-1, 1) if open_ else (0,):
                d.line([(x + rock, y + way * open_) for x, y in zip(xs[1:-1][:n], ys[1:-1])], 0, 4)
                if not open_ and t > 2:
                    for k in range(3, min(n, 17), 3):
                        d.line((xs[k], ys[k], xs[k] + 9, ys[k] + (24 if k % 2 else -24)), 0, 3)


@egg(9)
def lamp(s, f, t):
    """Somebody's found the chain."""
    pulls = 2.9, 5.7
    down = sum(16 * there(t, p - .35, p + .3, .3) for p in pulls)
    dim = .07 if pulls[0] < t < pulls[1] else 1
    x, y, r = s.back(f, t, "lamp", 250, 128, 118, **(dict(dim=dim, still=True) if 1 < t < 8 else {}))
    out = there(t, .8, 8.2, .6)
    if out <= 0:
        return
    with pen(f) as d:
        if dim < 1:
            d.ellipse((x - r, y - r, x + r, y + r), None, 1)
        end = y + r + 58 * out + down
        for v in np.arange(y + r + 4, end, 9):
            d.ellipse((x - 3, v - 3, x + 3, v + 3), 1)
        Brush(d, x, end + 6).oval(0, 0, 7, 11)
        for p in pulls:
            if p < t < p + .8:
                says(d, 440, 60, "Click.", None, 36)
        if dim == 1 and pulls[1] < t < pulls[1] + .5:
            burst(d, x, y, r + 8, r + 34, 16)
    reach = there(t, 1.4, 7.2, .9)
    if reach > 0:
        fingers(f, x + 4 + 300 * (1 - reach), end + 6 + 40 * (1 - reach))


FACE = [(-56, 44), (56, 44)]                                # its eyes


def face(b, wink=0., mouth="smile", hurt=False, look=0.):
    """The man in the moon, on a Brush at the middle of it."""
    for k, (u, v) in enumerate(FACE):
        if k and (wink > .5 or hurt):
            b.arc(u, v - 8, 24, 13, 20, 160, 8, 0)
            continue
        b.oval(u, v, 19, 27, 0, 0); b.oval(u + 6 + look * 5, v + 9, 6, 8, 1, 0)
        b.arc(u, v + 26, 27, 14, 35, 145, 7, 0) if not hurt else b.line([(u - 24, v + 46), (u + 20, v + 32)], 7, 0, 0)
    b.arc(0, -4, 15, 11, 190, 350, 6, 0)
    if mouth == "smile":
        b.arc(0, -22, 66, 48, 200, 340, 9, 0)
        for side in (-1, 1):
            b.arc(side * 68, -34, 13, 13, 90 + side * 10, 90 + side * 10 - side * 120, 5, 0)
    elif mouth == "ow":
        b.oval(0, -68, 27, 24, 0, 0)
    else:
        b.arc(0, -98, 48, 32, 25, 155, 9, 0)


def fade(f, g, k):
    """Go from one picture to the other, by dots."""
    if k > 0:
        m = pattern(min(round(k * 16) / 16, 1.)) if k < 1 else np.ones((H, W), bool)
        f[m] = g[m]


@egg(8)
def wink(s, f, t):
    k = there(t, 0, 8, 1)
    if k <= 0:
        f[:] = s.bare
        return
    s.orb(f, lit=k, still=k >= 1)
    g = f.copy()
    with pen(g) as d:
        shut = 3.6 < t < 4.5
        face(Brush(d, CX, CY, 0, 1.15), 1 if shut else 0, look=np.sin(t * 1.5) if t < 3.3 else 0)
        if shut:
            b = Brush(d, CX + 118, CY - 92, 40 * (t - 3.6))
            size = 26 * np.sin(np.pi * (t - 3.6) / .9)
            b.blob([(size * (1 if q % 2 == 0 else .2) * np.cos(q * np.pi / 4), size * (1 if q % 2 == 0 else .2) * np.sin(q * np.pi / 4)) for q in range(8)])
    fade(f, g, there(t, .8, 7.2, 1))


@egg(11)
def disco(s, f, t):
    k = there(t, 0, 11, .9)
    if k <= 0:
        f[:] = s.bare
        return
    cy, r = CY + 14 * k, R - 40 * k
    s.orb(f, CX, cy, r, lit=k, still=k >= 1)
    far = np.hypot(_X - CX, _Y - cy)
    x, y = np.clip((_X - CX) / r, -1, 1), np.clip((_Y - cy) / r, -1, 1)
    z = np.sqrt(np.clip(1 - x * x - y * y, 0, 1))
    row = np.floor(np.degrees(np.arcsin(y)) / 15)
    around = np.cos(np.radians(row * 15 + 7.5))
    wide = np.maximum(np.round(24 * around), 5)
    lon = (np.arctan2(x, z) / TAU + t * .07) * wide
    col = np.floor(lon)
    sparkle = np.modf(np.abs(np.sin(row * 12.9898 + (col % wide) * 78.233)) * 43758.5)[0]
    shine = .08 + .75 * sparkle ** 1.5 + .7 * ((np.sin(t * 5 + sparkle * 40)) > .86)
    seam = (np.abs(lon - np.round(lon)) * r * TAU / wide * np.maximum(z / np.maximum(np.sqrt(x * x + z * z), .01), .1) < 1.3) | (np.modf(np.degrees(np.arcsin(y)) / 15 + 20)[0] < .09)
    ball = bayer(np.clip(shine, 0, 1)) & ~seam
    turnover = there(t, 1, 10, 1.4)
    m = (far < r) & (sparkle < turnover * 1.01) if turnover > 0 else far < 0
    f[m] = ball[m]
    if turnover > .5:
        rng, lit = np.random.default_rng(5), black()
        with pen(lit) as d:
            d.line((CX, 0, CX, cy - r), 1, 3)
            for a, rad, size in zip(rng.uniform(0, TAU, 46), rng.uniform(150, 330, 46), rng.uniform(6, 12, 46)):
                q = a + t * .55
                px, py = CX + rad * np.cos(q), cy + rad * .62 * np.sin(q)
                d.ellipse((px - size, py - size * .6, px + size, py + size * .6), 1)
        f |= lit & (far > r + 3)


@egg(11.5)
def balloon(s, f, t):
    """It was only tied with a knot."""
    path = [(CX, 160), (380, 70), (440, 250), (250, 300), (70, 220), (110, 60), (300, 50), (330, 190), (180, 230), (90, 120), (250, 90), (400, 170), (CX, 284)]
    if t < 1.8:
        k = go(t, 0, STEP)
        x, y, r, turn = CX, CY + (160 - CY) * k, R + (110 - R) * k, 0
        s.orb(f, x, y, r, lit=k, still=k >= 1)
    elif t < 5.4:                                           # there it goes
        q = (t - 1.8) / 3.6
        p, n = np.array(path, float), len(path) - 1
        i = min(int(q * n), n - 1)
        u = q * n - i
        a, b, c, e = p[max(i - 1, 0)], p[i], p[i + 1], p[min(i + 2, n)]
        spot_ = lambda u: .5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - e) * u ** 2 + (3 * b - a - 3 * c + e) * u ** 3)
        (x, y), way = spot_(u), spot_(min(u + .05, 1.05)) - spot_(u)
        r, turn = 110 - 92 * q ** .8, np.degrees(np.arctan2(way[0], -way[1]))
        s.orb(f, x, y, r, turn=turn, tall=1 + .06 * np.sin(t * 40))
    else:                                                   # and somebody has to blow it up again
        pumps = sum(go(t, a, a + .4) for a in (6.6, 7.4, 8.2, 9)) / 4
        r, turn = 18 + 82 * pumps, 0
        x, y = CX, min(300 - r * .9, 310)
        end = go(t, 10.2, 11.5)
        x, y, r = CX, y + (CY - y) * end, r + (R - r) * end
        s.orb(f, x, y, r, lit=1 - end)
    with pen(f) as d:
        b = Brush(d, x, y, turn)
        if t < 10.2:
            loose = t > 1.5
            b.blob([(-4, -r + 2), (4, -r + 2), (10 if loose else 7, -r - 11), (-10 if loose else -7, -r - 11)])
            if 1 < t < 1.5:
                burst(d, x, y + r + 8, 16, 26, 7)
        if 1.8 < t < 5.3:
            for k in range(5):
                q = (t * 5 + k / 5) % 1
                b.oval((k - 2) * 7 * q, -r - 16 - 44 * q, 3 + 5 * q, None, 1, 1)
        if 5.6 < t < 10.4:
            up = there(t, 5.6, 10.4, .5)
            stroke = np.mean([abs(np.sin((t - 6.6) / .8 * np.pi))]) if 6.6 < t < 9.6 else 1
            p = Brush(d, 420, 322 + 130 * (1 - up))
            p.line([(-14, 4), (-60, 0), (-120, 6 - 130 * (1 - up)), (CX - 420, 18)], 3)
            p.box(-14, 0, 14, 46); p.box(-24, -6, 24, 2); p.line([(0, 46), (0, 60 + 26 * stroke)], 4); p.line([(-14, 60 + 26 * stroke), (14, 60 + 26 * stroke)], 6)
            m = Brush(d, 466, 322 + 130 * (1 - up), 0, 1.35)
            fellow(m, t, 1, (-26, 46 + 19 * stroke), (-20, 44 + 19 * stroke), -1, True)


@egg(9)
def yoyo(s, f, t):
    k = there(t, 0, 9, .8)
    if k <= 0:
        f[:] = s.bare
        return
    drop = lambda a: go(t, a, a + .7) ** 1.3
    if t < 5.2:
        low = drop(1.5) * (1 - go(t, 4.2, 4.9))
    else:
        low = drop(5.3) * (1 - go(t, 6.3, 6.9))
    r = R - 104 * k
    x, y = CX + 30 * np.sin(t * 1.6) * low * k, CY + (134 + 146 * low - CY) * k
    hx, hy = CX, 62 - 60 * (1 - k) + 9 * there(t, 1.3, 1.8, .2) - 9 * there(t, 4, 4.5, .2)
    with pen(f) as d:
        if k > .6:
            d.line((hx, hy, x, y), 1, 3)
    spin = 900 * (t - 1.5) * (1.5 < t < 7) if k >= 1 else 0
    s.orb(f, x, y, r, lit=k, turn=spin % 360)
    with pen(f) as d:
        if k > .6:
            b = Brush(d, x, y, spin)
            b.oval(0, 0, 13, 13); b.oval(0, 0, 6, 6, 0, 0); b.line([(0, 0), (r - 6, 0)], 2, 0, 0)
    if k > .6:                                              # from above, by its string
        fingers(f, hx, hy - 200 * (1 - k), 150, -40)


# -- passing by -----------------------------------------------------------------------


def cow(b, t):
    """Going right, in the middle of a jump."""
    kick = 7 * np.sin(t * 9)
    b.line([(-44, 14), (-62, 26 + kick), (-72, 16 + kick)], 3); b.oval(-73, 14 + kick, 5, 6)
    for u, k in ((-34, -20), (-26, -14), (28, 20), (36, 26)):
        b.line([(u, -8), (u + k * .7, -26), (u + k * 1.3, -34 - k * .15 * np.sin(t * 9))], 8); b.line([(u + k * 1.2, -34), (u + k * 1.4, -36)], 8, 0, 1)
    b.soft([(-46, 14), (-40, 22), (0, 19), (36, 24), (46, 12), (42, -10), (20, -18), (-24, -16), (-42, -12)])
    b.oval(-12, -19, 11, 7)
    b.soft([(34, 20), (46, 36), (56, 40), (66, 34), (80, 20), (76, 11), (62, 12), (48, 2)])
    b.line([(50, 38), (46, 48)], 3); b.line([(58, 40), (60, 50)], 3); b.oval(44, 34, 9, 4, 1, 2, 20)
    b.oval(77, 15, 6, 7, 1, 1); b.oval(79, 16, 1.5, 2, 0, 0); b.oval(60, 30, 2.6, 3.4, 0, 0)
    for u, v, a, c, tilt in ((-26, 8, 13, 9, 20), (4, 4, 11, 10, 0), (28, 12, 9, 7, 40), (-2, -11, 8, 4, 0)):
        b.oval(u, v, a, c, 0, 0, tilt)


@egg(10)
def nursery(s, f, t):
    """Hey diddle diddle."""
    at = s.back(f, t, "nursery", CX, 250, 82)
    q = (t - 1.6) / 3.4
    with pen(f) as d:
        if 0 < q < 1:
            b = Brush(d, -90 + 692 * q, 250 - 176 * (1 - (2 * q - 1) ** 2), -34 + 68 * q, 1.15)
            cow(b, t)
        k = (t - 4.4) / 4.4
        if 0 < k < 1:                                       # the dish ran away with the spoon
            x, hop = -60 + 640 * k, 9 * abs(np.sin(t * 11))
            run = 11 * np.sin(t * 11)
            for u, tall, w in ((0, 0, 0), (-62, 0, 0)):
                b = Brush(d, x + u, 334 - hop * (1 if u else .7), 7)
                b.line([(-6, 24), (-8 - run, 2), (-2 - run, 1)], 4); b.line([(6, 24), (6 + run, 2), (12 + run, 1)], 4)
                if u:
                    b.line([(0, 22), (0, 62)], 8); b.oval(0, 78, 15, 21); v = 78
                else:
                    b.oval(0, 52, 34, 34); b.arc(0, 52, 25, 25, 0, 360, 2, 0); v = 54
                    b.line([(-32, 46), (-50, 42)], 4)
                b.oval(3, v + 6, 2.6, 4, 0, 0); b.oval(12, v + 6, 2.6, 4, 0, 0); b.arc(7, v - 1, 8, 7, 200, 340, 2, 0)
    if 1.4 < t < 8.6:                                       # the little dog laughed
        pic = art.cairo("z", 2)
        up = there(t, 1.4, 8.6, .4)
        art.stamp(f, tuple(p for p in pic), 446, round(338 - pic[0].shape[0] * up - 6 * abs(np.sin(t * 12)) * (3 < t < 5)))
        if 3.2 < t < 4.8:
            with pen(f) as d:
                says(d, 424, 232, "Moof!", (464, 292), 36)


def shell(b):
    """Georges M\u00e9li\u00e8s's rocket of 1902, going right, its nose at 0, 0."""
    b.blob([(4, 0), (-8, 17), (-30, 25), (-92, 25), (-92, -25), (-30, -25), (-8, -17)])
    for u in (-32, -82):
        b.line([(u, 24), (u, -24)], 3, 0, 0)
    b.oval(-57, 5, 11, 11, 0, 0); b.oval(-57, 5, 6, 6, 1, 0)
    b.blob([(-92, 20), (-106, 28), (-106, -28), (-92, -20)])


@egg(11)
def melies(s, f, t):
    """A trip to the moon, 1902."""
    k = there(t, 0, 11, 1)
    if k <= 0:
        f[:] = s.bare
        return
    hit = 3.4
    shake = 7 * np.sin(t * 45) * np.exp(-3 * (t - hit)) if t > hit else 0
    s.orb(f, CX + shake, CY, lit=k, still=k >= 1 and abs(shake) < .5)
    g = f.copy()
    eye = CX + 56 * 1.1 + shake, CY - 44 * 1.1
    with pen(g) as d:
        face(Brush(d, CX + shake, CY, 0, 1.1), mouth="smile" if t < hit - .5 else "ow" if t < hit + 2.4 else "frown", hurt=t > hit, look=1 if t < hit else 0)
    fade(f, g, there(t, .7, 10, 1))
    with pen(f) as d:
        if t > 1.6:
            if t < hit:
                q = ((t - 1.6) / (hit - 1.6)) ** 1.6
                shell(Brush(d, 640 + (eye[0] - 640) * q, -20 + (eye[1] + 20) * q, 152, 1.9 - .8 * q))
            elif t < 8.6:
                shell(Brush(d, *eye, 152, 1.1))
                for a in range(2):                          # it does water a little
                    v = (t * .6 + a / 2) % 1
                    if t > hit + 1:
                        Brush(d, eye[0] - 14 - 8 * a, eye[1] + 20 + 90 * v).oval(0, 0, 5, 8)
            elif t < 9.6:
                q = t - 8.6
                shell(Brush(d, eye[0] + 60 * q, eye[1] + 420 * q * q, 152 - 90 * q, 1.1))
            if hit < t < hit + .35:
                burst(d, *eye, 34, 70, 11, 5)
            if hit + .5 < t < hit + 2.2:
                says(d, 70, 60, "Ow.", (190, 200), 48)


@egg(8.5)
def bicycle(s, f, t):
    """Somebody has to be home by supper."""
    k = there(t, 0, 8.5, .9)
    if k <= 0:
        f[:] = s.bare
        return
    s.orb(f, lit=k, still=k >= 1)
    q = (t - 1.2) / 6
    if not 0 < q < 1:
        return
    with pen(f) as d:
        b = Brush(d, -70 + 660 * q, 262 - 150 * q - 24 * np.sin(np.pi * q), -13 + 3 * np.sin(t * 2), 1.25)
        for u in (-32, 32):
            b.oval(u, 0, 21, 21, 0, 2)
            b.oval(u, 0, 17, 17, 1, 0)
            for a in range(3):
                x, y = 17 * np.cos(a * np.pi / 3 - t * 5), 17 * np.sin(a * np.pi / 3 - t * 5)
                b.line([(u - x, -y), (u + x, y)], 1, 0, 0)
        turn = -t * 5
        px, py = 7 * np.cos(turn), 7 * np.sin(turn)
        for pts in ([(-32, 0), (-12, 26), (20, 28), (0, 0), (-32, 0)], [(-12, 26), (0, 0)], [(32, 0), (20, 28), (18, 38), (26, 40)], [(-15, 32), (-12, 26)]):
            b.line(pts, 4, 0, 1)
        b.line([(-14, 34), (6 + px * .5, 24), (px, py - 1)], 8, 0, 1)                   # whose legs those are
        b.blob([(-22, 32), (-8, 32), (10, 60), (-4, 66)], 0); b.line([(4, 58), (14, 46), (25, 41)], 6, 0, 1)
        b.soft([(-10, 62), (-4, 80), (8, 86), (17, 76), (12, 62)], 0)                       # and the hood
        b.blob([(28, 36), (50, 36), (54, 54), (26, 54)], 0)
        b.oval(41, 64, 12, 10, 0, 1); b.line([(35, 72), (31, 82)], 2, 0, 1); b.line([(46, 72), (51, 81)], 2, 0, 1)
        b.oval(45, 64, 3.4, 4.6, 1, 0); b.oval(37, 64, 2.6, 4.2, 1, 0)


@egg(10)
def witch(s, f, t):
    """She didn't see it."""
    k = there(t, 0, 10, .9)
    if k <= 0:
        f[:] = s.bare
        return
    hit = 2.9
    s.orb(f, CX + 9 * np.sin(t * 40) * np.exp(-5 * (t - hit)) * (t > hit), lit=k, still=k >= 1 and not hit < t < hit + 1)
    if not 1.2 < t < 9.4:
        return
    slide = max(t - hit - .9, 0)
    y = 118 + 9 * slide + 13 * slide ** 2
    with pen(f) as d:
        if t < hit:
            q = (t - 1.2) / (hit - 1.2)
            b = Brush(d, -90 + 300 * q, 150 - 36 * np.sin(np.pi * q), -4, 1.25)
            b.line([(-62, -4), (52, 2)], 4, 0); b.blob([(-58, 2), (-92, 9), (-88, -4), (-92, -16), (-58, -8)], 0)
            b.blob([(-22, 2), (14, 2), (12, 34), (-2, 40), (-26, 24 + 5 * np.sin(t * 12)), (-54, 26 + 7 * np.sin(t * 12)), (-34, 10)], 0)
            b.line([(8, 30), (26, 20), (34, 4)], 6, 0); b.line([(4, 2), (14, -14), (22, -15)], 5, 0)
            b.oval(12, 46, 10, 10, 0); b.line([(20, 46), (28, 43)], 4, 0, 1)
            b.line([(-8, 50), (30, 56)], 5, 0); b.blob([(0, 54), (22, 57), (0, 84), (-10, 82)], 0)
            return
        if slide:                                           # a streak where she was
            d.line((CX - 24, 128, CX - 24, y), 0, 3); d.line((CX + 24, 128, CX + 24, y), 0, 3)
        b = Brush(d, CX, y, 5 * np.sin(t * 7) * (slide > 0), 1.35)
        b.blob([(-30, 22), (30, 22), (20, -10), (38, -44), (0, -34), (-38, -44), (-20, -10)], 0)
        for side in (-1, 1):
            b.line([(side * 16, 14), (side * 46, 30), (side * 50, 44)], 7, 0); b.line([(side * 14, -36), (side * 26, -58), (side * 38, -58)], 6, 0)
        b.oval(0, 30, 13, 13, 0)
        fall = 24 * min(slide, 1)
        b.line([(-26, 42 + fall), (26, 42 + fall)], 6, 0); b.blob([(-13, 44 + fall), (13, 44 + fall), (3, 78 + fall)], 0)
        b.line([(-60, -4 - 30 * slide), (-52, -86 - 30 * slide)], 4, 0); b.blob([(-54, -76 - 30 * slide), (-62, -108 - 30 * slide), (-40, -108 - 30 * slide), (-49, -76 - 30 * slide)], 0)
        if t < hit + .5:
            burst(d, CX, 118, 74, 112, 12, 6, 0)
        if hit + 1.1 < t < hit + 3:
            says(d, 440, 50, "Squeak.", None, 36)


@functools.lru_cache(1)
def _toasters():
    from scenes.toasters import Toasters
    made = Toasters()
    return made.wings, made.toast


@egg(11.5)
def toaster(s, f, t):
    """One of them has lost the others."""
    wings, toast = _toasters()
    flap = lambda n: wings[[0, 1, 2, 3, 3, 2, 1, 0][int(t * 11 + n) % 8]]
    k = go(t, 0, STEP) * (1 - go(t, 10.6, 11.5))
    at = CX + (140 - CX) * k, CY + (282 - CY) * k, R + (112 - R) * k
    up = there(t, 3.4, 9, .5)
    with pen(f) as d:
        if up > 0:
            point = t > 6.2
            fellow(on(d, at, 4, 1.3), t, up, (-34, 40 + 3 * np.sin(t * 8)) if point else (-17, 6), (17, 6), 1 if t < 6.2 else -.6)
    s.back(f, t, "toaster", 140, 282, 112)
    for n, (x, y, bread) in enumerate(((560, -60, 0), (640, 60, 0), (690, -40, 1), (740, 130, 0), (600, -170, 1), (780, 10, 0))):
        q = (t - .8) * 230
        art.stamp(f, toast if bread else flap(n * 3), round(x - q), round(y + q * .62))
    x, y = 570 - 236 * go(t, 2, 3.8), -90 + 212 * go(t, 2, 3.8)
    away = max(t - 8.3, 0)
    if t > 2:
        art.stamp(f, art.bigger(flap(0)), round(x - 500 * away ** 1.6), round(y + 6 * np.sin(t * 5) - 130 * away ** 1.6))
    with pen(f) as d:
        if 4 < t < 6.1:
            says(d, 376, 40, "Which way\nto Cleveland?", (390, 128), 36)
        if 6.3 < t < 8.3:
            says(d, 130, 32, "Left at Mars.", (146, 74), 36)


# -- astronauts ------------------------------------------------------------------------


@egg(12)
def golf(s, f, t):
    """Alan Shepard hit two of them in 1971. "Miles and miles," he said."""
    hit, bonk = 3.2, 7.4
    at = s.back(f, t, "golf", CX, 218, 98)
    if not .9 < t < 11.1:
        return
    tee = 11
    with pen(f) as d:
        down = t > bonk
        fall = go(t, bonk, bonk + .5) * (1 - go(t, bonk + 2.2, bonk + 2.8))
        b = on(d, at, -4, 1.2)
        swing = -150 * there(t, 1.8, hit, .5) if t < hit - .3 else -150 + 300 * go(t, hit - .3, hit + .25)
        swing *= 1 - go(t, 4.6, 5.2)
        b2 = on(d, at, -4 - 4 * fall, 1.2)
        if fall > 0:
            c, n = np.cos(np.radians(-4 + 86 * fall)), 0
            b2 = Brush(d, *b.at(-6 * fall, 6 * fall), -4 + 86 * fall, 1.2)
        q = np.radians(swing)
        grip = (12 + 4 * np.sin(q), 26 + 5 * (1 - np.cos(q)))
        if not down:
            head = grip[0] + 32 * np.sin(q) + 6, grip[1] - 28 * np.cos(q)
            b.line([grip, head], 2); b.line([head, (head[0] + 6 * np.cos(q), head[1] + 6 * np.sin(q))], 5)
        spaceman(b2, grip if not down else (-18, 20), grip if not down else (18, 20))
        if t < hit:
            ball = -4 + tee * 2.2, 3
        else:
            u = min((t - hit) / (bonk - hit), 1)
            ball = 20 + 332 * u, 3 + 50 * np.sin(np.pi * min(u * 1.25, 1)) + 52 * ease((u - .6) / .3)
        if t < bonk:
            o = on(d, at, ball[0], 1, 1, ball[1])
            o.oval(0, 3, 6, 6)
        elif t < bonk + 1:
            u = t - bonk
            Brush(d, at[0] - 30 - 120 * u, at[1] - at[2] - 70 - 90 * u + 200 * u * u).oval(0, 0, 6, 6)
        if bonk < t < bonk + .4:
            burst(d, at[0] - 24, at[1] - at[2] - 60, 14, 34, 9, 4)
        if hit < t < hit + 1.5:
            says(d, 110, 40, "Fore!", (226, 66), 36)
        if bonk + 2.9 < t < 10.9:
            says(d, 410, 60, "Hole\nin one.", (284, 66), 36)


def lander(b, fire=0., t=0):
    """The lunar module, standing at 0, 0."""
    if fire:
        b.blob([(-8, 12), (8, 12), (0, 8 - fire * (20 + 8 * np.sin(t * 50)))], 1, 1)
    for side in (-1, 1):
        b.line([(side * 16, 24), (side * 34, 2)], 3); b.line([(side * 22, 14), (side * 18, 30)], 2); b.line([(side * 28, 1), (side * 40, 1)], 4)
    b.blob([(-7, 16), (7, 16), (11, 6), (-11, 6)])
    b.box(-24, 15, 24, 34); b.line([(-8, 15), (-8, 34)], 1, 0, 0); b.line([(8, 15), (8, 34)], 1, 0, 0)
    b.blob([(-19, 37), (19, 37), (23, 48), (16, 64), (-14, 64), (-22, 50)])
    b.blob([(4, 50), (15, 50), (11, 59), (4, 59)], 0, 0); b.blob([(-4, 50), (-14, 50), (-10, 59), (-4, 59)], 0, 0)
    b.line([(8, 66), (12, 76)], 2); b.arc(14, 80, 9, 7, 170, 330, 3, 1, 1); b.line([(-12, 64), (-12, 74)], 2)


@egg(12.5)
def landing(s, f, t):
    """As it went for most of us, in the arcade."""
    k = there(t, 0, 12.5, 1.1)
    if k <= 0:
        f[:] = s.bare
        return
    r = R + 400 * k
    s.orb(f, CX, CY + (790 - CY) * k, r, lit=k, still=k >= 1)
    if not 1 < t < 11.3:
        return
    fall = min(max(t - 1.2, 0) / 3.8, 1)
    touch = 5.
    v = 250 * (1 - fall) ** 1.15 if t < touch else 58 * max(1 - ((t - touch - .55) / .55) ** 2, 0) if t < touch + 1.1 else 0
    tip = go(t, touch + 1.6, touch + 2.5)
    lean = 14 * np.sin(t * 2.4) * (1 - fall) + (np.sin((t - touch) * 9) * 9 * (touch < t < touch + 1.6)) + 98 * tip
    x = 150 + 130 * min(max(t - 1.2, 0) / 4.9, 1)
    fire = int(t * 4) % 3 > 0 and t < touch - .7
    with pen(f) as d:
        # the ground isn't flat, so it stands a little lower off to the sides
        y = 790 - np.sqrt(560 ** 2 - (x - CX) ** 2)
        lander(Brush(d, x + 44 * tip, y - v - 4 * tip, lean, 1.3), fire, t)
        if touch < t < touch + .3 or touch + 1.1 < t < touch + 1.3 or touch + 2.4 < t < touch + 2.8:
            for side in (-1, 1):
                Brush(d, x + side * 60 + 44 * tip, y - 6).oval(0, 0, 14, 7, 1, 1)
        big = font(24, "Monaco")
        fuel = max(int(400 * (1 - fall * 1.18)), 0)
        if t < 10:
            words(d, 14, 8, f"ALTITUDE {int(v * 4):4}", big); words(d, 14, 38, f"FUEL     {fuel:4}", big)
        if fuel == 0 and t < touch + 3 and int(t * 4) % 2:
            words(d, W - 14, 8, "OUT OF FUEL", big, 1, 1)
        if touch + 3.1 < t < 11.2:
            says(d, 390, 60, "The Eagle\nhas flopped.", (x + 96, y - 50), 36)


def buggy(b, t, wheel=True, moving=True):
    q = t * 9 * moving
    b.line([(-34, 14), (36, 14)], 6); b.line([(-20, 16), (-20, 34), (-28, 44)], 4); b.box(-22, 18, 2, 24)
    b.line([(22, 16), (28, 36)], 3); b.line([(32, 16), (40, 58)], 2); b.arc(41, 62, 12, 9, 150, 340, 3, 1, 1)
    spaceman(Brush(b.d, *b.at(-8, 14), np.degrees(np.arctan2(b.n, b.c)), b.s * .85, b.flip), (18, 30), (26, 28))
    for u in (-28, 30) if wheel else (-28,):
        hub(b, u, 11, q)


def hub(b, u, v, q):
    b.oval(u, v, 13, 13); b.oval(u, v, 9, 9, 0, 0)
    for a in (0, np.pi / 2):
        x, y = 9 * np.cos(a - q), 9 * np.sin(a - q)
        b.line([(u - x, v - y), (u + x, v + y)], 2, 1, 0)


@egg(12)
def rover(s, f, t):
    """No speed limit, one crater."""
    cx, cy, r = at = s.back(f, t, "rover", CX, 232, 112)
    if not 1 < t < 11.1:
        return
    hole = spot((cx - 30, cy - r - 14, cx + 30, cy - r + 14))
    f[hole] = s.sky[hole]
    a = -150 + 128 * min((t - 1) / 2.4, 1)
    if t > 3.4:
        a = -22 + 46 * min((t - 3.4) / .9, 1)
    a += 16 * go(t, 4.3, 5.4)
    jump = 58 * np.sin(np.pi * (t - 3.4) / .9) if 3.4 < t < 4.3 else 0
    lost, gone = t > 4.4, go(t, 9, 11)
    a += 130 * gone
    with pen(f) as d:
        b = on(d, at, a, 1.1, 1, jump)
        if lost:                                            # down in front
            b = Brush(d, b.x, b.y, a + 11, 1.1)
        buggy(b, t, not lost, t < 5.4 or t > 9)
        if lost and t < 8.6:
            u = (t - 4.4)
            away = on(d, at, 40 + 62 * u, 1.1, 1, 26 * abs(np.sin(u * 5)) * np.exp(-u * .8))
            hub(away, 0, 11, t * 14)
        if 4.4 < t < 4.7:
            burst(d, *b.at(30, 8), 16, 32, 8, 4)
        if 6 < t < 8.8:
            says(d, 118, 48, "It's a rental." if t > 7.4 else "Hmm.", b.at(-6, 74), 36)


@egg(12)
def ticket(s, f, t):
    """You can't leave that there."""
    k = go(t, 0, STEP) * (1 - go(t, 11.1, 12))
    at = CX + (190 - CX) * k, CY + (262 - CY) * k, R + (130 - R) * k
    meter = there(t, 1.2, 11, .5)
    up, back = there(t, 2.2, 7.4, .6), there(t, 7.9, 10.9, .5)
    with pen(f) as d:
        if meter > 0:                                       # the meter, and what's parked at it
            m = on(d, at, 14, 1.35)
            m.line([(0, -8), (0, -8 + 64 * meter)], 6); m.blob([(-14, -14 + 66 * meter), (14, -14 + 66 * meter), (14, 6 + 66 * meter), (8, 20 + 66 * meter), (-8, 20 + 66 * meter), (-14, 6 + 66 * meter)])
            m.box(-9, 2 + 66 * meter, 9, 12 + 66 * meter, 0, 0)
            if int(t * 3) % 2:
                m.box(-6, 4 + 66 * meter, 6, 10 + 66 * meter, 1, 0)
            lander(on(d, at, -20, 1.3 * max(meter, .05)))
        if up > 0:
            write = 3.2 < t < 4.8
            walk = 38 - 8 * go(t, 4.8, 5.2) + 8 * go(t, 5.8, 6.4)
            b = on(d, at, walk, 1.3)
            fellow(b, t, up, (-24, 30 + 3 * np.sin(t * 25) * write), (-12, 24) if t < 5.5 else (17, 6), -1)
            b.blob([(-6, 50), (6, 50), (17, 51), (15, 54), (13, 61), (-13, 61), (-15, 54), (-17, 51)], 0, 1) if up > .9 else None                      # his cap
            if t < 5.5:
                b.box(-27, 22, -13, 40); b.line([(-24, 34), (-16, 34)], 1, 0, 0); b.line([(-24, 29), (-16, 29)], 1, 0, 0)
        if back > 0:
            fellow_ = on(d, at, -52, 1.1)
            spaceman(Brush(d, *fellow_.at(0, -70 * (1 - back)), -52, 1.1), (-20, 60 + 4 * np.sin(t * 12)), (20, 60 + 4 * np.cos(t * 12)))
    s.back(f, t, "ticket", 190, 262, 130)
    with pen(f) as d:
        if 5.5 < t < 11:                                    # there it is, on the windshield
            b = on(d, at, -20, 1.3)
            b.box(-2, 36, 18, 62)
            for v in (42, 48, 55):
                b.line([(2, v), (14, v)], 2, 0, 0)
        if 5.6 < t < 7.2:
            says(d, 410, 226, "Two hours\nonly.", on(d, at, 34, 1.3).at(4, 28), 36)
        if 8.6 < t < 10.6:
            says(d, 90, 262, "Houston!", on(d, at, -52, 1.1).at(-8, 28), 36)


# -- Macintosh and New York ------------------------------------------------------------


@egg(10.5)
def bomb(s, f, t):
    """Sorry."""
    if t < 1:
        f[:] = s.bare
        fade(f, s.sky, 0 if t < .5 else (int(t * 20) % 3) / 4)
        return
    came = 8.2
    if t > came:                                            # it starts up again from the top
        f[:] = np.where(_Y < H * (t - came) / 1.2, s.bare, f)
        return
    if t < 1.6:
        return
    im = Image.fromarray(f)
    d = ImageDraw.Draw(im)
    d.fontmode = "1"
    x, y, w, h = 36, 78, 440, 186
    macui.alert(d, w, h, x, y)
    big = font(24)
    for k, row in enumerate(("Sorry, the Moon has", "unexpectedly quit.")):
        d.text((x + 112, y + 26 + k * 32), row, 0, big)
    press = t > 7.6 and int(t * 8) % 2
    for left, text, on_ in ((x + 88, "Resume", False), (x + 276, "Restart", True)):
        box = left, y + 124, left + 136, y + 164
        if on_:
            d.rounded_rectangle((box[0] - 6, box[1] - 6, box[2] + 6, box[3] + 6), 18, 1, 0, 4)
        d.rounded_rectangle(box, 12, 0 if on_ and press else 1, 0, 2)
        d.text((left + 68 - big.getlength(text) / 2, y + 127), text, 1 if on_ and press else 0, big)
    f[:] = np.asarray(im)
    art.stamp(f, art.bigger(art.bomb()), x + 26, y + 26)
    q = go(t, 5.8, 7.3)
    art.stamp(f, art.bigger(art.POINTER), round(250 + 140 * q), round(300 - 74 * q))


BUCKET = art._from_text([                                   # MacPaint's paint can, as a pointer. Ours: the original was in the program, not on the system disk
    "     XXX        ",
    "    X   X       ",
    "    X  XX       ",
    "    X X.XX      ",
    "    XX...XX     ",
    "    X.X...XXX   ",
    "   X..X....XXX  ",
    "  X...X.....XXX ",
    " X....X......XXX",
    " XX.........X XX",
    "  XX.......X  XX",
    "   XX.....X   XX",
    "    XX...X    XX",
    "     XX.X     X ",
    "      XX      X ",
    "              X "])


@egg(12)
def macpaint(s, f, t):
    """Pour, pour, pour, and Undo."""
    f[:] = s.bare
    bar = there(t, .3, 11.4, .3)
    pours = (1.9, "bricks"), (3.7, "waves"), (5.5, "grass"), (7, "clay")
    undo = 10
    now = [p for when, p in pours if when < t]
    disc = np.hypot(_X + .5 - CX, _Y + .5 - CY) < R
    if now and t < undo:
        p = np.array(pattern(now[-1]))[:H // 2, :W // 2].repeat(2, 0).repeat(2, 1)
        f[disc] = p[disc]
        f[disc & (np.hypot(_X + .5 - CX, _Y + .5 - CY) > R - 3)] = False
    with pen(f) as d:
        tall = round(34 * bar)
        d.rectangle((0, tall - 34, W, tall), 1); d.line((0, tall, W, tall), 0)
        big, x = font(24), 14
        for name in ("File", "Edit", "Goodies", "Font", "Style"):
            wide = big.getlength(name)
            open_ = name == "Edit" and 8.7 < t < undo + .2
            if open_:
                d.rectangle((x - 8, tall - 34, x + wide + 8, tall - 1), 0)
                d.rectangle((x - 8, tall, x + 218, tall + 140), 1, 0); d.line((x - 4, tall + 142, x + 220, tall + 142, x + 220, tall + 4), 0, 3)
                for k, row in enumerate(("Undo", "Cut", "Copy", "Paste")):
                    pick = k == 0 and t > 9.4 and (t < 9.7 or int(t * 14) % 2)
                    if pick:
                        d.rectangle((x - 7, tall + 2, x + 217, tall + 34), 0)
                    words(d, x + 8, tall + 2 + 34 * k, row, big, int(pick))
            words(d, x, tall - 33, name, big, int(open_))
            x += wide + 26
    if t < 8:
        spots = [(520, 340), (300, 190), (220, 110), (330, 120), (240, 240)]
        k = sum(t > when - .7 for when, _ in pours)
        q = go(t, pours[k - 1][0] - .7, pours[k - 1][0] - .1) if k else 0
        a, b = spots[max(k - 1, 0)], spots[k]
        art.stamp(f, art.bigger(BUCKET), round(a[0] + (b[0] - a[0]) * q) - 28, round(a[1] + (b[1] - a[1]) * q) - 30)
    elif t < undo + 1:
        q = go(t, 8, 8.6)
        art.stamp(f, art.bigger(art.POINTER), round(212 - 112 * q), round(210 - 196 * q + 36 * go(t, 8.9, 9.4)))


@egg(12)
def trash(s, f, t):
    """And Put Away, which gets it back."""
    grab, drop, back = 2.3, 4.6, 8.4
    k = go(t, back, back + 1.4)
    can = 420, 226
    if t < drop + .2:
        f[:] = s.bare
    elif t > back:
        s.orb(f, can[0] + 36 + (CX - can[0] - 36) * k, can[1] + (CY - can[1]) * k, 8 + (R - 8) * k, lit=0, turn=360 * k) if k < 1 else f.__setitem__(slice(None), s.bare)
    full = drop + .2 < t < back + .1
    show = there(t, .6, 11.2, .5)
    if show <= 0:
        return
    q = go(t, grab, drop)
    x, y = CX + (can[0] + 36 - CX) * q, CY + (can[1] + 36 - CY) * q
    if grab < t < drop:                                     # an outline goes along, as it does
        with pen(f) as d:
            r = R * (1 - .1 * q)
            for a in np.linspace(0, TAU, 150)[:-1]:
                px, py = x + r * np.cos(a), y + r * np.sin(a)
                d.rectangle((px - 2, py - 2, px + 2, py + 2), 0); d.rectangle((px - 1, py - 1, px, py), 1)
    ink, mask = art.bigger(art.original("trash"), 3)
    hot = drop - .4 < t < drop + .2 or back - .3 < t < back
    if hot:
        ink = ~ink & mask
    if full:                                                # fat, as when there's something in it
        fat = 1 + .5 * go(t, drop + .2, drop + .6) + .05 * np.sin(t * 30) * (t < drop + 1.4)
        h, w = ink.shape
        rows, cols = np.arange(h), np.arange(round(w * fat))
        half, out = w / 2, len(cols) / 2
        bulge = 1 + (fat - 1) * np.sin(np.pi * np.clip((rows - h * .2) / (h * .8), 0, 1))[:, None]
        from_ = np.round((cols[None, :] - out) / bulge + half).astype(int)
        good = (from_ >= 0) & (from_ < w)
        ink, mask = (np.where(good, a[rows[:, None], np.clip(from_, 0, w - 1)], False) for a in (ink, mask))
    h, w = ink.shape
    tx, ty = can[0] + 36 - w // 2, round(can[1] - 14 + 160 * (1 - show))
    # a white edge, so it can be seen in the dark
    p = np.pad(mask, 2)
    edge = p.copy()
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1), (2, 0), (-2, 0), (0, 2), (0, -2)):
        edge |= np.roll(p, (dy, dx), (0, 1))
    art.stamp(f, (np.pad(ink, 2) | edge & ~p, edge), tx - 2, ty - 2)
    with pen(f) as d:
        big = font(24)
        wide = big.getlength("Trash") / 2 + 5
        base = ty + h + 4
        if base < H:
            d.rectangle((can[0] + 36 - wide, base, can[0] + 36 + wide, base + 26), 1); words(d, can[0] + 36, base - 3, "Trash", big, 0, .5)
    if .9 < t < 6.2:
        a = go(t, 1, grab - .1)
        px, py = (60 + (CX - 60) * a, 330 + (CY - 330) * a) if t < grab else (x, y)
        art.stamp(f, art.bigger(art.POINTER), round(px), round(py))
    if 5.6 < t < 8:
        with pen(f) as d:
            says(d, 210, 130, "1 item, 73,420\nquintillion K" if t < 6.9 else "Never mind.", None, 36)


@egg(12.5)
def subway(s, f, t):
    """The last stop."""
    at = s.back(f, t, "subway", CX, CY + 14, 150)
    up = there(t, 1, 11.5, .5)
    if up <= 0:
        return
    left, right, rail = CX - 106, CX + 106, CY + 62
    with pen(f) as d:
        for x in (left, right):
            b = Brush(d, x, rail - 30)
            b.oval(0, 0, 30 * up, 48 * up, 1, 3); b.oval(0, 0, 25 * up, 43 * up, 0, 0)
        if up >= 1:
            for v in (0, 7):
                d.line((left, rail + v, right, rail + v), 0, 3)
            for x in range(left + 6, right, 14):
                d.line((x, rail - 1, x, rail + 9), 0, 3)
    if not 1.6 < t < 11:
        return
    x = left - 220 + 218 * go(t, 1.7, 4.3) + 236 * go(t, 8.6, 10.6)                     # its back end
    stopped = 4.5 < t < 8.4
    g = f.copy()
    with pen(g) as d:
        for n in range(3):
            b = Brush(d, x + 4 + n * 72, rail - 3)
            b.oval(14, 3, 7, 7, 0); b.oval(54, 3, 7, 7, 0)
            b.box(0, 8, 67, 66, 1, 3); b.line([(2, 58), (65, 58)], 2, 0, 0); b.line([(2, 16), (65, 16)], 2, 0, 0)
            for u in (5, 47):
                b.box(u, 32, u + 14, 52, 0, 0)
            gap = 7 * there(t, 4.6, 8.3, .4)
            b.box(24, 18, 43, 54, 0, 0); b.box(24, 18, 33 - gap, 54, 1, 0); b.box(34 + gap, 18, 43, 54, 1, 0)
            for u in (33 - gap, 34 + gap):
                b.line([(u, 18), (u, 54)], 1, 0, 0)
            if n == 2:                                      # the front one, with its light
                b.oval(63, 24, 3, 3, 0, 0)
    hole = lambda x, side: (((_X - x) / 25) ** 2 + ((_Y - rail + 30) / 43) ** 2 < 1)
    clip = (_X > left) & (_X < right) | hole(left, 1) & (_X > left - 10) | hole(right, 1) & (_X < right + 10)
    clip &= (_Y < rail + 14) & (_Y > rail - 78)
    f[clip] = g[clip]
    with pen(f) as d:
        if 4.9 < t < 6.7:
            says(d, CX, 52, "This is the last stop\non this train.", (CX, 164), 36)
        elif 6.8 < t < 8.5:
            says(d, CX, 52, "Everyone please leave\nthe planet.", (CX, 164), 36)


def bird(b, t, flap=False, peck=0., legs=True):
    """A pigeon, looking right."""
    if legs:
        for u in (-6, 8):
            b.line([(u, 24), (u + 2, 2)], 3); b.line([(u - 5, 1), (u + 10, 1)], 3)
    b.blob([(-34, 40), (-76, 30), (-80, 42), (-38, 58)]); b.line([(-74, 37), (-44, 46)], 2, 0, 0)
    b.soft([(-44, 48), (-30, 64), (4, 70), (24, 84), (38, 72), (38, 46), (20, 26), (-8, 20), (-32, 30)])
    hx, hy = 30 + 12 * peck, 94 - 8 * peck
    b.blob([(10, 66), (hx - 14, hy), (hx + 10, hy - 6), (38, 58)], 1, 0)
    b.line([(12, 70), (hx - 15, hy)], 2, 0, 0)
    b.oval(hx, hy, 17, 15); b.blob([(14, 72), (hx - 10, hy - 6), (hx + 10, hy - 8), (36, 66)], 1, 0)
    b.blob([(hx + 14, hy + 4), (hx + 32, hy - 5), (hx + 13, hy - 6)], 0, 1); b.oval(hx + 13, hy + 4, 4, 3, 1, 1)
    b.oval(hx + 4, hy + 3, 5, 5, 0, 0); b.oval(hx + 5, hy + 4, 2, 2, 1, 0)
    b.arc(24, 72, 16, 8, 200, 350, 4, 0)
    if flap:
        up = 60 * np.sin(t * 22)
        b.blob([(-22, 58), (12, 62), (-10, 74 + up), (-44, 84 + up), (-40, 66 + up * .5)]); b.line([(-6, 62), (-30, 74 + up)], 3, 0, 0)
    else:
        b.soft([(-54, 40), (-20, 60), (10, 58), (14, 44), (-14, 32)], 1, 2); b.line([(-40, 45), (-10, 40)], 5, 0, 0); b.line([(-34, 52), (0, 47)], 5, 0, 0)


@egg(12)
def pigeon(s, f, t):
    """You can take it out of New York."""
    cx, cy, r = at = s.back(f, t, "pigeon", CX, 240, 100)
    if not 1 < t < 11.2:
        return
    q, away = go(t, 1.1, 2.8), max(t - 8.3, 0)
    air = t < 2.8 or away > 0
    x = -110 + (CX + 110) * q + 330 * away ** 1.5
    y = 30 + (cy - r - 30) * q - 40 * np.sin(np.pi * q) - 170 * away ** 1.3
    look = -1 if 3.8 < t < 4.7 or 7 < t < 7.7 else 1
    bob = there(t, 4.9, 5.3, .15) + there(t, 5.4, 5.8, .15)
    with pen(f) as d:
        if t > 6.3 and t < 11.1:                            # oh, no
            q = 1 - go(t, 10.5, 11.1)
            run = go(t, 6.6, 9.5)
            b = Brush(d, cx - 42, cy - r + 20, -8)
            rim = [(u * q + .1, v * q) for u, v in ((-34, 2), (-24, 9), (-15, 6), (-4, 13), (8, 8), (19, 12), (27, 4), (36, 0), (24, -7), (12, -5), (2, -10), (-10, -6), (-20, -10))]
            for edge in (2, 0):                             # all of its edge first, so that it's one splat
                b.soft(rim, 1, edge)
                for u, long, w in ((-20, 30, 7), (-2, 74, 10), (13, 44, 7), (24, 18, 6)):
                    b.line([(u, 0), (u, -8 - long * run)], w * q + .1, 1, edge)
                    b.oval(u, -8 - long * run, (w / 2 + 2) * q + .1, (w / 2 + 3) * q + .1, 1, edge)
        if x < W + 130:
            bird(Brush(d, x, y, -8 * air, 1.05, look), t, air, bob, True)
        if 6.3 < t < 6.5:
            Brush(d, cx - 40, cy - r + 60 * (t - 6.3)).oval(0, 0, 6, 9)
        if 3 < t < 4.6:
            says(d, 420, 60, "Coo.", (cx + 46, cy - r - 96), 36)


# -- and three of Andy's ---------------------------------------------------------------


@functools.lru_cache(1)
def _grooves():
    """The record without its label, 0 to 1, as large as the moon is."""
    y, x = np.mgrid[0:2 * R, 0:2 * R] + .5 - R
    far = np.hypot(x, y)
    a = np.where((far.astype(int) % 5 == 0), .5, 0.)
    a[np.isin((far // 1).astype(int), (92, 93, 94, 122, 123, 124))] = 0
    a[far > R - 5] = .8
    return a, far, np.arctan2(y, x)


@egg(13)
def record(s, f, t):
    """It has a dark side, too."""
    k = there(t, 0, 13, .9)
    if k <= 0:
        f[:] = s.bare
        return
    spin = max(t - 2.6, 0) * 150 - 150 * max(t - 10.6, 0) ** 2 * .6 * (t > 10.6)
    cx, cy, r = CX - 66 * k, CY, R - 8 * k
    turned_ = there(t, .9, 12.1, 1)
    s.orb(f, cx, cy, r, lit=k, still=k >= 1 and turned_ <= 0)
    if turned_ > 0:
        a, far, way = _grooves()
        shine = np.clip(np.cos(2 * (way + .7)) - .55, 0, 1) * 1.4            # the light stays where it is
        g = np.where(a > 0, a * .55 + shine, shine * .55)
        c, n = np.cos(np.radians(spin)), np.sin(np.radians(spin))
        yy, xx = np.mgrid[0:2 * R, 0:2 * R] + .5 - R
        k2 = R / 58                                         # the label is the moon, small, and it goes round
        u, v = ((c * xx + n * yy) * k2 + R), ((-n * xx + c * yy) * k2 + R)
        inside = far < 57
        g[inside] = (s.full[np.clip(v, 0, 2 * R - 1).astype(int), np.clip(u, 0, 2 * R - 1).astype(int)] / 255.)[inside]
        g[(far >= 57) & (far < 61)] = 0
        g[far < 6] = 0
        h = f.copy()
        s.orb(h, cx, cy, r, gray=g * 255)
        fade(f, h, turned_)
    arm = there(t, 1.8, 11.6, .9)
    if arm > 0:
        down = go(t, 2.7, 3.7) * (1 - go(t, 10, 10.8))
        inward = 12 * min(max(t - 3.7, 0) / 6.3, 1) * (t < 10.8)
        px, py = 452 + 130 * (1 - arm), 58
        swing = np.radians(94 + (17 + inward) * down)
        for n, char in enumerate("A&A"):
            q = ((t - 3.9) / 3 + n / 3) % 1
            if 3.9 + 3 * q <= t < 10:
                art.stamp(f, art.cairo(char, 3 if char == "A" else 2, night=True), round(396 + 26 * n + 14 * np.sin(q * 8 + n)), round(300 - 280 * q))
        with pen(f) as d:
            x1, y1 = px + 190 * np.cos(swing), py + 190 * np.sin(swing)
            x2, y2 = x1 + 46 * np.cos(swing + .45), y1 + 46 * np.sin(swing + .45)
            b = Brush(d, px, py)
            b.oval(0, 0, 32, 32); b.oval(0, 0, 25, 25, 0, 0)
            bx, by = px - 34 * np.cos(swing), py - 34 * np.sin(swing)
            flat = Brush(d, 0, 0)
            flat.line([(bx, -by), (px, -py)], 18); flat.line([(px, -py), (x1, -y1), (x2, -y2)], 7)
            b.oval(0, 0, 12, 12)
            flat.line([(x2, -y2), (x2 + 16 * np.cos(swing + .45), -(y2 + 16 * np.sin(swing + .45)))], 17)


SLICES = (("Rocks", 38, "gravel"), ("Dust", 21, "dirt"), ("Alien\ngarbage", 16, "stripes"), ("Cheese", 11, None), ("Meteorite", 14, "bricks"))


@egg(13)
def pie(s, f, t):
    """What it's made of."""
    k = there(t, 0, 13, .9)
    if k <= 0:
        f[:] = s.bare
        return
    cx, cy, r = CX + 24 * k, CY + 4 * k, R - 76 * k
    apart = 20 * there(t, 2.6, 11.4, .9)
    g = f.copy()
    s.orb(g, cx, cy, r, lit=k, still=k >= 1)
    if t < 1.4 or t > 12:
        f[:] = g
        return
    way = np.degrees(np.arctan2(_X - cx, cy - _Y)) % 360
    disc = np.hypot(_X + .5 - cx, _Y + .5 - cy) < r
    charted = there(t, 1.4, 12, .8)
    begin, labels = 8, []
    face = font(36, "New York", "bold")
    for n, (name, much, pat) in enumerate(SLICES):
        end = begin + much * 3.6
        mid = np.radians((begin + end) / 2)
        one = disc & (((way - begin) % 360) < much * 3.6)
        look = g.copy()
        if pat:
            p = np.array(pattern(pat))[:H // 2, :W // 2].repeat(2, 0).repeat(2, 1)
        else:                                               # holes, of course
            p = np.ones((H, W), bool)
            for q, rad, size in ((-.16, .82, 9), (.12, .66, 7), (.02, .46, 5), (.2, .9, 5)):
                p &= ~round_(cx + r * rad * np.sin(mid + q), cy - r * rad * np.cos(mid + q), size)
        fade(look, p, charted)
        q = np.pad(one, 2)
        inner = q[4:, 2:-2] & q[:-4, 2:-2] & q[2:-2, 4:] & q[2:-2, :-4]
        look[one & ~inner] = True
        if charted > .5:
            q = np.pad(inner, 1)
            look[inner & ~(q[2:, 1:-1] & q[:-2, 1:-1] & q[1:-1, 2:] & q[1:-1, :-2])] = False
        more = apart * (1 + .5 * (3.6 + n * 1.3 < t < 4.9 + n * 1.3))
        dx, dy = round(more * np.sin(mid)), round(-more * np.cos(mid))
        m = np.roll(one, (dy, dx), (0, 1))
        f[m] = np.roll(look, (dy, dx), (0, 1))[m]
        labels.append((name, mid, 3.6 + n * 1.3))
        begin = end
    if t > 11.3:
        return
    with pen(f) as d:
        for name, mid, when in labels:
            if t < when:
                continue
            c, n = np.sin(mid), -np.cos(mid)
            x, y, rows = cx + (r + 32) * c, cy + (r + 32) * n, name.split("\n")
            align = 0 if c > .4 else 1 if c < -.4 else .5
            x += 2 * np.sign(c)
            tall = len(rows) * face.line
            top = H - tall if n > .8 else 0 if n < -.8 else y - tall / 2
            for j, row in enumerate(rows):
                wide = face.getlength(row)
                left = min(max(x - wide * align, 6), W - wide - 6)
                words(d, left, top + j * face.line, row, face)


@egg(10)
def frisbee(s, f, t):
    """Go long."""
    grab, toss, back = 2, 3.5, 6.9
    if t < toss:
        k = go(t, 0, STEP)
        wind = there(t, grab + .3, toss + .3, .8)
        x, y, r = CX - 26 * k + 96 * wind, CY + 24 * k + 20 * wind, R - 60 * k
        tall, turn = 1 - .62 * wind, 0
        s.orb(f, x, y, r, lit=k, tall=tall, still=k >= 1 and wind <= 0)
        reach = go(t, 1, grab)
        if reach > 0:
            fingers(f, x + r - 14 + 300 * (1 - reach), y + 60 * (1 - reach), 170, 10)
        return
    if t < toss + 2.4:                                      # off it goes
        q = (t - toss) / 2.4
        e = 1 - (1 - q) ** 2.4
        x, y = 326 - 250 * e + 40 * np.sin(q * 5), 215 - 160 * e
        s.orb(f, x, y, max(100 * (1 - e) ** 1.25, 2), turn=t * 700 % 360, tall=.38 + .06 * np.sin(t * 9))
        out = go(t, toss, toss + .9)
        if out < 1:                                         # and it follows through
            fingers(f, 330 - 60 * np.sin(np.pi * min(out * 2, 1)) + 330 * max(out * 2 - 1, 0), 215 - 60 * out, 170, 10 + 36 * min(out * 2, 1))
        return
    if t < back:
        q = (t - toss - 2.4) / .6
        if q < 1:                                           # gone
            size = 22 * np.sin(np.pi * q)
            with pen(f) as d:
                x, y = 38, 55
                d.line((x - size, y, x + size, y), 1, 2); d.line((x, y - size, x, y + size), 1, 2)
        return
    q = ease((t - back) / 2)                                # they come back, if they're thrown right
    if q >= 1:
        f[:] = s.bare
        return
    s.orb(f, 540 + (CX - 540) * q, 40 + (CY - 40) * q + 60 * np.sin(np.pi * q), 4 + (R - 4) * q ** 1.4, lit=1 - go(q, .7, 1), turn=720 * (1 - q), tall=.38 + .62 * go(q, .35, 1))
