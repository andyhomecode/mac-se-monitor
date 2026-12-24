"""The national debt clock, on its wall near Times Square, where Seymour Durst put it up in 1989.

The Treasury counts once a day; in between, this counts along at the past year's average speed."""
import datetime as dt
import time

import numpy as np

import art
import feeds
import icons
from paint import black, fill, pattern, pen, shape, words
from screen import H, W, font

FPS, SECONDS, STREET = 15, 18, 276
HOMES = 134e6                                               # American households, roughly


class Debt:
    name, fps, seconds, frames = "debt", FPS, SECONDS, FPS * SECONDS
    uses = needs = "debt",
    box, enter, title = None, "wipe", "National Debt"
    loading = "Printing money\u2026", art.bigger(icons.DOLLAR)

    def __init__(self, sample=False, when=None):
        d, at, _ = feeds.facts("debt", sample)
        self.now = d["dollars"] + d["dollars_a_second"] * (time.time() - at)
        self.speed = d["dollars_a_second"]
        f = black()
        rng = np.random.default_rng(1989)
        for x, w, h in ((0, 46, 210), (46, 40, 150), (430, 44, 180), (474, 40, 240)):        # the buildings either side
            f[STREET - h:STREET, x:x + w] = pattern(.12)[STREET - h:STREET, x:x + w]
            with pen(f) as p:
                p.rectangle((x, STREET - h, x + w, STREET), None, 1)
                for y in range(STREET - h + 8, STREET - 10, 14):
                    for wx in range(x + 6, x + w - 6, 10):
                        p.rectangle((wx, y, wx + 4, y + 7), int(rng.random() < .45))
        wall = shape([(70, 0), (446, 0), (446, STREET), (70, STREET)])
        fill(f, wall, "bricks", 1)
        f[wall] ^= True
        small = font(9, "Geneva")
        with pen(f) as p:
            p.rectangle((84, 14, 432, 228), 0, 1); p.rectangle((87, 17, 429, 225), 1)
            words(p, 258, 24, "Our National Debt:", font(24, "New York", "bold"), 0, .5)
            words(p, 258, 116, "Your family share:", font(24, "New York", "bold"), 0, .5)
            change = d["change"]
            words(p, 258, 196, f"{'Up' if change >= 0 else 'Down'} ${abs(change) / 1e9:,.1f} billion the day of the last count, {dt.datetime.fromtimestamp(at):%B %-d}", small, 0, .5)
            words(p, 258, 210, f"About ${self.speed:,} a second, all year", small, 0, .5)
            for x in (120, 200, 312, 392):                  # lamps along the bottom
                p.line((x, 228, x, 238), 1, 2); p.polygon([(x - 8, 244), (x + 8, 244), (x + 3, 236), (x - 3, 236)], 1, 0)
            p.rectangle((0, STREET, W, H), 0); p.line((0, STREET, W, STREET), 1); p.line((0, STREET + 6, W, STREET + 6), 1)
            for x in range(0, W, 44):
                p.line((x, 318, x + 22, 318), 1, 2)
            p.rectangle((452, 236, 455, STREET), 1)         # a lamp post, and a fire hydrant
            p.arc((432, 226, 456, 250), 180, 300, 1)
            p.rectangle((40, STREET - 12, 47, STREET), 1); p.rectangle((38, STREET - 9, 49, STREET - 7), 1)
        self.still = f

    def _digits(self, d, y, text):
        """Light bulbs again, in a black window."""
        big = font(24, "Monaco", "bold")
        w = 16 * len(text)
        x = 258 - w // 2
        d.rectangle((x - 8, y, x + w + 6, y + 34), 0)
        for n, c in enumerate(text):
            words(d, x + n * 16, y + 5, c, big)

    def _taxi(self, d, x, y, t, way=1):
        s = lambda pts: [(x + way * a, y + b) for a, b in pts]
        d.polygon(s([(-34, 0), (-34, -10), (-22, -12), (-14, -22), (10, -22), (19, -12), (33, -9), (34, 0)]), 1, 0)
        d.polygon(s([(-18, -12), (-12, -19), (-3, -19), (-3, -12)]), 0); d.polygon(s([(1, -12), (1, -19), (8, -19), (14, -12)]), 0)
        d.rectangle((x - 6, y - 27, x + 4, y - 23), 1, 0)
        for k in range(-30, 30, 6):                         # Checker cab
            d.rectangle((x + k, y - 9, x + k + 2, y - 7), 0); d.rectangle((x + k + 3, y - 6, x + k + 5, y - 4), 0)
        for a in (-20, 21):
            cx = x + way * a
            d.ellipse((cx - 7, y - 6, cx + 7, y + 8), 0, 1); d.ellipse((cx - 2, y - 1, cx + 2, y + 3), 1)

    def frame(self, i):
        t = i / FPS
        f = self.still.copy()
        owed = self.now + self.speed * t
        with pen(f) as d:
            self._digits(d, 58, f"${owed:,.0f}")
            self._digits(d, 150, f"${owed / HOMES:,.2f}"[:-3])
            x = (t * 92) % 760 - 120
            self._taxi(d, x, 304, t)
            self._taxi(d, W + 60 - (t * 70 + 210) % 700, 332, t, -1)
            for n, (at, speed) in enumerate(((60, 13), (300, -17), (420, 9))):        # people walking by
                px = (at + t * speed) % (W + 20) - 10
                step = 3 * np.sin(t * 8 + n)
                d.ellipse((px - 3, 249, px + 3, 255), 1, 0); d.rectangle((px - 3, 256, px + 3, 267), 1, 0)
                d.line((px, 267, px + step, 276), 1, 2); d.line((px, 267, px - step, 276), 1, 2)
        return f
