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
