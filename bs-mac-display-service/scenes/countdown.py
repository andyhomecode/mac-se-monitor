"""Waiting. In December, for Santa, who's checking the roofs already; then for the ball to drop in Times Square."""
import time

import numpy as np
from PIL import Image

import art
import feeds
import icons
from paint import black, pattern, pen, shape, words
from screen import H, W, font

FPS, SECONDS = 15, 20
HAPPY = {"Christmas": "Merry Christmas!", "New Year": "Happy New Year!"}


def left_until(then, now):
    s = max(int(then - now), 0)
    return s // 86400, s // 3600 % 24, s // 60 % 60, s % 60


class Countdown:
    name, fps, seconds, frames = "countdown", FPS, SECONDS, FPS * SECONDS
    uses = needs = "countdowns",
    nothing = "there is nothing to look forward to until December."
    box, enter, title = None, "iris", "Countdown"
    loading = "Wrapping presents\u2026", art.bigger(icons.TREE)

    def __init__(self, sample=False, when=None):
        d, _, _ = feeds.facts("countdowns", sample)
        if not d["countdowns"]:
            raise feeds.Nothing
        c = d["countdowns"][0]
        self.what, self.then, self.now = c["name"], c["time"], (when.timestamp() if when else time.time())
        self.label = f"{c['name']} {c['year']}"
        self.new_year = "New Year" in self.what
        self.rng = np.random.default_rng(25)
        self.snow = [(self.rng.random() * W, self.rng.random() * H, 9 + self.rng.random() * 26, self.rng.random() * 6, n % 5 == 0) for n in range(110)]
        self.still = self._square() if self.new_year else self._town()

    # -- Christmas ---------------------------------------------------------------

    def _town(self):
        f = black()
        with pen(f) as d:
            d.ellipse((400, 18, 452, 70), 1)
            for x, y, r in ((416, 34, 5), (434, 46, 7), (424, 56, 3)):
                d.ellipse((x - r, y - r, x + r, y + r), 0)
            for x in range(0, W, 3):                         # a hill behind
                y = 262 - 20 * np.sin(x / 80) - 8 * np.sin(x / 31)
                d.line((x, y, x, 300), 1)
            for n, (x, w, h, roof) in enumerate(((4, 84, 58, 34), (104, 70, 74, 30), (196, 92, 52, 40), (308, 74, 66, 34), (400, 100, 56, 38))):
                y = 326 - h
                d.rectangle((x + 4, y, x + w - 4, 326), 0, 1)
                d.polygon([(x - 4, y), (x + w / 2, y - roof), (x + w + 4, y)], 1, 0)
                d.rectangle((x + w - 24, y - roof + 4, x + w - 12, y - 8), 0, 1); d.rectangle((x + w - 26, y - roof, x + w - 10, y - roof + 4), 1, 0)
                for k in range(2):
                    wx = x + 14 + k * (w - 44)
                    d.rectangle((wx, y + 10, wx + 14, y + 26), int(n != 2)); d.line((wx + 7, y + 10, wx + 7, y + 26), 0); d.line((wx, y + 18, wx + 14, y + 18), 0)
                d.rectangle((x + w // 2 - 7, 302, x + w // 2 + 7, 326), 1); d.ellipse((x + w // 2 - 4, 305, x + w // 2 + 4, 313), 0)
            d.rectangle((0, 326, W, H), 1)
        for x in (88, 180, 292, 386):
            tree = shape([(x + 8, 280), (x + 20, 328), (x - 4, 328)])
            f[tree] = pattern(.35)[tree]
        return f

    def _sleigh(self, d, x, y, t):
        for n in range(4):                                   # reindeer
            rx, ry = x + 58 + n * 28, y - 4 - 3 * np.sin(t * 5 - n)
            kick = 5 * np.sin(t * 11 + n * 1.6)
            d.ellipse((rx - 9, ry - 4, rx + 8, ry + 4), 1); d.line([(rx + 7, ry), (rx + 12, ry - 8), (rx + 17, ry - 7)], 1, 3)
            d.line([(rx + 11, ry - 9), (rx + 9, ry - 16)], 1); d.line([(rx + 10, ry - 12), (rx + 14, ry - 16)], 1)
            for leg, s in ((-7, 1), (-4, -1), (4, 1), (7, -1)):
                d.line((rx + leg, ry + 2, rx + leg + kick * s, ry + 11), 1)
            if n == 3:
                d.ellipse((rx + 16, ry - 9, rx + 21, ry - 4), int(t * 3) % 2, 1)
        d.line((x + 20, y - 6, x + 150, y - 6), 1)
        d.polygon([(x - 26, y - 14), (x - 18, y + 4), (x + 18, y + 4), (x + 26, y - 8), (x + 18, y - 4), (x - 14, y - 4)], 1)
        d.line([(x - 26, y + 10), (x + 24, y + 10), (x + 31, y + 3)], 1, 2); d.line((x - 12, y + 4, x - 12, y + 10), 1); d.line((x + 12, y + 4, x + 12, y + 10), 1)
        d.ellipse((x - 26, y - 26, x - 6, y - 4), 1, 0)       # the sack
        d.ellipse((x - 5, y - 18, x + 12, y - 2), 1, 0); d.ellipse((x, y - 27, x + 10, y - 17), 1, 0)       # himself
        d.polygon([(x - 1, y - 24), (x + 10, y - 25), (x - 5, y - 35)], 1, 0); d.ellipse((x - 8, y - 38, x - 3, y - 33), 1)
        d.line((x + 6, y - 11, x + 20, y - 13 - 3 * np.sin(t * 6)), 1, 2)

    # -- New Year ----------------------------------------------------------------

    def _square(self):
        f = black()
        with pen(f) as d:
            rng = np.random.default_rng(42)
            for x, w, h in ((0, 70, 230), (60, 60, 170), (122, 50, 120), (340, 54, 130), (390, 64, 190), (448, 64, 244)):
                y = H - 30 - h
                d.rectangle((x, y, x + w, H), 0, 1)
                for a in range(x + 6, x + w - 5, 9):
                    for b in range(y + 7, H - 34, 12):
                        if rng.random() < .55:
                            d.rectangle((a, b, a + 4, b + 6), 1)
            d.rectangle((206, 190, 306, H), 0, 1)             # One Times Square, with its ribbon of lights
            for b in range(200, H - 40, 12):
                for a in range(213, 300, 11):
                    d.rectangle((a, b, a + 5, b + 6), int(rng.random() < .3))
            d.line((256, 22, 256, 190), 1, 3); d.polygon([(236, 190), (276, 190), (262, 172), (250, 172)], 1)
        return f

    def _ball(self, d, y, t):
        d.ellipse((234, y - 22, 278, y + 22), 0, 1)
        for a in range(-20, 24, 6):
            for b in range(-20, 24, 6):
                if a * a + b * b < 400 and (a + b + int(t * 6) * 6) % 18:
                    d.rectangle((256 + a - 1, y + b - 1, 256 + a + 1, y + b + 1), 1)
        for k in range(8):
            q = k * np.pi / 4 + t * .4
            d.line((256 + 27 * np.cos(q), y + 27 * np.sin(q), 256 + 33 * np.cos(q), y + 33 * np.sin(q)), 1)

    def _clock(self, d, left, y, t):
        """Days, hours, minutes, seconds, each on a card."""
        cells = [(v, n) for v, n in zip(left, ("day", "hour", "minute", "second"))]
        cells = cells[1:] if not left[0] else cells
        wide, x = 74, 256 - 37 * len(cells)
        for v, n in cells:
            d.rounded_rectangle((x + 3, y, x + wide - 4, y + 46), 5, 1, 0); d.line((x + 3, y + 23, x + wide - 4, y + 23), 0)
            words(d, x + wide / 2, y + 7, v, font(36, "New York"), 0, .5)
            words(d, x + wide / 2, y + 49, n + "s" * (v != 1), font(9, "Geneva", "bold"), 1, .5)
            x += wide

    def frame(self, i):
        t = i / FPS
        f = self.still.copy()
        left = left_until(self.then, self.now + t)
        there = self.then <= self.now + t
        with pen(f) as d:
            if self.new_year:
                hours = max(self.then - self.now - t, 0) / 86400
                self._ball(d, 164 if there else 54 + 80 * max(1 - hours, 0) ** 3, t)
                d.rectangle((206, 206, 306, 224), 0, 1)
                news = f"  HAPPY NEW YEAR  *  {self.label.upper()}  *"
                x = -(t * 40) % font(12).getlength(news)
                row = np.zeros((18, 99), bool)
                with pen(row) as r:
                    words(r, x, 3, news); words(r, x - font(12).getlength(news), 3, news)
                d.bitmap((207, 207), Image.fromarray(row), 1)
                for n in range(60):                          # the crowd
                    x, hop = n * 9 - 6 + n % 3, 3 * abs(np.sin(t * 5 + n * 1.7))
                    y = 326 + n % 3 * 5 - hop
                    d.ellipse((x, y, x + 9, y + 10), 1, 0); d.rectangle((x - 1, y + 9, x + 10, H + 9), 1, 0)
                    if n % 7 == 0:
                        d.polygon([(x + 1, y + 2), (x + 8, y + 2), (x + 4, y - 9)], 1, 0)
                for n, (sx, sy, speed, a, _) in enumerate(self.snow if there or left[0] == 0 else self.snow[:0]):      # confetti
                    y = (sy + t * speed * 2) % 330
                    d.rectangle((sx, y, sx + 2 + 2 * np.sin(t * 6 + a), y + 1), 1)
                self._shell(d, t, there)
                y = 268
                if there:
                    d.rectangle((116, 252, 396, 296), 0, 1); words(d, 256, 258, HAPPY["New Year"], font(24, "New York", "bold"), 1, .5)
                else:
                    d.rectangle((90, 246, 422, 316), 0, 1); self._clock(d, left, 250, t)
            else:
                for x, y, speed, a, big in self.snow:
                    sx, sy = (x + 10 * np.sin(t + a)) % W, (y + t * speed) % 326
                    d.rectangle((sx, sy, sx + big, sy + big), 1)
                x = (t * 46) % 760 - 170
                self._sleigh(d, x, 176 - 24 * np.sin(x / 110), t)
                if there:
                    words(d, 256, 40, HAPPY.get(self.what, self.what + "!"), font(48, "New York"), 1, .5)
                else:
                    self._clock(d, left, 18, t); words(d, 256, 82, f"until {self.what}", font(24, "New York"), 1, .5)
        return f

    def _shell(self, d, t, there):
        """Fireworks, once it's midnight."""
        for n in range(3 if there else 0):
            q = (t * .6 + n / 3) % 1
            x, y = (90, 420, 160)[n], (70, 60, 40)[n]
            for k in range(14):
                a = k * 2 * np.pi / 14
                for r in (q * 50, q * 50 - 5, q * 50 - 10):
                    if r > 0:
                        d.point((x + r * np.cos(a), y + r * np.sin(a) + 14 * q * q), 1)
