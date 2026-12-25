"""The whole subway, alive: every train running, on a map the way Massimo Vignelli drew it in 1972. Then a ride on a couple of them.

The trains run ahead of the clock here. The MTA says when each will be at its next few stations, so it's what's about to happen."""
import collections
import functools
import json
import random

import numpy as np

import art
import feeds
import icons
from paint import black, large, pen, words
from screen import H, W, font
from subwaymap import layout

FPS = 15
MAP, RIDE, MOVE = 11, 13, 1.6                               # seconds for the whole map, for each ride, and for the camera to get there
FAST, RIDING = 30, 11                                       # how many times faster than life, on the map and on a ride
DWELL = 20                                                  # seconds in a station
RIDES = 3
WHOLE, CLOSE = 8.7, 118                                     # pixels per km
SHUTTLES = {"GS": "S", "FS": "S", "H": "S"}


@functools.lru_cache(2)
def _city(found):
    """The map, from the subway_lines feed as JSON. It only changes when the subway does, so it's worked out once."""
    d = layout(json.loads(found))
    links, lines = collections.defaultdict(set), collections.defaultdict(set)
    for a, b, some in d["edges"]:
        i, j = d["stations"][a][0], d["stations"][b][0]
        if i != j:
            links[min(i, j), max(i, j)] |= {_trunk(line) for line in some}
            lines[min(i, j), max(i, j)] |= set(some)
    return dict(d, places=np.array(d["places"]), links={k: sorted(v) for k, v in links.items()}, lines=lines)


def _trunk(line):
    return next((t for t in ("123", "456", "7", "ACE", "BDFM", "G", "JZ", "L", "NQRW") if line in t), "S")[0]


def _side(a, b, trunks, trunk):
    """How far to the side of the middle a line runs, where several go the same way: (across, down), in lines."""
    v = b - a
    n = np.array([-v[1], v[0]]) / max(np.hypot(*v), 1e-6)
    if tuple(np.round(n, 3)) < (0, 0):
        n = -n
    return n * ((trunks.index(trunk) if trunk in trunks else (len(trunks) - 1) / 2) - (len(trunks) - 1) / 2)


class Train:
    def __init__(self, t, city):
        self.id, self.line, self.to = t["id"], SHUTTLES.get(t["line"], t["line"].rstrip("X")), t["to"]
        self.trunk, self.stops = _trunk(self.line), [(s, when) for s, when in t["stops"] if s in city["stations"]]
        self.legs = []                                      # (leaves, arrives, [places on the way], how far along each is)
        known, at = t["last"] in city["stations"], city["places"]
        here, left = (t["last"], t["left"]) if known else (None, 0)
        for s, when in self.stops:
            if here and s != here:
                way = city["ways"].get(f"{here} {s}") or city["ways"].get(f"{s} {here}", [])[::-1] or [here, s]
                spots = [city["stations"][w][0] for w in way]
                spots = [p for k, p in enumerate(spots) if not k or p != spots[k - 1]] if len(set(spots)) > 1 else spots[:1]
                far = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(at[spots], axis=0).T))])
                leaves = max(left + DWELL, when - 240 - far[-1] * 60)              # a long gap is spent waiting, not crawling
                self.legs.append((min(leaves, when - 5), when, spots, far))
            here, left = s, when

    def where(self, t, city):
        """(place, a place it's between, the other, how far between): t is Unix time."""
        if not self.legs:
            return None
        for leaves, arrives, spots, far in self.legs:
            if t < arrives:
                break
        k = min(max((t - leaves) / (arrives - leaves), 0), 1)
        k = k * k * (3 - 2 * k) * far[-1]
        n = min(int(np.searchsorted(far, k, "right")) - 1, len(spots) - 2)
        if n < 0:
            return spots[0], spots[0], 0.
        return spots[n], spots[n + 1], (k - far[n]) / max(far[n + 1] - far[n], 1e-6)

    def next(self, t):
        return next(((s, when) for s, when in self.stops if when > t - 4), self.stops[-1])


class Subway:
    name, fps = "subway", FPS
    uses = needs = "subway_map", "subway_lines"
    box, enter, title = None, "iris", "Subway"
    loading = "Stand clear of the closing doors\u2026", art.bigger(icons.TOKEN)
    nothing = "there are no trains running."
    seconds = MAP + RIDES * RIDE
    frames = FPS * seconds
    paged, settle, story = True, 5, True                    # time to see the whole line before the ride

    def __init__(self, sample=False, when=None):
        d, self.at, _ = feeds.facts("subway_map", sample, when)
        self.city = _city(json.dumps(feeds.facts("subway_lines", sample)[0], sort_keys=True))
        self.trains = [t for t in (Train(t, self.city) for t in d["trains"] if t["line"] != "SI") if t.legs]
        if not self.trains:
            raise feeds.Nothing
        pick = random.Random(int(self.at) // 60)
        going = [t for t in self.trains if len(t.legs) > 2 and t.legs[2][1] < self.at + 480 and t.legs[0][1] > self.at] or self.trains
        lines = sorted({t.line for t in going})
        some = pick.sample(lines, min(RIDES, len(lines)))
        self.rides = [pick.choice([t for t in going if t.line == line]) for line in some]
        self.rides += [self.rides[-1]] * (RIDES - len(self.rides))
        self.lines = sorted({t.line for t in self.trains}, key=lambda s: (s.isalpha(), s))

    # -- the map ----------------------------------------------------------------

    def _spot(self, train, t):
        """Where a train is, in km, and which way its band is off the middle."""
        a, b, k = train.where(t, self.city)
        p, q = self.city["places"][a], self.city["places"][b]
        side = _side(p, q, self.city["links"].get((min(a, b), max(a, b)), [train.trunk]), train.trunk) if a != b else np.zeros(2)
        return p + (q - p) * k, side

    def _view(self, middle, zoom, t, center=(W / 2, H / 2), ride=None, only=None):
        """The map around a place in km. zoom: pixels per km. ride: the train we're on. only: a line to pick out."""
        f, city = black(), self.city
        wide = 2 if zoom < 14 else round(min(3 + zoom / 12, 12))
        step = wide + (1 if zoom < 14 else 3)
        at = lambda p: (np.asarray(p) - middle) * zoom + center
        spots = at(city["places"])
        ends = collections.defaultdict(list)
        with pen(f) as d:
            for (i, j), trunks in city["links"].items():
                a, b = spots[i], spots[j]
                if max(a[0], b[0]) < -40 or min(a[0], b[0]) > W + 40 or max(a[1], b[1]) < -40 or min(a[1], b[1]) > H + 40:
                    continue
                for trunk in trunks:
                    s = _side(city["places"][i], city["places"][j], trunks, trunk) * step
                    p, q = tuple(np.round(a + s)), tuple(np.round(b + s))
                    if only and (only not in city["lines"][i, j] or trunk != _trunk(only)):
                        if trunk == trunks[0] and only not in city["lines"][i, j]:
                            d.line((*a, *b), 1, 1)
                        continue
                    d.line((*p, *q), 1, wide + 2 * bool(only))
                    ends[i, trunk].append(p); ends[j, trunk].append(q)
            for some in ends.values():                      # where a band changes places in the bundle, or turns
                for p in some:
                    d.line((*some[0], *p), 1, wide)
                    if wide > 3:
                        r = wide / 2 - .5
                        d.ellipse((p[0] - r, p[1] - r, p[0] + r, p[1] + r), 1)
            if zoom > 40:                                   # a black dot on every line that goes through a station
                for (i, trunk), some in ends.items():
                    r = max(wide // 2 - 3, 2)
                    d.ellipse((some[0][0] - r, some[0][1] - r, some[0][0] + r, some[0][1] + r), 0)
            for train in self.trains:
                if train is ride or only and train.line != only:
                    continue
                p, s = self._spot(train, t)
                x, y = at(p) + s * step
                if -20 < x < W + 20 and -20 < y < H + 20:
                    if zoom < 14:
                        r = 3 if only else 2
                        d.ellipse((x - r - 1, y - r - 1, x + r + 1, y + r + 1), 0); d.ellipse((x - r, y - r, x + r, y + r), 1)
                    else:
                        self._bullet(d, x, y, train.line, 13, font(18, "Geneva", "bold"))
            if ride:
                p, s = self._spot(ride, t)
                self._bullet(d, *(at(p) + s * step), ride.line, 27, font(48, "New York"), True)
        return f

    @staticmethod
    def _bullet(d, x, y, line, r, f, dark=False):
        d.ellipse((x - r - 2, y - r - 2, x + r + 2, y + r + 2), int(dark)); d.ellipse((x - r, y - r, x + r, y + r), int(not dark))
        w, high = f.getlength(line), f.ascent * f.times
        lit = f.picture(line).any(1).nonzero()[0]
        middle = (lit[0] + lit[-1] + 1) / 2 if len(lit) else high / 2
        d.text((round(x - w / 2 + (f.times if dark else 0)), round(y - middle)), line, int(dark), f)

    def _name(self, station):
        return self.city["stations"][station][1].replace(" - ", "-") if station in self.city["stations"] else ""

    def _card(self, f, train, t):
        """Along the bottom, the next station, as large as a sign on the platform. They're white on black, with a line along the top."""
        station, when = train.next(t)
        name = self._name(station)
        with pen(f) as d:
            d.rectangle((0, 250, W, H), 0); d.line((0, 254, W, 254), 1, 3)
            here = when - t < 4 and t - when < DWELL
            words(d, 16, 261, "This is" if here else "Next stop", font(18, "New York"), 1)
            to = f"to {self._name(train.to)}"
            words(d, 496, 261, to, font(18, "New York"), 1, 1)
            large(d, 16, 288, name, 480, (48, 36, 24))
        return f

    # -- the show -----------------------------------------------------------------

    MIDDLE = np.array([9.6, -1.75])

    def _whole(self, t, go):
        now = self.at + go * FAST
        f = self._view(self.MIDDLE, WHOLE, now, (140, H / 2))
        with pen(f) as d:
            large(d, 496, 14, f"{len(self.trains)}", 230, (72,), align=1)
            words(d, 496, 92, "trains", font(36, "New York"), 1, 1)
            import datetime as dt
            clock = dt.datetime.fromtimestamp(now)
            words(d, 496, 252, f"{clock:%-I:%M}", font(48, "New York"), 1, 1)
            words(d, 496, 308, "the next few minutes", font(18, "New York"), 1, 1)
        return f

    def frame(self, i):
        t = i / FPS
        if t < MAP:
            return self._whole(t, t)
        n, t = divmod(t - MAP, RIDE)
        train = self.rides[int(n)]
        now = self.at + t * RIDING
        p, _ = self._spot(train, now)
        k = min(t / MOVE, 1)
        k = k * k * (3 - 2 * k)
        if n == 0:                                          # down out of the whole map
            zoom, center = WHOLE * (CLOSE / WHOLE) ** k, np.array([140 + 116 * k, 171 - 46 * k])
            away = (self.MIDDLE - p) * (1 - k) * WHOLE / zoom
        else:                                               # over to another line
            q, _ = self._spot(self.rides[int(n) - 1], self.at + RIDE * RIDING)
            zoom, center = CLOSE * (1 - .8 * np.sin(np.pi * k)), np.array([256, 125])
            away = (q - p) * (1 - k)
        f = self._view(p + away, zoom, now, center, train)
        return self._card(f, train, now) if k == 1 else f

    # -- by hand: a line at a time, and a ride on it ---------------------------------

    def stops(self):
        return len(self.lines)

    def first_stop(self, i):
        t = i / FPS - MAP
        return self.lines.index(self.rides[min(int(t // RIDE), RIDES - 1)].line) if t >= 0 else len(self.lines) - 1

    def pick(self, n, opened, t, age):
        line = self.lines[n]
        some = [x for x in self.trains if x.line == line]
        if opened:
            train = next((x for x in some if len(x.legs) > 2 and x.legs[0][1] > self.at), some[0])
            now = self.at + min(age, 40) * RIDING
            p, _ = self._spot(train, now)
            return self._card(self._view(p, CLOSE, now, (256, 125), train), train, now)
        f = self._view(self.MIDDLE, WHOLE, self.at + min(age, 12) * FAST, (140, H / 2), only=line)
        with pen(f) as d:
            self._bullet(d, 420, 86, line, 66, font(72, "New York", "bold"))
            words(d, 420, 172, len(some), font(72, "New York"), 1, .5)
            words(d, 420, 254, "train" if len(some) == 1 else "trains", font(36, "New York"), 1, .5)
        return f
