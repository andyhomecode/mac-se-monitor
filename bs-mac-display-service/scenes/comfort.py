"""Is it nice out? Temperature across and dew point up, with a name for every part of the graph, and a cross that marks right now.

The dew point can't be above the temperature, so the corner that leaves is where the answer goes. It's one of the Weather app's pages, and
the Comfort app is the Weather app with nothing but this one: both are in scenes/weather.py."""
import numpy as np

from paint import large, pen, words
from screen import H, W, font

LEFT, RIGHT, TOP, FLOOR = 0, 456, 61, 276                    # the graph, under the title
WARM, DAMP = (0, 106), (-6, 80)                              # degrees across, and up
MOST_DAMP = 62                                              # a dew point from here up is muggy, even if it's cool for the time of year
# (its name, its corners in degrees, where to write that), the first that fits. A dew point can be off the bottom of the graph.
ZONES = (("Freezing", ((0, -6), (32, -6), (32, 32), (0, 0)), (18.5, .5)),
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


def page(f, now):
    """The graph on a page of the Weather app's, with the zone it's in in white."""
    warm, damp = now["temperature_f"], now["dew_point_f"]
    here, small = zone(warm, damp), font(24, "New York")
    with pen(f) as d:
        for name, corners, _ in ZONES:
            d.polygon([at(*c) for c in corners], int(name == here), 1)
        d.line([at(0, 0), at(80, 80)], 1, 5)                # it can't be damper than this
        d.line((LEFT, FLOOR, RIGHT, FLOOR), 1, 2); d.line((RIGHT, TOP, RIGHT, FLOOR), 1, 2)
        for t in (20, 40, 60, 80, 100):
            x = at(t, 0)[0]
            d.line((x, FLOOR, x, FLOOR + 5), 1, 2)
            words(d, x + 4, FLOOR + 1, f"{t}\u00b0", small, 1, .5)
        for t in (20, 40, 60):
            y = at(0, t)[1]
            d.line((RIGHT, y, RIGHT + 5, y), 1, 2)
            words(d, RIGHT + 9, y - small.line // 2, f"{t}\u00b0", small)
        large(d, 12, 57, here, 215, (48, 36), style="bold")
        words(d, 12, 107, f"{warm}\u00b0 outside", small)
        words(d, 12, 128, f"Dew point {damp}\u00b0", small)
    return f


def look(still, times, t):
    """That page, this many seconds after it came up. times: how it's been, the latest first."""
    f = still.copy()
    now = times[0]
    x, y = at(now["temperature_f"], now["dew_point_f"])
    x, y = round(min(max(x, LEFT + 14), RIGHT - 14)), round(min(max(y, TOP + 14), FLOOR - 14))
    go = min(t / 1.2, 1)
    go = go * go * (3 - 2 * go)                             # the two lines come in from the edges, and meet
    dots = np.arange(max(H, W)) // 4 % 2 == 0
    a, b = round(FLOOR - (FLOOR - y) * go), round(RIGHT - (RIGHT - x) * go)
    f[a:FLOOR, x - 1:x + 1] ^= dots[a:FLOOR, None]
    f[y - 1:y + 1, b:RIGHT] ^= dots[None, b:RIGHT]
    here, big = zone(now["temperature_f"], now["dew_point_f"]), font(24, "New York", "bold")
    with pen(f) as d:
        for name, _, middle in ZONES:                       # the other names, over the lines: this one's in the corner already
            if name != here:
                mx, my = at(*middle)
                wide = big.getlength(name) / 2 + 2
                if name != "Freezing":                      # no room around that one
                    d.rectangle((mx - wide, my - 10, mx + wide, my + 10), 0)
                words(d, mx, my - big.line // 2, name, big, 1, .5)
        if go == 1:
            for r in times[1:1 + int((t - 1.2) * 12)]:      # how it got here
                px, py = at(r["temperature_f"], r["dew_point_f"])
                d.ellipse((px - 4, py - 4, px + 4, py + 4), 1, 0)
            r = 13 if t % 1 < .5 else 10
            d.ellipse((x - r, y - r, x + r, y + r), 1, 0, 2)
            d.ellipse((x - r + 5, y - r + 5, x + r - 5, y + r - 5), 0)
    return f
