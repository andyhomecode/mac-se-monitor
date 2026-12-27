"""What rocks look like in a geology book: the patterns everybody has agreed on, bricks for limestone and dots for sandstone, and layers of them that bend, break and wash away."""
import functools

import numpy as np
from PIL import Image, ImageDraw

SKY = None


def _tile(w, h, draw, black=False):
    im = Image.new("1", (w, h), int(not black))
    d = ImageDraw.Draw(im)
    draw(d, int(black))
    return np.asarray(im, bool)


@functools.lru_cache(None)
def tile(name):
    """A piece of pattern that goes on in every direction. True is white."""
    r = np.random.default_rng(len(name) * 7)

    def dots(d, ink, w, h, n, big=1):
        for x, y in r.integers((0, 0), (w - big, h - big), (n, 2)):
            d.rectangle((x, y, x + big, y + big), ink)
    if name == "sandstone":
        return _tile(48, 24, lambda d, i: dots(d, i, 48, 24, 34))
    if name == "limestone":
        return _tile(32, 20, lambda d, i: (d.line((0, 0, 32, 0), i), d.line((0, 10, 32, 10), i), d.line((6, 0, 6, 10), i), d.line((22, 10, 22, 20), i)))
    if name == "chalk":
        return _tile(48, 28, lambda d, i: (d.line((0, 0, 30, 0), i), d.line((12, 14, 48, 14), i), d.line((8, 0, 8, 14), i), d.line((30, 14, 30, 28), i)))
    if name == "shale":
        return _tile(24, 12, lambda d, i: (d.line((0, 1, 15, 1), i), d.line((10, 5, 23, 5), i), d.line((0, 5, 2, 5), i), d.line((4, 9, 18, 9), i)))
    if name == "conglomerate":
        return _tile(40, 28, lambda d, i: [d.ellipse(b, None, i) for b in ((2, 3, 13, 11), (18, 1, 25, 7), (28, 6, 38, 15), (8, 15, 18, 24), (21, 14, 27, 19), (28, 20, 34, 25), (0, 18, 5, 22))])
    if name == "granite":
        return _tile(28, 28, lambda d, i: [(d.line((x - 3, y, x + 3, y), i), d.line((x, y - 3, x, y + 3), i)) for x, y in ((6, 6), (20, 13), (8, 21))] + [d.line((x, y, x + 3, y - 3), i) for x, y in ((14, 4), (24, 24), (1, 14))])
    if name == "basalt":
        return _tile(22, 18, lambda d, i: [d.line([(x - 3, y - 4), (x, y), (x + 3, y - 4)], i) for x, y in ((5, 6), (16, 15))])
    if name == "gneiss":                                    # wavy, as it's been squeezed
        y, x = np.mgrid[:16, :32]
        return (y + np.rint(2.4 * np.sin(x / 32 * 2 * np.pi)).astype(int)) % 8 > 1
    if name == "coal":
        return _tile(40, 20, lambda d, i: dots(d, i, 40, 20, 9), True)
    if name == "clay":
        return _tile(26, 10, lambda d, i: (d.line((2, 2, 9, 2), i), d.line((15, 7, 22, 7), i)))
    if name == "till":                                      # what ice leaves
        return _tile(44, 28, lambda d, i: ([d.polygon(p, None, i) for p in ([(4, 10), (10, 3), (14, 11)], [(26, 22), (33, 14), (38, 23)])], dots(d, i, 44, 28, 12)))
    if name == "gray":
        return np.indices((2, 2)).sum(0) % 2 == 0
    if name == "dark":
        return _tile(4, 4, lambda d, i: (d.point((0, 0), i), d.point((2, 2), i)), True)
    if name == "magma":
        return _tile(4, 4, lambda d, i: d.point([(0, 0), (2, 2), (2, 0)], i))
    raise KeyError(name)


def paint(g, where, name, dx=0, dy=0):
    """Fill part of a picture. dx, dy: how far the rock has moved, one number or one for each column, so that its pattern goes along."""
    t = tile(name)
    y, x = np.indices(g.shape)
    g[where] = t[(y - np.asarray(dy).astype(int)) % t.shape[0], (x - np.asarray(dx).astype(int)) % t.shape[1]][where]


def layers(g, tops, names, dx=0, dy=0, inside=None):
    """Layers of rock. tops: where each begins, a number for every column, from the top down. The last one goes all the way."""
    y = np.arange(g.shape[0])[:, None]
    ends = [*tops[1:], np.full(g.shape[1], 10 ** 6)]
    for top, end, name in zip(tops, ends, names):
        top = np.rint(np.broadcast_to(top, g.shape[1]))
        where = (y >= top) & (y < end)
        if inside is not None:
            where &= inside
        paint(g, where, name, dx, dy)
        edge = (y >= top - 1) & (y <= top) & (y < end)
        g[edge if inside is None else edge & inside] = False
