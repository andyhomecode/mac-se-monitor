"""Weather pictures that move, in the style of 1980s television."""
import numpy as np

from paint import bayer, fill, pattern, pen, shape
from screen import H, W

_gy, _gx = np.mgrid[0:H, 0:W]


def kind(words):
    """Which picture goes with a forecast's words."""
    w = words.lower()
    for name, keys in (("storm", ("thunder",)), ("snow", ("snow", "flurr", "blizzard")), ("ice", ("sleet", "ice", "freezing")),
                       ("rain", ("rain", "shower", "drizzle")), ("fog", ("fog", "mist", "haze", "smoke")),
                       ("partly", ("partly", "mostly sunny", "mostly clear", "few clouds", "a few")),
                       ("cloudy", ("cloud", "overcast")), ("windy", ("wind", "breez"))):
        if any(k in w for k in keys):
            return name
    return "clear"


def _sun(f, x, y, r, t):
    fill(f, (_gx - x) ** 2 + (_gy - y) ** 2 < r * r, 1.0)
    with pen(f) as d:
        for n in range(12):
            a = n * np.pi / 6 + t * .35
            near, far = r + 4, r + (13 if n % 2 else 9) * r / 22 + 4
            d.line((x + near * np.cos(a), y + near * np.sin(a), x + far * np.cos(a), y + far * np.sin(a)), 1, 3)


def _moon(f, x, y, r):
    fill(f, ((_gx - x) ** 2 + (_gy - y) ** 2 < r * r) & ((_gx - x - r * .5) ** 2 + (_gy - y + r * .25) ** 2 > (r * .85) ** 2), 1.0)


def cloud_shape(x, y, s):
    blobs = ((-26, 4, 14), (-8, -8, 19), (14, -2, 16), (30, 6, 11))
    where = np.zeros((H, W), bool)
    for dx, dy, r in blobs:
        where |= (_gx - x - dx * s) ** 2 + (_gy - y - dy * s) ** 2 < (r * s) ** 2
    where |= (abs(_gx - x - 2 * s) < 30 * s) & (_gy > y) & (_gy < y + 17 * s)
    return where & (_gy < y + 17 * s)


def _cloud(f, x, y, s, dark=False):
    """White, shaded underneath, with a black edge to stand off what's behind it."""
    where = cloud_shape(x, y, s)
    p = np.pad(where, 2)
    f[(p[4:, 2:-2] | p[:-4, 2:-2] | p[2:-2, 4:] | p[2:-2, :-4]) & ~where] = False
    light = np.clip(1.25 - (_gy - (y - 14 * s)) / (34 * s) * (1.0 if dark else .55), 0, 1)
    f[where] = bayer(light)[where]


def _falling(f, x, y, s, t, snow):
    with pen(f) as d:
        for n in range(11):
            fx = x + (-26 + n * 5.4) * s
            k = (n * .37 + t * (.35 if snow else 1.5)) % 1
            fy = y + (20 + k * 26) * s
            if snow:
                sx = fx + 3 * np.sin(t * 2 + n)
                d.line((sx - 2, fy, sx + 2, fy), 1); d.line((sx, fy - 2, sx, fy + 2), 1)
            else:
                d.line((fx - k * 7, fy, fx - k * 7 - 3 * s, fy + 8 * s), 1)


def draw(f, x, y, what, t=0, s=1., day=True):
    """A picture about 80 x 80 at scale 1, centred on x, y. t: seconds, so it moves."""
    body = (lambda x, y, r: _sun(f, x, y, r, t)) if day else (lambda x, y, r: _moon(f, x, y, r))
    if what in ("clear", "windy"):
        body(x, y, 22 * s)
    elif what == "partly":
        body(x + 12 * s, y - 14 * s, 17 * s)
        _cloud(f, x - 4 * s, y + 10 * s, .85 * s)
    elif what == "cloudy":
        _cloud(f, x + 12 * s, y - 12 * s, .7 * s, True)
        _cloud(f, x - 4 * s, y + 6 * s, s)
    elif what == "fog":
        _cloud(f, x, y - 10 * s, .8 * s)
    else:
        _cloud(f, x, y - 14 * s, s, True)
        _falling(f, x, y - 14 * s, s, t, what in ("snow", "ice"))
        if what == "storm" and t % 2.6 < .5 and t % .2 < .12:
            with pen(f) as d:
                d.polygon([(x + a * s, y + b * s) for a, b in ((4, 2), (-8, 20), (0, 20), (-6, 38), (12, 14), (4, 14), (12, 2))], 1, 0)
    with pen(f) as d:
        if what == "windy":
            for n, wide in enumerate((40, 56, 34)):
                yy, xx = y + (26 + n * 7) * s, x - 28 * s + 8 * np.sin(t * 1.5 + n)
                d.line((xx, yy, xx + wide * s, yy), 1, 2)
        if what == "fog":
            for n, wide in enumerate((56, 66, 48, 60)):
                xx, yy = x - wide / 2 * s + 6 * np.sin(t + n * 1.7), y + (12 + n * 7) * s
                d.line((xx, yy, xx + wide * s, yy), 1, 2)
