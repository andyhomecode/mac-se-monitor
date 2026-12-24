"""Maps of the world, or any piece of it. The coastlines are Natural Earth's."""
import functools
import json
import os

import numpy as np
from PIL import Image, ImageDraw

from screen import DATA, H, W


@functools.lru_cache(None)
def _rings():
    with open(os.path.join(DATA, "world.json")) as f:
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
        for ring in rings or _rings():
            for turn in (-360, 0, 360):
                pts = [self._at(lon + turn, lat) for lon, lat in ring]
                xs = [p[0] for p in pts]
                if max(xs) >= self.x and min(xs) <= self.x + self.w:
                    d.polygon(pts, 1, 1)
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
