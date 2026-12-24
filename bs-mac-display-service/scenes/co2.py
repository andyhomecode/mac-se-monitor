"""Charles Keeling's curve, drawn by a chart recorder, up on Mauna Loa. A tooth for every year: the world's plants breathing."""
import numpy as np

import art
import feeds
import icons
import macui
from paint import black, pen, words
from screen import W, font

FPS, DRAW, HOLD = 15, 14, 9
X0, X1, Y0, Y1 = 60, 440, 66, 286
SCALES = ((None, "Since 1958"), (25, "25 Years"), (10, "10 Years"), (2, "2 Years"))         # with the wheel


class CO2:
    name, fps, seconds = "co2", FPS, DRAW + HOLD
    frames = FPS * (DRAW + HOLD)
    uses = needs = "co2",
    box, enter, title = None, "barn door", "Mauna Loa"
    loading = "Putting paper in the plotter\u2026", art.bigger(icons.PLOTTER)

    def __init__(self, sample=False, when=None):
        d, at, _ = feeds.facts("co2", sample)
        self.d = d
        t, v = np.array([p[0] for p in d["since"]]), np.array([p[1] for p in d["since"]])
        t, v = np.append(t, max(1970 + at / 31556952, t[-1] + .01)), np.append(v, d["ppm"])
        self.t, self.v = t, v
        self.sheets = {None: self._sheet(0)}

    def _sheet(self, scale, by_hand=False):
        """The paper at one scale: (across and down for each reading, where 1984 is, the picture)."""
        d, t, v, years = self.d, self.t, self.v, SCALES[scale][0]
        first, last, lo, hi = 1957, t[-1] + 1, 300, max(v.max() + 8, 440)
        by, each = 10, 10                                   # ppm and years between the lines
        if years:
            seen = v[t >= t[-1] - years]
            first, last, lo, hi = t[-1] - years, t[-1] + years / 40, np.floor(seen.min() - 2), seen.max() + 3
            by, each = 10 if hi - lo > 40 else 5 if hi - lo > 15 else 2, 5 if years > 12 else 1
        across, down = X0 + (t - first) / (last - first) * (X1 - X0), Y1 - (v - lo) / (hi - lo) * (Y1 - Y0)
        f = black()
        small = font(9, "Geneva")
        with pen(f) as p:
            words(p, 24, 8, "Carbon Dioxide", font(24, "New York", "bold")); words(p, 25, 38, "in the air on Mauna Loa, Hawaii. Parts per million", small)
            p.rectangle((X0, Y0, X1, Y1), 1)                # the paper
            for x in range(X0 + 4, X1, 9):                  # sprocket holes
                p.rectangle((x, Y0 + 2, x + 2, Y0 + 4), 0); p.rectangle((x, Y1 - 4, x + 2, Y1 - 2), 0)
            for ppm in range(int(lo // by + 1) * by, int(hi), by):
                y = Y1 - (ppm - lo) / (hi - lo) * (Y1 - Y0)
                p.point([(x, y) for x in range(X0, X1, 3 if ppm % 50 == 0 else 6)], 0)
                if years or ppm % 50 == 0 or ppm == 320:
                    words(p, X0 - 6, y - 6, ppm, small, 1, 1)
            for year in range(int(-(-first // each)) * each if years else 1960, int(last) + bool(years), each):
                x = X0 + (year - first) / (last - first) * (X1 - X0)
                p.point([(x, y) for y in range(Y0 + 6, Y1 - 6, 3)], 0); words(p, x, Y1 + 4, year, small, 1, .5)
            mac = X0 + (1984 - first) / (last - first) * (X1 - X0)
            if by_hand:                                     # what to choose from
                for n, (_, label) in enumerate(SCALES):
                    p.ellipse((24 + n * 112, 318, 35 + n * 112, 329), 0, 1)
                    if n == scale:
                        p.ellipse((27 + n * 112, 321, 32 + n * 112, 326), 1)
                    words(p, 41 + n * 112, 316, label)
            else:
                words(p, 24, 314, f"It was {d['before_industry']} before we started burning things. It's risen {d['rise_in_year']:.1f} in the last year.", small)
                words(p, 24, 326, "Dips are the northern summer, when the trees breathe it in", small)
        return across, down, mac, f

    def frame(self, i):
        t = i / FPS
        go = min(t / DRAW, 1)
        f, then, mac = self._draw(self.sheets[None], go)
        if then and go == 1:
            macui.explain(f, (mac, then - 16), "1984", f"The Macintosh comes out. There's {np.interp(1984, self.t, self.v):.0f} parts per million in the air. It's {self.v[-1]:.0f} now.",
                          i - round((DRAW + 1) * FPS), (430, 300))
        return f

    def _draw(self, sheet, go):
        """The pen that much of the way along: (the picture, how far down the line is in 1984 or None, how far across that is)."""
        xs, ys, mac, still = sheet
        on = int(np.searchsorted(xs, X0))                   # the first reading on the paper
        n = min(max(on + int((len(xs) - on) * go), on + 2), len(xs))
        f = still.copy()
        pts = list(zip(xs[on:n].tolist(), ys[on:n].tolist()))
        x, y = pts[-1]
        big = font(24, "New York", "bold")
        with pen(f) as d:
            d.line(pts, 0, 2)
            d.rectangle((X1 + 12, Y0 - 6, X1 + 20, Y1 + 6), None, 1)                 # the rail, and the pen's arm
            d.rectangle((X1 + 8, y - 6, X1 + 24, y + 6), 1); d.polygon([(x + 2, y), (X1 + 8, y - 4), (X1 + 8, y + 4)], 1, 0)
            d.ellipse((x - 2, y - 2, x + 2, y + 2), 0)
            words(d, W - 24, 8, f"{self.v[n - 1]:.1f}", big, 1, 1); words(d, W - 24, 38, str(int(self.t[n - 1])), font(12), 1, 1)
        if not X0 < mac < x:
            return f, None, mac
        then = np.interp(mac, xs, ys)
        art.stamp(f, art.TINY_MAC, int(mac) - 5, int(then) - 26)
        with pen(f) as d:
            words(d, mac, then - 40, "1984", font(9, "Geneva"), 0, .5)
        return f, then, mac

    # -- by hand ----------------------------------------------------------------

    paged = flat = True

    def stops(self):
        return len(SCALES)

    def pick(self, n, opened, t, age):
        if n not in self.sheets:
            self.sheets[n] = self._sheet(n, True)
        return self._draw(self.sheets[n], min(age / 1.5, 1))[0]
