"""The last few hours of rain and snow, full screen: around New York, then the whole country, then Japan."""
import datetime as dt
import itertools
from concurrent.futures import ThreadPoolExecutor
from zoneinfo import ZoneInfo

import numpy as np
from PIL import ImageFilter

from screen import W, H, canvas, bits, atkinson
import feeds
import macui
import transitions

ZOOM = 7 + transitions.TRAIL                                # frames to zoom out
WIPE = 12                                                   # and to wipe


class Region:
    """A map, and its radar pictures. lat and lon are the middle; span is its height in degrees."""

    def __init__(self, name, lat, lon, span, home, zone=None):
        self.name, self.home, self.zone = name, home, zone
        half = span * W / H / np.cos(np.radians(lat)) / 2   # keep the map's shape true
        self.south, self.north = round(lat - span / 2, 3), round(lat + span / 2, 3)
        self.west, self.east = round(lon - half, 3), round(lon + half, 3)
        self.shots, self.cache = [], {}

    @property
    def bbox(self):
        return self.west, self.south, self.east, self.north

    def xy(self, lon, lat):
        return (lon - self.west) / (self.east - self.west) * W, (self.north - lat) / (self.north - self.south) * H

    def outline(self, rings):
        im, d = canvas()
        for ring in rings:
            d.line([self.xy(*p) for p in ring], 1)
        self.lines = bits(im)
        self.halo = bits(im.convert("L").filter(ImageFilter.MaxFilter(3)))

    def picture(self, k, i):
        """Radar picture k, with home blinking by the scene's frame i."""
        if k not in self.cache:
            t, dbz = self.shots[k]
            # Atkinson drops faint grays, so start a little above nothing.
            rain = atkinson(np.where(dbz >= 10, np.clip((dbz - 10) / 40, 0, 1) * .75 + .18, 0))
            f = rain & ~self.halo | self.lines              # map lines stay readable over heavy rain
            macui.caption(f, f"{self.name}, {t.astimezone(self.zone):%a %-I:%M %p}", W - 12, H - 20, right=True)
            self.cache[k] = f
        f = self.cache[k].copy()
        x, y = map(int, self.xy(*self.home))
        f[y - 4:y + 5, x - 4:x + 5] = False
        if i // 6 % 2 == 0:
            f[y - 3:y + 4, x] = f[y, x - 3:x + 4] = True
        else:
            f[y - 1:y + 2, x - 1:x + 2] = True
        return f


class Radar:
    name, fps = "radar", 12
    box, enter = None, "iris"
    title, dialog = "Weather Radar", True
    REPEAT = 2    # screen frames per radar frame
    HOLD = 14     # extra frames on the newest one
    TIMES = 2     # how often each region plays

    def __init__(self, sample=False, when=None):
        here = -73.99, 40.72
        near = Region("New York", 40.7, -74.0, 4.6, here)
        country = Region("United States", 37.6, -95.7, 32.1, here)
        japan = Region("Japan", 38.0, 137.6, 16.6, (139.69, 35.69), ZoneInfo("Asia/Tokyo"))
        for r in (near, country):
            r.outline(feeds.state_rings())
        japan.outline(feeds.japan_rings())
        with ThreadPoolExecutor(3) as pool:
            jobs = [(near, pool.submit(feeds.radar, near.bbox, (W, H), when)),
                    (country, pool.submit(feeds.radar, country.bbox, (W, H), when))]
            if not when:                                    # Japan's only goes back three hours
                jobs.append((japan, pool.submit(feeds.japan_radar, japan.bbox, (W, H))))
            for r, job in jobs:
                r.shots = job.result()
        near.shots = near.shots or [(dt.datetime.now(dt.timezone.utc), np.full((H, W), -99.0))]
        self.regions = [r for r, _ in jobs if r.shots]
        area = lambda level: np.mean([(d >= level).mean() for _, d in near.shots[-3:]])
        near.name = "New York: " + ("pouring" if area(40) > .02 else "raining" if area(25) > .05 else "showers" if area(15) > .01 else "dry")

        # Each region: its loop a few times, then the change to the next one.
        self.legs, at = [], 0
        for k, r in enumerate(self.regions):
            new = self.regions[(k + 1) % len(self.regions)]
            play = (len(r.shots) * self.REPEAT + self.HOLD) * self.TIMES
            change = 0 if new is r else ZOOM if (r, new) == (near, country) else WIPE
            self.legs.append((at, play, change, r, new))
            at += play + change
        self.frames = at
        x, y = country.xy(near.west, near.north)
        x1, y1 = country.xy(near.east, near.south)
        self.spot = x, y, x1 - x, y1 - y                    # where the first map is on the second

    def frame(self, i):
        at, play, change, r, new = next(leg for leg in reversed(self.legs) if i >= leg[0])
        k = i - at
        if k < play:
            return r.picture(min(k % (play // self.TIMES) // self.REPEAT, len(r.shots) - 1), i)
        k -= play
        after = new.picture(0, i)
        if change == ZOOM:
            return next(itertools.islice(transitions.zoom(after, (0, 0, W, H), self.spot, ZOOM - transitions.TRAIL), k, None))
        return transitions.effect("wipe", r.picture(len(r.shots) - 1, i), after, (k + 1) / WIPE)
