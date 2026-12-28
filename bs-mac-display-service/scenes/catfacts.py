"""Cat Facts: a photograph of a cat, a fact about cats, and a cat, which has the run of the Macintosh. It walks on the windows and does as it likes with the pointer, the scroll bar and the Trash.

One fact at a time, and one thing that the cat does. The right knob goes from fact to fact, and a press gets the cat to do something else.
The facts and the photographs are in the data service, in data/catfacts.txt and data/cats. The cat is kitty.py.

Something it does is a function of the stage and the time. It says how the furniture stands, and returns what draws the cat."""
import functools
import math
import random
import time

import numpy as np
from PIL import Image, ImageOps

import art
import feeds
import icons
import kitty
import macui
from paint import black, pen, words, wrapped
from screen import H, W, atkinson, bayer, font

FPS = 20
PHOTO, ZOOM, ACT = 4.2, .4, 11.                             # seconds: the photograph, a window opening, and what the cat does
TOP, LEFT, WIDE, TALL = 98, 8, 494, 236                     # the fact's window. The cat walks on top of it
BAR = LEFT + WIDE - macui.SCROLL_H                          # its scroll bar
ROOM, ROWS = 452, 5                                         # for the words, at 36 points
STEP = 52                                                   # how far it gets in one turn of its legs


class Deck:
    """Everything once before anything comes again."""

    def __init__(self):
        self.left, self.last = [], None

    def deal(self, some):
        self.left = [x for x in self.left if x in some]
        if not self.left:
            self.left = random.sample(list(some), len(some))
            if len(some) > 1 and self.left[-1] == self.last:
                self.left.reverse()
        self.last = self.left.pop()
        return self.last


class Stage:
    """How everything stands while the cat's at it."""

    def __init__(self, coat, chance):
        self.coat, self.chance = coat, chance               # chance: 0 to 1, for doing it a little differently
        self.dx = self.dy = 0
        self.slope = 0.                                     # of the window, down to the right
        self.thumb, self.title, self.typed = .1, None, 0
        self.behind = lambda f: None                        # what's drawn before the window
        self.prints = 0

    def cat(self, f, x, pose, t=0., way=1, foot=TOP, **more):
        kitty.put(f, x, foot, pose, t, way, **dict(dict(coat=self.coat), **more))

    def walk(self, f, x, t, speed, way=1, foot=TOP, **more):
        self.cat(f, x, "walk", t, way, foot, **dict(dict(times=speed / STEP), **more))


def part(t, *lengths):
    """(which of them it is, seconds into it, how far through it)."""
    for n, long in enumerate(lengths):
        if t < long or n == len(lengths) - 1:
            return n, t, min(max(t / long, 0), 1)
        t -= long


def ease(k):
    k = min(max(k, 0), 1)
    return k * k * (3 - 2 * k)


# -- what it does --------------------------------------------------------------------------------


def stroll(s, t):
    """Along the top of the window, with a stop in the middle to wash."""
    stop = 170 + s.chance * 160
    n, u, _ = part(t, (stop + 60) / 90, 1., 2.8, .9, 9)
    if n == 0:
        return lambda f: s.walk(f, -60 + u * 90, u, 90, mood=kitty.blink(t))
    if n == 4:
        return lambda f: s.walk(f, stop + u * 120, u, 120)
    return lambda f: s.cat(f, stop, ("", "sit", "wash", "sit")[n], u, mood=kitty.blink(t), times=1.6 if n == 2 else .5)


def _pointer(f, x, y):
    art.stamp(f, _arrow(), round(x), round(y))


@functools.lru_cache(1)
def _arrow():
    return art.bigger(art.POINTER)


def mouse(s, t):
    """It hunts the arrow."""
    n, u, k = part(t, 2.2, 2., .55, .9, 1.3, .55, 9)
    jig = 5 * math.sin(t * 5), 4 * math.sin(t * 7.3)
    first, second = 330, 210                                # where the arrow is

    def draw(f):
        if n == 0:                                          # it's seen it
            _pointer(f, first + jig[0], 60 + jig[1])
            s.walk(f, -50 + 150 * ease(k), u, 80, mood="wide", eyes=(1, 0))
        elif n == 1:
            _pointer(f, first + jig[0], 60 + jig[1])
            s.cat(f, 100, "crouch", t, mood="wide", eyes=(1, 0), times=2.2)
        elif n == 2:
            s.cat(f, 100 + 190 * k, "leap", foot=TOP - 26 * math.sin(k * math.pi), mood="wide")
            _pointer(f, first + (430 - first) * ease(k * 2 - .8), 60)
        elif n == 3:                                        # missed. It meant to do that
            _pointer(f, 430 + jig[0], 56 + jig[1])
            s.cat(f, 290, "sit", u, mood="shut" if u > .4 else "wide")
        elif n == 4:                                        # the arrow goes past, to laugh
            _pointer(f, 430 - (430 - second) * ease(k), 50 + jig[1])
            s.cat(f, 290, "crouch", t, -1 if k > .55 else 1, mood="wide", eyes=(1 - 2 * k, -1), times=2.4)
        elif n == 5:
            _pointer(f, second, 56)
            s.cat(f, 290 - 70 * k, "leap", way=-1, foot=TOP - 22 * math.sin(k * math.pi), mood="wide")
        else:
            s.cat(f, 226, "back", u, -1, mood="happy" if u % 2.4 > 1.2 else "open", times=1.4)
            _pointer(f, 218 + 4 * math.sin(u * 9), 48 + 3 * math.cos(u * 9))
    return draw


def scroll(s, t):
    """It bats the scroll bar down, and it comes back up, and it bats it down."""
    n, u, _ = part(t, 1.5, 9.5)
    if n == 0:
        return lambda f: s.walk(f, 560 - 112 * u / 1.5, u, 75, -1)
    hit = u % 1.5
    low = min(hit * 3.2, 1) * .85 if hit < .75 else .85 * (1 - ease((hit - .75) / .6))
    s.thumb = low
    y = TOP + macui.TITLE_H + 24 + low * 40
    arm = (42, TOP - y) if hit < .4 else (34, 24 + 6 * math.sin(u * 9))
    return lambda f: s.cat(f, 450, "bat", u, mood="wide" if hit < .75 else "open", eyes=(1, 1), reach=arm)


def nap(s, t):
    """It finds the warmest part of the window."""
    spot = 150 + s.chance * 200
    n, u, _ = part(t, (spot + 50) / 95, 1.2, 9)
    if n == 0:
        return lambda f: s.walk(f, -50 + u * 95, u, 95)
    if n == 1:
        return lambda f: s.cat(f, spot, "loaf", u, mood="shut" if u > .5 else "open")
    s.title, s.dx = "Shhh", int(u * 10) % 2                 # it's purring

    def draw(f):
        s.cat(f, spot, "sleep", u, times=.3)
        for k in range(3):
            q = (u / 2.4 + k / 3) % 1
            if u / 2.4 + k / 3 > 1:
                with pen(f) as d:
                    size = 18 if q < .35 else 24 if q < .7 else 36
                    x, y = spot + 34 + 46 * q + 5 * math.sin(q * 9), TOP - 40 - 36 * q
                    _outlined(d, x, y, "Z", font(size, "New York", "bold"))
    return draw


def _outlined(d, x, y, what, f):
    for a in (-2, 0, 2):
        for b in (-2, 0, 2):
            words(d, x + a, y + b, what, f, 1, .5)
    words(d, x, y, what, f, 0, .5)


def shove(s, t):
    """It looks at you, and it pushes your things off."""
    n, u, _ = part(t, 1.9, 3.7, 1.1, 2.6, 9)
    names = [("floppy", "mac"), ("document", "watch"), ("application", "note")][int(s.chance * 2.99)]
    x0, x1 = 218, 350                                       # its things
    at = 162 if n < 2 else 162 + (x1 - x0) * ease(u / 1.1) if n == 2 else 162 + x1 - x0

    def thing(f, name, x, push, fall):
        ink, mask = _big(name)
        y = TOP - 60 + 420 * fall * fall
        if y < H:
            kitty.stamp(f, ink, mask, x + push + 20 * min(fall, 1), y)
    fell0, fell1 = max(t - 4.6, 0), max(t - 8.9, 0)
    s.dy = 3 if 0 < fell0 - .75 < .1 or 0 < fell1 - .75 < .1 else 0
    taps = (u // .8) if n == 1 else 0

    def draw(f):
        if n != 1:
            thing(f, names[0], x0, 9, fell0)
        else:
            thing(f, names[0], x0, 3 * min(taps, 3), fell0)
        thing(f, names[1], x1, 0 if n < 3 else 4 * min(u // .5, 2), fell1)
        if n == 0:
            s.walk(f, -50 + 212 * u / 1.9, u, 110)
        elif n == 2:
            s.walk(f, at, u, 120)
        elif n == 4:
            s.cat(f, at, "wash" if u > .8 else "sit", u, times=1.4)
        else:
            beat = u % (.8 if n == 1 else .5) / (.8 if n == 1 else .5)
            gone = fell0 if n == 1 else fell1
            if gone:                                        # it watches it go
                s.cat(f, at, "sit", mood="wide", eyes=(1, 1))
            else:
                s.cat(f, at, "bat", eyes=(0, 0) if beat < .5 else (1, 0), reach=(44 if beat > .6 else 28, 26 + 10 * (beat < .6)))
    return draw


@functools.lru_cache(12)
def _big(name):
    return art.bigger(art.original(name))


def yarn(s, t):
    """You can't leave a ball of yarn lying around."""
    n, u, k = part(t, 2.6, 1., .6, 9)
    ball = -20 + 440 * ease(k) if n == 0 else 420 - 90 * ease(k) if n == 1 else 330
    end = -20

    def draw(f):
        with pen(f) as d:
            pts = [(x, TOP - 2 - 1.5 * math.sin(x / 9) - (3 * abs(math.sin(x / 31)))) for x in range(end, int(max(ball, end + 8)), 4)]
            d.line(pts, 1, 5); d.line(pts, 0, 2)
        if n < 3:
            _yarn(f, ball, TOP - 17, ball / 17)
        if n == 0:
            s.walk(f, max(ball - 105, -60), t, 230, mood="wide", eyes=(1, 0))
        elif n == 1:
            s.cat(f, 240, "crouch", t, mood="wide", eyes=(1, 0), times=2.4)
        elif n == 2:
            s.cat(f, 240 + 70 * k, "leap", foot=TOP - 24 * math.sin(k * math.pi), mood="wide")
        else:
            s.cat(f, 310, "back", u, mood="happy" if u % 3 > 1.5 else "wide", times=1.7)
            _yarn(f, 314 + 5 * math.sin(u * 10), TOP - 50 - 4 * abs(math.sin(u * 5)), u * 5)
            with pen(f) as d:                               # and it's all around it
                pts = [(310 + 40 * math.sin(a * 1.3 + .4 * math.sin(u)), TOP - 18 + 15 * math.sin(a * 2.1)) for a in np.linspace(0, 9.5 * min(u / 2, 1) + .2, 90)]
                d.line(pts, 1, 4); d.line(pts, 0, 2)
    return draw


def _yarn(f, x, y, a):
    with pen(f) as d:
        d.ellipse((x - 17, y - 17, x + 17, y + 17), 1, 0, 2)
        for q in range(-2, 3):
            for turn, way in ((a, 1), (a + 1.1, -1)):
                c, z = math.cos(turn), math.sin(turn)
                pts = [(x + c * v - z * (q * 5.5 + way * v * v / 60), y + z * v + c * (q * 5.5 + way * v * v / 60)) for v in range(-13, 14, 3)]
                d.line([p for p in pts if math.hypot(p[0] - x, p[1] - y) < 15] or [(x, y)], 0, 1)


def peek(s, t):
    """A very large one, from behind. It's heard that there's an arrow."""
    up = ease(t / 1.4) * (1 - ease((t - 9.2) / .7))
    ax, ay = 256 + 190 * math.sin(t * 1.1), 44 + 14 * math.sin(t * 2.3)
    mood = "shut" if t % 2.9 < .13 else "wide" if 5.5 < t < 9.2 else "open"
    lift = 74 * up - 10 * (4.7 < t < 5.4) * math.sin((t - 4.7) / .7 * math.pi)

    def behind(f):
        ink, mask = _huge(s.coat, mood, round(max(min((ax - 256) / 70, 1), -1) * 3), round((ay - 60) / 30 * 2))
        kitty.stamp(f, ink, mask, 256 - 130, TOP + 62 - lift - 100)
    s.behind = behind

    def draw(f):
        if up > .5:
            for side in (-1, 1):
                kitty.stamp(f, *_mitten(s.coat), 256 + side * 128 - 24, TOP - 16 + 30 * (1 - up))
        if t > 1.2:
            _pointer(f, ax, ay)
    return draw


@functools.lru_cache(120)
def _huge(coat, mood, ex, ey):
    p = kitty.Pen(260, 200)
    kitty._face(p, 130, 100, coat, mood, (ex / 2, ey / 2), 0, 3.7)
    return p.done()


@functools.lru_cache(8)
def _mitten(coat):
    p, g = kitty.Pen(48, 40), kitty.FUR[coat][1]
    p.row([(14, 16, 13), (34, 16, 13)], 0., 2); p.row([(14, 16, 13), (34, 16, 13)], g)
    for x in (18, 30):
        p.line([(x, 14), (x, 27)], .8 if g < .3 else 0., 2)
    return p.done()


def paws(s, t):
    """Somebody has walked on this."""
    s.prints = min(int(t / .42), 15)
    n, u, _ = part(t, 6.4, 1.2, 9)
    if n == 0:
        return lambda f: None
    if n == 1:
        return lambda f: s.walk(f, 570 - 150 * u / 1.2, u, 120, -1)
    return lambda f: s.cat(f, 420, "wash" if u % 2.6 < 1.7 else "sit", u, -1, times=1.5)


def _print(d, x, y, a):
    """One foot's, going the way a says."""
    c, q = math.cos(a), math.sin(a)
    for u, v, r in ((-4, 0, 9), (-1, 5, 6), (-1, -5, 6), (9, -11, 4.6), (14, -4, 4.8), (14, 4, 4.8), (9, 11, 4.6)):
        px, py = x + u * c - v * q, y + u * q + v * c
        d.ellipse((px - r, py - r, px + r, py + r), 1)


@functools.lru_cache(16)
def _prints(many):
    g = black()
    with pen(g) as d:
        for n in range(many):
            x = 34 + n * 31
            side = 1 if n % 2 else -1
            _print(d, x, 296 - n * 11 + side * 15 + 14 * math.sin(n * .7), -.35 + .2 * math.cos(n * .7))
    return g


def hang(s, t):
    """It's fine. It meant to be there."""
    n, u, k = part(t, 1.3, 2.9, 1.7, 1.2, 1.9, 9)
    x = 436

    def draw(f):
        if 2 <= n <= 3:
            low = TOP + 2 + (H - TOP) * ease(k) if n == 2 else H
            with pen(f) as d:                               # what its claws did
                for side in (-1, 1):
                    for c in (-6, -2, 2, 6):
                        pts = [(x + side * 13 + c + 1.6 * math.sin(y / 11 + c), y) for y in range(TOP + 4, int(low), 5)]
                        if len(pts) > 1:
                            d.line([(a + 1, b) for a, b in pts], 1, 2); d.line(pts, 0, 1)
        if n == 0:
            s.walk(f, 570 - 134 * k, u, 110, -1)
        elif n == 1:
            s.cat(f, x, "hang", u, foot=TOP + 2, mood="wide", eyes=(0, 1 if u % 1.6 < .8 else -1), times=.9)
        elif n == 2:
            s.cat(f, x, "hang", foot=TOP + 2 + (H - TOP) * ease(k), mood="wide", eyes=(0, -1))
        elif n == 4:                                        # and then, as if nothing had happened
            s.walk(f, -50 + 250 * k, u, 130)
        elif n == 5:
            s.cat(f, 200, "sit", mood="shut" if u < 1.4 else "open")
    return draw


def trash(s, t):
    """There's something in the Trash."""
    n, u, k = part(t, 1.6, .3, 1.7, .3, 1., .3, 2.2, .7, 9)
    ink, mask = art.bigger(_big_trash())
    h, w = ink.shape
    x, y = 236 - w // 2, TOP - h + 2
    up = dict([(1, k), (2, 1), (3, 1 - k), (5, k), (6, 1)]).get(n, 0)
    shake = 2 * math.sin(t * 40) if n == 0 and t > .7 or n == 4 else 0

    def draw(f):
        split = _lid(ink)
        if n == 7:
            s.cat(f, 236 + 110 * k, "leap", foot=TOP - 34 * math.sin(k * math.pi) - 14 * (1 - k), mood="wide")
        elif n < 7 and up:
            face = kitty.Pen(60, 60)
            kitty._face(face, 30, 32, s.coat, "open" if n < 5 else "happy", (math.sin(u * 4), 0))
            fi, fm = face.done()
            fi, fm = fi.copy(), fm.copy()
            top = round(y + split - 30 * up)
            fm[max(round(y + split + 6 - top + 18), 0):] = False
            if n >= 5:                                      # it has a fish. Some of one
                _bones(f, 236, top + 26)
            kitty.stamp(f, fi, fm, 206, top - 20)
            if n >= 5:
                _bones(f, 236, top + 26)
        elif n == 8:
            s.walk(f, 346 + 120 * u, u, 120)
            _bones(f, 346 + 120 * u + 38, TOP - 42)
        can, lid = mask.copy(), mask.copy()
        can[:split], lid[split:] = False, False
        kitty.stamp(f, ink, can, x + shake, y)
        if n < 7:
            kitty.stamp(f, ink, lid, x + shake + 6 * up, y - 30 * up - (2 if shake > 1 else 0))
        else:
            kitty.stamp(f, ink, lid, x - 60, TOP - split)
    return draw


def _big_trash():
    return art.original("trash")


def _lid(ink):
    """Where its lid ends, in the big one."""
    return 18


def _bones(f, x, y):
    with pen(f) as d:
        for g, wide in ((1, 6), (0, 2)):
            d.line((x - 20, y, x + 16, y), g, wide)
            for k in range(-2, 3):
                d.line((x + k * 7 - 2, y - 7, x + k * 7 + 2, y + 7), g, wide)
            d.line((x - 20, y, x - 27, y - 7), g, wide); d.line((x - 20, y, x - 27, y + 7), g, wide)
        d.ellipse((x + 13, y - 7, x + 28, y + 7), 1, 0, 2); d.ellipse((x + 20, y - 3, x + 23, y), 0)


MENU = "Feed", "Feed Again", "Out", "In", "Out"


def menu(s, t):
    """It's found the menu that it wants."""
    n, u, k = part(t, 2.2, 8, 9)
    pick = min(int(max(u - .8, 0) / .9), 4) if n == 1 else 0
    pick = (0, 1, 2, 3, 4)[pick]

    def draw(f):
        if n == 0:
            s.walk(f, 560 - 280 * k, u, 125, -1)
            return
        if n == 1:
            big = font(24)
            with pen(f) as d:
                x, w = 40, 190
                h = len(MENU) * 27 + 6
                d.rectangle((x, 1, x + 46, macui.MENU_H - 2), 0)
                words(d, x + 6, 3, "Cat", None, 1)
                d.rectangle((x, macui.MENU_H - 1, x + w, macui.MENU_H + h), 1, 0)
                d.line((x + 3, macui.MENU_H + h + 1, x + w + 1, macui.MENU_H + h + 1, x + w + 1, macui.MENU_H + 3), 0)
                for k_, what in enumerate(MENU):
                    y = macui.MENU_H + 2 + k_ * 27
                    if k_ == pick:
                        d.rectangle((x + 1, y, x + w - 1, y + 26), 0)
                    words(d, x + 16, y, what, big, k_ == pick)
        high = TOP - (macui.MENU_H + 15 + pick * 27)
        s.cat(f, 280, "bat" if n == 1 else "sit", u, -1, eyes=(-1, 0) if u % 1.8 > .6 else (0, 0), reach=(44, min(high, 62)))
    return draw


def running(s, t):
    """The one from 1887 goes by. Ours would like to know who that is."""
    n, u, k = part(t, 2.4, 2.2, 2.4, 9)

    def draw(f):
        if n in (0, 2):
            way = 1 if n == 0 else -1
            kitty.running(f, 256 - way * 390 + way * 780 * k, TOP + 4, u * 17, way)
        elif n == 1:
            s.walk(f, 560 - 230 * ease(k), u, 110, -1, mood="wide")
        if n == 2:
            s.cat(f, 330, "crouch", mood="wide", eyes=(1 - 2 * k, 0), way=-1)
        elif n == 3:
            if u < 1:
                s.cat(f, 330, "sit", mood="wide", way=-1, eyes=(-1, 0))
            else:                                           # it can do that too
                s.walk(f, 330 - 260 * (u - 1), u, 260, -1)
    return draw


def typist(s, t):
    """The warmest thing on the desk is the keyboard."""
    n, u, k = part(t, 2., 9)
    x0 = 256
    down = [m for m in range(18) if t * 7 % 18 // 1 == m]
    s.typed = 0 if t < 1.3 else int((t - 1.3) * (6 if n else 3))

    def draw(f):
        with pen(f) as d:
            x, w, y, h = x0 - 120, 240, TOP - 26, 27
            d.rounded_rectangle((x, y, x + w, y + h), 4, 1, 0, 2)
            for r in range(2):
                for c in range(17):
                    kx, ky = x + 6 + c * 13.5 + r * 4, y + 4 + r * 9
                    if kx + 11 < x + w - 2:
                        d.rectangle((kx, ky, kx + 10, ky + 7), 0 if n and (c * 7 + r * 5) % 18 in down else 1, 0)
            d.rectangle((x + 60, y + 21, x + 170, y + 24), 1, 0)
        if n == 0:
            foot = TOP - 22 * ease((k - .55) / .1)
            s.walk(f, -50 + 306 * k, u, 150, foot=foot)
        else:
            s.cat(f, 256, "loaf" if u > 1.4 else "sit", u, foot=TOP - 20, mood=kitty.blink(t) if u < 5 else "happy")
    return draw


NOISE = "jjjjjjjkkkk;;;;;lllll[[[[[[[[jjj"


def box(s, t):
    """If it fits, it sits."""
    n, u, k = part(t, 2., 1.6, .5, 9)
    x, w = 286, 96

    def back(f):
        with pen(f) as d:
            d.polygon([(x + 6, TOP - 34), (x + w - 6, TOP - 34), (x + w, TOP), (x, TOP)], 0)
            d.polygon([(x, TOP - 40), (x - 26, TOP - 52), (x - 18, TOP - 58), (x + 8, TOP - 46)], 1, 0)
            d.polygon([(x + w, TOP - 40), (x + w + 26, TOP - 52), (x + w + 18, TOP - 58), (x + w - 8, TOP - 46)], 1, 0)

    def front(f):
        wide = 3 * math.sin(min((u - .0) * 9, 6.28)) if n == 3 and u < .7 else 0                          # it's a tight fit
        g = np.zeros((H, W), bool)
        with pen(g) as d:
            d.rectangle((x - wide, TOP - 42, x + w + wide, TOP - 1), 1)
        f[g] = bayer(np.full((H, W), .8))[g]
        with pen(f) as d:
            d.rectangle((x - wide, TOP - 42, x + w + wide, TOP - 1), None, 0, 2)
            d.line((x + 34, TOP - 42, x + 34, TOP - 26), 0); d.line((x + w - 34, TOP - 42, x + w - 34, TOP - 26), 0); d.line((x + 34, TOP - 26, x + w - 34, TOP - 26), 0)

    def draw(f):
        back(f)
        if n == 3:
            s.cat(f, x + w / 2 - 12, "loaf", u, foot=TOP - 31, mood=kitty.blink(t) if u < 3 else "happy" if u % 4 < 3 else "open", times=.4)
        front(f)
        if n == 0:
            s.walk(f, -50 + 250 * k, u, 125)
        elif n == 1:
            s.cat(f, 200, "crouch" if u > .8 else "sit", t, mood="wide", eyes=(1, 0), times=2.2)
        elif n == 2:
            s.cat(f, 200 + (x + w / 2 - 212) * k, "leap", foot=TOP - 44 * math.sin(k * math.pi / 1.4), mood="wide")
    return draw


def seesaw(s, t):
    """It weighs more than you'd think."""
    n, u, k = part(t, 5.2, 1., 1.6, 9)
    x = -40 + 500 * k if n == 0 else 460 + 130 * k * k
    if n < 2:
        s.slope = .085 * (min(x, 470) - 256) / 256
        if x < 10:
            s.slope *= max((x + 40) / 50, 0)
    else:                                                   # it's off, and the window's still thinking about it
        q = u + (1.6 if n == 3 else 0)
        s.slope = .075 * math.exp(-q * 1.6) * math.cos(q * 9)
    foot = TOP + s.slope * (x - 256)

    def draw(f):
        if n == 0:
            s.walk(f, x, u, 100, foot=foot, mood="wide" if k > .75 else "open")
        elif n == 1:
            s.cat(f, x, "sit", foot=foot, mood="wide", eyes=(0, 1))
        elif n == 3 and u > .8:                             # it's come around to try it again, with more care
            if u < 2:
                s.walk(f, -50 + 130 * (u - .8), u, 130)
            else:
                s.cat(f, 106, "sit", mood="shut" if u < 2.8 else "open", eyes=(1, 0))
    return draw


def standoff(s, t):
    """This window isn't big enough for both of them."""
    other = kitty.COATS[(kitty.COATS.index(s.coat) + 1 + int(s.chance * 3.99)) % 5]
    n, u, k = part(t, 2.4, 1.3, 2.2, .7, 1.2, 9)

    def draw(f):
        a, b = -50 + 250 * k, 562 - 250 * k
        if n == 0:
            s.walk(f, a, u, 105); s.walk(f, b, u, 105, -1, coat=other)
        elif n == 1:
            s.cat(f, 200, "sit", eyes=(1, 0)); s.cat(f, 312, "sit", way=-1, eyes=(-1, 0), coat=other)
        elif n == 2:
            jog = round(1.5 * math.sin(u * 40))
            s.cat(f, 200 + jog, "crouch", u, mood="angry", eyes=(1, 0)); s.cat(f, 312 - jog, "crouch", u, -1, mood="angry", eyes=(-1, 0), coat=other)
            with pen(f) as d:
                _outlined(d, 256, 26, "Hsssss" [:2 + int(u * 3)], font(24, "New York", "bold"))
        elif n == 3:                                        # one of them goes over
            s.cat(f, 312 - 110 * k, "crouch", way=-1, mood="wide", eyes=(0, -1), coat=other)
            s.cat(f, 200 + 150 * k, "leap", foot=TOP - 40 * math.sin(k * math.pi), mood="wide")
        elif n == 4:
            s.cat(f, 202, "sit", way=-1, coat=other, mood="shut"); s.cat(f, 350, "sit", mood="shut")
        else:
            s.walk(f, 350 + u * 90, u, 90); s.walk(f, 202 - u * 90, u, 90, -1, coat=other)
    return draw


def stretch(s, t):
    """First one end of it, and then the other. Then it has to lie down."""
    n, u, _ = part(t, 2.4, .7, 2.8, .7, 1.6, 9)
    x = 250
    if n == 0:
        return lambda f: s.walk(f, 560 - 310 * u / 2.4, u, 125, -1)
    pose = ("", "stand", "stretch", "stand", "loaf", "roll")[n]
    return lambda f: s.cat(f, x, pose, u if n != 2 else u * .36, -1, mood="happy" if n == 5 else kitty.blink(t), times=.9 if n == 5 else 1.)


ACTS = stroll, mouse, scroll, nap, shove, yarn, peek, paws, hang, trash, menu, running, typist, box, seesaw, standoff, stretch


# -- the program ---------------------------------------------------------------------------------


@functools.lru_cache(1)
def _desk():
    f = macui.desktop(("Cat", "File", "Nap", "Pounce"))
    f[macui.MENU_H:] = np.indices((H - macui.MENU_H, W)).sum(0) % 2 == 0
    return macui.round_corners(f)


@functools.lru_cache(8)
def _bar(thumb):
    f = np.ones((H, W), bool)
    macui.scroll_bar_down(f, BAR, TOP + macui.TITLE_H - 1, TALL - macui.TITLE_H + 1, thumb / 40)
    return f[:, BAR:BAR + macui.SCROLL_H]


class CatFacts:
    name, fps, seconds = "catfacts", FPS, PHOTO + ZOOM + ACT
    frames = round(seconds * FPS)
    short_for, long_for = None, 45
    uses = needs = "cat_facts",
    box, enter, title = None, "iris", "Cat Facts"
    loading = "Waking the cat\u2026", art.bigger(icons.CAT)
    deck, album, acts, coats = Deck(), Deck(), Deck(), Deck()

    def __init__(self, sample=False, when=None):
        d, _, _ = feeds.facts("cat_facts", sample, when)
        self.facts, self.pictures = d["facts"], d["pictures"]
        if not self.facts:
            raise feeds.Nothing
        self.hand = False                                   # is somebody at the knob? Then it goes by the clock
        self.been, self.since = [], 0.
        self.begin()

    def begin(self):
        self.hand, self.been = False, []
        self._put(self.deck.deal(range(len(self.facts))))

    def _put(self, n):
        """That fact, a photograph to go with it, and something for the cat to do."""
        self.n = n % len(self.facts)
        fact = self.facts[self.n]
        self.type = font(36, "New York")
        if len(wrapped(fact["words"], self.type, ROOM)) > ROWS:
            self.type = font(24, "New York", "bold")
        self.act = running if fact["picture"] == "running" else self.acts.deal(ACTS)
        self.coat, self.chance = self.coats.deal(kitty.COATS), random.random()
        self.photo, self.where = self._photo(fact["picture"])
        self.window = functools.lru_cache(4)(self._window)

    def _photo(self, name):
        """The desk with it on, and where its window is. (None, None) if there isn't one to be had."""
        if name == "running":
            sheet = Image.open(kitty.os.path.join(kitty.DATA, "running_cat.png")).convert("LA")
            im, called = Image.new("L", sheet.size, 200), "A Cat, Running, 1887"
            im.paste(sheet.getchannel("L").point(lambda v: min(int(v * 1.7), 255)), mask=sheet.getchannel("A"))
        else:
            tried = [name] if name in self.pictures else []
            loose = list(self.pictures)
            while True:
                if not tried and not loose:
                    return None, None
                name = tried.pop() if tried else self.album.deal(loose)
                p = self.pictures[name]
                try:
                    im = ImageOps.autocontrast(feeds.picture(p["picture"]).convert("L"), 1)
                    break
                except OSError as e:
                    print("cat facts:", e, flush=True)
                    loose = []                              # the data service isn't there, so none of them will be
            called = f"{p['title']}, {p['year']}"
        most_w, most_h = 470, H - macui.MENU_H - macui.TITLE_H - 14
        k = min(most_w / im.width, most_h / im.height)
        w, h = round(im.width * k), round(im.height * k)
        x, y = (W - w) // 2, macui.MENU_H + 5 + max((most_h - h) // 2, 0)
        f = _desk().copy()
        inside = macui.window(f, x - 1, y, w + 2, h + macui.TITLE_H + 1, called)
        g = np.asarray(im.resize((w, h), Image.LANCZOS), np.float32) / 255
        at = f[inside]
        at[:] = atkinson(np.clip(g * 1.06 + .02, 0, 1))[:at.shape[0], :at.shape[1]]
        return f, (x - 1, y, w + 2, h + macui.TITLE_H + 1)

    def _window(self, title, typed):
        """(the fact's window, where it is, and where its words are)."""
        f = _desk().copy()
        macui.window(f, LEFT, TOP, WIDE, TALL, title)
        text = self.facts[self.n]["words"]
        for k in range(typed + 1):                          # as much of what's typed as there's room for
            rows = wrapped(text + (" " + " ".join(NOISE[:typed - k][q:q + 12] for q in range(0, typed - k, 12)) if typed > k else ""), self.type, ROOM)
            if len(rows) <= ROWS:
                break
        ink = black()
        with pen(ink) as d:
            y = TOP + macui.TITLE_H + (TALL - macui.TITLE_H - len(rows) * self.type.line) // 2
            for k, row in enumerate(rows):
                words(d, LEFT + 14, y + k * self.type.line, row, self.type, 1)
        f[ink] = False
        where = np.zeros((H, W), bool)
        where[TOP:TOP + TALL, LEFT:LEFT + WIDE] = True
        where[TOP + 2:TOP + TALL + 1, LEFT + 2:LEFT + WIDE + 1] = True
        near = ink.copy()
        for a in (-2, 2):
            near |= np.roll(ink, a, 0) | np.roll(ink, a, 1)
        return f, where, near

    # -- the knob -----------------------------------------------------------------------

    def _took(self):
        self.hand, self.since = True, time.time() - PHOTO

    def hands_on(self, by_hand):
        if by_hand:
            self.hand, self.since = True, time.time()

    def turned(self, way):
        if way < 0 and self.been:
            self._put(self.been.pop())
        elif way > 0:
            self.been = (self.been + [self.n])[-99:]
            self._put(self.deck.deal(range(len(self.facts))))
        self._took()
        if way > 0 or self.photo is not None:               # its photograph first, but not for long
            self.since += 1.8

    def pressed(self):
        self.act = self.acts.deal([a for a in ACTS if a is not self.act])
        self.coat, self.chance = self.coats.deal(kitty.COATS), random.random()
        self._took()
        self.since -= ZOOM

    # -- the picture ----------------------------------------------------------------------

    def frame(self, i):
        t = i / FPS
        if self.hand:
            t = time.time() - self.since
            if t > self.seconds + 2:                        # nobody's touched it for a while
                self.turned(1)
                self.since = time.time()
                t = 0
        if self.photo is None:
            t = max(t, PHOTO + ZOOM)
        if t < PHOTO:
            return self.photo.copy()
        t -= PHOTO + ZOOM
        if t < 0:
            f = self.photo.copy()
            macui.opening(f, self.where, (LEFT, TOP, WIDE, TALL), 1 + t / ZOOM)
            return f
        s = Stage(self.coat, self.chance)
        draw = self.act(s, t)
        f = _desk().copy()
        s.behind(f)
        ink, where, near = self.window(s.title or f"Cat Fact No. {self.n + 1}", s.typed)
        ink = ink.copy()
        ink[:, BAR:BAR + macui.SCROLL_H][TOP + macui.TITLE_H - 1:TOP + TALL] = _bar(round(s.thumb * 40))[TOP + macui.TITLE_H - 1:TOP + TALL]
        if s.prints:
            marks = _prints(s.prints) & ~near
            marks[:TOP + macui.TITLE_H + 1] = marks[TOP + TALL - 2:] = marks[:, BAR:] = marks[:, :LEFT + 1] = False
            ink[marks] = bayer(np.full((H, W), .45))[marks]
        if s.slope:
            cols = np.arange(W)
            rows = np.clip(np.arange(H)[:, None] - np.round(s.slope * (cols - 256)).astype(int)[None], 0, H - 1)
            ink, where = ink[rows, cols], where[rows, cols]
        elif s.dx or s.dy:
            ink, where = np.roll(ink, (s.dy, s.dx), (0, 1)), np.roll(where, (s.dy, s.dx), (0, 1))
        f = np.where(where, ink, f)
        draw(f)
        return f
