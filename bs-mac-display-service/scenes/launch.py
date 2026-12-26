"""The next few rockets on their pads, each with the big countdown clock from the press site. One whose time has come goes up.

A click says what it's carrying, whose it is, and where it's going up from."""
import datetime as dt
import time

import numpy as np

import art
import feeds
import logos
from paint import black, fill, large, paragraph, pattern, pen, shape, words
from scenes.slides import Slides
from screen import H, W, font
from world import Map

FPS, EACH, MOST = 15, 9, 4
SEGMENTS = {c: s for c, s in zip("0123456789-", ("abcdef", "bc", "abged", "abgcd", "fgbc", "afgcd", "afgedc", "abc", "abcdefg", "abcdfg", "g"))}
GROUND, SIDE, PAD = 300, 178, 88                           # the ground, how much of the screen is outdoors, and where the rocket stands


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


class Launch(Slides):
    name, fps = "launch", FPS
    extra_for = 8
    uses = needs = "launches",
    nothing = "no rockets are on the calendar."
    box, enter, title, splash = None, "wipe", "Launch", staticmethod(logos.nasa)

    def __init__(self, sample=False, when=None):
        d, _, _ = feeds.facts("launches", sample)
        self.now = time.time()
        self.some = ([r for r in d["launches"] if r["time"] > self.now - 3600 and r["status"] not in ("Failure",)] or d["launches"][-1:])[:MOST]
        self.pics = [self._rocket(r["rocket"]) for r in self.some]
        self.pad = self._pad()
        self.lay_out([lambda t, k=k: self._launch(k, t) for k in range(len(self.some))], EACH)

    @staticmethod
    def _rocket(kind):
        """One, half again as large as it's drawn: (ink, mask)."""
        f, x, base = black(), 100, 200
        with pen(f) as d:
            tall = rocket(d, x, base, kind)
        size = 270 if tall > 170 else 246 if tall > 150 else 200
        part = f[base - tall:base + 1, x - 30:x + 31]
        rows, cols = np.arange(size) * len(part) // size, np.arange(size * 61 // len(part)) * len(part) // size
        ink = part[rows][:, cols]
        return ink, ink

    def _pad(self):
        f = black()
        rng = np.random.default_rng(3)
        for x, y in zip(rng.integers(4, SIDE - 6, 40), rng.integers(4, 260, 40)):
            f[y:y + 2, x:x + 2] = True
        fill(f, shape([(0, GROUND), (SIDE, GROUND), (SIDE, H), (0, H)]), "waves")
        f[GROUND:, :SIDE] ^= True
        with pen(f) as d:
            d.rectangle((0, GROUND - 5, SIDE, GROUND), 1); d.rectangle((30, GROUND - 13, 156, GROUND - 5), 1)
            for y in range(70, GROUND - 20, 22):            # the gantry
                d.line((132, y, 154, y + 22), 1, 2); d.line((154, y, 132, y + 22), 1, 2)
            d.rectangle((132, 66, 154, GROUND - 13), None, 1, 3); d.line((143, 66, 143, 34), 1, 3)
            d.line((SIDE, 0, SIDE, H), 1, 3)
        return f

    def _smoke(self, f, t, much):
        """Puffs rolling out along the ground."""
        gy, gx = np.mgrid[0:H, 0:SIDE]
        cloud = np.zeros((H, SIDE), bool)
        for n in range(14):
            age = (t * .5 + n / 14) % 1
            r = 8 + 24 * age * much
            cloud |= (gx - PAD - (-1 if n % 2 else 1) * age * 100 * much) ** 2 + (gy - GROUND + 8 + r * .4 + 6 * np.sin(n)) ** 2 < r * r
        cloud[GROUND:] = False
        f[:, :SIDE][cloud] = pattern(.8)[:, :SIDE][cloud]

    def _launch(self, k, t):
        r, pic, f = self.some[k], self.pics[k], self.pad.copy()
        left = r["time"] - self.now - t - sum(self.lasts[:k]) / FPS
        exact = r["precision"] in ("Second", "Minute", "Hour")
        up = r["status"] in ("Success", "In Flight") or left <= 0 and exact
        since = t if r["status"] in ("Success", "In Flight") or -left > EACH else -left
        lift = int(5 * max(since - 1.5, 0) ** 2) if up else 0
        tall, wide = pic[0].shape
        top = GROUND - 13 - tall - lift
        if not up:
            with pen(f) as d:
                for y in (GROUND - 100, GROUND - 170):      # arms holding it
                    d.rectangle((PAD + 8, y, 132, y + 5), 1)
        art.stamp(f, pic, PAD - wide // 2, top)
        if up and since > .5:
            self._smoke(f, t, min((since - .5) / 2, 1))
            with pen(f) as d:
                y, long = top + tall, 54 + 16 * np.sin(t * 31)
                d.polygon([(PAD - 12, y), (PAD + 12, y), (PAD + 4, y + long), (PAD, y + long + 12), (PAD - 4, y + long)], 1)
        f[:, SIDE + 2:] = False
        x, room = SIDE + 14, W - SIDE - 22
        with pen(f) as d:
            if not up:                                      # it breathes a little oxygen
                for n in range(4):
                    age = (t * .3 + n / 4) % 1
                    q = 3 + 7 * age
                    cx, cy = PAD - 22 - age * 46, 176 - age * 14
                    d.ellipse((cx - q, cy - q, cx + q, cy + q), int(age < .7), 1)
            words(d, x, 8, "Next up" if k == 0 else "And then", font(24, "New York"))
            paragraph(d, x, 40, r["rocket"].replace(" Block 5", ""), room, 116, (48, 36), name="New York")
            if up:
                large(d, x, 186, "Liftoff!", room, (84, 72), style="bold")
            elif not exact:
                words(d, x, 180, "Some time around", font(24, "New York")); large(d, x, 214, f"{dt.datetime.fromtimestamp(r['time']):%B %-d}", room, (72, 60, 48), style="bold")
            elif left >= 86400:
                n = round(left / 86400)
                large(d, x, 166, f"{n} day{'s' * (n != 1)}", room, (84, 72, 60), style="bold")
                words(d, x, 270, f"{dt.datetime.fromtimestamp(r['time']):%A, %-I %p}", font(36, "New York"))
            else:
                n = int(left)
                for px, v in ((x + 2, n // 3600), (x + 112, n // 60 % 60), (x + 222, n % 60)):
                    for c, ch in enumerate(f"{v:02d}"):
                        digit(d, px + c * 48, 180, ch, 38, 84, 9)
                for px in (x + 98, x + 208):
                    d.rectangle((px, 206, px + 6, 212), 1); d.rectangle((px, 234, px + 6, 240), 1)
                words(d, x + 2, 284, "and counting", font(36, "New York"))
        return f

    def more(self, n, age):
        """What it's carrying, and where from."""
        r, f = self.some[n], black()
        if r["lat"] is not None:
            south = max(min(r["lat"] + 28, 84), -4) - 56
            m = Map((0, 0, W, 214), r["lon"] - 66, r["lon"] + 66, south, south + 56)
            f[m.land] = pattern(.35)[m.land]; f[m.coast] = True
            x, y = m.at(r["lon"], r["lat"])
            q = 10 + age * 14 % 18
            with pen(f) as d:
                d.ellipse((x - q, y - q, x + q, y + q), 0, 1, 3); d.ellipse((x - 7, y - 7, x + 7, y + 7), 1, 0, 2)
        with pen(f) as d:
            d.rectangle((0, 210, W, H), 0); d.line((0, 210, W, 210), 1, 3)
            paragraph(d, 12, 216, r["mission"], W - 24, 84, (48, 36), name="New York")
            large(d, 12, 308, r["place"].split(",")[0], W - 24, (24,))
        return f
