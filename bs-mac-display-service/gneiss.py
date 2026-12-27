"""Dr. Ruby Gneiss, who's in charge of the Geology app. It's said "nice". She has a hat, a hammer and an opinion."""
import functools

import numpy as np
from PIL import Image, ImageDraw

import art
from creatures import smooth
from paint import lines, pen
from screen import W, bayer, font

FINE, WIDE, TALL, MID = 4, 124, 122, 58
TALK = 34                                                   # letters a second
STEP, ROWS, ROOM = 26, 3, 372                               # her words: a line's height, how many, and how wide
BOX = 116, 256, 506, 338


class _Cut:
    """Paper, cut out and put down piece by piece, each with a black edge."""

    def __init__(self):
        self.ink, self.mask = np.zeros((TALL, WIDE), bool), np.zeros((TALL, WIDE), bool)

    def _put(self, draw, gray, edge=True):
        im = Image.new("L", (WIDE * FINE, TALL * FINE), 0)
        draw(ImageDraw.Draw(im))
        m = np.asarray(im.resize((WIDE, TALL), Image.BOX)) > 120
        if edge:
            p = np.pad(m, 1)
            fat = p[1:-1, 1:-1] | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
            self.ink[fat] = False
            self.mask |= fat
        self.ink[m] = bayer(np.full(m.shape, float(gray)))[m]
        self.mask |= m

    @staticmethod
    def _at(p):
        return (MID + p[0]) * FINE, (TALL - 2 - p[1]) * FINE

    def shape(self, points, gray=1., soft=True, edge=True):
        points = [self._at(p) for p in (smooth(points, n=8) if soft else points)]
        self._put(lambda d: d.polygon(points, 255), gray, edge)

    def oval(self, x, y, a, b, gray=1., edge=True):
        (x0, y1), (x1, y0) = self._at((x - a, y - b)), self._at((x + a, y + b))
        self._put(lambda d: d.ellipse((x0, y0, x1, y1), 255), gray, edge)

    def limb(self, points, wide, gray=1., edge=True, bend=True):
        p = np.array(smooth(points, False)) if bend else np.concatenate([np.linspace(a, b, 30) for a, b in zip(points, points[1:])])
        a, b = wide if isinstance(wide, tuple) else (wide, wide)

        def draw(d):
            for q, r in zip(p, np.linspace(a, b, len(p)) / 2 * FINE):
                x, y = self._at(q)
                d.ellipse((x - r, y - r, x + r, y + r), 255)
        self._put(draw, gray, edge)


def _hammer(c, x, y, turn):
    """A geologist's: square at one end, and a pick at the other. x, y: the hand."""
    a, b = np.cos(np.radians(turn)), np.sin(np.radians(turn))
    at = lambda u, v: (x + u * a + v * b, y + v * a - u * b)          # v is along the handle
    c.limb([at(0, -9), at(0, 27)], 4, .75, bend=False)
    c.shape([at(-11, 24), at(-11, 33), at(2, 33), at(10, 31), at(19, 26), at(9, 27), at(3, 25)], 0., False)
    c.shape([at(-10, 25), at(-10, 32), at(-7, 32), at(-7, 25)], 1., False, False)


@functools.lru_cache(64)
def look(pose="point", mouth=0, blink=False, bob=0):
    """(ink, mask). pose: point, hammer, shrug, wave or up."""
    c = _Cut()
    for side in (-1, 1):                                    # boots and trousers
        c.shape([(side * 8 - 7, 0), (side * 8 + 7 + 3 * side, 0), (side * 8 + 8 + 2 * side, 5), (side * 8 + 5, 9), (side * 8 - 5, 9)], .15)
        c.limb([(side * 6, 28 + bob), (side * 8, 8)], (13, 10), .45, bend=False)
    if pose == "hammer":
        _hammer(c, 38, 52 + bob, 24)
    far = dict(point=[(-15, 50), (-25, 40), (-19, 30)], hammer=[(-15, 50), (-26, 40), (-19, 30)], shrug=[(-15, 50), (-30, 42), (-42, 54)], wave=[(-15, 50), (-26, 40), (-19, 30)],
               up=[(-15, 50), (-26, 40), (-19, 30)])[pose]
    c.limb([(x, y + bob) for x, y in far], (12, 9), .8)
    c.oval(far[-1][0], far[-1][1] + bob, 5, 5)
    c.shape([(x, y + bob) for x, y in ((-17, 54), (-19, 38), (-16, 21), (16, 21), (19, 38), (17, 54), (6, 60), (-6, 60))], .8)
    c.shape([(x, y + bob) for x, y in ((-7, 60), (7, 60), (2, 42), (-2, 42))], 1., False)
    c.limb([(-4, 57 + bob), (0, 50 + bob), (4, 57 + bob)], 2, 0., False)                      # a scarf
    for side in (-1, 1):                                    # pockets, full of stones
        c.shape([(side * 11 - 5, 34 + bob), (side * 11 + 5, 34 + bob), (side * 11 + 5, 25 + bob), (side * 11 - 5, 25 + bob)], .9, False)
    near = dict(point=[(15, 50), (28, 46), (44, 58)], hammer=[(15, 50), (28, 42), (38, 52)], shrug=[(15, 50), (30, 42), (42, 54)], wave=[(15, 50), (31, 56), (38, 76 + 6 * (mouth % 2))],
                up=[(15, 50), (28, 58), (33, 82)])[pose]
    c.limb([(x, y + bob) for x, y in near], (12, 9), .8)
    x, y = near[-1][0], near[-1][1] + bob
    if pose == "point":
        c.limb([(x, y), (x + 11, y + 6)], (5, 3.5), 1., bend=False)
    if pose == "up":
        c.limb([(x, y), (x + 2, y + 13)], (5, 3.5), 1., bend=False)
    c.oval(x, y, 5.5, 5.5)
    h = 76 + bob
    for k, (x, y, r) in enumerate(((-15, 2, 8), (15, 2, 8), (-18, -7, 8), (18, -7, 8), (-13, -13, 7), (13, -13, 7))):           # a lot of gray hair
        c.oval(x, h + y, r, r, .55)
    c.oval(0, h, 14.5, 16.5)
    for side in (-1, 1):
        c.oval(side * 6.5, h + 1, 6, 6, 1.)
        if blink:
            c.limb([(side * 6.5 - 3, h + 1), (side * 6.5 + 3, h + 1)], 1.6, 0., False, False)
        else:
            c.oval(side * 6.5 + 1, h + 1, 2, 2.6, 0., False)
    c.limb([(0, h - 3), (2, h - 6), (0, h - 7)], 1.5, 0., False)
    if mouth:
        c.oval(0, h - 11, 4.5, 1.5 + mouth, 0., False)
    else:
        c.limb([(-5, h - 10), (0, h - 12.5), (5, h - 10)], 1.8, 0., False)
    c.shape([(-12, h + 14), (-11, h + 27), (-3, h + 31), (0, h + 29), (3, h + 31), (11, h + 27), (12, h + 14)], .85)              # and the hat
    c.shape([(-12, h + 13), (-12, h + 18), (12, h + 18), (12, h + 13)], .1, False)
    c.shape([(-28, h + 9), (-22, h + 15), (0, h + 16), (22, h + 15), (28, h + 9), (14, h + 11), (0, h + 12), (-14, h + 11)], .85)
    return c.ink, c.mask


def now(text, t, pose="point"):
    """How she looks t seconds into saying something."""
    talking = 0 < t < len(text) / TALK
    return look(pose, int(t * 9) % 3 if talking else 0, t % 3.7 > 3.55, int(t * 4) % 2 if talking else 0)


def says(f, text, t, pose="point", at=(-2, 224)):
    """She's at the bottom left, with her words beside her. They come out as fast as she talks."""
    x0, y0, x1, y1 = BOX
    with pen(f) as d:
        d.rounded_rectangle((x0 + 2, y0 + 2, x1 + 2, y1 + 2), 10, 0)
        d.rounded_rectangle((x0, y0, x1, y1), 10, 1, 0, 2)
        tail = [(x0 + 2, y0 + 20), (x0 - 16, y0 + 30), (x0 + 2, y0 + 38)]
        d.polygon(tail, 1)
        d.line(tail, 0, 2)
        face, whole = font(24, "New York"), rows(text)
        left, y = int(max(t, 0) * TALK), y0 + 2 + (ROWS - len(whole)) * STEP // 2
        for row in whole:
            d.text((0, 0), "", 0)
            lines(d, x0 + 10, y, ROOM + 60, row[:max(left, 0)], face, 0, 1)
            left -= len(row) + 1
            y += STEP
    art.stamp(f, now(text, t, pose), *at)
    return f


@functools.lru_cache(256)
def rows(text):
    from paint import wrapped
    return tuple(wrapped(text, font(24, "New York"), ROOM))
