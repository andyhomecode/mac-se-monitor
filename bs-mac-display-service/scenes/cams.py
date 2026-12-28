"""Traffic Cams, as a Macintosh application: find one of the city's 970 traffic cameras on a map, and look through it.

The map has a grid of nine squares over it. The knob goes from one to the next, leaving out any with no cameras in it, and a click zooms in on that one, which has nine squares of its own.
Once there are only a few cameras, the knob goes through those, with a small picture of what each one sees, and a click shows it large. There the knob goes on to the next one, a click goes back to
the map, and holding the knob puts it in Favorites, or takes it out. On the map, holding it zooms out. So does the button after the last square, and for the whole city that button is Favorites.
By itself, it finds one and looks through it, and then another: the favorites, if there are any.

The cameras are the Department of Transportation's, so that's on the screen. They send a picture every few seconds, not a video, and it's fetched only while somebody's looking."""
import collections
import random
import threading
import time

import numpy as np
from PIL import Image, ImageFilter

import art
import camnames
import citymap
import feeds
import macui
import prefs
from paint import large, pen, words, wrapped
from scenes import corner
from screen import H, W, atkinson, font

FPS = 12
DOTS = 297                                                  # the map, three squares of 99
MAP, SIDE = (4, 21, DOTS + 2, DOTS + macui.TITLE_H + 2), (310, 21, 197, DOTS + macui.TITLE_H + 2)                   # its window, and the one beside it
SEEN = 440, 300                                             # a camera's picture, large
LARGE = (W - SEEN[0] - 2) // 2, 20, SEEN[0] + 2, SEEN[1] + macui.TITLE_H + 2
SMALL = 193, 132                                            # and small
FEW, NEAR = 12, 400                                         # with this many cameras, or a view this many meters wide, there's no more grid
AIR = .12                                                   # how much more than its square the last map shows, so no camera's at the edge
ZOOM, REST = .6, 1.1                                        # seconds to zoom in, and how long it stays on a square by itself
EACH, MANY = 18, 12                                         # seconds for each camera by itself, and how many are in a round
SIGN = 6                                                    # seconds that a camera's name stays up, over its picture
WATCH, PICK = 600, 60                                       # seconds after the last touch that we stay with a camera, or with the map
EVERY, QUIET, SETTLE = 2, 5, .25                            # seconds between looks through a camera, after nobody's asked for it that we stop, and that the knob rests on one before we look
KEEP = 16                                                   # how many cameras' last pictures we keep
STAR = art.cairo("8")


def develop(shot, w, h):
    """A picture in grays, that large, in dots: MacPaint's way, which keeps the night black. Slow, so only once for each."""
    im = Image.fromarray(shot).resize((w, h), Image.Resampling.BICUBIC).filter(ImageFilter.UnsharpMask(1.5, 70, 3))
    a = np.asarray(im, np.float32)
    lo, mid, hi = np.percentile(a, (2, 50, 99))
    v, m = np.clip((a - lo) / max(hi - lo, 30), 0, 1), min(max((mid - lo) / max(hi - lo, 30), .04), .9)
    return atkinson(v ** (np.log(.28) / np.log(m)) if m < .28 else v)                         # a dark street a little lighter


class Lookout:
    """What the cameras see: the one that somebody's looking at, for as long as they do."""

    def __init__(self):
        self.lock, self.thread = threading.Lock(), None
        self.who, self.since, self.asked = None, 0, 0       # which camera, since when, and when we were last asked for it
        self.shots, self.looks = collections.OrderedDict(), {}                                # {camera: (its picture in grays, or None if there isn't one; its number)}. looks: {(camera, w, h): (number, dots)}

    def _run(self):
        done = {}                                           # when each was last fetched
        while time.monotonic() - self.asked < QUIET:
            who, now = self.who, time.monotonic()
            if now - self.since < SETTLE or now - done.get(who, -99) < EVERY:
                time.sleep(.05)
                continue
            try:
                shot = feeds.traffic_camera(who)
            except (OSError, ValueError) as e:
                print(f"cams: no picture: {e}", flush=True)
                shot = self.shots.get(who, (None, 0))[0]    # the last one will do, for a while
                if now - done.get("good" + who, now) > 60:
                    shot = None
            else:
                done["good" + who] = now
            done[who] = time.monotonic()
            self._keep(who, shot if shot is None or shot.ndim == 2 else corner.gray(shot[None])[0])

    def _keep(self, who, shot):
        with self.lock:
            was, number = self.shots.get(who, (None, 0))
            if was is None or shot is None or not np.array_equal(was, shot):                  # most of the time it hasn't changed yet
                self.shots[who] = shot, number + 1
            self.shots.move_to_end(who)
            while len(self.shots) > KEEP:
                old, _ = self.shots.popitem(last=False)
                self.looks = {k: v for k, v in self.looks.items() if k[0] != old}

    def ask(self, who):
        """Somebody's looking through that one, or about to."""
        self.asked = time.monotonic()
        if who != self.who:
            self.who, self.since = who, self.asked
        if feeds.can_ask() and not (self.thread and self.thread.is_alive()):
            self.thread = threading.Thread(target=self._run, daemon=True, name="cams")
            self.thread.start()

    def look(self, who, w, h):
        """(what it sees, that large, in dots, or None; do we know that there's nothing?)"""
        with self.lock:
            shot, number = self.shots.get(who, (None, 0))
        if shot is None:
            return None, bool(number)
        if self.looks.get((who, w, h), (0,))[0] != number:
            self.looks[who, w, h] = number, develop(shot, w, h)
        return self.looks[who, w, h][1], False


lookout = Lookout()                                         # one for every copy of the app


def nearest(places):
    """An order to go through them in, each time to the nearest one that's left. It starts at the top left."""
    left, out = list(range(len(places))), []
    if left:
        out.append(left.pop(int(places.sum(1).argmin())))
    while left:
        out.append(left.pop(int(((places[left] - places[out[-1]]) ** 2).sum(1).argmin())))
    return out


class View:
    """Part of the map, and what the knob can go to in it: squares, or cameras, and then perhaps a button."""

    def __init__(self, box, some, app):
        self.box, self.some = box, some                     # some: which cameras are in it
        self.few = len(some) <= FEW or box[2] < NEAR
        x, y, size = box
        if self.few:
            self.stops = [some[k] for k in nearest(app.places[some])]
            self.box = x - size * AIR / 2, y - size * AIR / 2, size * (1 + AIR)
            self.at = 0
        else:
            cells = np.clip(((app.places[some] - (x, y)) / size * 3).astype(int), 0, 2)
            self.inside = {}
            for n, (col, row) in zip(some, cells.tolist()):
                self.inside.setdefault((row, col), []).append(n)
            self.stops = sorted(self.inside)
            self.at = max(range(len(self.stops)), key=lambda k: len(self.inside[self.stops[k]]))             # it starts where there are the most

    def square(self, stop):
        """The part of it in that square."""
        (x, y, size), (row, col) = self.box, stop
        return x + col * size / 3, y + row * size / 3, size / 3

    def on(self, places):
        """Where those are, in dots."""
        return (places - self.box[:2]) * DOTS / self.box[2]


class Cams:
    name, fps = "cams", FPS
    uses = needs = "cameras",
    enter, title = "iris", "Traffic Cams"
    loading = "Wiping the lenses\u2026", art.bigger(art.as_icon(art.cairo("2")))
    seconds, frames = 2 * EACH, EACH * MANY * FPS
    long_for, short_for = 5 * EACH, EACH
    MENUS = "File", "Edit", "View", "Favorites"

    def __init__(self, sample=False, when=None):
        d, _, _ = feeds.facts("cameras", sample)
        self.sample, self.own, self.fresh = sample, Lookout() if sample else lookout, False
        cams = d["cameras"]
        if not cams:
            raise feeds.Nothing("no cameras")
        self.ids = [c["id"] for c in cams]
        self.called = [camnames.called(c["name"]) for c in cams]
        self.places = citymap.where([c["lon"] for c in cams], [c["lat"] for c in cams])
        self.hoods = citymap.hoods(self.places)
        self.desk = macui.desktop(self.MENUS)
        self.desk[macui.MENU_H:] = np.indices((H - macui.MENU_H, W)).sum(0) % 2 == 0           # only crumbs of the icons would show
        macui.round_corners(self.desk)
        self.trails = {}
        self.begin()

    def begin(self):
        """By itself, with some cameras to go through."""
        mine = self.favorites()
        self.round = random.sample(mine, len(mine)) if mine else []
        if len(self.round) < MANY and len(mine) < 3:        # one or two would soon be dull
            others = [n for n in range(len(self.ids)) if n not in mine]
            self.round += random.sample(others, min(MANY - len(self.round), len(others)))
        self.hand, self.trail, self.up = False, [self._top()], None                           # up: (the cameras that the knob goes through, which one's up)
        self.zoom, self.moved, self.told = None, time.time(), None                            # zoom: (from where, since when). told: (is it a favorite now?, since when)
        self.back = False                                   # was it a favorite that was up?

    def hands_on(self, by_hand):
        """Somebody who opened it gets the map to begin with."""
        if by_hand:
            self.begin()
            self.hand = True

    # -- favorites ------------------------------------------------------------------

    def favorites(self):
        """Which cameras those are, in the order they were added."""
        at = {name: n for n, name in enumerate(self.ids)}
        return [at[name] for name in prefs.get(self.name, "favorites", []) if name in at]

    def _favor(self, n):
        """In, or out."""
        kept, name = list(prefs.get(self.name, "favorites", [])), self.ids[n]
        kept = [k for k in kept if k != name] if name in kept else [*kept, name]
        prefs.put(self.name, "favorites", kept)
        self.fresh, self.told = True, (name in kept, time.time())

    # -- the map --------------------------------------------------------------------

    def _top(self):
        return View(citymap.everything(), list(range(len(self.ids))), self)

    def _into(self, view, stop):
        """That square of it. If all its cameras are in one of its own nine, that one instead."""
        new = View(view.square(stop), view.inside[stop], self)
        while not new.few and len(new.stops) == 1:
            new = View(new.square(new.stops[0]), new.some, self)
        return new

    def _way(self, n):
        """The views on the way to one camera, each with the knob at the right place."""
        if n not in self.trails:
            out = [self._top()]
            while not out[-1].few:
                v = out[-1]
                v.at = next(k for k, s in enumerate(v.stops) if n in v.inside[s])
                out.append(self._into(v, v.stops[v.at]))
            out[-1].at = out[-1].stops.index(n)
            self.trails[n] = out
        return list(self.trails[n])

    def _button(self, deep):
        """What the button says, or None if there isn't one."""
        return "Zoom Out" if deep else "Favorites" if self.favorites() else None

    def _names(self, some):
        """Where those cameras are, in a line or two: the boroughs, or if they're close together, the neighborhoods."""
        spread = float(np.ptp(self.places[some], axis=0).max()) if some else 0
        many = collections.Counter(self.hoods[n][spread > 6500] for n in some).most_common()
        return [name for k, (name, much) in enumerate(many) if not k or much >= len(some) * .2][:1 if spread <= 6500 and many[0][1] > len(some) * .6 else 2]

    def _map(self, trail, t, zoom=None):
        """Both windows. zoom: (the view it's coming from, how much of the way it's gone)."""
        view, deep = trail[-1], len(trail) - 1
        f = self.desk.copy()
        x, y = MAP[0] + 1, MAP[1] + macui.TITLE_H
        macui.window(f, *MAP, self._names(view.some)[0] if deep else "New York City")
        macui.window(f, *SIDE, "Traffic Cams")
        button = self._button(deep)
        chosen = view.at < len(view.stops)                  # or the button is
        some = [view.stops[view.at]] if view.few and chosen else view.inside[view.stops[view.at]] if chosen else self.favorites() if not deep else trail[-2].some
        self._beside(f, some, view.few and chosen, button, not chosen, t)
        if zoom:
            f[y:y + DOTS, x:x + DOTS] = self._between(zoom[0], view, zoom[1])
            return f
        m = citymap.draw(view.box, DOTS).copy()
        spots = view.on(self.places[view.some])
        r = 5 if view.few else 3 if deep > 1 else 2 if deep else 1
        with pen(m) as d:
            for px, py in spots.tolist():
                d.rectangle((px - r - 1, py - r - 1, px + r + 1, py + r + 1), 1)
            for px, py in spots.tolist():
                d.rectangle((px - r, py - r, px + r, py + r), 0)
            if not view.few:
                for k in (DOTS // 3, DOTS * 2 // 3):
                    d.line((k, 0, k, DOTS), 1, 3); d.line((0, k, DOTS, k), 1, 3)
                for k in (DOTS // 3, DOTS * 2 // 3):
                    d.line((k, 0, k, DOTS), 0); d.line((0, k, DOTS, k), 0)
            elif chosen:
                px, py = view.on(self.places[[view.stops[view.at]]])[0].tolist()
                grow = 16 + 3 * np.sin(t * 5)
                for r, ink in ((grow + 3, 1), (grow, 0), (grow - 4, 1), (6, 0)):
                    d.ellipse((px - r, py - r, px + r, py + r), ink)
        if not view.few and chosen:
            row, col = view.stops[view.at]
            wide = DOTS // 3
            m[row * wide + 2:(row + 1) * wide - 1, col * wide + 2:(col + 1) * wide - 1] ^= True
        f[y:y + DOTS, x:x + DOTS] = m
        return f

    def _between(self, old, new, k):
        """The map on its way from one view to the other, k (0 to 1). It's the smaller one's place in the larger one that grows, or shrinks."""
        out = old.box[2] < new.box[2]
        wide = new if out else old
        k = k * k * (3 - 2 * k)
        size = old.box[2] * (new.box[2] / old.box[2]) ** k
        far = (size - old.box[2]) / (new.box[2] - old.box[2]) if new.box[2] != old.box[2] else k                              # so it goes straight for it
        x, y = (old.box[a] + (new.box[a] - old.box[a]) * far for a in (0, 1))
        m = citymap.draw(wide.box, DOTS)
        at = lambda start, from_: np.clip(((start - from_ + (np.arange(DOTS) + .5) * size / DOTS) * DOTS / wide.box[2]).astype(int), 0, DOTS - 1)
        return m[np.ix_(at(y, wide.box[1]), at(x, wide.box[0]))]

    def _beside(self, f, some, one, button, on, t):
        """The other window: how many cameras are there and where, or which one it is, with what it sees. button: what's on it. on: is that what the knob's at?"""
        x, y, w, h = SIDE
        middle, big = x + w // 2, font(24, "New York", "bold")
        top = y + macui.TITLE_H + 8
        if one:
            px, py = x + 2, y + macui.TITLE_H + 1
            f[py:py + SMALL[1], px:px + SMALL[0]] = self._picture(some[0], *SMALL, t)
            top = py + SMALL[1] + 6
        with pen(f) as d:
            if one:
                d.line((x, top - 6, x + w - 1, top - 6), 0)
                big, rows = self._fitted(self.called[some[0]], w - 12, 116)
            else:
                top += large(d, middle, top, f"{len(some):,}", w - 20, (72, 48), 0, .5, style="bold") - 6
                words(d, middle, top, "favorite" + "s" * (len(some) != 1) if on and button == "Favorites" else "camera" + "s" * (len(some) != 1), font(24, "New York"), 0, .5)
                top += 38
                names = [] if on and button == "Favorites" else ["New York City"] if on and len(some) == len(self.ids) else self._names(some)
                rows = [r for k, name in enumerate(names) for r in wrapped(("and " if k else "") + name, big, w - 12)][:4]
            for r in rows:
                words(d, middle, top, r, big, 0, .5)
                top += big.line
            if button:
                bx, by, bw, bh = x + 14, y + h - 44, w - 28, 34
                d.rounded_rectangle((bx, by, bx + bw, by + bh), 9, int(not on), 0, 2)
                words(d, middle, by + 3, button, font(24), int(on), .5)

    @staticmethod
    def _fitted(name, wide, tall):
        """(a font, the lines) for a camera's name, as large as it all fits."""
        for size in (24, 18):
            big = font(size, "New York", "bold")
            rows = wrapped(name, big, wide)
            if len(rows) * big.line <= tall:
                break
        return big, rows[:tall // big.line]

    # -- a camera -------------------------------------------------------------------

    def _picture(self, n, w, h, t):
        if self.sample:
            self.own._keep(n, corner.made_up(int(t / 3) * 3 + n))                              # a new one every few seconds, as from the real ones
            return self.own.look(n, w, h)[0]
        self.own.ask(self.ids[n])
        dots, none = self.own.look(self.ids[n], w, h)
        return corner.snow(w, h, int(t * FPS), "Out to be cleaned" if none else "One moment\u2026") if dots is None else dots

    def _seen(self, n, age, t):
        """What one of them sees, large. Its name goes away after a while, since it's in front of the street."""
        f, (x, y, w, h) = self.desk.copy(), LARGE
        macui.window(f, *LARGE, f"{self.hoods[n][0]}, from NYC DOT")
        f[y + macui.TITLE_H:y + macui.TITLE_H + SEEN[1], x + 1:x + 1 + SEEN[0]] = self._picture(n, *SEEN, t)
        mine = self.ids[n] in prefs.get(self.name, "favorites", [])
        if self.told and time.time() - self.told[1] < 2.5:
            return macui.notice(f, STAR, "Added to Favorites" if self.told[0] else "Not a favorite now", "Look for the button on the city map." if self.told[0] and len(self.favorites()) < 2 else "")
        if age < SIGN:
            big, rows = self._fitted(self.called[n], 440 - 60 * mine, 64)
            under = "Hold the knob to make it a favorite" if self.hand and not mine else ""
            small = font(18, "New York")
            bw = max([int(big.getlength(r)) for r in rows] + [int(small.getlength(under))]) + 40 + 60 * mine
            bh = len(rows) * big.line + 16 + (small.line if under else 0)
            bx, by = (W - bw) // 2, H - 10 - bh
            with pen(f) as d:
                macui.alert(d, bw, bh, bx, by)
                for k, r in enumerate(rows):
                    words(d, bx + (bw + 50 * mine) // 2, by + 7 + k * big.line, r, big, 0, .5)
                if under:
                    words(d, bx + bw // 2, by + 7 + len(rows) * big.line, under, small, 0, .5)
            if mine:
                star = art.bigger(STAR, 2)
                art.stamp(f, star, bx + 16, by + (bh - star[0].shape[0]) // 2)
        return f

    # -- by itself ------------------------------------------------------------------

    def _script(self, i):
        """(which camera, how deep in the map on the way to it or None if it's up, for how long)"""
        n, t = divmod(i / FPS, EACH)
        n = self.round[int(n) % len(self.round)]
        for deep in range(len(self._way(n))):
            if t < REST + ZOOM * bool(deep):
                return n, deep, t
            t -= REST + ZOOM * bool(deep)
        return n, None, t

    def frame(self, i):
        t = time.time() if not self.sample else i / FPS
        if self.hand:
            return self._by_hand(t)
        n, deep, age = self._script(i % self.frames)
        self.playing, self.box = (n, deep), LARGE if deep is None else MAP
        if not self.sample:
            self.own.ask(self.ids[n])                       # so it's there when we are
        if deep is None:
            return self._seen(n, age, t)
        trail = self._way(n)[:deep + 1]
        return self._map(trail, t, (trail[-2], age / ZOOM) if deep and age < ZOOM else None)

    box = MAP

    # -- by hand --------------------------------------------------------------------

    @property
    def hands(self):
        """Seconds that this stays on after the last touch."""
        return WATCH if self.up else PICK

    def _by_hand(self, t):
        now = time.time()
        self.box = LARGE if self.up else MAP
        if self.up:
            some, k = self.up
            return self._seen(some[k], now - self.moved, t)
        zoom = self.zoom and (now - self.zoom[1]) / ZOOM
        if self.zoom and zoom >= 1:
            self.zoom = None
        return self._map(self.trail, t, (self.zoom[0], max(zoom, 0)) if self.zoom else None)

    def _take(self):
        """The first touch, while it's going by itself: from here on it's theirs, at whatever's up."""
        if self.hand:
            return
        n, deep = getattr(self, "playing", (self.round[0], 0))
        way = self._way(n)
        self.hand, self.trails = True, {}                   # the views are the knob's now, so the next round gets its own
        self.trail = way if deep is None else way[:deep + 1]
        self.up = (list(self.round), self.round.index(n)) if deep is None else None
        self.back = False

    def _look(self, some, k):
        self.up, self.moved, self.told = (some, k), time.time(), None

    def _go(self, trail):
        """To another view, with the map growing or shrinking on the way."""
        self.zoom, self.trail, self.moved = (self.trail[-1], time.time()), trail, time.time()

    def turned(self, way):
        self._take()
        if self.up:
            some, k = self.up
            return self._look(some, (k + way) % len(some))
        self.zoom, view = None, self.trail[-1]
        view.at = (view.at + way) % (len(view.stops) + bool(self._button(len(self.trail) - 1)))
        self.moved = time.time()

    def pressed(self):
        self._take()
        if self.up:                                         # back to the map, at this one, or if it was a favorite, where the button is
            some, k = self.up
            self.trail, self.up, self.zoom, self.moved = [self._top()] if self.back else self._way(some[k]), None, None, time.time()
            self.trails, self.back = {}, False
            return
        view, deep = self.trail[-1], len(self.trail) - 1
        if view.at < len(view.stops):
            stop = view.stops[view.at]
            return self._look(list(view.stops), view.at) if view.few else self._go([*self.trail, self._into(view, stop)])
        if deep:
            return self._go(self.trail[:-1])
        if mine := self.favorites():
            self.back = True
            return self._look(mine, 0)
        view.at = 0

    def held(self):
        self._take()
        if self.up:
            self._favor(self.up[0][self.up[1]])
        elif len(self.trail) > 1:
            self._go(self.trail[:-1])
