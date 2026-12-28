"""A fortune teller's stage: the curtain that the Horoscope opens and closes with, and the ways it gets from one sign to the next, which sparkle.

The ways are HyperCard's, mostly: a wipe, an iris, checkerboard, blinds. Each is a number from 0 to 1 per pixel, like transitions.EFFECTS: when it changes."""
import functools

import numpy as np

from paint import black, pen, shape
from screen import H, W, bayer

TAU, FPS = 2 * np.pi, 30
_Y, _X = np.mgrid[0:H, 0:W].astype(float)
HALF = W // 2


def ease(k):
    k = min(max(k, 0), 1)
    return k * k * (3 - 2 * k)


# -- what's on the cloth ------------------------------------------------------------------


def spark(d, x, y, r, wide=1., ink=1, edge=1):
    """A star with four points. wide: how squashed it is, on a fold."""
    pts = [(x + r * wide * np.sin(k * np.pi / 4) * (1 if k % 2 == 0 else .26), y - r * np.cos(k * np.pi / 4) * (1 if k % 2 == 0 else .26)) for k in range(8)]
    if edge:
        d.line([*pts, pts[0], pts[1]], 1 - ink, 1 + 2 * edge)
    d.polygon(pts, ink)


def star(d, x, y, r, wide=1., turn=0.):
    pts = [(x + (r if k % 2 == 0 else r * .42) * wide * np.sin(k * np.pi / 5 + turn), y - (r if k % 2 == 0 else r * .42) * np.cos(k * np.pi / 5 + turn)) for k in range(10)]
    d.line([*pts, pts[0], pts[1]], 0, 5); d.polygon(pts, 1)


def crescent(d, x, y, r, wide=1., flip=1):
    """The moon, with a point at the top and at the bottom."""
    out = [(x + flip * r * wide * np.cos(a), y + r * np.sin(a)) for a in np.linspace(-2.2, 2.2, 25)]
    back = [(x + flip * r * wide * (-.36 + .78 * np.cos(a)), y + r * .8 * np.sin(a) / np.sin(1.9)) for a in np.linspace(1.9, -1.9, 25)]
    pts = [(2 * x - u, v) for u, v in out + back]
    d.line([*pts, pts[0], pts[1]], 0, 5); d.polygon(pts, 1)


@functools.lru_cache(1)
def _things():
    """[(what, how far from the middle of the stage, how far down, how large)] on one half, in rows that don't line up."""
    rng, out = np.random.default_rng(12), []
    kinds = "crescent", "spark", "star", "dot", "spark", "crescent", "star", "spark"
    n = 0
    for row, v in enumerate(range(66, H, 52)):
        for u in range(26 + 32 * (row % 2), HALF + 20, 64):
            if u > 36 and np.hypot(u, v - H / 2) > 104:     # there's the braid, and the medallion
                kind = kinds[n % len(kinds)]
                out.append((kind, u + rng.uniform(-6, 6), v + rng.uniform(-6, 6), dict(crescent=19, star=15, spark=17, dot=4)[kind]))
            n += 1
    return out


def _medallion(d, x, y, t):
    """The sun with its eyes shut, and rays that go round. Half of it's on each side of the curtain."""
    for k in range(16):
        a, r = k * TAU / 16 + t * .5, 92 if k % 2 == 0 else 76
        pts = [(x + 58 * np.cos(a - .15), y + 58 * np.sin(a - .15)), (x + r * np.cos(a), y + r * np.sin(a)), (x + 58 * np.cos(a + .15), y + 58 * np.sin(a + .15))]
        d.line([*pts, pts[0]], 0, 5); d.polygon(pts, 1)
    d.ellipse((x - 58, y - 58, x + 58, y + 58), 0); d.ellipse((x - 55, y - 55, x + 55, y + 55), 1); d.ellipse((x - 49, y - 49, x + 49, y + 49), None, 0, 2)
    for side in (-1, 1):
        ex = x + side * 20
        d.arc((ex - 13, y - 22, ex + 13, y), 20, 160, 0, 3)                             # asleep, or in a trance
        for q in (40, 65, 90, 115, 140):
            c, s = np.cos(np.radians(q)), np.sin(np.radians(q))
            d.line((ex + 13 * c, y - 11 + 11 * s, ex + 18 * c, y - 11 + 17 * s), 0, 2)
        d.arc((ex - 14, y - 36, ex + 14, y - 14), 205, 335, 0, 3)
    d.line([(x - 3, y - 12), (x - 8, y + 10), (x + 4, y + 12)], 0, 3)
    d.arc((x - 18, y + 4, x + 18, y + 32), 25, 155, 0, 4)


def cloth(f, c, lag, t, top=1.):
    """Draw both halves over a picture, each c dots wide. lag: how far their bottom edges are behind. top: how much of the valance is down."""
    far = np.minimum(c - lag * (_Y / H) ** 2, HALF)
    x = np.minimum(_X, W - 1 - _X)                          # from the nearest side
    mask = x < far
    if c > 4:
        k = max(c, 1) / HALF                                # the narrower it is, the deeper its folds
        fold = .5 + .5 * np.cos(x / np.maximum(far, 1) * HALF * TAU / 37 + .5 * np.sin(_Y / 70) + .25 * np.sin(t * 3 + x / 60))
        ink = bayer(.02 + .42 * fold ** 3, 4)
        edge = far - x
        ink = np.where(edge < 11, (edge < 3) | (edge > 8) | ((_Y.astype(int) // 6) % 2 == 0), ink)       # a braid down each edge
        g = np.where(mask, ink, False)
        with pen(g) as d:
            for what, u, v, r in _things():
                at = c - lag * (v / H) ** 2 - u * k
                if at < -20 or k < .16:
                    continue
                twinkle = 1 + .28 * np.sin(t * 7 + u + v)
                for px, flip in ((at, 1), (W - 1 - at, -1)):
                    if what == "crescent":
                        crescent(d, px, v, r, max(k, .3), flip)
                    elif what == "star":
                        star(d, px, v, r, max(k, .3), .2 * np.sin(t * 2 + u))
                    elif what == "spark":
                        spark(d, px, v, r * twinkle, max(k, .3))
                    else:
                        d.ellipse((px - 4, v - 4, px + 4, v + 4), 1, 0)
        seam = c - lag * .25
        left = _X < HALF
        for side, mx in ((left, seam), (~left, W - seam)):
            h = g.copy()
            with pen(h) as d:
                _medallion(d, mx, H / 2, t)
            g[side] = h[side]
        f[mask] = g[mask]
    if top > 0:
        down = 34 * top
        with pen(f) as d:                                   # what the curtain hangs from
            for n in range(9):
                x0 = n * 64 - 32
                d.pieslice((x0 - 2, down - 44, x0 + 66, down + 16), 0, 180, 0); d.pieslice((x0, down - 44, x0 + 64, down + 13), 0, 180, 1); d.pieslice((x0 + 5, down - 44, x0 + 59, down + 6), 0, 180, 0)
                d.line((x0, down - 10, x0, down + 12), 1, 3); d.ellipse((x0 - 4, down + 10, x0 + 4, down + 20), 1, 0)
                spark(d, x0 + 32, down - 12, 9 + 3 * np.sin(t * 6 + n), 1, 1, 0)
            d.rectangle((0, -60, W, down - 28), 0); d.line((0, down - 27, W, down - 27), 1, 2)
    return f


CLOSE, HOLD, OPEN = 26, 20, 34                              # frames


def curtain(a, b, play=lambda name: None):
    """It closes in front of one picture, and opens on the other. play: what makes the chimes on it sound."""
    n = 0
    play("Chimes, Falling")
    for k in range(1, CLOSE + 1):
        q = k / CLOSE
        yield cloth(a.copy(), HALF * ease(q), 46 * np.sin(np.pi * min(q, 1)), n / FPS, ease(q * 2.5))
        n += 1
    for k in range(HOLD):
        yield cloth(b.copy(), HALF, 0, n / FPS)
        n += 1
    play("Chimes, Rising")
    for k in range(1, OPEN + 1):
        q = k / OPEN
        yield cloth(b.copy(), HALF * (1 - ease(q)), -46 * np.sin(np.pi * q) * (1 - q), n / FPS, 1 - ease((q - .6) * 2.5))
        n += 1


# -- from one sign to the next ---------------------------------------------------------------


def _scaled(a):
    return (a - a.min()) / (a.max() - a.min())


def _field(name):
    x, y = _X - W / 2, _Y - H / 2
    far, way = np.hypot(x, y), np.arctan2(x, -y) % TAU
    if name == "diamond":                                   # one, that opens
        return _scaled(abs(x) + abs(y) * 1.4)
    if name == "diamonds":                                  # many, from the left
        return _scaled(abs(_X % 64 - 32) + abs(_Y % 57 - 28.5) * 1.12 + _X * .35)
    if name == "wave":
        return _scaled(_X + 34 * np.sin(_Y / 34) + 14 * np.sin(_Y / 13))
    if name == "star":                                      # five points, that turn as it grows
        a = (way - far / 500) % (TAU / 5) - TAU / 10
        return _scaled(far * (np.cos(TAU / 10 - abs(a)) + .9 * abs(a)) / (1.02 - .55 * abs(abs(a) * 5 / np.pi)) ** 0.8)
    if name == "moon":                                      # it comes up, and there's the next one
        return _scaled(np.hypot(x, _Y - H - 60))
    if name == "swirl":
        return _scaled((way + far / 95) % TAU + far / 900)
    if name == "checkerboard":
        return _scaled((_X % 64 / 64 + (_X // 64 + _Y // 57) % 2) + _X / W * .4)
    return _scaled(_Y % 38 / 38 + _Y / H * .7)              # blinds


WAYS = "diamond", "wave", "star", "diamonds", "moon", "checkerboard", "swirl", "blinds"
_field = functools.lru_cache(len(WAYS))(_field)
SPARKS = 200


@functools.lru_cache(16)
def _sparks(way):
    """Where they'd be, and when that place changes: [(x, y, when, how large)]"""
    rng, e = np.random.default_rng(len(way)), _field(way)
    xs, ys = rng.integers(0, W, SPARKS), rng.integers(0, H, SPARKS)
    return [(x, y, e[y, x], r) for x, y, r in zip(xs.tolist(), ys.tolist(), rng.uniform(5, 17, SPARKS).tolist())]


def change(a, b, k, way):
    """From one picture to another, k of the way, 0 to 1, with stars along where it's changing, and a few that stay behind a moment."""
    edge = k * 1.16 - .02                                   # so the last ones have time to go out
    new = _field(way) < edge
    f = np.where(new, b, a)
    rim = np.zeros_like(new)                                # a bright line, or you'd never see what shape it is
    rim[2:-2, 2:-2] = new[2:-2, 2:-2] & ~(new[4:, 2:-2] & new[:-4, 2:-2] & new[2:-2, 4:] & new[2:-2, :-4])
    f |= rim
    with pen(f) as d:
        for x, y, when, r in _sparks(way):
            since = edge - when
            if -.02 < since < .13:
                spark(d, x, y, r * np.sin(np.pi * (since + .02) / .15))
    return f
