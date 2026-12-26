"""What goes by the Planetarium now and then, and what lives in the moon (plant): a shooting star, and about every five minutes a flying saucer. One saucer in ten has come for the dogcow, and
one in twenty lands, builds a pyramid and signs it. One can also be called.

The time that counts is time on the screen, however many visits that takes."""
import random
import time

import numpy as np

import art
from paint import black, fill, pen, shape, words
from screen import H, W, font

STAR_EVERY, STAR_LASTS = (20, 50), .9                       # seconds from one to the next
SAUCER_EVERY = 260, 340
LASTS = dict(look=8, take=8.6, build=22)                  # what a saucer can come for, and how long that takes
DECK = ["build"] + ["take"] * 2 + ["look"] * 17             # out of every twenty
HOVER, GROUND = 104, 297                                    # how high it stops, and where the dogcow stands


def ease(k):
    k = min(max(k, 0), 1)
    return k * k * (3 - 2 * k)


def saucer(f, x, y, t):
    """A flying saucer with its lights going round, in the middle at x, y."""
    x, y = round(x), round(y)
    with pen(f) as d:
        d.ellipse((x - 27, y - 31, x + 27, y + 17), 0, 1, 2)            # the dome, and who's in it
        d.ellipse((x - 7, y - 22, x + 7, y - 6), 1); d.ellipse((x - 5, y - 18, x - 1, y - 12), 0); d.ellipse((x + 1, y - 18, x + 5, y - 12), 0)
        d.line((x - 4, y - 22, x - 8, y - 27), 1); d.line((x + 4, y - 22, x + 8, y - 27), 1)
        d.ellipse((x - 60, y - 10, x + 60, y + 16), 1); d.ellipse((x - 26, y + 8, x + 26, y + 20), 1)
        d.arc((x - 60, y - 14, x + 60, y + 6), 10, 170, 0)
        for k in range(7):
            cx = x - 45 + 15 * k
            cy = y + 7 - abs(k - 3)
            d.ellipse((cx - 4, cy - 4, cx + 4, cy + 4), 0)
            if (k + int(t * 8)) % 3 == 0:
                d.ellipse((cx - 2, cy - 2, cx + 2, cy + 2), 1)


def fly_by(f, t, way=1):
    """It comes in, stops to look, and is gone. t: 0 to LASTS."""
    side = -90 if way > 0 else W + 90
    x = side + (256 - side) * ease(t / 2.4) + way * 26 * np.sin(max(t - 2.4, 0) * .9)
    y = HOVER - 40 * (1 - ease(t / 2.4)) + 6 * np.sin(t * 2.6)
    away = max(t - 6.6, 0)
    saucer(f, x + way * 420 * away ** 2, y - 190 * away ** 2, t)


def abduct(f, t):
    """The same, but the dogcow hops in under it, and gets zapped. t: 0 to LASTS."""
    ink, mask = art.cairo("z", 2)
    h, w = ink.shape
    hop, zap, gone = (1.4, 3.2), 3.9, 6.2                   # from where to where it hops, when the beam hits it, and when it's aboard
    up = ease((t - zap - .4) / (gone - zap - .4))
    x = 256 - 13 * np.sin(max(t - 1.8, 0) * 1.3) * (t < 3.2)
    if zap < t < gone + .3:                                 # the tractor beam
        wide = ease((gone + .3 - t) / .3)
        fill(f, shape([(256 - 16 * wide, HOVER + 18), (256 + 16 * wide, HOVER + 18), (256 + 58 * wide, GROUND), (256 - 58 * wide, GROUND)]), .3 + .08 * (int(t * 10) % 2))
    if hop[0] < t < gone:
        size = 1 - .72 * up
        a, b = max(int(h * size), 4), max(int(w * size), 4)
        rows, cols = (np.arange(a) * h / a).astype(int), (np.arange(b) * w / b).astype(int)
        i, m = ink[np.ix_(rows, cols)], mask[np.ix_(rows, cols)]
        if t < hop[1]:                                      # three hops
            q = (t - hop[0]) / (hop[1] - hop[0])
            at, y = -40 + 296 * q, GROUND - 46 * abs(np.sin(q * 3 * np.pi))
        else:
            at, y = 256 + 7 * np.sin(t * 9) * (0 < up < 1), GROUND - (GROUND - HOVER - 30) * up
        if t < zap or int(t * 6) % 2:                       # Cairo's looks to the left
            i, m = i[:, ::-1], m[:, ::-1]
        art.stamp(f, (i, m), round(at - b / 2), round(y - a))
    if zap < t < zap + .5:                                  # zap!
        rng = np.random.default_rng(int(t * 12))
        with pen(f) as d:
            for side in (-1, 1):
                y = np.linspace(HOVER + 18, GROUND, 8)
                bolt = 256 + side * (16 + 42 * (y - y[0]) / (y[-1] - y[0])) + rng.uniform(-15, 15, 8)
                d.line(list(zip(bolt, y)), 1, 4)
            for k in range(9):
                a = np.pi * (1 + k / 8)
                d.line((256 + 38 * np.cos(a), GROUND - 14 + 38 * np.sin(a), 256 + 58 * np.cos(a), GROUND - 14 + 58 * np.sin(a)), 1, 2)
    q, away = ease(t / 1.8), max(t - 7, 0)
    saucer(f, W + 90 - (W + 90 - x) * q - 420 * away ** 2, HOVER - 40 * (1 - q) + 4 * np.sin(t * 2.6) * (t < 3.6 or t > 6.6) - 190 * away ** 2, t)
    if zap + .5 < t < gone + .2:
        with pen(f) as d:
            d.rounded_rectangle((338, 190, 446, 230), 12, 1); d.polygon([(342, 206), (342, 222), (306, 226 - 60 * up)], 1)
            face = font(24, "New York", "bold")
            words(d, 392, 210 - face.line // 2, "Moof!", face, 0, .5)


def alien(d, x, y, t, busy):
    """One of the crew, standing at x, y. busy: with its arms up, telling the stones where to go."""
    d.ellipse((x - 9, y - 38, x + 9, y - 18), 1); d.ellipse((x - 7, y - 32, x - 1, y - 24), 0); d.ellipse((x + 1, y - 32, x + 7, y - 24), 0)
    d.line((x - 5, y - 37, x - 9, y - 45), 1, 2); d.line((x + 5, y - 37, x + 9, y - 45), 1, 2)
    d.rectangle((x - 4, y - 18, x + 4, y - 7), 1); d.line((x - 3, y - 7, x - 4, y), 1, 2); d.line((x + 3, y - 7, x + 4, y), 1, 2)
    lift = 9 + 3 * np.sin(t * 9 + x) if busy else -7
    d.line((x - 4, y - 15, x - 13, y - 15 - lift), 1, 2); d.line((x + 4, y - 15, x + 13, y - 15 - lift), 1, 2)


ROWS, STONE = 10, (24, 14)                                  # the pyramid's, and how big one is. Half a stone in for each row makes its sides as steep as Khufu's


def ankh(x, y):
    """The lines of one, standing at x, y, in the order they're cut. The loop is somebody's head, and that has eyes."""
    a = np.linspace(np.pi / 2, np.pi * 2.5, 33)             # from the chin, all the way round
    down = np.sin(a)                                        # wide at the top, with a pointed chin
    wide = 21 * np.cos(a) * np.where(down > 0, 1 - .45 * down, 1)
    head = list(zip(x + wide, y - 68 + np.where(down > 0, 27, 19) * down))
    eye = lambda s: [(x + s * 13, y - 73), (x + s * 5, y - 64)]
    return [([(x, y), (x, y - 42)], 7), ([(x - 27, y - 37), (x + 27, y - 37)], 7), (head, 5), (eye(-1), 7), (eye(1), 7)]


def cut(lines, k):
    """The first part of some lines, k from 0 to 1, as [(points, how wide)], and where that ends."""
    long = [np.hypot(*np.diff(np.array(p), axis=0).T) for p, _ in lines]
    left, out = k * sum(map(np.sum, long)), []
    for (points, wide), steps in zip(lines, long):
        some = [points[0]]
        for a, b, step in zip(points, points[1:], steps):
            if left <= 0:
                break
            q = min(left / step, 1)
            some.append((a[0] + (b[0] - a[0]) * q, a[1] + (b[1] - a[1]) * q))
            left -= step
        if len(some) > 1:
            out.append((some, wide))
    return out, out[-1][0][-1] if out else lines[0][0][0]


def build(f, t):
    """It lands, two of them get out, put up a pyramid and sign it with a laser, and off they go. t: 0 to LASTS."""
    land, first, last, smooth, aim, signed, aboard, gone = 2.2, 3.4, 8.8, 9.7, 10.4, 15.4, 18.4, 20.8
    ship, middle, (w, h) = 84, 372, STONE
    top, sides = GROUND - ROWS * h, [(middle - ROWS * w / 2, GROUND), (middle, GROUND - ROWS * h), (middle + ROWS * w / 2, GROUND)]
    stones = [(n, k, middle + (k - (n - 1) / 2) * w, GROUND - r * h) for r, n in enumerate(range(ROWS, 0, -1)) for k in range(n)]
    g, here = black(), black()
    with pen(g) as d, pen(here) as m:
        for i, (n, k, x, y) in enumerate(stones):
            q = (t - first - (last - first) * i / len(stones)) / .8                  # each one floats over from the ship
            if 0 < q and t < smooth + .5:
                q = ease(q)
                a, b = ship + 40 + (x - ship - 40) * q, GROUND - 60 + (y - GROUND + 60) * q - 90 * np.sin(np.pi * q) * (1 - q * .4)
                block = [(a - w / 2, b), (a - w / 2 + (w / 2 if k == 0 else 0), b - h), (a + w / 2 - (w / 2 if k == n - 1 else 0), b - h), (a + w / 2, b)]        # the ones at the ends are cut to the slope
                m.polygon(block, 1, 1); d.polygon(block, 1, 0)
        if t > smooth:                                      # polished, from the top down, as the real ones were
            far = min((t - smooth) / .5, 1)
            level = top + (GROUND - top) * far
            half = ROWS * w / 2 * far
            m.polygon([(middle - half, level), (middle, top), (middle + half, level)], 1, 1); d.polygon([(middle - half, level), (middle, top), (middle + half, level)], 1, 1)
        if signed + .2 < t < aboard:                        # a job well done
            for k in range(7):
                a = np.pi * (1 + k / 6)
                d.line((middle + 14 * np.cos(a), top + 14 * np.sin(a), middle + 26 * np.cos(a), top + 26 * np.sin(a)), 1, 2)
        done, tip = cut(ankh(middle, GROUND - 12), (t - aim) / (signed - aim)) if t > aim else ([], None)
        for points, wide in done:
            d.line(points, 0, wide, joint="curve")
    if t > gone:                                            # it was never there
        g &= np.random.default_rng(2).random((H, W)) < (LASTS["build"] - t) / (LASTS["build"] - gone)
        f[g] = True
    else:
        f[here] = False
        f[g] = True
    up = max(t - aboard - .3, 0)
    y = GROUND - 34 - (GROUND + 60) * (1 - ease(t / land)) - 300 * up ** 2
    if land - .3 < t < aboard + .4:
        with pen(f) as d:                                   # its legs, and the way down
            for a in (-1, 1):
                d.line((ship + a * 30, y + 14, ship + a * 44, GROUND), 1, 3); d.line((ship + a * 37, GROUND, ship + a * 51, GROUND), 1, 3)
            d.line((ship + 10, y + 16, ship + 24, GROUND), 1, 2); d.line((ship - 2, y + 18, ship + 12, GROUND), 1, 2)
    saucer(f, ship + 5 * np.sin(t * 2.6) * (t < 1.6), y, t)
    out, back = ease((t - land - .2) / 1), ease((t - signed - 1.8) / 1)
    if land + .2 < t < aboard:
        with pen(f) as d:
            for far in (78, 122):
                alien(d, ship + 18 + far * (out - back), GROUND, t, first < t < last + .8 or signed < t < signed + 1.6)
        if smooth < t < signed + .2:
            zap(f, ship + 18 + 122, tip, t)
        for a, b, text in ((5, 7, "Left a bit."), (signed + .3, signed + 1.7, "Perfect.")):
            if a < t < b:
                with pen(f) as d:
                    face = font(24, "New York", "bold")
                    wide = face.getlength(text) / 2 + 14
                    d.rounded_rectangle((184 - wide, 168, 184 + wide, 208), 12, 1); d.polygon([(172, 206), (188, 206), (184, 238)], 1)
                    words(d, 184, 188 - face.line // 2, text, face, 0, .5)


def zap(f, x, tip, t):
    """The one at x has a ray gun. tip: where it's cutting, or None if it isn't yet."""
    a, b = x + 13, GROUND - 22                              # its hand
    with pen(f) as d:
        d.line((x + 4, GROUND - 15, a, b + 3), 1, 2)
        d.line((a, b + 5, a + 2, b - 1), 1, 4)
        d.rectangle((a - 3, b - 5, a + 11, b), 1); d.line((a + 11, b - 3, a + 17, b - 3), 1, 2)
        for k in (0, 4):                                    # its rings
            d.line((a + 12 + k, b - 6, a + 12 + k, b), 1)
    if tip is None:
        return
    beam = black()
    with pen(beam) as d:                                    # white over the sky, and black over the stone
        d.line((a + 18, b - 3, *tip), 1, 1 + 2 * (int(t * 15) % 2))
    f ^= beam
    rng = np.random.default_rng(int(t * 15))
    with pen(f) as d:
        d.ellipse((tip[0] - 4, tip[1] - 4, tip[0] + 4, tip[1] + 4), 1, 0)
        for angle, long in zip(rng.uniform(0, 2 * np.pi, 7), rng.uniform(9, 18, 7)):
            c, s = np.cos(angle), np.sin(angle)
            d.line((tip[0] + 6 * c, tip[1] + 6 * s, tip[0] + long * c, tip[1] + long * s), 0, 2)


def shooting_star(f, t, seed, low):
    """t: 0 to STAR_LASTS. low: how far down there's sky."""
    rng = random.Random(seed)
    way, x, y = rng.choice((-1, 1)), rng.uniform(110, W - 110), rng.uniform(12, low * .3)
    dx, dy = way * rng.uniform(150, 240), rng.uniform(.25, .42) * low
    head, tail = ease(t / STAR_LASTS * 1.25), ease(t / STAR_LASTS * 1.25 - .35)
    with pen(f) as d:
        for wide, a in ((1, tail), (2, tail + (head - tail) * .5), (3, tail + (head - tail) * .8)):
            d.line((x + dx * a, y + dy * a, x + dx * head, y + dy * head), 1, wide)
        if head < 1:
            hx, hy = x + dx * head, y + dy * head
            d.line((hx - 5, hy, hx + 5, hy), 1); d.line((hx, hy - 5, hx, hy + 5), 1)


class Visitors:
    """Keeps the time, and sends them by."""

    def __init__(self, seed=None):
        self.rng = random.Random(seed)
        self.seen, self.last = 0, None                      # seconds on the screen, and when we last looked
        self.star, self.saucer = self.rng.uniform(*STAR_EVERY), self.rng.uniform(*SAUCER_EVERY)           # when the next ones come
        self.called = False                                 # did someone ask for it?
        self.now, self.deck = None, []                      # the saucer that's here: (since, what for, which way)

    def call(self):
        """The next saucer comes now, whatever's on the card. If one's here already, that will do."""
        self.called = not self.now

    def _next(self):
        """What the next one's coming for: a shuffled deck, so it's exactly so many out of twenty."""
        if not self.deck:
            self.deck = self.rng.sample(DECK, len(DECK))
        return self.deck[-1]

    def over(self, f, kind, left, low):
        """The picture with whoever's there on it. kind: of card. left: seconds until the card changes. low: how far down there's sky, or 0."""
        clock = time.monotonic()
        gap = clock - self.last if self.last is not None else 0
        self.last = clock
        if gap > 3:                                         # we were away, and it didn't wait
            self.now, self.star = None, max(self.star, self.seen + 3)
        else:
            self.seen += gap
        if not self.now and (self.called or self.seen >= self.saucer and kind == "sky" and left > LASTS[self._next()]):
            self.now, self.called = (self.seen, self._next(), self.rng.choice((-1, 1))), False
            self.deck.pop()
            self.saucer = self.seen + self.rng.uniform(*SAUCER_EVERY)
        if self.now:
            since, what, way = self.now
            t = self.seen - since
            if t > LASTS[what]:
                self.now, self.star = None, max(self.star, self.seen + 5)
            else:
                f = f.copy()
                fly_by(f, t, way) if what == "look" else abduct(f, t) if what == "take" else build(f, t)
        elif low and self.seen >= self.star:
            t = self.seen - self.star
            if t > STAR_LASTS:
                self.star = self.seen + self.rng.uniform(*STAR_EVERY)
            else:
                f = f.copy()
                shooting_star(f, t, self.star, low)
        return f


PLANTS = 13.5                                               # seconds somebody's out on the moon


def plant(f, t, middle, r, side):
    """A trap door opens near the edge of the moon, somebody leans out, and there's a new flag, which has a breeze of its own.

    middle, r: where the moon is and how large. side: 1 on its right, -1 on its left. t: 0 to PLANTS, and after that there's only the flag."""
    a = np.radians(47)
    up, along = (side * np.sin(a), -np.cos(a)), (side * np.cos(a), np.sin(a))
    base = middle[0] + up[0] * r, middle[1] + up[1] * r

    def at(u, v):                                           # u along the ground, v above it
        return base[0] + along[0] * u + up[0] * v, base[1] + along[1] * u + up[1] * v
    if t < 0:
        return
    open_, rise = ease(t / .9) * (1 - ease((t - 12.3) / .8)), ease((t - 1) / 1.1) * (1 - ease((t - 11) / 1))
    lean = ease((t - 2.3) / .8) * (1 - ease((t - 4.4) / .8))                  # out to the side with it, and back
    pole, tall = 44, 76                                     # where it goes, and how high it is
    down = 14 * (1 - ease((t - 3.3) / .25)) if t < 3.8 else 0                 # and in
    wide, deep = 19, 26
    if open_ > 0:                                           # what's under the door
        f[shape([at(-wide, 3), at(wide, 3), at(wide, -deep), at(-wide, -deep)])] = False
    g, back = black(), black()                              # what's white, and black around it
    with pen(g) as d, pen(back) as m:
        def line(points, w=2):
            points = [at(*p) for p in points]
            m.line(points, 1, w + 4); d.line(points, 1, w)

        def blob(points, ink=1):
            points = [at(*p) for p in points]
            if ink:
                m.polygon(points, 1, 1); m.line([*points, points[0]], 1, 4)
            d.polygon(points, ink, ink)

        def egg(u, v, a, b, ink=1):
            blob([(u + a * np.cos(q), v + b * np.sin(q)) for q in np.linspace(0, 2 * np.pi, 25)[:-1]], ink)
        if t > 2.3 and lean > 0 or t > 3.3:                 # the flag goes over the side first
            go = lean if t < 3.3 else 1
            foot, top = (12 + (pole - 12) * go, down * go + 6 * (1 - go) - (6 if go == 1 else 0)), (6 + (pole - 6) * go, 50 + (tall - 50) * go + down)
            line([foot, top], 3)
            out = ease((t - 3.5) / .5)                      # unrolled
            if out > 0:
                n, long, high = 14, 58 * out, 36
                wave = lambda k: 5 * (k / n) ** .7 * np.sin(k * .62 - t * 7)
                edge = [(pole + 2 + long * k / n, tall - 2 + wave(k)) for k in range(n + 1)]
                blob(edge + [(u, v - high) for u, v in edge[::-1]])
                if out > .9:                                # it's their own face
                    dip = lambda x: tall - 2 - high / 2 + wave((x + long / 2) * n / long)
                    q, half = np.linspace(0, 2 * np.pi, 21)[:-1], pole + 2 + long / 2
                    for s in (-1, 1):
                        blob([(half + x, dip(x) + 3 + 9 * np.sin(b)) for b in q for x in [s * (11 + 3 * np.sin(b)) + 7 * np.cos(b)]], 0)
                    blob([(half + x, dip(x) + v) for x, v in ((-7, -9), (0, -12), (7, -9), (0, -15))], 0)
        if rise > 0:
            v0 = -62 + 62 * rise
            tip = lambda u, v: (u + 26 * lean * max(v, 0) / 60, v - 12 * lean * max(v, 0) / 60)       # it leans from the waist
            limb = lambda ps, w=3: line([tip(u, v + v0) for u, v in ps], w)
            if t < 5.2:                                     # both hands on it
                hand = (12 + (pole - 12) * lean, 24 + down * lean)
                line([tip(-6, 22 + v0), hand], 3); line([tip(6, 22 + v0), hand], 3)
            else:                                           # hello!
                w = 9 * np.sin(t * 9)
                limb([(6, 22), (22, 24), (27 + w, 44)]); limb([(-6, 22), (-17, 14), (-12, 2)])
            limb([(-7, 48), (-13, 62)], 2); limb([(7, 48), (13, 62)], 2)
            for u in (-13, 13):
                egg(*tip(u, 62 + v0), 3, 3)
            blob([tip(u, v + v0) for u, v in ((-7, 26), (7, 26), (9, 2 - v0))] + [(9, -deep), (-9, -deep), tip(-9, 2)])
            q = np.linspace(0, 2 * np.pi, 29)[:-1]
            blob([tip(15 * np.cos(a) * (1 + .12 * np.sin(a)), 39 + v0 + 14 * np.sin(a)) for a in q])
            if t % 3.1 > .15:                               # it blinks
                for s in (-1, 1):
                    blob([tip(s * 6.5 + 4.6 * np.cos(a) - s * 1.5 * np.sin(a), 39 + v0 + 6.5 * np.sin(a)) for a in q], 0)
            blob([tip(u, v + v0) for u, v in ((-4, 29.5), (0, 28.5), (4, 29.5), (0, 27.5))], 0)
        turn = np.radians(115 * open_)                      # the door
        if open_ > 0:
            blob([(-wide, 0), (-wide + 2 * wide * np.cos(turn), 2 * wide * np.sin(turn)), (-wide + 2 * wide * np.cos(turn) - 4 * np.sin(turn), 2 * wide * np.sin(turn) + 4 * np.cos(turn)), (-wide - 4 * np.sin(turn), 4 * np.cos(turn))])
    y, x = np.mgrid[0:H, 0:W]
    out = (x - base[0]) * up[0] + (y - base[1]) * up[1]     # how far above the ground, there
    across = (x - base[0]) * along[0] + (y - base[1]) * along[1]
    seen = np.hypot(x - middle[0], y - middle[1]) >= r - 2
    if open_ > 0:
        seen |= (abs(across) < wide) & (out > -deep) & (out < 6)
    f[back & seen] = False
    f[g & seen] = True
