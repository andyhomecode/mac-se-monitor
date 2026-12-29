"""Traffic Cams, as a Macintosh application: find one of the city's 970 traffic cameras on a map, and look through it.

The map has a grid of nine squares over it. The knob goes from one to the next, leaving out any with no cameras in it, and a click zooms in on that one, which has nine squares of its own.
Once there are only a few cameras, the knob goes through those, with a small picture of what each one sees, and a click shows it large. There the knob goes on to the next one, a click goes back to
the map, and holding the knob puts it in Favorites, or takes it out. On the map, holding it zooms out. So does the button after the last square, and for the whole city that button is Favorites. If there
are any, that's where the knob is to begin with.
By itself, it finds one and looks through it, and then another: the favorites, if there are any. The others are looked through beforehand, and it takes the sharpest of three, since a lens can be wet, or dirty.

The cameras are the Department of Transportation's, so that's on the screen. They send a picture every few seconds, not a video, and it's fetched only while somebody's looking."""
import collections
import random
import re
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
BLACK, BLINK = .6, 1.                                       # the picked square blinks: seconds that it's black, and from one time to the next
SIGN = 6                                                    # seconds that a camera's name stays up, over its picture
WATCH, PICK = 600, 60                                       # seconds after the last touch that we stay with a camera, or with the map
EVERY, QUIET = 2, 5                                         # seconds between looks through a camera, and after nobody's asked for it that we stop
STALE, AGAIN = 300, 45                                      # seconds until a picture's too old to show, and until we'd look again through one that's only near the one that's up
KEEP, AHEAD = 40, 12                                        # how many cameras' last pictures we keep, and how many we look through ahead of the knob
CHOICE = 3                                                  # by itself, it takes the best of so many
STAR = art.cairo("8")


def develop(shot, w, h):
    """A picture in grays, that large, in dots: MacPaint's way, which keeps the night black. Slow, so only once for each."""
    im = Image.fromarray(shot).resize((w, h), Image.Resampling.BICUBIC).filter(ImageFilter.UnsharpMask(1.5, 70, 3))
    a = np.asarray(im, np.float32)
    lo, mid, hi = np.percentile(a[h // 10:], (2, 50, 99))   # not the black strip with the time in it
    v, m = np.clip((a - lo) / max(hi - lo, 30), 0, 1), min(max((mid - lo) / max(hi - lo, 30), .04), .9)
    v = v ** (np.log(.28) / np.log(m)) if m < .28 else v    # a dark street a little lighter
    return atkinson(v * .4 + v * v * (3 - 2 * v) * .6)      # and more contrast in the middle


def sharp(shot):
    """How much there is to see in a picture: how different its dots are from the ones next to them, on average."""
    a = shot[shot.shape[0] // 8:].astype(np.float32)
    return float(np.abs(np.diff(a, axis=0)).mean() + np.abs(np.diff(a, axis=1)).mean())


class Lookout:
    """What the cameras see: the one that somebody's looking at, for as long as they do."""

    def __init__(self):
        self.lock, self.thread = threading.Lock(), None
        self.who, self.soon, self.asked = None, (), 0       # which camera, which ones may be next, and when we were last asked
        self.shots, self.looks = collections.OrderedDict(), {}                                # {camera: (its picture in grays, or None if there isn't one; its number)}. looks: {(camera, w, h): (number, dots)}
        self.done, self.good = {}, {}                       # when each was last looked through, and when that last worked

    def _due(self):
        """The one to look through now, if any: what's up, or if that's new enough, what may be next."""
        now, old = time.monotonic(), lambda who, long: now - self.done.get(who, -9e9) >= long
        return self.who if old(self.who, EVERY) else next((n for n in self.soon if old(n, AGAIN)), None)

    def _run(self):
        while time.monotonic() - self.asked < QUIET:
            who = self._due()
            if who is None:
                time.sleep(.03)
                continue
            try:
                shot = feeds.traffic_camera(who)
                shot = None if shot is None else corner.gray(shot[None])[0]
                self.good[who] = time.monotonic()
            except (OSError, ValueError) as e:
                print(f"cams: no picture: {e}", flush=True)
                self.done[who] = time.monotonic() - EVERY + .5                                 # soon again
                if time.monotonic() - self.good.get(who, 9e9) < 60 or who not in self.shots:                                  # the last one will do, for a while. And if there wasn't one, we still don't know
                    continue
                shot = None
            else:
                self.done[who] = time.monotonic()
            self._keep(who, shot)

    def _keep(self, who, shot):
        with self.lock:
            was, number = self.shots.get(who, (None, 0))
            if was is None or shot is None or not np.array_equal(was, shot):                  # most of the time it hasn't changed yet
                self.shots[who] = shot, number + 1
            self.shots.move_to_end(who)
            while len(self.shots) > KEEP:
                old, _ = self.shots.popitem(last=False)
                self.looks = {k: v for k, v in self.looks.items() if k[0] != old}
                self.done.pop(old, None); self.good.pop(old, None)

    def ask(self, who, soon=()):
        """Somebody's looking through that one, or about to. soon: the ones that may be next."""
        self.asked, self.who, self.soon = time.monotonic(), who, soon
        if feeds.can_ask() and not (self.thread and self.thread.is_alive()):
            self.thread = threading.Thread(target=self._run, daemon=True, name="cams")
            self.thread.start()

    def worth(self, who):
        """How good its picture is. 0: we don't know. Under that: there isn't one."""
        with self.lock:
            shot, number = self.shots.get(who, (None, 0))
        return sharp(shot) if shot is not None else -bool(number)

    def look(self, who, w, h):
        """(what it sees, that large, in dots, or None; do we know that there's nothing?)"""
        with self.lock:
            shot, number = self.shots.get(who, (None, 0))
        if shot is None or time.monotonic() - self.good.get(who, time.monotonic()) > STALE:
            return None, bool(number) and shot is None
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
            self.at, self.inside = 0, {n: [n] for n in self.stops}
        else:
            cells = np.clip(((app.places[some] - (x, y)) / size * 3).astype(int), 0, 2)
            self.inside = {}
            for n, (col, row) in zip(some, cells.tolist()):
                self.inside.setdefault((row, col), []).append(n)
            self.stops = sorted(self.inside)
            self.at = max(range(len(self.stops)), key=lambda k: len(self.inside[self.stops[k]]))             # it starts where there are the most

    def alone(self):
        """The camera that the knob's at, if it's one: by itself, or the only one in its square."""
        some = self.inside[self.stops[self.at]] if self.at < len(self.stops) else ()
        return some[0] if len(some) == 1 else None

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
        self.trails, self.deck = {}, []                     # deck: cameras to choose from, shuffled
        self.begin()
        self._ahead(None)                                   # so there's something to choose from when we come on

    def begin(self):
        """By itself, with some cameras to go through."""
        mine = self.favorites()
        self.mine, self.only = random.sample(mine, len(mine)), len(mine) > 2                  # one or two would soon be dull, so then there are others, too
        self.round = []                                     # the ones that have been up, and the one that is
        self.hand, self.trail, self.up = False, [self._top()], None                           # up: (the cameras that the knob goes through, which one's up)
        self.zoom, self.moved, self.told = None, time.time(), None                            # zoom: (from where, since when). told: (is it a favorite now?, since when)
        self.back = False                                   # was it a favorite that was up?

    def hands_on(self, by_hand):
        """Somebody who opened it gets the map to begin with."""
        if by_hand:
            self.begin()
            self.hand = True
            if self.favorites():
                self.trail[0].at = len(self.trail[0].stops)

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
            while True:
                v = out[-1]
                v.at = next(k for k, s in enumerate(v.stops) if n in v.inside[s])
                if v.alone() is not None:
                    break
                out.append(self._into(v, v.stops[v.at]))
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

    def _map(self, trail, age, t, zoom=None):
        """Both windows. age: seconds since the knob got to where it is. zoom: (the view it's coming from, how much of the way it's gone)."""
        view, deep = trail[-1], len(trail) - 1
        f, (x, y, w, h) = self.desk.copy(), MAP
        macui.window(f, *MAP, self._names(view.some)[0] if deep else "New York City")
        macui.window(f, *SIDE, "Traffic Cams")
        button, chosen = self._button(deep), view.at < len(view.stops)                      # or else the button is
        favorites = button == "Favorites" and not chosen
        some = view.inside[view.stops[view.at]] if chosen else self.favorites() if not deep else trail[-2].some
        self._beside(f, some, view.alone() is not None, button, not chosen, t, (view.at + 1, len(view.stops)) if view.few and len(view.stops) > 1 else None)
        f[y + macui.TITLE_H:y + macui.TITLE_H + DOTS, x + 1:x + 1 + DOTS] = self._between(zoom[0], view, zoom[1]) if zoom else self._still(view, 5 if view.few else 3 if deep > 1 else 1 + deep, age, t, favorites)
        return f

    def _dots(self, m, spots, r):
        """Cameras, black with a white edge so they're not mistaken for streets."""
        with pen(m) as d:
            for grow, ink in ((r + 1, 1), (r, 0)):
                for px, py in spots.tolist():
                    d.rectangle((px - grow, py - grow, px + grow, py + grow), ink)

    def _still(self, view, r, age, t, favorites):
        """The map, when it isn't zooming. r: how large the cameras are. favorites: only those."""
        m, chosen = citymap.draw(view.box, DOTS).copy(), view.at < len(view.stops)
        if not favorites:
            self._dots(m, view.on(self.places[view.some]), r)
        if view.few and chosen:
            px, py = view.on(self.places[[view.stops[view.at]]])[0].tolist()
            grow = 16 + 3 * np.sin(t * 5)
            with pen(m) as d:
                for r, ink in ((grow + 3, 1), (grow, 0), (grow - 4, 1), (6, 0)):
                    d.ellipse((px - r, py - r, px + r, py + r), ink)
        if view.few or favorites:
            with pen(m) as d:
                for n in set(self.favorites()) & set(view.some):
                    if not chosen or view.stops[view.at] != n:
                        px, py = view.on(self.places[[n]])[0].tolist()
                        for far, ink in ((15, 1), (11, 0)):
                            d.polygon([(px + far * k * np.sin(a), py - far * k * np.cos(a)) for a, k in zip(np.arange(10) * np.pi / 5, (1, .42) * 5)], ink)
        if not view.few:
            with pen(m) as d:
                for wide, ink in ((3, 1), (1, 0)):
                    for k in (DOTS // 3, DOTS * 2 // 3):
                        d.line((k, 0, k, DOTS), ink, wide); d.line((0, k, DOTS, k), ink, wide)
            if chosen:
                (row, col), wide = view.stops[view.at], DOTS // 3
                cell = m[row * wide + 2:(row + 1) * wide - 1, col * wide + 2:(col + 1) * wide - 1]
                if age % BLINK < BLACK:
                    cell ^= True
                else:                                       # its edge stays, so it's still the one
                    for edge, ink in ((5, True), (3, False)):
                        cell[:edge] = cell[-edge:] = cell[:, :edge] = cell[:, -edge:] = ink
        return m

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
        m = m[np.ix_(at(y, wide.box[1]), at(x, wide.box[0]))]
        self._dots(m, (self.places[wide.some] - (x, y)) * DOTS / size, 2)
        inner = (old if out else new).box                   # and the square itself, on its way to being all of it
        a, b, c = (inner[0] - x) * DOTS / size, (inner[1] - y) * DOTS / size, inner[2] * DOTS / size
        with pen(m) as d:
            d.rectangle((a - 2, b - 2, a + c + 2, b + c + 2), None, 1, 6); d.rectangle((a, b, a + c, b + c), None, 0, 2)
        return m

    def _beside(self, f, some, one, button, on, t, which=None):
        """The other window: how many cameras are there and where, or which one it is, with what it sees. button: what's on it. on: is that what the knob's at? which: (which one of them, of how many)"""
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
                big, rows = self._fitted(self.called[some[0]], w - 12, 96)
            else:
                top += large(d, middle, top, f"{len(some):,}", w - 20, (72, 48), 0, .5, style="bold") - 6
                words(d, middle, top, "favorite" + "s" * (len(some) != 1) if on and button == "Favorites" else "camera" + "s" * (len(some) != 1), font(24, "New York"), 0, .5)
                top += 38
                names = [] if on and button == "Favorites" else ["New York City"] if on and len(some) == len(self.ids) else self._names(some)
                rows = [r for k, name in enumerate(names) for r in wrapped(("and " if k else "") + name, big, w - 12)][:4]
            for r in rows:
                words(d, middle, top, r, big, 0, .5)
                top += big.line
            hint = self.hand and button == "Zoom Out" and not on and len(rows) < (3 if one else 5)
            if which and one:
                words(d, middle, y + h - (94 if hint else 70), f"{which[0]} of {which[1]}", font(18, "New York"), 0, .5)
            if hint:                                        # it reads on into the button
                words(d, middle, y + h - 70, "Hold the knob to", font(18, "New York"), 0, .5)
            if button:
                bx, by, bw, bh = x + 14, y + h - 44, w - 28, 34
                d.rounded_rectangle((bx, by, bx + bw, by + bh), 9, int(not on), 0, 2)
                words(d, middle, by + 3, button, font(24), int(on), .5)

    def _title(self, n):
        """A window's title: which camera, and whose."""
        name, whose = self.called[n], ", from NYC DOT"
        while font(12).getlength(name + whose) > 350:
            name = name.removesuffix("\u2026")[:-1].rstrip() + "\u2026"
        return name + whose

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
        dots, none = self.own.look(self.ids[n], w, h)
        return corner.snow(w, h, int(t * FPS), "Out to be cleaned" if none else "One moment\u2026") if dots is None else dots

    def _seen(self, n, age, t):
        """What one of them sees, large. Its name goes away after a while, since it's in front of the street."""
        f, (x, y, w, h) = self.desk.copy(), LARGE
        macui.window(f, *LARGE, self._title(n))
        f[y + macui.TITLE_H:y + macui.TITLE_H + SEEN[1], x + 1:x + 1 + SEEN[0]] = self._picture(n, *SEEN, t)
        mine = self.ids[n] in prefs.get(self.name, "favorites", [])
        if self.told and time.time() - self.told[1] < 2.5:
            return macui.notice(f, STAR, "Added to Favorites" if self.told[0] else "Not a favorite now", "Look for the button on the city map." if self.told[0] and len(self.favorites()) < 2 else "")
        if age < SIGN:
            big, name = font(24, "New York", "bold"), self.called[n]
            rows = [name]
            if big.getlength(name) > 440 - 60 * mine:       # the street, and under it the corner
                rows = re.sub(" (at|between) ", r"\n\1 ", name, count=1).split("\n")
                big = big if max(map(big.getlength, rows)) <= 440 - 60 * mine else font(18, "New York", "bold")
            under = "Hold the knob to make it a favorite" if self.hand and not mine else self.hoods[n][0]
            small = font(18, "New York")
            bw = max([int(big.getlength(r)) for r in rows] + [int(small.getlength(under))]) + 40 + 60 * mine
            bh = len(rows) * big.line + 16 + small.line
            bx, by = (W - bw) // 2, H - 10 - bh
            with pen(f) as d:
                macui.alert(d, bw, bh, bx, by)
                for k, r in enumerate(rows):
                    words(d, bx + (bw + 50 * mine) // 2, by + 7 + k * big.line, r, big, 0, .5)
                words(d, bx + (bw + 50 * mine) // 2, by + 7 + len(rows) * big.line, under, small, 0, .5)
            if mine:
                star = art.bigger(STAR, 2)
                art.stamp(f, star, bx + 16, by + (bh - star[0].shape[0]) // 2)
        return f

    # -- by itself ------------------------------------------------------------------

    def _next(self):
        """Another one: a favorite, or the best of the first few in the deck."""
        if self.only and len(self.round) >= len(self.mine):
            return self.round[-len(self.mine)]              # round again
        if len(self.round) < len(self.mine):
            return self.mine[len(self.round)]
        some = self._few()
        best = max(some, key=lambda n: (self.own.worth(self.ids[n]), -some.index(n)))
        self.deck = [n for n in self.deck if n not in some]
        return best

    def _few(self):
        """The ones at the top of the deck."""
        if len(self.deck) < CHOICE:
            self.deck += random.sample(range(len(self.ids)), len(self.ids))
        mine = set(self.favorites())
        return list(dict.fromkeys(n for n in self.deck if n not in mine))[:CHOICE] or [0]

    def _ahead(self, n):
        """Have the pictures fetched: that one's, and the ones that may be next."""
        if not self.sample:
            soon = [self.ids[k] for k in (self.mine[len(self.round):] or ([] if self.only else self._few()))[:CHOICE]]
            self.own.ask(self.ids[n] if n is not None else soon[0], soon)

    def _script(self, i):
        """(which camera, how deep in the map on the way to it or None if it's up, for how long)"""
        k, t = divmod(i / FPS, EACH)
        while len(self.round) <= k:
            self.round.append(self._next())
        n = self.round[int(k)]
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
        self._ahead(n)                                      # so it's there when we are
        if deep is None:
            return self._seen(n, age, t)
        trail = self._way(n)[:deep + 1]
        return self._map(trail, max(age - ZOOM * bool(deep), 0), t, (trail[-2], age / ZOOM) if deep and age < ZOOM else None)

    box = MAP

    # -- by hand --------------------------------------------------------------------

    @property
    def hands(self):
        """Seconds that this stays on after the last touch."""
        return WATCH if self.up else PICK

    def _by_hand(self, t):
        now = time.time()
        self.box = LARGE if self.up else MAP
        view = self.trail[-1]
        near = self.up or (view.stops, min(view.at, len(view.stops) - 1)) if self.up or view.few else ([v] if (v := view.alone()) is not None else [], 0)
        if near[0] and not self.sample:                     # the one the knob's at, and then the ones on either side, farther and farther
            some, k = near
            turns = sorted(range(1, len(some)), key=lambda j: min(j, len(some) - j))[:AHEAD]
            self.own.ask(self.ids[some[k]], [self.ids[some[(k + j) % len(some)]] for j in turns])
        if self.up:
            some, k = self.up
            return self._seen(some[k], now - self.moved, t)
        zoom = self.zoom and (now - self.zoom[1]) / ZOOM
        if self.zoom and zoom >= 1:
            self.zoom = None
        return self._map(self.trail, max(now - self.moved, 0), t, (self.zoom[0], max(zoom, 0)) if self.zoom else None)

    def _take(self):
        """The first touch, while it's going by itself: from here on it's theirs, at whatever's up."""
        if self.hand:
            return
        n, deep = getattr(self, "playing", None) or self._script(0)[:2]
        way = self._way(n)
        self.hand, self.trails = True, {}                   # the views are the knob's now, so the next round gets its own
        self.trail = way if deep is None else way[:deep + 1]
        while deep is None and len(self.round) < MANY:      # for the knob to go on to
            self.round.append(self._next())
        some = list(dict.fromkeys(self.round))
        self.up = (some, some.index(n)) if deep is None else None
        self.back = False

    def _look(self, some, k):
        self.up, self.moved, self.told = (some, k), time.time(), None

    def _go(self, trail):
        """To another view, with the map growing or shrinking on the way."""
        self.zoom, self.trail, self.moved = (self.trail[-1], time.time()), trail, time.time() + ZOOM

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
            if (n := view.alone()) is None:
                return self._go([*self.trail, self._into(view, view.stops[view.at])])
            some = view.stops if view.few else [view.some[k] for k in nearest(self.places[view.some])]                       # the only one in its square, so the knob goes on to the ones around
            return self._look(list(some), some.index(n))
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
