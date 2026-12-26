"""The weather map from the evening news, of the Northeast: fronts with their teeth, highs and lows, and rain and snow falling where they will be. For the Weather app."""
import datetime as dt

import numpy as np
from PIL import Image, ImageDraw

import feeds
from paint import black, halo, large, pen, shape, words
from places import home
from screen import H, W, bits, font
from world import Map

BOX = 0, 62, W, 242                                         # under a page's title, over the crawl
SOUTH, NORTH, MIDDLE = 35.8, 46.7, -75.2
WIDE = (NORTH - SOUTH) / BOX[3] * BOX[2] / np.cos(np.radians((SOUTH + NORTH) / 2))
WEST, EAST = MIDDLE - WIDE / 2, MIDDLE + WIDE / 2
STEP, TOOTH = 34, 10                                        # dots between the teeth of a front, and how big they are
WORDS = dict(rain="rain", storms="showers", mixed="rain and snow", snow="snow")
_gy, _gx = np.mgrid[0:H, 0:W].astype(np.int32)
_slant, _wide = _gx + _gy // 2, {}


def falling(kind, t):
    """The whole screen full of it, on its way down."""
    def rain(gap, long, every, wide=1):
        if gap not in _wide:
            _wide[gap] = _slant % gap < wide, _gy + _slant // gap * 7
        some, down = _wide[gap]
        return some & ((down - int(t * 60)) % every < long)

    def snow(gap, high):
        y = _gy - int(t * 14)
        row = y // high
        x = _gx + row % 2 * (gap // 2) + (np.round(2 * np.sin(t * 1.5 + row))).astype(int)
        return abs(x % gap - gap // 2) + abs(y % high - high // 2) <= 1
    if kind == "rain":
        return rain(10, 6, 14)
    if kind == "storms":
        return rain(7, 9, 14, 2)
    return snow(14, 10) if kind == "snow" else rain(20, 6, 14) | snow(20, 14)


def teeth(d, path, kind):
    """A front, with its teeth on the left of the way it's drawn. Cold ones are sharp, warm ones round."""
    path = np.asarray(path, float)
    go = np.hypot(*np.diff(path, axis=0).T)
    path = path[np.r_[True, go > 0]]
    long = np.r_[0, np.cumsum(go[go > 0])]
    if long[-1] < 12:
        return
    if kind == "trough":
        for a in np.arange(0, long[-1], 18):
            ends = [tuple(np.interp(s, long, path[:, k]) for k in (0, 1)) for s in (a, min(a + 10, long[-1]))]
            d.line(ends, 1, 3)
        return
    d.line([tuple(p) for p in path], 1, 3, joint="curve")
    for n, s in enumerate(np.arange(STEP / 2, long[-1], STEP)):
        x, y = (np.interp(s, long, path[:, k]) for k in (0, 1))
        x0, y0, x1, y1 = *(np.interp(max(s - 5, 0), long, path[:, k]) for k in (0, 1)), *(np.interp(s + 5, long, path[:, k]) for k in (0, 1))
        dx, dy = np.array([x1 - x0, y1 - y0]) / max(np.hypot(x1 - x0, y1 - y0), 1e-6)
        sharp = kind == "cold" or kind in ("occluded", "stationary") and n % 2 == 0
        side = -1 if kind == "stationary" and not sharp else 1
        left = np.array([dy, -dx]) * side
        if sharp:
            d.polygon([(x - dx * TOOTH, y - dy * TOOTH), (x + left[0] * TOOTH * 1.5, y + left[1] * TOOTH * 1.5), (x + dx * TOOTH, y + dy * TOOTH)], 1)
        else:
            a = np.linspace(0, np.pi, 12)
            d.polygon([(x + TOOTH * (np.cos(b) * dx + np.sin(b) * left[0]), y + TOOTH * (np.cos(b) * dy + np.sin(b) * left[1])) for b in a], 1)


class Fronts:
    """One picture for each day there's a chart of."""

    def __init__(self, days, today=None):
        today = today or dt.date.today()
        self.days = [d for d in days if d["date"] >= str(today)]
        self.today, self.map, self.still = today, None, {}

    def title(self, n):
        day = dt.date.fromisoformat(self.days[n]["date"])
        return "Today\u2019s Map" if day == self.today else f"{day:%A}\u2019s Map"

    def _land(self):
        """Where everything is: the coast, and the states, quieter."""
        if not self.map:
            self.map = Map(BOX, WEST, EAST, SOUTH, NORTH)
            im = Image.new("1", (W, H), 0)
            solid = Image.new("1", (W, H), 0)
            d, s = ImageDraw.Draw(im), ImageDraw.Draw(solid)
            for ring in feeds.state_rings():
                pts = [self.map._at(*p[:2]) for p in ring]
                d.line(pts, 1, 1); s.polygon(pts, 1, 1)
            ours = bits(solid)
            fat = ours.copy()
            for _ in range(5):
                p = np.pad(fat, 1)
                fat = p[1:-1, 1:-1] | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
            self.lines = (bits(im) | self.map.coast & ~fat) & self.map.inside
        return self.map, self.lines

    def _rings(self, a):
        inside = black()
        for ring in a["rings"]:                             # a hole undoes it
            inside ^= shape([self.map._at(*p) for p in ring])
        return inside & self.map.inside

    def _draw(self, n):
        """(what's falling: [(kind, where)], what's over it, and black around that)"""
        day, (m, land) = self.days[n], self._land()
        land = land.copy()
        falls = [(a["kind"], self._rings(a)) for a in day["areas"]]
        falls = [(kind, where) for kind, where in falls if where.any()]
        over = black()
        x, y, w, h = BOX
        hx, hy = map(int, m.at(*home()[::-1]))
        with pen(over) as d:
            for f in day["fronts"]:
                teeth(d, [m._at(*p) for p in f["path"]], f["kind"])
        dark = black()
        halo(dark, over, 2)
        fat = over.copy()
        for _ in range(2):
            p = np.pad(fat, 1)
            fat = p[1:-1, 1:-1] | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
        here = next((WORDS[kind] for kind, where in reversed(falls) if where[hy, hx]), "dry")
        self.here, small, plainer = here, font(24, "New York", "bold"), font(24, "New York")
        edge, foot = W - max(small.getlength("New York"), plainer.getlength(here)) - 18, y + h - 62                                          # the corner that takes
        top, put, big = black(), [(hx, hy)], font(60, "New York", "bold")
        with pen(top) as d:
            for c in day["centers"]:
                cx, cy = m.at(c["lon"], c["lat"])
                if x + 24 < cx < x + w - 24 and y + 26 < cy < y + h - 24 and not (cx > edge - 20 and cy > foot - 28) and all(np.hypot(cx - a, cy - b) > 46 for a, b in put):
                    words(d, cx, cy - big.line // 2, c["kind"][0].upper(), big, 1, .5)
                    put.append((cx, cy))
        for part in (over, fat, land):
            part[foot:, int(edge):] = False
        falls = [(kind, where & ~((_gy >= foot) & (_gx >= edge))) for kind, where in falls]
        with pen(top) as d:
            words(d, W - 8, foot + 2, "New York", small, 1, 1); words(d, W - 8, foot + 30, here, plainer, 1, 1)
        return falls, land, over, fat, top, (hx, hy)

    def look(self, f, n, t):
        """Put it on a page."""
        if n not in self.still:
            self.still[n] = self._draw(n)
        falls, land, over, fat, top, (hx, hy) = self.still[n]
        g = black()
        for kind, where in falls:
            g[where] = falling(kind, t)[where]
        g = (g | land) & ~fat | over
        halo(g, top, 3)
        r = 6 if t % 1 < .5 else 4
        with pen(g) as d:                                   # us
            d.ellipse((hx - 9, hy - 9, hx + 9, hy + 9), 0); d.ellipse((hx - r, hy - r, hx + r, hy + r), 1)
        inside = self.map.inside
        f[inside] = g[inside]
        return f


def key(f, t=0):
    """What it all means, for a click."""
    left = (("Cold front", "cold"), ("Warm front", "warm"), ("Stuck front", "stationary"), ("Both at once", "occluded"))
    big, y0 = font(24, "New York"), 72
    with pen(f) as d:
        for k, (name, kind) in enumerate(left):
            y = y0 + 22 + k * 58
            teeth(d, [(14, y), (86, y)], kind)
            words(d, 98, y - 14, name, big)
        for k, (name, letter) in enumerate((("Fair", "H"), ("Stormy", "L"))):
            words(d, 294 + k * 104, y0 - 10, letter, font(48, "New York", "bold")); words(d, 294 + k * 104, y0 + 44, name, font(18, "New York"))
        d.line((276, 72, 276, 296), 1, 1)
    for k, (name, kind) in enumerate((("Rain", "rain"), ("Snow", "snow"), ("Both", "mixed"), ("Showers", "storms"))):
        y = y0 + 76 + k * 39
        f[y:y + 32, 294:352] = falling(kind, t)[y:y + 32, 294:352]
        with pen(f) as d:
            d.rectangle((293, y - 1, 352, y + 32), None, 1)
            words(d, 362, y + 2, name, big)
    return f
