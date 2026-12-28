"""Clinton & Grand, as a Macintosh application: the corner live, from a neighbor's camera, and who turns there where they mustn't.

The camera and the counts are Traffi's, by SKC Future Industries, who ask for credit, so it's on the screen. The boxes round the cars are theirs too: a crossed one
is an illegal turn. The video's fetched only while this is on. On the figures, a click shows more of them. Holding the knob brings up a check box for only the video, as wide
as the screen, and nothing else. That's the only way to have it that large."""
import collections
import datetime as dt
import functools
import threading
import time

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import art
import feeds
import icons
import macui
import prefs
from paint import large, pen, words
from scenes.slides import Slides
from screen import H, W, bayer, font

FPS = 12                                                    # as the data service sends it
WIDE, TALL = 432, 240                                       # the camera's picture. All of it is shown, a dot for a dot
VIDEO = (W - WIDE - 2) // 2, 22, WIDE + 2, TALL + 20        # its window
SIGN = 38, 288, 436, 50                                     # and the figures under it
BOX = 0, 20, W - 1, H - 21                                  # the window of the other pages
QUIET = 5                                                   # seconds after the last look that we stop fetching
HELD = 8                                                    # seconds a picture may stand still before we say it's gone
FULL = 100                                                  # pictures waiting, above which it plays a little faster
DAYS = "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"


def gray(shots):
    """Pictures in color as grays, 0 to 255. What's drawn on them in bright colors is made white: red would be too dark to see."""
    high, low = shots.max(-1), shots.min(-1)
    out = (shots @ np.array([.299, .587, .114], np.float32)).astype(np.uint8)
    out[(high > 185) & (low < 85)] = 255
    return out


class Camera:
    """The video, a few seconds behind, for as long as somebody asks for it."""

    def __init__(self):
        self.lock, self.reel, self.thread = threading.Lock(), collections.deque(), None
        self.asked = self.due = self.moved = 0
        self.shot, self.number, self.looks = None, 0, {}    # the picture that's up, and how it looks at each size: {(w, h): (number, dots, grays, levels)}

    def _run(self):
        last = None
        while time.monotonic() - self.asked < QUIET:
            wait = 1
            try:
                names = feeds.corner_pieces()
                for name in names[names.index(last) + 1:] if last in names else names[-2:]:
                    shots = gray(feeds.corner_piece(name))
                    with self.lock:
                        if len(self.reel) > 2 * FULL:       # nobody's been taking them
                            self.reel.clear()
                        self.reel.extend(shots)
                    last = name
            except (OSError, ValueError, KeyError) as e:
                print(f"corner: no picture: {e}", flush=True)
                wait = 3
            time.sleep(wait)
        with self.lock:
            self.reel.clear()
            self.shot = None

    def ask(self):
        """Somebody's looking, or about to."""
        self.asked = time.monotonic()
        if feeds.can_ask() and not (self.thread and self.thread.is_alive()):
            self.thread = threading.Thread(target=self._run, daemon=True, name="corner")
            self.thread.start()

    def picture(self, w, h):
        """What the camera sees, that large, in dots. None if there's nothing."""
        self.ask()
        now = time.monotonic()
        with self.lock:
            if self.reel and now >= self.due:
                self.shot = self.reel.popleft()
                self.number += 1
                if len(self.reel) > FULL and self.number % 12 == 0:
                    self.reel.popleft()
                self.moved, self.due = now, max(self.due + 1 / FPS, now - .1)
            shot, number = self.shot, self.number
        if shot is None or now - self.moved > HELD:
            return None
        return self.develop(shot, number, w, h)

    def develop(self, shot, number, w, h):
        """Dots for one picture. What's hardly changed stays as it was, or the street would shimmer."""
        was, dots, held, levels = self.looks.get((w, h), (None, None, None, None))
        if was == number:
            return dots
        im = Image.fromarray(shot)
        im = (im if im.size == (w, h) else im.resize((w, h), Image.Resampling.BICUBIC)).filter(ImageFilter.UnsharpMask(2, 150, 2))
        a = np.asarray(im, np.float32)
        now = np.array([*np.percentile(a[::4, ::4], (3, 50, 98.5))])                      # black, the middle, white: night and day are very different
        levels = now if levels is None or was is None or number - was > 3 * FPS else levels + (now - levels) * .05
        held = a if held is None else np.where(np.abs(a - held) > 14, a, held + (a - held) * .04)
        lo, mid, hi = levels
        v = np.clip((held - lo) / max(hi - lo, 30), 0, 1)
        m = min(max((mid - lo) / max(hi - lo, 30), .04), .9)
        v = v ** (np.log(.36) / np.log(m)) if m < .36 else v                             # a dark street a little lighter
        dots = bayer(np.clip((v - .5) * 1.25 + .5, 0, 1))
        self.looks[w, h] = number, dots, held, levels
        return dots


camera = Camera()                                           # one for every copy of the app


@functools.lru_cache(None)
def _street():
    """The corner made up, for when there's no camera: two streets and their crosswalks."""
    y, x = np.mgrid[:TALL, :WIDE].astype(np.float32)
    a, b = x * .45 + y, y - x * .5                          # along one street, and along the other
    f = np.full(y.shape, 60, np.float32)
    grand, clinton = np.abs(b + 5) < 62, np.abs(a - 205) < 62
    f[~grand & ~clinton] = 120
    for near, along, across in ((np.abs(np.abs(b + 5) - 72) < 10, a, clinton), (np.abs(np.abs(a - 205) - 72) < 10, b, grand)):
        f[near & across & (along % 14 < 7)] = 235
    return f


def made_up(t):
    """The picture from that corner at t."""
    f = _street().copy()
    for k, (speed, late) in enumerate(((62, 0), (48, 3), (70, 5))):
        x = ((t + late) * speed) % 520 - 45
        y = x * .5 + 88 - k * 22
        f[int(max(y, 0)):int(max(y + 24, 0)), int(max(x, 0)):int(max(x + 46, 0))] = 255
        f[int(max(y + 2, 0)):int(max(y + 22, 0)), int(max(x + 2, 0)):int(max(x + 44, 0))] = (30, 170, 90)[k]
    return f.astype(np.uint8)


def snow(w, h, n, says):
    """No picture: a television's snow, and why, in words. n: which picture this is, as they're all different."""
    f = (np.random.default_rng(n).random((h // 2 + 1, w // 2 + 1)) < .3).repeat(2, 0).repeat(2, 1)[:h, :w]
    big = font(24, "New York") if w > 300 else font(18, "New York")
    wide = int(big.getlength(says))
    x, y = (w - wide) // 2, h // 2 - 20
    f[y - 6:y + 38, max(x - 14, 0):x + wide + 14] = False
    g = np.zeros((h, w), bool)
    im = Image.fromarray(g)
    d = ImageDraw.Draw(im)
    d.fontmode = "1"
    words(d, x, y + (32 - big.line) // 2, says, big)
    return f | np.asarray(im)


@functools.lru_cache(None)
def sign(size, left=False):
    """No right turn, or no left turn: (picture, mask). White, with a black edge."""
    n = size * 4
    im = Image.new("L", (n, n), 255)
    d = ImageDraw.Draw(im)
    s = lambda *p: tuple(round(v * n) for v in p)
    d.ellipse(s(.02, .02, .975, .975), 0); d.ellipse(s(.11, .11, .885, .885), 255)
    d.line(s(.47, .82, .47, .3), 0, round(.1 * n)); d.line(s(.42, .34, .64, .34), 0, round(.1 * n))            # the arrow turns above the slash
    d.polygon(s(.62, .2, .62, .48, .81, .34), 0)
    d.line(s(.17, .17, .83, .83), 255, round(.13 * n)); d.line(s(.15, .15, .85, .85), 0, round(.075 * n))
    out = np.asarray(im.resize((size, size), Image.Resampling.BOX)) > 127
    y, x = np.mgrid[:size, :size]
    return out[:, ::-1] if left else out, (x - (size - 1) / 2) ** 2 + (y - (size - 1) / 2) ** 2 <= (size / 2) ** 2


CAR = art._from_text(["    XXXXXXXX     ", "   XX..X...XX    ", "  XX...X....XX   ", " XXXXXXXXXXXXXXX ", "XXXXXXXXXXXXXXXXX", "XXXXXXXXXXXXXXXXX", " XX..XXXXXXX..XX ", "   XX       XX   "])


def between(hour):
    """That hour: "3-4 PM"."""
    a, b = (f"{h % 12 or 12}" for h in (hour, hour + 1))
    return f"{a}-{b} {'AM' if hour < 12 else 'PM'}" if hour % 12 != 11 else f"{a} {'AM' if hour < 12 else 'PM'}-{b}"


def clock(hour):
    return "noon" if hour == 12 else "midnight" if hour == 0 else f"{hour % 12 or 12} {'AM' if hour < 12 else 'PM'}"


class Corner(Slides):
    name, fps = "corner", FPS
    uses = needs = "corner",
    box, enter, title = VIDEO, "wipe", "Clinton & Grand"
    loading = "Looking out of the window\u2026", art.bigger(icons.NO_TURN)
    short_for = 14
    MENUS = "File", "Edit", "Stop", "Go", "Honk"

    def __init__(self, sample=False, when=None):
        self.d, self.now, _ = feeds.facts("corner", sample)
        self.sample, self.own = sample, Camera() if sample else camera
        if not sample:
            self.own.ask()                                  # so it's there when we come on
        self.begin()

    def settings(self):
        return [prefs.Check("full", "Full Screen Video Only", False)]

    def begin(self):
        """In the way that somebody wants it."""
        only = self.settings()[0].now(self.name)
        self.lay_out([(self._full, 30)] if only else [(self._live, 26), (self._alert, 8), (self._hours, 9)])
        self.flat, self.box = only, None if only else VIDEO
        self.__dict__.pop("_extras", None)                  # what tour.py found out about it, before

    chosen = begin

    # -- the camera ---------------------------------------------------------------

    def _picture(self, w, h, t):
        dots = self.own.develop(made_up(t), int(t * FPS), w, h) if self.sample else self.own.picture(w, h)
        if dots is not None:
            return dots
        return snow(w, h, int(t * FPS), "Looking out of the window\u2026")

    @functools.cached_property
    def _window(self):
        f, (x, y, w, h) = macui.desktop(self.MENUS), SIGN
        f[macui.MENU_H:] = np.indices((H - macui.MENU_H, W)).sum(0) % 2 == 0           # only crumbs of the icons would show
        macui.round_corners(f)
        macui.window(f, *VIDEO, self.title + ", from Traffi")
        with pen(f) as d:
            d.line((x + 2, y + h, x + w, y + h, x + w, y + 2), 0)
            d.rectangle((x, y, x + w - 1, y + h - 1), 1, 0)
        art.stamp(f, sign(42), x + 6, y + 4)
        return f

    def _live(self, t):
        f, n, self.box = self._window.copy(), self.d["illegal"], VIDEO                 # box: whose close box is clicked when we go
        x, y = VIDEO[0] + 1, VIDEO[1] + macui.TITLE_H
        f[y:y + TALL, x:x + WIDE] = self._picture(WIDE, TALL, t)
        says = f"{n:,} illegal turn{'s' * (n != 1)}", "in the last 24 hours", self._share()
        with pen(f) as d:
            large(d, SIGN[0] + 60, SIGN[1] + 5, says[int(t / 5) % 3], SIGN[2] - 70, (36, 24), 0, style="bold")
        return f

    def _share(self):
        d = self.d
        return f"1 in {round(d['vehicles'] / d['illegal']):,} drivers" if d["illegal"] else f"out of {d['vehicles']:,} cars"

    # -- the figures ----------------------------------------------------------------

    def _alert(self, t):
        f, n = macui.desktop(self.MENUS, open="corner"), self.d["illegal"]
        x, y, w, h = 26, 46, 460, 268
        f[y:y + h, x:x + w] = True
        with pen(f) as d:
            macui.alert(d, w, h, x, y)
            rows = (self._share(), "turned where", "it\u2019s not allowed.") if n else ("Nobody turned", "where it\u2019s not", "allowed.")
            for k, row in enumerate(rows):
                large(d, x + 96, y + 18 + k * 46, row, w - 112, (36, 24), 0, style="bold" if not k else "")
            words(d, x + 18, y + 176, "In the last 24 hours. Counted by", font(18, "New York"), 0)
            words(d, x + 18, y + 200, "Traffi, from SKC Future Industries.", font(18, "New York"), 0)
            macui.button(d, x + w - 98, y + h - 34, 78, "OK")
        art.stamp(f, art.bigger(art.original("remark")), x + 18, y + 24)
        return f

    def _hours(self, t):
        """A car for every illegal turn, piled up by the hour."""
        f, self.box = macui.desktop(self.MENUS, open="corner"), BOX
        hours, ground = self.d["hours"], H - 32
        most = max([q["illegal"] for q in hours] or [0])
        each = max(int(np.ceil(most / 25)), 1)              # as many as there's room for
        macui.window(f, *BOX, "The Last 24 Hours" if each == 1 else f"The Last 24 Hours: a Car Is {each} Turns")
        step = (W - 20) // max(len(hours), 1)
        tall = CAR[0].shape[0] + 1
        with pen(f) as d:
            large(d, W // 2, 42, "Illegal turns, by the hour", W - 24, (24,), 0, .5, style="bold")
            d.line((6, ground, W - 8, ground), 0)
            for k, q in enumerate(hours):
                hour = dt.datetime.fromtimestamp(q["time"]).hour
                if hour % 6 == 0:
                    x = 10 + k * step + step // 2
                    d.line((x, ground, x, ground + 4), 0)
                    wide = font(18, "New York").getlength(clock(hour))
                    words(d, min(max(x - wide / 2, 6), W - 10 - wide), ground + 5, clock(hour), font(18, "New York"), 0)
        for k, q in enumerate(hours):
            many = int(np.ceil(q["illegal"] / each))
            for n in range(min(many, int(max(t - k * .05, 0) * 16))):
                art.stamp(f, CAR, 10 + k * step + (step - CAR[0].shape[1]) // 2, ground - (n + 1) * tall)
        return f

    # -- a click ------------------------------------------------------------------

    def has_more(self, n):
        return n > 0

    def more(self, n, age):
        return (lambda: None, self._month, self._week)[n]()

    def _full(self, t):
        """All of the camera's picture, as wide as the screen."""
        f, h = np.zeros((H, W), bool), round(W * TALL / WIDE)
        f[(H - h) // 2:(H - h) // 2 + h] = self._picture(W, h, t)
        macui.caption(f, "Traffi, by SKC Future Industries", 8, H - 21)
        return f

    def _month(self):
        f, turns = macui.desktop(self.MENUS, open="corner"), self.d["month"]["turns"]
        macui.window(f, *BOX, "The Last 30 Days")
        with pen(f) as d:
            for x, much, where in ((W // 4, turns["right"], "went right"), (W * 3 // 4, turns["left"], "went left")):
                large(d, x, 174, f"{much:,}", W // 2 - 20, (72, 48, 36), 0, .5, style="bold")
                words(d, x, 252, where, font(24, "New York"), 0, .5)
            u = turns["u"]
            words(d, W // 2, 296, f"and {u or 'nobody'} made a U-turn" if u < 2 else f"and {u:,} made U-turns", font(24, "New York"), 0, .5)
        art.stamp(f, sign(112), W // 4 - 56, 54); art.stamp(f, sign(112, True), W * 3 // 4 - 56, 54)
        return f

    def _week(self):
        """When it's worst: a square for every hour of the week."""
        f, week = macui.desktop(self.MENUS, open="corner"), np.array(self.d["week"])
        macui.window(f, *BOX, "The Usual Week")
        day, hour = np.unravel_index(week.argmax(), week.shape)
        x0, y0, dx, dy = 40, 94, 19, 30
        with pen(f) as d:
            large(d, W // 2, 44, f"Worst: {DAYS[day]}, {between(int(hour))}", W - 24, (36, 24), 0, .5, style="bold")
            for row in range(7):
                words(d, 14, y0 + row * dy + 3, DAYS[row][0], font(18, "New York"), 0)
                for col in range(24):
                    k = (week[row, col] / max(week.max(), 1)) ** .5
                    cx, cy, rx, ry = x0 + col * dx + dx // 2, y0 + row * dy + dy // 2, round(k * (dx - 3) / 2), round(k * (dy - 4) / 2)
                    if rx:
                        d.rectangle((cx - rx, cy - ry, cx + rx, cy + ry), 0)
            for col in (0, 6, 12, 18):
                words(d, x0 + col * dx, y0 + 7 * dy + 6, clock(col), font(18, "New York"), 0)
        return f
