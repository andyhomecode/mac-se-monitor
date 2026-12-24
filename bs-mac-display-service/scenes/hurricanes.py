"""Named storms in the Atlantic, on the kind of paper chart people used to track them with a pencil."""
import datetime as dt

import numpy as np

import art
import feeds
import icons
from paint import black, pattern, pen, words
from places import compass
from screen import H, W, font
from world import Map

FPS, EACH, MOST = 15, 10, 3


class Hurricanes:
    name, fps = "hurricanes", FPS
    seconds = EACH * 2
    uses = needs = "hurricanes",
    nothing = "there are no storms in the Atlantic."
    box, enter, title = None, "wipe", "Hurricanes"
    loading = "Boarding up the windows\u2026", art.bigger(icons.HURRICANE)

    def __init__(self, sample=False, when=None):
        d, _, _ = feeds.facts("hurricanes", sample)
        self.storms = d["storms"][:MOST]
        if not self.storms:
            raise feeds.Nothing
        self.frames = FPS * EACH * len(self.storms)
        m = self.map = Map((0, 0, W, 256), -100, -14, 5, 48)
        f = black()
        f[m.land] = pattern(.4)[m.land]; f[m.coast] = True
        with pen(f) as p:
            for lon in range(-100, -10, 5):
                x = m.at(lon, 0)[0]
                p.point([(x, y) for y in range(0, 256, 4)], 1)
            for lat in range(5, 50, 5):
                y = m.at(-100, lat)[1]
                p.point([(x, y) for x in range(0, W, 4)], 1)
                words(p, W - 4, y - 12, f"{lat}\u00b0", font(9, "Geneva"), 1, 1)
            p.rectangle((0, 256, W, H), 0); p.line((0, 256, W, 256), 1); p.line((0, 258, W, 258), 1)
        self.still = f

    def _swirl(self, f, x, y, r, t, hurricane):
        """The chart symbol, turning. A plain storm's middle is open."""
        gy, gx = np.mgrid[0:H, 0:W]
        far, a = np.hypot(gx - x, gy - y), np.arctan2(gy - y, gx - x)
        arms = np.cos(2 * (a + t * 2.4) + 3.2 * np.log(np.maximum(far, 1) / r + .2)) > .1 + far / r * .35
        on = ((far < r * .62) | (arms & (far < r * 1.7))) & (gy < 254)
        f[(far < r * 1.9) & (gy < 254)] &= pattern(.2)[(far < r * 1.9) & (gy < 254)]
        f[on] = True
        f[far < (r * .2 if hurricane else r * .45)] = False

    def frame(self, i):
        k, n = divmod(i, FPS * EACH)
        s, t = self.storms[k], i / FPS
        f = self.still.copy()
        with pen(f) as d:
            pts = [self.map.at(lon, lat) for _, lat, lon in s["path"]]
            show = pts[:max(int(len(pts) * min(n / FPS / 2, 1)), 1)]
            if len(show) > 1:
                d.line(show, 0, 4); d.line(show, 1, 2)
            for x, y in show:
                d.ellipse((x - 3, y - 3, x + 3, y + 3), 1, 0)
            big = "HURRICANE" if s["kind"] == "hurricane" else "TROPICAL STORM"
            words(d, 14, 266, big, font(12)); words(d, 14, 282, s["name"], font(36, "New York", "bold"))
            if s["category"]:
                d.ellipse((222, 270, 278, 326), 1); words(d, 251, 278, s["category"], font(36, "New York", "bold"), 0, .5)
                words(d, 250, 328, "Category", font(9, "Geneva"), 1, .5)
            rows = [("Winds", f"{s['wind_mph']} mph")]
            if s["moving_mph"]:
                rows.append(("Moving", f"{compass(s['moving_deg'])} at {s['moving_mph']} mph"))
            if s["pressure_mb"]:
                rows.append(("Pressure", f"{s['pressure_mb']} mb"))
            rows.append(("As of", f"{dt.datetime.fromtimestamp(s['time']):%a %-I:%M %p}"))
            for q, (label, value) in enumerate(rows):
                words(d, 304, 265 + q * 18, label, font(12)); words(d, W - 14, 265 + q * 18, value, font(12), 1, 1)
        for other in self.storms:
            x, y = self.map.at(other["lon"], other["lat"])
            self._swirl(f, x, y, 9 + 2.4 * other["category"], t, other["kind"] == "hurricane")
        return f
