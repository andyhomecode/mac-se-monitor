"""Citi Bikes around the corner: every dock there, with a bike in it or without, and the nearest other stations.

The docks are drawn end on: a thin bike, a fat one for electric, or just the stub of an empty dock. Somebody rides by."""
import numpy as np

import art
import feeds
import icons
from paint import black, fill, pen, plain, shape, words
from screen import H, W, font

FPS, SECONDS = 15, 20
EDGE = 12
RACK, STREET = 142, 206                                     # the ground under the docks, and under the rider
WALK = 26                                                   # minutes on foot per mile as the crow flies: 3 mph, and round the corners


def _parked(d, x, wide, electric):
    """A bike in its dock, seen from behind. wide: how much room it has."""
    m = x + wide // 2
    d.line((m - 2, RACK - 21, m + 2, RACK - 21), 1)         # handlebars
    d.line((m, RACK - 21, m, RACK - 1), 1)
    if electric:
        d.rectangle((m - 1, RACK - 17, m + 1, RACK - 2), 1)


class CitiBike:
    name, fps, seconds, frames = "citibike", FPS, SECONDS, FPS * SECONDS
    uses = needs = "citibike",
    nothing = "Citi Bike isn't answering. Take a walk."
    box, enter, title = None, "wipe", "Citi Bike"
    loading = "Looking for a helmet\u2026", art.bigger(icons.BIKE)

    def __init__(self, sample=False, when=None):
        self.now = feeds.facts("citibike", sample)[0]
        self.page = self._page()

    def _page(self):
        f, b = black(), self.now
        small, bold = font(9, "Geneva"), font(12)
        with pen(f) as d:
            words(d, EDGE, 8, "Citi Bike", font(36, "New York"))
            words(d, W - EDGE, 14, b.get("name") or "East Broadway", font(14, "New York", "bold"), 1, 1)
            words(d, W - EDGE, 34, "Around the corner", small, 1, 1)
            x = EDGE
            for much, what in ((b["bikes"] - b["electric"], "to pedal"), (b["electric"], "electric"), (b["docks"], "empty docks" if b["docks"] != 1 else "empty dock")):
                x = words(d, x, 60, much, font(24, "New York")) + 7
                x = words(d, x, 70, what, bold) + 26
            if not b["bikes"] or not b["docks"]:
                words(d, W - EDGE, 70, "No bikes!" if not b["bikes"] else "It's full!", bold, 1, 1)
            # The docks, in the order: pedal, electric, empty
            every = [0] * max(b["bikes"] - b["electric"], 0) + [1] * b["electric"] + [2] * b["docks"]
            wide = min(max((W - 2 * EDGE) // max(len(every), 1), 6), 12)
            for k, kind in enumerate(every[:(W - 2 * EDGE) // wide]):
                x = EDGE + k * wide
                if kind < 2:
                    _parked(d, x, wide, kind)
                d.rectangle((x + wide // 2 - 1, RACK - 5, x + wide // 2 + 1, RACK), 1)
            d.line((0, RACK + 1, W, RACK + 1), 1)
            d.line((0, STREET + 1, W, STREET + 1), 1)
        curb = shape((0, RACK + 3, W, RACK + 5), "rectangle")
        fill(f, curb, .5)
        with pen(f) as d:
            y, near = STREET + 9, (b.get("nearby") or [])[:5]
            if near:
                for x, what, side in ((EDGE, "If not, try", 0), (300, "Walk", 1), (384, "Bikes", 1), (446, "Electric", 1), (W - EDGE, "Docks", 1)):
                    words(d, x, y, what, small, 1, side)
            for k, s in enumerate(near):
                y = STREET + 26 + k * 21
                name = plain(s["name"])
                while bold.getlength(name) > 225:
                    name = name.rsplit(" ", 1)[0]
                words(d, EDGE, y, name, bold)
                words(d, 300, y, f"{max(round(s['miles'] * WALK), 1)} min", bold, 1, 1)
                for x, key in ((384, "bikes"), (446, "electric"), (W - EDGE, "docks")):
                    if s[key]:
                        words(d, x, y, s[key], bold, 1, 1)
                    else:                                   # none: white on black turned inside out, so you notice
                        d.rectangle((x - 13, y - 1, x + 3, y + 14), 1)
                        words(d, x, y, 0, bold, 0, 1)
                d.line((EDGE, y + 17, W - EDGE, y + 17), 0)
        return f

    @staticmethod
    def _rider(d, x, y, turned, electric):
        """Somebody riding to the right. x: the back wheel. y: the ground. turned: how far the wheels have, in radians."""
        r = 11
        back, front, crank = (x, y - r), (x + 34, y - r), (x + 15, y - r)
        for cx, cy in (back, front):
            d.ellipse((cx - r, cy - r, cx + r, cy + r), 0, 1)
            for k in range(3):
                a = turned + k * np.pi / 3
                d.line((cx - (r - 1) * np.cos(a), cy - (r - 1) * np.sin(a), cx + (r - 1) * np.cos(a), cy + (r - 1) * np.sin(a)), 1)
        seat, bars = (x + 9, y - 30), (x + 29, y - 33)
        d.line((*back, x + 11, y - 24, x + 30, y - 25, *crank, *back), 1, 2)
        d.line((*crank, *seat), 1, 2); d.line((*front, *bars), 1, 2); d.line((seat[0] - 4, seat[1], seat[0] + 4, seat[1]), 1, 2)
        if electric:
            d.rectangle((x + 14, y - 23, x + 22, y - 18), 1)
        for a in (turned / 2, turned / 2 + np.pi):          # legs. On an electric one they hardly move
            a = a / 3 if electric else a
            foot = crank[0] + 5 * np.cos(a), crank[1] + 5 * np.sin(a)
            knee = (seat[0] + foot[0]) / 2 + 7, (seat[1] + foot[1]) / 2 - 3
            d.line((*seat, *knee, *foot, foot[0] + 4, foot[1]), 1, 2)
        neck = x + 18, y - 47
        d.line((*seat, *neck), 1, 5); d.line((neck[0], neck[1] + 3, x + 24, y - 38, *bars), 1, 2)
        d.ellipse((neck[0] - 2, neck[1] - 10, neck[0] + 7, neck[1] - 1), 0, 1)
        d.pieslice((neck[0] - 4, neck[1] - 13, neck[0] + 8, neck[1] - 1), 180, 360, 1)      # a helmet

    def frame(self, i):
        t = i / FPS
        f = self.page.copy()
        dog = None
        with pen(f) as d:
            for start, speed, electric in ((.5, 62, False), (10.5, 105, True)):              # pixels a second
                x = -50 + (t - start) * speed
                if -50 < x < W + 80:
                    self._rider(d, round(x), STREET, x / 11, electric)
                    dog = dog if electric else round(x) - 58
        if dog is not None:                                 # the dogcow can keep up with one of them
            pic = art.cairo("z", night=True)
            art.stamp(f, pic, dog, STREET - pic[0].shape[0] - 2 * (i // 3 % 2) + 1)
        return f
