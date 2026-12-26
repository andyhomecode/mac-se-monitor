"""Somebody who's been seen near New Paltz. Three pictures of a walk, and one of having noticed you."""
import functools
import random

import numpy as np
from PIL import Image, ImageDraw

import art
from screen import bayer

TALL, WIDE, FINE = 64, 56, 4                                # FINE: how much larger it's drawn, before it's made this small
FUR = .72
STAND = 3                                                   # the picture where they've stopped
ODDS = 3                                                    # one time in so many
STARE = 2.2                                                 # seconds


@functools.lru_cache(None)
def picture(n):
    """(ink, mask), walking to the right. n: 0 to 2 for a step, 3 for standing."""
    im = Image.new("L", (WIDE * FINE, TALL * FINE), 0)
    d = ImageDraw.Draw(im)

    def limb(points, wide, ink=255):
        pts = [(x * FINE, y * FINE) for x, y in points]
        d.line(pts, ink, round(wide * FINE), "curve")
        for x, y in pts:
            r = wide * FINE / 2
            d.ellipse((x - r, y - r, x + r, y + r), ink)
    far_leg, near_leg, far_arm, near_arm = (
        ([(26, 38), (35, 48), (38, 60), (43, 61)], [(25, 38), (20, 49), (10, 57), (12, 61)], [(27, 20), (18, 31), (13, 41)], [(27, 20), (37, 31), (45, 38)]),
        ([(26, 38), (28, 50), (20, 58), (23, 61)], [(25, 38), (28, 49), (26, 60), (32, 61)], [(27, 20), (28, 32), (32, 43)], [(27, 20), (25, 33), (27, 45)]),
        ([(26, 38), (20, 49), (11, 57), (13, 61)], [(25, 38), (34, 48), (37, 60), (42, 61)], [(27, 20), (37, 31), (44, 39)], [(27, 20), (18, 32), (14, 42)]),
        ([(29, 38), (32, 50), (33, 60), (38, 61)], [(23, 38), (21, 50), (20, 60), (16, 61)], [(34, 20), (40, 32), (39, 45)], [(20, 20), (14, 32), (15, 45)]))[n]
    limb(far_leg, 8); limb(far_arm, 6)
    lean = 0 if n == STAND else 3
    d.polygon([(x * FINE, y * FINE) for x, y in ((19 + lean, 15), (34 + lean, 14), (38, 24), (35, 40), (20, 41), (16, 26))], 255)
    limb([(27, 20), (27, 34)], 17)
    x = 27 + lean * 2                                       # a head with a point, and no neck to speak of
    d.ellipse(((x - 7) * FINE, 3 * FINE, (x + 7) * FINE, 18 * FINE), 255); d.polygon([((x - 6) * FINE, 8 * FINE), (x * FINE, 0), ((x + 6) * FINE, 8 * FINE)], 255)
    limb(near_leg, 9)
    mask = np.asarray(im.resize((WIDE, TALL), Image.BOX)) > 110
    rng = np.random.default_rng(1967)                       # hair
    ragged = mask.copy()
    for a, b in ((1, 0), (-1, 0), (0, 1)):
        near = np.roll(mask, (b, a), (0, 1))
        near[:2] = near[-2:] = False
        ragged |= near & (rng.random(mask.shape) < .35)
    mask = ragged
    p = np.pad(mask, 1)
    edge = mask & ~(p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:])
    ink = bayer(np.full(mask.shape, FUR)) & mask | edge
    arm = Image.new("L", (WIDE * FINE, TALL * FINE), 0)     # the near arm shows against the body
    d = ImageDraw.Draw(arm)
    limb(near_arm, 6)
    arm = np.asarray(arm.resize((WIDE, TALL), Image.BOX)) > 110
    p = np.pad(arm, 1)
    ink = np.where(arm, bayer(np.full(mask.shape, FUR)) & (p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:]), ink)
    mask |= arm
    ink = np.array(ink)
    x = round(x)
    if n == STAND:                                          # looking at you
        ink[7:14, x - 4:x + 5] = False
        ink[8:10, x - 3:x - 1] = ink[8:10, x + 2:x + 4] = True
        ink[12, x - 2:x + 3] = True
    else:
        ink[7:13, x + 1:x + 6] = False
        ink[8:10, x + 3:x + 5] = True
    ink &= mask
    p = np.pad(mask, 1)                                     # dark all round, to stand out from a hill
    return ink, mask | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]


class Sighting:
    """Now and then they walk by, stop halfway, look at you, and go on."""

    def __init__(self):
        self.here = False

    def draw(self, f, t, ground, left, right, long, times=1):
        """t: seconds since this picture came on, for `long` of them. ground: where their feet are. They keep between left and right."""
        if t < .15:
            self.here = random.randrange(ODDS) == 0
        if not self.here:
            return
        t -= 1
        wide, going = WIDE * times, long - 2 - STARE
        half = going / 2
        if not 0 < t < long - 2:
            return
        done = t if t < half else half if t < half + STARE else t - STARE
        n = STAND if half <= t < half + STARE else (0, 1, 2, 1)[int(done * 5) % 4]
        x = left - wide + (right - left + wide) * done / going
        part = f[:, left:right]
        art.stamp(part, art.bigger(picture(n), times), round(x) - left, ground - TALL * times + 2 * times - (n == 1) * times)
