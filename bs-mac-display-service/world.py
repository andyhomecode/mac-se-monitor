"""Maps of the world, or any piece of it. The coastlines are Natural Earth's."""
import functools
import json
import os

import numpy as np
from PIL import Image, ImageDraw

from screen import DATA, H, W, bayer


CLOSE = 1.8                                                 # dots to a degree. On a map smaller than that, lakes are only specks


@functools.lru_cache(None)
def _rings(name="world"):
    with open(os.path.join(DATA, name + ".json")) as f:
        return json.load(f)


class Map:
    """Longitude straight across, latitude straight up. west to east can run past 180, so the Pacific can be in the middle."""

    def __init__(self, box, west=-180, east=180, south=-60, north=80, rings=None):
        self.box, self.west, self.east, self.south, self.north = box, west, east, south, north
        self.x, self.y, self.w, self.h = box
        self.inside = np.zeros((H, W), bool)
        self.inside[self.y:self.y + self.h, self.x:self.x + self.w] = True
        im = Image.new("1", (W, H), 0)
        d = ImageDraw.Draw(im)
        lakes = _rings("lakes") if not rings and self.w / (east - west) >= CLOSE else ()
        for land, some in ((1, rings or _rings()), (0, lakes)):
            for ring in some:
                for turn in (-360, 0, 360):
                    pts = [self._at(lon + turn, lat) for lon, lat in ring]
                    xs = [p[0] for p in pts]
                    if max(xs) >= self.x and min(xs) <= self.x + self.w:
                        d.polygon(pts, land, land)
        self.land = np.asarray(im) & self.inside
        p = np.pad(self.land, 1)
        self.coast = self.land & ~(p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:])

    def _at(self, lon, lat):
        return (self.x + (lon - self.west) / (self.east - self.west) * self.w,
                self.y + (self.north - lat) / (self.north - self.south) * self.h)

    def at(self, lon, lat):
        """Where on the screen a place is."""
        return self._at((lon - self.west) % 360 + self.west, lat)

    def has(self, lon, lat):
        x, y = self.at(lon, lat)
        return self.x <= x < self.x + self.w and self.y <= y < self.y + self.h

    def track(self, points):
        """A path of (lon, lat) as runs of screen points, broken where it leaves one side and comes back on the other."""
        runs, last = [[]], None
        for lon, lat in points:
            x, y = self.at(lon, lat)
            if last is not None and abs(x - last) > self.w / 2:
                runs.append([])
            runs[-1].append((x, y))
            last = x
        return [r for r in runs if len(r) > 1]

    def places(self):
        """(lon, lat) of every pixel, as two arrays."""
        gy, gx = np.mgrid[0:H, 0:W]
        return (self.west + (gx + .5 - self.x) / self.w * (self.east - self.west),
                self.north - (gy + .5 - self.y) / self.h * (self.north - self.south))


@functools.lru_cache(1)
def _land():
    """All of the Earth's land, half a degree to a dot, from the top left at 180 west, 90 north."""
    im = Image.new("1", (720, 360), 0)
    d = ImageDraw.Draw(im)
    for ring in _rings():
        d.polygon([((lon + 180) * 2, (90 - lat) * 2) for lon, lat in ring], 1, 1)
    return np.asarray(im)


def globe(lon, lat, r, shade=.65):
    """A small Earth with that place in the middle, from far away: (ink, mask), 2 * r + 1 square. The sea's black, the land's a gray."""
    y, x = np.mgrid[r:-r - 1:-1, -r:r + 1] / r
    out = x * x + y * y
    mask, z = out <= 1, np.sqrt(np.clip(1 - out, 0, 1))
    a = np.radians(lat)
    lats = np.degrees(np.arcsin(np.clip(y * np.cos(a) + z * np.sin(a), -1, 1)))
    lons = lon + np.degrees(np.arctan2(x, z * np.cos(a) - y * np.sin(a)))
    land = mask & _land()[np.clip(((90 - lats) * 2).astype(int), 0, 359), ((lons + 180) * 2).astype(int) % 720]
    p = np.pad(land, 1)
    coast = land & ~(p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:])
    return land & bayer(np.full(land.shape, shade)) | coast | mask & (out > (1 - 2.2 / r) ** 2), mask


@functools.lru_cache(None)
def _states():
    with open(os.path.join(DATA, "states.json")) as f:
        shapes = [s["geometry"] for s in json.load(f)["features"]]
    return [ring for g in shapes for part in (g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]) for ring in part]


def great_circle(a, b, n=60):
    """The shortest way between two (lon, lat), as n + 1 points. The longitudes run on past 180 instead of jumping."""
    p, q = (np.array([np.cos(np.radians(la)) * np.cos(np.radians(lo)), np.cos(np.radians(la)) * np.sin(np.radians(lo)), np.sin(np.radians(la))]) for lo, la in (a, b))
    angle = np.arccos(np.clip(p @ q, -1, 1))
    k = np.linspace(0, 1, n + 1)[:, None]
    way = (np.sin((1 - k) * angle) * p + np.sin(k * angle) * q) / np.sin(angle) if angle > 1e-6 else np.repeat(p[None], n + 1, 0)
    lon = np.degrees(np.unwrap(np.arctan2(way[:, 1], way[:, 0])))
    return np.column_stack([lon, np.degrees(np.arcsin(np.clip(way[:, 2], -1, 1)))])


def around(box, points, least=5):
    """A map in a box with all of those (lon, lat) in it, and some room. least: degrees north to south, at least."""
    points = np.asarray(points, float)
    (west, south), (east, north) = points.min(0), points.max(0)
    mid = (south + north) / 2
    lean = max(np.cos(np.radians(mid)), .3)
    tall = max((north - south) * 1.3, (east - west) * 1.25 * lean * box[3] / box[2], least)
    wide = tall / lean * box[2] / box[3]
    middle = (west + east) / 2
    m = Map(box, middle - wide / 2, middle + wide / 2, mid - tall / 2, mid + tall / 2)
    if tall < 40:                                           # close enough for the states to help
        im = Image.new("1", (W, H), 0)
        d = ImageDraw.Draw(im)
        for ring in _states():
            d.line([m._at(lon + turn, lat) for turn in (0,) for lon, lat in ring], 1)
        m.states = np.asarray(im) & m.inside
    else:
        m.states = np.zeros((H, W), bool)
    return m


def sun_overhead(t):
    """(lon, lat) where the sun is straight up at Unix time t, within a degree."""
    n = t / 86400 + 2440587.5 - 2451545
    g, L = np.radians((357.529 + .98560028 * n) % 360), 280.459 + .98564736 * n
    lam = np.radians(L + 1.915 * np.sin(g) + .02 * np.sin(2 * g))
    e = np.radians(23.439)
    ra, dec = np.degrees(np.arctan2(np.cos(e) * np.sin(lam), np.cos(lam))), np.degrees(np.arcsin(np.sin(e) * np.sin(lam)))
    return (ra - 280.46062 - 360.98564737 * n + 180) % 360 - 180, dec


def daylight(m, t):
    """How high the sun is at every pixel of a map, as the sine of its height. Night is below 0."""
    lon, lat = np.radians(m.places())
    slon, slat = np.radians(sun_overhead(t))
    return np.sin(lat) * np.sin(slat) + np.cos(lat) * np.cos(slat) * np.cos(lon - slon)
