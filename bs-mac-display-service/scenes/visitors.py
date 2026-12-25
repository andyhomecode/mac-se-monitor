"""What goes by the Planetarium now and then: a shooting star, and about every five minutes a flying saucer. One saucer in ten has come for the dogcow, and
one in twenty lands and builds a pyramid. One can also be called.

The time that counts is time on the screen, however many visits that takes."""
import random
import time

import numpy as np

import art
from paint import black, fill, pen, shape, words
from screen import H, W, font

STAR_EVERY, STAR_LASTS = (20, 50), .9                       # seconds from one to the next
SAUCER_EVERY = 260, 340
LASTS = dict(look=8, take=8.6, build=15.5)                  # what a saucer can come for, and how long that takes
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


ROWS, STONE = 9, (22, 13)                                   # the pyramid's, and how big one is


def build(f, t):
    """It lands, two of them get out and put up a pyramid, and off they go. t: 0 to LASTS."""
    land, first, last, aboard = 2.2, 3.4, 9.6, 12.2
    ship, middle, (w, h) = 104, 372, STONE
    spots = [(middle + (k - (n - 1) / 2) * w, GROUND - r * h) for r, n in enumerate(range(ROWS, 0, -1)) for k in range(n)]
    g = black()
    with pen(g) as d:
        for k, (x, y) in enumerate(spots):
            q = (t - first - (last - first) * k / len(spots)) / .8                   # each one floats over from the ship
            if q > 0:
                q = ease(q)
                a, b = ship + 40 + (x - ship - 40) * q, GROUND - 60 + (y - GROUND + 60) * q - 90 * np.sin(np.pi * q) * (1 - q * .4)
                d.rectangle((a - w / 2, b - h, a + w / 2 - 1, b - 1), 1); d.rectangle((a - w / 2 + 1, b - h + 1, a + w / 2 - 2, b - 2), 1, 0)
        if last + 1 < t < 13.6:                             # a job well done
            for k in range(7):
                a = np.pi * (1 + k / 6)
                d.line((middle + 14 * np.cos(a), GROUND - ROWS * h + 14 * np.sin(a), middle + 26 * np.cos(a), GROUND - ROWS * h + 26 * np.sin(a)), 1, 2)
    if t > 14.6:                                            # it was never there
        g &= np.random.default_rng(2).random((H, W)) < (LASTS["build"] - t) / .9
        f[g] = True
    else:
        solid = shape([(middle - ROWS * w / 2, GROUND), (middle, GROUND - ROWS * h), (middle + ROWS * w / 2, GROUND)]) if t > last + .8 else g
        f[solid] = False
        f[g] = True
    up = max(t - aboard - .3, 0)
    y = GROUND - 34 - (GROUND + 60) * (1 - ease(t / land)) - 300 * up ** 2
    if land - .3 < t < aboard + .4:
        with pen(f) as d:                                   # its legs, and the way down
            for a in (-1, 1):
                d.line((ship + a * 30, y + 14, ship + a * 44, GROUND), 1, 3); d.line((ship + a * 37, GROUND, ship + a * 51, GROUND), 1, 3)
            d.line((ship + 10, y + 16, ship + 24, GROUND), 1, 2); d.line((ship - 2, y + 18, ship + 12, GROUND), 1, 2)
    saucer(f, ship + 5 * np.sin(t * 2.6) * (t < 1.6), y, t)
    out, back = ease((t - land - .2) / 1), ease((t - last - 1.6) / 1)
    if land + .2 < t < aboard:
        with pen(f) as d:
            for far in (86, 132):
                alien(d, ship + 18 + far * (out - back), GROUND, t, first < t < last + .8)
        for a, b, text in ((5, 7, "Left a bit."), (last + .3, last + 1.7, "Perfect.")):
            if a < t < b:
                with pen(f) as d:
                    face = font(24, "New York", "bold")
                    wide = face.getlength(text) / 2 + 14
                    d.rounded_rectangle((210 - wide, 168, 210 + wide, 208), 12, 1); d.polygon([(196, 206), (212, 206), (208, 238)], 1)
                    words(d, 210, 188 - face.line // 2, text, face, 0, .5)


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
