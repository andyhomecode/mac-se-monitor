"""This week's asteroids, as the 1979 arcade game. The names, sizes, speeds and distances are real; the shooting isn't needed,
since they all miss. Then a map of the last few that didn't, but were small enough to burn up."""
import datetime as dt

import numpy as np

import feeds
from paint import black, pattern, pen, words
from screen import H, W, font
from world import Map

FPS, EACH, MOST = 15, 7, 4
SIZES = ((8, "a refrigerator"), (17, "a car"), (30, "a garbage truck"), (50, "a city bus"), (85, "a subway car"), (130, "a blue whale"), (200, "a jumbo jet"),
         (400, "a football field"), (700, "the Washington Monument"), (1400, "the Empire State Building"), (1e9, "a small mountain"))
SHIP = ((12, 0), (-9, -7), (-6, 0), (-9, 7))


def like(feet):
    return next(name for most, name in SIZES if feet <= most)


class Asteroids:
    name, fps = "asteroids", FPS
    seconds = EACH * (MOST + 1)
    uses, needs = ("asteroids", "fireballs"), ("asteroids",)
    nothing = "nothing is coming anywhere near us this week."
    box, enter, title = None, "iris", "Asteroids"

    @staticmethod
    def splash(t):
        """The name, in the game's own wire-frame letters, coming at you."""
        f = np.zeros((120, 400), bool)
        with pen(f) as d:
            for back in range(5, -1, -1):
                s = max(3.4 - back * .35, .4) * min(t / .5 + .3, 1)
                letters = dict(A="04 10 24 23 03", S="20 00 02 22 24 04", T="00 20 10 14", E="20 00 04 24 04 02 12", R="04 00 20 22 02 24", O="00 20 24 04 00", I="00 20 10 14 04 24",
                               D="00 10 22 14 04 00")
                x = 200 - 9 * 11 * s / 2
                for ch in "ASTEROIDS":
                    pts = [(x + int(p[0]) * 4 * s, 60 + (int(p[1]) - 2) * 5 * s) for p in letters[ch].split()]
                    d.line(pts, 1 if back in (0, 5) else 0, 3 if back == 0 else 1)
                    x += 11 * s
        return f, np.ones_like(f)

    def __init__(self, sample=False, when=None):
        d, self.time, _ = feeds.facts("asteroids", sample)
        self.rocks = d["asteroids"][:MOST]
        balls = (feeds.maybe("fireballs", sample) or dict(fireballs=[]))["fireballs"]
        self.pages = len(self.rocks) + bool(balls)
        self.frames = FPS * EACH * self.pages
        rng = np.random.default_rng(1979)
        self.shapes = [[(np.cos(a) * r, np.sin(a) * r) for a, r in zip(np.arange(11) * 2 * np.pi / 11, rng.uniform(.68, 1.08, 11))] for _ in range(8)]
        self.drift = rng.uniform(-1, 1, (8, 5))
        self.map = self._map(balls) if balls else None

    def _size(self, r):
        return float(np.clip(14 + 20 * np.log10(max(r["feet_across"] or 30, 10) / 10), 14, 62))

    def _map(self, balls):
        f = black()
        m = Map((0, 26, W, 240), -180, 180, -84, 84)
        f[m.land] = pattern(.2)[m.land]; f[m.coast] = True
        with pen(f) as d:
            words(d, W / 2, 6, "GAME OVER FOR THESE", font(12), 1, .5)
            for b in reversed(balls):
                x, y = m.at(b["lon"], b["lat"])
                r = 3 + 3 * np.log10(1 + b["kilotons"] * 10)
                for a in np.arange(8) * np.pi / 4:
                    d.line((x + 2 * np.cos(a), y + 2 * np.sin(a), x + r * 1.6 * np.cos(a), y + r * 1.6 * np.sin(a)), 1)
                d.ellipse((x - 1, y - 1, x + 1, y + 1), 0)
            b = balls[0]
            self.last = m.at(b["lon"], b["lat"])
            big = max(balls, key=lambda b: b["kilotons"])
            day = lambda b: f"{dt.datetime.fromtimestamp(b['time']):%B %-d, %Y}"
            words(d, 14, 278, f"Fireballs, the last {len(balls)} seen by satellite", font(12))
            words(d, 14, 297, f"Newest: {day(b)}, {b['kilotons'] * 1000:,.0f} tons of TNT, {b['altitude_mi'] or '?'} miles up", font(9, "Geneva"))
            words(d, 14, 311, f"Biggest here: {day(big)}, {big['kilotons'] * 1000:,.0f} tons of TNT", font(9, "Geneva"))
        return f

    def _rock(self, d, n, x, y, r, turn):
        c, s = np.cos(turn), np.sin(turn)
        d.polygon([(x + (a * c - b * s) * r, y + (a * s + b * c) * r) for a, b in self.shapes[n % 8]], 0, 1)

    def frame(self, i):
        k, n = divmod(i, FPS * EACH)
        t = n / FPS
        if k >= len(self.rocks):
            f = self.map.copy()
            with pen(f) as d:
                x, y = self.last
                r = n * 1.2 % 24
                d.ellipse((x - r, y - r, x + r, y + r), None, 1)
            return f
        q = self.rocks[k]
        f = black()
        big, small, mono = font(24, "Monaco"), font(9, "Monaco"), font(12, "Monaco")
        with pen(f) as d:
            for m in range(4):                              # some little ones, for company
                dx, dy, a, b, c = self.drift[m]
                self._rock(d, m + 4, (a * 256 + 256 + dx * i * 1.4) % (W + 40) - 20, (b * 110 + 130 + dy * i) % 250, 7 + 4 * abs(c), i * .05 * c)
            r = self._size(q)
            ax, ay = 350 - 14 * t, 96 + 9 * t
            self._rock(d, k, ax, ay, r, t * .3)
            d.line((ax + r * .6, ay - r * .6, ax + r * .6 + 14, ay - r * .6 - 14, ax + r * .6 + 60, ay - r * .6 - 14), 1)
            words(d, ax + r * .6 + 17, ay - r * .6 - 26, q["name"], small)
            sx, sy = 96, 170                                # the ship turns, then shoots
            aim = np.arctan2(ay - sy, ax - sx)
            turn = aim + .16 + 1.6 * max(1 - t / 2.2, 0)
            c, s = np.cos(turn), np.sin(turn)
            d.polygon([(sx + a * c - b * s, sy + a * s + b * c) for a, b in SHIP], 0, 1)
            for shot in range(4):
                go = (t - 2.6 - shot * .35) * 260
                if 0 < go < 420:
                    bx, by = sx + c * (14 + go), sy + s * (14 + go)
                    d.rectangle((bx, by, bx + 1, by + 1), 1)
            words(d, 16, 6, f"{q['miles']:,}", big); words(d, 16, 38, "MILES AWAY AT CLOSEST", small)
            for life in range(len(self.rocks) - k):
                lx = 24 + life * 16
                d.polygon([(lx + b * .8, 64 - a * .8) for a, b in SHIP], 0, 1)
            words(d, W - 16, 10, f"{k + 1} OF {len(self.rocks)}", mono, 1, 1)
            if t > 4.4 and n // 4 % 3:
                words(d, W / 2, 226, "IT WILL MISS", big, 1, .5)
            at = dt.datetime.fromtimestamp(q["time"]).astimezone()
            d.line((16, 268, W - 16, 268), 1)
            moon = f"{q['moon_distances']:g} times as far as the Moon" if q["moon_distances"] >= 1 else "CLOSER THAN THE MOON"
            y = 274
            for line in (f"{at:%A, %B %-d, %-I:%M %p}", moon, f"{q['mph']:,} mph" + (f", about {q['feet_across']:,} feet across: like {like(q['feet_across'])}" if q["feet_across"] else "")):
                words(d, 16, y, line, mono); y += 19
        return f
