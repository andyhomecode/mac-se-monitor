"""Drawings of spacecraft, white lines on black, and a few words about each.

Each drawing is a function of (pen, x, y, scale, seconds), about 150 x 110 at scale 1."""
import numpy as np


class Pencil:
    """Draws shapes around a middle, at a scale. Shapes are black inside, so nearer ones cover farther ones."""

    def __init__(self, d, x, y, s, turn=0):
        self.d, self.x, self.y, self.s, self.c, self.n = d, x, y, s, np.cos(turn), np.sin(turn)

    def at(self, p):
        a, b = p
        return self.x + (a * self.c - b * self.n) * self.s, self.y + (a * self.n + b * self.c) * self.s

    def poly(self, *pts, fill=0):
        self.d.polygon([self.at(p) for p in pts], fill, 1)

    def line(self, *pts, wide=1):
        self.d.line([self.at(p) for p in pts], 1, wide)

    def ball(self, x, y, r, fill=0, ry=None):
        a, b = self.at((x, y))
        self.d.ellipse((a - r * self.s, b - (ry or r) * self.s, a + r * self.s, b + (ry or r) * self.s), fill, 1)

    def panel(self, x, y, w, h, n=4, m=2):
        """A solar panel, n cells by m."""
        self.poly((x, y), (x + w, y), (x + w, y + h), (x, y + h))
        for k in range(1, n):
            self.line((x + w * k / n, y), (x + w * k / n, y + h))
        for k in range(1, m):
            self.line((x, y + h * k / m), (x + w, y + h * k / m))


def voyager(d, x, y, s, t):
    p = Pencil(d, x, y, s, .06 * np.sin(t * .4))
    p.line((8, 10), (74, 44)); p.line((8, 14), (72, 47))            # the camera boom, then the power one
    for k in range(6):
        p.line((14 + k * 10, 13 + k * 5.2), (20 + k * 10, 19 + k * 5.2))
    p.line((-8, 12), (-62, 40), wide=2)
    for k in range(3):
        p.poly((-40 - k * 12, 24 + k * 6), (-32 - k * 12, 20 + k * 6), (-28 - k * 12, 30 + k * 6), (-36 - k * 12, 34 + k * 6))
    p.line((-4, 14), (-76, -30)); p.line((-20, 20), (-20, 56)); p.line((4, 20), (30, 56))
    p.poly((66, 38), (78, 38), (80, 52), (66, 52)); p.ball(73, 45, 4, 1)
    p.poly((-22, 6), (-14, 2), (14, 2), (22, 6), (22, 18), (14, 22), (-14, 22), (-22, 18))
    for k in (-14, -5, 5, 14):
        p.line((k, 3), (k, 21))
    p.ball(-9.5, 12, 4, 1)                                          # the golden record
    p.poly((-40, -28), (40, -28), (26, -8), (12, 0), (-12, 0), (-26, -8))
    p.ball(0, -28, 40, 0, 9)
    p.line((-20, -26), (0, -50)); p.line((20, -26), (0, -50)); p.line((0, -20), (0, -50)); p.ball(0, -50, 5)


def webb(d, x, y, s, t):
    p = Pencil(d, x, y, s, .03 * np.sin(t * .5))
    for k in range(4, -1, -1):
        p.poly((-76, 34 + k * 3), (-10, 22 + k * 3), (76, 34 + k * 3), (8, 50 + k * 3))
    p.line((0, 24), (0, 6), wide=2)
    r = 9.2
    for q in range(-2, 3):
        for u in range(-2, 3):
            if abs(q + u) <= 2 and (q, u) != (0, 0):
                cx, cy = r * 1.5 * q, -12 + r * 1.732 * (u + q / 2)
                p.poly(*[(cx + r * .94 * np.cos(a), cy + r * .94 * np.sin(a)) for a in np.arange(6) * np.pi / 3])
    p.line((-30, 4), (0, -22), wide=1); p.line((30, 4), (0, -22)); p.line((0, -52), (0, -22)); p.ball(0, -20, 5)


def orbiter(d, x, y, s, t):
    p = Pencil(d, x, y, s, .05 * np.sin(t * .5))
    p.line((-20, 6), (20, 6), wide=2)
    p.panel(-76, -8, 54, 26, 5); p.panel(22, -8, 54, 26, 5)
    p.poly((-14, -10), (14, -10), (14, 26), (-14, 26)); p.line((-14, 8), (14, 8)); p.ball(-5, 17, 4); p.poly((2, 13), (10, 13), (10, 21), (2, 21))
    p.poly((-20, -26), (20, -26), (10, -12), (-10, -12)); p.ball(0, -26, 20, 0, 6); p.line((-8, -25), (0, -40)); p.line((8, -25), (0, -40)); p.ball(0, -40, 2, 1)
    p.line((8, 26), (18, 46)); p.line((-8, 26), (-14, 40))


def rover(d, x, y, s, t):
    p = Pencil(d, x, y + abs(np.sin(t * 2)) * s, s)
    for k in range(-80, 81, 20):
        p.line((k, 46 + 2 * np.sin(k)), (k + 20, 46 + 2 * np.sin(k + 20)))
    for a, b in ((-60, 50), (-30, 54), (12, 52), (50, 51), (66, 55)):
        p.ball(a, b, 2)
    p.poly((-52, 0), (-34, -8), (-28, 4), (-46, 14)); p.line((-44, -4), (-36, 8)); p.line((-40, -6), (-32, 6))
    p.line((-20, 22), (-34, 34)); p.line((-20, 22), (4, 30)); p.line((14, 20), (32, 34)); p.line((14, 20), (0, 30))
    p.poly((-32, 2), (32, 2), (28, 18), (-28, 18)); p.line((-32, 8), (31, 8))
    p.line((18, 2), (18, -36), wide=3)
    look = 3 * np.sin(t * .9)
    p.poly((8 + look, -48), (30 + look, -48), (30 + look, -36), (8 + look, -36)); p.ball(14 + look, -42, 3, 1); p.ball(24 + look, -42, 3, 1)
    p.line((32, 8), (54, -2), wide=2); p.line((54, -2), (60, 20), wide=2); p.poly((54, 18), (68, 20), (66, 30), (53, 28))
    p.poly((-14, -8), (0, -12), (4, -2), (-10, 2))
    for cx in (-34, -4, 32):
        p.ball(cx, 37, 9); p.ball(cx, 37, 4)
        a = t * 1.5
        p.line((cx - 8 * np.cos(a), 37 - 8 * np.sin(a)), (cx + 8 * np.cos(a), 37 + 8 * np.sin(a)))


def juno(d, x, y, s, t):
    p = Pencil(d, x, y, s, t * .35)
    for k in range(3):
        a = k * 2 * np.pi / 3
        q = Pencil(d, x, y, s, t * .35 + a)
        q.panel(14, -9, 60, 18, 8)
    p.poly(*[(16 * np.cos(a), 16 * np.sin(a)) for a in np.arange(6) * np.pi / 3])
    p.ball(0, 0, 11); p.ball(0, 0, 3, 1)


def telescope(d, x, y, s, t):
    p = Pencil(d, x, y, s, -.35 + .04 * np.sin(t * .5))
    p.panel(-30, -52, 34, 24, 4, 3); p.panel(-30, 28, 34, 24, 4, 3); p.line((-13, -28), (-13, 28), wide=2)
    p.poly((-46, -16), (-10, -16), (-10, 16), (-46, 16)); p.poly((-10, -13), (58, -13), (58, 13), (-10, 13)); p.ball(58, 0, 5, 0, 13)
    p.poly((58, -13), (74, -24), (74, -20), (60, -9)); p.line((10, -13), (10, 13)); p.line((30, -13), (30, 13))


def pluto(d, x, y, s, t):
    p = Pencil(d, x, y, s, .05 * np.sin(t * .4))
    p.poly((-26, 10), (-72, 32), (-68, 42), (-22, 24))
    for k in range(5):
        p.line((-32 - k * 8, 13 + k * 3.8), (-29 - k * 8, 27 + k * 3.6))
    p.poly((-34, 6), (22, 0), (44, 14), (40, 28), (-24, 34)); p.line((-34, 6), (-24, 34)); p.line((22, 0), (18, 30))
    p.poly((-36, -22), (36, -22), (20, 0), (-18, 2)); p.ball(0, -22, 36, 0, 10); p.line((-14, -20), (0, -46)); p.line((14, -20), (0, -46)); p.ball(0, -46, 4)


def parker(d, x, y, s, t):
    p = Pencil(d, x, y, s)
    p.d.ellipse((x - 165 * s, y - 60 * s, x - 45 * s, y + 60 * s), 1)
    for n in range(16):
        a = n * np.pi / 8 + t * .2
        p.line((-105 + 65 * np.cos(a), 65 * np.sin(a)), (-105 + (74 + 5 * np.sin(t * 3 + n * 2)) * np.cos(a), (74 + 5 * np.sin(t * 3 + n * 2)) * np.sin(a)), wide=2)
    p.poly((8, -34), (16, -34), (16, 34), (8, 34)); p.poly((16, -16), (30, -10), (30, 10), (16, 16)); p.poly((30, -12), (62, -8), (62, 8), (30, 12))
    p.poly((34, -12), (44, -30), (52, -28), (42, -10)); p.poly((34, 12), (44, 30), (52, 28), (42, 10)); p.line((62, 0), (80, 0))
    for k in (38, 46, 54):
        p.line((k, -10), (k, 10))


def sentinel(d, x, y, s, t):
    p = Pencil(d, x, y, s, .1 * np.sin(t * .5))
    for a, b, u, v in ((-34, 0, -78, -20), (34, 0, 78, -20), (-20, 24, -44, 56), (20, 24, 44, 56)):
        p.line((a, b), (u, v))
    p.ball(-78, -20, 3, 1); p.ball(78, -20, 3, 1)
    p.poly((-34, -14), (34, -14), (34, 22), (-34, 22)); p.ball(0, 22, 34, 0, 8); p.poly((-34, -14), (34, -14), (34, 20), (-34, 20))
    for k in range(6):                                              # it spins
        a = (k / 6 + t * .12) % 1 * np.pi
        p.line((-34 * np.cos(a), -14), (-34 * np.cos(a), 22))
    p.line((-34, 4), (34, 4)); p.ball(0, -14, 34, 0, 8); p.poly((-8, -34), (8, -34), (5, -16), (-5, -16)); p.line((0, -34), (0, -50), wide=2)


def lucy(d, x, y, s, t):
    p = Pencil(d, x, y, s, .05 * np.sin(t * .5))
    p.line((-20, 0), (20, 0), wide=2)
    for cx in (-48, 48):
        p.ball(cx, 0, 30)
        for a in np.arange(10) * np.pi / 5:
            p.line((cx, 0), (cx + 30 * np.cos(a), 30 * np.sin(a)))
        p.ball(cx, 0, 4)
    p.poly((-13, -14), (13, -14), (13, 18), (-13, 18)); p.ball(0, -18, 17, 0, 6); p.line((0, -18), (0, -30)); p.ball(-4, 6, 4); p.poly((-6, 18), (6, 18), (4, 30), (-4, 30))


def moonship(d, x, y, s, t):
    p = Pencil(d, x, y, s, .05 * np.sin(t * .4))
    for a in (.45, 2.69, 3.59, 5.83):
        q = Pencil(d, *p.at((-14, 0)), s, a)
        q.panel(16, -6, 54, 12, 4)
    p.poly((-36, -16), (6, -16), (6, 16), (-36, 16)); p.line((-20, -16), (-20, 16)); p.poly((-36, -8), (-48, -12), (-48, 12), (-36, 8))
    p.poly((6, -20), (38, -7), (38, 7), (6, 20)); p.poly((16, -9), (22, -7), (22, -2), (16, -2))


def echo(d, x, y, s, t):
    p = Pencil(d, x, y, s, t * .3)
    p.poly(*[(r * np.cos(a), r * np.sin(a)) for a, r in zip(np.arange(9) * 2 * np.pi / 9, (40, 34, 44, 38, 46, 34, 40, 48, 36))])
    for a, b, r in ((-12, -10, 9), (14, 6, 7), (-8, 18, 5), (12, -20, 4)):
        p.ball(*(a, b), r)


CRAFT = {                                                           # the network's code: the drawing, and what it's up to
    "ACE": (sentinel, "Watching the solar wind since 1997"), "BEPI": (orbiter, "Europe and Japan's Mercury mission"),
    "CAPS": (orbiter, "A Moon orbiter the size of a microwave"), "CGO": (telescope, "Photographs the Earth's faint glow"),
    "CH2O": (orbiter, "India's Moon orbiter"), "CHDR": (telescope, "An X-ray telescope, up there since 1999"),
    "DSCO": (sentinel, "Looks at the sunny side of the Earth"), "EM2": (moonship, "NASA's Moon ship"), "EM3": (moonship, "NASA's Moon ship"),
    "EMM": (orbiter, "The Emirates' Mars orbiter"), "ESCB": (orbiter, "One of twins bound for Mars"), "ESCG": (orbiter, "One of twins bound for Mars"),
    "EURC": (orbiter, "Bound for Jupiter's moon Europa"), "GSSR": (echo, "Bouncing radar off passing rocks"), "GTL": (sentinel, "Explores the Earth's magnetic tail"),
    "HYB2": (orbiter, "Japan's asteroid explorer"), "IMAP": (sentinel, "Maps the edge of the solar system"), "JNO": (juno, "Orbiting Jupiter since 2016"),
    "JWST": (webb, "The biggest mirror in space"), "KPLO": (orbiter, "Korea's Moon orbiter, Danuri"), "LRO": (orbiter, "Mapping the Moon since 2009"),
    "LUCY": (lucy, "Touring Jupiter's Trojan asteroids"), "M01O": (orbiter, "At Mars since 2001"), "M20": (rover, "A rover in Jezero Crater, Mars"),
    "MEX": (orbiter, "At Mars since 2003"), "MMS1": (sentinel, "One of four in formation"), "MMS2": (sentinel, "One of four in formation"),
    "MMS3": (sentinel, "One of four in formation"), "MMS4": (sentinel, "One of four in formation"), "MRO": (orbiter, "At Mars since 2006"),
    "MSL": (rover, "A rover in Gale Crater, Mars"), "MVN": (orbiter, "Studies the thin air of Mars"), "NHPC": (pluto, "Flew past Pluto in 2015"),
    "ORX": (orbiter, "Off to see the asteroid Apophis"), "PSYC": (orbiter, "Bound for a metal asteroid"), "RST": (telescope, "A wide-eyed space telescope"),
    "SOHO": (sentinel, "Watching the Sun since 1995"), "SPP": (parker, "The closest ever to the Sun"), "STA": (sentinel, "Watches the Sun from the side"),
    "SWFO": (sentinel, "A lookout for space weather"), "TESS": (telescope, "Hunting for other worlds"), "TGO": (orbiter, "Sniffs the air of Mars"),
    "THB": (sentinel, "Circling the Moon"), "THC": (sentinel, "Circling the Moon"), "VGR1": (voyager, "Left in 1977. Now between the stars"),
    "VGR2": (voyager, "Left in 1977. Now between the stars"), "WIND": (sentinel, "Watching the solar wind since 1994"), "XMM": (telescope, "Europe's X-ray telescope")}


def about(code):
    return CRAFT.get(code, (orbiter, "Phoning home"))
