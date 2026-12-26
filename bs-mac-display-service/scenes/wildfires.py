"""Wildfires. Smokey says how many are burning today, a map of the country shows where, and then it closes in on them, the biggest first. At the end, all of this year's.

A click on Smokey says who starts them. On a fire, it's the fire's real outline, with Manhattan for scale, and on the year, the biggest ones' outlines."""
import datetime as dt

import numpy as np

import art
import feeds
import icons
import smokey
from paint import black, large, paragraph, pen, shape, words
from scenes.iceberg import ISLAND
from scenes.slides import Slides
from screen import H, W, bayer, font
from world import Map, _states

FPS, EACH, SOME = 24, 9, 4                                  # SOME: fires that get a map of their own
FOOT = 254                                                  # where the words under a map start
MOVE = 1.8                                                  # seconds to close in
MANHATTAN = 14590                                           # acres
COUNTRY = -125.5, -66, 24, 50                               # west, east, south, north
STATES = dict(zip("AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY".split(),
                  "Alabama Alaska Arizona Arkansas California Colorado Connecticut Delaware Florida Georgia Hawaii Idaho Illinois Indiana Iowa Kansas Kentucky Louisiana Maine Maryland Massachusetts Michigan Minnesota "
                  "Mississippi Missouri Montana Nebraska Nevada New_Hampshire New_Jersey New_Mexico New_York North_Carolina North_Dakota Ohio Oklahoma Oregon Pennsylvania Rhode_Island South_Carolina South_Dakota Tennessee "
                  "Texas Utah Vermont Virginia Washington West_Virginia Wisconsin Wyoming".split()))
JERSEY = 4.71e6                                             # acres of land in New Jersey


def flame(d, x, foot, tall, t, seed=0):
    """A fire, `tall` dots high, with its foot at (x, foot)."""
    lean = .16 * np.sin(t * 5 + seed) + .1 * np.sin(t * 8.3 + seed * 2)
    for size, ink in ((1.18, 0), (1, 1), (.52, 0)):
        h, w = tall * size, tall * size * .36
        y = foot + (tall * .06 if size > 1 else 0) - (tall * .04 if size < 1 else 0)
        flick = .1 * np.sin(t * 11 + seed + size)
        d.polygon([(x - w * .55, y), (x - w, y - h * .3), (x - w * .72, y - h * .52), (x - w * .5, y - h * (.72 + flick)), (x - w * .22, y - h * .6),
                   (x + lean * h, y - h), (x + w * .34, y - h * .62), (x + w * .62, y - h * (.78 - flick)), (x + w * .96, y - h * .34), (x + w * .55, y)], ink)


class Wildfires(Slides):
    name, fps = "wildfires", FPS
    uses = needs = "wildfires",
    box, enter, title = None, "iris", "Wildfires"
    loading = "Filling the bucket\u2026", art.bigger(icons.SMOKEY)

    def __init__(self, sample=False, when=None):
        d, self.time, _ = feeds.facts("wildfires", sample, when)
        self.fires, self.many, self.year, self.biggest, self.flags = d["burning"], d["how_many"], d["year"], d["biggest"], d["red_flags"]
        self.maps = {}
        near = lambda f: COUNTRY[0] < f["lon"] < COUNTRY[1] and COUNTRY[2] < f["lat"] < COUNTRY[3]
        self.shown = self.fires[:SOME]
        self.near = [f for f in self.fires if near(f)]
        self.lay_out([(self._sign, EACH)] + [(self._country, 7)] * bool(self.near) + [(lambda t, f=f: self._close(f, t), EACH) for f in self.shown] + [(self._all_year, EACH)])
        self.what = ["sign"] + ["country"] * bool(self.near) + self.shown + ["year"]

    # -- Smokey -----------------------------------------------------------------

    @staticmethod
    def _bear(f):
        art.stamp(f, smokey.bear(), -2, 46)

    def _sign(self, t):
        f = black()
        self._bear(f)
        with pen(f) as d:
            for x in (278, 456):                            # its posts
                d.rectangle((x, 250, x + 16, H), 1)
                for y in range(256, H, 9):
                    d.line((x + 4, y, x + 12, y + 2), 0)
            d.rounded_rectangle((246, 26, 504, 262), 10, 1); d.rounded_rectangle((252, 32, 498, 256), 7, 1, 0, 3)
            large(d, 375, 40, "Wildfires", 232, (48, 36), 0, .5, style="bold"); large(d, 375, 92, "burning today", 232, (36, 24), 0, .5)
            large(d, 375, 130, str(round(self.many * min(t / 1.2, 1))), 220, (96, 72), 0, .5, style="bold")
            if self.flags:
                large(d, 375, 222, f"{self.flags} red flag warning{'s' * (self.flags != 1)}", 236, (24, 18), 0, .5)
        return f

    # -- maps -------------------------------------------------------------------

    def _map(self, west, east, south, north):
        key = tuple(round(v, 3) for v in (west, east, south, north))
        if key not in self.maps:
            m = Map((0, 0, W, FOOT), west, east, south, north, _states())
            f = bayer(np.full((H, W), .16)) & m.land
            with pen(f) as d:
                for ring in _states():
                    lon = [p[0] for p in ring]
                    if max(lon) > west and min(lon) < east:
                        d.line([m._at(*p) for p in ring], 1)
            f[FOOT:] = False
            if len(self.maps) > 60:
                self.maps.clear()
            self.maps[key] = f, m
        return self.maps[key]

    @staticmethod
    def _tall(f, close=0):
        """How high its flame is. close: from 0, the whole country, to 1, closed in."""
        return 12 + 4 * close + min(np.log10(max(f["acres"], 10)) - 1, 5) * (8 + 5 * close)

    def _fires(self, d, m, t, close=0, but=None):
        for k, f in enumerate(sorted(self.near if not close else self.fires, key=lambda f: f["lat"], reverse=True)):
            if f is not but and m.has(f["lon"], f["lat"]):
                x, y = m.at(f["lon"], f["lat"])
                flame(d, x, y, self._tall(f, close), t, k * 1.7)

    def _country(self, t):
        f, m = self._map(*COUNTRY)
        f = f.copy()
        states = {}
        for q in self.near:
            states[q["state"]] = states.get(q["state"], 0) + 1
        with pen(f) as d:
            self._fires(d, m, t)
            d.line((0, FOOT, W, FOOT), 1, 3)
            acres = sum(q["acres"] for q in self.fires)
            large(d, W / 2, FOOT + 4, f"{self.many} fire{'s' * (self.many != 1)}", W - 20, (48, 36), align=.5, style="bold")
            large(d, W / 2, FOOT + 54, f"{acres:,} acres in {len(states)} state{'s' * (len(states) != 1)}", W - 20, (24,), align=.5)
        return f

    def _box(self, q):
        """What the map closes in to, around one fire."""
        tall = 7.
        wide = tall * W / FOOT / max(np.cos(np.radians(q["lat"])), .4)
        return q["lon"] - wide / 2, q["lon"] + wide / 2, q["lat"] - tall * .42, q["lat"] + tall * .58

    def _close(self, q, t):
        go = min(t / MOVE, 1)                               # a new map for every picture, or it stutters
        go = go * go * (3 - 2 * go)
        a, b = COUNTRY, self._box(q)
        if not (a[0] < q["lon"] < a[1] and a[2] < q["lat"] < a[3]):                              # Alaska's on another page of the atlas
            go = 1
        size = (b[1] - b[0]) / (a[1] - a[0])                # smaller at an even rate, not evenly smaller
        k = (1 - size ** go) / (1 - size)
        f, m = self._map(*(p + (r - p) * k for p, r in zip(a, b)))
        f = f.copy()
        x, y = m.at(q["lon"], q["lat"])
        with pen(f) as d:
            self._fires(d, m, t, go, q)
            flame(d, x, y, self._tall(q) + (self._tall(q, 1) * 1.25 - self._tall(q)) * go, t)
            d.rectangle((0, FOOT, W, H), 0); d.line((0, FOOT, W, FOOT), 1, 3)
            place = STATES.get(q["state"], q["state"]).replace("_", " ")
            big = font(48, "New York", "bold")
            name = q["name"]
            large(d, 12, FOOT + 2, name, W - 40 - font(24, "New York").getlength(place), (48, 36, 24), style="bold")
            words(d, W - 12, FOOT + 14, place, font(24, "New York"), 1, 1)
            says = [f"{q['acres']:,} acres"]
            says.append(f"{q['contained']}% contained" if q["contained"] is not None else f"Found {dt.date.fromtimestamp(q['found']):%B %-d}")
            if q["cause"]:
                says.append(f"Started by {q['cause']}")
            if q["homes"]:
                says.append(f"{q['homes']:,} homes lost")
            words(d, 12, FOOT + 54, ", ".join(says[:2]) if t % 9 < 6 or len(says) < 3 else ", ".join(says[2:]), font(24, "New York"))
        return f

    # -- this year --------------------------------------------------------------

    def _all_year(self, t):
        """How much has burned, in New Jerseys."""
        f, y = black(), self.year
        many = y["acres"] / JERSEY
        rings = [r for r in self._jersey()]
        p = np.array(max(rings, key=len))
        lean = np.cos(np.radians(40.1))
        x, v = (p[:, 0] - p[:, 0].min()) * lean, p[:, 1].max() - p[:, 1]
        n = int(np.ceil(many))
        k = min(212 / v.max(), (W - 30) / max(n, 1) / x.max() * .92)
        step = min(x.max() * k + 22, (W - 24) / max(n, 1))
        left = (W - step * n + 22) / 2
        with pen(f) as d:
            large(d, W / 2, 4, f"{y['acres'] / 1e6:.1f} million acres", W - 20, (60, 48), align=.5, style="bold")
            words(d, W / 2, 62, f"burned this year: {many:.1f} New Jerseys", font(24, "New York"), 1, .5)
        for q in range(n):
            pts = list(zip((left + q * step + x * k).tolist(), (104 + v * k).tolist()))
            here = shape(pts)
            top, foot = 104, 104 + v.max() * k
            part = min(many - q, 1) * min(max(t - .5 - q * .8, 0) / 1.2, 1)
            level = foot - (foot - top) * part
            gx = np.arange(W)
            edge = level + 5 * np.sin(gx / 5 + t * 7) * np.sin(gx / 11 - t * 3) - 2
            f |= here & (np.arange(H)[:, None] >= edge) & (part > 0)
            with pen(f) as d:
                d.line(pts + pts[:1], 1, 2)
        return f

    @staticmethod
    def _jersey():
        return [r for r in _states() if all(-75.7 < p[0] < -73.8 and 38.8 < p[1] < 41.5 for p in r)]

    # -- a click ----------------------------------------------------------------

    def more(self, n, age):
        what = self.what[n]
        if what == "sign":
            return self._who(age)
        if what == "year":
            return self._outline(self.biggest[int(age // 6) % len(self.biggest)], age % 6)
        q = self.fires[0] if what == "country" else what
        return self._outline(q, age)

    def _who(self, t):
        f = black()
        self._bear(f)
        part = self.year["by_people"]
        with pen(f) as d:
            words(d, 375, 14, "Only you can", font(36, "New York"), 1, .5); words(d, 375, 56, "prevent them", font(36, "New York"), 1, .5)
            if part:
                large(d, 375, 116, f"{round(part * 100 * min(t / 1.5, 1))}%", 250, (96, 72), align=.5, style="bold")
                words(d, 375, 222, "of this year\u2019s fires", font(24, "New York"), 1, .5); words(d, 375, 252, "were started", font(24, "New York"), 1, .5); words(d, 375, 282, "by people.", font(24, "New York"), 1, .5)
        return f

    def _outline(self, q, t):
        """The fire's real shape, or a square as big if nobody's walked round it yet, with Manhattan."""
        f = black()
        miles = 69.05
        if q.get("outline"):
            p = np.array(q["outline"])
            x, y = (p[:, 0] - p[:, 0].mean()) * miles * np.cos(np.radians(q["lat"])), -(p[:, 1] - p[:, 1].mean()) * miles
        else:
            a = np.arange(24) * np.pi / 12
            r = (q["acres"] / 640 / np.pi) ** .5
            x, y = r * np.cos(a), r * np.sin(a)
        wide, tall = np.ptp(x), np.ptp(y)
        k = min(330 / wide, 226 / tall, 196 / 13.4)
        cx, cy = 180, 176
        pts = np.column_stack([cx + (x - (x.max() + x.min()) / 2) * k, cy + (y - (y.max() + y.min()) / 2) * k])
        n = max(int(len(pts) * min(t / 1.6, 1)), 2)
        if t > 1.6:
            here = shape([tuple(v) for v in pts.tolist()])
            glow = .5 + .14 * np.sin(np.arange(H)[:, None] / 7 + t * 5) * np.sin(np.arange(W) / 9 - t * 3)
            f |= here & bayer(np.broadcast_to(glow, (H, W)).copy())
        with pen(f) as d:
            d.line([tuple(v) for v in pts[:n].tolist()] + ([tuple(pts[0])] if t > 1.6 else []), 1, 3)
            d.rectangle((0, 0, W, 56), 0)
            large(d, 12, 4, q["name"], W - 24, (48, 36), style="bold")
            d.polygon([(424 + a * k, 290 - b * k) for a, b in ISLAND], 1)
            words(d, 444, 294, "Manhattan", font(18, "New York"), 1, .5)
            big = q["acres"] / MANHATTAN
            d.rectangle((0, 294, 366, H), 0)
            large(d, 12, 298, f"{big:.0f} Manhattans" if big >= 9.5 else f"{big:.1f} Manhattans" if big >= .95 else f"{q['acres']:,} acres", 360, (36, 24))
        return f
