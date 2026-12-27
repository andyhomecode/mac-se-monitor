"""Clip art for the holidays, in fat dots, the way The Print Shop had it in 1984: 72 x 54 of them, black on white paper, drawn here.

Each is a function of (Sheet, k), where k counts four a second, so some of them move. picture(name, k) gives (ink, mask), like art.py's."""
import functools

import numpy as np
from PIL import Image, ImageDraw

import art
from screen import bayer

WIDE, TALL = 72, 54
PICTURES = {}


class Sheet:
    def __init__(self):
        self.im = Image.new("1", (WIDE, TALL), 1)
        self.d = ImageDraw.Draw(self.im)

    def s(self, pts, ink=1, kind="polygon", edge=0, **more):
        """A shape. ink: 0 black, 1 white, or a gray between."""
        where = Image.new("1", (WIDE, TALL), 0)
        w = ImageDraw.Draw(where)
        w.polygon(pts, 1, 1) if kind == "polygon" else getattr(w, kind)(pts, fill=1, outline=1, **more)
        self.im.paste(Image.fromarray(bayer(np.full((TALL, WIDE), float(ink)), 2)), (0, 0), where)
        if edge is not None:
            self.d.polygon(pts, outline=edge) if kind == "polygon" else getattr(self.d, kind)(pts, outline=edge, **more)

    def o(self, x, y, r, ink=1, edge=0, ry=None):
        ry = r if ry is None else ry
        self.s((x - r, y - ry, x + r, y + ry), ink, "ellipse", edge)

    def r(self, x0, y0, x1, y1, ink=1, edge=0):
        self.s((x0, y0, x1, y1), ink, "rectangle", edge)

    def l(self, pts, ink=0, wide=1):
        self.d.line(pts, ink, wide)

    def a(self, box, start, end, ink=0, wide=1):
        self.d.arc(box, start, end, ink, wide)

    def cairo(self, char, x, y, times=1):
        """One of Kare's, by its middle."""
        ink, mask = art.cairo(char, times)
        h, w = ink.shape
        self.im.paste(Image.fromarray(ink), (int(x - w / 2), int(y - h / 2)), Image.fromarray(mask))


def named(*names):
    def keep(draw):
        PICTURES.update({n: draw for n in names})
        return draw
    return keep


@functools.lru_cache(400)
def picture(name, k=0, times=1):
    """(ink, mask), as large as that. One we haven't got is a present."""
    sheet = Sheet()
    PICTURES.get(name, present)(sheet, k)
    ink = np.array(sheet.im)
    around = Image.fromarray(np.pad(ink, 1, constant_values=True)).convert("L")
    ImageDraw.floodfill(around, (0, 0), 128)
    return art.bigger((ink, np.asarray(around)[1:-1, 1:-1] != 128), times)


def star(x, y, r, inner=.4, points=5, turn=0.):
    return [(x + (r if n % 2 == 0 else r * inner) * np.sin(n * np.pi / points + turn), y - (r if n % 2 == 0 else r * inner) * np.cos(n * np.pi / points + turn)) for n in range(points * 2)]


def heart(x, y, r):
    a = np.linspace(0, 2 * np.pi, 40)
    return [(x + r * np.sin(q) ** 3, y - r * (13 * np.cos(q) - 5 * np.cos(2 * q) - 2 * np.cos(3 * q) - np.cos(4 * q)) / 16) for q in a]


def present(s, k):
    s.r(16, 20, 56, 50, .5); s.r(32, 20, 40, 50); s.r(13, 13, 59, 22); s.r(32, 13, 40, 22)
    s.o(28, 8, 8, 1, ry=5); s.o(44, 8, 8, 1, ry=5); s.o(36, 10, 3, 0)


# -- at home ------------------------------------------------------------------------------------

CAKES = ["A cake", "Balloons", "A cupcake"]                 # somebody has one of these, on their birthday


def _candle(s, x, y, k, tall=9):
    s.r(x - 1, y - tall, x + 1, y)
    s.s([(x, y - tall - 7 + k % 2), (x + 2 + k % 2, y - tall - 3), (x, y - tall - 1), (x - 2, y - tall - 3)])


@named("A cake")
def cake(s, k):
    for n, x in enumerate((22, 29, 36, 43, 50)):
        _candle(s, x, 19, k + n)
    s.o(36, 49, 34, 1, ry=4)
    s.r(9, 32, 63, 48, .5); s.o(36, 32, 27, 1, ry=4)
    s.r(17, 18, 55, 31, .75); s.o(36, 18, 19, 1, ry=3)
    for n, x in enumerate(range(9, 64, 6)):                 # the icing
        s.o(x, 36, 3, 1, ry=3 + n % 3)
    for n, x in enumerate(range(18, 56, 6)):
        s.o(x, 21, 3, 1, ry=2 + n % 2)
    for n, x in enumerate((19, 28, 36, 44, 53)):
        s.o(x, 44, 2, 0)
    for n, x in enumerate((22, 29, 36, 43, 50)):
        _candle(s, x, 19, k + n)


@named("Balloons")
def balloons(s, k):
    for n, (x, y, gray) in enumerate(((16, 17, .5), (56, 15, .75), (36, 13, 0), (26, 23, 1), (47, 24, .25))):
        y += (k + n) % 4 // 2
        s.l([(x, y + 12), (x + (36 - x) * .4, y + 22), (36, 50)])
        s.s([(x - 2, y + 14), (x + 2, y + 14), (x, y + 10)], gray); s.o(x, y, 9, gray, ry=11)
        s.a((x - 6, y - 8, x + 4, y + 4), 190, 260, 0 if gray else 1)
    s.s([(36, 48), (28, 44), (29, 53)], 0); s.s([(36, 48), (44, 44), (43, 53)], 0); s.o(36, 48, 2)


@named("A cupcake")
def cupcake(s, k):
    s.s([(20, 32), (52, 32), (47, 53), (25, 53)], .5)
    for x in range(24, 50, 5):
        s.l((x, 34, 36 + (x - 36) * .75, 52))
    s.o(36, 30, 20, 1, ry=6); s.o(36, 24, 15, 1, ry=6); s.o(36, 18, 9, 1, ry=5)
    for n, (x, y) in enumerate(((22, 30), (29, 25), (36, 31), (44, 24), (49, 31), (34, 19), (40, 17), (29, 33), (43, 32))):
        s.l((x, y, x + (2 if n % 2 else 0), y + (0 if n % 2 else 2)))
    _candle(s, 36, 13, k, 6)


# -- in America ------------------------------------------------------------------------------


@named("New Year")
def hat(s, k):
    s.s([(36, 3), (56, 44), (16, 44)])
    for n, (x, y) in enumerate(((36, 16), (31, 27), (41, 27), (26, 38), (36, 38), (46, 38))):
        s.s(star(x, y, 4, .45, 5, (k + n) % 2 * .6), 0)
    s.r(12, 43, 60, 49, 0)
    for n in range(8):
        a = n * np.pi / 4 + k % 2 * .39
        s.l((36, 5, 36 + 7 * np.cos(a), 5 + 6 * np.sin(a)))


@named("Martin Luther King Day")
def monument(s, k):
    """The Mall, from Lincoln's steps, and a dove."""
    s.s([(33, 44), (34, 10), (36, 4), (38, 10), (39, 44)])
    s.s([(24, 44), (48, 44), (64, 53), (8, 53)], .75)
    s.s([(33, 45), (39, 45), (38, 53), (34, 53)], 1, edge=None)
    for x in (3, 9, 15, 20, 52, 57, 63, 69):
        s.o(x, 41, 5, .25)
    s.l((0, 45, 24, 45)); s.l((48, 45, 72, 45))
    up = -6 if k % 2 else 3
    s.s([(4, 20), (10, 16), (18, 15), (23, 17), (18, 20), (11, 21)]); s.s([(10, 16), (6, 14 + up), (17, 15)]); s.l([(23, 17), (26, 19), (27, 22)])


@named("Groundhog Day")
def groundhog(s, k):
    s.s([(0, 44), (14, 40), (58, 40), (72, 44), (72, 54), (0, 54)])
    s.s([(40, 42), (71, 46), (71, 52), (44, 47)], 0)           # there it is
    s.o(28, 44, 15, 0, ry=4)
    s.o(28, 32, 11, .5, ry=13); s.o(28, 36, 6, 1, ry=8)
    s.r(15, 44, 41, 53, 1, None); s.a((13, 40, 43, 48), 0, 180, 0, 2)
    s.o(21, 11, 3, .5); s.o(35, 11, 3, .5); s.o(28, 17, 9, .5)
    s.o(28, 20, 6, 1, ry=5); s.o(28, 18, 2, 0, ry=1); s.o(24, 14, 2); s.o(32, 14, 2); s.r(26, 23, 27, 26); s.r(28, 23, 30, 26)
    if k % 8:
        s.d.point([(24, 14), (25, 14), (24, 15), (25, 15), (31, 14), (32, 14), (31, 15), (32, 15)], 0)
    s.l((19, 34, 22, 39), 0, 2); s.l((37, 34, 34, 39), 0, 2)
    s.r(19, 6, 37, 8, 0); s.r(22, -4, 34, 6, 0)


@named("Valentine\u2019s Day")
def valentine(s, k):
    r = 23 if k % 4 in (0, 1) else 20
    s.s(heart(36, 27, r), 0); s.s(heart(36, 26, r - 5)); s.s(heart(36, 25, r - 9), .5)
    s.l((4, 44, 20, 35), 0, 2); s.l((54, 17, 66, 10), 0, 2)
    s.s([(71, 7), (62, 8), (66, 15)], 0)
    for n in range(3):
        s.l((4 + n * 3, 44 - n * 2, 1 + n * 3, 38 - n * 2)); s.l((4 + n * 3, 44 - n * 2, 8 + n * 3, 48 - n * 2))


@named("Presidents\u2019 Day")
def lincoln(s, k):
    s.r(20, 1, 48, 20, 0); s.r(20, 15, 48, 17, 1, None); s.r(12, 19, 56, 22, 0)
    s.s([(22, 23), (46, 23), (47, 36), (42, 46), (26, 46), (21, 36)])
    s.s([(21, 24), (24, 24), (26, 36), (30, 39), (38, 39), (42, 36), (44, 24), (47, 24), (47, 38), (42, 49), (34, 52), (26, 49), (21, 38)], 0)
    s.o(29, 28, 2, 0, ry=1) if k % 9 else s.l((27, 28, 31, 28)); s.o(39, 28, 2, 0, ry=1) if k % 9 else s.l((37, 28, 41, 28))
    s.l((26, 25, 32, 24)); s.l((36, 24, 42, 25)); s.l([(34, 27), (32, 33), (36, 33)]); s.l((31, 36, 37, 36))
    s.s([(26, 50), (34, 53), (42, 50), (56, 54), (12, 54)], 0)


@named("St. Patrick\u2019s Day")
def shamrock(s, k):
    lean = (-2, 0, 2, 0)[k // 2 % 4]
    s.l([(36, 26), (37, 40), (42, 51)], 0, 4)
    for x, y, turn in ((36 + lean, 13, 0), (22 + lean, 29, -1), (50 + lean, 29, 1)):
        pts = heart(0, 0, 13)
        c, q = np.cos(turn * 1.9), np.sin(turn * 1.9)
        s.s([(x + a * c - b * q, y + a * q + b * c) for a, b in pts], .25)
        s.l((36, 26, x, y))


@named("Easter")
def easter(s, k):
    y = 26 - (3 if k % 8 == 1 else 0)
    s.s([(27, y), (22, y - 22), (27, y - 25), (33, y - 3)]); s.s([(39, y - 3), (45, y - 25), (50, y - 21), (45, y)])
    s.o(36, y + 6, 13); s.d.ellipse((29, y + 2, 32, y + 6), 0); s.d.ellipse((40, y + 2, 43, y + 6), 0)
    s.s([(34, y + 8), (38, y + 8), (36, y + 10)], 0); s.l([(36, y + 10), (33, y + 13)]); s.l([(36, y + 10), (39, y + 13)])
    for q in (-1, 1):
        s.l((36 + q * 7, y + 9, 36 + q * 17, y + 7)); s.l((36 + q * 7, y + 11, 36 + q * 17, y + 12))
    s.s([(12, 38), (60, 38), (54, 53), (18, 53)], .75)
    for x in range(16, 58, 6):
        s.l((x, 38, x - 4, 53)); s.l((x, 38, x + 4, 53))
    for x, g in ((18, .5), (31, 1), (44, .25), (55, 1)):
        s.o(x, 36, 6, g, ry=5)
    s.l((26, 36, 36, 36), 0, 2); s.r(10, 39, 62, 42)


@named("Mother\u2019s Day")
def bouquet(s, k):
    s.s([(24, 30), (48, 30), (38, 53), (34, 53)])
    for x in (28, 32, 36, 40, 44):
        s.l((36, 48, x, 28))
    for n, (x, y) in enumerate(((20, 24), (52, 24), (29, 12), (43, 12), (36, 24))):
        for a in range(6):
            q = a * np.pi / 3 + n + (k // 4 % 2) * .2
            s.o(x + 6 * np.cos(q), y + 6 * np.sin(q), 4)
        s.o(x, y, 4, 0 if n % 2 else .5)
    s.s([(35, 41), (22, 36), (22, 47)], 0); s.s([(37, 41), (50, 36), (50, 47)], 0); s.o(36, 41, 3)


def flag(s, x, y, w, h, k, wave=2):
    """Ours, in the wind."""
    up = lambda q: y + wave * np.sin(q / 7 - k * 1.4)
    edge = [(x + q, up(q)) for q in range(0, w + 1, 2)]
    s.s(edge + [(a, b + h) for a, b in edge[::-1]])
    for n in range(0, 7, 2):
        s.s([(a, b + h * n / 7) for a, b in edge] + [(a, b + h * (n + 1) / 7) for a, b in edge[::-1]], 0)
    c = [e for e in edge if e[0] <= x + w * .42]
    s.s(c + [(a, b + h * 4 / 7) for a, b in c[::-1]], 0)
    for a, b in c[2:-1:3]:
        for j in range(3, int(h * 4 / 7) - 1, 5):
            s.d.point([(a, b + j), (a + 1, b + j), (a, b + j + 1), (a + 1, b + j + 1)], 1)


@named("Memorial Day")
def memorial(s, k):
    s.r(12, 2, 14, 53, 0); s.o(13, 2, 2); flag(s, 15, 12, 46, 26, k)
    for x in (28, 42, 56):
        for a in range(4):
            s.o(x + 3 * np.cos(a * 1.57), 45 + 3 * np.sin(a * 1.57), 3, .25)
        s.o(x, 45, 2, 0); s.l((x, 48, x, 53))


@named("Juneteenth")
def juneteenth(s, k):
    """Its flag: a star for Texas, bursting, over the horizon."""
    s.r(4, 4, 68, 50); s.s([(4, 34), (20, 29), (36, 28), (52, 29), (68, 34), (68, 50), (4, 50)], 0)
    s.s(star(36, 28, 20, .72, 12, k * .06)); s.s(star(36, 28, 10, .42), 0)


@named("Father\u2019s Day")
def tie(s, k):
    s.s([(12, 4), (30, 2), (36, 9), (42, 2), (60, 4), (64, 54), (8, 54)]); s.s([(30, 2), (36, 10), (24, 18), (18, 4)]); s.s([(42, 2), (36, 10), (48, 18), (54, 4)])
    s.s([(32, 9), (40, 9), (38, 16), (34, 16)], 0); s.s([(34, 16), (38, 16), (44, 44), (36, 52), (28, 44)], 0)
    for y in range(20, 48, 7):
        s.l((31, y + 5, 41, y), 1, 2)
    s.r(48, 28, 58, 40); s.r(51, 20, 53, 32, .5)


@named("Fourth of July")
def rocket(s, k):
    s.r(30, 18, 42, 42); s.s([(27, 18), (36, 3), (45, 18)], 0); s.r(30, 24, 42, 28, 0); s.r(30, 33, 42, 37, 0)
    s.r(35, 42, 37, 53, 0)
    for n in range(7):
        a = 1.57 + (n - 3) * .35
        s.l((36, 43, 36 + (13 + (n + k) % 2 * 5) * np.cos(a), 43 + 11 * np.sin(a)))
    for x, y, r in ((12, 15, 10), (60, 15, 10), (13, 41, 8), (59, 41, 8)):
        grow = r * (.5 + (k + x) % 4 * .17)
        for n in range(8):
            a = n * np.pi / 4
            s.l((x + 3 * np.cos(a), y + 3 * np.sin(a), x + grow * np.cos(a), y + grow * np.sin(a)), 0, 2)


@named("Labor Day")
def grill(s, k):
    s.l((24, 36, 16, 53), 0, 2); s.l((48, 36, 56, 53), 0, 2); s.l((36, 38, 36, 53), 0, 2)
    s.d.pieslice((12, 6, 60, 46), 0, 180, 0); s.r(10, 24, 62, 27)
    s.l((13, 33, 6, 33), 0, 2)
    for x in (18, 33, 48):
        s.s((x - 1, 17, x + 11, 23), .5, "rounded_rectangle", radius=3); s.l((x + 2, 19, x + 8, 19))
    for x in (22, 36, 50):
        s.l([(x + 2 * np.sin(y / 2.2 + k * 1.5), y) for y in range(1, 13)], 0, 1)


@named("Columbus Day")
def caravel(s, k):
    y = (0, 1, 2, 1)[k // 2 % 4]
    s.s([(10, 32 + y), (18, 36 + y), (50, 36 + y), (58, 28 + y), (66, 28 + y), (58, 46 + y), (18, 46 + y)], .25)
    for x, h, w in ((24, 12, 9), (38, 4, 12), (53, 12, 7)):
        s.l((x, h - 4 + y, x, 36 + y), 0, 2)
        s.s([(x - w, h + 2 + y), (x + w, h + 2 + y), (x + w + 2, h + 11 + y), (x + w - 1, h + 20 + y), (x - w - 1, h + 20 + y), (x - w + 2, h + 11 + y)])
    s.l((38, 7 + y, 38, 24 + y), 0, 3); s.l((30, 14 + y, 47, 14 + y), 0, 3)
    s.s([(38, 0 + y), (48, 2 + y), (38, 4 + y)], 0)
    for n in range(2):
        s.l([(x, 46 + n * 5 + 1.6 * np.sin(x / 3 + k * .8 + n * 2)) for x in range(0, 73)], 0, 2)


@named("Halloween")
def pumpkin(s, k):
    s.s([(33, 11), (32, 3), (38, 1), (41, 3), (39, 11)], 0)
    for x, w in ((14, 11), (58, 11), (23, 12), (49, 12), (36, 11)):
        s.o(x, 31, w, .75, ry=21 if x == 36 else 20)
    lit = 1 if k % 7 else .5
    s.s([(17, 27), (24, 16), (31, 27)], lit); s.s([(41, 27), (48, 16), (55, 27)], lit); s.s([(33, 32), (36, 27), (39, 32)], lit)
    s.s([(12, 35), (22, 38), (27, 36), (29, 41), (35, 41), (37, 38), (43, 38), (45, 40), (50, 37), (60, 35), (52, 45), (44, 48), (41, 43), (35, 44), (33, 48), (24, 47)], lit)


@named("Veterans Day")
def medal(s, k):
    s.s([(24, 1), (48, 1), (48, 16), (36, 24), (24, 16)])
    for x in (27, 33, 39, 45):
        s.r(x - 1, 2, x + 1, 17, 0)
    s.o(36, 26, 3); s.s(star(36, 39, 15, .5), 1); s.s(star(36, 39, 10, .45), .5); s.o(36, 39, 4)
    if k % 6 == 0:
        s.s(star(47, 31, 5, .2, 4), 1)
    for q in (-1, 1):
        for n in range(6):
            a = .3 + n * .38
            s.s([(36 + q * (20 * np.sin(a) + d * np.cos(a + .6)), 36 + 17 * np.cos(a) + e) for d, e in ((0, 0), (4, -3), (7, 0), (4, 2))], 0)


@named("Thanksgiving")
def turkey(s, k):
    n = 9
    for j in range(n):
        a = np.pi * (j / (n - 1)) * 1.16 - .25
        x, y = 36 - 28 * np.cos(a), 34 - 28 * np.sin(a)
        s.s([(36, 38), (x - 5 * np.sin(a), y + 5 * np.cos(a)), (x - 3 * np.cos(a), y - 3 * np.sin(a)), (x + 5 * np.sin(a), y - 5 * np.cos(a))], (1, .5, .25)[(j + k // 4) % 3])
    s.o(36, 38, 12, .25); s.o(36, 40, 8, .5)
    s.s([(32, 34), (31, 18), (41, 18), (40, 34)], 1); s.o(36, 16, 7, 1)
    s.d.point([(34, 16), (38, 16)], 0); s.d.rectangle((33, 15, 34, 16), 0); s.d.rectangle((38, 15, 39, 16), 0)
    s.s([(34, 18), (38, 18), (36, 23)]); s.o(39 + (k % 4 == 1), 23, 1, 0, ry=3)
    for x in (31, 41):
        s.l((x, 49, x, 53), 0, 2); s.l((x - 3, 53, x + 3, 53))


@named("Christmas")
def tree(s, k):
    s.r(33, 45, 39, 53, 0)
    for y, w in ((36, 24), (25, 18), (15, 12)):
        s.s([(36, y - 12), (36 + w, y + 10), (36 - w, y + 10)], .25)
    s.s(star(36, 6, 6), 1)
    for n, (x, y) in enumerate(((30, 20), (41, 22), (25, 32), (36, 30), (46, 33), (18, 43), (31, 42), (43, 43), (54, 43))):
        s.o(x, y, 2, (n + k) % 2)


# -- and in Japan ----------------------------------------------------------------------------


@named("Oshogatsu")
def mochi(s, k):
    """Rice cakes with an orange on top, for the new year."""
    s.r(14, 45, 58, 53); s.r(10, 41, 62, 45); s.o(36, 49, 3, 0)
    s.s([(10, 45), (24, 41), (18, 53)]); s.s([(62, 45), (48, 41), (54, 53)])
    s.o(36, 34, 22, ry=8); s.o(36, 22, 16, ry=7); s.o(36, 11, 8, .5, ry=7)
    s.s([(37, 5), (49, 0), (46, 7)], 0); s.l((36, 6, 36, 3), 0, 2)
    for q in (-1, 1):                                       # folded paper
        s.s([(36 + q * 22, 34), (36 + q * 30, 37), (36 + q * 25, 41), (36 + q * 33, 45), (36 + q * 27, 53), (36 + q * 26, 46), (36 + q * 20, 42)])


@named("Coming of Age Day")
def fan(s, k):
    a0, a1 = 3.5, 5.92
    n = 12
    for j in range(n):
        p, q = a0 + (a1 - a0) * j / n, a0 + (a1 - a0) * (j + 1) / n
        s.s([(36 + r * np.cos(v), 50 + r * .98 * np.sin(v)) for r, v in ((20, p), (48, p), (48, q), (20, q))], 1 if j % 2 else .75)
        s.l((36, 50, 36 + 20 * np.cos(p), 50 + 20 * np.sin(p)))
    s.l((36, 50, 36 + 20 * np.cos(a1), 50 + 20 * np.sin(a1)))
    for x, y in ((18, 21), (31, 13), (45, 15), (55, 26)):
        for b in range(5):
            s.o(x + 4 * np.cos(b * 1.257 + k * .1), y + 4 * np.sin(b * 1.257 + k * .1), 2, 1)
        s.o(x, y, 1, 0)
    s.o(36, 50, 2, 0)


@named("Setsubun")
def ogre(s, k):
    """Demons out, luck in: beans are thrown at him."""
    s.s([(24, 12), (22, 0), (30, 9)]); s.s([(42, 9), (50, 0), (48, 12)])
    s.o(36, 30, 21, .5, ry=21)
    for x in range(18, 56, 6):
        s.o(x, 12 + abs(x - 36) // 5, 5, 0)
    for x, q in ((27, 1), (45, -1)):
        s.o(x, 26, 5, 1, ry=4); s.d.rectangle((x - 1 + q, 25, x + 1 + q, 28), 0); s.l((x - 7 * q, 17, x + 5 * q, 22), 0, 3)
    s.o(36, 33, 5, .75, ry=4); s.r(24, 39, 48, 46, 0)
    for x in (26, 44):
        s.s([(x - 1, 46), (x + 3, 46), (x + 1, 38)])
    s.l((30, 40, 42, 40), 1)
    for n, (x, y) in enumerate(((4, 40), (10, 24), (3, 12), (66, 38), (61, 22), (68, 10))):
        q = (k + n) % 4
        s.o(x + (q * 2 if x < 36 else -q * 2), y - q, 2, 1, ry=2)


def fuji(s, y=0):
    s.s([(2, 50 + y), (18, 36 + y), (29, 19 + y), (33, 18 + y), (39, 19 + y), (43, 18 + y), (54, 36 + y), (70, 50 + y)], .25)
    s.s([(29, 19 + y), (33, 18 + y), (39, 19 + y), (43, 18 + y), (50, 29 + y), (45, 27 + y), (42, 33 + y), (37, 27 + y), (32, 34 + y), (28, 27 + y), (22, 30 + y)])


@named("Foundation Day")
def foundation(s, k):
    s.o(36, 18, 15, 0)
    fuji(s, 2)
    for n, y in enumerate((38, 44)):
        x = (k * (1 + n)) % 90 - 15
        s.s((x, y, x + 22, y + 4), 1, "rounded_rectangle", radius=2)


@named("Emperor\u2019s Birthday")
def chrysanthemum(s, k):
    n = 16
    for r, g, off in ((26, .75, .5), (24, 1, 0)):
        for j in range(n):
            a = (j + off) * 2 * np.pi / n
            c = np.array([np.cos(a), np.sin(a)]); q = np.array([-c[1], c[0]])
            m = np.array([36, 27])
            s.s([tuple(m + c * u * r + q * v) for u, v in ((.1, 0), (.75, 4), (.92, 3), (1, 0), (.92, -3), (.75, -4))], g)
    s.o(36, 27, 6, .5 if k % 8 else 1)


@named("Hinamatsuri")
def dolls(s, k):
    s.r(0, 46, 72, 53, .5); s.r(2, 2, 34, 45, .75, None); s.r(38, 2, 70, 45, .75, None)
    for x, lady in ((19, 0), (53, 1)):
        s.s([(x, 19), (x + 15, 45), (x - 15, 45)], 0 if not lady else 1)
        s.s([(x - 4, 20), (x + 4, 20), (x, 28)]); s.s([(x - 13, 32), (x - 5, 30), (x - 4, 38), (x - 15, 40)], .5); s.s([(x + 13, 32), (x + 5, 30), (x + 4, 38), (x + 15, 40)], .5)
        s.o(x, 14, 7)
        s.d.pieslice((x - 8, 5, x + 8, 21), 180, 360, 0)
        s.l((x - 3, 15, x - 2, 15)); s.l((x + 2, 15, x + 3, 15)); s.d.point((x, 18), 0)
        if lady:
            s.r(x - 8, 11, x - 6, 24, 0); s.r(x + 6, 11, x + 8, 24, 0); s.s([(x - 5, 6), (x, 1), (x + 5, 6)])
            s.s([(x - 5, 37), (x, 32), (x + 5, 37)])
        else:
            s.r(x - 2, 0, x + 1, 7, 0); s.r(x - 1, 29, x + 1, 38)


@named("Spring Equinox")
def blossoms(s, k):
    s.l([(0, 48), (18, 38), (34, 34), (52, 22), (70, 6)], 0, 4); s.l([(34, 34), (46, 40), (60, 40)], 0, 2); s.l([(18, 38), (22, 22), (30, 12)], 0, 2)
    for x, y, r in ((30, 12, 6), (22, 26, 5), (40, 28, 6), (58, 16, 6), (58, 40, 6), (12, 42, 5)):
        for n in range(5):
            a = n * 1.2566 + x
            s.o(x + r * .85 * np.cos(a), y + r * .85 * np.sin(a), r * .62)
        s.o(x, y, 2, 0)
    for n in range(4):                                      # they fall
        y = (k * 3 + n * 14) % 54
        x = (8, 34, 50, 67)[n] + 3 * np.sin(k / 2 + n)
        s.o(x, y, 2, 1, ry=1)


@named("Showa Day")
def bullet_train(s, k):
    """Off on holiday: it's the start of Golden Week."""
    s.s([(0, 14), (38, 14), (52, 20), (62, 28), (69, 34), (68, 40), (0, 40)])
    s.s([(0, 29), (60, 29), (68, 35), (0, 35)], 0); s.s([(42, 18), (50, 21), (54, 26), (44, 26)], 0)
    for x in range(4 - k % 2, 38, 9):
        s.r(x, 19, x + 5, 25, 0)
    s.o(64, 34, 2); s.r(0, 41, 72, 43, 0)
    for x in range(-(k * 5) % 12 - 12, 72, 12):
        s.r(x, 46, x + 6, 48, 0)
    for y in (4, 8):
        s.l(((k * 9 + y * 5) % 90 - 25, y, (k * 9 + y * 5) % 90 - 5, y))


@named("Constitution Day")
def scroll(s, k):
    s.r(12, 6, 52, 48); s.o(12, 27, 4, .5, ry=24); s.o(52, 27, 4, .5, ry=24)
    for n in range(6):
        x = 46 - n * 5
        for y in range(11, 43 - (n * 7) % 11, 5):
            s.l((x - 1, y, x + 1, y), 0); s.l((x, y - 1, x, y + 2), 0)
    s.r(20, 36, 25, 41, 0)
    y = (0, 1, 2, 1)[k % 4]
    s.s([(58, 2 + y), (62, 2 + y), (62, 34 + y), (58, 34 + y)]); s.s([(57, 34 + y), (63, 34 + y), (60, 47 + y)], 0)


@named("Greenery Day")
def bonsai(s, k):
    s.s([(16, 43), (56, 43), (51, 53), (21, 53)], .25); s.r(13, 41, 59, 44)
    s.l([(34, 41), (30, 33), (38, 27), (35, 18)], 0, 5); s.l([(36, 28), (50, 24)], 0, 3); s.l([(32, 32), (18, 28)], 0, 3)
    for x, y, w in ((36, 11, 15), (54, 21, 12), (17, 25, 12)):
        for dx in (-.6, .6, 0):
            s.o(x + dx * w + (k // 4 % 2) * (dx == 0), y + abs(dx) * 4, w * .55, .25, ry=6)


@named("Children\u2019s Day")
def carp(s, k):
    s.r(5, 0, 7, 53, 0); s.s(star(6, 3, 4, .5, 6, k * .3), 1)
    for y, long, g in ((10, 58, 0), (27, 50, .5), (42, 38, 1)):
        up = lambda x: 2.4 * np.sin(x / 8 - k * 1.3 + y)
        xs = range(0, long - 9, 3)
        h = 7 if y < 40 else 5
        s.s([(10 + x, y - h * (1 - .3 * x / long) + up(x)) for x in xs] + [(10 + long, y - h + up(long)), (10 + long - 5, y + up(long)), (10 + long, y + h + up(long))]
            + [(10 + x, y + h * (1 - .3 * x / long) + up(x)) for x in reversed(xs)], g)
        s.o(18, y + up(8), 3, 1); s.d.point((18, y + up(8)), 0); s.o(10, y + up(0), 2, 1, ry=h)
        for x in range(26, long - 4, 7):
            q = y + up(x - 10)
            s.a((x - 5, q - 4, x + 2, q + 4), 270, 90, 1 if g < .4 else 0, 1)


@named("Tanabata")
def wishes(s, k):
    s.l([(20, 54), (26, 30), (38, 12), (60, 4)], 0, 3)
    for x, y in ((27, 28), (32, 20), (40, 11), (50, 7)):
        for a in (-.7, 0, .7):
            s.s([(x, y), (x + 9 * np.cos(a - 2.6), y + 9 * np.sin(a - 2.6)), (x + 13 * np.cos(a - 2.4), y + 13 * np.sin(a - 2.4))], 0)
    for n, (x, y, g) in enumerate(((36, 19, 1), (46, 15, .5), (57, 12, 1), (28, 32, .75))):
        q = 2 * np.sin(k * .8 + n)
        s.l((x - 3, y - 7, x + q, y)); s.s([(x - 4 + q, y), (x + 4 + q, y), (x + 4 + q * 2, y + 22), (x - 4 + q * 2, y + 22)], g)
        for j in range(4, 20, 4):
            s.l((x - 1 + q * 1.4, y + j, x + 2 + q * 1.4, y + j))
    for n, (x, y) in enumerate(((6, 8), (14, 20), (5, 34), (68, 44), (66, 30))):
        s.s(star(x, y, 4 if (n + k) % 3 else 2, .4), 0)


@named("Marine Day")
def great_wave(s, k):
    x = (0, 1, 2, 1)[k // 2 % 4]
    s.s([(46, 45), (56, 34), (59, 34), (70, 45)], .25); s.s([(53, 38), (56, 34), (59, 34), (62, 38), (57, 37)])
    s.s([(0, 54), (0, 22), (8 + x, 9), (22 + x, 3), (37 + x, 7), (46 + x, 17), (42 + x, 24), (36 + x, 18), (29 + x, 18), (25 + x, 26), (28 + x, 36), (38, 44), (52, 47), (72, 43), (72, 54)], .25)
    s.l([(3, 50), (6, 26), (14 + x, 14), (25 + x, 9)], 1, 2); s.l([(12, 52), (13, 32), (19 + x, 20)], 1, 2); s.l([(22, 53), (20, 38), (21 + x, 30)], 1, 2)
    for a, b, r in ((8, 9, 4), (15, 4, 4), (23, 3, 4), (31, 4, 4), (38, 8, 4), (44, 14, 4), (45, 21, 3), (40, 25, 3), (34, 21, 3)):
        s.o(a + x, b, r)
    for a, b in ((50, 9), (54, 18), (49, 28), (56, 26)):
        s.o(a + k % 3, b + k % 3, 1)


@named("Mountain Day")
def climber(s, k):
    s.s([(0, 54), (16, 28), (22, 32), (42, 6), (54, 26), (60, 24), (72, 42), (72, 54)], .25)
    s.s([(42, 6), (48, 16), (44, 14), (41, 19), (37, 15), (33, 18)])
    s.l((42, 7, 42, 0)); s.s([(42, 0), (51, 2 + k % 2), (42, 4)], 0)
    s.o(62, 10, 6)
    x, y = 26, 24
    s.o(x, y - 9, 2); s.l((x, y - 7, x, y - 1), 0, 3); s.l((x, y - 1, x - 3, y + 4), 0, 2); s.l((x, y - 1, x + 3 + k % 2, y + 2), 0, 2); s.l((x + 1, y - 5, x + 6, y - 6)); s.l((x + 6, y - 10, x + 5, y + 2)); s.r(x - 5, y - 7, x - 2, y - 2, 0)


@named("Obon")
def lanterns(s, k):
    s.l([(0, 4), (18, 7), (36, 8), (54, 7), (72, 4)], 0, 2)
    for n, (x, y, r) in enumerate(((14, 25, 11), (58, 25, 11), (36, 31, 14))):
        q = 1.5 * np.sin(k * .7 + n)
        s.l((x, 8, x + q, y - r)); s.o(x + q, y, r, 1, ry=r + 3)
        for j in range(-r, r + 1, 5):
            w = r * np.sqrt(max(1 - (j / (r + 3)) ** 2, 0))
            s.a((x + q - w, y + j - 2, x + q + w, y + j + 2), 0, 180)
        s.r(x + q - 6, y - r - 4, x + q + 6, y - r - 1, 0); s.r(x + q - 6, y + r + 1, x + q + 6, y + r + 4, 0)
        s.o(x + q, y, r * .45, 0) if n < 2 else s.s(star(x + q, y, 9, .45), 0)
        s.l((x + q, y + r + 4, x + q * 2, 53), 0, 2)


@named("Respect for the Aged")
def crane(s, k):
    """A thousand years for the crane, and ten thousand for the turtle."""
    up = (-4, -1, 3, -1)[k // 2 % 4]
    s.s([(26, 26), (12, 6 + up), (34, 18)]); s.s([(34, 20), (50, 2 + up), (42, 26)], .75); s.s([(20, 24), (34, 17), (46, 24), (34, 33)])
    s.s([(44, 22), (62, 10), (47, 27)]); s.s([(62, 10), (70, 14), (60, 13)], 0); s.s([(22, 23), (4, 18), (22, 28)], .5)
    s.d.pieslice((18, 38, 46, 62), 180, 360, 1, 0); s.s([(24, 50), (28, 42), (36, 42), (40, 50)], .5); s.o(50, 46, 4); s.d.point([(51, 45)], 0); s.l((16, 51, 48, 51), 0, 2)
    s.r(21, 51, 26, 53); s.r(38, 51, 43, 53)


@named("Autumn Equinox")
def maple(s, k):
    q = .12 * np.sin(k * .6)
    half = [(0, -24), (4, -15), (8, -17), (8, -8), (17, -14), (16, -8), (24, -6), (17, -1), (19, 4), (10, 4), (11, 9), (2, 7)]
    pts = half + [(-x, y) for x, y in half[::-1]]
    turn = lambda x, y: (36 + x * np.cos(q) - y * np.sin(q), 28 + x * np.sin(q) + y * np.cos(q))
    s.s([turn(x, y) for x, y in pts], .25)
    for x, y in ((0, -18), (17, -8), (-17, -8), (12, 2), (-12, 2)):
        s.l([turn(0, 6), turn(x, y)], 1)
    s.l([turn(0, 6), turn(1, 16), turn(4, 24)], 0, 3)


@named("Sports Day")
def runner(s, k):
    a = (k % 4) * np.pi / 2
    c, q = np.sin(a), np.cos(a)
    s.o(41, 9, 6); s.r(35, 6, 47, 8, 0); s.l((35, 7, 29, 9 + c), 0, 2)
    s.s([(35, 16), (43, 16), (39, 33), (31, 33)])
    s.l([(39, 18), (45 + 4 * c, 25), (53 + 2 * c, 20 - 3 * c)], 0, 3); s.l([(37, 18), (28 - 4 * c, 24), (24 - 2 * c, 31 + 3 * c)], 0, 3)
    s.l([(35, 33), (44 + 5 * c, 38 - 2 * q), (43 + 9 * c, 49 - 3 * q)], 0, 4); s.l([(34, 33), (29 - 6 * c, 40 + 2 * q), (20 - 6 * c, 47 + 3 * q)], 0, 4)
    s.l((0, 52, 72, 52), 0, 2)
    for y in (16, 26, 36):
        s.l((2 + (k * 5 + y) % 10, y, 14 + (k * 5 + y) % 10, y))
    s.l((66, 10, 66, 52), 0, 2); s.r(58, 20, 72, 24, .5)


@named("Culture Day")
def tea(s, k):
    """A bowl of it, and the whisk."""
    s.s([(6, 24), (46, 24), (42, 43), (34, 48), (18, 48), (10, 43)], .25); s.o(26, 24, 20, 1, ry=6); s.o(26, 25, 16, .5, ry=4); s.r(18, 48, 34, 52, 0)
    s.l([(9, 33), (18, 36), (26, 33), (34, 37), (43, 33)], 1, 2)
    for x in (18, 26, 34):
        s.l([(x + 2 * np.sin(y / 2.4 + k * 1.2 + x), y) for y in range(2, 16)])
    s.r(56, 10, 62, 27); s.l((56, 18, 62, 18)); s.r(55, 26, 63, 28, 0)
    s.s([(55, 29), (63, 29), (68, 44), (64, 52), (54, 52), (50, 44)])
    for x in range(-7, 8, 3):
        s.l((59 + x * .5, 29, 59 + x, 51))


@named("Shichi-Go-San")
def candy_bag(s, k):
    """For children who are seven, five and three: a long bag of long sweets."""
    for n, (x, tall, dress) in enumerate(((14, 40, 1), (58, 34, 0), (36, 28, 1))):
        y = 53 - tall - (2 if (k + n) % 6 == 0 else 0)
        s.s([(x, y + 13), (x + 8, y + 18), (x + 10, 53), (x - 10, 53), (x - 8, y + 18)], .5 if dress else .25); s.r(x - 7, y + 24, x + 7, y + 28, 0 if dress else 1)
        s.s([(x - 3, y + 13), (x + 3, y + 13), (x, y + 19)])
        s.o(x, y + 7, 7); s.d.pieslice((x - 8, y - 2, x + 8, y + 14), 180, 360, 0)
        s.d.point([(x - 3, y + 8), (x + 3, y + 8)], 0); s.l((x - 1, y + 11, x + 1, y + 11))
        if dress:
            s.o(x + 6, y + 1, 3)
    s.s([(24, 34), (30, 34), (30, 52), (24, 52)]); s.l((27, 37, 27, 49), 0, 2)


@named("Labor Thanksgiving")
def rice(s, k):
    for n, x in enumerate((24, 30, 36, 42, 48)):
        lean = (x - 36) * .9 + np.sin(k * .6)
        s.l([(36, 40), (x, 26), (x + lean, 8)], 0, 1)
        for j in range(5):
            s.o(x + lean * (1 - j * .16) + (3 if j % 2 else -2), 8 + j * 4, 2, 1 if n % 2 else .5, ry=3)
    for x in range(26, 48, 3):
        s.l((36 + (x - 36) * .3, 38, x, 53))
    s.r(29, 35, 43, 40, 0); s.l((30, 37, 42, 37), 1)
