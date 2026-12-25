"""Half a second in a tank, in the green-glass style of the arcade game of 1980: mountains, wire blocks, and another tank that sees us first."""
import numpy as np

from paint import black, pen
from screen import H, W
from vector import write

LONG = .5                                                   # seconds
SKY, LENS, EYE, NEAR = 176, 330, 1.1, .35                   # the horizon, how strong the lens is, how high we sit, and the closest we draw
PEAKS = (0, 14), (34, 30), (58, 12), (96, 46), (128, 20), (150, 32), (196, 6), (236, 26), (262, 14), (300, 58), (352, 10), (392, 34), (420, 18), (470, 50), (512, 14), (560, 28), (600, 8)
FOOT = (52, 12), (110, 0), (110, 24), (150, 8), (278, 30), (322, 0), (322, 36), (352, 8), (446, 26), (490, 0)


def _ring(points):
    return [(a, b) for a, b in zip(points, points[1:] + points[:1])]


def _box(w, h, l, top=1.):
    """A block with its middle at 0. top: how much of its width is left at the top."""
    low = [(-w, 0, -l), (w, 0, -l), (w, 0, l), (-w, 0, l)]
    high = [(x * top, h, z * top) for x, _, z in low]
    return _ring(low) + _ring(high) + list(zip(low, high))


def _pyramid(w, h):
    low = [(-w, 0, -w), (w, 0, -w), (w, 0, w), (-w, 0, w)]
    return _ring(low) + [(p, (0, h, 0)) for p in low]


def _tank():
    """It points at -z, which is toward us."""
    a = [(-.95, 0, -1.2), (.95, 0, -1.2), (.95, 0, 1.2), (-.95, 0, 1.2)]
    b = [(-1.1, .5, -1.65), (1.1, .5, -1.65), (1.1, .5, 1.55), (-1.1, .5, 1.55)]
    c = [(-.8, .85, -.9), (.8, .85, -.9), (.8, .85, 1.2), (-.8, .85, 1.2)]
    e = [(-.4, 1.35, .1), (.4, 1.35, .1), (.4, 1.35, .9), (-.4, 1.35, .9)]
    lines = [s for r in (a, b, c, e) for s in _ring(r)] + [s for p, q in ((a, b), (b, c), (c, e)) for s in zip(p, q)]
    for x in (-.09, .09):                                   # the gun
        lines += [((x, 1.02, -.5), (x, 1.02, -2.3)), ((x, 1.18, -.2), (x, 1.18, -2.3)), ((x, 1.02, -2.3), (x, 1.18, -2.3))]
    return lines + [((-.09, 1.18, -2.3), (.09, 1.18, -2.3)), ((-.09, 1.02, -2.3), (.09, 1.02, -2.3)), ((0, 1.35, .7), (0, 1.6, .7)), ((-.25, 1.6, .7), (.25, 1.6, .7))]


THINGS = (_pyramid(1, 1.9), -3.1, 7), (_box(.9, 1.5, .9), 3.3, 9.5), (_pyramid(.9, 1.7), 6.5, 17), (_box(.8, .8, .8), -7.5, 16), (_pyramid(1, 1.9), -3.6, 24), (_box(.9, 1.5, .9), 3.4, 27)
TANK = _tank()


def _see(d, lines, x, z, turn=0., wide=1):
    """Draw lines standing at x to the right of us and z ahead."""
    c, s = np.cos(turn), np.sin(turn)
    for ends in lines:
        p, q = (np.array((x + a * c + b * s, h - EYE, z - a * s + b * c)) for a, h, b in ends)
        if p[2] < NEAR and q[2] < NEAR:
            continue
        if min(p[2], q[2]) < NEAR:                          # cut off what's behind us
            far, near = (p, q) if p[2] > q[2] else (q, p)
            p, q = far, far + (near - far) * (far[2] - NEAR) / (far[2] - near[2])
        d.line([(round(W / 2 + LENS * v[0] / v[2]), round(SKY - LENS * v[1] / v[2])) for v in (p, q)], 1, wide)


def drive(k):
    """The picture at k, 0 to 1."""
    f = black()
    with pen(f) as d:
        pan = -24 + 24 * min(k * 2, 1)                      # we're turning to face it
        d.line([(x - 40 + pan, SKY - y) for x, y in PEAKS], 1, 2)
        for a, b in zip(FOOT, FOOT[1:]):
            if b[0] - a[0] < 60:
                d.line([(a[0] - 40 + pan, SKY - a[1]), (b[0] - 40 + pan, SKY - b[1])], 1)
        d.line((0, SKY, W, SKY), 1, 2)
        d.arc((400 + pan, 34, 440 + pan, 74), 60, 300, 1, 2); d.arc((411 + pan, 38, 445 + pan, 70), 82, 278, 1, 2)         # the moon
        gone = 6.5 * k
        for lines, x, z in THINGS:
            _see(d, lines, x + pan / 40, z - gone)
        away, turn = 9.8 - gone, 1.15 * max(1 - k * 2.2, 0)
        _see(d, TANK, pan / 60, away, turn, 2)
        cx, cy = W // 2, round(SKY + LENS * .02)
        shot = (k - .55) / .45
        if shot > 0:                                        # it fires, and that's the end of us
            r = 5 + 330 * shot ** 3
            spikes = [(cx + r * (1 if n % 2 else .45) * np.cos(n * np.pi / 9 + .2), cy + r * (1 if n % 2 else .45) * np.sin(n * np.pi / 9 + .2)) for n in range(18)]
            d.polygon(spikes, int(shot > .85), 1, 3)
        else:                                               # the gunsight
            for way in (-1, 1):
                d.line([(cx - 34, cy + way * 34), (cx - 34, cy + way * 48), (cx + 34, cy + way * 48), (cx + 34, cy + way * 34)], 1, 2)
                d.line((cx, cy + way * 48, cx, cy + way * 78), 1, 2)
        write(d, 14, 14, "Enemy in range", 18)
    return f
