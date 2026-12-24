"""What's keeping the lights on in New York State right now: a hundred light bulbs, shared out by where the electricity comes from."""
import datetime as dt

import numpy as np

import art
import feeds
import icons
from paint import black, pen, words
from screen import W, font

FPS, SECONDS = 15, 18
NAMES = (("hydro", "Falling water"), ("nuclear", "Splitting atoms"), ("gas_oil", "Gas and oil"), ("wind", "Wind"), ("other", "Everything else"))


def shares(mw, of=100):
    """Whole numbers that add up to exactly `of`."""
    total = sum(mw.values())
    exact = {k: v / total * of for k, v in mw.items()}
    out = {k: int(v) for k, v in exact.items()}
    for k in sorted(exact, key=lambda k: out[k] - exact[k])[:of - sum(out.values())]:
        out[k] += 1
    return out


class Power:
    name, fps, seconds, frames = "power", FPS, SECONDS, FPS * SECONDS
    uses = needs = "power",
    box, enter, title = None, "checkerboard", "Power"
    loading = "Changing the bulbs\u2026", art.bigger(icons.BULB)

    def __init__(self, sample=False, when=None):
        d, at, _ = feeds.facts("power", sample)
        mw = {k: max(v, 0) for k, v in d["megawatts"].items()}
        self.total, share = sum(mw.values()), shares(mw)
        self.rows = sorted([(k, name, share[k], mw[k]) for k, name in NAMES if share[k]], key=lambda r: -r[2])
        mask = art.cairo("?")[1]
        self.off, self.on = art.cairo("?", 1, night=True), (mask, mask)
        f = black()
        small = font(9, "Geneva")
        self.spots = []
        with pen(f) as p:
            words(p, 18, 8, "New York State is running on", font(12)); words(p, 18, 24, f"{self.total:,} megawatts", font(24, "New York", "bold"))
            words(p, W - 18, 10, f"{dt.datetime.fromtimestamp(at):%A %-I:%M %p}", small, 1, 1); words(p, W - 18, 24, f"{self.total * 1000 // 1650:,}", font(18, "New York", "bold"), 1, 1)
            words(p, W - 18, 44, "hair dryers", small, 1, 1)
            p.line((18, 58, W - 18, 58), 1)
            y = 64
            for kind, name, count, power in self.rows:
                tall = 34 + 22 * ((count - 1) // 20)
                self.spots.append((kind, y + tall // 2, count))
                words(p, 66, y, name, font(12)); words(p, 66, y + 15, f"{count}%  {power:,} MW", small)
                y += max(tall, 40) + 6
        self.still = f
        # bulbs in the order they light up
        self.bulbs, y = [], 64
        for _, _, count, _ in self.rows:
            tall = 34 + 22 * ((count - 1) // 20)
            self.bulbs += [(176 + b % 20 * 16, y + 3 + b // 20 * 22) for b in range(count)]
            y += max(tall, 40) + 6

    def _plant(self, d, kind, y, t):
        """A little moving picture of each kind, in the left margin."""
        x = 38
        if kind == "wind":
            d.line((x, y - 4, x, y + 18), 1, 3)
            for k in range(3):
                a = t * 2.2 + k * 2.094
                d.line((x, y - 4, x + 15 * np.cos(a), y - 4 + 15 * np.sin(a)), 1, 3)
        elif kind == "hydro":
            d.polygon([(x - 18, y - 12), (x - 4, y - 12), (x + 6, y + 16), (x - 18, y + 16)], 1)
            for k in range(5):
                q = (t * .9 + k / 5) % 1
                d.line((x - 1 + q * 11, y - 12 + 28 * q, x + 3 + q * 13, y - 7 + 28 * min(q + .1, 1)), 1, 2)
            d.line((x + 4, y + 17, x + 22, y + 17), 1, 2)
        elif kind == "nuclear":
            d.polygon([(x - 13, y + 17), (x - 8, y + 2), (x - 9, y - 6), (x + 9, y - 6), (x + 8, y + 2), (x + 13, y + 17)], 1)
            for k in range(3):
                q = (t * .5 + k / 3) % 1
                r = 3 + 5 * q
                d.ellipse((x + 6 * q - r, y - 9 - 9 * q - r, x + 6 * q + r, y - 9 - 9 * q + r), 0, 1)
        elif kind == "gas_oil":
            flame = 3 * np.sin(t * 9)
            d.polygon([(x - 11, y + 10), (x - 9, y - 2), (x - 3 + flame, y - 16), (x + 2, y - 4), (x + 8 - flame / 2, y - 10), (x + 11, y + 4), (x + 8, y + 13), (x - 8, y + 13)], 1)
            d.polygon([(x - 4, y + 11), (x - 1 + flame / 2, y), (x + 4, y + 11)], 0); d.line((x - 14, y + 17, x + 14, y + 17), 1, 2)
        else:
            d.rectangle((x - 14, y - 6, x + 14, y + 10), None, 1)
            for k in (-7, 0, 7):
                d.line((x + k, y - 6, x + k, y + 10), 1)
            d.line((x - 14, y + 2, x + 14, y + 2), 1); d.line((x, y + 10, x, y + 17), 1, 2)

    def frame(self, i):
        t = i / FPS
        f = self.still.copy()
        lit = int(t * 22)
        for n, (x, y) in enumerate(self.bulbs):
            flicker = n % 37 == int(t * 3) % 37 and i % 4 < 2
            art.stamp(f, self.on if n < lit and not flicker else self.off, x, y)
        with pen(f) as d:
            for kind, y, _ in self.spots:
                self._plant(d, kind, y, t)
        return f
