"""The week's earthquakes on a map with the Pacific in the middle, over a seismograph.

It stops at the newest and the strongest in turn; the needle shakes as hard as each one did."""
import numpy as np

import feeds
import logos
from paint import ago, black, lines, pattern, pen, words
from screen import H, W, font
from world import Map

FPS, EACH, STOPS = 15, 5, 7
MAP = 0, 20, W, 186


class Quakes:
    name, fps, seconds = "quakes", FPS, EACH * STOPS
    frames = FPS * EACH * STOPS
    uses = needs = "quakes",
    nothing = "the Earth has been holding perfectly still."
    box, enter, title, splash = None, "iris", "Quakes", staticmethod(logos.usgs)

    def __init__(self, sample=False, when=None):
        d, self.time, live = feeds.facts("quakes", sample)
        every = d["quakes"]
        big = sorted(every[1:], key=lambda q: -q["magnitude"])[:STOPS - 1]
        self.stops = every[:1] + big
        self.frames = FPS * EACH * len(self.stops)
        m = Map(MAP, 20, 380, -62, 74)
        f = black()
        f[m.land] = pattern(.2)[m.land]
        f[m.coast] = True
        self.spots = [m.at(q["lon"], q["lat"]) for q in self.stops]
        with pen(f) as d:
            for q in reversed(every):
                x, y = m.at(q["lon"], q["lat"])
                r = max(round((q["magnitude"] - 4) * 2.2), 1)
                d.ellipse((x - r - 1, y - r - 1, x + r + 1, y + r + 1), 0); d.ellipse((x - r, y - r, x + r, y + r), 1)
            d.rectangle((0, 0, W, 18), 1)
            words(d, 8, 2, "National Earthquake Information Center", ink=0)
            words(d, W - 8, 2, f"{len(every)} this week", ink=0, align=1)
            d.line((0, 206, W, 206), 1)
            d.rectangle((190, 214, W - 10, 334), 1)         # the drum's paper
        self.still = f

    def _trace(self, i):
        """The line on the paper, newest at the right. Each stop's quake starts half a second in."""
        n = 268
        t = (i - (n - 1 - np.arange(n)) / 4) / FPS          # when each bit was drawn
        k = np.floor_divide(t, EACH).astype(int)
        since = t - k * EACH - .6
        size = np.array([(q["magnitude"] - 3.6) ** 1.6 for q in self.stops])[k % len(self.stops)]
        shake = np.where(since > 0, np.minimum(since * 4, 1) * np.exp(-since * 1.1), 0) * size * 7
        noise = np.sin(t * 61) * .6 + np.sin(t * 97 + 1) * .5
        return np.clip(274 + noise + shake * (np.sin(t * 43) + .5 * np.sin(t * 71)), 218, 330)

    def frame(self, i):
        k, n = divmod(i, FPS * EACH)
        q, (x, y) = self.stops[k], self.spots[k]
        f = self.still.copy()
        with pen(f) as d:
            for ring in range(3):                           # rings spreading from it
                r = (n * 1.3 + ring * 13) % 39
                if n * 1.3 + ring * 13 >= 39 or ring == 0:
                    d.ellipse((x - r, y - r, x + r, y + r), None, 1)
            if n // 4 % 2:
                d.ellipse((x - 4, y - 4, x + 4, y + 4), 0, 1)
            words(d, 10, 206, f"{q['magnitude']:.1f}", font(48, "New York"))
            words(d, 104, 222, "newest" if k == 0 else "", font(12)); words(d, 104, 238, "Tsunami!" if q["tsunami"] else "", font(12))
            yy = lines(d, 10, 262, 172, q["place"], font(12), most=3)
            words(d, 10, yy + 2, f"{ago(q['time'], self.time)}, {q['depth_mi']} mi down", font(9, "Geneva"))
            for gx in range(190 + (-i * 4) % 40, W - 10, 40):
                for gy in range(216, 334, 4):
                    d.point((gx, gy), 0)
            for gy in range(234, 334, 20):
                for gx in range(192, W - 10, 6):
                    d.point((gx, gy), 0)
            ys = self._trace(i)
            pts = list(zip((192 + np.arange(268)).tolist(), ys.tolist()))
            d.line(pts, 0)
            nx, ny = pts[-1]                                # the needle
            d.polygon([(nx, ny), (W - 12, ny * .3 + 274 * .7 - 5), (W - 12, ny * .3 + 274 * .7 + 5)], 0)
        return f
