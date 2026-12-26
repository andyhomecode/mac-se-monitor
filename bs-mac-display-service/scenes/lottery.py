"""New York's last lottery drawings, on television at a quarter past eleven at night: a tank of ping-pong balls, and one after another comes up the pipe.

A page for each game. A click gives the odds, and how long you'd have to keep at it, near enough."""
import datetime as dt
import math

import numpy as np

import art
import feeds
import icons
from paint import black, large, pattern, pen, shape, words
from scenes.slides import Slides
from screen import H, W, font

FPS, EACH, FIRST, NEXT = 15, 9, .5, .7                      # when the first ball comes, and each one after it
# One ticket's chance at the top prize, as of 2026, and about what one costs
ODDS = dict(powerball=292_201_338, mega_millions=290_472_336, lotto=45_057_474, take_5=575_757, numbers=1_000)
TANK, R = (256, 122), 70                                    # the glass ball they jump about in
TRAY = 274                                                  # the middle of the balls, once they're out


class Lottery(Slides):
    name, fps = "lottery", FPS
    extra_for = 8
    uses = needs = "lottery",
    box, enter, title = None, "venetian blinds", "Lottery"
    loading = "Buying one, just in case\u2026", art.bigger(icons.BALLS)
    holds = True

    def __init__(self, sample=False, when=None):
        d, _, _ = feeds.facts("lottery", sample, when)
        self.games = d["games"]
        if not self.games:
            raise feeds.Nothing("no drawings")
        r = np.random.default_rng(1130)
        self.speed, self.phase = r.uniform(4, 9, (26, 2)), r.uniform(0, 6.28, (26, 2))
        self.still = self._studio()
        self.lay_out([lambda t, g=g: self._draw(g, t) for g in self.games], EACH)

    @staticmethod
    def _studio():
        f, curtain = black(), np.zeros((H, W), bool)
        curtain[52:216] = (np.sin(np.arange(W) / 9) > .2)[None]
        f[curtain] = pattern(.25)[curtain]
        tx, ty = TANK
        clear = shape((tx - R - 12, ty - R - 12, tx + R + 12, ty + R + 12), "ellipse")
        f[clear] = False
        with pen(f) as d:
            d.polygon([(tx - 40, ty + R - 8), (tx + 40, ty + R - 8), (tx + 56, 216), (tx - 56, 216)], 1, 0)
            words(d, tx, 194, "NEW YORK", font(12), 0, .5)
            d.ellipse((tx - R - 4, ty - R - 4, tx + R + 4, ty + R + 4), 0, 1, 3)
            d.rectangle((0, 216, W, 219), 1)
        return f

    def _ball(self, d, x, y, r, number, dark):
        d.ellipse((x - r, y - r, x + r, y + r), int(not dark), 1, 3)
        if number is not None:
            size = 48 if r >= 34 else 36
            words(d, x + 1, y - font(size, "New York", "bold").line / 2 + 1, number, font(size, "New York", "bold"), int(dark), .5)

    def _draw(self, g, t):
        f = self.still.copy()
        balls = [(n, False) for n in g["numbers"]] + ([(g["bonus"], True)] if g["bonus"] is not None else [])
        many = len(balls)
        step = min(84, (W - 16) / many)
        r = int(step / 2 - 3)
        left = W / 2 - step * (many - 1) / 2
        tx, ty = TANK
        # those still in the tank, blown about
        sway = np.sin(self.speed * t + self.phase) + .6 * np.sin(self.speed * 1.7 * t + self.phase * 2)
        sway *= (R - 14) / np.maximum(np.hypot(*sway.T), 1)[:, None]
        date = dt.date.fromisoformat(g["date"])
        with pen(f) as d:
            for x, y in sway:
                x, y = tx + x, ty + y
                d.ellipse((x - 9, y - 9, x + 9, y + 9), 1, 0, 2)
            large(d, 10, 2, g["name"], 290, (48, 36), style="bold")
            words(d, W - 10, 14, f"{date:%A}", font(24, "New York", "bold"), 1, 1)
            for n, (number, dark) in enumerate(balls):
                k = (t - FIRST - n * NEXT) / .55
                if k <= 0:
                    break
                to = left + n * step
                if k < 1:                                   # out of the tank and over
                    self._ball(d, tx + (to - tx) * k, ty + (TRAY - ty) * (2.2 * k * k - 1.2 * k), 10 + (r - 10) * k, number if k > .7 else None, dark)
                else:                                       # and it bounces
                    self._ball(d, to, TRAY - 30 * math.exp(-(k - 1) * 1.6) * abs(math.sin((k - 1) * 4)), r, number, dark)
        return f

    def more(self, n, age):
        """Whether to."""
        g = self.games[n]
        odds = ODDS.get(g["game"])
        if not odds:
            return None
        f = black()
        years = odds / 365.25
        long = f"{years:,.0f} years"
        since = next((w for least, w in ((400_000, "Since before there were people"), (116_000, "Since before the last Ice Age"), (1_550, "Since the Romans"), (0, "And it pays $500")) if years >= least))
        with pen(f) as d:
            words(d, W / 2, 4, "Your chance: one in", font(36, "New York"), 1, .5)
            large(d, W / 2, 48, f"{odds:,}", W - 16, (96, 84, 72, 60, 48), 1, .5, style="bold")
            d.line((20, 166, W - 20, 166), 1, 2)
            words(d, W / 2, 178, "A ticket every day would take", font(24, "New York"), 1, .5)
            large(d, W / 2, 212, long, W - 16, (60, 48), 1, .5, style="bold")
            words(d, W / 2, 296, since, font(24, "New York"), 1, .5)
        return f
