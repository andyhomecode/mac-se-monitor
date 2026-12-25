"""The Apocalypse Early Warning System: business jets, military planes and unlisted ones in the air all over the world, against what's usual.
If the people with jets know something, this is how we'd hear. The idea is Kyle McDonald's. It says what the planes are doing, and never why.

First the level, 1 to 5, where 5 is the most jets over the usual in a year. Then the last two weeks of each kind, then a map of the jets.
It's a Macintosh application, so you can tell what you're looking at from any page: a palette of tools, and a window that scrolls."""
import datetime as dt

import numpy as np

import art
import feeds
import icons
import macui
from paint import black, large, pattern, pen, shape, words
from screen import font
from world import Map

FPS, EACH, SCROLL = 15, 8, 3.5                              # seconds for each page, and for a graph to scroll up to now
KINDS = ("business", "Business Jets"), ("military", "Military Planes"), ("unlisted", "Unlisted Planes")
SAYS = "All is calm", "A bit busy", "Busy", "Very busy", "Busiest in a year"
TOOLS, MAIN = (4, 24, 116, 312), (126, 24, 380, 312)       # the palette, and the window
ICONS = (art.bomb(), "Level"), (art.JET, "Jets"), (icons.EAGLE, "Military"), (icons.DETECTIVE, "Unlisted"), (art.as_icon(art.cairo("\u00c4")), "World")
GRAPH, HOURS = (190, 142, 494, 290), 120                    # where the graph goes, and how much of the past shows at once
VIEW, SOUTH, NORTH, START = (127, 43, 362, 243), -25, 62, 100                     # the map's part of the window, the latitudes on it, and where it starts
CROWD = 5, 14                                               # this many jets in a square for a small airplane, and for a large one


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


def _half(pic):
    """An icon at half its size, with a white edge."""
    ink, mask = pic
    dark = (mask & ~ink).reshape(16, 2, 16, 2).sum((1, 3)) >= 2
    p = np.pad(dark, 2)
    fat = p[1:-1, 1:-1] | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
    return ~np.pad(dark, 1), fat


class Apocalypse:
    """A Macintosh application: its tools on the left, and a window for the one that's picked."""
    name, fps, seconds = "apocalypse", FPS, EACH * 5
    frames = FPS * EACH * 5
    uses = needs = "flying",
    box, enter, title = MAIN, "iris", "Early Warning"
    loading = "Counting the jets\u2026", art.bigger(art.bomb())

    def __init__(self, sample=False, when=None):
        self.d, at, _ = feeds.facts("flying", sample)
        self.at = dt.datetime.fromtimestamp(at)
        self.levels = self._levels()
        self.graphs = [self._sheet(k, *w) for k, w in enumerate(KINDS)]
        self.world, self.around = self._world()

    # -- the still parts --------------------------------------------------------

    def _desk(self, page):
        """The desktop, the menus, and the palette with one of its tools picked."""
        f = macui.desktop(("File", "Edit", "Alert", "Jets", "Panic"))
        f[macui.MENU_H:, 5:-5] = pattern(.5)[macui.MENU_H:, 5:-5]                    # an application of its own, so no icons behind it
        x, y, w, h = TOOLS
        macui.window(f, *TOOLS, "Warning")
        for n, (pic, name) in enumerate(ICONS):
            macui.icon(f, pic, name, x + w // 2, y + 25 + n * 57)
            if n == page:
                f[y + 21 + n * 57:y + 75 + n * 57, x + 6:x + w - 6] ^= True
        return f

    def _levels(self):
        """Two windows: the level, as bombs, and the jets it comes from."""
        f, jets = self._desk(0), self.d["business"]
        x, y, w, _ = MAIN
        macui.window(f, x, y, w, 162, "Warning Level")
        macui.window(f, x, y + 168, w, 144, "Business Jets")
        art.stamp(f, art.bigger(art.JET, 3), x + 12, y + 198)
        with pen(f) as d:
            if jets["level"]:
                end = words(d, x + 16, y + 22, f"Level {jets['level']}", font(48, "New York", "bold"), 0)
                large(d, x + w - 14, y + 36, SAYS[jets["level"] - 1], x + w - 24 - end, (36, 24, 18), 0, 1)
            else:
                large(d, x + 88, y + 26, "Still learning", w - 100, (36,), 0, style="bold")
                words(d, x + 88, y + 66, f"Day {self.d['history_days']:.0f} of {self.d['history_wanted']}", font(24, "New York"), 0)
                bar = x + 20, y + 112, x + w - 20, y + 140     # as when copying a disk
                d.rectangle(bar, 1, 0, 2)
                d.rectangle((bar[0] + 5, bar[1] + 5, bar[0] + 5 + (bar[2] - bar[0] - 10) * min(self.d["history_days"] / self.d["history_wanted"], 1), bar[3] - 5), 0)
            words(d, x + 116, y + 184, f"{jets['now']:,}", font(72, "New York", "bold"), 0)
            large(d, x + 114, y + 268, compared(jets) if jets["over"] is not None else "in the air now", w - 118, (24, 18), 0)
        if not jets["level"]:
            art.stamp(f, art.bigger(art.bomb(), 2), x + 14, y + 30)
        return f

    def _sheet(self, n, kind, name):
        """(a graph's window without the graph, what its top is, the first hour there is)"""
        f, k, hours = self._desk(n + 1), self.d[kind], self.d["hours"]
        known = [v for v in hours[kind] + hours[kind + "_usual"] if v is not None]
        most, _ = top_of(max(known, default=1) or 1)
        first = next((i for i, v in enumerate(hours[kind]) if v is not None), 0)
        x, y, w, h = MAIN
        macui.window(f, *MAIN, name, scroll=1)
        art.stamp(f, art.bigger(ICONS[n + 1][0]), x + 10, y + 24)
        with pen(f) as d:
            words(d, x + 86, y + 16, f"{k['now']:,}", font(48, "New York", "bold"), 0)
            words(d, x + 306, y + 20, "Now", font(24, "New York"), 0); words(d, x + 306, y + 46, "Usual", font(24, "New York"), 0)
            d.line((x + 270, y + 36, x + 298, y + 36), 0, 3)
            large(d, x + 86, y + 78, compared(k), w - 94, (24, 18), 0)
            x0, y0, x1, y1 = GRAPH
            words(d, x0 - 6, y0 - 9, f"{most / 1000:g}K" if most >= 1000 else most, font(24, "New York"), 0, 1)
            words(d, x0 - 6, y1 - 22, 0, font(24, "New York"), 0, 1)
        f[y + 54:y + 70, x + 270:x + 299] = ~pattern(.35)[y + 54:y + 70, x + 270:x + 299]
        return f, most, first

    def _world(self):
        """(the map's window without the map, the whole map, much wider than the window)"""
        f = self._desk(4)
        x, y, w, h = MAIN
        macui.window(f, *MAIN, "Jets of the World", scroll=0)
        macui.scroll_bar_down(f, x + w - macui.SCROLL_H, y + macui.TITLE_H - 1, h - macui.TITLE_H - macui.SCROLL_H + 2, .3)
        left, top, wide, tall = VIEW
        with pen(f) as d:
            d.line((x, top + tall, x + w - macui.SCROLL_H, top + tall), 0, 2)
            words(d, x + 12, top + tall + 3, f"{self.d['business']['now']:,} jets", font(24, "New York", "bold"), 0)
            words(d, x + w - 28, top + tall + 3, f"{self.at:%-I:%M %p}", font(24, "New York"), 0, 1)
        third = 312                                         # drawn in three pieces, since it's wider than the screen
        land = np.hstack([Map((0, 0, third, tall), lon, lon + 120, SOUTH, NORTH).land[:tall, :third] for lon in (-180, -60, 60)])
        p = np.pad(land, 1, "edge")
        coast = land & ~(p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:])
        g = ~(land & np.tile(pattern(.12), (1, 2))[:tall, :land.shape[1]] | coast)
        small = _half(art.JET)
        for lat, lon, n in sorted(self.d["places"], key=lambda p: p[2]):                       # the crowds last, on top
            a, b = round((lon + 180) / 120 * third), round((NORTH - lat) / (NORTH - SOUTH) * tall)
            if n >= CROWD[1]:
                art.stamp(g, art.JET, a - 16, b - 16)
            elif n >= CROWD[0]:
                art.stamp(g, small, a - 9, b - 9)
            elif 3 < b < tall - 3:
                g[max(b - 3, 0):b + 4, max(a - 3, 0):a + 4] = True
                g[b - 2:b + 3, max(a - 2, 0):a + 3] = False
        return f, g

    # -- the moving parts -------------------------------------------------------

    def _level(self, t):
        f, level = self.levels.copy(), self.d["business"]["level"]
        x, y, w, _ = MAIN
        for n in range(5 if level else 0):                  # five bombs. The last one that's lit blinks if it's bad
            ink, mask = art.bigger(art.bomb(), 2)
            if n >= level or level > 3 and n == level - 1 and t * 2 % 1 > .5:
                ink = ink | pattern(.8)[:64, :64] & mask
            art.stamp(f, (ink, mask), x + 16 + n * 70, y + 88)
        return f

    def _graph(self, n, t):
        """The graph scrolls from the oldest hour we have up to now."""
        (f, most, first), kind, hours = self.graphs[n], KINDS[n][0], self.d["hours"]
        f, many = f.copy(), len(hours[kind])
        go = macui.glide((0, 0), (1000, 0), t / SCROLL)[0] / 1000
        start = min(first, max(many - HOURS, 0))
        at = round(start + (max(many - HOURS, 0) - start) * go)
        g, (x0, y0, x1, y1) = black(), GRAPH
        tip = curve(g, GRAPH, hours[kind][at:at + HOURS], hours[kind + "_usual"][at:at + HOURS], most)
        step = top_of(most)[1]
        with pen(g) as d:
            for v in range(step, most + 1, step):
                d.point([(x, y1 - v / most * (y1 - y0)) for x in range(x0, x1, 6)], 1)
            d.line((x0, y0, x0, y1, x1, y1), 1, 2)
            seen = min(many, HOURS)
            for i in range(seen):                           # a tick each midnight, and the day's name at noon
                when = dt.datetime.fromtimestamp(self.at.timestamp() - (many - 1 - at - i) * 3600)
                x = x0 + i / max(seen - 1, 1) * (x1 - x0)
                if when.hour == 0:
                    d.line((x, y1, x, y1 + 8), 1)
                elif when.hour == 12 and x0 + 22 < x < x1 - 20:
                    words(d, x, y1 + 2, f"{when:%a}", font(24, "New York"), 1, .5)
            if go == 1 and tip and t * 2 % 1 < .6:
                d.ellipse((tip[0] - 5, tip[1] - 5, tip[0] + 5, tip[1] + 5), 1, 0)
        f[g] = False
        with pen(f) as d:
            x, y, w, h = MAIN
            macui.scroll_bar(d, x, y + h - macui.SCROLL_H, w, go if start < many - HOURS else 1)
        return f

    def _map(self, t):
        """From America to Asia."""
        f, (left, top, wide, tall) = self.world.copy(), VIEW
        far = self.around.shape[1] - wide
        at = macui.glide((START, 0), (far, 0), (t - 2) / (EACH - 3))[0]
        f[top:top + tall, left:left + wide] = self.around[:, at:at + wide]
        with pen(f) as d:
            x, y, w, h = MAIN
            macui.scroll_bar(d, x, y + h - macui.SCROLL_H, w, at / far)
        return f

    def _draw(self, page, t):
        return self._level(t) if page == 0 else self._map(t) if page == 4 else self._graph(page - 1, t)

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
