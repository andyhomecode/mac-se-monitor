"""Logos of the time, for splash screens: each is a function of seconds that gives (ink, mask)."""
import functools
import os

import numpy as np
from PIL import Image

import art
import wx
from paint import bayer, pen, words
from screen import DATA, H, W, font


@functools.lru_cache(None)
def _ink(name):
    return ~np.asarray(Image.open(os.path.join(DATA, name + ".png")).convert("1"), bool)


def picture(name):
    """A logo by itself, True where there's ink."""
    return _ink(name)


def usgs(t):
    """The Geological Survey's seal, with its hammer and pick, until 1997. It holds still, as a seal should."""
    ink = np.pad(_ink("usgs"), 12)
    return ~ink, np.ones_like(ink)


def nasa(t):
    """The worm, 1975 to 1992. It draws in along with a scan line."""
    ink = np.pad(_ink("nasa"), 14)
    h, w = ink.shape
    x = np.arange(w)[None] - np.arange(h)[:, None] * .3
    edge = (w + 60) * min(t / .8, 1)
    out = ink & (x < edge)
    behind = (x >= edge - 60) & (x < edge)                  # thin lines just behind the edge
    out &= ~behind | (np.arange(h)[:, None] % 4 < 2)
    return ~out, np.ones_like(out)


def mta(t):
    """The two-tone M of the 1980s, white on black. From reference-docs/macicons/mta80s.png."""
    ink = _ink("mta")
    h, w = ink.shape
    y, x = np.mgrid[0:h, 0:w]
    disc = np.hypot(x - (w - 1) / 2, y - (h - 1) / 2) <= w / 2 - .5
    lit = np.pad(~ink & disc, 14)
    return lit, np.ones_like(lit)


def big_apple(t):
    """New York's skyline in an apple, white on black, as a television would have shown it."""
    lit = np.pad(_ink("bigapple"), 14)
    return lit, np.ones_like(lit)


@functools.lru_cache(None)
def _workers():
    """The two men at work, off some home pages of the 1990s: each one's pictures, twice as large. In the files they're side by side."""
    return [[np.kron(ink, np.ones((2, 2), bool)) for ink in np.split(_ink(name), n, 1)] for name, n in (("digging", 4), ("jackhammer", 3))]


def nyc_dot(t):
    """The city's Department of Transportation, under construction: a man digs on one side of its sign, and another has a jackhammer on the other."""
    (dig, drill), sign = _workers(), _ink("nycdot")
    h, w = sign.shape
    ink = np.zeros((h, w + 184), bool)
    ink[:, 92:92 + w] = sign
    for man, x in ((dig[int(t * 10 + .001) % len(dig)], 4), (drill[int(t * 20 + .001) % len(drill)], w + 102)):        # as quick as they were there
        y = (h - man.shape[0]) // 2
        ink[y:y + man.shape[0], x:x + man.shape[1]] = man
    return ~ink, np.ones_like(ink)


CLEARS = 1.1                                                # seconds until the sun comes out


@functools.lru_cache(None)
def _cloud(size):
    """A cloud with a black outline, gray underneath."""
    y, x = round(28 * size), round(42 * size)
    where = wx.cloud_shape(x, y, size)[:y + round(18 * size) + 2, :2 * x + 2]
    p = np.pad(where, 2)
    inside = p[4:, 2:-2] & p[:-4, 2:-2] & p[2:-2, 4:] & p[2:-2, :-4]
    down = np.arange(where.shape[0])[:, None] / where.shape[0]
    return bayer(np.broadcast_to(np.clip(1.3 - down * .9, 0, 1), where.shape)) & inside, where


def weather(t, name="Weather"):
    """A Happy Mac under an umbrella. It rains, and then it doesn't."""
    wide, tall, ground = 372, 252, 192
    f = np.ones((H, W), bool)
    clear = float(np.clip((t - CLEARS) / .5, 0, 1))
    clear = clear * clear * (3 - 2 * clear)
    mac = art.happy_mac("happy" if t < CLEARS + .3 else "delighted", 3)
    mh, mw = mac[0].shape
    pole, top, across = 222, 38, 200                        # the umbrella: its middle, its top, how wide it is
    with pen(f) as d:
        rng = np.random.default_rng(1988)
        for x, start, fast in zip(rng.integers(0, wide + 40, 80), rng.random(80), rng.uniform(1.5, 2, 80)):
            fell = start + t * fast
            if t - (fell % 1) / fast > CLEARS:              # nothing starts to fall once it's clear
                continue
            y = 50 + fell % 1 * (ground - 56)
            x = x - (y - 50) * .25
            if abs(x - pole) > across / 2 + 4 or y < top:   # it's dry under there
                d.line((x, y, x - 3, y + 11), 0, 2)
        if clear:
            x, y = 57, 66 + 60 * (1 - clear)
            for a in np.arange(12) * np.pi / 6 + t * .35:
                d.line([(x + r * np.cos(a), y + r * np.sin(a)) for r in (37, 48)], 0, 3)
            d.ellipse((x - 29, y - 29, x + 29, y + 29), 1, 0, 3)
        d.rectangle((0, ground, wide, H), 1)
        d.line((0, ground, wide, ground), 0, 3)
        for x, w, late in ((52, 32, 0), (328, 28, .5)):     # puddles, with rings in them while it rains
            d.ellipse((x - w, ground - 5, x + w, ground + 7), 1, 0, 2)
            k = (t * 1.6 + late) % 1
            if t < CLEARS and .15 < k < .8:
                d.ellipse((x - w * k, ground + 1 - 5 * k, x + w * k, ground + 1 + 5 * k), None, 0)
        d.line((pole, top - 6, pole, ground - 32), 0, 4)
        d.arc((pole - 1, ground - 45, pole + 21, ground - 21), 0, 180, 0, 4)
    for x, y, size, way in ((2, 8, 1.3, -1), (258, 6, 1.35, 1)):
        art.stamp(f, _cloud(size), round(x + way * (8 * t + 170 * clear)), y)
    art.stamp(f, mac, pole - 12 - mw, ground - mh + 2)
    art.stamp(f, art.umbrella(across, 58), pole - across // 2 + 1, top)
    with pen(f) as d:
        big = font(48, "New York", "bold")
        for k in (3, 2, 1, 0):                              # Outline and Shadow, off the Style menu
            for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1), (1, 1)):
                words(d, wide // 2 + k + dx, ground + 7 + k + dy, name, big, 0, .5)
        words(d, wide // 2, ground + 7, name, big, 1, .5)
    pic = f[:tall, :wide]
    return pic, np.ones_like(pic)


BADGE = 54, 82                                              # how tall and wide the one below is
_FALLS = [(3, .0), (9, .55), (15, .2), (21, .8), (58, .35), (64, .9), (70, .1), (76, .65), (34, .45), (47, .7), (28, .95), (52, .15)]      # where what falls is, and when



def sky(what, day=True, t=0.):
    """A little Mac out in that weather, for the corner of a page. what: one of wx.kind()'s. It's white by day and black at night, and moves."""
    tall, wide = BADGE
    f = np.full(BADGE, bool(day))
    ink, floor = int(not day), tall - 5                     # ink: what shows on that sky
    wet, white = what in ("rain", "storm", "ice"), what in ("snow", "ice")
    under = wet                                             # it has its umbrella up
    mac = art.happy_mac("surprised" if what == "storm" else "delighted" if what in ("clear", "partly", "snow") else "happy")
    mh, mw = mac[0].shape
    x0 = (wide - mw) // 2 if what not in ("clear", "partly") else 8
    top = floor - mh + 1
    with pen(f) as d:
        if what in ("clear", "partly"):
            x, y, r = 57, 21, 10
            if day:
                for a in np.arange(12) * np.pi / 6 + t * .35:
                    d.line([(x + q * np.cos(a), y + q * np.sin(a)) for q in (r + 4, r + 9)], 0, 2)
                d.ellipse((x - r, y - r, x + r, y + r), 1, 0, 2)
            else:
                d.ellipse((x - r - 2, y - r - 2, x + r + 2, y + r + 2), 1)
                d.ellipse((x - r + 5, y - r - 5, x + r + 7, y + r + 1), 0)
                for n, (a, b) in enumerate(((42, 8), (75, 12), (46, 33), (74, 36), (5, 6), (28, 5))):
                    if (t * .7 + n * .37) % 2 > .3:         # they twinkle
                        d.line((a - 1, b, a + 1, b), 1); d.line((a, b - 1, a, b + 1), 1)
        if wet or white:
            for n, (x, late) in enumerate(_FALLS):
                k = (late + t * (.3 if white else 1.6)) % 1
                y = k * (floor + 6) - 6
                if under and abs(x - wide // 2) < 27 and y > 4:                              # it's dry under there
                    continue
                if white:
                    x += 2 * np.sin(t * 2 + n)
                    d.line((x - 1, y, x + 1, y), ink); d.line((x, y - 1, x, y + 1), ink)
                else:
                    d.line((x + 1 - k * 4, y, x - 1 - k * 4, y + 6), ink)
        if what == "windy":                                 # it goes by behind the Mac, with a curl at the end
            for n, (y, long) in enumerate(((9, 36), (19, 24), (30, 32), (40, 20))):
                x = (t * 40 + n * 37) % (wide + long + 8) - long - 8
                d.line((x, y, x + long, y), ink, 2)
                d.arc((x + long - 4, y - 7, x + long + 4, y + 1), -150, 90, ink, 2)
        d.rectangle((0, floor, wide, tall), int(bool(day)))
        d.line((0, floor, wide, floor), ink, 2)
    if what in ("cloudy", "fog", "partly"):
        for x, y, size in {"cloudy": ((-9, 1, .8), (38, -4, .85)), "fog": (), "partly": ((44, 15, .55),)}[what]:
            art.stamp(f, _cloud(size), round(x + 2.5 * np.sin(t * .5 + x)), y)
    art.stamp(f, mac, x0, top)
    with pen(f) as d:
        if white:                                           # it's on the Mac, and on the ground
            d.rectangle((x0 + 1, top - 2, x0 + mw - 3, top + 1), 1, 0 if day else 1)
            d.line((x0 + 2, top + 1, x0 + mw - 4, top + 1), 1)
            d.ellipse((x0 - 15, floor - 4, x0 + 5, floor + 8), 1, 0); d.ellipse((x0 + mw - 6, floor - 3, x0 + mw + 16, floor + 8), 1, 0)
        if under:
            pole = x0 + mw + 1
            d.line((pole, 12, pole, floor - 8), ink, 2)
            d.arc((pole - 6, floor - 13, pole + 1, floor - 5), 0, 180, ink, 2)
        if what == "fog":                                   # up to its chin
            for n, (y, long) in enumerate(((8, 50), (34, 62), (39, 44), (44, 66))):
                x = (wide - long) / 2 + 7 * np.sin(t + n * 1.7)
                d.line((x, y, x + long, y), int(bool(day)), 5); d.line((x, y, x + long, y), ink, 2)
        if what == "storm" and t % 2.6 < .6 and t % .2 < .14:
            d.polygon([(11 + a, 16 + b) for a, b in ((4, 0), (-3, 14), (2, 14), (-2, 28), (9, 10), (4, 10), (9, 0))], 1, 0)
    if under:
        light, mask = art.umbrella(52, 17)
        if not day:                                         # a white edge, so it shows
            p = np.pad(mask, 1)
            around = np.zeros_like(p)
            for a, b in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                around |= np.roll(p, (a, b), (0, 1))
            art.stamp(f, (np.ones_like(around), around), wide // 2 - 27, 1)
        art.stamp(f, (light, mask), wide // 2 - 26, 2)
    return f
