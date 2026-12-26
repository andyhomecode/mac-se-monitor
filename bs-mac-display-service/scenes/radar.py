"""The last few hours of rain and snow, full screen: around New York, then the whole country, then Japan."""
import datetime as dt
import itertools
from concurrent.futures import ThreadPoolExecutor
from zoneinfo import ZoneInfo

import numpy as np
from PIL import ImageFilter

from places import home
from screen import W, H, canvas, bits, atkinson, font
import feeds
import transitions

ZOOM = 7 + transitions.TRAIL                                # frames to zoom out
WIPE = 12                                                   # and to wipe
CLEAR = dict(bbox=(-78.542, 38.4, -69.458, 43.0),           # for the preview, with nobody to ask
             shots=[(dt.datetime.now(dt.timezone.utc), np.full((H, W), -99.0))])


class Region:
    """A map, and its radar pictures. home is the (lon, lat) that blinks."""

    def __init__(self, name, found, rings, home, zone=None):
        self.name, self.home, self.zone, self.shots, self.cache = name, home, zone, found["shots"], {}
        self.west, self.south, self.east, self.north = found["bbox"]
        self.near = ""
        self.outline(rings)

    def xy(self, lon, lat):
        return (lon - self.west) / (self.east - self.west) * W, (self.north - lat) / (self.north - self.south) * H

    def outline(self, rings):
        im, d = canvas()
        for ring in rings:
            d.line([self.xy(*p) for p in ring], 1, 2)
        self.lines = bits(im)
        self.halo = bits(im.convert("L").filter(ImageFilter.MaxFilter(3)))

    def _caption(self, f, time):
        """Where, what it's doing there, and when. At the right, over the ocean, except that the whole country leaves more room at the left."""
        from paint import pen, words
        big, small = font(36, "New York", "bold"), font(24, "New York")
        left = self.name == "United States"
        big = small if left else big
        wide = max(big.getlength(self.name), small.getlength(time))
        x, y = 8 if left else W - 8, H - 6 - small.line - big.line
        with pen(f) as d:
            d.rectangle((0, y, wide + 14, H) if left else (W - wide - 14, y, W, H), 0)
            words(d, x, y, self.name, big, 1, 1 - left); words(d, x, y + big.line, time, small, 1, 1 - left)

    def picture(self, k, i):
        """Radar picture k, with home blinking by the scene's frame i."""
        if k not in self.cache:
            t, dbz = self.shots[k]
            # Atkinson drops faint grays, so start a little above nothing.
            rain = atkinson(np.where(dbz >= 10, np.clip((dbz - 10) / 40, 0, 1) * .75 + .18, 0))
            f = rain & ~self.halo | self.lines              # map lines stay readable over heavy rain
            self._caption(f, self.near + f"{t.astimezone(self.zone):%-I:%M %p}")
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
    short_for, long_for = 12, 58
    uses, needs = ("radar_newyork", "radar_us", "radar_japan"), ("radar_newyork",)
    box, enter = None, "iris"
    title, dialog = "Weather Radar", True
    REPEAT = 2    # screen frames per radar frame
    HOLD = 14     # extra frames on the newest one
    TIMES = 2     # how often each region plays

    def __init__(self, sample=False, when=None):
        here = home()[::-1]
        names = ("newyork", "us") if when else ("newyork", "us", "japan")       # Japan's only goes back three hours
        with ThreadPoolExecutor(3) as pool:
            found = dict(zip(names, pool.map(lambda name: feeds.radar(name, when), names)))
        if not (found["newyork"] or sample):
            raise feeds.Nothing("radar_newyork")
        near = Region("New York", found["newyork"] or CLEAR, feeds.state_rings(), here)
        country = found["us"] and Region("United States", found["us"], feeds.state_rings(), here)
        japan = found.get("japan") and Region("Japan", found["japan"], feeds.japan_rings(), (139.69, 35.69), ZoneInfo("Asia/Tokyo"))
        self.regions = [r for r in (near, country, japan) if r]
        area = lambda level: np.mean([(d >= level).mean() for _, d in near.shots[-3:]])
        near.near, near.name = "New York, ", "Pouring" if area(40) > .02 else "Raining" if area(25) > .05 else "Showers" if area(15) > .01 else "Dry"

        # Each region: its loop a few times, then the change to the next one.
        self.legs, at = [], 0
        for k, r in enumerate(self.regions):
            new = self.regions[(k + 1) % len(self.regions)]
            play = (len(r.shots) * self.REPEAT + self.HOLD) * self.TIMES
            change = 0 if new is r else ZOOM if (r, new) == (near, country) else WIPE
            self.legs.append((at, play, change, r, new))
            at += play + change
        self.frames = at
        if country:                                         # where the first map is on the second
            x, y = country.xy(near.west, near.north)
            x1, y1 = country.xy(near.east, near.south)
            self.spot = x, y, x1 - x, y1 - y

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

    # -- by hand: each map, over and over ----------------------------------------------

    paged = flat = True

    def stops(self):
        return len(self.regions)

    def first_stop(self, i):
        return next(k for k, leg in reversed(list(enumerate(self.legs))) if i >= leg[0])

    def pick(self, n, opened, t, age):
        r, i = self.regions[n], int(age * self.fps)
        return r.picture(min(i % (len(r.shots) * self.REPEAT + self.HOLD) // self.REPEAT, len(r.shots) - 1), i)
