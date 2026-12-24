"""Logos of the time, for splash screens: each is a function of seconds that gives (ink, mask)."""
import functools
import os

import numpy as np
from PIL import Image

from screen import DATA


@functools.lru_cache(None)
def _ink(name):
    return ~np.asarray(Image.open(os.path.join(DATA, name + ".png")).convert("1"), bool)


def usgs(t):
    """The Geological Survey's hammer and pick, until 1997. It arrives with a small earthquake."""
    ink = np.pad(_ink("usgs"), 12)
    h, w = ink.shape
    y = np.arange(h)[:, None]
    much = 26 * max(1 - t / .7, 0) ** 2
    shift = np.rint(much * np.sin(y / 9 + t * 40)).astype(int)
    out = np.take_along_axis(ink, (np.arange(w)[None] + shift) % w, 1)
    return ~out, np.ones_like(out)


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
