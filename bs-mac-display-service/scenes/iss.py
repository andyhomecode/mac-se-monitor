"""Mission Control's big map: where the space station is right now, its track, and night falling over the world.

What's under it, how far off that is, and what it's like up there take turns below, and when it can next be seen from here. A click has Mission Control's own numbers."""
import datetime as dt
import time

import numpy as np

import feeds
import logos
from paint import black, large, pattern, pen, words
from places import home, miles
from scenes.slides import Slides
from screen import H, W, font
from world import Map, daylight

FPS, EACH = 10, 7
MAP = 0, 0, W, 246
SEEN = 1400                                                 # miles away that it can be above the horizon
NEAR = 900                                                  # miles that still count as near somewhere
PLACES = (("New York", 41, -74), ("Miami", 26, -80), ("Chicago", 42, -88), ("Denver", 40, -105), ("Los Angeles", 34, -118), ("Seattle", 48, -122), ("Mexico City", 19, -99), ("Alaska", 61, -150),
          ("Hawaii", 21, -158), ("Bermuda", 32, -65), ("Newfoundland", 48, -54), ("Panama", 9, -80), ("Bogota", 5, -74), ("Lima", -12, -77), ("the Amazon", -4, -62), ("Rio", -23, -43), ("Buenos Aires", -35, -58),
          ("Cape Horn", -54, -68), ("Santiago", -33, -71), ("the Galapagos", -1, -91), ("Easter Island", -27, -109), ("Tahiti", -18, -149), ("Samoa", -14, -171), ("Fiji", -18, 178), ("New Zealand", -41, 174),
          ("Sydney", -34, 151), ("Perth", -32, 116), ("Darwin", -12, 131), ("Tasmania", -43, 147), ("New Guinea", -6, 144), ("Guam", 13, 145), ("Manila", 15, 121), ("Tokyo", 36, 140), ("Seoul", 37, 127),
          ("Beijing", 40, 116), ("Hong Kong", 22, 114), ("Bangkok", 14, 100), ("Singapore", 1, 104), ("Java", -7, 110), ("Mongolia", 47, 104), ("Siberia", 51, 85), ("Kamchatka", 52, 158), ("Tibet", 31, 88), ("Delhi", 29, 77),
          ("Mumbai", 19, 73), ("Sri Lanka", 7, 81), ("the Maldives", 3, 73), ("Kabul", 34, 69), ("Tehran", 36, 51), ("Dubai", 25, 55), ("Moscow", 51, 38), ("Istanbul", 41, 29), ("Cairo", 30, 31), ("Athens", 38, 24),
          ("Rome", 42, 12), ("Berlin", 51, 13), ("Paris", 49, 2), ("London", 51, 0), ("Ireland", 52, -8), ("Madrid", 40, -4), ("the Azores", 38, -27), ("the Sahara", 23, 8), ("Dakar", 15, -17), ("Lagos", 6, 3),
          ("Timbuktu", 17, -3), ("Khartoum", 16, 33), ("Nairobi", -1, 37), ("the Congo", -2, 22), ("Madagascar", -19, 47), ("Cape Town", -34, 18), ("Angola", -12, 17), ("Mauritius", -20, 57), ("Saint Helena", -16, -6),
          ("Tristan da Cunha", -37, -12), ("the Falklands", -51, -59), ("Iceland", 52, -20), ("Midway", 28, -177), ("the Aleutians", 52, -176))


def under(lat, lon):
    """What to call the place down there."""
    name, a, b = min(PLACES, key=lambda p: miles((lat, lon), p[1:]))
    if miles((lat, lon), (a, b)) < NEAR:
        return f"Over {name}" if miles((lat, lon), (a, b)) < 250 else f"Near {name}"
    if lat < -40:
        return "The Southern Ocean"
    return "The Indian Ocean" if 25 < lon < 115 and lat < 25 else "The Atlantic" if -70 < lon < 20 else "The Pacific"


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


class ISS(Slides):
    name, fps = "iss", FPS
    extras = -1,                                            # it's the same for all three
    uses, needs = ("iss", "iss_passes"), ("iss",)
    box, enter, title, splash = None, "barn door", "ISS", staticmethod(logos.nasa)

    def __init__(self, sample=False, when=None):
        d, _, self.live = feeds.facts("iss", sample)
        self.path = d["path"]
        self.now = min(max(time.time(), self.path[0]["time"]), self.path[-1]["time"] - 60)
        m = self.map = Map(MAP, -180, 180, -66, 78)
        light = daylight(m, self.now)
        f = black()
        day = light > 0
        f[m.land & day] = pattern(.6)[m.land & day]
        f[m.land & ~day] = pattern(.14)[m.land & ~day]
        f[m.coast] = True
        hx, hy = m.at(*home()[::-1])
        for ahead in (False, True):                         # the track: solid behind, dashes ahead
            t = np.arange(self.now, self.now + 5000, 20) if ahead else np.arange(self.now - 1500, self.now, 20)
            t = t[(t > self.path[0]["time"]) & (t < self.path[-1]["time"])]
            for run in m.track([between(self.path, s)[1::-1] for s in t]):
                with pen(f) as d:
                    if ahead:
                        for a in range(0, len(run) - 3, 6):
                            d.line(run[a:a + 4], 0, 7); d.line(run[a:a + 4], 1, 3)
                    else:
                        d.line(run, 0, 9); d.line(run, 1, 5)
        with pen(f) as d:
            d.ellipse((hx - 8, hy - 8, hx + 8, hy + 8), 0, 1, 2); d.ellipse((hx - 3, hy - 3, hx + 3, hy + 3), 1)
            d.rectangle((0, MAP[3], W, H), 0); d.line((0, MAP[3], W, MAP[3]), 1, 2)
        self.still = f
        self.next = min((dict(p, place=place["name"]) for place in (feeds.maybe("iss_passes", sample) or {}).get("places", ()) for p in place["passes"] if p["starts"] > time.time()), key=lambda p: p["starts"], default=None)
        self.lay_out([lambda t, n=n: self._look(n, t) for n in range(3 + bool(self.next))], EACH)

    def _where(self, n, t):
        lat, lon, high, sunlit = between(self.path, self.now + n * EACH + t)
        return lat, lon, high, sunlit, miles((lat, lon), home())

    @staticmethod
    def _station(d, x, y):
        """Three times the size it was: eight panels on a truss."""
        d.rectangle((x - 31, y - 21, x + 31, y + 21), 0)
        for a in (-28, -18, 12, 22):
            d.rectangle((x + a, y - 18, x + a + 6, y - 3), 1); d.rectangle((x + a, y + 3, x + a + 6, y + 18), 1)
        d.line((x - 28, y, x + 28, y), 1, 3); d.rectangle((x - 5, y - 9, x + 5, y + 9), 1)

    def _look(self, n, t):
        lat, lon, high, sunlit, away = self._where(n, t)
        f = self.still.copy()
        x, y = self.map.at(lon, lat)
        with pen(f) as d:
            r = 26 + t % 1.6 * 22
            d.ellipse((x - r, y - r, x + r, y + r), None, 1, 2)
            self._station(d, round(x), round(y))
            d.rectangle((0, MAP[3], W, H), 0); d.line((0, MAP[3], W, MAP[3]), 1, 2)
            up = away < SEEN
            at = dt.datetime.fromtimestamp(self.next["starts"]) if self.next else dt.datetime.now()
            day = ("Today", "Tomorrow")[(at.date() - dt.date.today()).days] if (at.date() - dt.date.today()).days < 2 else f"{at:%A}"
            first, then = ((under(lat, lon), "The space station, now"), (f"{away:,.0f} miles away", "Go outside and wave!" if up else "Below our horizon"),
                           (f"{'Day' if sunlit else 'Night'} on board", "for 45 minutes at a time"),
                           (f"{day}, {at:%-I:%M %p}", f"See it from {self.next['place'] if self.next else 'here'}"))[n]
            large(d, W // 2, 250, first, W - 20, (48, 36), align=.5, style="bold")
            if n != 1 or not up or t % 1 < .7:
                large(d, W // 2, 306, then, W - 20, (24,), align=.5)
        return f

    def more(self, n, age):
        lat, lon, high, sunlit, away = self._where(n, age)
        f = black()
        with pen(f) as d:
            d.rectangle((0, 0, W, 50), 1); words(d, W // 2, 2, "Mission Control", font(36, "New York", "bold"), 0, .5)
            for k, (what, value) in enumerate((("Latitude", f"{abs(lat):.2f}\u00b0 {'N' if lat >= 0 else 'S'}"), ("Longitude", f"{abs(lon):.2f}\u00b0 {'E' if lon >= 0 else 'W'}"),
                                               ("Up", f"{high:.1f} miles"), ("Speed", "17,100 mph"), ("Sunrises", "16 a day"))):
                words(d, 14, 68 + k * 54, what, font(24, "New York")); words(d, W - 14, 60 + k * 54, value, font(36, "New York"), 1, 1)
        return f
