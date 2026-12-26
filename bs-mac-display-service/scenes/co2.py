"""Charles Keeling's curve, drawn by a chart recorder, up on Mauna Loa. A tooth for every year: the world's plants breathing.

Then the last two years, close enough to see it breathe, and how far it's come. A click draws the last 25 years, or 10."""
import numpy as np

import art
import feeds
import icons
from paint import large, pen, words
from scenes.slides import Slides
from screen import H, W, font

FPS, DRAW, WHOLE, EACH = 15, 9, 16, 9                       # DRAW: seconds to draw the curve
X0, X1, Y0, Y1 = 14, 440, 40, 318                           # where the pen goes


class CO2(Slides):
    name, fps = "co2", FPS
    uses = needs = "co2",
    box, enter, title = None, "barn door", "Mauna Loa"
    loading = "Putting paper in the plotter\u2026", art.bigger(icons.PLOTTER)

    def __init__(self, sample=False, when=None):
        d, at, _ = feeds.facts("co2", sample)
        self.d = d
        t, v = np.array([p[0] for p in d["since"]]), np.array([p[1] for p in d["since"]])
        self.t, self.v = np.append(t, max(1970 + at / 31556952, t[-1] + .01)), np.append(v, d["ppm"])
        self.paper = np.ones((H, W), bool)
        with pen(self.paper) as p:
            for x in range(6, W, 24):                       # sprocket holes
                for y in (5, H - 13):
                    p.rectangle((x, y, x + 9, y + 7), 0)
        self.lay_out([(self._whole, WHOLE), (self._breath, EACH), (self._then, EACH)])

    def _curve(self, years, go, wide=5, foot=Y1):
        """The paper with that much of the curve on it, and the pen: (picture, the latest reading, where a year is)."""
        first, last = (self.t[-1] - years, self.t[-1]) if years else (1957, self.t[-1])
        seen = self.t >= first
        t, v = self.t[seen], self.v[seen]
        lo, hi = (v.min() - 1, v.max() + 1) if years else (300, v.max())
        xs, ys = X0 + (t - first) / (last - first) * (X1 - X0), foot - (v - lo) / (hi - lo) * (foot - Y0)
        n = min(max(int(len(t) * go), 2), len(t))
        f = self.paper.copy()
        x, y = xs[n - 1], ys[n - 1]
        with pen(f) as d:
            d.line(list(zip(xs[:n].tolist(), ys[:n].tolist())), 0, wide, "curve")
            d.rectangle((474, 0, 490, H), 1, 0, 2)          # the rail, and the pen's arm
            d.rectangle((464, y - 16, 500, y + 16), 0); d.polygon([(x + 3, y), (464, y - 9), (464, y + 9)], 0)
            d.ellipse((x - 5, y - 5, x + 5, y + 5), 0)
        return f, v[n - 1], t[n - 1], lambda year: (np.interp(year, t, xs), np.interp(year, t, ys))

    def _whole(self, t):
        f, now, year, at = self._curve(None, min(t / DRAW, 1), 4)
        with pen(f) as d:
            words(d, 20, 18, f"{now:.0f}", font(96, "New York", "bold"), 0)
            words(d, 22, 122, f"CO2 in the air, {int(year)}", font(24, "New York"), 0)
        if t > DRAW + 1:                                    # the Macintosh comes out
            x, y = at(1984)
            mac = art.happy_mac("happy", 2)
            with pen(f) as d:
                d.line((x, y + 6, x, 262), 0, 3); d.ellipse((x - 7, y - 7, x + 7, y + 7), 1, 0, 3)
                words(d, int(x) + 44, 268, f"1984: {np.interp(1984, self.t, self.v):.0f}", font(36, "New York", "bold"), 0)
            art.stamp(f, mac, int(x) - mac[0].shape[1] // 2, 256)
        return f

    def _breath(self, t):
        f, *_ = self._curve(2, min(t / 4, 1), 7, 226)
        with pen(f) as d:
            words(d, 234, 240, "The dip is summer,", font(36, "New York"), 0, .5); words(d, 234, 280, "when trees inhale", font(36, "New York"), 0, .5)
        return f

    def _then(self, t):
        """Before we started burning things, and now, as two stacks of paper."""
        f, was = self.paper.copy(), self.d["before_industry"]
        now = was + (self.d["ppm"] - was) * min(max(t - 1, 0) / 2.5, 1)
        with pen(f) as d:
            for x, n, says in ((40, was, "Before coal"), (276, now, "Now")):
                top = 282 - n * .44
                d.rectangle((x, top, x + 196, 282), 0)
                words(d, x + 98, top + 8, f"{n:.0f}", font(84, "New York", "bold"), 1, .5)
                words(d, x + 98, 286, says, font(36, "New York"), 0, .5)
            words(d, W / 2, 24, "CO2 in the air", font(36, "New York"), 0, .5)
        return f

    def more(self, n, age):
        years = (25, 10, 25)[n]
        f, now, *_ = self._curve(years, min(age / 3, 1))
        with pen(f) as d:
            words(d, 20, 18, f"{years} years", font(48, "New York", "bold"), 0)
            grown = self.v[-1] - np.interp(self.t[-1] - years, self.t, self.v)
            large(d, 20, 76, f"Up {grown:.0f}", 240, (36,), 0)
        return f
