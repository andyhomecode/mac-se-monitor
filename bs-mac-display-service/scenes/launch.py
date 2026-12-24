"""The next rocket on its pad, with the big countdown clock from the press site. Late ones are shown going up."""
import datetime as dt
import time

import numpy as np

import feeds
import logos
from paint import black, fill, lines, pattern, pen, shape, words
from screen import H, W, font
from world import Map

FPS, SECONDS = 15, 24
SEGMENTS = {c: s for c, s in zip("0123456789-", ("abcdef", "bc", "abged", "abgcd", "fgbc", "afgcd", "afgedc", "abc", "abcdefg", "abcdfg", "g"))}
GROUND = 286


def digit(d, x, y, ch, w=30, h=52, t=6):
    """Seven bars, like the clock by the grass at Kennedy."""
    m = h // 2
    bars = dict(a=(3, 0, w - 3, t), g=(3, m - t // 2, w - 3, m + t // 2), d=(3, h - t, w - 3, h), f=(0, 3, t, m - 2), b=(w - t, 3, w, m - 2),
                e=(0, m + 2, t, h - 3), c=(w - t, m + 2, w, h - 3))
    for k, (x0, y0, x1, y1) in bars.items():
        if k in SEGMENTS.get(ch, ""):
            d.rectangle((x + x0, y + y0, x + x1, y + y1), 1)


def rocket(d, x, base, kind):
    """Standing on base. Returns how tall it is."""
    n = kind.lower()
    if "starship" in n:
        tall, w = 178, 13
        d.polygon([(x - w, base), (x - w, base - 138), (x - 9, base - 160), (x, base - tall), (x + 9, base - 160), (x + w, base - 138), (x + w, base)], 1, 1)
        d.line((x - w, base - 86, x + w, base - 86), 0, 2)
        for a in (-1, 1):
            d.polygon([(x + a * w, base - 90), (x + a * (w + 9), base - 90), (x + a * (w + 8), base - 104), (x + a * w, base - 112)], 1, 1)
            d.polygon([(x + a * 11, base - 140), (x + a * 18, base - 142), (x + a * 10, base - 156)], 1, 1)
        return tall
    side = any(k in n for k in ("heavy", "long march 5", "long march 2f", "long march 3b", "ariane", "vulcan", "atlas", "delta", "soyuz", "h3", "lvm", "gslv", "pslv"))
    tall, w = (158, 9) if not any(k in n for k in ("electron", "ceres", "kuaizhou", "kinetica", "alpha", "vega")) else (120, 7)
    d.polygon([(x - w, base), (x - w, base - tall + 40), (x - w - 3, base - tall + 34), (x - w - 3, base - tall + 14), (x, base - tall), (x + w + 3, base - tall + 14),
               (x + w + 3, base - tall + 34), (x + w, base - tall + 40), (x + w, base)], 1, 1)
    d.rectangle((x - w, base - tall + 66, x + w, base - tall + 74), 0); d.line((x - w - 2, base - tall + 34, x + w + 2, base - tall + 34), 0)
    for k in range(3):
        d.line((x - 3, base - 20 - k * 8, x + 3, base - 20 - k * 8), 0)
    for a in (-1, 1):
        if side:
            bx = x + a * (w + 7)
            d.polygon([(bx - 5, base), (bx - 5, base - 62), (bx, base - 76), (bx + 5, base - 62), (bx + 5, base)], 1, 0)
        else:
            d.polygon([(x + a * w, base - 16), (x + a * (w + 6), base), (x + a * w, base)], 1, 1)
    return tall


class Launch:
    name, fps, seconds = "launch", FPS, SECONDS
    frames = FPS * SECONDS
    uses = needs = "launches",
    nothing = "no rockets are on the calendar."
    box, enter, title, splash = None, "wipe", "Launch", staticmethod(logos.nasa)

    def __init__(self, sample=False, when=None):
        d, _, _ = feeds.facts("launches", sample)
        self.now = time.time()
        some = [r for r in d["launches"] if r["time"] > self.now - 3600 and r["status"] not in ("Failure",)] or d["launches"][-1:]
        self.next, rest = some[0], some[1:4]
        self.up = self.next["time"] <= self.now or self.next["status"] in ("Success", "In Flight")
        r, small = self.next, font(9, "Geneva")
        f = black()
        rng = np.random.default_rng(3)
        for x, y in zip(rng.integers(4, 236, 60), rng.integers(4, 230, 60)):
            f[y, x] = True
        fill(f, shape([(0, GROUND), (0, 268), (40, 262), (90, 270), (150, 264), (240, 268), (240, GROUND)]), .2)
        fill(f, shape([(0, GROUND, ), (240, GROUND), (240, H), (0, H)]), "waves")
        f[GROUND:, :240] ^= True
        with pen(f) as d:
            d.rectangle((0, GROUND - 4, 240, GROUND), 1); d.rectangle((70, GROUND - 10, 170, GROUND - 4), 1)
            d.line((241, 0, 241, H), 1); d.line((243, 0, 243, H), 1)
            tower = 154                                     # the gantry
            for y in range(110, GROUND - 10, 12):
                d.line((tower, y, tower + 16, y + 12), 1); d.line((tower + 16, y, tower, y + 12), 1); d.line((tower, y, tower + 16, y), 1)
            d.rectangle((tower, 108, tower + 16, GROUND - 10), None, 1); d.line((tower + 8, 108, tower + 8, 88), 1, 2)
            if not self.up:
                for y in (150, 196):
                    d.rectangle((tower - 22, y, tower, y + 4), 0, 1)
            y = lines(d, 258, 10, 244, r["rocket"], font(24, "New York", "bold"), most=1, step=30)
            y = lines(d, 258, y, 244, r["mission"], font(12), most=2, step=15)
            place = r["place"].split(",")[0]
            lines(d, 258, y + 3, 244, f"{r['company']}, {place}", small, most=2, step=11)
            when = dt.datetime.fromtimestamp(r["time"]).astimezone()
            about = "" if r["precision"] in ("Second", "Minute") else "About " if r["precision"] == "Hour" else "Some time "
            words(d, 380, 196, f"{about}{when:%A, %B %-d, %-I:%M %p}" if about != "Some time " else f"Some time around {when:%B %-d}", small, 1, .5)
            if not self.up:
                d.rounded_rectangle((254, 104, 504, 192), 6, 0, 1); d.rounded_rectangle((257, 107, 501, 189), 4, 0, 1)
                for x, w in ((280, "DAYS"), (346, "HRS"), (408, "MIN"), (470, "SEC")):
                    words(d, x + 8, 175, w, small, 1, .5)
        if r["lat"] is not None:
            m = Map((256, 214, 246, 78), r["lon"] - 62, r["lon"] + 62, max(min(r["lat"] + 20, 80), -20) - 40, max(min(r["lat"] + 20, 80), -20))
            f[m.land] = pattern(.35)[m.land]; f[m.coast] = True
            self.spot = m.at(r["lon"], r["lat"])
        else:
            self.spot = None
        with pen(f) as d:
            if self.spot:
                d.rectangle((255, 213, 502, 292), None, 1)
            for n, q in enumerate(rest[:3]):
                t = dt.datetime.fromtimestamp(q["time"]).astimezone()
                words(d, 258, 297 + n * 14, f"{t:%a %-d}", small); lines(d, 298, 297 + n * 14, 200, f"{q['rocket']}: {q['mission']}", small, most=1)
        self.still = f

    def _smoke(self, f, x, y, t, much):
        """Puffs rolling out along the ground."""
        gy, gx = np.mgrid[0:H, 0:240]
        cloud = np.zeros((H, 240), bool)
        for n in range(14):
            age = (t * .5 + n / 14) % 1
            way = -1 if n % 2 else 1
            r = 5 + 15 * age * much
            cloud |= (gx - x - way * age * 90 * much) ** 2 + (gy - y + r * .4 + 6 * np.sin(n)) ** 2 < r * r
        cloud[GROUND:] = False
        f[:, :240][cloud] = pattern(.8)[:, :240][cloud]

    def frame(self, i):
        t = i / FPS
        f = self.still.copy()
        x, base = 122, GROUND - 10
        lift = 0
        if self.up:
            k = max(t % 12 - 2, 0)
            lift = 4.2 * k * k
            fire = t % 12 > 1
            if fire:
                self._smoke(f, x, GROUND - 6, t, min((t % 12 - 1) / 2, 1))
        with pen(f) as d:
            if base - lift > -10:
                if self.up and t % 12 > 1:
                    long = 34 + 12 * np.sin(i * 2.1)
                    d.polygon([(x - 7, base - lift), (x + 7, base - lift), (x + 2, base - lift + long), (x, base - lift + long + 8), (x - 2, base - lift + long)], 1)
                rocket(d, x, base - lift, self.next["rocket"])
            if self.up:
                words(d, 380, 124, "Liftoff!", font(36, "New York", "bold"), 1, .5)
                words(d, 380, 166, "It went up a little while ago", font(12), 1, .5)
            else:
                left = max(int(self.next["time"] - self.now - t), 0)
                for px, n in ((264, left // 86400), (330, left // 3600 % 24), (392, left // 60 % 60), (454, left % 60)):
                    s = f"{n:02d}"[-2:]
                    for c, ch in enumerate(s):
                        digit(d, px + c * 23, 118, ch, 18, 48, 5)
                for px in (382, 444):
                    d.rectangle((px, 132, px + 3, 135), 1); d.rectangle((px, 149, px + 3, 152), 1)
            if self.spot and i // 5 % 3:
                sx, sy = self.spot
                d.ellipse((sx - 5, sy - 5, sx + 5, sy + 5), 0, 1); d.ellipse((sx - 2, sy - 2, sx + 2, sy + 2), 1)
        if not self.up:                                     # it breathes a little oxygen
            gy, gx = np.mgrid[0:H, 0:240]
            for n in range(5):
                age = (t * .3 + n / 5) % 1
                r = 2 + 6 * age
                puff = (gx - x + 14 + age * 40) ** 2 + (gy - 214 + age * 10 + 3 * np.sin(n + t)) ** 2 < r * r
                f[:, :240][puff] = pattern(.6 * (1 - age))[:, :240][puff]
        return f
