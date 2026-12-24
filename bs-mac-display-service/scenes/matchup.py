"""A game to come, the way TV put it up before kickoff: who against whom, over the field, and when. Helmets for football, a bat and a glove for baseball, basketballs for basketball.

The helmets have the first letter of the team on them, and not its logo, which is the team's own."""
import datetime as dt
import functools

import numpy as np
from PIL import Image, ImageDraw

from paint import black, halo, large, pattern, pen, words
from screen import H, W, bayer, font

BIG, WIDE, TALL = 4, 128, 116                               # emblems are drawn this many times larger, then shrunk
HORIZON, IN = 150, .7                                       # where the field starts, and seconds for a team to come on
SPORTS = "football", "baseball", "basketball"


class _Pic:
    """Shapes with a thick black edge, filled with a gray."""

    def __init__(self):
        self.gray, self.there = (Image.new("L", (WIDE * BIG, TALL * BIG), 0) for _ in range(2))

    def put(self, draw, gray, edge=3):
        """draw(d, ink) puts a shape on a drawing. It goes on with an edge around it."""
        m = Image.new("L", self.gray.size, 0)
        draw(ImageDraw.Draw(m), 255)
        small = np.asarray(m.resize((WIDE, TALL), Image.BOX)) > 127
        fat = grown(small, edge)
        g, t = (np.array(im.resize((WIDE, TALL), Image.NEAREST)) for im in (self.gray, self.there))
        g[fat], t[fat] = 0, 255
        g[small] = round(gray * 255)
        self.gray, self.there = Image.fromarray(g).resize(self.gray.size, Image.NEAREST), Image.fromarray(t).resize(self.gray.size, Image.NEAREST)
        return small

    def done(self):
        """(ink: True white, mask), with a white line all around so it shows on the crowd."""
        g, t = (np.array(im.resize((WIDE, TALL), Image.NEAREST)) for im in (self.gray, self.there))
        t = t > 0
        white = bayer(g / 255)
        ring = grown(t, 3) & ~t
        return (white & t) | ring, t | ring


def grown(m, n):
    for _ in range(n):
        p = np.pad(m, 1)
        m = p[1:-1, 1:-1] | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
    return m


def _at(points):
    return [(x * BIG, y * BIG) for x, y in points]


def _box(*b):
    return [v * BIG for v in b]


def _bar(d, points, ink, wide):
    d.line(_at(points), ink, wide * BIG, "curve")
    for x, y in _at((points[0], points[-1])):
        d.ellipse((x - wide * BIG / 2, y - wide * BIG / 2, x + wide * BIG / 2, y + wide * BIG / 2), ink)


def helmet(letter, dark):
    p = _Pic()

    def shell(d, ink):
        d.ellipse(_box(6, 4, 100, 94), ink)
        d.polygon(_at([(6, 48), (7, 74), (13, 94), (26, 103), (58, 105), (66, 98), (66, 60), (100, 50)]), ink)
        d.polygon(_at([(68, 116), (66, 90), (67, 74), (74, 62), (86, 56), (128, 53), (128, 116)]), 0)
    p.put(shell, 0 if dark else 1)
    p.put(lambda d, ink: d.arc(_box(13, 11, 95, 96), 200, 318, ink, 6 * BIG), 1 if dark else 0, 0)
    p.put(lambda d, ink: d.ellipse(_box(48, 76, 58, 86), ink), 1 if dark else 0, 0)
    hole = [(70, 72), (76, 64), (96, 58), (114, 66), (121, 80), (118, 100), (108, 110), (84, 108), (68, 98)]
    p.put(lambda d, ink: d.polygon(_at(hole), ink), 0, 0)
    for points in ([(98, 58), (115, 67), (121, 82), (117, 100), (107, 110), (84, 107), (62, 92)], [(64, 76), (120, 80)], [(66, 93), (118, 96)], [(98, 79), (99, 108)]):
        p.put(lambda d, ink: _bar(d, points, ink, 5), 1, 1)
    ink, mask = p.done()
    f = black()
    with pen(f) as d:
        words(d, 48, 30, letter, font(48, "New York", "bold"), 1, .5)
    g = f[:TALL, :WIDE]
    y, x = np.flatnonzero(g.any(1)), np.flatnonzero(g.any(0))
    g = np.roll(g, (50 - (y[0] + y[-1]) // 2, 42 - (x[0] + x[-1]) // 2), (0, 1))
    around = grown(g, 3)
    if dark:
        ink[around] = False
        ink[g] = True
    else:
        ink[g] = False
    return ink, mask


def _ball(p, x, y, r=15):
    p.put(lambda d, ink: d.ellipse(_box(x - r, y - r, x + r, y + r), ink), 1)
    for side in (-1, 1):                                    # two seams
        c = x + side * r * 1.45
        p.put(lambda d, ink: d.arc(_box(c - r, y - r, c + r, y + r), *((-42, 42) if side < 0 else (138, 222)), ink, 2 * BIG), 0, 0)


def bat(letter, dark):
    p = _Pic()
    a, b = np.array((14., 104.)), np.array((112., 12.))     # from the knob to the end
    u = (b - a) / np.hypot(*(b - a))
    n = np.array((-u[1], u[0]))
    long = np.hypot(*(b - a))
    half = [(0, 5), (.35, 5), (.55, 8), (.75, 12), (.94, 12.5), (1, 8)]

    def wood(d, ink):
        d.polygon(_at([a + u * long * q + n * w for q, w in half] + [a + u * long * q - n * w for q, w in half[::-1]]), ink)
        d.ellipse(_box(*(a - 8), *(a + 8)), ink)
        end = a + u * (long - 8)
        d.ellipse(_box(*(end - 11), *(end + 11)), ink)
    p.put(wood, 1)
    for q in (.1, .17, .24, .31):                           # tape on the handle
        c = a + u * long * q
        p.put(lambda d, ink: d.line(_at([c + n * 6 - u * 3, c - n * 6 + u * 3]), ink, 3 * BIG), 0, 0)
    p.put(lambda d, ink: d.line(_at([a + u * long * .62 - n * 2, a + u * long * .9 - n * 2]), ink, 2 * BIG), 0, 0)
    _ball(p, 88, 86, 19)
    return p.done()


def glove(letter, dark):
    p = _Pic()
    for x0, y0, x1, y1 in ((38, 60, 28, 22), (54, 54, 50, 13), (71, 54, 73, 12), (86, 60, 94, 22)):              # fingers
        p.put(lambda d, ink: _bar(d, [(x0, y0), (x1, y1)], ink, 18), .5)
    p.put(lambda d, ink: _bar(d, [(42, 88), (22, 70), (13, 52)], ink, 19), .5)                                    # and a thumb
    p.put(lambda d, ink: (d.ellipse(_box(26, 42, 100, 106), ink), d.rounded_rectangle(_box(42, 88, 88, 112), 6 * BIG, ink)), .5)
    p.put(lambda d, ink: d.line(_at([(44, 101), (86, 101)]), ink, 3 * BIG), 0, 0)
    p.put(lambda d, ink: d.arc(_box(36, 50, 92, 98), 20, 170, ink, 3 * BIG), 0, 0)
    for k in range(3):                                      # the web
        p.put(lambda d, ink: d.line(_at([(17 + k * 5, 46 - k * 5), (30 + k * 3, 58 - k * 5)]), ink, 2 * BIG), 0, 0)
    _ball(p, 62, 62, 20)
    return p.done()


def basketball(letter, dark):
    p = _Pic()
    x, y, r = 62, 58, 52
    where = p.put(lambda d, ink: d.ellipse(_box(x - r, y - r, x + r, y + r), ink), 0 if dark else 1)
    ink, mask = p.done()
    im = Image.new("L", (WIDE * BIG, WIDE * BIG), 0)
    d, m, wide = ImageDraw.Draw(im), WIDE / 2, 4 * BIG
    d.line(_at([(m, 0), (m, WIDE)]), 255, wide); d.line(_at([(0, m), (WIDE, m)]), 255, wide)
    for side in (-1, 1):
        c = m + side * r * 1.22
        d.ellipse(_box(c - r * .82, m - r * .82, c + r * .82, m + r * .82), None, 255, wide)
    seams = np.asarray(im.rotate(24, Image.BICUBIC).resize((WIDE, WIDE), Image.BOX)) > 127
    seams = np.roll(seams, (round(y - m), round(x - m)), (0, 1))[:TALL]
    ink[seams & where] = dark
    return ink, mask


EMBLEMS = dict(football=(helmet, helmet), baseball=(bat, glove), basketball=(basketball, basketball))       # visitors, then home: they bat first


@functools.lru_cache(None)
def place(sport):
    """Where they play: a crowd, and a field or a floor."""
    f = black()
    r = np.random.default_rng(1988)
    for row, y in enumerate(range(4, HORIZON - 8, 7)):      # everybody's heads
        for x in range(row % 2 * 5, W, 10):
            if r.random() < .4:
                f[y:y + 3, x + 1:x + 4] = True
                f[y + 4:y + 5, x:x + 5] = True
    f[HORIZON - 9:HORIZON] = False
    f[HORIZON - 9:HORIZON - 7] = f[HORIZON - 2:HORIZON] = True              # the wall
    below = np.s_[HORIZON:H]
    f[below] = pattern(.12 if sport != "basketball" else .25)[below]
    with pen(f) as d:
        if sport == "football":
            for k in range(-8, 9):
                d.line((256 + k * 62, HORIZON, 256 + k * 130, H), 1, 2)
            for y in (186, 238):                            # hash marks
                q = 62 + 68 * (y - HORIZON) / (H - HORIZON)
                for k in range(-40, 41):
                    x = 256 + k * q / 5
                    d.line((x, y - 3, x, y + 3), 1)
        elif sport == "baseball":
            for k in range(-9, 9, 2):                       # mown in stripes
                m = Image.new("1", (W, H), 0)
                ImageDraw.Draw(m).polygon([(256 + k * 40, HORIZON), (256 + (k + 1) * 40, HORIZON), (256 + (k + 1) * 130, H), (256 + k * 130, H)], 1)
                d.bitmap((0, 0), m, 0)
            d.line((-20, HORIZON + 26, 256, H + 40), 1, 3); d.line((W + 20, HORIZON + 26, 256, H + 40), 1, 3)
        else:
            for k in range(-20, 21):                        # floorboards
                d.line((256 + k * 26, HORIZON, 256 + k * 62, H), 0)
            d.line((0, HORIZON + 12, W, HORIZON + 12), 1, 2)
            d.arc((136, HORIZON - 60, 376, HORIZON + 86), 0, 180, 1, 3); d.line((0, H - 100, W, H - 100), 1, 2)
    return f


def day(t, now):
    """"Tomorrow, 12:00 PM"."""
    gone = (t.date() - now.date()).days
    return f"{'Today' if gone == 0 else 'Tomorrow' if gone == 1 else f'{t:%A}'}, {t:%-I:%M %p}"


class Matchup:
    def __init__(self, g, now=None):
        self.back = place(g["sport"])
        self.sides = []
        us, them = g["us"], g["them"]
        for k, side in enumerate((them, us) if us["home"] else (us, them)):                   # visitors on top
            city, name = side.get("city") or "", side["name"]
            pic = EMBLEMS[g["sport"]][k]((city or name)[:1].upper(), k == 1)
            t, y = black(), 4 + k * 126
            with pen(t) as d:
                if city:
                    words(d, 154, y + 10, city, font(24, "New York", "bold"))
                f = next((font(s, "New York", "bold") for s in (48, 36, 24) if font(s, "New York", "bold").getlength(name) <= 350), font(24, "New York", "bold"))
                words(d, 154, y + (40 if city else 26), name, f)
                if k:
                    words(d, 154, y - 18, "at", font(24, "New York"))
            self.sides.append((pic, (12, y), t))
        self.when = black()
        with pen(self.when) as d:
            large(d, 256, 280, day(dt.datetime.fromtimestamp(g["time"]), now or dt.datetime.now()), 496, (48, 36, 24), 1, .5, style="bold")

    def frame(self, t):
        f = self.back.copy()
        r = np.random.default_rng(int(t * 5))
        if t * 5 % 1 < .5:                                  # somebody's flash goes off
            x, y = r.integers(10, W - 10), r.integers(10, HORIZON - 20)
            f[y - 5:y + 6, x] = f[y, x - 5:x + 6] = f[y - 2:y + 3, x - 2:x + 3] = True
        for k, ((ink, mask), (x, y), text) in enumerate(self.sides):
            q = min(max((t - k * .35) / IN, 0), 1)
            off = round((1 - q) ** 2 * W) * (1 if k else -1)            # one team from each side
            if q <= 0 or abs(off) >= W:
                continue
            g = np.zeros_like(text)
            a, b = max(off, 0), W + min(off, 0)
            g[:, a:b] = text[:, a - off:b - off]
            halo(f, g, 4)
            x += off
            x0, x1 = max(x, 0), min(x + WIDE, W)
            if x0 < x1:
                m = mask[:, x0 - x:x1 - x]
                f[y:y + TALL, x0:x1][m] = ink[:, x0 - x:x1 - x][m]
        if t > 1.5:
            halo(f, self.when, 5)
        return f
