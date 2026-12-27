"""New York City's own codes, in pictures that move, for scenes/codes.py: fronts that get inspected, sheds that stay up, fire escapes, and how bright a sign has to be in Times Square.

Each draws like the ones in building.py. The numbers were looked up in December 2026, in the city's codes, rules and zoning resolution where they could be found."""
import math
import random

from building import FLOOR, TOP, big, dim, flame, smell, verdict
from minigames.kit import ease, folk, front, side
from screen import W

N = "New York"
_r = random.Random(11)
WHO = [folk(_r, shades=False) for _ in range(8)]
WORKER = folk(_r, hair="hardhat", top=.4, pants=.2, skirt=False, shades=False)
CLIMBS = [folk(_r, skirt=False, shades=False, hair=h) for h in ("bun", "short", "curls")]


def wall(p, x0, y0, x1, y1, g=.8, course=10):
    p.box(x0, y0, x1, y1, g, 0., 3)
    for k, y in enumerate(range(int(y0) + course, int(y1), course)):
        p.line([(x0 + 2, y), (x1 - 2, y)], g - .2, 1)
        for x in range(int(x0) + 6 + (k % 2) * 11, int(x1) - 4, 22):
            p.line([(x, y - course + 1), (x, y - 1)], g - .2, 1)


def panes(p, x0, y0, wide, high, across, down, w=16, h=22, lit=5):
    """Rows of windows."""
    for a in range(across):
        for b in range(down):
            x, y = x0 + (a + .5) * wide / across - w / 2, y0 + (b + .5) * high / down - h / 2
            p.box(x, y, x + w, y + h, 1. if (a * 3 + b * 5) % lit == 0 else .15, 0., 2); p.line([(x, y + h / 2), (x + w, y + h / 2)], .8, 1)


def street(p, y=FLOOR - 14):
    p.box(-3, y, W + 3, FLOOR + 3, .7, 0., 3)


def shed(p, x0, x1, y, foot, lit=True):
    """The green ones. It's black and white, so take my word for it."""
    p.box(x0, y - 24, x1, y, .35, 0., 3); p.box(x0 - 4, y, x1 + 4, y + 8, .6, 0., 2)
    for x in range(int(x0) + 6, int(x1), 62):
        p.box(x, y + 8, x + 6, foot, .5, 0., 1)
        if x + 62 < x1:
            p.line([(x + 6, y + 10), (x + 66, foot - 34)], .3, 2); p.line([(x + 66, y + 10), (x + 6, foot - 34)], .3, 2)
        if lit:
            p.disc(x + 34, y + 13, 5, 1., 0., 1)


# -- fronts, and what's under them -----------------------------------------------------------------


def facade(p, t):
    wall(p, 16, TOP - 6, 268, FLOOR + 6)
    panes(p, 24, TOP + 4, 236, 180, 4, 3, 26, 38)
    q = t % 6
    y = 84 + 30 * math.sin(t * .5)
    x = 146 + 8 * math.sin(t * 1.3)
    p.line([(146, TOP - 6), (x, y + 6)], 0., 3)
    tap = max(math.sin(t * 7), 0)
    front(p, x, y + 108, 108, WORKER, None, ((-24, 66), (24 + 6 * tap, 88)), "ok" if q < 4.4 else "wow", .8)
    p.line([(x + 30 + 7 * tap, y + 12), (x + 46 + 7 * tap, y + 4)], .3, 5); p.box(x + 42 + 7 * tap, y - 5, x + 52 + 7 * tap, y + 12, .1)
    p.line([(204, 92), (212, 104), (206, 114), (216, 126)], 0., 3)
    if q > 4.4:                                             # that's why
        d = (q - 4.4)
        p.box(206 + 40 * d, 96 + 240 * d * d, 226 + 40 * d, 107 + 240 * d * d, .5, 0., 2)
    big(p, "Every", 390, 46, 36); big(p, "5 years", 390, 82, 48)
    p.say("7 stories", 390, 156, 24, 0., .5, "New York"); p.say("or taller", 390, 184, 24, 0., .5, "New York")


def grades(p, t):
    for k, (name, good) in enumerate((("Safe", 1), ("SWARMP", 0), ("Unsafe", -1))):
        x = 88 + k * 168
        shake = 2 * math.sin(t * 40) if good < 0 else 0
        wall(p, x - 56 + shake, 40, x + 56 + shake, 186)
        panes(p, x - 52 + shake, 44, 104, 138, 2, 2, 24, 40)
        if good < 1:
            for pts in ([(0, 44), (-8, 66), (5, 88), (-4, 110)], [(-48, 108), (-20, 114), (6, 108), (44, 120)])[:1 if good == 0 else 2]:
                p.line([(x + a + shake, b) for a, b in pts], 0., 4)
        if good < 0:
            for n in range(3):
                d = (t * .8 + n / 3) % 1
                p.box(x - 40 + n * 36, 110 + 120 * d * d, x - 28 + n * 36, 118 + 120 * d * d, .5, 0., 2)
        if t > 1 + k:
            if good:
                verdict(p, x + 44, 52, good > 0, t - 1 - k)
            else:
                p.disc(x + 44, 52, 21, 1., 0., 4); p.say("?", x + 45, 34, 36, 0.)
        p.say(name, x, 196, 36 if good else 24, 0., .5, "New York")


def sheds(p, t):
    wall(p, -4, TOP - 6, W + 4, 160)
    panes(p, 20, TOP, 470, 76, 7, 1, 30, 46)
    street(p, 222)
    shed(p, 20, 492, 138, 222)
    for k, w in enumerate(WHO[:3]):
        side(p, (t * 42 + k * 190) % 640 - 60, 230, 74, w, 1, t + k)
    d = t % 3
    y = 40 + 190 * d * d if d < .6 else 108 - 34 * math.sin(min((d - .6) / .5, 1) * math.pi)
    x = 380 + max(d - .6, 0) * 26 if d < 1.1 else 393
    p.box(x, y - 8, x + 20, y + 4, .5, 0., 2)
    if .6 < d < 1.2:
        p.loud("BONK", 390, 50, 24, 1., 0., 3)
    big(p, "300 pounds", 170, 50, 36); p.loud("a square foot", 170, 90, 24, 0., 1., 4)


def forever(p, t):
    wall(p, 196, TOP - 6, W + 4, 160)
    panes(p, 210, TOP, 290, 76, 4, 1, 30, 46)
    street(p, 222)
    shed(p, 210, 500, 138, 222)
    years = min(int(max(t - 1, 0) * 1.7), 15)
    grow = years / 15
    for k in range(4):                                      # what comes up through the deck
        x, h = 240 + k * 70, (16 + 34 * grow * (1 + k % 2 * .5)) * (grow > k / 6)
        if h > 0 and grow:
            p.line([(x, 114), (x, 114 - h)], 0., 3); p.disc(x, 112 - h, 5 + 13 * grow, .45, 0., 2)
    for k in range(min(years // 2, 6)):
        p.oval(226 + k * 44, 102, 244 + k * 44, 114, .4, 0., 1); p.disc(243 + k * 44, 101, 4, .3, 0., 1)
    p.box(14, 48, 180, 206, 1., 0., 4); p.box(14, 48, 180, 84, .1); p.say("Shed up", 97, 50, 24, 1., .5, "New York")
    p.say(years, 97, 88, 72, 0., .5, "New York"); p.say("years" if years != 1 else "year", 97, 166, 24, 0., .5, "New York")


def siamese(p, t):
    wall(p, -4, TOP - 6, W + 4, 190, .85); street(p, 190)
    for k, (cap, what) in enumerate((("Red", "Standpipe"), ("Green", "Sprinkler"), ("Yellow", "Both"))):
        x = 92 + k * 164
        y = 116
        on = int(t / 1.4) % 3 == k
        p.box(x - 72, y - 30, x + 72, y + 34, 1., 0., 4, r=30)
        for s in (-1, 1):
            r = 27 + 3 * on * abs(math.sin(t * 8))
            p.disc(x + s * 36, y + 2, r, (.25, .5, .9)[k], 0., 4)
            for m in range(3):                              # the lugs, for the wrench
                a = m * math.tau / 3 + (t * 2 if on else 0)
                p.disc(x + s * 36 + 18 * math.cos(a), y + 2 + 18 * math.sin(a), 4, 1. if k < 2 else 0., None)
            p.disc(x + s * 36, y + 2, 7, 1. if k < 2 else .4, 0., 2)
        big(p, cap, x, 42, 36); p.box(x - 74, 158, x + 74, 190, 1., 0., 3); p.say(what, x, 159, 24, 0., .5, "New York")


# -- fire escapes ----------------------------------------------------------------------------------


def _balcony(p, x0, x1, y, high=34):
    p.box(x0, y, x1, y + 6, .1, None)
    p.line([(x0, y - high), (x1, y - high)], 0., 4)
    for k in range(int((x1 - x0) / 11) + 1):
        p.line([(x0 + k * 11, y - high), (x0 + k * 11, y)], 0., 2)


def escapes(p, t):
    wall(p, 16, TOP - 6, 300, FLOOR + 6, .75)
    ys = 88, 152, 216
    for k, y in enumerate(ys):
        for x in (60, 210):
            p.box(x, y - 46, x + 40, y - 2, .15, 0., 3); p.line([(x, y - 24), (x + 40, y - 24)], .9, 3)
    flame(p, 230, 82, 38 + 5 * math.sin(t * 9), t)
    smell(p, 230, 46, t, 4, 30)
    for k, y in enumerate(ys):
        _balcony(p, 44, 266, y, 24)
        if k:
            a, b = ((236, ys[k - 1]), (150, y)) if k % 2 else ((80, ys[k - 1]), (166, y))
            p.line([a, b], 0., 6); p.line([(a[0] - 10, a[1]), (b[0] - 10, b[1])], 0., 2)
    for n, w in enumerate(CLIMBS):
        q = (t * .22 + n / 3) % 1
        k = min(int(q * 3), 2)
        u = q * 3 - k
        a, b = ((236, 150), (80, 166), (236, 150))[k]
        x, y = (b + (150 - b) * u, ys[k]) if k != 1 else (150 - 70 * u, ys[1])
        side(p, x, y + 1, 56, w, -1 if k != 1 else -1, t, 11, None, "wow")
    big(p, "1867", 406, 50, 72); p.say("on tenements", 406, 130, 24, 0., .5, "New York")
    p.say("None on new ones", 406, 168, 18, 0., .5, "New York"); p.say("since 1968", 406, 192, 18, 0., .5, "New York")


def clutter(p, t):
    wall(p, -4, TOP - 6, W + 4, FLOOR + 6, .85)
    for x in (70, 330):
        p.box(x, 40, x + 112, 180, .2, 0., 4); p.line([(x, 108), (x + 112, 108)], .9, 6)
    p.box(350, 118, 424, 172, .9, 0., 3)                    # an air conditioner
    for k in range(5):
        p.line([(356, 128 + k * 9), (418, 128 + k * 9)], .4, 2)
    for k in range(3):
        d = (t * 1.1 + k / 3) % 1
        p.disc(388, 176 + 34 * d, 3, .6, 0., 1)
    for k in range(3):                                      # tomatoes
        x = 60 + k * 44
        p.poly([(x - 15, 178), (x + 15, 178), (x + 10, 206), (x - 10, 206)], .5, 0., 2)
        p.line([(x, 178), (x + 4 * math.sin(t + k), 138)], 0., 3)
        for a, b in ((-9, 150), (9, 142), (1, 134)):
            p.disc(x + a + 3 * math.sin(t + k), b, 9, .4, 0., 1)
        p.disc(x + 6, 160, 6, .1, 1., 1)
    for x in (222, 290):                                    # and a bicycle
        p.disc(x, 178, 25, None, 0., 4)
        for k in range(4):
            a = k * math.pi / 4
            p.line([(x - 24 * math.cos(a), 178 - 24 * math.sin(a)), (x + 24 * math.cos(a), 178 + 24 * math.sin(a))], .4, 1)
    p.line([(222, 178), (240, 146), (276, 146), (254, 178), (222, 178)], 0., 5); p.line([(254, 178), (238, 138)], 0., 5); p.line([(290, 178), (272, 134), (286, 130)], 0., 5); p.line([(228, 137), (248, 137)], 0., 6)
    _balcony(p, 10, 502, 206, 44)
    for k, x in enumerate((104, 256, 388)):
        verdict(p, x, 84, False, t - 1 - k * .9, 26)


def ladder(p, t):
    wall(p, -4, TOP - 6, 330, FLOOR, .82); street(p, 222)
    _balcony(p, 60, 300, 92, 30)
    q = t % 6
    fall = 76 * min(max(q - 1.4, 0) / .35, 1) ** 2
    y0, y1 = 44 + fall, 146 + fall
    for x in (150, 186):
        p.box(x - 3, TOP, x + 3, 100, .5, None); p.line([(x, y0), (x, y1)], 0., 6)
    for k in range(7):
        p.line([(150, y0 + 6 + k * 15), (186, y0 + 6 + k * 15)], 0., 4)
    if 1.75 < q < 2.3:
        p.loud("CLANG!", 168, 150, 36, 1., 0., 4)
    front(p, 256, 92, 64, CLIMBS[0], None, ((-20, 60), (14, 46)), "glad" if q > 1.8 else "wow", -.6)
    dim(p, 352, 95, 352, 222, None); big(p, "16 feet", 432, 116, 36); p.say("at most", 432, 158, 24, 0., .5, "New York")
    big(p, '15" wide', 438, 50, 24)


# -- signs, and the sky ------------------------------------------------------------------------------


def _sign(p, x0, y0, x1, y1, text, on, size=24):
    p.box(x0, y0, x1, y1, 1. if on else 0., 0., 3); p.box(x0 + 4, y0 + 4, x1 - 4, y1 - 4, 0. if on else 1., None)
    p.box(x0 + 7, y0 + 7, x1 - 7, y1 - 7, 1. if on else 0., None); p.say(text, (x0 + x1) / 2, (y0 + y1) / 2 - size * .62, size, 0. if on else 1., .5)


def mustlight(p, t):
    p.box(-3, TOP - 4, W + 3, FLOOR + 6, .15, None)
    for x, lit in ((18, False), (280, True)):
        p.box(x, 40, x + 214, FLOOR + 6, .4, 1., 3)
        if not lit:
            panes(p, x + 6, 44, 202, 186, 6, 5, 15, 20, 7)
            continue
        f = int(t * 5)
        _sign(p, x + 10, 48, x + 120, 92, "CATS", f % 4 != 0)
        _sign(p, x + 128, 48, x + 204, 128, "SODA", f % 6 > 1)
        _sign(p, x + 10, 100, x + 120, 158, "CAMERAS", f % 5 > 0, 18)
        _sign(p, x + 128, 136, x + 204, 194, "HOT", f % 3 > 0)
        _sign(p, x + 10, 166, x + 120, 194, "NUTS", f % 7 > 2, 18)
        news = "NEW BUILDING HAS TO HAVE SIGNS...   "
        k = int(t * 7) % len(news)
        p.box(x + 4, 200, x + 210, 230, 0., 1., 2); p.say((news * 2)[k:k + 13], x + 10, 202, 24, 1., 0, "Geneva")
    verdict(p, 214, 60, False, t - 1.4, 24); verdict(p, 268, 212, True, t - 2.4, 22)


def luts(p, t):
    p.box(-3, TOP - 4, W + 3, FLOOR + 6, .1, None)
    glow = .6 + .4 * math.sin(t * 2.2)
    for k in range(16):
        a = k * math.pi / 8 + t * .3
        r = 64 + 42 * glow
        p.line([(126 + 66 * math.cos(a), 128 + 52 * math.sin(a)), (126 + r * 1.2 * math.cos(a), 128 + r * math.sin(a))], 1., 4)
    p.box(56, 84, 196, 172, 1., 0., 5); p.say("BUY", 126, 92, 48, 0., .5, "Geneva")
    p.box(290, 44, 476, 226, .8, 1., 3, r=14); p.box(306, 58, 460, 150, 1., 0., 3)
    for k in range(7):
        a = math.radians(205 + k * 21.7)
        p.line([(383 + 62 * math.cos(a), 144 + 62 * math.sin(a)), (383 + 74 * math.cos(a), 144 + 74 * math.sin(a))], 0., 3)
    a = math.radians(205 + 118 * glow)
    p.line([(383, 144), (383 + 66 * math.cos(a), 144 + 66 * math.sin(a))], 0., 4); p.disc(383, 144, 8, 0.)
    p.say("LUTS", 383, 156, 48, 0., .5, "New York")
    p.poly([(290, 110), (262, 96), (262, 146), (290, 132)], .5, 1., 3)


def setback(p, t):
    p.box(-3, TOP - 4, W + 3, FLOOR + 6, .97, None)
    street(p, 222)
    k = ease((t - .5) / 1.6)
    p.poly([(116, 222), (206, 222), (206 + 40 * k, 233), (116, 233)], .25, None)                                          # in the shade
    wall(p, 20, 222 - 180 * k, 116, 222, .7, 14)
    if k > .9:
        panes(p, 24, 46, 88, 170, 4, 7, 11, 14)
    p.say("1915", 162, 180, 24, 0., .5, "New York")
    for n, (a, b, y0, y1) in enumerate(((270, 440, 222, 160), (292, 418, 160, 116), (314, 396, 116, 76), (338, 372, 76, 42))):
        q = ease((t - 2.4 - n * .7) / .6)
        if q > 0:
            y = y0 - (y0 - y1) * q
            p.box(a, y, b, y0, .85, 0., 3)
            for x in range(a + 9, b - 5, 13):
                p.line([(x, y + 5), (x, y0 - 3)], .3, 3)
    if t > 5.2:
        for s in (-1, 1):
            far = min((t - 5.2) / .8, 1)
            a, b = (355 + s * 97, 172), (355 + s * 18, 30)
            for n in range(0, int(12 * far), 2):
                p.line([(a[0] + (b[0] - a[0]) * n / 12, a[1] + (b[1] - a[1]) * n / 12), (a[0] + (b[0] - a[0]) * (n + 1) / 12, a[1] + (b[1] - a[1]) * (n + 1) / 12)], 0., 4)
    p.say("1916", 466, 60, 24, 0., .5, "New York")


def tower(p, t):
    q = lambda x, y, z: (150 + (x - y) * 1.15, 176 + (x + y) * .42 - z)                                                 # from above, at an angle

    def block(a, b, high, g, base=0):
        p.poly([q(a, a, base + high), q(b, a, base + high), q(b, b, base + high), q(a, b, base + high)], min(g + .15, 1), 0., 3)
        p.poly([q(a, b, base + high), q(b, b, base + high), q(b, b, base), q(a, b, base)], g, 0., 3)
        p.poly([q(b, a, base + high), q(b, b, base + high), q(b, b, base), q(b, a, base)], g - .3, 0., 3)
    p.poly([q(-6, -6, 0), q(106, -6, 0), q(106, 106, 0), q(-6, 106, 0)], .6, 0., 2)
    block(0, 100, 26, .85)
    high = 104 * ease((t - 1.4) / 3)
    p.poly([q(25, 25, 26), q(75, 25, 26), q(75, 75, 26), q(25, 75, 26)], .2 if int(t * 3) % 2 and t < 1.6 else .7, 0., 2)
    if high > 1:
        block(25, 75, high, .9, 26)
        for k in range(1, 6):
            for z in range(36, int(20 + high), 14):
                a, b = q(25 + k * 8.3, 75, z)
                p.box(a - 2, b - 4, a + 2, b + 4, .1, None)
    big(p, "1/4", 394, 50, 72); p.say("of the lot:", 394, 136, 24, 0., .5, "New York"); p.say("no limit", 394, 166, 36, 0., .5, "New York")


def plaza(p, t):
    p.box(-3, TOP - 4, W + 3, FLOOR + 6, .97, None); street(p, 222)
    extra = min(int(max(t - 2, 0) * 2.5), 10)
    base = 120
    p.box(54, base, 164, 222, .3, 0., 3)
    for x in range(64, 160, 14):
        p.line([(x, base + 4), (x, 218)], .9, 2)
    for k in range(extra):
        p.box(54, base - 8 - k * 8, 164, base - k * 8, 1., 0., 2)
    p.box(176, 216, 300, 224, 1., 0., 3)                    # and here's the plaza
    p.disc(238, 194, 20, None, .3, 7); p.box(232, 210, 244, 217, .5)                                                      # with art
    if t > 1:
        front(p, 280, 222, 62, WHO[4], None, None, "ok", math.sin(t))
    big(p, "1 foot here", 392, 60, 24); big(p, "10 up there", 392, 100, 36); p.say(f"+{extra}", 392, 150, 48, 0., .5, "New York")


# -- water, heat and windows -------------------------------------------------------------------------


def tank(p, t):
    p.box(-3, TOP - 4, W + 3, FLOOR + 6, .97, None)
    p.box(-3, 196, 330, FLOOR + 6, .6, 0., 3)
    for x in (74, 138, 202, 256):
        p.line([(x, 142), (x - (8 if x < 160 else -8), 196)], 0., 6)
    p.line([(70, 170), (262, 170)], 0., 3); p.box(56, 138, 274, 146, .3)
    level = 84 + 8 * math.sin(t * .9)
    p.box(64, 66, 266, 138, 1., 0., 4); p.box(67, level, 263, 136, .5, None); p.box(67, 112, 263, 136, .2, None)
    for x in range(84, 264, 20):
        p.line([(x, 66), (x, level)], .6, 1)
    for y in (76, 98, 124):
        p.line([(62, y), (268, y)], 0., 3)
    p.poly([(56, 66), (165, 34), (274, 66)], .5, 0., 4)
    p.loud("Yours", 165, 82, 24, 0., 1., 3); p.loud("For fires", 165, 110, 24, 0., 1., 3)
    p.limb([(290, FLOOR), (290, 84), (266, 84)], .8, 8)
    for k in range(3):
        q = (t * .7 + k / 3) % 1
        p.disc(290, 230 - 140 * q, 3, 0., None)
    for k in range(9):                                      # the building
        p.box(352, 206 - k * 20, 424, 226 - k * 20, .85 if k < 6 else .4, 0., 2)
        p.say(k + 1, 345, 205 - k * 20, 14, 0., 1)
    y = 226 - 120 * abs(math.sin(t * .8))
    p.box(430, y, 444, 226, .3, 0., 2); p.say("City", 480, 156, 18, 0.); p.say("water", 480, 176, 18, 0.)


def heat(p, t):
    night = int(t / 3.5) % 2
    p.box(-3, TOP - 4, W + 3, FLOOR + 6, .92, None)
    p.box(20, 44, 172, 172, .1 if night else 1., 0., 5); p.line([(96, 44), (96, 172)], 0., 5); p.line([(20, 108), (172, 108)], 0., 5)
    p.disc(134, 74, 16, 1., 0., 2)
    if night:
        p.disc(142, 69, 14, .1, None)
    for k in range(16):
        x, y = 26 + (k * k * 23 + t * 14) % 140, 50 + (k * 71 % 116 + t * (28 + k % 4 * 5)) % 116
        p.disc(x, y, 2, 1. if night else .3, None)
    for k in range(6):                                      # the radiator, and what it says
        p.box(26 + k * 24, 184, 44 + k * 24, 228, .7, 0., 3, r=7)
    if t % 2.4 < .6:
        p.loud("CLANK", 98, 188, 24, 1., 0., 3)
    big(p, "62\u00b0" if night else "68\u00b0", 344, 50, 72); big(p, "at night" if night else "by day", 344, 134, 36)
    p.say("October 1 to May 31", 344, 192, 24, 0., .5, "New York")


def guards(p, t):
    p.box(-3, TOP - 4, W + 3, FLOOR + 6, .9, None)
    p.box(40, 40, 250, 226, 1., 0., 6); p.box(50, 50, 240, 116, .95, 0., 3); p.box(50, 116, 240, 216, .75, 0., 3)
    for k in range(3):
        p.box(56 + k * 64, 160 - k % 2 * 24, 104 + k * 64, 214, .5, 0., 2)
    for k in range(5):
        y = 122 + k * 22
        p.box(46, y, 244, y + 6, 1., 0., 2)
    d = t % 2.2 / 2.2
    x = 356 - 56 * math.sin(math.pi * d)
    p.disc(x, 160 - 50 * abs(math.sin(d * math.pi * 2)), 20, .7, 0., 3)
    p.arc(x, 160 - 50 * abs(math.sin(d * math.pi * 2)), 13, 200, 320, 0., 2)
    dim(p, 262, 128, 262, 144, None); big(p, '4 1/2"', 410, 54, 48); p.say("at most", 410, 112, 24, 0., .5, "New York")
    p.say("for ages 10", 410, 168, 24, 0., .5, "New York"); p.say("and under", 410, 196, 24, 0., .5, "New York")


def bedroom(p, t):
    """From above."""
    p.box(-3, TOP - 4, W + 3, FLOOR + 6, .95, None)
    p.box(26, 62, 206, 224, 1., 0., 8); p.box(82, 56, 150, 68, 1., 0., 3); p.line([(82, 62), (150, 62)], 0., 2)
    p.box(44, 88, 116, 204, .9, 0., 3, r=6); p.box(52, 94, 108, 120, 1., 0., 2, r=5); p.box(44, 134, 116, 204, .6, 0., 3)
    p.disc(80, 112, 10, .8, 0., 2)
    for k in range(3):
        q = (t * .5 + k / 3) % 1
        p.say("Z", 118 + 26 * q, 104 - 34 * q, 14 if q < .5 else 18, 0.)
    dim(p, 26, 46, 206, 46, None); p.loud("8 feet", 116, TOP + 1, 24, 0., 1., 3)
    dim(p, 180, 72, 180, 218, "10")
    p.box(300, 96, 384, 214, 1., 0., 8)                     # and what's for rent
    p.box(314, 110, 370, 204, .6, 0., 3); p.disc(342, 128, 9, .8, 0., 2)
    p.say("$3,900", 342, 60, 24, 0., .5, "New York")
    verdict(p, 230, 76, True, t - 1.2); verdict(p, 420, 116, False, t - 2.2)
    p.say("80", 452, 150, 36, 0., .5, "New York"); p.say("square", 452, 186, 18, 0.); p.say("feet", 452, 204, 18, 0.)


def cellar(p, t):
    p.box(-3, TOP - 4, W + 3, FLOOR + 6, .97, None)
    p.box(-3, 132, W + 3, FLOOR + 6, .5, 0., 3)             # the ground, up to the curb
    for x, y, name in ((130, 84, "Basement"), (382, 124, "Cellar")):
        high = 96
        p.box(x - 92, TOP - 6, x + 92, y + high, .9, 0., 4)
        p.box(x - 88, y, x + 88, y + high - 4, 1., 0., 3)
        p.box(x + 34, y + 12 if y < 100 else 136, x + 76, y + 40 if y < 100 else 150, .3, 0., 2) if y < 100 else None
        p.say(name, x, y - 46 if y > 100 else y - 40, 24, 0., .5, "New York")
    front(p, 100, 176, 78, WHO[2], None, None, "glad", math.sin(t))
    p.box(322, 156, 372, 216, .5, 0., 3, r=8); p.disc(347, 192, 11, 1., 0., 2); flame(p, 347, 200, 14 + 3 * math.sin(t * 9), t)                             # the boiler
    x = 440 - 50 * abs(math.sin(t * .7))
    p.oval(x - 13, 203, x + 11, 216, .2); p.disc(x + (12 if math.cos(t * .7) * math.sin(t * .7) < 0 else -14), 206, 5, .2)
    for k in range(0, W, 16):
        if (k // 16 + int(t * 4)) % 2:
            p.line([(k, 132), (k + 10, 132)], 0., 5)
    p.loud("Curb", 256, 118, 24, 0., 1., 4)


def shaft(p, t):
    wall(p, 10, TOP - 6, 150, FLOOR + 6, .75); wall(p, 196, TOP - 6, 336, FLOOR + 6, .65)
    p.box(150, TOP - 6, 196, FLOOR + 6, .2, None)
    for k in range(3):
        y = 48 + k * 64
        for x0, x1 in ((96, 146), (200, 250)):
            p.box(x0, y, x1, y + 38, 1., 0., 3); p.line([(x0, y + 19), (x1, y + 19)], 0., 3)
    p.line([(126, 60), (224, 60)], 0., 2)                     # somebody's laundry
    for k in range(4):
        x = 150 + k * 12
        p.poly([(x, 60), (x + 9, 60), (x + 9 + 2 * math.sin(t * 3 + k), 82), (x + 2 * math.sin(t * 3 + k), 82)], 1., 0., 1)
    from minigames.kit import head
    head(p, 121, 194, 15, WHO[3], "shout" if int(t * 3) % 4 else "ok", 1); head(p, 226, 194, 15, WHO[5], "mad" if t % 3 > 1 else "ok", -1)
    big(p, "1879", 424, 54, 48); p.say("Windows in", 424, 116, 24, 0., .5, "New York"); p.say("every room", 424, 144, 24, 0., .5, "New York"); p.say("This is it", 424, 184, 24, 0., .5, "New York")


# -- doors, sidewalks, and old age ---------------------------------------------------------------------


def doors(p, t):
    p.box(-3, TOP - 4, W + 3, FLOOR + 6, .92, None); p.box(-3, 226, W + 3, FLOOR + 6, .5, 0., 2)
    q = t % 5
    shut = ease((q - 1.2) / 1.4)
    p.box(60, 48, 196, 228, .15, 0., 5)
    for k in range(9):
        a = t * .8 + k * 1.7
        p.disc(128 + 48 * math.sin(a), 80 + k * 15, 19, .55, .3, 1)
    flame(p, 128, 224, 74 + 8 * math.sin(t * 9), t)
    if shut < .8:
        for k in range(5):
            d = (t * .7 + k / 5) % 1
            p.disc(210 + 80 * d, 70 - 20 * d + k * 6, 10 + 14 * d, .6, .3, 1)
    x = 60 + 136 * (1 - shut)
    p.poly([(196, 48), (196, 228), (196 + 60 * (1 - shut) - 136 * shut, 228 + 10 * (1 - shut) * shut), (196 + 60 * (1 - shut) - 136 * shut, 48 - 10 * (1 - shut) * shut)], .8, 0., 4)
    if shut > .95:
        p.say("4B", 128, 76, 36, 0., .5, "New York"); p.disc(78, 146, 7, 0.); p.disc(128, 130, 4, 0.)
        if q < 3.4:
            p.loud("CLICK", 128, 168, 36, 1., 0., 4)
    front(p, 330, 228, 128, WHO[1], None, None, "wow" if shut < .9 else "glad", -.8)
    verdict(p, 436, 110, True, q - 2.8, 30)


def sidewalk(p, t):
    p.box(-3, TOP - 4, W + 3, FLOOR + 6, .97, None)
    p.box(-3, 206, W + 3, FLOOR + 6, .5, None)
    p.box(-3, 188, 262, 208, .85, 0., 3); p.poly([(262, 176), (470, 188), (470, 208), (262, 196)], .85, 0., 3); p.box(470, 188, W + 3, 208, .85, 0., 3)
    p.limb([(440, 188), (400, 210), (320, 206), (270, 214)], .35, 10); p.box(434, 60, 458, 190, .35, 0., 3)
    for k in range(8):
        p.disc(446 + 40 * math.cos(k * .8), 60 + 20 * math.sin(k * .8), 24, .4 + .1 * (k % 2), None)
    q = t % 4
    x = q * 110 - 20
    if x < 236:
        side(p, x, 188, 112, WHO[6], 1, t)
    else:
        k = min((q * 110 - 256) / 60, 1)
        side(p, 236 + 30 * k, 188, 112, WHO[6], 1, 0, 7, [(30, 90), (26, 80)], "wow", 3.4 * ease(k), (.8, -.7))
        p.loud("Oh, no", 130, 50, 36, 0., 1., 4)
    big(p, '1/2"', 366, 116, 48)


def landmark(p, t):
    p.box(-3, TOP - 4, W + 3, FLOOR + 6, .97, None); street(p, 222)
    p.box(40, 92, 300, 222, .95, 0., 3); p.box(30, 80, 310, 94, 1., 0., 3); p.poly([(94, 80), (170, 46), (246, 80)], 1., 0., 3); p.disc(170, 68, 9, .9, 0., 2)
    for k in range(8):                                      # Penn Station
        x = 52 + k * 32
        p.box(x, 96, x + 14, 220, .85, 0., 2); p.line([(x + 5, 100), (x + 5, 216)], .5, 1); p.box(x - 3, 94, x + 17, 100, 1., 0., 1); p.box(x - 3, 216, x + 17, 222, 1., 0., 1)
    q = t % 6
    a = -.9 + 1.2 * math.sin(max(q - 1, 0) * 1.9) if q > 1 else -.9
    bx, by = 430 + 150 * math.sin(a), 24 + 118 * math.cos(a)
    p.line([(430, 24), (bx, by)], 0., 3); p.disc(bx, by, 25, .2, 0., 3)
    if q > 2.4:
        for k in range(5):
            d = (q - 2.4)
            p.box(286 - k * 9 - 10 * d, 100 + k * 18 + 40 * d * d, 300 - k * 9 - 10 * d, 112 + k * 18 + 40 * d * d, .8, 0., 2) if 100 + k * 18 + 40 * d * d < 212 else None
    p.box(352, 128, 502, 220, 1., 0., 4); p.say("30 years", 427, 132, 24, 0., .5, "New York"); p.say("or older", 427, 160, 24, 0., .5, "New York"); p.say("Since 1965", 427, 192, 18, 0., .5, "New York")


LESSONS = (
    (N, "Local Law 11", "", "Seven stories or more? Every five years, someone goes over the front, up close.", "It began after a loose piece of a building killed a student on Broadway, in 1979.", facade),
    (N, "Three Grades", "", "The front gets a grade: Safe, Unsafe, or SWARMP. That\u2019s a real word. It\u2019s in the law.", "Safe With a Repair and Maintenance Program. Fix it by next time, or it\u2019s Unsafe.", grades),
    (N, "Sidewalk Sheds", "", "Work on the front, 40 feet up or more? First, build a roof over the sidewalk.", "It holds 300 pounds on every square foot, and its lights stay on all day and night.", sheds),
    (N, "Still Up", "", "A shed\u2019s up for a year and a half, on average. One on East 9th Street was up for 15.", "The shed costs less than fixing the wall. So the shed stays, and the pigeons move in.", forever),
    (N, "Fire Escapes", "", "They came with the tenements, from 1867 on. You\u2019ll only see them on old buildings.", "Since 1968, new ones have to have stairs inside. Iron gets tired of the rain.", escapes),
    (N, "Not a Balcony", "", "Nothing goes on a fire escape. No plants, no bicycle, no air conditioner.", "And the gate on its window opens without a key. Look for the Fire Department\u2019s number.", clutter),
    (N, "The Last Ladder", "", "It hangs out of a burglar\u2019s reach, and drops when you unhook it. It\u2019s 15 inches wide.", "It hasn\u2019t moved since 1931. When it does, don\u2019t be under it.", ladder),
    (N, "Times Square", "", "On Broadway there, a new building MUST have big signs, and they must be lit.", "Since 1987. They stay on until at least 1 in the morning. The neighbors knew.", mustlight),
    (N, "How Bright?", "", "There\u2019s a unit for that. It\u2019s the LUTS: Light Unit Times Square. I\u2019m not kidding.", "You measure it with a meter on a 35-millimeter camera, at F-11. The law says so.", luts),
    (N, "Wedding Cakes", "", "In 1916 the city said: as you go up, step back. The street needs some sky.", "The Equitable Building had put seven acres of downtown in the shade, all by itself.", setback),
    (N, "Towers", "", "But on a quarter of the lot, you could go as high as you liked. So they did.", "That\u2019s why the Empire State Building has shoulders.", tower),
    (N, "Plazas", "", "The deal of 1961: leave a foot of plaza, and build up to ten more feet upstairs.", "They got hundreds of plazas. Nobody asked for a bench until 1975.", plaza),
    (N, "Barrels on Roofs", "", "City water climbs about six floors by itself. Then it\u2019s pumped to a tank on the roof.", "Wood keeps it from freezing. You drink from the top, and the bottom\u2019s for fires.", tank),
    (N, "Heat", "", "When it\u2019s under 55 outside, it\u2019s 68 inside. At night it\u2019s 62, whatever it is outside.", "Nothing says how hot is too hot. That\u2019s why there are windows open in January.", heat),
    (N, "Window Guards", "", "If a child of 10 or under lives there, the windows get guards. No gap over 4 1/2 inches.", "But not on the fire escape\u2019s window. That one\u2019s for leaving.", guards),
    (N, "Is It a Bedroom?", "", "80 square feet, at least 8 feet each way, and a window. The rest are closets.", "The ad says \u201cflex two bedroom.\u201d I\u2019ve inspected it. It\u2019s a shower curtain.", bedroom),
    (N, "Basement or Cellar?", "", "If at least half of it\u2019s above the curb, it\u2019s a basement. If not, it\u2019s a cellar.", "People live in some basements. The cellar\u2019s for the boiler, and for him.", cellar),
    (N, "The Air Shaft", "", "In 1879 every bedroom had to have a window. Nobody said what it had to look at.", "So they left a shaft, 3 feet wide. In 1901 they had to make it a real courtyard.", shaft),
    (N, "Red, Green, Yellow", "", "Firefighters pump water in here. Red is for standpipes, and green\u2019s for sprinklers.", "Yellow does both. It\u2019s so they can tell in the dark, in a hurry, in the smoke.", siamese),
    (N, "Doors That Shut", "", "An apartment\u2019s door has to close and latch all by itself. It keeps a fire at home.", "So don\u2019t prop it open. Smoke goes up the stairs faster than you go down.", doors),
    (N, "Your Sidewalk", "", "One slab half an inch above the next is a defect. The owner of the building fixes it.", "It\u2019s the city\u2019s sidewalk, and the city\u2019s tree. It\u2019s your problem.", sidewalk),
    (N, "Landmarks", "", "At 30, a building can be a landmark. Then you ask before you change the door.", "The law came in 1965. Penn Station was already gone. It was 53.", landmark),
)

# (question, answers, which is right, why)
QUIZ = (
    ("How often does a tall building\u2019s front get inspected?", ("Every year", "Every 5 years", "When it falls"), 1, "Every five. It used to be when it fell."),
    ("What\u2019s SWARMP?", ("A swamp", "A band", "A grade"), 2, "A grade: Safe With a Repair and Maintenance Program."),
    ("A new building in Times Square has no signs.", ("Violation", "Tasteful", "Landmark"), 0, "Violation. They\u2019re the law there, and so is lighting them."),
    ("What does a LUTS measure?", ("Luck", "Rent", "Light"), 2, "Light. It\u2019s a Light Unit Times Square."),
    ("What can you keep on a fire escape?", ("Tomatoes", "Nothing", "A grill"), 1, "Nothing. Not even one tomato."),
    ("How warm, at night, in the winter?", ("62\u00b0", "50\u00b0", "80\u00b0"), 0, "62, at least. 80 is only what you\u2019ll get."),
    ("Most of it\u2019s below the curb. It\u2019s a", ("Basement", "Cellar", "Garden flat"), 1, "A cellar. The ad will say garden."),
    ("Why do old towers have steps?", ("For pigeons", "It\u2019s the law", "Style"), 1, "The law of 1916, so that light gets to the street. The pigeons said thank you."),
)
