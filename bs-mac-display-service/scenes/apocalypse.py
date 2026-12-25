"""The Apocalypse Early Warning System: business jets, military planes and unlisted ones in the air all over the world, against what's usual.
If the people with jets know something, this is how we'd hear. The idea is Kyle McDonald's. It says what the planes are doing, and never why.

First the level, 1 to 5, where 5 is the most jets over the usual in a year. Then five days of each kind, then a map of the jets."""
import datetime as dt

import numpy as np

import art
import feeds
from paint import black, large, pattern, pen, shape, words
from screen import H, W, font
from world import Map

FPS, EACH, DRAW = 15, 8, 2.5                                # seconds for each page, and to draw a graph
KINDS = ("business", "Business Jets"), ("military", "Military"), ("unlisted", "Unlisted")
SAYS = "All is calm", "A bit busy", "Busy", "Very busy", "Busiest in a year"
BOX, HOURS = (62, 146, 500, 304), 120                       # the graph, and how much of the past is on it
SHADES = (1, .2), (3, .4), (8, .65), (20, 1.)               # this many jets in a square or more, and how light it gets


def compared(k):
    """"82 fewer than usual", or what we can say instead."""
    if k["over"] is None:
        return "Still learning what\u2019s usual"
    return "Just the usual number" if k["over"] == 0 else f"{abs(k['over']):,} {'more' if k['over'] > 0 else 'fewer'} than usual"


def top_of(most):
    """A round number a graph can end at, and the step between its lines."""
    step = next(s * 10 ** p for p in range(6) for s in (1, 2, 5) if s * 10 ** p * 3 >= most)
    return step * max(int(np.ceil(most / step)), 1), step


def curve(f, box, values, want, most, go=1):
    """What's usual as a gray hill, and the counts as a line over it, as much as go (0 to 1) of it. None is a gap. Returns where the line has got to."""
    x0, y0, x1, y1 = box
    n = max(len(values) - 1, 1)
    at = lambda i, v: (x0 + i / n * (x1 - x0), y1 - min(v / most, 1) * (y1 - y0))
    known = [i for i, v in enumerate(want) if v is not None]
    if len(known) > 1:
        hill = shape([(at(known[0], 0)), *(at(i, want[i]) for i in known), at(known[-1], 0)])
        f[hill] = pattern(.35)[hill]
    runs, last = [[]], None
    for i, v in enumerate(values[:max(round(len(values) * go), 1)]):
        if v is None:
            runs.append([])
        else:
            last = at(i, v)
            runs[-1].append(last)
    with pen(f) as d:
        for ink, wide in ((0, 7), (1, 3)):                  # black around it, so it shows on the gray
            for run in runs:
                if len(run) > 1:
                    d.line(run, ink, wide)
    return last


class Apocalypse:
    name, fps, seconds = "apocalypse", FPS, EACH * 5
    frames = FPS * EACH * 5
    uses = needs = "flying",
    box, enter, title = None, "iris", "Early Warning"
    loading = "Counting the jets\u2026", art.bigger(art.bomb())

    def __init__(self, sample=False, when=None):
        self.d, at, _ = feeds.facts("flying", sample)
        self.at = dt.datetime.fromtimestamp(at)
        self.graphs = [self._sheet(*k) for k in KINDS]
        self.map = self._map()

    # -- the still parts --------------------------------------------------------

    def _sheet(self, kind, name):
        """(a graph without its line, what its top is)"""
        f, k, hours = black(), self.d[kind], self.d["hours"]
        most, step = top_of(max([v for v in hours[kind][-HOURS:] + hours[kind + "_usual"][-HOURS:] if v is not None], default=1) or 1)
        x0, y0, x1, y1 = BOX
        with pen(f) as d:
            words(d, 16, 10, name, font(36, "New York", "bold"))
            words(d, W - 16, 10, f"{k['now']:,}", font(36, "New York", "bold"), 1, 1)
            words(d, 16, 60, compared(k), font(24, "New York"))
            d.line((x0, y0, x0, y1, x1, y1), 1, 2)
            for v in range(step, most + 1, step):
                y = y1 - v / most * (y1 - y0)
                d.point([(x, y) for x in range(x0, x1, 6)], 1)
            words(d, x0 - 6, y0 - 9, f"{most / 1000:g}K" if most >= 1000 else most, font(24, "New York"), 1, 1)
            words(d, x0 - 6, y1 - 22, 0, font(24, "New York"), 1, 1)
            many = min(len(hours[kind]), HOURS)
            for i in range(many):                           # a tick each midnight, and the day's name at noon
                t = dt.datetime.fromtimestamp(self.at.timestamp() - (many - 1 - i) * 3600)
                x = x0 + i / max(many - 1, 1) * (x1 - x0)
                if t.hour == 0:
                    d.line((x, y1, x, y1 + 8), 1)
                elif t.hour == 12 and x0 + 20 < x < x1 - 20:
                    words(d, x, y1 + 6, f"{t:%a}", font(24, "New York"), 1, .5)
            d.line((16, 104, 50, 104), 1, 3); words(d, 58, 92, "Now", font(24, "New York")); words(d, 194, 92, "Usual", font(24, "New York"))
        f[96:113, 150:186] = pattern(.35)[96:113, 150:186]
        return f, most

    def _map(self):
        f = black()
        m = Map((0, 0, W, 286), -180, 180, -56, 78)
        f[m.coast] = True
        for lat, lon, n in self.d["places"]:
            shade = next((s for least, s in reversed(SHADES) if n >= least), None)
            (a, b), (c, e) = m.at(lon - 2.5, lat + 2.5), m.at(lon + 2.5, lat - 2.5)
            if shade is None or c <= a:
                continue
            here = shape((round(a), round(b), round(c) - 1, round(e) - 1), "rectangle") & m.inside
            f[here] = pattern(shade)[here]
        with pen(f) as d:
            d.rectangle((0, 286, W, H), 0); d.line((0, 286, W, 286), 1, 2)
            words(d, 16, 299, f"{self.d['business']['now']:,} jets", font(24, "New York", "bold"))
            words(d, W - 16, 299, f"{self.at:%A}, {self.at:%-I:%M %p}", font(24, "New York"), 1, 1)
        return f

    # -- the moving parts -------------------------------------------------------

    def _level(self, t):
        f, jets = black(), self.d["business"]
        level = jets["level"]
        with pen(f) as d:
            if level:
                words(d, 104, -18, level, font(216, "New York", "bold"), 1, .5)
            for n in range(5):                              # five lamps. The one that's on blinks if it's bad
                x = 18 + n * 36
                on = level and n < level and not (level > 3 and n == level - 1 and t * 2 % 1 > .5)
                d.rectangle((x, 246, x + 28, 274), int(bool(on)), 1, 2)
            large(d, 222, 24, "Level" if level else "No level yet", 274, (48, 36, 24))
            large(d, 222, 82, SAYS[level - 1] if level else "Learning what\u2019s usual", 274, (36, 24))
            words(d, 222, 146, f"{jets['now']:,}", font(72, "New York", "bold"))
            words(d, 222, 224, "jets in the air", font(24, "New York"))
            words(d, 222, 256, compared(jets) if jets["over"] is not None else f"Day {self.d['history_days']:.0f} of {self.d['history_wanted']}", font(24, "New York"))
            words(d, W // 2, 306, "Early Warning", font(24, "New York"), 1, .5)
        if not level:
            art.stamp(f, art.bigger((~art.bomb()[0], art.bomb()[1] | True), 5), 16, 40)
        return f

    def _graph(self, n, t):
        f, most = self.graphs[n]
        f, kind, hours = f.copy(), KINDS[n][0], self.d["hours"]
        tip = curve(f, BOX, hours[kind][-HOURS:], hours[kind + "_usual"][-HOURS:], most, min(t / DRAW, 1))
        with pen(f) as d:
            d.line((BOX[0], BOX[1], BOX[0], BOX[3], BOX[2], BOX[3]), 1, 2)
            if tip and (t < DRAW or t * 2 % 1 < .6):
                d.ellipse((tip[0] - 5, tip[1] - 5, tip[0] + 5, tip[1] + 5), 1, 0)
        return f

    def _draw(self, page, t):
        return self._level(t) if page == 0 else self.map.copy() if page == 4 else self._graph(page - 1, t)

    def frame(self, i):
        page, n = divmod(i % self.frames, FPS * EACH)
        return self._draw(page, n / FPS)

    # -- by hand ----------------------------------------------------------------

    paged = flat = True

    def stops(self):
        return 5

    def first_stop(self, i):
        return i // (FPS * EACH)

    def pick(self, n, opened, t, age):
        return self._draw(n, age)
