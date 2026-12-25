"""Citi Bikes around the corner, as a Macintosh application: every dock there, with a bike in it or without, and the nearest other stations, one at a time.

The docks are drawn end on: a thin bike, a fat one for electric, or just the stub of an empty dock. Somebody rides by with the dogcow, out along the
bottom of the desktop and home along the top of a window, and a pair of eyes watches them go."""
import functools

import numpy as np

import art
import feeds
import icons
import macui
from paint import black, large, pattern, pen, plain, words
from screen import H, W, font

FPS, SECONDS = 15, 20
WALK = 26                                                   # minutes on foot per mile as the crow flies: 3 mph, and round the corners
MAIN, EYES, NEAR = (6, 24, 352, 142), (368, 24, 138, 142), (6, 180, 500, 98)
RACK = 160                                                  # the ground under the docks
MOST = 5                                                    # stations nearby
RIDES = (.5, 80, 1, H - 3, False), (10.5, 110, -1, NEAR[1], True)                    # when, pixels a second, which way, along what, and is it electric?
LONG = 150                                                  # pixels from the front wheel to the end of the dogcow's tail


def _parked(d, x, wide, electric):
    """A bike in its dock, seen from behind. wide: how much room it has."""
    m = x + wide // 2
    d.line((m - 2, RACK - 21, m + 2, RACK - 21), 0)         # handlebars
    d.line((m, RACK - 21, m, RACK - 1), 0)
    if electric:
        d.rectangle((m - 1, RACK - 17, m + 1, RACK - 2), 0)


def _rider(d, x, y, turned, electric):
    """Somebody riding to the right. x: the back wheel. y: the ground. turned: how far the wheels have, in radians."""
    r = 11
    back, front, crank = (x, y - r), (x + 34, y - r), (x + 15, y - r)
    for cx, cy in (back, front):
        d.ellipse((cx - r, cy - r, cx + r, cy + r), 0, 1)
        for k in range(3):
            a = turned + k * np.pi / 3
            d.line((cx - (r - 1) * np.cos(a), cy - (r - 1) * np.sin(a), cx + (r - 1) * np.cos(a), cy + (r - 1) * np.sin(a)), 1)
    seat, bars = (x + 9, y - 30), (x + 29, y - 33)
    d.line((*back, x + 11, y - 24, x + 30, y - 25, *crank, *back), 1, 2)
    d.line((*crank, *seat), 1, 2); d.line((*front, *bars), 1, 2); d.line((seat[0] - 4, seat[1], seat[0] + 4, seat[1]), 1, 2)
    if electric:
        d.rectangle((x + 14, y - 23, x + 22, y - 18), 1)
    for a in (turned / 2, turned / 2 + np.pi):          # legs. On an electric one they hardly move
        a = a / 3 if electric else a
        foot = crank[0] + 5 * np.cos(a), crank[1] + 5 * np.sin(a)
        knee = (seat[0] + foot[0]) / 2 + 7, (seat[1] + foot[1]) / 2 - 3
        d.line((*seat, *knee, *foot, foot[0] + 4, foot[1]), 1, 2)
    neck = x + 18, y - 47
    d.line((*seat, *neck), 1, 5); d.line((neck[0], neck[1] + 3, x + 24, y - 38, *bars), 1, 2)
    d.ellipse((neck[0] - 2, neck[1] - 10, neck[0] + 7, neck[1] - 1), 0, 1)
    d.pieslice((neck[0] - 4, neck[1] - 13, neck[0] + 8, neck[1] - 1), 180, 360, 1)      # a helmet


@functools.lru_cache(200)
def _outing(turned, hop, electric, way):
    """Somebody on a bike with the dogcow behind, going right (1) or left (-1), as a picture: black, with a white edge so it shows on anything."""
    f, x, ground = black(), 84, 80
    with pen(f) as d:
        _rider(d, x, ground - 2, turned * .2, electric)
    ink = f[:ground, :LONG]
    solid = np.zeros_like(ink)
    y, across = np.mgrid[:ground, :LONG]
    for cx, cy, r in ((x, ground - 13, 11), (x + 34, ground - 13, 11), (x + 20, ground - 54, 6)):                 # white inside the wheels, and a face
        solid |= (across - cx) ** 2 + (y - cy) ** 2 <= r * r
    p = np.pad(ink | solid, 2)
    fat = sum(p[2 + a:p.shape[0] - 2 + a, 2 + b:p.shape[1] - 2 + b] for a in (-2, 0, 2) for b in (-2, 0, 2)) + ink > 0
    pic, mask = ~ink, fat | solid
    dog, dogs = (q[:, ::-1] for q in art.cairo("z", 2))     # Kare's looks to the left, so this one's turned round
    h, w = dog.shape
    at = np.s_[ground - h - 4 * hop:ground - 4 * hop, 6:6 + w]
    p = np.pad(dogs, 2)
    edge = sum(p[2 + a:p.shape[0] - 2 + a, 2 + b:p.shape[1] - 2 + b] for a in (-1, 0, 1) for b in (-1, 0, 1)) > 0
    pic[at][dogs], mask[at] = dog[dogs], mask[at] | edge
    return (pic, mask) if way > 0 else (pic[:, ::-1], mask[:, ::-1])


def _where(t):
    """(the left end of the outing, its ride) if they're out at that time, or None."""
    for ride in RIDES:
        start, speed, way, *_ = ride
        gone = (t % SECONDS - start) * speed
        if 0 < gone < W + LONG:
            return round(gone - LONG if way > 0 else W - gone), ride
    return None


class CitiBike:
    name, fps, seconds, frames = "citibike", FPS, SECONDS, FPS * SECONDS
    uses = needs = "citibike",
    nothing = "Citi Bike isn't answering. Take a walk."
    box, enter, title = MAIN, "wipe", "Citi Bike"
    loading = "Looking for a helmet\u2026", art.bigger(icons.BIKE)

    def __init__(self, sample=False, when=None):
        self.now = feeds.facts("citibike", sample)[0]
        self.near = (self.now.get("nearby") or [])[:MOST]
        page = self._page()
        self.pages = [self._nearby(page.copy(), n) for n in range(len(self.near))] or [page]

    def _page(self):
        f, b = macui.desktop(("File", "Edit", "Ride", "Helmet", "Bell")), self.now
        f[macui.MENU_H:, 5:-5] = pattern(.5)[macui.MENU_H:, 5:-5]                    # an application of its own, so no icons behind it
        x, y, w, h = MAIN
        name = plain(b.get("name") or "Citi Bike")
        macui.window(f, *MAIN, name if len(name) <= 36 else name[:35].rstrip() + "\u2026")
        macui.window(f, *EYES, "Eyes")
        with pen(f) as d:
            for k, (much, what) in enumerate(((b["bikes"] - b["electric"], "Pedal"), (b["electric"], "Electric"), (b["docks"], "Docks"))):
                middle = x + 60 + k * 116
                if not much:                                # none: inside out, so you notice
                    d.rectangle((middle - 50, y + 22, middle + 50, y + 102), 0)
                words(d, middle, y + 18, max(much, 0), font(48, "New York", "bold"), int(not much), .5)
                words(d, middle, y + 72, what, font(24, "New York"), int(not much), .5)
            # The docks, in the order: pedal, electric, empty
            every = [0] * max(b["bikes"] - b["electric"], 0) + [1] * b["electric"] + [2] * b["docks"]
            room = w - 16
            wide = min(max(room // max(len(every), 1), 5), 12)
            left = x + (w - wide * min(len(every), room // wide)) // 2
            for k, kind in enumerate(every[:room // wide]):
                if kind < 2:
                    _parked(d, left + k * wide, wide, kind)
                d.rectangle((left + k * wide + wide // 2 - 1, RACK - 4, left + k * wide + wide // 2 + 1, RACK), 0)
            d.line((x + 1, RACK + 1, x + w - 2, RACK + 1), 0)
        return f

    def _nearby(self, f, n):
        """The window with another station in it."""
        x, y, w, h = NEAR
        s = self.near[n]
        macui.window(f, *NEAR, "If Not, Try")
        macui.scroll_bar_down(f, x + w - macui.SCROLL_H, y + macui.TITLE_H - 1, h - macui.TITLE_H + 1, n / max(len(self.near) - 1, 1))
        of = lambda many, what: f"{many or 'no'} {what}{'s' * (many != 1)}"
        with pen(f) as d:
            large(d, x + 12, y + 22, s["name"], w - 40, (24, 18), 0, style="bold")
            large(d, x + 12, y + 56, f"{max(round(s['miles'] * WALK), 1)} min walk, {of(s['bikes'], 'bike')}, {of(s['docks'], 'dock')}", w - 40, (24, 18), 0)
        return f

    def _eyes(self, d, t, out):
        """They watch whoever's going by. With nobody there they look ahead, and blink."""
        x, y, w, h = EYES
        if out:
            left, (_, _, way, ground, _) = out
            seen = left + (104 if way > 0 else LONG - 104), ground - 40             # the rider, or the dogcow once the rider's gone
            if not -10 < seen[0] < W + 10:
                seen = left + (32 if way > 0 else LONG - 32), ground - 20
        for cx in (x + 37, x + w - 38):
            cy, rx, ry = y + macui.TITLE_H + (h - macui.TITLE_H) // 2, 27, 50
            d.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), 0)
            if not out and t % 3.4 > 3.2:
                continue
            d.ellipse((cx - rx + 6, cy - ry + 6, cx + rx - 6, cy + ry - 6), 1)
            px, py = cx, cy
            if out:
                dx, dy = seen[0] - cx, seen[1] - cy
                k = min(1 / max(np.hypot(dx / (rx - 14), dy / (ry - 18)), 1e-6), 1)
                px, py = cx + dx * k, cy + dy * k
            d.ellipse((px - 6, py - 9, px + 6, py + 9), 0)

    def _draw(self, n, t):
        f, out = self.pages[n].copy(), _where(t)
        with pen(f) as d:
            self._eyes(d, t, out)
        if out:
            left, (_, speed, way, ground, electric) = out
            pic = _outing(round((t % SECONDS) * speed / 11 / .2) % 63, int(t * 5) % 2, electric, way)
            art.stamp(f, pic, left, ground - pic[0].shape[0])
        return f

    def frame(self, i):
        t = i / FPS
        return self._draw(int(t / SECONDS * len(self.pages)) % len(self.pages), t)

    # -- by hand ----------------------------------------------------------------

    paged = flat = True

    def stops(self):
        return len(self.near)

    def first_stop(self, i):
        return i * len(self.pages) // self.frames

    def pick(self, n, opened, t, age):
        return self._draw(n, t + RIDES[0][0])
