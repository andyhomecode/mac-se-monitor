"""The biggest iceberg anyone's tracking, with most of it under the water, Manhattan for scale, and everywhere it's been."""
import datetime as dt

import numpy as np

import art
import feeds
import icons
import macui
from paint import black, fill, pattern, pen, shape, words
from screen import H, W, font
from world import _rings

FPS, SECONDS, SEA = 12, 20, 118
# Manhattan, roughly: miles east and north of the Battery
ISLAND = ((0, 0), (.6, .5), (1.6, 1.0), (2.0, 1.9), (2.0, 3.0), (2.7, 4.6), (3.5, 6.0), (4.3, 7.2), (4.3, 8.4), (4.5, 9.6), (5.0, 11.4), (4.9, 12.8), (4.4, 13.0),
          (4.0, 11.6), (3.2, 9.6), (2.2, 7.4), (1.2, 5.3), (.4, 3.6), (-.1, 1.8), (-.3, .6))


class Iceberg:
    name, fps, seconds, frames = "iceberg", FPS, SECONDS, FPS * SECONDS
    uses = needs = "iceberg",
    nothing = "no icebergs are worth mentioning."
    box, enter, title = None, "wipe", "Iceberg"
    loading = "Breaking the ice\u2026", art.bigger(icons.ICEBERG)

    def __init__(self, sample=False, when=None):
        b = feeds.facts("iceberg", sample)[0]["iceberg"]
        self.path = b["path"]
        seen, since = (dt.datetime.fromtimestamp(b[k]) for k in ("seen", "tracked_since"))
        self.help = f"Iceberg {b['name']}", f"It was here on {seen:%B %-d}. The line joins {len(b['path'])} real sightings by satellite since {since:%Y}."
        f = black()
        gy, gx = np.mgrid[0:H, 0:W]
        above = shape([(40, SEA), (52, 92), (74, 84), (88, 52), (104, 40), (120, 58), (132, 50), (150, 74), (172, 80), (190, 104), (204, SEA)])
        f[above] = True
        with pen(f) as d:
            for line in (((104, 41), (98, 70), (106, 92), (100, SEA)), ((132, 51), (138, 80), (132, SEA)), ((74, 85), (80, 104), (74, SEA)), ((172, 81), (166, 100), (172, SEA))):
                d.line(line, 0)
        f[above & (gx > 104 + (gy - 40) * .2) & (gx < 132) & ((gx + gy) % 4 == 0)] = False
        f[above & (gx > 150) & ((gx + gy) % 3 == 0)] = False
        below = shape([(26, SEA + 3), (218, SEA + 3), (226, 160), (204, 214), (180, 236), (168, 286), (140, 304), (118, 330), (96, 300), (72, 288), (60, 240), (34, 208), (18, 158)])
        fill(f, below, .34, 1)
        for x0, x1, y0, y1 in ((40, 200, 150, 152), (56, 190, 200, 202), (76, 164, 254, 256)):
            f[y0:y1, x0:x1] = pattern(.7)[y0:y1, x0:x1]
        self.below = below
        big, small = font(24, "New York", "bold"), font(9, "Geneva")
        with pen(f) as d:
            words(d, 252, 8, f"Iceberg {b['name']}", big)
            words(d, 254, 40, f"{b['square_miles']:,} square miles", font(12)); words(d, 254, 58, f"{b['manhattans']:.0f} Manhattans", font(12))
            words(d, 254, 78, f"Last seen {dt.datetime.fromtimestamp(b['seen']):%B %-d}", small); words(d, 254, 90, f"Followed since {dt.datetime.fromtimestamp(b['tracked_since']):%B %Y}", small)
        # Manhattan and the iceberg, as seen from above, at one scale
        side = b["square_miles"] ** .5
        s = min(66 / side, 5)
        bx, by = 458, 72
        rng = np.random.default_rng(int(b["square_miles"]))
        blob = shape([(bx + np.cos(a) * side * s * .6 * r, by + np.sin(a) * side * s * .5 * r) for a, r in zip(np.arange(14) * np.pi / 7, rng.uniform(.88, 1.1, 14))])
        f[blob] = True
        with pen(f) as d:
            d.polygon([(bx - 6 * s + x * s, by + 7 * s - y * s) for x, y in ISLAND], 0)
            words(d, bx, by + side * s * .56 + 4, "Manhattan, for scale", small, 1, .5)
        # Where it's been: a map with the pole at the top or the middle, as sailors' maps of the south are
        self._chart(f, b, small)
        self.still = f

    def _chart(self, f, b, small):
        x0, y0, w, h = 252, 128, 248, 202
        lats, lons = np.array([p[1] for p in b["path"]]), np.array([p[2] for p in b["path"]])
        south = b["lat"] < 0
        flat = lambda lon, lat: (((90 - abs(np.asarray(lat, float))) * np.sin(np.radians(lon))), (90 - abs(np.asarray(lat, float))) * np.cos(np.radians(lon)) * (-1 if south else 1))
        px, py = flat(lons, lats)
        reach = max(np.hypot(px, py).max() * 1.12, 26)
        k = h / 2 / reach
        cx, cy = x0 + w / 2, y0 + h / 2
        inside = np.zeros((H, W), bool)
        inside[y0:y0 + h, x0:x0 + w] = True
        for ring in _rings():
            r = np.array(ring)
            if (r[:, 1].min() if south else -r[:, 1].max()) > -38:
                continue
            r = r[(r[:, 1] < 0) == south]
            if len(r) < 3:
                continue
            r = r[(r[:, 1] > -89.5)]
            a, c = flat(r[:, 0], r[:, 1])
            land = shape(list(zip((cx + a * k).tolist(), (cy + c * k).tolist()))) & inside
            fill(f, land, .5, 1)
        with pen(f) as d:
            d.rectangle((x0 - 1, y0 - 1, x0 + w, y0 + h), None, 1)
            words(d, x0 + 6, y0 + 4, "Antarctica" if south else "The Arctic", font(12))
        self.pts = list(zip((cx + px * k).tolist(), (cy + py * k).tolist()))

    def frame(self, i):
        t = i / FPS
        f = self.still.copy()
        gx = np.arange(248)
        wave = np.rint(SEA + 2 * np.sin(gx / 11 + t * 1.6) + 1.3 * np.sin(gx / 5 - t)).astype(int)
        for n in range(3):
            f[wave + n * 6, gx] = (gx + n * 3) % (3 + n * 4) < 2 + (n == 0)
        with pen(f) as d:
            go = min(t / 6, 1)
            pts = self.pts[:max(int(len(self.pts) * go), 2)]
            d.line(pts, 0, 3); d.line(pts, 1, 1)
            x, y = pts[-1]
            r = 5 + i % 8
            d.ellipse((x - r, y - r, x + r, y + r), None, 1); d.ellipse((x - 3, y - 3, x + 3, y + 3), 1, 0)
        fish = art.cairo('"', 1, night=True)
        art.stamp(f, fish, 234 - int(t * 12) % 280, 232 + int(4 * np.sin(t * 2)))
        f[:, 234:240] &= self.still[:, 234:240]
        macui.explain(f, self.pts[-1], *self.help, i - 7 * FPS, (300, 320), 78)
        return f
