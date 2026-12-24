"""The museum's rooms, each with a sculpture on the left and space on the wall for a picture on the right.

The first two are photographs (getrooms.py says whose). The mobile and the cubist head are our own: Calder's and Picasso's are still in copyright."""
import functools
import math
import os

import numpy as np
from PIL import Image

from paint import black, fill, pen, shape
from screen import DATA, H, W, atkinson


@functools.lru_cache(None)
def _photo(name):
    with Image.open(os.path.join(DATA, "rooms", name + ".png")) as im:
        return atkinson(np.asarray(im.convert("L"), float) / 255)


def louvre(t):
    return _photo("louvre").copy()


def accademia(t):
    return _photo("accademia").copy()


@functools.lru_cache(None)
def _white_room():
    f = black()
    fill(f, shape((0, 0, W, 286), "rectangle"), .88)
    fill(f, shape((0, 286, W, H), "rectangle"), .5)
    fill(f, shape((66, 300, 246, 330), "ellipse"), .2)      # the mobile's shadow
    with pen(f) as d:
        d.rectangle((0, 280, W, 286), 1, 0)
        d.rectangle((0, 0, W, 9), 0)
        for x in (60, 250, 440):                            # the lights
            d.polygon([(x - 9, 9), (x + 9, 9), (x + 13, 22), (x - 13, 22)], 0)
    return f


# our mobile, from the top: how far to the leaf, how far to the next rod, the leaf's size, the string below, and how it turns
_RODS = ((100, 52, 46, 34, .33, .4), (92, 48, 40, 34, -.41, 2.4), (84, 42, 33, 30, .52, .9), (66, 36, 26, 26, -.63, 3.4), (50, 40, 21, 0, .8, 1.5))


def mobile(t):
    f = _white_room().copy()
    x, y = 160, 28
    with pen(f) as d:
        d.line((x, 9, x, y), 0, 2)
        for k, (long, short, size, drop, speed, start) in enumerate(_RODS):
            a = start + speed * t
            c = math.cos(a)
            tip, end = (x + long * c, y + 12 + 3 * math.sin(a)), (x - short * c, y + 7)
            d.line([(x + (tip[0] - x) * q, y + (tip[1] - y) * q * q) for q in (0, .25, .5, .75, 1)], 0, 3)
            d.line([(x + (end[0] - x) * q, y + (end[1] - y) * q * q) for q in (0, .5, 1)], 0, 3)
            leaves = [(tip, size)] + ([(end, size * .8)] if not drop else [])
            for (lx, ly), s in leaves:                      # a leaf's thinner when it's edge on
                wide = s * (.22 + .78 * abs(math.cos(a + .5)))
                pts = [(lx + wide * math.sin(q) * (1 - .35 * math.cos(q)), ly + s * .62 - s * .62 * math.cos(q)) for q in np.linspace(0, 2 * math.pi, 28)]
                d.polygon(pts, 1 if k == 2 else 0, 0)
                if k == 2:                                  # one's white, with a hole in it
                    d.line(pts, 0, 3)
                    d.ellipse((lx - wide * .3, ly + s * .6, lx + wide * .3, ly + s * .95), 0)
            x, y = end[0], end[1] + drop
            if drop:
                d.line((end[0], end[1], x, y), 0, 2)
    return f


@functools.lru_cache(None)
def _cubist():
    """A face from the front and from the side at once, folded out of sheet metal."""
    f = black()
    fill(f, shape((0, 0, W, 290), "rectangle"), .3)
    fill(f, shape([(118, 0), (186, 0), (292, 290), (20, 290)]), .5)              # a spotlight
    fill(f, shape((0, 290, W, H), "rectangle"), .12)
    with pen(f) as d:
        d.rectangle((0, 286, W, 291), 0); d.line((0, 292, W, 292), 1)
        d.rectangle((92, 268, 216, H), 1, 0, 2)                                    # the pedestal
        d.rectangle((84, 256, 224, 270), 1, 0, 2)
    fill(f, shape((190, 272, 214, H), "rectangle"), .5)
    for points, gray in (
            ([(176, 40), (246, 78), (232, 118), (254, 160), (222, 214), (186, 190)], "stripes"),       # the hair
            ([(132, 190), (176, 196), (186, 256), (120, 256)], .3),                                   # the neck
            ([(150, 24), (206, 60), (212, 150), (182, 218), (136, 206), (150, 120)], .55),           # the front of it, in the shade
            ([(150, 24), (92, 44), (74, 98), (98, 108), (52, 150), (90, 162), (78, 180), (94, 188), (84, 206), (136, 222), (150, 206), (138, 130)], 1.)):   # and the side, in the light
        fill(f, shape(points), gray)
        with pen(f) as d:
            d.line(points + points[:2], 0, 4)
    with pen(f) as d:
        d.polygon([(96, 78), (118, 62), (138, 80), (116, 92)], 1); d.line([(96, 78), (118, 62), (138, 80), (116, 92), (96, 78), (118, 62)], 0, 3); d.ellipse((108, 69, 124, 85), 0)
        d.ellipse((160, 92, 200, 128), 1, 0, 3); d.ellipse((174, 100, 192, 118), 0)  # her other eye's lower, and round
        d.line((84, 52, 140, 44), 0, 4); d.line((158, 84, 202, 76), 0, 4)
        d.line((96, 183, 128, 180), 0, 3)
        d.arc((58, 134, 84, 158), 20, 160, 0, 3)
        for k in range(4):
            d.line((158 + k * 9, 150 + k * 3, 152 + k * 8, 190 + k * 3), 0, 2)
    return f


def cubist(t):
    return _cubist().copy()


ROOMS = (                                                   # the room, the middle of the space for a picture, and how large it can be
    (louvre, (388, 134), (180, 200)),
    (mobile, (396, 146), (180, 210)),
    (accademia, (424, 142), (132, 190)),
    (cubist, (394, 142), (180, 204)))
