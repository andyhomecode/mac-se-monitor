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
        first, last, lo, hi = 1957, t[-1] + 1, 300, max(v.max() + 8, 440)
        self.x = X0 + (t - first) / (last - first) * (X1 - X0)
        self.y = Y1 - (v - lo) / (hi - lo) * (Y1 - Y0)
        self.t, self.v = t, v
        f = black()
        small = font(9, "Geneva")
        with pen(f) as p:
            words(p, 24, 8, "Carbon Dioxide", font(24, "New York", "bold")); words(p, 25, 38, "in the air on Mauna Loa, Hawaii. Parts per million", small)
            p.rectangle((X0, Y0, X1, Y1), 1)                # the paper
            for x in range(X0 + 4, X1, 9):                  # sprocket holes
                p.rectangle((x, Y0 + 2, x + 2, Y0 + 4), 0); p.rectangle((x, Y1 - 4, x + 2, Y1 - 2), 0)
            for ppm in range(310, int(hi), 10):
                y = Y1 - (ppm - lo) / (hi - lo) * (Y1 - Y0)
                p.point([(x, y) for x in range(X0, X1, 3 if ppm % 50 == 0 else 6)], 0)
                if ppm % 50 == 0 or ppm == 320:
                    words(p, X0 - 6, y - 6, ppm, small, 1, 1)
            for year in range(1960, int(last), 10):
                x = X0 + (year - first) / (last - first) * (X1 - X0)
                p.point([(x, y) for y in range(Y0 + 6, Y1 - 6, 3)], 0); words(p, x, Y1 + 4, year, small, 1, .5)
            mac = X0 + (1984 - first) / (last - first) * (X1 - X0)
            self.mac = mac
            words(p, 24, 314, f"It was {d['before_industry']} before we started burning things. It's risen {d['rise_in_year']:.1f} in the last year.", small)
            words(p, 24, 326, "Dips are the northern summer, when the trees breathe it in", small)
        self.still = f

    def frame(self, i):
        t = i / FPS
        go = min(t / DRAW, 1)
        n = max(int(len(self.x) * go), 2)
        f = self.still.copy()
        pts = list(zip(self.x[:n].tolist(), self.y[:n].tolist()))
        x, y = pts[-1]
        big = font(24, "New York", "bold")
        with pen(f) as d:
            d.line(pts, 0, 2)
            d.rectangle((X1 + 12, Y0 - 6, X1 + 20, Y1 + 6), None, 1)                 # the rail, and the pen's arm
            d.rectangle((X1 + 8, y - 6, X1 + 24, y + 6), 1); d.polygon([(x + 2, y), (X1 + 8, y - 4), (X1 + 8, y + 4)], 1, 0)
            d.ellipse((x - 2, y - 2, x + 2, y + 2), 0)
            words(d, W - 24, 8, f"{self.v[n - 1]:.1f}", big, 1, 1); words(d, W - 24, 38, str(int(self.t[n - 1])), font(12), 1, 1)
        if x > self.mac:
            small_mac = art.TINY_MAC
            art.stamp(f, small_mac, int(self.mac) - 5, int(np.interp(self.mac, self.x, self.y)) - 26)
            with pen(f) as d:
                words(d, self.mac, np.interp(self.mac, self.x, self.y) - 40, "1984", font(9, "Geneva"), 0, .5)
            then = np.interp(self.mac, self.x, self.y)
            if go == 1:
                macui.explain(f, (self.mac, then - 16), "1984", f"The Macintosh comes out. There's {np.interp(self.mac, self.x, self.v):.0f} parts per million in the air. It's {self.v[-1]:.0f} now.",
                              i - round((DRAW + 1) * FPS), (430, 300))
        return f
