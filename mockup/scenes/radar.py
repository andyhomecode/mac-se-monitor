"""The last few hours of rain and snow around New York, full screen."""
import datetime as dt
import numpy as np
from PIL import ImageFilter
from screen import W, H, canvas, bits, atkinson
import feeds
import macui

LAT0, LAT1 = 38.4, 43.0
_half = (LAT1 - LAT0) * W / H / np.cos(np.radians(40.7)) / 2   # keep the map's shape true
LON0, LON1 = round(-74.0 - _half, 3), round(-74.0 + _half, 3)
HOME = (-73.99, 40.72)


def xy(lon, lat):
    return (lon - LON0) / (LON1 - LON0) * W, (LAT1 - lat) / (LAT1 - LAT0) * H


class Radar:
    name, fps = "radar", 12
    box, enter = None, "iris"
    title, dialog = "Weather Radar", True
    REPEAT = 2    # screen frames per radar frame
    HOLD = 14     # extra frames on the newest one

    def __init__(self, sample=False, when=None):
        self.shots = feeds.radar((LON0, LAT0, LON1, LAT1), (W, H), when) or \
            [(dt.datetime.now(dt.timezone.utc), np.full((H, W), -99.0))]
        im, d = canvas()
        for ring in feeds.state_rings():
            d.line([xy(*p) for p in ring], 1)
        self.lines = bits(im)
        self.halo = bits(im.convert("L").filter(ImageFilter.MaxFilter(3)))
        area = lambda level: np.mean([(d >= level).mean() for _, d in self.shots[-3:]])
        what = "Pouring" if area(40) > .02 else "Raining" if area(25) > .05 else "Showers" if area(15) > .01 else "Dry"
        self.what = what
        self.cache = {}
        self.frames = len(self.shots) * self.REPEAT + self.HOLD

    def frame(self, i):
        k = min(i // self.REPEAT, len(self.shots) - 1)
        if k not in self.cache:
            self.cache[k] = self._draw(k)
        f = self.cache[k].copy()
        x, y = map(int, xy(*HOME))         # home blinks
        f[y - 4:y + 5, x - 4:x + 5] = False
        if i // 6 % 2 == 0:
            f[y - 3:y + 4, x] = f[y, x - 3:x + 4] = True
        else:
            f[y - 1:y + 2, x - 1:x + 2] = True
        return f

    def _draw(self, k):
        t, dbz = self.shots[k]
        # Atkinson drops faint grays, so start a little above nothing.
        rain = atkinson(np.where(dbz >= 10, np.clip((dbz - 10) / 40, 0, 1) * .75 + .18, 0))
        f = rain & ~self.halo | self.lines                  # map lines stay readable over heavy rain
        macui.caption(f, t.astimezone().strftime(f"{self.what}. %a %-I:%M %p"), W - 12, H - 20, right=True)
        return f
