"""The biggest iceberg anyone's tracking: most of it under the water, then Manhattan for scale, then everywhere it's been. Then
the ten biggest, on one map.

A click walks around it, or says where it was last seen, or lines all ten up by size."""
import datetime as dt

import numpy as np

import art
import cryptids
import feeds
import icons
from paint import black, fill, large, pen, shape, words
from scenes.slides import Slides
from screen import H, W, font
from world import _rings

FPS, EACH, SEA = 12, 9, 126
TURN = 2.5                                                  # seconds for each of the ten
# Manhattan, roughly: miles east and north of the Battery
ISLAND = ((0, 0), (.6, .5), (1.6, 1.0), (2.0, 1.9), (2.0, 3.0), (2.7, 4.6), (3.5, 6.0), (4.3, 7.2), (4.3, 8.4), (4.5, 9.6), (5.0, 11.4), (4.9, 12.8), (4.4, 13.0),
          (4.0, 11.6), (3.2, 9.6), (2.2, 7.4), (1.2, 5.3), (.4, 3.6), (-.1, 1.8), (-.3, .6))
WALK = 3                                                    # miles an hour


class Iceberg(Slides):
    name, fps = "iceberg", FPS
    uses = needs = "iceberg",
    nothing = "no icebergs are worth mentioning."
    box, enter, title = None, "wipe", "Iceberg"
    loading = "Breaking the ice\u2026", art.bigger(icons.ICEBERG)

    def __init__(self, sample=False, when=None):
        d = feeds.facts("iceberg", sample)[0]
        self.berg, self.all = d["iceberg"], d.get("icebergs") or []
        self.visitor = cryptids.Somebody(4, ("yeti",))
        self.stills = self._side(), self._above(), self._chart()
        slides = [(self._floating, EACH), (lambda t: self.stills[1], EACH), (self._drifting, EACH)]
        if len(self.all) > 2:
            self.map, self.places = self._south()
            slides.append((self._ten, TURN * len(self.all)))
        self.lay_out(slides)

    # -- from the side ----------------------------------------------------------

    def _side(self):
        f = black()
        gy, gx = np.mgrid[0:H, 0:W]
        big = lambda x, y: (12 + (x - 18) * 1.32, SEA + (y - 118) * (1.32 if y < 118 else 1.02))
        above = shape([big(*p) for p in ((40, 118), (52, 92), (74, 84), (88, 52), (104, 34), (120, 58), (132, 50), (150, 74), (172, 80), (190, 104), (204, 118))])
        f[above] = True
        with pen(f) as d:
            for line in (((104, 36), (98, 70), (106, 92), (100, 118)), ((132, 51), (138, 80), (132, 118)), ((74, 85), (80, 104), (74, 118)), ((172, 81), (166, 100), (172, 118))):
                d.line([big(*p) for p in line], 0, 2)
        x0 = big(104, 0)[0]
        f[above & (gx > x0 + (gy - 40) * .2) & (gx < big(132, 0)[0]) & ((gx + gy) % 4 == 0)] = False
        f[above & (gx > big(150, 0)[0]) & ((gx + gy) % 3 == 0)] = False
        below = shape([big(*p) for p in ((26, 121), (218, 121), (226, 160), (204, 214), (180, 236), (168, 286), (140, 304), (118, 326), (96, 300), (72, 288), (60, 240), (34, 208), (18, 158))])
        fill(f, below, .34, 1)
        with pen(f) as d:
            words(d, 300, 10, "Iceberg", font(36, "New York")); large(d, 300, 46, self.berg["name"], 206, (72, 60, 48), style="bold")
            for k, line in enumerate(("90% of it", "is under", "here")):
                words(d, 304, 178 + k * 42, line, font(36, "New York"))
        return f

    def _floating(self, t):
        f = self.stills[0].copy()
        who = self.visitor.now(t)
        if who:                                             # nobody's looking, he thinks
            art.stamp(f, cryptids.look(who) if t % 7 > 5 else cryptids.dance(who, t), 178, 20)
        gx = np.arange(W)
        wave = np.rint(SEA + 3 * np.sin(gx / 18 + t * 1.6) + 2 * np.sin(gx / 8 - t)).astype(int)
        for n in range(3):
            for thick in range(3 if n == 0 else 2):
                f[wave + n * 9 + thick, gx] |= (gx + n * 9 + int(t * 6)) % (20 + n * 16) < 20 - n * 5
        fish = art.cairo('"', 2, night=True)
        x = W + 20 - int(t * 45) % (W + 80)
        if x > 278:
            art.stamp(f, fish, x, 144 + int(5 * np.sin(t * 2)))
        return f

    # -- from above -------------------------------------------------------------

    def _outline(self, wide=1.):
        """Its outline, as large as fits: points, and how many dots to a mile. Its shape's made up, but not how big it is."""
        rng = np.random.default_rng(int(self.berg["square_miles"]))
        a, r = np.arange(18) * np.pi / 9, rng.uniform(.9, 1.06, 18)
        x, y = np.cos(a) * r * 226 * wide, np.sin(a) * r * 118 * wide
        area = abs(np.dot(x, np.roll(y, 1)) - np.dot(y, np.roll(x, 1))) / 2
        return W / 2 + x, 208 + y, (area / self.berg["square_miles"]) ** .5

    def _above(self):
        f, (x, y, s) = black(), self._outline()
        f[shape(list(zip(x.tolist(), y.tolist())))] = True
        with pen(f) as d:
            d.polygon([(W / 2 - 2.5 * s + a * s, 208 + 6.5 * s - b * s) for a, b in ISLAND], 0)
            n = self.berg["manhattans"]
            large(d, W / 2, 4, f"{n:.0f} Manhattans" if n >= 1.5 else "One Manhattan", W - 20, (72, 60, 48), align=.5, style="bold")
        return f

    # -- where it's been --------------------------------------------------------

    def _chart(self):
        """A map with the pole in the middle, as sailors' maps of the south are."""
        b = self.berg
        lats, lons = np.array([p[1] for p in b["path"]]), np.array([p[2] for p in b["path"]])
        south = b["lat"] < 0
        flat = lambda lon, lat: (((90 - abs(np.asarray(lat, float))) * np.sin(np.radians(lon))), (90 - abs(np.asarray(lat, float))) * np.cos(np.radians(lon)) * (-1 if south else 1))
        px, py = flat(lons, lats)
        reach = max(np.hypot(px, py).max() * 1.12, 26)
        k = (H - 58) / 2 / reach
        cx, cy = W / 2, (H - 58) / 2
        f = self._land(cx, cy, k, south, flat)
        f[H - 58:] = False
        since = dt.datetime.fromtimestamp(b["tracked_since"])
        with pen(f) as d:
            d.line((0, H - 58, W, H - 58), 1, 3)
            large(d, W / 2, H - 50, f"Drifting since {since:%Y}", W - 20, (48, 36), align=.5)
        self.pts = list(zip((cx + px * k).tolist(), (cy + py * k).tolist()))
        return f

    @staticmethod
    def _land(cx, cy, k, south, flat):
        f = black()
        for ring in _rings():
            r = np.array(ring)
            if (r[:, 1].min() if south else -r[:, 1].max()) > -38:
                continue
            r = r[(r[:, 1] < 0) == south]
            if len(r) < 3:
                continue
            r = r[(r[:, 1] > -89.5)]
            a, c = flat(r[:, 0], r[:, 1])
            fill(f, shape(list(zip((cx + a * k).tolist(), (cy + c * k).tolist()))), .4, 1)
        return f

    def _drifting(self, t):
        f = self.stills[2].copy()
        pts = self.pts[:max(int(len(self.pts) * min(t / 5, 1)), 2)]
        x, y = pts[-1]
        with pen(f) as d:
            d.line(pts, 0, 10); d.line(pts, 1, 5)
            r = 12 + t * 12 % 14
            d.ellipse((x - r - 3, y - r - 3, x + r + 3, y + r + 3), None, 0, 9); d.ellipse((x - r, y - r, x + r, y + r), None, 1, 3)
            d.ellipse((x - 9, y - 9, x + 9, y + 9), 1, 0, 2)
        return f

    # -- the ten biggest --------------------------------------------------------

    def _south(self):
        """The map all of them are on, and where. They're all from Antarctica, which is where the big ones come from."""
        flat = lambda lon, lat: ((90 + np.asarray(lat, float)) * np.sin(np.radians(lon)), -(90 + np.asarray(lat, float)) * np.cos(np.radians(lon)))
        px, py = flat(np.array([b["lon"] for b in self.all]), np.array([b["lat"] for b in self.all]))
        k = (H / 2 - 16) / max(np.hypot(px, py).max(), 32)
        return self._land(H / 2, H / 2, k, True, flat), list(zip((H / 2 + px * k).tolist(), (H / 2 + py * k).tolist()))

    def _ten(self, t):
        f, now = self.map.copy(), int(t // TURN) % len(self.all)
        f[:, H + 6:] = False
        b, small = self.all[now], font(24, "New York")
        most = self.all[0]["square_miles"]
        with pen(f) as d:
            for k in [k for k in reversed(range(len(self.all))) if k != now] + [now]:
                x, y = self.places[k]
                r = 5 + 9 * (self.all[k]["square_miles"] / most) ** .5
                if k == now:
                    out = r + 6 + t * 14 % 16
                    d.ellipse((x - out - 3, y - out - 3, x + out + 3, y + out + 3), None, 0, 9); d.ellipse((x - out, y - out, x + out, y + out), None, 1, 3)
                chip = [(x + a * r, y + c * r) for a, c in ((-1, -.2), (-.5, -.9), (.3, -1), (1, -.4), (.8, .6), (.1, 1), (-.8, .7))]
                d.polygon([(x + (a - x) * (1 + 4 / r), y + (c - y) * (1 + 4 / r)) for a, c in chip], 0); d.polygon(chip, 1)
            left, wide = H + 14, W - H - 20
            words(d, left, 8, "The ten" if len(self.all) == 10 else "The", small); words(d, left, 36, "biggest", small)
            large(d, left, 88, f"{now + 1}.", wide, (60,), style="bold"); large(d, left, 150, b["name"], wide, (48, 36), style="bold")
            n = b["manhattans"]
            large(d, left, 226, f"{n:.0f}" if n >= 9.5 else f"{n:.1f}", wide, (48,)); words(d, left, 280, "Manhattans" if n != 1 else "Manhattan", small)
        return f

    def _lined_up(self, t):
        """All of them at one scale, with Manhattan."""
        f, here = black(), self.all[:10]
        with pen(f) as d:
            words(d, W / 2, 4, "The ten biggest" if len(here) == 10 else "The biggest", font(36, "New York"), 1, .5)
        big = 104
        s = big / 2 / (here[0]["square_miles"] / 3.1 / .55) ** .5                        # dots to a mile, for ellipses .55 as tall as they're wide
        rows, x, y, tall = [], 0, 0, 0
        for k, b in enumerate(here):
            a = (b["square_miles"] / 3.1 / .55) ** .5 * s * 1.5
            rows.append((a, a * .55, b))
        spots = [(86, 118), (250, 118), (404, 118)] + [(44 + j * 70.5, 238) for j in range(7)]
        rng = np.random.default_rng(5)
        with pen(f) as d:
            for k, ((a, c, b), (x, y)) in enumerate(zip(rows, spots)):
                if t < k * .3:
                    break
                turn = np.arange(16) * np.pi / 8
                r = rng.uniform(.88, 1.1, 16)
                d.polygon(list(zip((x + a * np.cos(turn) * r).tolist(), (y + c * np.sin(turn) * r).tolist())), 1)
                words(d, x, y + (46 if k < 3 else 26), b["name"], font(24 if k < 3 else 18, "New York", "bold"), 1, .5)
            if t > 3.4:
                m = s * 1.5
                d.polygon([(150 + a * m, H - 3 - c * m) for a, c in ISLAND], 1)
                words(d, 176, 306, "Manhattan", font(24, "New York"))
        return f

    # -- a click ----------------------------------------------------------------

    def more(self, n, age):
        return self._walk(age) if n < 2 else self._seen(age) if n == 2 else self._lined_up(age)

    def _walk(self, t):
        """Around the edge on foot, or on hooves."""
        f, (x, y, _) = black(), self._outline(.8)
        f[shape(list(zip(x.tolist(), (y + 14).tolist())))] = True
        hours = 2 * (np.pi * self.berg["square_miles"]) ** .5 / WALK * 1.1
        a = -t * .5
        cow = art.cairo("z", 2)
        cow = cow if np.sin(a) > 0 else tuple(p[:, ::-1] for p in cow)
        art.stamp(f, cow, int(W / 2 + 196 * np.cos(a)) - cow[0].shape[1] // 2, int(222 + 98 * np.sin(a)) - cow[0].shape[0] // 2 - 6)
        with pen(f) as d:
            words(d, W / 2, 4, "To walk around it:", font(36, "New York"), 1, .5)
            words(d, W / 2, 190, f"{hours:.0f} hours" if hours < 72 else f"{hours / 24:.0f} days", font(60, "New York", "bold"), 0, .5)
        return f

    def _seen(self, t):
        f, b = self._drifting(9), self.berg
        f[H - 57:] = False
        with pen(f) as d:
            large(d, W / 2, H - 50, f"Last seen {dt.datetime.fromtimestamp(b['seen']):%B %-d}", W - 20, (48, 36), align=.5)
        return f
