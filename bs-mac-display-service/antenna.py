"""An airport's radar at night, while the airplanes are being counted: the antenna goes round on its tower, and its signal goes out to an airliner and bounces back."""
import functools

import numpy as np

import art
import macui
from paint import bayer, black, fill, pen, shape, words
from screen import H, W, font

LONG = 3.6                                                  # seconds
SAYS = "Counting the airplanes\u2026"
AXIS, HUB, FIELD = 122, 128, 262                            # the antenna's middle, across and down, and where the field starts
WIDE, TALL, DEEP = 104, 40, 34                              # half of the reflector's width and height, and how far its ends curve forward
TURN = 2.6                                                  # seconds for it to go round
SENT, THERE, BACK = .75, 1.55, 2.45                         # seconds until the signal leaves, hits the airliner, and is back
DISH = AXIS + 30, HUB - 6                                   # where it leaves from


@functools.lru_cache(None)
def _field():
    """What doesn't move: the stars, the hills and the tower."""
    f = black()
    rng = np.random.default_rng(1987)
    f[rng.integers(0, FIELD - 40, 70), rng.integers(0, W, 70)] = True
    x = np.arange(W)
    hills = (FIELD - 12 - 9 * np.sin(x / 47) - 6 * np.sin(x / 19 + 1)).astype(int)
    y = np.arange(H)[:, None]
    f[(y > hills) & (y < FIELD)] = False
    f |= (abs(y - hills) < 1.5) & (y < FIELD)
    fill(f, y * np.ones(W) >= FIELD, .22)
    with pen(f) as d:
        top, foot, y0, y1 = 20, 44, HUB + 58, FIELD + 26    # the tower
        d.polygon([(AXIS - top, y0), (AXIS + top, y0), (AXIS + foot, y1), (AXIS - foot, y1)], 0)
        half = lambda y: top + (foot - top) * (y - y0) / (y1 - y0)
        for s in (-1, 1):
            d.line((AXIS + s * top, y0, AXIS + s * foot, y1), 1, 4)
        steps = np.linspace(y0, y1, 4)
        for a, b in zip(steps, steps[1:]):
            d.line((AXIS - half(a), a, AXIS + half(b), b), 1, 2); d.line((AXIS + half(a), a, AXIS - half(b), b), 1, 2); d.line((AXIS - half(b), b, AXIS + half(b), b), 1, 2)
        d.rectangle((AXIS - 34, y0 - 8, AXIS + 34, y0), 1); d.rectangle((AXIS - 34, y0 - 22, AXIS - 32, y0), 1); d.rectangle((AXIS + 32, y0 - 22, AXIS + 34, y0), 1)
        d.line((AXIS - 34, y0 - 22, AXIS + 34, y0 - 22), 1, 2)
    return f


def _dish(d, turn):
    """The reflector, its horn and what holds them up. turn: 0 faces us, a quarter turn faces right."""
    c, s = np.cos(turn), np.sin(turn)

    def at(u, v, z):                                        # across, up, and forward
        return AXIS + u * c + z * s, HUB - v - (z * c - u * s) * .12, z * c - u * s
    bowl = lambda a, b: at(WIDE * a, TALL * b * (1 - .28 * a ** 4), DEEP * (a * a - .35) + 10 * b * b)
    xy = lambda *ps: [p[:2] for p in ps]
    d.rectangle((AXIS - 9, HUB + 6, AXIS + 9, HUB + 38), 1)
    horn = at(0, -TALL - 4, 62)

    def arm():
        d.line(xy(at(0, -TALL + 4, -6), horn), 0, 9); d.line(xy(at(0, -TALL + 4, -6), horn), 1, 5)
        d.line(xy(horn, at(0, -12, 62)), 0, 9); d.line(xy(horn, at(0, -12, 62)), 1, 5)
        x, y, _ = at(0, -8, 58)
        d.rectangle((x - 8, y - 7, x + 8, y + 7), 1, 0)
    if c < 0:
        arm()
    across, high = np.linspace(-1, 1, 11), np.linspace(-1, 1, 5)
    quads = [[bowl(a, b), bowl(a2, b), bowl(a2, b2), bowl(a, b2)] for a, a2 in zip(across, across[1:]) for b, b2 in zip(high, high[1:])]
    for q in sorted(quads, key=lambda q: sum(p[2] for p in q)):
        (x0, y0), (x1, y1), _, (x3, y3) = xy(*q)
        front = (x1 - x0) * (y3 - y0) - (y1 - y0) * (x3 - x0) < 0
        d.polygon(xy(*q), int(front)); d.line(xy(*q, q[0]), int(not front), 1)
    rim = [bowl(a, -1) for a in across] + [bowl(1, b) for b in high] + [bowl(a, 1) for a in across[::-1]] + [bowl(-1, b) for b in high[::-1]]
    d.line(xy(*rim, rim[0]), 1, 3)
    if c < -.35:                                            # its back: the beams that hold it
        for a, b, a2, b2 in ((-.7, 0, .7, 0), (-.35, -.8, -.35, .8), (.35, -.8, .35, .8)):
            p, q = (at(WIDE * u, TALL * v, DEEP * (u * u - .35) - 8) for u, v in ((a, b), (a2, b2)))
            d.line(xy(p, q), 0, 7); d.line(xy(p, q), 1, 4)
    d.rectangle((AXIS - 16, HUB + 34, AXIS + 16, HUB + 50), 1, 0)
    if c >= 0:
        arm()


def _waves(d, start, end, k, strong):
    """Three arcs on their way from one place to another, k from 0 to 1. strong: how wide they are, at most."""
    way, far = np.degrees(np.arctan2(end[1] - start[1], end[0] - start[0])), np.hypot(end[0] - start[0], end[1] - start[1])
    for n in range(3):
        r = far * k - n * 15
        if 24 < r < far:
            d.arc((start[0] - r, start[1] - r, start[0] + r, start[1] + r), way - 17, way + 17, 0, strong + 4)
            d.arc((start[0] - r, start[1] - r, start[0] + r, start[1] + r), way - 16, way + 16, 1, strong)


def ping(k):
    """The picture at k, 0 to 1."""
    from scenes.plane import JW, jet
    t, f = k * LONG, _field().copy()
    ink, mask = jet()
    x, y = round(W - 214 - 26 * k * LONG / 3), round(34 + 6 * k)
    nose = x + JW // 3, y + 56
    if THERE < t < THERE + .3 and int(t * 20) % 2:          # got it
        ink = ~ink & mask
    art.stamp(f, (ink, mask), x, y)
    with pen(f) as d:
        _dish(d, np.pi / 2 + (t - SENT) * 2 * np.pi / TURN)
        if SENT < t < THERE:
            _waves(d, DISH, nose, (t - SENT) / (THERE - SENT), 4)
        elif THERE < t < BACK:
            _waves(d, nose, DISH, (t - THERE) / (BACK - THERE), 2)
        big = font(24)
        wide = int(big.getlength(SAYS))
        x0, y0 = 14, H - 48
        d.rectangle((0, y0 - 4, W, H), 0); d.line((0, y0 - 4, W, y0 - 4), 1, 2)
        words(d, x0, y0 + 6, SAYS, big)
        bar = x0 + wide + 16, y0 + 15, W - 16, y0 + 28
        d.rectangle(bar, 1)
    done = np.interp(k, (0, .15, .4, .45, .7, .9, 1), (0, .2, .28, .6, .66, .93, 1))
    bx, by, bx1, by1 = bar
    gy, gx = np.mgrid[by + 1:by1, bx + 1:bx1]
    f[by + 1:by1, bx + 1:bx1] = (gx - bx - 1 >= (bx1 - bx - 1) * done) & ((gx + 2 * gy) % 4 == 0)
    return f
