"""Everybody who's been seen and never caught, for any app that would like a visit. They're all drawn the same way, in the dots of the first one (bigfoot.py).

    look(who, "stand" or "walk" or "dance", k)    (ink, mask), like art.py's. They walk to the right, and stand and dance looking at you. k: which step
    line(who)                                     the same, only in outline, for whoever would like to draw them
    dance(who, t), walk(who, t)                   the right step for a time in seconds
    deal()                                        who's next: all of them get a turn
    Somebody(odds)                                whether there's anybody this time, for an app that draws them itself
    Sighting(odds)                                one who walks by now and then, stops, looks at you, and goes on
    Peek()                                        one who puts a head in from the side, now and then, and thinks better of it

Everybody's feet are at the bottom of the picture. A white edge with black all round shows on anything."""
import functools
import random

import numpy as np
from PIL import Image, ImageDraw

import art
import bigfoot
from creatures import smooth
from engraved import turned
from screen import H, W, bayer

WIDE, TALL, FINE = 100, 90, 4                               # each picture, and how much larger it's drawn before it's made this small
MID, GROUND = 50, 88
STEPS = dict(stand=1, walk=4, dance=8)
NAMES = {"bigfoot": "Bigfoot", "yeti": "The Yeti", "mothman": "Mothman", "devil": "The Jersey Devil", "nessie": "Nessie", "flatwoods": "The Flatwoods Monster", "jackalope": "A jackalope", "tsuchinoko": "A tsuchinoko"}
FOUND = "You found me!"
# Where the hands and feet are, from the middle and up from the ground: sway, bob, left hand, right hand, left foot, right foot
STAND = 0, 0, (-15, 18), (15, 18), (-7, 0), (7, 0)
WALK = [(2, 0, (12, 22), (-12, 22), (-13, 0), (13, 0)), (2, 2, (3, 19), (-1, 19), (-3, 5), (2, 0)), (2, 0, (-12, 22), (12, 22), (13, 0), (-13, 0)), (2, 2, (-1, 19), (3, 19), (2, 0), (-3, 5))]
DANCE = [(-4, 0, (-21, 62), (19, 24), (-10, 0), (9, 0)), (0, 3, (-20, 46), (20, 46), (-7, 0), (7, 0)), (4, 0, (-19, 24), (21, 62), (-9, 0), (10, 0)), (0, 3, (-20, 46), (20, 46), (-7, 0), (7, 0)),
         (-3, 2, (-17, 64), (17, 64), (-6, 0), (19, 11)), (0, 0, (-22, 40), (22, 40), (-8, 0), (8, 0)), (3, 2, (-17, 64), (17, 64), (-19, 11), (6, 0)), (0, 0, (-22, 40), (22, 40), (-8, 0), (8, 0))]


def _fat(m):
    p = np.pad(m, 1)
    return m | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]


def _thin(m):
    p = np.pad(m, 1)
    return m & p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:]


class _Doll:
    """Something cut out in pieces, each in front of the last."""

    def __init__(self, outline):
        self.ink, self.mask, self.outline = np.zeros((TALL, WIDE), bool), np.zeros((TALL, WIDE), bool), outline

    def _cut(self, draw):
        im = Image.new("L", (WIDE * FINE, TALL * FINE), 0)
        draw(ImageDraw.Draw(im))
        return np.asarray(im.resize((WIDE, TALL), Image.BOX)) > 120

    @staticmethod
    def _at(x, y):
        return (MID + x) * FINE, (GROUND - y) * FINE

    def _put(self, m, gray, hair=0):
        if hair:
            rng = np.random.default_rng(hair)
            m = m | _fat(m) & (rng.random(m.shape) < .3)
        inside = _thin(m)
        if self.outline:                                    # a white one with a black edge
            self.ink[m] = inside[m]
            self.mask |= m
            return
        around = _fat(m)
        self.ink[around] = False
        self.ink[m] = (bayer(np.full(m.shape, float(gray))) | ~inside)[m] if gray is not None else True
        self.mask |= around

    def shape(self, points, gray, hair=0, sharp=False):
        points = [self._at(*p) for p in (points if sharp else smooth(points, n=8))]
        self._put(self._cut(lambda d: d.polygon(points, 255)), gray, hair)

    def limb(self, points, wide, gray, hair=0, bend=True):
        """wide: one number, or one at each end."""
        p = np.array(smooth(points, False)) if bend else np.concatenate([np.linspace(a, b, 24) for a, b in zip(points, points[1:])])
        a, b = wide if isinstance(wide, tuple) else (wide, wide)

        def draw(d):
            for (x, y), r in zip(p, np.linspace(a, b, len(p)) / 2 * FINE):
                x, y = self._at(x, y)
                d.ellipse((x - r, y - r, x + r, y + r), 255)
        self._put(self._cut(draw), gray, hair)

    def oval(self, x, y, a, b, gray, hair=0):
        x, y = self._at(x, y)
        self._put(self._cut(lambda d: d.ellipse((x - a * FINE, y - b * FINE, x + a * FINE, y + b * FINE), 255)), gray, hair)

    def dab(self, x, y, wide=1, high=1, on=False):
        """Single dots, for a face. In an outline they're all black."""
        x, y = round(MID + x), round(GROUND - y)
        self.ink[y:y + high, x:x + wide] = on and not self.outline


def _elbow(a, b, out, down=0.):
    """Between two ends of an arm or leg, bent."""
    return [a, ((a[0] + b[0]) / 2 + out, (a[1] + b[1]) / 2 + down), b]


def _legs(p, pose, hip, wide, gray, hair=0, foot=6, x=0):
    for (fx, fy), side in ((pose[4], -1), (pose[5], 1)):
        way = 1 if pose in WALK else side
        ankle = fx, fy + wide / 2 - 1
        p.limb([*_elbow((x + side * 5, hip), ankle, 2 if way == 1 and pose in WALK else side * 2), (fx + way * foot, fy + wide / 2 - 2)], (wide, wide * .7), gray, hair)


# -- themselves -------------------------------------------------------------------------------


def _hairy(p, do, pose, white=False):
    """The one from New Paltz, with a cousin in the Himalayas who's white, and has horns."""
    sway, bob, left, right, *_ = pose
    gray, hair, x = 1. if white else .66, 3 if white else 7, sway
    far, near = (right, left) if do == "walk" else (None, None)
    if far:
        p.limb(_elbow((x + 4, 44 + bob), far, 2), 6, gray, hair)
    _legs(p, pose, 24 + bob, 9, gray, hair)
    p.shape([(x - 13, 46 + bob), (x - 11, 30 + bob), (x * .5 - 9, 18 + bob), (x * .5 + 9, 18 + bob), (x + 11, 30 + bob), (x + 13, 46 + bob), (x + 6, 51 + bob), (x - 6, 51 + bob)], gray, hair)
    hx = x + (5 if do == "walk" else -sway * .4)
    if white:
        for side in (-1, 1):
            p.limb([(hx + side * 5, 62 + bob), (hx + side * 9, 66 + bob), (hx + side * 8, 71 + bob)], (4, 2), .5)
    p.shape([(hx - 8, 52 + bob), (hx - 7, 62 + bob), (hx, 70 + bob), (hx + 7, 62 + bob), (hx + 8, 52 + bob), (hx, 46 + bob)], gray, hair)
    u = hx + (3 if do == "walk" else 0)
    p.oval(u, 56 + bob, 6, 6, 0 if white else .12)
    for e in ((2,) if do == "walk" else (-4, 2)):
        p.dab(u + e, 59 + bob, 2, 2, True)
    p.dab(u - 2, 53 + bob, 5 if do != "dance" else 5, 1, True)
    if do == "dance":
        p.dab(u - 1, 52 + bob, 3, 1, True)
    if near:
        p.limb(_elbow((x - 3, 44 + bob), near, -2), 7, gray, hair)
    else:
        for side, hand in ((-1, left), (1, right)):
            p.limb(_elbow((x + side * 12, 45 + bob), (hand[0], hand[1] + bob), side * 4), (8, 6), gray, hair)


def _mothman(p, do, pose):
    sway, bob, left, right, *_ = pose
    x, flap = sway, (left[1] + right[1]) / 2 - 18
    for side, hand in ((-1, left), (1, right)):
        up = (hand[1] - 18) * .4 if do == "dance" else (4 if pose in (WALK[1], WALK[3]) else 0)
        p.shape([(x + side * 5, 50 + bob), (side * 22, 62 + up), (side * 42, 58 + up), (side * 46, 34 + up * .8), (side * 37, 24 + up * .6), (side * 32, 30 + up * .6), (side * 25, 14 + up * .4), (side * 18, 24 + up * .3), (side * 11, 10), (x + side * 5, 22 + bob)], .2)
        for to in ((side * 40, 52 + up), (side * 33, 32 + up * .6), (side * 21, 26 + up * .4)):
            p.limb([(x + side * 6, 46 + bob), to], 1.4, None, bend=False)
        p.limb([(x + side * 3, 66 + bob), (x + side * 7, 72 + bob), (x + side * 11, 74 + bob)], (2, 3), .2)
    _legs(p, pose, 18 + bob, 5, .1, foot=5, x=x * .4)
    p.shape([(x - 9, 50 + bob), (x - 7, 26 + bob), (x * .5, 12 + bob), (x + 7, 26 + bob), (x + 9, 50 + bob), (x, 56 + bob)], .1)
    p.oval(x, 58 + bob, 11, 10, .1)
    u = x + (2 if do == "walk" else 0)
    for side in (-1, 1):
        p.oval(u + side * 5, 58 + bob, 3.6, 4.2, None)
        p.dab(u + side * 5, 59 + bob, 1, 2)


def _devil(p, do, pose):
    """The Leeds family's thirteenth, of the Pine Barrens, 1735: the head of a horse, the wings of a bat, hooves, and a tail with a point."""
    sway, bob, left, right, *_ = pose
    x, walks = sway, do == "walk"
    wag = 6 if pose in (DANCE[0], DANCE[4], DANCE[5], WALK[0]) else -4
    for side, hand in ((-1, left), (1, right)):             # wings, with fingers in them
        up = (hand[1] - 24) * .35 if do == "dance" else (5 if pose in (WALK[1], WALK[3]) else 0)
        tip = side * 43, 66 + up
        p.shape([(x + side * 6, 46 + bob), (side * 20, 62 + up), tip, (side * 45, 48 + up), (side * 40, 36 + up), (side * 35, 45 + up), (side * 28, 28 + up * .7), (side * 23, 40 + up * .7), (side * 15, 24 + up * .4), (x + side * 7, 34 + bob)], .35, sharp=True)
        for to in ((side * 40, 38 + up), (side * 28, 30 + up * .7), (side * 16, 27 + up * .4)):
            p.limb([(side * 20, 60 + up), to], 1.2, None, bend=False)
    p.limb([(x - 4, 20 + bob), (-16, 10), (-27, 12), (-32, 22 + wag)], (4, 2), .6)
    p.shape([(-32, 34 + wag), (-38, 24 + wag), (-32, 26 + wag), (-26, 24 + wag)], .6, sharp=True)
    for (fx, fy), side in ((pose[4], -1), (pose[5], 1)):    # knees that go the wrong way, and hooves
        p.limb([(x * .5 + side * 4, 24 + bob), (fx * .7 + side * 3, 15 + fy * .6), (fx * .9 - (4 if walks else side * 2), 9 + fy), (fx, fy + 4)], (8, 4), .6, bend=False)
        p.shape([(fx - 3, fy + 5), (fx + 3, fy + 5), (fx + 5, fy), (fx - 4, fy)], 0, sharp=True)
    p.shape([(x - 9, 46 + bob), (x - 7, 30 + bob), (x * .5 - 7, 19 + bob), (x * .5 + 7, 19 + bob), (x + 7, 30 + bob), (x + 9, 46 + bob), (x, 51 + bob)], .6)
    p.shape([(x - 4, 42 + bob), (x - 4, 24 + bob), (x + 4, 24 + bob), (x + 4, 42 + bob)], .9)
    for side, hand in ((-1, left), (1, right)):             # short ones
        hx, hy = x + side * 9 + (hand[0] - side * 12) * .3, 34 + (hand[1] - 18) * .45 + bob
        p.limb(_elbow((x + side * 8, 42 + bob), (hx, hy), side * 3), 4, .6)
    y = 58 + bob
    if walks:                                               # from the side: a long face
        p.limb([(x + 1, 48 + bob), (x + 4, 58 + bob)], (9, 8), .6)
        for side in (0, 3):
            p.limb([(x + 2 + side, y + 5), (x - 2 + side, y + 13), (x + 3 + side, y + 17)], (3, 1.5), None)
        p.shape([(x, y + 5), (x + 9, y + 6), (x + 21, y - 4), (x + 21, y - 9), (x + 14, y - 9), (x + 4, y - 5)], .6)
        p.limb([(x + 1, y + 4), (x - 4, y + 9)], (4, 2), .6)
        p.dab(x + 8, y + 3, 2, 2, True); p.dab(x + 18, y - 4, 1, 1, False)
        return
    p.limb([(x, 47 + bob), (x, 55 + bob)], 9, .6)
    for side in (-1, 1):
        p.limb([(x + side * 4, y + 6), (x + side * 10, y + 11), (x + side * 8, y + 19)], (4, 2), None)
        p.shape([(x + side * 6, y + 5), (x + side * 16, y + 6), (x + side * 8, y + 1)], .6)
    p.shape([(x - 8, y + 7), (x, y + 9), (x + 8, y + 7), (x + 7, y - 1), (x + 5, y - 10), (x, y - 13), (x - 5, y - 10), (x - 7, y - 1)], .6)
    p.shape([(x - 5, y - 5), (x + 5, y - 5), (x + 5, y - 11), (x, y - 13), (x - 5, y - 11)], .9)
    for side in (-1, 1):
        p.oval(x + side * 4, y + 2, 2.4, 2.4, None); p.dab(x + side * 4, y + 2, 1, 2)
        p.dab(x + side * 2, y - 7, 1, 2)


def _flatwoods(p, do, pose, k):
    """West Virginia, 1952. Ten feet tall, with a hood like the ace of spades, and it doesn't walk: it floats."""
    sway, bob = pose[0] * 1.4, 4 + 3 * np.sin(k * np.pi / 2)
    x = sway
    p.shape([(x - 10, 40 + bob), (-20 - sway * .3, 12 + bob), (-22 - sway * .5, 2 + bob), (-12 - sway * .5, 5 + bob), (-6 - sway * .5, 1 + bob), (-sway * .5, 5 + bob), (6 - sway * .5, 1 + bob), (12 - sway * .5, 5 + bob), (22 - sway * .5, 2 + bob), (20 - sway * .3, 12 + bob), (x + 10, 40 + bob)], .35)
    for u in (-9, -3, 3, 9):
        p.limb([(x * .8 + u * .6, 36 + bob), (u * 1.5 - sway * .3, 9 + bob)], 1.2, None, bend=False)
    for side, hand in ((-1, pose[2]), (1, pose[3])):
        hx, hy = hand[0] * 1.15, hand[1] * .9 + 6 + bob
        p.limb(_elbow((x + side * 9, 40 + bob), (hx, hy), side * 4), 3, .8)
        for a in (-3, 0, 3):
            p.limb([(hx, hy), (hx + a + side * 2, hy + (6 if hand[1] > 40 else -6))], 1.6, None, bend=False)
    p.shape([(x - 12, 46 + bob), (x, 36 + bob), (x + 12, 46 + bob), (x + 10, 41 + bob), (x - 10, 41 + bob)], .35)
    p.shape([(x, 78 + bob * .4), (x + 6, 68 + bob), (x + 17, 58 + bob), (x + 15, 46 + bob), (x + 5, 43 + bob), (x - 5, 43 + bob), (x - 15, 46 + bob), (x - 17, 58 + bob), (x - 6, 68 + bob)], .2)
    u = x + (3 if do == "walk" else 0)
    p.oval(u, 54 + bob, 9, 9, .75)
    for side in (-1, 1):
        p.oval(u + side * 4, 55 + bob, 2.6, 3, 0)
        p.dab(u + side * 4, 56 + bob, 1, 1, True)


def _nessie(p, do, pose, k):
    """What there is of her above the water, and some of the loch."""
    sway, bob = pose[0] * 1.6, 3 * np.sin(k * np.pi / 2 + 1)
    lift = lambda n: bob * np.sin(n * 1.3 + k * np.pi / 2)
    p.limb([(-40, 0), (-44, 12), (-40, 22 + 2 * lift(3))], (6, 2), .6)
    for n, (x, r) in enumerate(((-26, 11), (-4, 14))):
        p.shape([(x - r, -4), (x - r * .8, r * .8 + lift(n)), (x, r * 1.3 + lift(n)), (x + r * .8, r * .8 + lift(n)), (x + r, -4)], .6)
        for u in (-4, 3):
            p.oval(x + u, r * .6 + lift(n) + (u > 0) * 3, 1.6, 1.6, 0)
    hx, hy = 25 + sway * 1.5, 58 + bob
    p.limb([(14, -4), (13, 14), (19, 34), (hx - 4 - sway, 48 + bob), (hx - 4, hy)], (16, 8), .6)
    for u in (-6, -1):
        p.limb([(hx + u, hy + 5), (hx + u - 1, hy + 11)], (2, 3), .6, bend=False)
    if do == "walk":
        p.shape([(hx - 9, hy + 3), (hx - 1, hy + 7), (hx + 8, hy + 4), (hx + 16, hy), (hx + 14, hy - 5), (hx + 2, hy - 5), (hx - 8, hy - 4)], .6)
        p.dab(hx + 1, hy + 4, 2, 2, True); p.dab(hx + 11, hy + 1, 1, 1); p.dab(hx + 5, hy - 2, 8, 1)
    else:
        p.shape([(hx - 12, hy), (hx - 9, hy + 7), (hx + 5, hy + 7), (hx + 8, hy), (hx + 5, hy - 7), (hx - 9, hy - 7)], .6)
        for side in (-1, 1):
            p.oval(hx - 2 + side * 5, hy + 3, 2.6, 2.8, None); p.dab(hx - 2 + side * 5, hy + 3, 1, 2)
        p.dab(hx - 7, hy - 3, 10, 1); p.dab(hx - 8, hy - 2); p.dab(hx + 3, hy - 2)
    water = [(x, 5 + 1.6 * np.sin(x * .32 + k * np.pi / 2)) for x in range(-48, 49, 2)]
    p.shape([*water, (48, -4), (-48, -4)], 0, sharp=True)
    for x in range(-40, 44, 16):
        p.limb([(x + k % 2 * 4, 1.5), (x + 6 + k % 2 * 4, 1.5)], 1.2, None, bend=False)


def _jackalope(p, do, pose, k):
    """Douglas, Wyoming. It can sing, they say, but only at night, by the fire."""
    sway, _, left, right, *_ = pose
    if do == "walk":                                        # a hop
        bob, reach = (0, 7, 11, 5)[k], (0, 3, 5, 2)[k]
        p.oval(-23, 16 + bob, 4, 4, None)
        p.limb([(-10, 12 + bob), (-17 + reach * -1, 4 + bob * .8), (-9 - reach * 2, 2 + bob * .6)], (9, 4), .5)
        p.shape([(-22, 14 + bob), (-14, 26 + bob), (4, 25 + bob), (13, 17 + bob), (6, 7 + bob), (-14, 6 + bob)], .5)
        p.limb([(6, 12 + bob), (10 + reach, 2 + bob * .7)], (6, 3), .5)
        hx, hy = 16, 28 + bob
        for u, tall in ((-5, 17), (-9, 14)):
            p.limb([(hx + u + 3, hy + 5), (hx + u - 5, hy + tall)], (4, 5), .5)
        _antler(p, hx + 2, hy + 6, 1, .7)
        p.oval(hx, hy, 9, 7.5, .5); p.dab(hx + 2, hy + 3, 2, 2, True); p.dab(hx + 8, hy, 2, 2)
        return
    x, bob = sway, (3 if k % 2 else 0) if do == "dance" else 0
    for side in (-1, 1):
        p.oval(x * .4 + side * 10, 3 + (4 if do == "dance" and (k // 2 + (side > 0)) % 2 else 0), 8, 4, .5)
    p.oval(x * .6, 15 + bob, 13, 14, .5); p.oval(x * .6, 13 + bob, 7, 9, 1.)
    hx, hy = x, 38 + bob
    for side in (-1, 1):
        flop = 8 if do == "dance" and (k // 2 + (side > 0)) % 2 else 2
        p.limb([(hx + side * 7, hy + 6), (hx + side * 13, hy + 16), (hx + side * (13 + flop), hy + 27 - flop)], (5, 6), .5)
        _antler(p, hx + side * 3, hy + 8, side, 1.)
    p.oval(hx, hy, 12, 10, .5)
    for side, hand in ((-1, left), (1, right)):
        p.limb([(x * .8 + side * 9, 24 + bob), (side * 14 + (hand[0] - side * 15) * .3, 20 + (hand[1] - 18) * .45 + bob)], (6, 5), .5)
        p.oval(hx + side * 5, hy + 2, 2.8, 3.2, 0); p.dab(hx + side * 5, hy + 3, 1, 1, True)
    p.oval(hx, hy - 4, 5, 3.6, 1.); p.dab(hx - 1, hy - 2, 3, 2); p.dab(hx - 1, hy - 6, 1, 3); p.dab(hx + 1, hy - 6, 1, 3)


def _antler(p, x, y, side, s):
    p.limb([(x, y), (x + side * 3 * s, y + 9 * s), (x + side * 1 * s, y + 20 * s)], (3, 1.6), None)
    for a, b in ((6, 7), (12, 7)):
        p.limb([(x + side * 2.5 * s, y + a * s), (x + side * 8 * s, y + (a + b) * s)], (2, 1.4), None, bend=False)


def _tsuchinoko(p, do, pose, k):
    """Japan. A snake that swallowed a bottle, or a beer bottle that swallowed a snake. It tells lies, and likes a drink. There's a reward."""
    if do == "walk":                                        # it goes like an inchworm
        hump = (0, 6, 11, 6)[k]
        p.limb([(-24, 6), (-34, 4), (-41, 8)], (7, 2), .5)
        p.shape([(-27, 3), (-18, 14 + hump), (0, 20 + hump), (15, 14 + hump * .4), (17, 5), (0, 0 + hump * .6), (-20, 0)], .5)
        x, y = 26, 15 + hump * .5
        p.limb([(12, 9 + hump * .3), (x - 4, y)], 9, .5)
        p.shape([(x - 9, y), (x - 3, y + 8), (x + 8, y + 5), (x + 13, y - 1), (x + 6, y - 6), (x - 5, y - 6)], .5)
        p.dab(x + 2, y + 4, 2, 2, True); p.limb([(x + 12, y - 2), (x + 19, y - 2 + k % 2 * 3)], 1.2, None, bend=False)
        rows = [(u, 11 + hump * (1 - abs(u + 3) / 22)) for u in (-16, -7, 2, 10)]
    else:
        sway, lift = pose[0] * 1.5, (3 if k % 2 else 0) if do == "dance" else 0
        wag = 8 if k // 2 % 2 else 0
        p.limb([(-16, 7), (-28, 5), (-34, 13 + wag)], (8, 2), .5)
        p.shape([(-23, 2), (-20, 17), (-4, 25 + lift), (13, 21), (21, 9), (16, 0), (-14, 0)], .5)
        x, y = 3 + sway, 42 + lift
        p.limb([(2, 14), (4 - sway * .4, 28), (x, y)], (17, 9), .5)
        p.shape([(x - 13, y + 1), (x - 8, y + 9), (x + 8, y + 9), (x + 13, y + 1), (x + 6, y - 7), (x - 6, y - 7)], .5)
        for side in (-1, 1):
            p.oval(x + side * 6, y + 4, 3, 3.2, None); p.dab(x + side * 6, y + 5, 1, 3)
        p.dab(x - 5, y - 2, 11, 1)
        if k % 4 < 2:
            p.limb([(x, y - 3), (x, y - 10)], 1.6, None, bend=False); p.limb([(x - 2, y - 13), (x, y - 10), (x + 2, y - 13)], 1.2, None, bend=False)
        rows = [(-15, 11), (-5, 17 + lift), (11, 13)]
    for u, v in rows:                                       # its marks
        p.oval(u, v, 3, 2.4, 0)


WHO = dict(bigfoot=_hairy, yeti=functools.partial(_hairy, white=True), mothman=_mothman, devil=_devil, flatwoods=_flatwoods, nessie=_nessie, jackalope=_jackalope, tsuchinoko=_tsuchinoko)
WHOLE = "flatwoods", "nessie", "jackalope", "tsuchinoko"    # the ones who aren't put together from two arms and two legs


@functools.lru_cache(400)
def look(who, do="stand", k=0, outline=False):
    k %= STEPS[do]
    if who == "bigfoot" and do != "dance" and not outline:  # he has a portrait already
        return tuple(np.pad(a, ((TALL - 1 - a.shape[0], 1), (22, 22))) for a in bigfoot.picture(bigfoot.STAND if do == "stand" else (0, 1, 2, 1)[k]))
    p = _Doll(outline)
    pose = STAND if do == "stand" else WALK[k] if do == "walk" else DANCE[k]
    WHO[who](p, do, pose, k) if who in WHOLE else WHO[who](p, do, pose)
    return p.ink, p.mask


def line(who):
    return look(who, "stand", 0, True)


def dance(who, t):
    return look(who, "dance", int(t * 5))


def walk(who, t):
    return look(who, "walk", int(t * 6))


def flipped(pic):
    return tuple(a[:, ::-1] for a in pic)


_deck = []


def deal(among=None):
    """Who's next. among: only these."""
    left = [w for w in _deck if among is None or w in among]
    if not left:
        _deck.extend(random.sample(list(WHO), len(WHO)))
        left = [w for w in _deck if among is None or w in among]
    _deck.remove(left[0])
    return left[0]


# -- and how they turn up --------------------------------------------------------------------------


hiding = False                                              # True: nobody comes. For tests that compare pictures
STARE = 2.2                                                 # seconds they look at you
WOODS = "bigfoot", "devil", "mothman", "flatwoods", "jackalope"                    # who lives where there are trees


class Somebody:
    """Whether anybody's there, this time. One time in `odds`, and then one of those among, or anyone."""

    def __init__(self, odds, among=None):
        self.odds, self.among, self.who, self.last = odds, among, None, None

    def now(self, t):
        """t: seconds since this picture came on. Each time it does, it's a new chance."""
        if self.last is None or t < self.last:
            self.who = deal(self.among) if not hiding and random.randrange(self.odds) == 0 else None
        self.last = t
        return self.who


class Sighting(Somebody):
    """Now and then somebody walks by, stops halfway, looks at you, and goes on."""

    def draw(self, f, t, ground, left, right, long, times=1):
        """t: seconds since this picture came on, for `long` of them. ground: where their feet are. They keep between left and right."""
        who = self.now(t)
        t, going = t - 1, long - 2 - STARE
        if not who or not 0 < t < long - 2:
            return
        half = going / 2
        done = min(t, half) if t < half + STARE else t - STARE
        ink, mask = art.bigger(look(who) if half <= t < half + STARE else walk(who, done), times)
        wide = ink.shape[1]
        art.stamp(f[:, left:right], (ink, mask), round(-wide + (right - left + wide) * done / going), ground - ink.shape[0] + 2 * times)


PEEK = 4.4                                                  # seconds


def peek(f, who, t, side=1, foot=H + 40, times=3, reach=.74):
    """Somebody leans in from the side (1: the right, -1: the left), looks, and leans out again. t: 0 to PEEK."""
    if not 0 < t < PEEK:
        return
    k = min(t / .7, 1, (PEEK - t) / .45)
    k = k * k * (3 - 2 * k)
    blink = 1.7 < t < 1.85
    pic = art.bigger(look(who) if who != "nessie" or side < 0 else flipped(look(who)), times)      # her head comes first
    (ink, mask), w, h = turned(pic, side * 16 * k, 1.)      # leaning
    x = W + w + 4 - (w * 2 * reach + 4) * k if side > 0 else -w - 4 + (w * 2 * reach + 4) * k
    art.stamp(f, (ink, mask), round(x - w), round(foot - 2 * h + 5 * np.sin(t * 3) + 4 * blink))


class Peek:
    """Now and then somebody looks in. odds: one time in so many."""

    def __init__(self, odds, among=None):
        self.among, self.odds, self.who = among, odds, None

    def begin(self, long):
        """Somebody may turn up in the next `long` seconds."""
        self.who = deal(self.among) if long > PEEK + 1 and not hiding and random.randrange(self.odds) == 0 else None
        self.when, self.side = random.uniform(.5, max(long - PEEK - .3, .6)), random.choice((-1, 1))

    def draw(self, f, t, **how):
        if self.who:
            peek(f, self.who, t - self.when, self.side, **how)
