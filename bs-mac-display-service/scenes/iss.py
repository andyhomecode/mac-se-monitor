"""Mission Control's big map: where the space station is right now, its track, and night falling over the world."""
import time

import numpy as np

import feeds
import logos
import macui
from paint import black, pattern, pen, words
from places import HOME, miles
from screen import H, W, font
from world import Map, daylight

FPS = 10
MAP = 6, 26, 500, 236
SEEN = 1400                                                 # miles away that it can be above the horizon


def between(path, t):
    """(lat, lon, altitude, sunlit) at a time, along the great circle between two points of the path."""
    times = [p["time"] for p in path]
    k = int(np.clip(np.searchsorted(times, t) - 1, 0, len(path) - 2))
    a, b = path[k], path[k + 1]
    go = np.clip((t - a["time"]) / (b["time"] - a["time"]), 0, 1)

    def v(p):
        la, lo = np.radians((p["lat"], p["lon"]))
        return np.array([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)])
    p, q = v(a), v(b)
    w = np.arccos(np.clip(p @ q, -1, 1))
    s = (np.sin((1 - go) * w) * p + np.sin(go * w) * q) / np.sin(w) if w > 1e-6 else p
    return np.degrees(np.arcsin(s[2])), np.degrees(np.arctan2(s[1], s[0])), a["altitude_mi"] + (b["altitude_mi"] - a["altitude_mi"]) * go, a["sunlit"]


class ISS:
    name, fps, seconds = "iss", FPS, 24
    frames = FPS * 24
    uses = needs = "iss",
    box, enter, title, splash = None, "barn door", "Station", staticmethod(logos.nasa)

    def __init__(self, sample=False, when=None):
        d, _, self.live = feeds.facts("iss", sample)
        self.path = d["path"]
        self.now = min(max(time.time(), self.path[0]["time"]), self.path[-1]["time"] - 60)
        m = self.map = Map(MAP, -180, 180, -78, 84)
        light = daylight(m, self.now)
        f = black()
        day = light > 0
        f[m.land & day] = pattern(.55)[m.land & day]
        f[m.land & ~day] = pattern(.14)[m.land & ~day]
        f[m.coast] = True
        edge = np.zeros((H, W), bool)                       # where day meets night
        edge[:, 1:] |= day[:, 1:] ^ day[:, :-1]
        edge[1:] |= day[1:] ^ day[:-1]
        gy, gx = np.mgrid[0:H, 0:W]
        f[edge & m.inside & ((gx + gy) % 3 < 2)] = True
        with pen(f) as d:
            x, y, w, h = MAP
            for lon in range(-150, 180, 30):
                gx_ = m.at(lon, 0)[0]
                d.point([(gx_, yy) for yy in range(y, y + h, 8)], 1)
            for lat in range(-60, 90, 30):
                gy_ = m.at(0, lat)[1]
                d.point([(xx, gy_) for xx in range(x, x + w, 8)], 1)
            d.rectangle((x - 1, y - 1, x + w, y + h), None, 1)
            hx, hy = m.at(HOME[1], HOME[0])
            d.rectangle((hx - 3, hy - 3, hx + 3, hy + 3), 0, 1)
            words(d, x, 5, "INTERNATIONAL SPACE STATION", font(12)); words(d, x + w, 5, "MISSION CONTROL", font(12), 1, 1)
            d.rectangle((x - 1, 268, x + w, 334), None, 1)
            for k in range(1, 4):
                d.line((x + k * 125, 268, x + k * 125, 334), 1)
        # The track: solid behind, dashes ahead
        for ahead in (False, True):
            t = np.arange(self.now, self.now + 5500, 20) if ahead else np.arange(self.now - 2700, self.now, 20)
            t = t[(t > self.path[0]["time"]) & (t < self.path[-1]["time"])]
            for run in m.track([between(self.path, s)[1::-1] for s in t]):
                with pen(f) as d:
                    if ahead:
                        for a, b in zip(run[::3], run[1::3]):
                            d.line((*a, *b), 1, 2)
                    else:
                        d.line(run, 0, 4); d.line(run, 1, 2)
        self.still = f

    def _station(self, d, x, y):
        d.rectangle((x - 13, y - 8, x + 13, y + 8), 0)
        for a in (-11, -7, 5, 9):
            d.rectangle((x + a, y - 7, x + a + 2, y - 1), 1); d.rectangle((x + a, y + 1, x + a + 2, y + 7), 1)
        d.line((x - 11, y, x + 11, y), 1); d.rectangle((x - 2, y - 3, x + 2, y + 3), 1)

    def frame(self, i):
        t = self.now + i / FPS
        lat, lon, high, sunlit = between(self.path, t)
        away = miles((lat, lon), HOME)
        f = self.still.copy()
        x, y = self.map.at(lon, lat)
        with pen(f) as d:
            r = i % 20 * 1.6
            d.ellipse((x - r, y - r, x + r, y + r), None, 1)
            self._station(d, x, y)
            big, small = font(18, "New York", "bold"), font(9, "Geneva")
            up = away < SEEN
            cells = [("Latitude", f"{abs(lat):.2f}\u00b0 {'N' if lat >= 0 else 'S'}", f"Longitude {abs(lon):.2f}\u00b0 {'E' if lon >= 0 else 'W'}"),
                     ("Altitude", f"{high:.1f} mi", "17,100 miles an hour"), ("From New York", f"{away:,.0f} mi", "Go outside and wave!" if up else "Below the horizon"),
                     ("Aboard it's", "Day" if sunlit else "Night", "16 sunrises a day")]
            for k, (label, value, more) in enumerate(cells):
                cx = 14 + k * 125
                words(d, cx, 271, label, font(12)); words(d, cx, 289, value, big); words(d, cx, 317, more, small, not up or k != 2 or i // 4 % 2)
        if 8 * FPS < i < 17 * FPS:
            macui.explain(f, self.map.at(HOME[1], HOME[0]), "You are here", "It's up there now. Go outside and wave!" if up
                          else f"The station is {away:,.0f} miles away. Within {SEEN:,}, it's in your sky.", i - 8 * FPS, (420, 230))
        return f
