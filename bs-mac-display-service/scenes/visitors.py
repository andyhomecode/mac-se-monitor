"""What goes by the Planetarium now and then: a shooting star, and about every five minutes a flying saucer. One saucer in ten has come for the dogcow.

The time that counts is time on the screen, however many visits that takes."""
import random
import time

import numpy as np

import art
from paint import fill, pen, shape, words
from screen import W, font

STAR_EVERY, STAR_LASTS = (20, 50), .9                       # seconds from one to the next
SAUCER_EVERY, SAUCER_LASTS, TAKEN_LASTS = (260, 340), 8, 11
ONE_IN = 10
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
    """It comes in, stops to look, and is gone. t: 0 to SAUCER_LASTS."""
    side = -90 if way > 0 else W + 90
    x = side + (256 - side) * ease(t / 2.4) + way * 26 * np.sin(max(t - 2.4, 0) * .9)
    y = HOVER - 40 * (1 - ease(t / 2.4)) + 6 * np.sin(t * 2.6)
    away = max(t - 6.6, 0)
    saucer(f, x + way * 420 * away ** 2, y - 190 * away ** 2, t)


def abduct(f, t):
    """The same, but the dogcow's out for a walk. t: 0 to TAKEN_LASTS."""
    ink, mask = art.cairo("z", 2)
    h, w = ink.shape
    up = ease((t - 5.2) / 3.2)
    if 4.6 < t < 8.8:                                       # the tractor beam
        wide = ease((t - 4.6) / .5) * ease((8.8 - t) / .3)
        fill(f, shape([(256 - 16 * wide, HOVER + 18), (256 + 16 * wide, HOVER + 18), (256 + 58 * wide, GROUND), (256 - 58 * wide, GROUND)]), .3 + .08 * (int(t * 10) % 2))
    if t < 8.4:
        size = 1 - .72 * up
        a, b = max(int(h * size), 4), max(int(w * size), 4)
        rows, cols = (np.arange(a) * h / a).astype(int), (np.arange(b) * w / b).astype(int)
        i, m = ink[np.ix_(rows, cols)], mask[np.ix_(rows, cols)]
        if t < 2.6:
            x, y = -40 + 296 * t / 2.6, GROUND - abs(np.sin(t * 9)) * 6          # trotting along
            i, m = i[:, ::-1], m[:, ::-1]                   # Cairo's looks to the left
        else:
            x, y = 256 + 7 * np.sin(t * 6) * (0 < up < 1), GROUND - (GROUND - HOVER - 30) * up
            if int(t * (1.2 if t < 4.6 else 5)) % 2:        # looking around, and then for a way out
                i, m = i[:, ::-1], m[:, ::-1]
        art.stamp(f, (i, m), round(x - b / 2), round(y - a))
    if t > 2:
        q, away = ease((t - 2) / 2), max(t - 9.4, 0)
        saucer(f, W + 90 - (W + 90 - 256) * q - 420 * away ** 2, HOVER - 40 * (1 - q) + 4 * np.sin(t * 2.6) * (t < 4.4 or t > 9) - 190 * away ** 2, t)
    if 5.3 < t < 7.6:
        with pen(f) as d:
            d.rounded_rectangle((338, 190, 446, 230), 12, 1); d.polygon([(342, 206), (342, 222), (306, 226 - 60 * up)], 1)
            face = font(24, "New York", "bold")
            words(d, 392, 210 - face.line // 2, "Moof!", face, 0, .5)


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
        self.now, self.deck = None, []                      # the saucer that's here: (since, did it come for the dogcow?, which way)

    def _taking(self):
        """Is it this one? Exactly one in every ten, in no special order."""
        if not self.deck:
            self.deck = [True] + [False] * (ONE_IN - 1)
            self.rng.shuffle(self.deck)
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
        if not self.now and self.seen >= self.saucer and kind == "sky" and left > (TAKEN_LASTS if self._taking() else SAUCER_LASTS):
            self.now = self.seen, self.deck.pop(), self.rng.choice((-1, 1))
            self.saucer = self.seen + self.rng.uniform(*SAUCER_EVERY)
        if self.now:
            since, taking, way = self.now
            t = self.seen - since
            if t > (TAKEN_LASTS if taking else SAUCER_LASTS):
                self.now, self.star = None, max(self.star, self.seen + 5)
            else:
                f = f.copy()
                abduct(f, t) if taking else fly_by(f, t, way)
        elif low and self.seen >= self.star:
            t = self.seen - self.star
            if t > STAR_LASTS:
                self.star = self.seen + self.rng.uniform(*STAR_EVERY)
            else:
                f = f.copy()
                shooting_star(f, t, self.star, low)
        return f
