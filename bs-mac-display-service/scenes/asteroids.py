"""This week's asteroids, as the 1979 arcade game. The names, sizes, speeds and distances are real; the shooting isn't needed,
since they all miss. Then a map of the last few that didn't, but were small enough to burn up. A click gives the high scores."""
import datetime as dt

import numpy as np

import feeds
from paint import black, large, pattern, pen, words
from scenes.slides import Slides
from screen import H, W, font
from world import Map

FPS, EACH, MOST = 15, 8, 4
SIZES = ((8, "a refrigerator"), (17, "a car"), (30, "a garbage truck"), (50, "a city bus"), (85, "a subway car"), (130, "a blue whale"), (200, "a jumbo jet"),
         (400, "a football field"), (700, "the Washington Monument"), (1400, "the Empire State Building"), (1e9, "a small mountain"))
SHIP = ((12, 0), (-9, -7), (-6, 0), (-9, 7))


def short(miles):
    """337K. A million and a half is 1.5M."""
    return f"{miles / 1e6:.1f}M" if miles >= 999500 else f"{miles / 1000:.0f}K" if miles >= 9950 else f"{miles / 1000:.1f}K"


def like(feet):
    return next(name for most, name in SIZES if feet <= most)


class Asteroids(Slides):
    name, fps = "asteroids", FPS
    short, extra_for = (0, -1), 6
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
        self.balls = (feeds.maybe("fireballs", sample) or dict(fireballs=[]))["fireballs"]
        rng = np.random.default_rng(1979)
        self.shapes = [[(np.cos(a) * r, np.sin(a) * r) for a, r in zip(np.arange(11) * 2 * np.pi / 11, rng.uniform(.68, 1.08, 11))] for _ in range(8)]
        self.drift = rng.uniform(-1, 1, (8, 5))
        self.map = self._map() if self.balls else None
        self.lay_out([lambda t, k=k: self._game(k, t) for k in range(len(self.rocks))] + [self._over] * bool(self.balls), EACH)

    def _size(self, r):
        return float(np.clip(24 + 26 * np.log10(max(r["feet_across"] or 30, 10) / 10), 24, 74))

    def _map(self):
        f = black()
        m = Map((0, 52, W, 240), -180, 180, -84, 84)
        f[m.land] = pattern(.2)[m.land]; f[m.coast] = True
        with pen(f) as d:
            words(d, W / 2, 6, "GAME OVER FOR THESE", font(36, "Monaco"), 1, .5)
            for b in reversed(self.balls):
                x, y = m.at(b["lon"], b["lat"])
                r = 6 + 5 * np.log10(1 + b["kilotons"] * 10)
                for a in np.arange(8) * np.pi / 4:
                    d.line((x + 3 * np.cos(a), y + 3 * np.sin(a), x + r * 1.6 * np.cos(a), y + r * 1.6 * np.sin(a)), 1, 3)
            b = self.balls[0]
            self.last = m.at(b["lon"], b["lat"])
            words(d, W / 2, 300, "They burned up in the air", font(24, "Monaco"), 1, .5)
        return f

    def _rock(self, d, n, x, y, r, turn, wide=3):
        c, s = np.cos(turn), np.sin(turn)
        pts = [(x + (a * c - b * s) * r, y + (a * s + b * c) * r) for a, b in self.shapes[n % 8]]
        d.polygon(pts, 0); d.line(pts + pts[:2], 1, wide, "curve")

    @staticmethod
    def _ship(d, x, y, turn, size):
        c, s = np.cos(turn), np.sin(turn)
        pts = [(x + (a * c - b * s) * size, y + (a * s + b * c) * size) for a, b in SHIP]
        d.polygon(pts, 0); d.line(pts + pts[:2], 1, 3, "curve")

    def _over(self, t):
        f = self.map.copy()
        x, y = self.last
        r = t * 24 % 40
        with pen(f) as d:
            d.ellipse((x - r, y - r, x + r, y + r), None, 1, 3)
        return f

    def _game(self, k, t):
        q, f = self.rocks[k], black()
        with pen(f) as d:
            for m in range(3):                              # some little ones, for company
                dx, dy, a, b, c = self.drift[m]
                self._rock(d, m + 4, (a * 256 + 256 + dx * t * 21) % (W + 40) - 20, 110 + (b * 60 + 60 + dy * t * 15) % 160, 10 + 6 * abs(c), t * .75 * c, 2)
            ax, ay = 372 - 12 * t, 150 + 7 * t
            self._rock(d, k, ax, ay, self._size(q), t * .3)
            sx, sy = 110, 208                               # the ship turns, then shoots
            turn = np.arctan2(ay - sy, ax - sx) + .3 + 1.6 * max(1 - t / 2, 0)
            self._ship(d, sx, sy, turn, 2.3)
            for shot in range(4):
                go = (t - 2.4 - shot * .35) * 260
                if 0 < go < 440:
                    bx, by = sx + np.cos(turn) * (28 + go), sy + np.sin(turn) * (28 + go)
                    d.rectangle((bx - 2, by - 2, bx + 2, by + 2), 1)
            large(d, 12, 0, q["name"], W - 160, (48, 36, 24), name="Monaco"); words(d, 13, 58, f"{short(q['miles'])} MI", font(36, "Monaco"))
            for life in range(len(self.rocks) - k):
                self._ship(d, W - 28 - life * 32, 30, -np.pi / 2, 1.4)
            d.rectangle((0, 286, W, H), 0)
            if t > 4 and q["feet_across"]:
                large(d, W / 2, 292, f"AS BIG AS {like(q['feet_across']).upper()}", W - 8, (36, 24), align=.5, name="Monaco")
            elif t > 1:
                words(d, W / 2, 280, "IT WILL MISS" if t * 3 % 3 > 1 or t > 3 else "", font(48, "Monaco"), 1, .5)
        return f

    def more(self, n, age):
        """How close, how fast and when, or the biggest one that burned up."""
        f = black()
        with pen(f) as d:
            if n >= len(self.rocks):
                b = max(self.balls, key=lambda b: b["kilotons"])
                rows = "THE BIGGEST", f"{dt.datetime.fromtimestamp(b['time']):%b %-d %Y}".upper(), f"{b['kilotons'] * 1000:,.0f} TONS", "OF TNT"
            else:
                q = self.rocks[n]
                m = q["moon_distances"]
                rows = "CLOSEST:", f"{q['miles']:,} MI", f"{dt.datetime.fromtimestamp(q['time']):%a, %b %-d}".upper(), f"{m:.0f} MOONS AWAY" if m >= 1.5 else "PAST THE MOON" if m >= 1 else "INSIDE THE MOON", f"{q['mph']:,} MPH"
            step = 304 // len(rows)
            for k, row in enumerate(rows[:int(age * 4) + 1]):
                large(d, W / 2, 26 + k * step, row, W - 16, (60, 48, 36) if len(rows) < 5 else (48, 36), align=.5, name="Monaco")
        return f
