"""The week's earthquakes on a map with the Pacific in the middle: the newest and the strongest in turn, each with a jolt.

Beside the map the ground is cut open, to show how far down it was."""
import re

import numpy as np

import feeds
import logos
from paint import ago, black, lines, pattern, pen, words, wrapped
from scenes.slides import Slides
from screen import H, W, font
from world import Map

FPS, EACH, STOPS = 15, 7, 6
TOP = 160                                                   # where the words begin
MAP = 0, 0, 392, TOP
CUT, GROUND, DEEPEST = 394, 30, 440                         # the cut-open ground: its left side, its surface, and the miles down at its bottom


def deep(miles):
    """How far down the screen that is. To scale, but never so near the surface that it can't be seen."""
    return GROUND + 6 + min(miles / DEEPEST, 1) * (TOP - GROUND - 16)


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
        gy, gx = np.mgrid[0:H, 0:W]
        under = (gx >= CUT) & (gy < TOP) & (gy >= GROUND)
        f[(gx >= CUT) & (gy < TOP)] = False
        for k, shade in enumerate((.5, .3, .14)):           # the layers, darker as they go down
            f[under & (gy >= GROUND + (0, 14, 62)[k])] = pattern(shade)[under & (gy >= GROUND + (0, 14, 62)[k])]
        with pen(f) as d:
            d.line((CUT, GROUND, W, GROUND), 1, 2)
            for x, w, h in ((CUT + 12, 12, 14), (CUT + 27, 8, 22), (CUT + 38, 14, 10)):        # a town on top
                d.rectangle((x, GROUND - h, x + w, GROUND), 1)
            d.line((CUT - 2, 0, CUT - 2, TOP), 1, 2)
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
        f[:TOP, CUT:] = self.still[:TOP, CUT:]              # a ring can reach past the map
        f[TOP:] = False
        hard = (q["magnitude"] - 3.6) ** 1.6 * 2.2 * np.exp(-max(t - .3, 0) * 1.6) if t > .3 else 0      # the map shakes with it
        if hard > .7:
            f[:TOP, :CUT - 4] = np.roll(f[:TOP, :CUT - 4], (round(hard * np.sin(t * 47)), round(hard * np.sin(t * 39 + 1))), (0, 1))
        self._cut(f, q["depth_mi"], t)
        with pen(f) as d:
            d.line((0, TOP, W, TOP), 1, 2)
            words(d, 8, 190, f"{q['magnitude']:.1f}", font(108, "New York"))
            left = 196
            head = "Tsunami!" if q["tsunami"] else "The newest" if k == 0 else ""
            place, big = where(q["place"]), font(36, "New York", "bold")
            if len(wrapped(place, big, W - left - 8)) > 2 or max(map(big.getlength, wrapped(place, big, W - left - 8))) > W - left - 8:
                big = font(24, "New York", "bold")
            tall = big.line * len(wrapped(place, big, W - left - 8)[:2])
            y = lines(d, left, TOP + 4 + (H - TOP - 64 - tall) // 2, W - left - 8, place, big, most=2) + 4
            small = font(24, "New York")
            miles = max(round(q["depth_mi"]), 0)
            words(d, left, y, f"{miles} mile{'s' * (miles != 1)} down" if miles else "At the surface", small)
            words(d, left, y + 30, ago(q["time"], self.time) + (f": {head.lower()}" if head else ""), small)
        return f

    def _cut(self, f, miles, t):
        """Where it began, in the ground, with rings that spread from there."""
        x, y = CUT + 82, deep(miles)
        g = np.zeros((H, W), bool)
        with pen(g) as d:
            for ring in range(3):
                r = (t * 24 + ring * 20) % 60
                if t * 24 + ring * 20 >= 60 or ring == 0:
                    d.ellipse((x - r, y - r, x + r, y + r), None, 1, 3)
        g[:GROUND + 2] = g[TOP:] = g[:, :CUT] = False
        f |= g
        with pen(f) as d:
            for down in range(GROUND + 4, int(y) - 8, 8):   # how far that is
                d.rectangle((x - 2, down, x + 2, down + 4), 0); d.rectangle((x - 1, down, x + 1, down + 3), 1)
            d.ellipse((x - 9, y - 9, x + 9, y + 9), 0); d.ellipse((x - 7, y - 7, x + 7, y + 7), 1)
