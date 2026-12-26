"""Logos of the time, for splash screens: each is a function of seconds that gives (ink, mask)."""
import functools
import os

import numpy as np
from PIL import Image

from screen import DATA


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


def big_apple(t):
    """New York's skyline in an apple, white on black, as a television would have shown it. From reference-docs/fakenyclogo.jpeg."""
    lit = np.pad(_ink("bigapple"), 14)
    return lit, np.ones_like(lit)
