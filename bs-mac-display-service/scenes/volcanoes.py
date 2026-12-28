"""American volcanoes the USGS is worried about, one at a time, erupting in proportion to how worried. A small globe says where.
A click brings up a photograph, and what Wikipedia says about it."""
import numpy as np

import art
import feeds
import logos
from paint import black, fill, large, pattern, pen, shape, words
from scenes import reader
from scenes.slides import Slides
from screen import H, W, font
from world import globe

FPS, EACH, MOST, BASE, MID = 15, 9, 4, 246, W // 2          # BASE: where the words start
EARTH = 54, 448, 62                                         # the globe's radius, and where its middle is
SAYS = dict(red="Erupting, with ash in the air!", orange="Erupting a little", yellow="Grumbling")
LAVA = dict(red=1.0, orange=.55, yellow=.15)


class Volcanoes(Slides):
    name, fps = "volcanoes", FPS
    uses = needs = "volcanoes",
    nothing = "all of the volcanoes are asleep."
    box, enter, title, splash = None, "iris", "Volcanoes", staticmethod(logos.usgs)

    def __init__(self, sample=False, when=None):
        d, self.time, _ = feeds.facts("volcanoes", sample)
        self.top = d["volcanoes"][:MOST]
        self.bombs = np.random.default_rng(1980).uniform((-1, .5, 0), (1, 1, 1), (26, 3))
        self.earths = [globe(v["lon"], v["lat"] * .7, EARTH[0]) if v["lat"] is not None else None for v in self.top]
        self.pages = {}
        self.stills = [self._still(v, n) for n, v in enumerate(self.top)]
        self.lay_out([lambda t, k=k: self._volcano(k, t) for k in range(len(self.top))], EACH)

    def _still(self, v, n):
        """The mountain, a different one for each."""
        f, rng = black(), np.random.default_rng(n + 3)
        flat, under = "Hawai" in v["region"], (v["elevation_ft"] or 0) < 0          # Hawaii's are wide and low
        top = 168 if flat else 118
        wide, bend = (330, 1.1) if flat else (210, .8)
        x = np.arange(-wide, wide + 1, 8)
        y = top + (BASE - top + 30) * (np.abs(x) / wide) ** bend + rng.uniform(-3, 3, len(x))
        y[np.abs(x) < 24] = top + 6
        hill = shape([*zip((MID + x).tolist(), y.tolist()), (MID + wide, H + 30), (MID - wide, H + 30)])
        fill(f, hill, .12, 1)
        gy, gx = np.mgrid[0:H, 0:W]
        f[hill & (gx > MID + (gy - top) * .12) & ((gx + 2 * gy) % 6 < 2)] = True             # light from the right
        if v["lat"] and v["lat"] > 45:                      # snow on top
            f[hill & (gy < top + 40 + 10 * np.sin(gx / 8) + 6 * np.sin(gx / 3.6))] = True
        if under:                                           # an island that hasn't come up yet
            wave = np.rint(30 + 3 * np.sin(np.arange(W) / 14)).astype(int)
            for n in range(4):
                f[wave + n, np.arange(W)] = True
        v["mouth"], v["side"] = top + 5, lambda down: wide * (max(down, 0) / (BASE - top + 30)) ** (1 / bend)       # how far out the slope is
        f[BASE:] = False
        return f

    def _volcano(self, k, t):
        v, f = self.top[k], self.stills[k].copy()
        much, mouth, under = LAVA.get(v["color"], .1), v["mouth"], (v["elevation_ft"] or 0) < 0
        gy, gx = np.mgrid[0:mouth, 0:W]
        cloud, dark = np.zeros((mouth, W), bool), np.zeros((mouth, W), bool)
        with pen(f) as d:
            if under:                                       # bubbles
                for m in range(14):
                    age = (t * .2 + m / 14) % 1
                    x, y, r = MID + 40 * age * np.sin(m * 2.4 + t), mouth - age * (mouth - 40), 4 + 9 * age
                    d.ellipse((x - r, y - r, x + r, y + r), 0, 1, 3)
        for m in range(0 if under else 16):                 # smoke, rising and spreading
            age = (t * .16 + m / 16) % 1
            r = 9 + 52 * age * (.4 + much * .8)
            cx = MID + 60 * age * np.sin(m * 2.4 + t * .4) + 60 * age * age
            cy = mouth - age * (mouth + 24) * (.6 + much * .5)
            puff = (gx - cx) ** 2 + (gy - cy) ** 2 < r * r
            cloud |= puff
            dark |= puff & ((gx - cx + r * .3) ** 2 + (gy - cy - r * .3) ** 2 < r * r * .8)
        part = f[:mouth]
        part[cloud] = pattern(.75)[:mouth][cloud]
        part[cloud & dark] = pattern(.4)[:mouth][cloud & dark]
        with pen(f) as d:
            if much > .3:
                for a, b, c in self.bombs[:int(26 * much)]:         # and lava, going up and over
                    age = (t * .55 + c) % 1
                    x, y = MID + a * 170 * age * much, mouth - (b * 230 * age - 270 * age * age) * (.5 + much * .5)
                    d.rectangle((x - 3, y - 3, x + 3, y + 3), 1, 0, 1)
                for a in (-1, 1, .2):                       # and down the sides
                    pts = [(MID + a * 9 + a * .62 * v["side"](q * 12) + 3 * np.sin(q + a * 4), mouth + 2 + q * 12) for q in range(int(4 + 7 * much))]
                    d.line(pts, 0, 13); d.line(pts, 1, 7)
                    for q in range(0, int(3 + 7 * much) * 12, 18):
                        yy = q + t * 14 % 18
                        x = np.interp(yy + mouth, [p[1] for p in pts], [p[0] for p in pts])
                        d.line((x - 3, mouth + yy, x + 3, mouth + yy + 4), 0, 2)
            d.rectangle((0, BASE, W, H), 0); d.line((0, BASE, W, BASE), 1, 3)
            large(d, 12, BASE + 4, v["name"], W - 24, (48, 36), style="bold")
            words(d, 12, 308, SAYS.get(v["color"], "On watch"), font(24, "New York"))
        if self.earths[k]:
            self._earth(f, k, t)
        return f

    def _earth(self, f, k, t):
        """Where it is, floating in the sky."""
        r, x, y = EARTH
        with pen(f) as d:
            d.ellipse((x - r - 4, y - r - 4, x + r + 4, y + r + 4), 0)
        art.stamp(f, self.earths[k], x - r, y - r)
        y -= round(r * np.sin(np.radians(self.top[k]["lat"] * .3)))         # the globe is tipped a little less than all the way
        q = 9 + t * 14 % 14
        with pen(f) as d:
            d.ellipse((x - q, y - q, x + q, y + q), None, 1, 2)
            d.polygon([(x, y - 9), (x - 9, y + 6), (x + 9, y + 6)], 1, 0)

    def more(self, n, age):
        """What it looks like, and what there is to say about it."""
        v = self.top[n]
        if n not in self.pages:
            photo, high = None, v["elevation_ft"]
            try:
                photo = v.get("picture") and feeds.picture(v["picture"])
            except (OSError, ValueError) as e:
                print("volcanoes:", e, flush=True)
            where = v["region"].split(" - ")[0]
            if high:
                where += f". {abs(high):,} feet {'high' if high > 0 else 'underwater'}"
            self.pages[n] = reader.Page("Volcanoes", v["name"], where, [f"{SAYS.get(v['color'], 'On watch').rstrip('!.')}.", *([v["words"]] if v.get("words") else [])], photo or None)
        return reader.show(self, self.pages[n], age)
