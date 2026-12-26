"""The week's earthquakes on a map with the Pacific in the middle: the newest and the strongest in turn, each with a jolt.

A click brings out the seismograph; its needle shakes as hard as that one did."""
import re

import numpy as np

import feeds
import logos
from paint import ago, black, large, lines, pattern, pen, words, wrapped
from scenes.slides import Slides
from screen import H, W, font
from world import Map

FPS, EACH, STOPS = 15, 7, 6
MAP = 0, 0, W, 196


def where(place):
    """"34 km ESE of Ercis, Turkey" is near Ercis, Turkey."""
    return re.sub(r"^\d+ km [NSEW]+ of (the )?", "", place)


class Quakes(Slides):
    name, fps = "quakes", FPS
    uses = needs = "quakes",
    nothing = "the Earth has been holding perfectly still."
    box, enter, title, splash = None, "iris", "Quakes", staticmethod(logos.usgs)

    def __init__(self, sample=False, when=None):
        d, self.time, live = feeds.facts("quakes", sample)
        every = d["quakes"]
        self.quakes = every[:1] + sorted(every[1:], key=lambda q: -q["magnitude"])[:STOPS - 1]
        m = Map(MAP, 20, 380, -56, 72)
        f = black()
        f[m.land] = pattern(.2)[m.land]
        f[m.coast] = True
        self.spots = [m.at(q["lon"], q["lat"]) for q in self.quakes]
        with pen(f) as d:
            for q in every:
                if q["magnitude"] >= 5:
                    x, y = m.at(q["lon"], q["lat"])
                    d.ellipse((x - 4, y - 4, x + 4, y + 4), 0); d.ellipse((x - 3, y - 3, x + 3, y + 3), 1)
        self.still = f
        self.lay_out([lambda t, q=q, at=at, k=k: self._quake(q, at, k, t) for k, (q, at) in enumerate(zip(self.quakes, self.spots))], EACH)

    def _quake(self, q, at, k, t):
        f, (x, y) = self.still.copy(), at
        with pen(f) as d:
            for ring in range(3):                           # rings spreading from it
                r = (t * 24 + ring * 20) % 60
                if t * 24 + ring * 20 >= 60 or ring == 0:
                    d.ellipse((x - r, y - r, x + r, y + r), None, 1, 3)
            d.ellipse((x - 9, y - 9, x + 9, y + 9), 0); d.ellipse((x - 7, y - 7, x + 7, y + 7), int(t * 4 % 1 < .6), 1, 2)
        f[MAP[3]:] = False
        hard = (q["magnitude"] - 3.6) ** 1.6 * 2.2 * np.exp(-max(t - .3, 0) * 1.6) if t > .3 else 0      # the whole picture shakes with it
        if hard > .7:
            f[:MAP[3]] = np.roll(f[:MAP[3]], (round(hard * np.sin(t * 47)), round(hard * np.sin(t * 39 + 1))), (0, 1))
        with pen(f) as d:
            d.line((0, MAP[3], W, MAP[3]), 1, 2)
            words(d, 8, 204, f"{q['magnitude']:.1f}", font(108, "New York"))
            left = 196
            head = "Tsunami!" if q["tsunami"] else "The newest" if k == 0 else ""
            place, big = where(q["place"]), font(36, "New York", "bold")
            if len(wrapped(place, big, W - left - 8)) > 2 or max(map(big.getlength, wrapped(place, big, W - left - 8))) > W - left - 8:
                big = font(24, "New York", "bold")
            y = lines(d, left, 204, W - left - 8, place, big, most=2)
            words(d, left, min(y + 4, 306), ago(q["time"], self.time) + (f": {head.lower()}" if head else ""), font(24, "New York"))
        return f

    def _trace(self, q, t, n):
        """The line on the paper, newest at the right."""
        t = t - (n - 1 - np.arange(n)) / 60                 # when each bit was drawn
        since = t % EACH - .8
        shake = np.where((since > 0) & (t > 0), np.minimum(since * 4, 1) * np.exp(-since * .9), 0) * (q["magnitude"] - 3.6) ** 1.6 * 22
        noise = np.sin(t * 61) * 1.5 + np.sin(t * 97 + 1) * 1.2
        return np.clip(noise + shake * (np.sin(t * 43) + .5 * np.sin(t * 71)), -112, 112)

    def more(self, n, age):
        q = self.quakes[n]
        f, mid, wide = np.ones((H, W), bool), 176, W - 120
        gy, gx = np.mgrid[0:H, 0:W]
        f[((gx + int(age * 60)) % 60 < 2) & (gy % 6 < 3) & (gy > 58) & (gy < 294)] = False      # the paper going by
        with pen(f) as d:
            d.rectangle((0, 0, W, 54), 0)
            large(d, 12, 4, f"{q['magnitude']:.1f}  {where(q['place'])}", W - 24, (36, 24), style="bold")
            d.line((0, 296, W, 296), 0, 2)
            words(d, 12, 304, f"{q['depth_mi']} miles down", font(24, "New York"), 0)
            pts = list(zip(range(wide), (mid + self._trace(q, age, wide)).tolist()))
            d.line(pts, 0, 3)
            nx, ny = pts[-1]                                # the needle
            d.polygon([(nx, ny), (W, ny * .3 + mid * .7 - 16), (W, ny * .3 + mid * .7 + 16)], 0)
        return f
