"""Who's in the sea. All but the duck are drawn here, because Susan Kare never drew them. None are to scale."""
import functools

import numpy as np
from PIL import Image, ImageDraw

import art
from screen import bayer

FINE = 4                                                    # how much larger they're drawn, before they're made this small


class _Pen:
    def __init__(self, w, h):
        self.im = Image.new("L", (w * FINE, h * FINE), 0)
        self.d = ImageDraw.Draw(self.im)

    def shape(self, points, ink=255):
        self.d.polygon([(x * FINE, y * FINE) for x, y in smooth(points)], ink)

    def sharp(self, points, ink=255):
        self.d.polygon([(x * FINE, y * FINE) for x, y in points], ink)

    def limb(self, points, wide, ink=255):
        """A line that can taper: wide is one number, or one at each end."""
        p = np.array(smooth(points, False))
        for (x, y), r in zip(p, np.linspace(*(wide if isinstance(wide, tuple) else (wide, wide)), len(p)) / 2):
            self.d.ellipse([(x - r) * FINE, (y - r) * FINE, (x + r) * FINE, (y + r) * FINE], ink)

    def dot(self, x, y, r, ink):
        self.d.ellipse([(x - r) * FINE, (y - r) * FINE, (x + r) * FINE, (y + r) * FINE], ink)

    def done(self):
        return np.asarray(self.im.resize((self.im.width // FINE, self.im.height // FINE), Image.BOX))


def smooth(points, closed=True, n=12):
    """A curve through all of them."""
    p = np.asarray(points, float)
    p = np.vstack([p[-1], p, p[:2]]) if closed else np.vstack([p[0], p, p[-1]])
    a, b, c, d = p[:-3, None], p[1:-2, None], p[2:-1, None], p[3:, None]
    u = np.linspace(0, 1, n, endpoint=False)[None, :, None]
    out = .5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u ** 2 + (3 * b - a - 3 * c + d) * u ** 3)
    out = out.reshape(-1, 2)
    return out.tolist() if closed else np.vstack([out, p[-2]]).tolist()


def _finish(body, dark=None, shade=1.):
    """(ink, mask): filled, with a white edge, and black all round it to stand out from the water. dark: the parts in black."""
    solid = body > 127
    p = np.pad(solid, 1)
    edge = solid & ~(p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:])
    ink = bayer(np.full(solid.shape, shade)) & solid if shade < 1 else solid.copy()
    ink |= edge
    if dark is not None:
        ink &= ~(dark > 127)
    mask = solid.copy()
    for _ in range(2):
        p = np.pad(mask, 1)
        mask = p[1:-1, 1:-1] | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
    return ink, mask


# Each is (ink, mask, how many dots of it are above the water), going right, for a time in seconds

@functools.lru_cache(8)
def _monster(k):
    a, b = _Pen(196, 124), _Pen(196, 124)
    nod = 3 * np.sin(k * np.pi / 4)
    a.limb([(14, 78), (24, 90), (30, 120)], (5, 12))        # the end of the tail
    for x, r, y in ((58, 20, 76), (102, 23, 70)):
        up = 3 * np.sin(k * np.pi / 4 + x / 20)
        a.shape([(x - r, 122), (x - r * .75, y + 14 + up), (x, y + up), (x + r * .75, y + 14 + up), (x + r, 122)])
    a.limb([(142, 122), (138, 92), (146, 62), (150, 34), (158 + nod, 20)], (30, 13))
    a.shape([(150 + nod, 12), (162 + nod, 7), (176 + nod, 12), (187 + nod, 20), (184 + nod, 28), (168 + nod, 28), (154 + nod, 27)])
    a.limb([(158 + nod, 9), (155 + nod, 1)], 3.5); a.limb([(164 + nod, 9), (163 + nod, 1)], 3.5)
    b.dot(168 + nod, 15, 2.6, 255); b.limb([(172 + nod, 23), (180 + nod, 24), (186 + nod, 22)], 1.6)
    for x, y in ((50, 92), (60, 86), (68, 96), (94, 88), (104, 80), (113, 92), (142, 74), (147, 58), (140, 92), (150, 44)):
        b.dot(x, y, 2.4, 255)
    return *_finish(a.done(), b.done()), 104


def monster(t):
    return _monster(int(t * 4) % 8)


@functools.lru_cache(24)
def _whale(k):
    a, b = _Pen(200, 130), _Pen(200, 130)
    a.shape([(24, 118), (44, 96), (84, 78), (130, 72), (168, 78), (188, 96), (190, 126), (100, 129)])
    flick = 4 * np.sin(k * np.pi / 4)
    a.limb([(40, 112), (24, 92), (20, 74)], (22, 7))
    a.shape([(20, 78), (8, 72 + flick), (0, 56 + flick), (14, 58 + flick), (21, 66), (30, 56 - flick), (44, 54 - flick), (36, 70 - flick)])
    b.dot(164, 98, 2.8, 255)
    b.limb([(188, 106), (174, 110), (152, 106)], 2)
    if k < 16:                                              # there she blows
        up = min(k / 4, 1)
        for side in (-1, 1):
            a.limb([(142, 70), (142 + side * 5, 70 - 38 * up), (142 + side * 20, 70 - 50 * up), (142 + side * 30, 70 - 30 * up)], (5, 3))
    return *_finish(a.done(), b.done(), .62), 100


def whale(t):
    return _whale(int(t * 4) % 24)


@functools.lru_cache(1)
def _fin():
    a = _Pen(72, 78)
    a.shape([(4, 77), (16, 48), (36, 18), (56, 5), (53, 26), (56, 52), (66, 77)])
    return *_finish(a.done(), None, .12), 62


def fin(t):
    return _fin()


@functools.lru_cache(16)
def _dolphin(k):
    """In the middle of a leap, turned k * 15 degrees: up is more than none."""
    a, b = _Pen(130, 130), _Pen(130, 130)
    turn = np.radians(-k * 15)
    at = lambda *pts: [(65 + (x - 60) * np.cos(turn) - (y - 40) * np.sin(turn), 65 + (x - 60) * np.sin(turn) + (y - 40) * np.cos(turn)) for x, y in pts]
    a.shape(at((8, 50), (30, 34), (56, 26), (82, 28), (98, 36), (114, 44), (112, 48), (96, 50), (70, 54), (36, 54)))
    a.sharp(at((50, 30), (46, 12), (70, 28)))
    a.sharp(at((72, 50), (62, 68), (84, 52)))
    a.sharp(at((14, 48), (-2, 38), (4, 52), (-4, 66), (16, 54)))
    b.dot(*at((95, 41))[0], 2, 255); b.limb(at((113, 46), (102, 47), (97, 45)), 1.4)
    return _finish(a.done(), b.done())


LEAP = 2.4                                                  # seconds, and then a rest as long under the water


def dolphin(t):
    p = t % (2 * LEAP) / LEAP
    if p >= 1:
        return None
    ink, mask = _dolphin(round((1 - 2 * p) * 4))
    return ink, mask, 20 + 420 * p * (1 - p)


@functools.lru_cache(4)
def _periscope(way):
    a, b = _Pen(48, 130), _Pen(48, 130)
    a.sharp([(18, 129), (18, 20), (30, 20), (30, 129)])
    a.sharp([(15, 40), (33, 40), (33, 46), (15, 46)])
    a.shape([(12, 4), (30, 3), (36, 6), (36, 26), (30, 29), (14, 28)])
    if way != 2:
        x = (30, 24)[way]
        b.dot(x, 16, 6, 255)
        a.sharp([(34, 8), (42, 6), (42, 26), (34, 24)]) if way == 0 else None
    ink, mask, _ = *_finish(a.done(), b.done()), 0
    if way != 2:
        ink[13:16, x - 1 + (way == 0):x + 2 + (way == 0)] = True
    return ink, mask


def periscope(t):
    """Up, a look round, and down again."""
    up = np.clip(min(t / 2, (18 - t) / 2), 0, 1)
    return *_periscope((0, 0, 1, 1, 2, 1)[int(t / 1.5) % 6]), 92 * up


def duck(t):
    ink, mask = art.cairo("~", 3)
    return ink, mask, len(ink) - 10


@functools.lru_cache(8)
def _bottle(k):
    a, b = _Pen(96, 80), _Pen(96, 80)
    turn = np.radians(-28 + 5 * np.sin(k * np.pi / 4))
    at = lambda *pts: [(44 + (x - 44) * np.cos(turn) - (y - 40) * np.sin(turn), 44 + (x - 44) * np.sin(turn) + (y - 40) * np.cos(turn)) for x, y in pts]
    a.sharp(at((8, 26), (54, 26), (64, 34), (82, 34), (82, 46), (64, 46), (54, 54), (8, 54)))
    b.sharp(at((12, 30), (53, 30), (62, 37), (77, 37), (77, 43), (62, 43), (53, 50), (12, 50)))
    ink, mask = _finish(a.done(), b.done())
    c = _Pen(96, 80)
    c.sharp(at((18, 34), (48, 34), (48, 46), (18, 46)))
    for x in (24, 30, 36, 42):
        c.sharp(at((x, 34), (x + 1.6, 34), (x + 1.6, 46), (x, 46)), 0)
    return ink | (c.done() > 127), mask, 50


def bottle(t):
    """Somebody's written."""
    return _bottle(int(t * 3) % 8)


# Who, and dots a second
ALL = (duck, 5), (monster, 13), (whale, 12), (fin, 30), (dolphin, 34), (periscope, 6), (bottle, 4)
