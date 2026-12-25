"""Is it nice out? Temperature across and dew point up, with a name for every part of the graph, and a cross that marks right now.

The dew point can't be above the temperature, so the corner that leaves is where the answer goes. The knob goes back through the last day, and its click returns to now."""
import datetime as dt

import numpy as np

import feeds
import icons
import art
import macui
from paint import large, pattern, pen, shape, words
from screen import H, font

FPS, SECONDS = 15, 18
MAIN = 14, 28, 484, 284
LEFT, RIGHT, TOP, FLOOR = 15, 462, 50, 288                   # the graph, inside the window
WARM, DAMP = (0, 106), (-6, 80)                              # degrees across, and up
MOST_DAMP = 62                                              # a dew point from here up is muggy, even if it's cool for the time of year
# (its name, its corners in degrees, where to write that), the first that fits. A dew point can be off the bottom of the graph.
ZONES = (("Freezing", ((0, -6), (32, -6), (32, 32), (0, 0)), (18.5, -1.5)),
         ("Cold", ((32, -6), (50, -6), (50, 50), (32, 32)), (41, 18)),
         ("Muggy", ((62, 62), (106, 62), (106, 80), (80, 80)), (90, 71)),
         ("Dry", ((50, -6), (106, -6), (106, 30), (50, 30)), (78, 12)),
         ("Cool", ((50, 30), (65, 30), (65, 62), (62, 62), (50, 50)), (57.5, 36)),
         ("Nice", ((65, 30), (82, 30), (82, 62), (65, 62)), (73.5, 36)),
         ("Hot", ((82, 30), (106, 30), (106, 62), (82, 62)), (94, 36)))


def at(warm, damp):
    """Where that is on the screen."""
    warm, damp = np.clip(warm, *WARM), np.clip(damp, *DAMP)
    return LEFT + (warm - WARM[0]) / (WARM[1] - WARM[0]) * (RIGHT - LEFT), FLOOR - (damp - DAMP[0]) / (DAMP[1] - DAMP[0]) * (FLOOR - TOP)


def zone(warm, damp):
    """What it's like, in a word."""
    if warm < 32:
        return "Freezing"
    if warm < 50:
        return "Cold"
    if damp >= MOST_DAMP:
        return "Muggy"
    if damp < 30:
        return "Dry"
    return "Cool" if warm < 65 else "Nice" if warm < 82 else "Hot"


class Comfort:
    name, fps, seconds, frames = "comfort", FPS, SECONDS, FPS * SECONDS
    uses = needs = "weather",
    nothing = "the thermometer has nothing to say."
    box, enter, title = MAIN, "wipe", "Comfort"
    loading = "Trying the chair\u2026", art.bigger(icons.CHAIR)

    def __init__(self, sample=False, when=None):
        w, now, _ = feeds.facts("weather", sample)
        n = w["now"]
        if n.get("dew_point_f") is None:
            raise feeds.Nothing
        before = [r for r in w.get("recent") or [] if now - r["time"] > 1800]
        self.times = [dict(time=now, temperature_f=n["temperature_f"], dew_point_f=n["dew_point_f"]), *before[::-1]]              # the latest first
        self.desk = macui.desktop(("File", "Edit", "View", "Sweater", "Fan"), open="comfort")
        macui.window(self.desk, *MAIN, "Comfort in " + (w.get("place") or "New York"))
        self.pages = {}

    def _page(self, k):
        """The graph, with the zone it was in then in black."""
        if k in self.pages:
            return self.pages[k]
        r = self.times[k]
        warm, damp = r["temperature_f"], r["dew_point_f"]
        here, f = zone(warm, damp), self.desk.copy()
        with pen(f) as d:
            for name, corners, _ in ZONES:
                d.polygon([at(*c) for c in corners], int(name != here), 0)
            d.line([at(0, 0), at(80, 80)], 0, 3)            # it can't be damper than this
            d.rectangle((LEFT, TOP, RIGHT, FLOOR), None, 0)
            for t in (20, 40, 60, 80, 100):
                x = at(t, 0)[0]
                d.line((x, FLOOR, x, FLOOR + 4), 0)
                words(d, x + 3, FLOOR + 3, f"{t}\u00b0", font(18, "New York"), 0, .5)
            for t in (20, 40, 60):
                y = at(0, t)[1]
                d.line((RIGHT, y, RIGHT + 4, y), 0)
                words(d, RIGHT + 6, y - 11, f"{t}\u00b0", font(18, "New York"), 0)
            large(d, LEFT + 8, TOP - 2, here, 215, (48, 36), 0, style="bold")
            words(d, LEFT + 8, TOP + 48, f"{warm}\u00b0" + ("" if k else " outside"), font(24, "New York"), 0)
            words(d, LEFT + 8, TOP + 74, f"Dew point {damp}\u00b0", font(24, "New York"), 0)
            if k:
                words(d, LEFT + 66, TOP + 48, "at " + f"{dt.datetime.fromtimestamp(r['time']):%-I %p}", font(24, "New York"), 0)
        self.pages[k] = f
        return f

    def _draw(self, k, t):
        f = self._page(k).copy()
        x, y = at(self.times[k]["temperature_f"], self.times[k]["dew_point_f"])
        x, y = round(min(max(x, LEFT + 8), RIGHT - 8)), round(min(max(y, TOP + 8), FLOOR - 8))
        go = min(t / 1.2, 1)
        go = go * go * (3 - 2 * go)                         # the two lines come in from the edges, and meet
        dots = np.arange(H * 2) // 4 % 2 == 0
        a, b = round(FLOOR - (FLOOR - y) * go), round(RIGHT - (RIGHT - x) * go)
        f[a:FLOOR, x - 1:x + 1] ^= dots[a:FLOOR, None]
        f[y - 1:y + 1, b:RIGHT] ^= dots[None, b:RIGHT]
        here, big = zone(self.times[k]["temperature_f"], self.times[k]["dew_point_f"]), font(24, "New York", "bold")
        with pen(f) as d:
            for name, _, middle in ZONES:                   # their names, over the lines
                mx, my = at(*middle)
                wide = big.getlength(name) / 2 + 2
                if name != "Freezing":                      # no room around that one
                    d.rectangle((mx - wide, my - 9, mx + wide, my + 9), int(name != here))
                words(d, mx, my - big.line // 2, name, big, int(name == here), .5)
        if go == 1:
            with pen(f) as d:
                for r in self.times[k + 1:k + 1 + int((t - 1.2) * 12)]:                   # how it got here
                    px, py = at(r["temperature_f"], r["dew_point_f"])
                    d.ellipse((px - 3, py - 3, px + 3, py + 3), 1, 0)
                big = 10 if t % 1 < .5 else 7
                d.ellipse((x - big - 2, y - big - 2, x + big + 2, y + big + 2), 1, 0)
                d.ellipse((x - big + 2, y - big + 2, x + big - 2, y + big - 2), 0)
        return f

    def frame(self, i):
        return self._draw(0, i / FPS)

    # -- by hand ----------------------------------------------------------------

    paged = flat = resets = True                            # a click comes back to now

    def stops(self):
        return len(self.times)

    def pick(self, n, opened, t, age):
        return self._draw(n, 1.2 + age)
