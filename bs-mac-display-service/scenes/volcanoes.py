"""American volcanoes the USGS is worried about: one erupting, in proportion to how worried, and where they are."""
import datetime as dt

import numpy as np

import feeds
import logos
from paint import black, fill, pattern, pen, shape, words
from screen import H, W, font
from world import Map

FPS, EACH, MOST = 15, 8, 4
SAYS = dict(red="Erupting, with ash in the air", orange="Restless, or erupting a little", yellow="Acting up")
LAVA = dict(red=1.0, orange=.55, yellow=.15)


class Volcanoes:
    name, fps = "volcanoes", FPS
    seconds = EACH * 2
    uses = needs = "volcanoes",
    nothing = "all of the volcanoes are asleep."
    box, enter, title, splash = None, "iris", "Volcanoes", staticmethod(logos.usgs)

    def __init__(self, sample=False, when=None):
        d, self.time, _ = feeds.facts("volcanoes", sample)
        self.all = d["volcanoes"]
        self.top = self.all[:MOST]
        self.frames = FPS * EACH * len(self.top)
        rng = np.random.default_rng(1980)
        self.bombs = rng.uniform((-1, .5, 0), (1, 1, 1), (26, 3))
        m = Map((250, 12, 250, 150), 158, 262, 8, 76)       # the Aleutians to the Rockies, and Hawaii
        f = black()
        f[m.land] = pattern(.25)[m.land]; f[m.coast] = True
        self.spots = [m.at(v["lon"], v["lat"]) if v["lat"] is not None and m.has(v["lon"], v["lat"]) else None for v in self.top]
        with pen(f) as p:
            for v in self.all:
                if v["lat"] is not None and m.has(v["lon"], v["lat"]):
                    x, y = m.at(v["lon"], v["lat"])
                    p.polygon([(x, y - 5), (x - 5, y + 4), (x + 5, y + 4)], 1, 0)
            p.rectangle((249, 11, 500, 162), None, 1)
        # the mountain, a different one for each
        self.stills = [self._still(f, v, n) for n, v in enumerate(self.top)]

    def _still(self, base, v, n):
        f = base.copy()
        rng = np.random.default_rng(n + 3)
        flat = "Hawai" in v["region"]                       # Hawaii's are wide and low
        self_top = 226 if flat else 176
        wide = 150 if flat else 116
        x = np.arange(-wide, wide + 1, 6)
        steep = np.abs(x) / wide
        y = self_top + (H - self_top + 20) * steep ** (.8 if not flat else 1.1) + rng.uniform(-2, 2, len(x))
        y[np.abs(x) < 14] = self_top + 4
        hill = shape([*zip((124 + x).tolist(), y.tolist()), (124 + wide, H + 30), (124 - wide, H + 30)])
        fill(f, hill, .12, 1)
        gy, gx = np.mgrid[0:H, 0:W]
        f[hill & (gx > 124 + (gy - self_top) * .12) & ((gx + 2 * gy) % 6 == 0)] = True       # light from the right
        if v["lat"] and v["lat"] > 45:                      # snow on top
            snow = hill & (gy < self_top + 34 + 7 * np.sin(gx / 5) + 4 * np.sin(gx / 2.3))
            f[snow] = True
        v["mouth"] = self_top + 3
        v["side"] = lambda down: wide * (down / (H - self_top + 20)) ** (1 / (.8 if not flat else 1.1))        # how far out the slope is
        with pen(f) as d:
            words(d, 252, 172, v["name"], font(24, "New York", "bold"))
            region = v["region"] + (f", {v['elevation_ft']:,} feet" if v["elevation_ft"] else "")
            words(d, 254, 202, region, font(9, "Geneva"))
            words(d, 254, 222, f"Code {v['color'].upper()}", font(12)); words(d, 254, 240, SAYS.get(v["color"], ""), font(12))
            words(d, 254, 262, f"Latest notice {dt.datetime.fromtimestamp(v['since']):%B %-d}", font(9, "Geneva"))
            codes = ("GREEN", "YELLOW", "ORANGE", "RED")
            for k, c in enumerate(codes):
                bx, on = 254 + k * 61, c.lower() == v["color"]
                d.rectangle((bx, 290, bx + 58, 308), int(on), 1); words(d, bx + 30, 292, c, font(12), int(not on), .5)
            words(d, 254, 318, f"{len(self.all)} volcano{'es' * (len(self.all) != 1)} on watch", font(9, "Geneva"))
        return f

    def frame(self, i):
        k, n = divmod(i, FPS * EACH)
        v, t = self.top[k], i / FPS
        f = self.stills[k].copy()
        much, mouth = LAVA.get(v["color"], .1), v["mouth"]
        gy, gx = np.mgrid[0:mouth, 0:248]
        cloud, dark = np.zeros((mouth, 248), bool), np.zeros((mouth, 248), bool)
        for m in range(16):                                 # smoke, rising and spreading
            age = (t * .16 + m / 16) % 1
            r = 6 + 34 * age * (.4 + much * .8)
            cx = 124 + 34 * age * np.sin(m * 2.4 + t * .4) + 30 * age * age
            cy = mouth - age * (mouth + 24) * (.55 + much * .5)
            puff = (gx - cx) ** 2 + (gy - cy) ** 2 < r * r
            cloud |= puff
            dark |= puff & ((gx - cx + r * .3) ** 2 + (gy - cy - r * .3) ** 2 < r * r * .8)
        part = f[:mouth, :248]
        part[cloud] = pattern(.75)[:mouth, :248][cloud]
        part[cloud & dark] = pattern(.4)[:mouth, :248][cloud & dark]
        with pen(f) as d:
            if much > .3:
                for a, b, c in self.bombs[:int(26 * much)]:         # and lava, going up and over
                    age = (t * .55 + c) % 1
                    x, y = 124 + a * 90 * age * much, mouth - (b * 190 * age - 230 * age * age) * (.5 + much * .5)
                    d.rectangle((x - 1, y - 1, x + 1, y + 1), 1, 0)
                for a in (-1, 1, .2):                       # and down the sides
                    pts = [(124 + a * 5 + a * .62 * v["side"](q * 11) + 2 * np.sin(q + a * 4), mouth + 2 + q * 11) for q in range(int(4 + 6 * much))]
                    d.line(pts, 0, 5); d.line(pts, 1, 3)
                    run = (t * 9) % 12
                    for q in range(0, int(4 + 6 * much) * 11, 12):
                        yy = q + run
                        d.point((np.interp(yy + mouth, [p[1] for p in pts], [p[0] for p in pts]), mouth + 2 + yy), 0)
            if self.spots[k] and i // 5 % 3:
                x, y = self.spots[k]
                d.ellipse((x - 10, y - 10, x + 10, y + 10), None, 1); d.ellipse((x - 11, y - 11, x + 11, y + 11), None, 1)
        return f
