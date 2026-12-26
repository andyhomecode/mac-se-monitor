"""The next few rockets on their pads, drawn with a beam: lines, and nothing else, like the displays NASA had in the 1970s. A clock counts down, and one
whose time has come goes up.

A click says what it's carrying and shows the Earth from over the place that it's going up from."""
import datetime as dt
import time

import numpy as np

import feeds
import logos
from paint import black, pen
from scenes.slides import Slides
from screen import H, W
from vector import Globe, width, wrapped, write

FPS, EACH, MOST = 15, 9, 4
GROUND, SIDE, PAD = 284, 180, 88                            # the horizon, how much of the screen is outdoors, and where the rocket stands
LEFT, ROOM = SIDE + 14, W - SIDE - 24                       # where the words start, and how wide they can be


def outline(kind):
    """(how tall it is, [the lines of one half of it, from the middle out]). x, and y up from its foot. The other half's the same."""
    n = kind.lower()
    if "starship" in n:
        return 268, [[(0, 268), (8, 258), (14, 240), (18, 212), (18, 0), (0, 0)], [(0, 130), (18, 130)], [(0, 138), (18, 138)], [(18, 138), (30, 138), (29, 158), (18, 170)], [(15, 214), (26, 212), (12, 246)],
                     [(18, 116), (24, 116), (24, 108), (18, 108)], [(7, 0), (7, 12), (0, 12)], [(14, 0), (14, 8), (7, 12)]]
    small = any(k in n for k in ("electron", "ceres", "kuaizhou", "kinetica", "alpha", "vega"))
    side = any(k in n for k in ("heavy", "long march 5", "long march 2f", "long march 3b", "ariane", "vulcan", "atlas", "delta", "soyuz", "h3", "lvm", "gslv", "pslv", "sls"))
    t, w = (196, 10) if small else (244, 13)
    body = [[(0, t), (5, t - 6), (w + 4, t - 26), (w + 4, t - 56), (w, t - 66), (w, 8), (w - 3, 0), (0, 0)], [(0, t - 26), (w + 4, t - 26)], [(0, t - 56), (w + 4, t - 56)], [(0, t - 66), (w, t - 66)],
            [(0, t - 112), (w, t - 112)], [(0, t - 122), (w, t - 122)], [(4, t - 112), (4, t - 122)], [(0, 24), (w, 24)], [(5, 24), (5, 0)]]
    if side:
        a, b, up = w + 4, w + 20, 112
        body += [[(a, 6), (a, up - 18), ((a + b) / 2, up), (b, up - 18), (b, 6), (a, 6)], [(a, up - 18), (b, up - 18)], [(a, 26), (b, 26)], [(w, 70), (a, 70)], [(w, 18), (a, 18)], [(a + 3, 6), (a, -2), (b, -2), (b - 3, 6)]]
    else:
        body += [[(w, 34), (w + 11, 0), (w, 0)], [(w, 14), (w + 5, 14)]]
    return t, body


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
        self.shapes = [outline(r["rocket"]) for r in self.some]
        self.pad = self._pad()
        self.lay_out([lambda t, k=k: self._launch(k, t) for k in range(len(self.some))], EACH)

    @staticmethod
    def _pad():
        """The plain it stands on, in perspective, the tower beside it, and the stars."""
        f = black()
        rng = np.random.default_rng(3)
        for x, y in zip(rng.integers(4, SIDE - 6, 34), rng.integers(4, GROUND - 30, 34)):
            f[y:y + 2, x:x + 2] = True
        with pen(f) as d:
            d.line((0, GROUND, SIDE, GROUND), 1, 2)
            for y in (6, 15, 29, 50):
                d.line((0, GROUND + y, SIDE, GROUND + y), 1)
            for n in range(-14, 15):
                d.line((PAD + n * 14, GROUND, PAD + n * 60, H), 1)
            d.rectangle((SIDE, 0, W, H), 0)
            a, b, top = 134, 156, 40                        # the tower
            d.rectangle((a, top, b, GROUND), 0, 1, 2)
            for y in range(top, GROUND - 12, 24):
                d.line((a, y, b, y), 1); d.line((a, y, b, y + 24), 1); d.line((b, y, a, y + 24), 1)
            d.line((145, top, 145, 14), 1, 2); d.line((a, top, 145, 26), 1); d.line((b, top, 145, 26), 1)
            d.rectangle((SIDE, 0, SIDE + 1, H), 1)
        return f

    @staticmethod
    def _draw(d, shape, foot):
        """The rocket, with nothing showing through it."""
        for ink in (0, 1):
            for run in shape:
                for a in (-1, 1):
                    pts = [(round(PAD + a * x), round(foot - y)) for x, y in run]
                    if ink:
                        d.line(pts, 1, 2)
                    elif len(pts) > 3:
                        d.polygon([(PAD, pts[0][1]), *pts, (PAD, pts[-1][1])] if run[0][0] == 0 and run[-1][0] == 0 else pts, 0)

    @staticmethod
    def _tall(text, room, sizes):
        """The largest of those that fits on a line."""
        return next((s for s in sizes if width(text, s) <= room), sizes[-1])

    def _launch(self, k, t):
        r, (tall, shape), f = self.some[k], self.shapes[k], self.pad.copy()
        left = r["time"] - self.now - t - sum(self.lasts[:k]) / FPS
        exact = r["precision"] in ("Second", "Minute", "Hour")
        up = r["status"] in ("Success", "In Flight") or left <= 0 and exact
        since = t if r["status"] in ("Success", "In Flight") or -left > EACH else -left
        lift = int(5 * max(since - 1.5, 0) ** 2) if up else 0
        foot = GROUND - 8 - lift
        beam = black()
        with pen(beam) as d:
            if not up:
                for y in (GROUND - 96, GROUND - 160):       # arms holding it
                    d.rectangle((PAD + 4, y, 134, y + 7), 0, 1); d.line((PAD + 4, y + 7, 134, y), 1)
            if up and since > .5:                           # fire, and rings of smoke going out along the ground
                rng = np.random.default_rng(int(t * FPS))
                for n in range(9):
                    x = PAD + (n - 4) * 2.4
                    d.line((x, foot + 4, PAD + (n - 4) * 5, foot + 40 + (4 - abs(n - 4)) * 12 + rng.uniform(-10, 14)), 1, 2)
                for n in range(8):
                    age = (t * .4 + n / 8) % 1
                    much = min((since - .5) / 2, 1)
                    for a in (-1, 1):
                        x, q = PAD + a * (14 + age * 90 * much), 5 + 20 * age * much
                        d.arc((x - q, GROUND - q * 1.4, x + q, GROUND + q * .6), 180, 360, 1, 1 + (age < .6))
            d.rectangle((PAD - 34, GROUND - 6, PAD + 34, GROUND), 0, 1, 2)
            self._draw(d, shape, foot)
            if not up:                                      # it breathes a little oxygen
                for n in range(4):
                    age = (t * .3 + n / 4) % 1
                    q, x, y = 3 + 7 * age, PAD - 24 - age * 44, 160 - age * 14
                    d.ellipse((x - q, y - q, x + q, y + q), None, 1)
        under = black()                                     # what the arms, the rocket and its fire are in front of
        with pen(under) as d:
            for run in shape:
                if len(run) > 3:
                    for a in (-1, 1):
                        pts = [(round(PAD + a * x), round(foot - y)) for x, y in run]
                        d.polygon([(PAD, pts[0][1]), *pts, (PAD, pts[-1][1])] if run[0][0] == 0 and run[-1][0] == 0 else pts, 1)
            d.rectangle((PAD - 34, GROUND - 6, PAD + 34, GROUND), 1)
        f[:, :SIDE] = f[:, :SIDE] & ~under[:, :SIDE] | beam[:, :SIDE]
        with pen(f) as d:
            write(d, LEFT, 12, "Next launch" if k == 0 else "And then", 18)
            name = r["rocket"].replace(" Block 5", "")
            for tall in (36, 30, 24):
                rows = wrapped(name, tall, ROOM)
                if len(rows) < 3 and max(width(row, tall) for row in rows) <= ROOM:
                    break
            for n, row in enumerate(rows[:3]):
                write(d, LEFT, 48 + n * (tall + 14), row, tall, 1, 3)
            d.line((LEFT, 158, W - 10, 158), 1)
            if up:
                write(d, LEFT, 192, "Liftoff", self._tall("Liftoff", ROOM, (54, 48, 42)), 1, 5 if int(t * 3) % 3 else 2)
            elif not exact:
                day = f"{dt.datetime.fromtimestamp(r['time']):%B %-d}"
                write(d, LEFT, 178, "Some time around", 18); write(d, LEFT, 220, day, self._tall(day, ROOM, (54, 48, 42, 36, 30, 24)), 1, 4)
            elif left >= 86400:
                n, when = round(left / 86400), f"{dt.datetime.fromtimestamp(r['time']):%A, %-I %p}"
                days = f"{n} day{'s' * (n != 1)}"
                write(d, LEFT, 178, "T minus", 18); write(d, LEFT, 214, days, self._tall(days, ROOM, (60, 54, 48, 42)), 1, 5); write(d, LEFT, 302, when, self._tall(when, ROOM, (24, 20, 18)))
            else:
                n = int(left)
                clock = f"{n // 3600:02d}:{n // 60 % 60:02d}:{n % 60:02d}"
                write(d, LEFT, 178, "T minus", 18); write(d, LEFT, 220, clock, self._tall(clock, ROOM, (48, 45, 42, 39, 36)), 1, 4); write(d, LEFT, 302, "And counting", 24)
        return f

    def more(self, n, age):
        """What it's carrying, and where from: the Earth, closing in on the pad."""
        r, f = self.some[n], black()
        with pen(f) as d:
            if r["lat"] is not None:
                go = 1 - (1 - min(age / 2.5, 1)) ** 3
                g = Globe(r["lon"] - 50 * (1 - go), r["lat"] * (.3 + .55 * go), 92 + 16 * go, 128, 118)
                g.draw(d)
                x, y, seen = g.at(r["lon"], r["lat"])
                if seen:
                    q = 8 + age * 14 % 16
                    d.ellipse((x - q, y - q, x + q, y + q), None, 1, 2); d.rectangle((x - 3, y - 3, x + 3, y + 3), 1)
            d.rectangle((0, 234, W, H), 0); d.line((0, 234, W, 234), 1, 2)
            place = r["place"].split(",")[0]
            for tall in (24, 20, 18):
                rows = wrapped(place, tall, W - 270)
                if len(rows) < 5:
                    break
            write(d, 262, 20, "From", 18)
            for k, row in enumerate(rows[:5]):
                write(d, 262, 56 + k * (tall + 12), row, tall)
            for tall in (36, 30, 24, 20):
                rows = wrapped(r["mission"], tall, W - 28)
                if len(rows) < 3:
                    break
            for k, row in enumerate(rows[:2]):
                write(d, 14, 248 + (0 if len(rows) > 1 else 18) + k * (tall + 12), row, tall, 1, 3)
        return f
