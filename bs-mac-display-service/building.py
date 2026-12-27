"""What a building code says, in pictures that move: pipes, wires and stairs. For scenes/codes.py.

The numbers are from the codes that most of the country starts from: the plumbing, residential and building ones, and the National Electrical Code. A town can want more, and New York does: that's in citycodes.py. There are more of the national ones in morecodes.py.
A lesson is (chapter, title, what it says in a few words, what she says, what she adds, what draws it). It's drawn between TOP and FLOOR, and t is seconds."""
import math
import random

from minigames.kit import ease, folk, front, side
from screen import W

TOP, FLOOR = 32, 236


def arc(cx, cy, r, a, b, n=14):
    return [(cx + r * math.cos(math.radians(a + (b - a) * k / n)), cy + r * math.sin(math.radians(a + (b - a) * k / n))) for k in range(n + 1)]


def pipe(p, pts, w=22, g=.85, wet=None, dark=.35):
    """A pipe, cut open. wet: how much of it, from 0 to 1, has water in it: (from, to)."""
    p.limb(pts, g, w, by=3)
    if wet:
        n = len(pts)
        some = pts[int(wet[0] * n):max(int(wet[1] * n), int(wet[0] * n) + 1)]
        if len(some) > 1:
            p.line(some, dark, w - 5)
            for x, y in some:
                p.disc(x, y, (w - 6) / 2, dark, None)


def along(*parts):
    """One path, with a point every few dots."""
    out = []
    flat = [q for part in parts for q in part]
    for (x0, y0), (x1, y1) in zip(flat, flat[1:]):
        n = max(int(math.hypot(x1 - x0, y1 - y0) / 4), 1)
        out += [(x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n) for k in range(n)]
    return out + [flat[-1]]


def dim(p, x0, y0, x1, y1, text, size=24, off=0, at=.5):
    """How far it is from here to there, with arrows, as on a blueprint."""
    p.line([(x0, y0), (x1, y1)], 0., 2)
    a = math.atan2(y1 - y0, x1 - x0)
    for x, y, s in ((x0, y0, 1), (x1, y1, -1)):
        p.poly([(x, y), (x + s * 11 * math.cos(a - .45), y + s * 11 * math.sin(a - .45)), (x + s * 11 * math.cos(a + .45), y + s * 11 * math.sin(a + .45))], 0., None)
    if text:
        x, y = x0 + (x1 - x0) * at + (off if abs(x1 - x0) < abs(y1 - y0) else 0), y0 + (y1 - y0) * at + (off if abs(x1 - x0) >= abs(y1 - y0) else 0)
        p.loud(text, x, y - size * .62, size, 0., 1., 4)


def verdict(p, x, y, good, t=9., r=21):
    """A check, or an X, that lands with a thump."""
    if t < 0:
        return
    r *= 1 + 1.2 * max(1 - t / .15, 0)
    p.disc(x, y, r, 1. if good else 0., 0., 4)
    if good:
        p.line([(x - r * .5, y), (x - r * .12, y + r * .42), (x + r * .52, y - r * .45)], 0., 6)
    else:
        for s in (-1, 1):
            p.line([(x - r * .45, y - s * r * .45), (x + r * .45, y + s * r * .45)], 1., 6)


def big(p, text, x, y, size=36, align=.5):
    p.loud(text, x, y, size, 0., 1., 4, align=align)


def studs(p, xs, y0=TOP + 4, y1=FLOOR, wide=16):
    for x in xs:
        p.box(x - wide / 2, y0, x + wide / 2, y1, .8)
        for k in (-3, 2):
            p.line([(x + k, y0 + 6), (x + k + 1, y1 - 6)], .55, 1)


def plug(p, x, y, s=1.):
    """An outlet."""
    p.box(x - 13 * s, y - 20 * s, x + 13 * s, y + 20 * s, 1., 0., 2, r=3)
    for b in (-9, 9):
        p.disc(x, y + b * s, 7 * s, 1., 0., 1)
        for a in (-2.6, 2.6):
            p.line([(x + a * s, y + b * s - 3 * s), (x + a * s, y + b * s + 1 * s)], 0., 2)


def spark(p, x, y, r, t, g=1.):
    p.poly([(x + (r if k % 2 else r * .42) * math.cos(k * math.pi / 7 + t * 9), y + (r if k % 2 else r * .42) * math.sin(k * math.pi / 7 + t * 9)) for k in range(14)], g, 0., 3)


def flame(p, x, y, h, t):
    j = math.sin(t * 13 + x) * h * .1
    p.poly([(x - h * .3, y), (x - h * .36, y - h * .35), (x - h * .12, y - h * .55), (x + j, y - h), (x + h * .16, y - h * .5), (x + h * .36, y - h * .4), (x + h * .28, y)], 1., 0., 3); p.poly([(x - h * .12, y), (x - h * .12, y - h * .2), (x + j * .5, y - h * .45), (x + h * .14, y - h * .18), (x + h * .12, y)], .4, None)


def smell(p, x, y, t, n=4, high=60):
    for k in range(n):
        q = (t * .5 + k / n) % 1
        p.line([(x + 8 * math.sin(a / 5 + k) + (k - n / 2) * 9, y - high * q - a) for a in range(0, 19, 3)], .2, 3)


def _basin(p, x, y, run):
    p.poly([(x - 46, y - 26), (x + 46, y - 26), (x + 30, y), (x - 30, y)], 1., 0., 3); p.limb([(x + 34, y - 28), (x + 34, y - 50), (x + 4, y - 50), (x + 4, y - 42)], .85, 6)
    if run:
        p.box(x + 1, y - 38, x + 8, y - 3, .4, None); p.poly([(x - 36, y - 8), (x + 36, y - 8), (x + 30, y - 2), (x - 30, y - 2)], .4, None)


def traps(p, t):
    q = t % 7
    run = q < 2.2
    # the P
    a = along([(112, 90), (112, 150)], arc(134, 150, 22, 180, 0), [(156, 128)], arc(170, 128, 14, 180, 270), [(214, 114)])
    pipe(p, along([(222, TOP + 6), (222, FLOOR - 2)]), 24, .85)
    if run:
        p.line([(222, 122), (222, FLOOR - 4)], .35, 12)
    pipe(p, a, 20, .9, (0, 1) if run else (.2, .6)); _basin(p, 112, 90, run)
    # the S
    s = along([(352, 90), (352, 150)], arc(374, 150, 22, 180, 0), [(396, 128)], arc(410, 128, 14, 180, 360), [(424, FLOOR - 4)])
    left = 1 - ease((q - 2.4) / 1.4)
    pipe(p, s, 20, .9, (0, 1) if run else (.14 + .16 * (1 - left), .28 + .18 * left) if left > .15 else (.25, .31)); _basin(p, 352, 90, run)
    if left < .2:
        smell(p, 352, 62, t)
    big(p, "P", 40, 168, 48); big(p, "S", 304, 168, 48)
    verdict(p, 56, 86, True, q - 3.4); verdict(p, 474, 96, False, q - 3.8)


def vent(p, t):
    p.poly([(60, 96), (190, TOP + 6), (320, 96)], .8, 0., 3); p.box(80, 96, 300, FLOOR, 1., 0., 3); p.line([(80, 166), (300, 166)], 0., 4)
    pipe(p, along([(214, TOP + 2), (214, FLOOR - 4)]), 18, .9)
    pipe(p, along([(130, 128), (130, 146), (206, 150)]), 12, .9, (0, 1)); _basin(p, 130, 126, True)
    pipe(p, along([(130, 200), (130, 216), (206, 220)]), 12, .9)
    q = t * 60 % 150
    p.box(208, 152 + q * .5, 220, min(172 + q * .5, FLOOR - 4), .35, None)
    for k in range(4):                                      # the air comes down behind it
        y = TOP + 4 + (t * 50 + k * 28) % 112
        p.poly([(207, y), (221, y), (214, y + 9)], 0., None)
    big(p, "AIR IN", 412, 76, 24); big(p, "WATER OUT", 412, 112, 24); p.line([(330, 88), (240, 56)], 0., 3)


def slope(p, t):
    p.line([(40, 70), (472, 70)], .4, 2)
    pipe(p, along([(48, 92), (464, 140)]), 34, .9)
    x = 60 + (t * 90) % 390
    y = 92 + (x - 48) * 48 / 416
    p.poly([(x - 60, y - 1), (x, y + 5), (x + 26, y + 8), (x + 26, y + 16), (x - 60, y + 6)], .4, None); p.disc(x, y + 2, 9, .3)
    dim(p, 456, 72, 456, 120, None); big(p, "1 inch down", 388, 40, 24); dim(p, 60, 208, 452, 208, "4 feet"); big(p, '1/4" a foot', 166, 146, 36)


def seal(p, t):
    a = along([(170, TOP + 4), (170, 150)], arc(216, 150, 46, 180, 0), [(262, 116)], arc(292, 116, 30, 180, 270), [(400, 86)])
    b = 3 * math.sin(t * 2)
    pipe(p, a, 44, .92); n = len(a)
    for x, y in a[int(n * .17):int(n * .61)]:
        if y > 112 + (b if x < 216 else -b):
            p.disc(x, y, 20, .35, None)
    dim(p, 118, 112, 118, 174, '2 to 4"', 24, -56); p.line([(118, 112), (150, 112)], 0., 1); p.line([(118, 174), (216, 174)], 0., 1)
    for k in range(3):                                      # and what it's keeping out
        x, y = 330 + k * 46 - 10 * (t * 2 + k) % 9, 84 + 4 * math.sin(t * 4 + k)
        p.disc(x, y, 14, .6); p.line([(x - 7, y - 4), (x - 2, y - 1)], 0., 2); p.line([(x + 7, y - 4), (x + 2, y - 1)], 0., 2); p.arc(x, y + 9, 5, 200, 340, 0., 2)
    big(p, "SEWER GAS", 380, 124, 24)


def airgap(p, t):
    p.poly([(70, 142), (330, 142), (286, FLOOR - 4), (114, FLOOR - 4)], 1., 0., 4); p.box(56, 134, 344, 146, 1., 0., 3)
    lvl = 206 - 56 * min((t % 8) / 5, 1)
    p.poly([(330 - (lvl - 142) * .46, lvl), (70 + (lvl - 142) * .46, lvl), (114, FLOOR - 7), (286, FLOOR - 7)], .4, None)
    p.limb([(330, 134), (330, 56), (196, 56), (196, 92)], .9, 22, by=3); p.box(190, 104, 203, lvl, .4, None)
    dim(p, 160, 104, 160, 134, None); p.line([(140, 104), (190, 104)], 0., 2)
    big(p, '1" or more', 428, 86, 24); big(p, "or 2 pipes wide", 430, 118, 18)
    if lvl < 154:
        p.poly([(56, 150), (46, 190), (54, FLOOR)], .4, None); big(p, "still clean", 256, 60, 18) if t % 1 < .6 else None


def cleanout(p, t):
    pipe(p, along([(40, 190), (472, 206)]), 34, .9); pipe(p, along([(150, 188), (110, 140)]), 26, .9); p.box(86, 118, 124, 142, .4, 0., 3); p.box(96, 108, 114, 120, .7)
    x = min(150 + (t % 6) * 70, 380)
    pts = [(104, 60), (108, 130), (150, 186)] + [(q, 192 + (q - 150) * .04 + 5 * math.sin(q / 6 + t * 12)) for q in range(156, int(x), 6)]
    p.line(pts, 0., 4)
    if t % 6 < 3.4:
        p.disc(394, 200, 15, .2); p.disc(406, 196, 10, .3)
    else:
        spark(p, 396, 198, 26 * max(1 - (t % 6 - 3.4) / .4, 0) + 1, t)
    big(p, "Every 100 feet", 330, 62, 36); big(p, "and where it turns down", 330, 106, 24)


def tees(p, t):
    q = t % 5
    pipe(p, along([(120, TOP + 6), (120, FLOOR - 4)]), 28, .9); pipe(p, along([(34, 116), (76, 118)], arc(82, 142, 24, 270, 340)), 24, .9); p.disc(120, 60 + q * 40 % 170, 7, .3)
    pipe(p, along([(270, 180), (490, 188)]), 28, .9); pipe(p, along([(376, TOP + 40), (376, 170)]), 24, .9)
    y = 80 + q * 60
    p.disc(376 + 10 * math.sin(max(y - 170, 0) / 6), min(y, 180 + 4 * math.sin(t * 9)), 7, .3)
    for k in range(3 if y > 180 else 0):
        p.disc(376 + (k - 1) * 16, 176 - 4 * k, 7, .3)
    big(p, "STANDING UP", 190, 196, 18, .3); big(p, "ON ITS BACK", 390, 206, 18); verdict(p, 190, 84, True, q - 1); verdict(p, 452, 100, False, q - 2.6)


def inwall(p, t):
    p.box(0, TOP, W, FLOOR, .93, None); studs(p, (14, 134, 256, 378, 498))
    q = t % 8
    pipe(p, along([(74, 44), (74, 180)]), 14, .7); p.box(62, 94, 86, 124, .5, 0., 3); big(p, "Solder", 74, 190, 18); verdict(p, 104, 76, True, q - .8)
    pipe(p, along([(195, 44), (195, 180)]), 14, 1.); p.box(184, 98, 206, 118, .4, 0., 3); p.line([(190, 98), (190, 118)], 1., 2); big(p, "Crimp", 195, 190, 18); verdict(p, 224, 76, True, q - 1.8)
    pipe(p, along([(317, 44), (317, 180)]), 14, 1.); p.poly([(300, 98), (334, 98), (338, 110), (334, 122), (300, 122), (296, 110)], .6, 0., 3)
    for k in range(3):
        p.line([(306 + k * 11, 100), (306 + k * 11, 120)], 0., 2)
    y = 124 + (t * 60) % 54
    p.oval(326, y, 333, y + 10, .4); big(p, "Slip nut", 317, 190, 18); verdict(p, 350, 76, False, q - 2.8)
    pts = [(438 + 12 * math.sin(a / 18), 44 + a) for a in range(0, 140, 4)]
    p.limb(pts, .8, 14)
    for (a, b), (c, d) in zip(pts, pts[2:]):
        p.line([(a - 6, b), (c + 6, d)], .2, 1)
    big(p, "Hose", 438, 190, 18); verdict(p, 474, 76, False, q - 3.8)


def toilet(p, t):
    p.box(60, 42, 330, FLOOR, 1., 0., 5); x = 195
    p.box(x - 40, 47, x + 40, 78, 1., 0., 3); p.oval(x - 33, 80, x + 33, 164, 1., 0., 3); p.oval(x - 22, 94, x + 22, 154, .6, 0., 2)
    dim(p, 64, 118, x - 1, 118, '15"', 24, 0, .28); dim(p, x + 1, 118, 326, 118, '15"', 24, 0, .72); dim(p, x, 166, x, FLOOR - 4, '21"', 24, 40)
    big(p, "Room for", 420, 70, 24); big(p, "your elbows", 420, 100, 24)
    k = t % 4
    front(p, 420, 230, 88, folk(random.Random(4), hair="cap", skirt=False, top="I"), None, ((-28 - 6 * math.sin(t * 4), 60), (28 + 6 * math.sin(t * 4), 60)), "glad" if k > 2 else "ok")


def tandp(p, t):
    q = t % 6
    p.box(84, 50, 204, FLOOR - 10, .95, 0., 4, r=18); p.box(104, 190, 184, 214, .5); p.say("HOT", 144, 92, 36, 0.); p.box(204, 74, 222, 92, .6, 0., 3); p.line([(222, 78), (234, 70 - 12 * (q > 2.5))], 0., 4)
    pipe(p, along([(226, 84), (250, 84), (250, 196)]), 14, .8)
    if q > 2.5:
        for k in range(7):
            a = (t * 2 + k / 7) % 1
            p.disc(250 + (k - 3) * 15 * a, 208 + 14 * a - 26 * a * a, 5 + 12 * a, 1., .4, 2)
    dim(p, 290, 203, 290, FLOOR - 1, None); big(p, '6" at most', 390, 200, 24); big(p, "No valve.", 390, 66, 24); big(p, "No cap.", 390, 98, 24); big(p, "Ever.", 390, 130, 24)


def nailplate(p, t):
    q = t % 5
    p.box(150, TOP + 6, 330, FLOOR - 4, .8, 0., 3)
    for k in range(5):
        p.line([(160 + k * 36, TOP + 12), (166 + k * 36, FLOOR - 10)], .55, 1)
    p.disc(200, 134, 30, .95, 0., 4); p.disc(200, 134, 20, .4)
    p.box(122, TOP + 6, 150, FLOOR - 4, 1., 0., 3); p.box(146, 90, 154, 178, .1)
    x = 30 + min(q / 1.4, 1) * 60
    p.poly([(x, 122), (x + 10, 130), (x + 56, 134), (x + 10, 138), (x, 146)], .4, 0., 3)
    for k in range(4):
        p.line([(x + 16 + k * 9, 129), (x + 20 + k * 9, 139)], 0., 2)
    if 1.4 < q < 2.2:
        spark(p, 146, 134, 26, t); big(p, "TINK", 70, 60, 36)
    dim(p, 152, 200, 172, 200, None); big(p, "Closer than", 420, 76, 24); big(p, '1 1/4"?', 420, 106, 36); big(p, "Steel plate.", 420, 150, 24)


def joist(p, t):
    y0, y1 = 82, 180
    p.box(20, y0, 492, y1, .85, 0., 4)
    for k in range(5):
        p.line([(26, y0 + 12 + k * 18), (486, y0 + 16 + k * 18)], .6, 1)
    p.box(20, y1, 60, FLOOR, .5, 0., 3); p.box(452, y1, 492, FLOOR, .5, 0., 3)
    q = t % 6
    p.disc(150, 131, 16, 1., 0., 3); dim(p, 150, 115, 150, 147, None); big(p, "1/3 deep", 150, 48, 24); verdict(p, 206, 131, True, q - 1, 17)
    p.poly([(290, y0 - 3), (326, y0 - 3), (326, y0 + 28), (290, y0 + 28)], .97, 0., 3); p.box(292, y0 - 6, 324, y0 + 2, .97, None); big(p, "No notch", 316, 48, 24)
    sag = max(q - 2.5, 0)
    if sag:
        p.line([(308, y0 + 28), (300, y0 + 48), (312, y0 + 66), (304, min(y0 + 30 + sag * 60, y1))], 0., 4)
    verdict(p, 370, 131, False, q - 2.5, 17); dim(p, 90, 160, 90, 178, None); big(p, '2" from the edge', 170, 190, 24)


WIRES = ((14, 15), (12, 20), (10, 30), (8, 40), (6, 55))


def gauge(p, t):
    for k, (awg, amps) in enumerate(WIRES):
        x, r = 58 + k * 99, 9 + k * 4.4
        on = int(t / 1.2) % 5 == k
        p.disc(x, 108, r + 9, .2 if on else .7, 0., 3); p.disc(x, 108, r, 1.)
        for n in range(6 if r > 14 else 0):
            p.disc(x + r * .55 * math.cos(n * 1.05), 108 + r * .55 * math.sin(n * 1.05), r * .26, .9, 0., 1)
        big(p, f"No. {awg}", x, 42, 24); big(p, str(amps), x, 146, 48 if on else 36)
        if on:
            spark(p, x + r + 14, 82, 13, t)
    big(p, "AMPS", 256, 202, 24)


def spacing(p, t):
    p.box(0, TOP, W, 200, .9, None); p.box(0, 192, W, 204, 1.); p.box(0, 204, W, FLOOR, .6, None)
    for x in (76, 436):
        plug(p, x, 160)
    dim(p, 78, 84, 434, 84, "12 feet", 36); x = 256 + 176 * math.sin(t * .7)
    near = 76 if x < 256 else 436
    p.line([(near, 156), (near + (x - near) * .3, 196), (x - (x - near) * .2, 198), (x, 188)], 0., 3); p.box(x - 15, 184, x + 15, 192, .3); p.line([(x, 184), (x, 136)], 0., 4); p.poly([(x - 14, 116), (x + 14, 116), (x + 24, 140), (x - 24, 140)], 1., 0., 3)
    big(p, "Nowhere\u2019s more than 6 feet from one", 256, 206, 18)


def counter(p, t):
    p.box(0, TOP, W, 170, .92, None)
    for x in range(0, W, 26):
        for y in range(TOP, 168, 26):
            p.box(x, y, x + 26, y + 26, 1., .6, 1)
    p.box(0, 168, W, 182, .3); p.box(0, 182, W, FLOOR, .85); [p.box(8 + k * 126, 190, 126 + k * 126, 232, .95) for k in range(4)]
    for x in (100, 410):
        plug(p, x, 134)
    x = 255 + 130 * math.sin(t * .8)
    p.box(x - 26, 136, x + 26, 168, .8, 0., 3, r=8); p.box(x - 16, 128 - 4 * (t % 3 > 2), x + 16, 140, .6); p.line([(x + (26 if x > 255 else -26), 160), (410 if x > 255 else 100, 140)], 0., 3)
    dim(p, 102, 66, 408, 66, "4 feet", 36); big(p, "2 feet is as far as a toaster goes", 256, 92, 18)


def gfci(p, t):
    q = t % 6
    p.oval(40, 150, 260, FLOOR + 30, 1., 0., 4); p.box(30, 146, 270, 160, 1., 0., 3); p.box(50, 160, 250, 178, .5, None); p.cairo("~", 110, 146, 2)
    y = min(70 + max(q - 1, 0) ** 2 * 80, 160)
    p.box(180, y - 14, 214, y + 10, .3, 0., 3, r=6); p.limb([(196, y + 6), (196, y + 28)], .3, 8); p.line([(200, y + 28), (260, 60), (330, 90)], 0., 3)
    trip = q > 2.1
    p.box(320, 56, 392, 176, 1., 0., 4, r=6)
    for b in (82, 150):
        p.disc(356, b, 17, 1., 0., 2); p.line([(350, b - 6), (350, b + 4)], 0., 3); p.line([(362, b - 6), (362, b + 4)], 0., 3)
    p.box(336, 104, 376, 114, .2); p.box(336, 118, 376 + 5 * trip, 128, 1.)
    if 2. < q < 2.3:
        spark(p, 196, 160, 40, t); big(p, "CLICK", 446, 60, 24)
    big(p, "1/40", 450, 98, 36); big(p, "second", 450, 138, 24)
    if trip:
        big(p, "OFF", 356, 184, 36)


def arcs(p, t):
    q = t % 5
    p.limb([(20, 130), (300, 130)], 1., 34, by=3); p.line([(20, 120), (300, 120)], 0., 5); p.line([(20, 130), (300, 130)], .6, 4); p.line([(20, 140), (300, 140)], .8, 5)
    p.poly([(150, 60), (170, 60), (170, 68), (163, 70), (160, 146), (157, 70), (150, 68)], .5, 0., 3)
    if q < 2.6:
        spark(p, 162, 128, 20 + 12 * abs(math.sin(t * 17)), t); smell(p, 164, 100, t, 3, 40)
    p.box(350, 56, 470, 200, .3, 0., 4, r=6); on = q < 2.6
    p.box(384, 78, 436, 178, .9); p.box(394, 90 if on else 130, 426, 126 if on else 166, .1); p.say("ON" if on else "OFF", 410, 136 if on else 88, 24, 0.)
    big(p, "That\u2019s a picture nail", 160, 184, 24)


def fill(p, t):
    for x, n, pct in ((92, 1, 53), (256, 2, 31), (420, 3, 40)):
        p.disc(x, 118, 62, 1., 0., 8); p.disc(x, 118, 57, .95, None)
        k = ease((t % 6) / 1.2)
        spots = {1: [(0, 14, 41)], 2: [(-23, 24, 22), (23, 24, 22)], 3: [(-28, 22, 20), (14, 31, 20), (0, -8, 20)]}[n]
        for a, b, r in spots:
            p.disc(x + a, 118 + b - 120 * (1 - k), r, .35, 0., 3) if k > .3 else None
        big(p, f"{pct}%", x, 188, 36)
    for x, w in ((92, "1 wire"), (256, "2 wires"), (420, "3 or more")):
        p.loud(w, x, 36, 18, 0., 1., 3)


def bends(p, t):
    parts = [[(40, 200), (40, 90)], arc(64, 90, 24, 180, 270), [(140, 66)], arc(140, 90, 24, 270, 360), [(164, 160)], arc(188, 160, 24, 180, 90), [(280, 184)], arc(280, 160, 24, 90, 0), [(304, 60)]]
    path = along(*parts)
    pipe(p, path, 16, .85); p.box(22, 196, 58, 230, .5, 0., 3); p.box(286, 36, 322, 66, .5, 0., 3)
    n = min(int((t % 7) / 5 * len(path)), len(path) - 1)
    p.line(path[:n + 1], 0., 5); p.disc(*path[n], 7, 0.)
    done = sum(n >= m for m in (len(along(*parts[:2])), len(along(*parts[:4])), len(along(*parts[:6])), len(along(*parts[:8])) - 2))
    big(p, f"{done * 90}\u00b0", 418, 88, 48); big(p, "and that\u2019s all" if done == 4 else "so far", 418, 150, 24)


def conduits(p, t):
    rows = (("EMT", "thin and light"), ("RIGID", "takes a truck"), ("PVC", "underground"), ("FLEX", "for the last bit"))
    for k, (name, what) in enumerate(rows):
        y = 58 + k * 48
        on = int(t / 1.7) % 4 == k
        if name == "FLEX":
            pts = [(30 + a, y + 7 * math.sin(a / 22 + t * 2)) for a in range(0, 150, 5)]
            p.limb(pts, .8, 16)
            for a, b in pts[::2]:
                p.line([(a, b - 9), (a + 3, b + 9)], 0., 2)
        else:
            w = dict(EMT=14, RIGID=22, PVC=20)[name]
            p.limb([(30, y), (180, y)], dict(EMT=.95, RIGID=.6, PVC=.8)[name], w, by=3); p.line([(34, y - w / 4), (176, y - w / 4)], 1., 3)
            if name == "RIGID":
                [p.line([(156 + q * 6, y - 11), (160 + q * 6, y + 11)], 0., 2) for q in range(4)]
        if on:
            p.box(196, y - 21, 498, y + 21, 0., None, r=6)
        p.say(name, 210, y - 17, 24, 1. if on else 0., 0); p.say(what, 490, y - 13, 18, 1. if on else 0., 1)


def burial(p, t):
    p.box(0, 66, W, FLOOR, .5, None); p.box(0, 60, W, 70, .2)
    for k in range(60):
        p.disc((k * 71) % W, 78 + (k * 37) % 156, 2 + k % 3, .3 if k % 2 else .8, None)
    for x, deep, name, g in ((100, 6, "Rigid", .7), (256, 18, "PVC", .9), (396, 24, "Bare cable", .1)):
        y = 70 + deep * 5.4
        p.disc(x, y + 9, 13, g, 0., 4); p.disc(x, y + 9, 5, 1.); dim(p, x + 30, 70, x + 30, y, None); p.loud(f'{deep}"', x + 38, max(70 + deep * 2.7 - 16, 76), 36, 0., 1., 4, align=0); p.loud(name, x, 34, 18, 0., 1., 3)
    x = 44 + 3 * math.sin(t * 5)                           # somebody's digging
    q = abs(math.sin(t * 2.4))
    p.line([(x, 24 + 18 * q), (x, 78 + 18 * q)], 0., 5); p.poly([(x - 11, 74 + 18 * q), (x + 11, 74 + 18 * q), (x + 9, 94 + 18 * q), (x, 102 + 18 * q), (x - 9, 94 + 18 * q)], .9, 0., 3)


def boxfill(p, t):
    n = min(int(t % 7 / .6) + 1, 9)
    p.box(60, 56, 250, 220, .7, 0., 5, r=8); p.box(74, 70, 236, 206, .3, 0., 2)
    for k in range(n):
        a = .3 + k * .32
        x, y = 155 + 170 * math.cos(math.pi + a), 138 - 100 * math.sin(a)
        wob = 5 * math.sin(k * 2.1)
        p.limb([(x, y), (110 + (k % 3) * 40, 110 + (k * 23) % 60), (128 + (k * 31) % 60, 176 - (k * 17) % 60 + wob)], (0., 1., .6)[k % 3], 8)
    p.loud(f"{n} wire{'s' * (n > 1)}", 390, 50, 24, 0., 1.); big(p, f"{n * 2.25:.4g}", 404, 94, 48); big(p, "cubic inches", 390, 160, 24); big(p, "of No. 12", 390, 188, 18)


def splice(p, t):
    q = t % 6
    p.box(0, TOP, W, FLOOR, .93, None); studs(p, (20, 256, 492))
    p.limb([(30, 90), (80, 100), (120, 120)], 1., 10); p.limb([(246, 90), (190, 100), (150, 120)], 1., 10)
    spark(p, 135, 118, 15 + 9 * abs(math.sin(t * 15)), t); smell(p, 135, 96, t, 3, 40); verdict(p, 135, 188, False, q - 1.2)
    p.limb([(266, 90), (330, 110)], 1., 10); p.limb([(482, 90), (420, 110)], 1., 10); p.box(326, 82, 424, 160, .5, 0., 4, r=4); p.limb([(330, 110), (366, 132)], 0., 6); p.limb([(420, 110), (384, 132)], 0., 6); p.poly([(366, 118), (384, 118), (380, 142), (370, 142)], 1., 0., 3)
    if q > 2.4:
        k = ease((q - 2.4) / .4)
        p.box(326, 82 - 60 * (1 - k), 424, 160 - 60 * (1 - k), .97, 0., 4, r=4); p.disc(375, 92 - 60 * (1 - k), 4, .3); p.disc(375, 150 - 60 * (1 - k), 4, .3)
    verdict(p, 375, 196, True, q - 3)


def panel(p, t):
    p.box(0, TOP, W, 214, .93, None); p.box(0, 212, W, FLOOR, .7, 0., 3); p.box(96, 56, 180, 176, .5, 0., 4); [p.box(108 + 36 * (k % 2), 70 + k // 2 * 18, 134 + 36 * (k % 2), 82 + k // 2 * 18, .1) for k in range(10)]
    for k in range(0, 200, 16):
        p.line([(88 + k * .55, 48), (96 + k * .55, 48)], 0., 3)
    dim(p, 82, 194, 194, 194, '30"', 24); front(p, 262, 232, 176, folk(random.Random(8), hair="hardhat", skirt=False), None, ((-26, 72 + 3 * math.sin(t * 5)), (14, 50)), "ok", -.8)
    dim(p, 312, 224, 468, 224, '36"', 24)
    x = 420 + 60 * ease((t % 6 - 1) / 1.)
    p.box(x - 40, 120, x + 40, 206, .8, 0., 3); p.say("JUNK", x, 150, 24, 0.); big(p, "Not a closet", 390, 46, 24)


def colors(p, t):
    k = int(t / 2) % 3
    p.box(340, 44, 480, 228, 1., 0., 4, r=10); p.box(370, 70, 382, 116, 0.); p.box(438, 74, 450, 112, 0.); p.oval(394, 134, 426, 168, 0.)
    for n, (y, g, name, what) in enumerate(((68, 0., "BLACK", "Hot"), (122, 1., "WHITE", "Neutral"), (176, .6, "GREEN", "Ground"))):
        p.limb([(0, y + 14), (150, y + 14)] if n != k else [(0, y + 14), (156, y + 14)], g, 13, by=3); p.line([(160, y + 14), (196, y + 14)], 0., 3)
        big(p, name, 206, y - 14, 18, 0); p.loud(what, 206, y + 4, 24, 0., 1., 3, align=0)
        if n == k:
            a = ((444, 93), (376, 93), (410, 151))[n]
            p.disc(*a, 34 + 4 * math.sin(t * 9), None, 0., 4)


def straps(p, t):
    p.box(0, TOP, W, 70, .7, 0., 3); p.limb([(60, 104), (520, 104)], .95, 14, by=3); p.box(18, 78, 62, 132, .5, 0., 4)
    q = t % 6
    for k, x in enumerate((130, 340, 476)):
        if q > .5 + k * .5:
            p.box(x - 6, 68, x + 6, 98, .6); p.arc(x, 104, 13, 0, 180, 0., 5)
    dim(p, 62, 148, 130, 148, "3 ft", 24, 20); dim(p, 130, 148, 340, 148, "10 feet", 24, 24, .28 if q > 3 else .5)
    x = 282 + 26 * math.sin(t * 1.3)                        # it isn't a coat rack
    if q > 3:
        p.arc(x, 106, 9, 180, 330, 0., 3); p.line([(x, 114), (x, 122)], 0., 3); p.poly([(x - 8, 122), (x + 8, 122), (x + 34, 134), (x + 27, 148), (x + 18, 144), (x + 18, 192), (x - 18, 192), (x - 18, 144), (x - 27, 148), (x - 34, 134)], .45, 0., 3)
    big(p, "It isn\u2019t a coat rack" if q > 3 else "Hold it up", 256, 204, 24)


def stairs(p, t):
    n = 6
    pts = [(30, FLOOR)]
    for k in range(n):
        pts += [(30 + k * 44, FLOOR - (k + 1) * 28), (30 + (k + 1) * 44, FLOOR - (k + 1) * 28)]
    p.poly(pts + [(30 + n * 44, FLOOR)], .75, 0., 3)
    k = t * 1.6 % n
    x, y = 52 + k * 44, FLOOR - (int(k) + 1) * 28
    side(p, x, y - 6 * abs(math.sin(k * math.pi)), 78, folk(random.Random(2), hair="cap", skirt=False), 1, t, 6)
    dim(p, 208, FLOOR - 134, 248, FLOOR - 134, None); big(p, '10" deep', 404, 84, 36); big(p, "at least", 404, 122, 18); big(p, '7 3/4" up', 404, 152, 36); big(p, "at most", 404, 190, 18)


def balls(p, t):
    p.box(20, 60, 330, 72, .8, 0., 3); p.box(20, 214, 330, FLOOR, .7, 0., 3)
    for k in range(9):
        p.box(30 + k * 36, 72, 40 + k * 36, 214, .95, 0., 2)
    q = t % 4
    x = 53 + 36 * 3
    p.disc(x + (8 * math.sin(t * 30) if q > 1 else -200 + 200 * q), 190 - 60 * abs(math.sin(q * 3)) * (q < 1), 15, .3, 0., 3)
    big(p, '4"', 420, 60, 72); big(p, "ball stays in", 420, 140, 24)
    p.cairo("m", 412, 200, 2)


def rail(p, t):
    p.poly([(30, FLOOR), (30, 214), (400, 90), (400, FLOOR)], .75, 0., 3); p.limb([(30, 134), (400, 42)], .4, 10)
    for x in (70, 200, 330):
        p.line([(x, 124 - (x - 70) * .25), (x, 202 - (x - 70) * .335)], 0., 4)
    x = 80 + (t * 46) % 150
    y = 206 - (x - 60) * .335
    side(p, x, y, 100, folk(random.Random(11), hair="bun", skirt=True, dye=.9), 1, t, 5, [(18, 78)], "ok")
    dim(p, 236, 82, 236, 142, None)
    p.box(300, 170, 506, 232, 1., 0., 3); p.say('34 to 38"', 403, 180, 36, 0.)


def egress(p, t):
    q = t % 6
    p.box(0, TOP, 300, FLOOR, .9, None); p.box(90, 56, 230, 170, .15, 0., 6); p.box(82, 170, 238, 180, 1., 0., 3)
    k = ease((q - 1) / 2.6)
    if q > 1:
        front(p, 160 , 256 - 40 * k, 150, folk(random.Random(9), hair="curls", skirt=False), None, ((-24, 98), (24, 98)), "wow")
    if q < 3:
        flame(p, 34, FLOOR, 56, t); flame(p, 278, FLOOR, 44, t + 1)
    p.box(90, 170, 230, 180, 1., 0., 3); dim(p, 250, 180, 250, FLOOR, None)
    big(p, "5.7 sq. feet", 404, 56, 24); big(p, '20" wide', 404, 92, 24); big(p, '24" high', 404, 122, 24); big(p, '44" to the sill', 398, 184, 24)


def smoke(p, t):
    p.poly([(40, 84), (180, TOP + 4), (320, 84)], .7, 0., 3); p.box(56, 84, 304, FLOOR, 1., 0., 3); p.line([(56, 158), (304, 158)], 0., 4); p.line([(180, 84), (180, 158)], 0., 4)
    q = t % 6
    for k, (x, y) in enumerate(((118, 88), (238, 88), (180, 162), (196, 88))):
        p.box(x - 10, y - 1, x + 10, y + 7, .3)
        if q > 1.6 + k * .15 and int(t * 5) % 2:
            p.arc(x, y + 8, 14, 20, 160, 0., 3); p.arc(x, y + 8, 22, 30, 150, 0., 3)
    p.box(80, 136, 136, 152, .8); p.box(214, 136, 270, 152, .8); p.box(230, 206, 286, FLOOR - 4, .3); smell(p, 262, 204, t, 4, 34)
    big(p, "Every bedroom", 414, 74, 18); big(p, "The hall outside", 412, 106, 18); big(p, "Every floor", 414, 138, 18)


def exits(p, t):
    q = t % 6
    p.box(0, TOP, W, FLOOR, .92, None); p.box(330, 60, 344, FLOOR, .4, 0., 3); p.box(296, 36, 378, 60, 0.); p.say("EXIT", 337, 36, 18, 1.)
    a = ease((q - 1.2) / .5) * 80
    p.box(328, 76, 346, FLOOR, .97, None); p.poly([(344, 80), (344 + a, 88), (344 + a, FLOOR + 2), (344, FLOOR - 2)], .8, 0., 3)
    for k in range(6):
        x = 40 + k * 44 + max(q - 1.4, 0) * 130
        if x < 600:
            side(p, x, FLOOR - 2, 130, folk(random.Random(k)), 1, t + k * .2, 11, None, "shout" if q < 2.4 else "ok")
    big(p, "50 people?", 128, 40, 36); big(p, "Swings out", 446, 38, 18)


def chimney(p, t):
    p.poly([(20, FLOOR), (270, 90), (504, FLOOR)], .7, 0., 4); p.box(176, 58, 220, 170, .4, 0., 3)
    for y in range(66, 160, 12):
        p.line([(178, y), (218, y)], .8, 1)
    p.box(170, 52, 226, 62, .8)
    for k in range(4):
        q = (t * .4 + k / 4) % 1
        p.disc(198 + 30 * q + 5 * math.sin(t + k), 48 - 40 * q, 6 + 12 * q, 1., .4, 2)
    dim(p, 150, 60, 150, 158, "3 ft", 24, -32); dim(p, 234, 62, 264, 62, None); dim(p, 276, 62, 276, 90, "2 ft", 24, 36); big(p, "within 10 feet", 404, 34, 24)


def dryer(p, t):
    p.box(20, 130, 120, FLOOR, 1., 0., 4); p.disc(70, 186, 30, .6, 0., 4); a = t * 5
    for k in range(3):
        p.disc(70 + 17 * math.cos(a + k * 2.1), 186 + 17 * math.sin(a + k * 2.1), 8, (1., .2, .8)[k])
    pipe(p, along([(120, 210), (150, 210)], arc(150, 180, 30, 90, 0), [(180, 108)], arc(210, 108, 30, 180, 270), [(440, 78)]), 26, .9)
    for k in range(6):
        x = 200 + (t * 90 + k * 46) % 260
        p.disc(x, 78 + 5 * math.sin(x / 11), 4, .5, None)
    p.box(440, 50, 452, 110, .4); p.poly([(452, 60), (478, 66 + 5 * math.sin(t * 9)), (478, 98), (452, 98)], .9, 0., 3); dim(p, 190, 122, 436, 122, "35 feet, tops", 24, 18); big(p, "less 5 for each bend", 356, 172, 24); big(p, "No screws inside", 356, 204, 18)


def fireblock(p, t):
    q = t % 7
    p.box(0, TOP, W, FLOOR, .93, None); studs(p, (30, 150, 270))
    p.box(38, 128, 142, 142, .97, None); h = 40 + 150 * min(q / 3, 1)
    flame(p, 90, FLOOR, h, t); p.box(158, 122, 262, 138, .8, 0., 3); flame(p, 210, FLOOR, min(h, 88), t + 2)
    if h > 88:
        p.poly([(166, 140), (254, 140), (244, 154), (176, 154)], 1., 0., 2)
    big(p, "That\u2019s a chimney", 394, 60, 24) if q > 2 else None; big(p, "This is a wall", 394, 100, 24) if q > 3 else None
    verdict(p, 90, 58, False, q - 2); verdict(p, 210, 80, True, q - 3); big(p, "Block it at", 394, 150, 24); big(p, "every floor", 394, 180, 24)


def ramp(p, t):
    p.poly([(30, FLOOR - 6), (450, 172), (450, FLOOR - 6)], .7, 0., 4); p.box(450, 168, W, FLOOR - 6, .7, 0., 3)
    x = 60 + (t * 70) % 370
    y = FLOOR - 6 - (x - 30) * 58 / 420
    p.disc(x, y - 22, 20, None, 0., 4); p.disc(x, y - 22, 4, 0.); p.disc(x + 26, y - 9, 7, 1., 0., 3); p.limb([(x + 2, y - 60), (x, y - 36), (x + 22, y - 34), (x + 28, y - 14)], .3, 9)
    for k in range(6):
        a = k * 1.05 + t * 3.5
        p.line([(x, y - 22), (x + 19 * math.cos(a), y - 22 + 19 * math.sin(a))], 0., 1)
    from minigames.kit import head
    head(p, x + 3, y - 74, 13, folk(random.Random(6), hair="afro"), "glad", 1)
    big(p, "1 up, 12 along", 240, 46, 36); dim(p, 470, 176, 470, FLOOR - 8, "1", 24, 18); p.loud("12", 200, 210, 24, 0., 1.)


def frost(p, t):
    q = 6 * max(math.sin(t * 1.1), 0)
    p.box(0, 90, W, FLOOR, .5, None); p.box(0, 90, W, 160, .85, None)
    for x in range(0, W, 24):
        p.line([(x, 160), (x + 12, 160)], 0., 3)
    for k in range(16):
        p.cairo("8", 16 + k * 33, 108 + (k * 29) % 42, 1)
    p.box(80, 96 - q, 116, 132 - q, .8, 0., 3); p.poly([(60, 96 - q), (136, 92 - q * 2), (136, 44 - q * 2), (60, 50 - q)], 1., 0., 3); p.line([(136, 60 - q * 2), (128, 78 - q), (136, 90 - q * 2)], 0., 2) if q > 3 else None
    p.box(300, 90, 330, 196, .8, 0., 3); p.box(284, 192, 346, 214, .8, 0., 3); p.box(270, 44, 360, 92, 1., 0., 3); verdict(p, 176, 66, False); verdict(p, 400, 66, True)
    big(p, "FROST LINE", 440, 146, 18); big(p, "4 feet, in New York", 140, 196, 24)


def ledger(p, t):
    q = t % 6
    fall = ease((q - 2) / .7)
    for x, good in ((20, False), (276, True)):
        p.box(x, 50, x + 26, FLOOR, .6, 0., 3); drop = 0 if good else fall
        a = [(x + 40, 104 + 26 * drop), (x + 200, 104 + 100 * drop)]
        p.box(x + 26, 100 + 26 * drop, x + 40, 134 + 26 * drop, .8, 0., 3); p.limb(a, .9, 10); p.box(x + 176, 112, x + 190, FLOOR, .8, 0., 3) if good or drop < .2 else p.limb([(x + 190, FLOOR - 4), (x + 214, 176)], .8, 12)
        front(p, x + 110, 98 + 64 * drop, 62, folk(random.Random(14), top="stripes", hair="cap", skirt=False), None, ((-26, 90), (26, 90)) if drop else None, "wow" if drop else "glad")
        for y in ((112, 124) if not good else (110, 126)):
            p.line([(x + 6, y), (x + 42, y + (20 * drop if not good else 0))], 0., 2 if not good else 5)
            if good:
                p.box(x + 40, y - 5, x + 46, y + 5, 0.); p.box(x - 4, y - 5, x + 2, y + 5, 0.)
    big(p, "NAILS", 108, 204, 24); big(p, "BOLTS", 374, 204, 24); verdict(p, 226, 62, False, q - 2.4); verdict(p, 482, 62, True, q - 3)


P, E, B = "Plumbing", "Electrical", "Building"
LESSONS = (
    (P, "Two Traps", "", "This is a P-trap. This is an S-trap. S-traps are against the code: they can siphon.", "The water rushes down so fast that it takes the seal with it. Then the sewer can visit.", traps),
    (P, "The Vent", "", "Every trap needs a vent. Water can\u2019t go down unless air comes in behind it.", "If your sink goes glug, it\u2019s gasping. That\u2019s what the pipe through your roof is for.", vent),
    (P, "Slope", "", "A drain 2 1/2 inches wide or less drops a quarter inch every foot.", "Pipes from 3 to 6 inches wide can drop just an eighth. Too flat, and it all stays home.", slope),
    (P, "The Seal", "", "A trap holds from 2 to 4 inches of water. It\u2019s all that\u2019s between you and the sewer.", "A sink nobody uses dries out. Run the water in the guest bathroom once in a while.", seal),
    (P, "The Air Gap", "", "The faucet stays above the rim, so dirty water can\u2019t be sucked back up.", "It\u2019s an inch, or two times the width of the opening, whichever is more.", airgap),
    (P, "Cleanouts", "", "Leave a way in for the snake: every 100 feet, and at the foot of each stack.", "And leave 18 inches in front of it. More, for a big pipe. Someone has to stand there.", cleanout),
    (P, "Tees", "", "A sanitary tee goes on a pipe that stands up. On its back, it clogs.", "To join a pipe that\u2019s lying down, use a wye. It points the way that the water\u2019s going.", tees),
    (P, "In the Wall", "", "Solder and crimps can go in a wall. Slip nuts and hoses can\u2019t. They have to be reached.", "If it has a washer in it, it\u2019s going to leak some day. You\u2019ll want to see it.", inwall),
    (P, "Elbow Room", "", "A toilet gets 15 inches on each side, from its middle, and 21 in front.", "New York\u2019s bathrooms were built before this. You\u2019ve noticed.", toilet),
    (P, "Relief Valve", "", "A water heater\u2019s relief pipe runs down to within 6 inches of the floor.", "No valve, no cap, no threads on the end. Without it, a water heater is a rocket.", tandp),
    (P, "Nail Plates", "", "A pipe or cable near the face of a stud gets a steel plate, a sixteenth of an inch thick.", "Whoever hangs the pictures doesn\u2019t know where your pipe is. Now they can\u2019t find out.", nailplate),
    (E, "Wire and Amps", "", "The smaller the number, the fatter the wire, and the more it can carry.", "The breaker protects the wire, and not you. Never put a bigger breaker on a thin wire.", gauge),
    (E, "Outlets", "", "No spot along a wall can be over 6 feet from an outlet. So they\u2019re 12 feet apart, at most.", "It\u2019s because a lamp\u2019s cord is 6 feet long. That\u2019s all. It\u2019s about lamps.", spacing),
    (E, "Kitchen Counters", "", "Over a counter, no spot is more than 2 feet from an outlet.", "And there are two circuits, of 20 amps each, so you can have toast AND coffee.", counter),
    (E, "Near Water", "", "In bathrooms, kitchens and garages, and outdoors, an outlet has to be a GFCI.", "It shuts off when five thousandths of an amp goes astray. Your heart won\u2019t notice.", gfci),
    (E, "Arc Faults", "", "An arc-fault breaker hears a spark inside the wall, and shuts it off.", "An ordinary breaker doesn\u2019t notice. It\u2019s waiting for a lot more, and so is the fire.", arcs),
    (E, "Conduit: How Full?", "", "Don\u2019t stuff it. Three wires or more can fill 40 percent of a pipe.", "The wires need air, or they cook. A half-inch EMT holds nine No. 12s, or twelve No. 14s.", fill),
    (E, "Conduit: Bends", "", "Four right angles between boxes, and no more. After that, the wire won\u2019t pull.", "360 degrees. You\u2019ve gone all the way around. If you need more, put in a box.", bends),
    (E, "Conduit: Which?", "", "Thin, thick, plastic or flexible. It depends on what\u2019s going to hit it.", "And it depends on the town. In Chicago and New York it\u2019s metal, nearly everywhere.", conduits),
    (E, "Conduit: Straps", "", "EMT gets a strap within 3 feet of each box, and every 10 feet after that.", "Cable in a plastic jacket gets a staple every 4 1/2 feet, and a foot from the box.", straps),
    (E, "How Deep?", "", "Bury cable 24 inches down. In plastic pipe, 18. In rigid steel, 6 is enough.", "Call before you dig. The number\u2019s free, and what\u2019s down there isn\u2019t.", burial),
    (E, "Box Fill", "", "Each No. 12 wire needs 2 1/4 cubic inches of box. Count them before you shove.", "A No. 14 needs 2. A switch counts as two wires, and the first four grounds count as one.", boxfill),
    (E, "Splices", "", "Wires are joined in a box, with a cover, where somebody can get at it.", "Not in the wall. Not in the attic with tape. I\u2019ve seen it. I\u2019ve smelled it.", splice),
    (E, "The Panel", "", "Keep the panel clear: 30 inches wide, 3 feet in front, and 6 1/2 feet high.", "When you need it, it will be dark, and there will be a bicycle there.", panel),
    (E, "Colors", "", "White is neutral. Green or bare is ground. Any other color is hot.", "The wide slot is the neutral. The round one\u2019s the ground, and it\u2019s there to save you.", colors),
    (B, "Holes in Joists", "", "Drill through the middle, not the edges. No bigger than a third of its height.", "A plumber in a hurry can weaken a house more than termites. I\u2019ve seen both.", joist),
    (B, "Stairs", "", "At home, steps are 7 3/4 inches up at most, and at least 10 deep.", "And all alike, within 3/8 of an inch. Your foot learns the first two, and stops looking.", stairs),
    (B, "Handrails", "", "A handrail is 34 to 38 inches above the front of the steps.", "And its ends turn back to the wall, so they don\u2019t catch your sleeve.", rail),
    (B, "The 4-Inch Ball", "", "A 4-inch ball can\u2019t fit between the bars of a railing. So a baby can\u2019t.", "On a deck more than 30 inches up, there has to be a railing, 36 inches high at least.", balls),
    (B, "A Way Out", "", "Every bedroom needs a window that you can climb out of, and a firefighter can climb in.", "5.7 square feet is about how big a firefighter is, with an air tank on.", egress),
    (B, "Smoke Alarms", "", "One in each bedroom, one in the hall outside, and one on every floor.", "All wired together. When one goes off, they all do. Even when it\u2019s toast.", smoke),
    (B, "Exit Doors", "", "In a room for 50 or more, the doors swing out, the way that everyone\u2019s running.", "In 1942 the Cocoanut Grove, in Boston, had doors that swung in. 492 people died.", exits),
    (B, "Chimneys", "", "3 feet above the roof, and 2 feet above anything within 10 feet of it.", "Any lower, and the wind comes over the roof and pushes the smoke back down.", chimney),
    (B, "Dryer Vents", "", "35 feet of smooth metal pipe at most, and take off 5 for each square bend.", "Lint is what you\u2019d use to start a campfire. Keep it moving.", dryer),
    (B, "Fire Blocking", "", "A hollow wall is a chimney. Block it off at each floor, and fire can\u2019t climb.", "Old houses were framed with studs that go all the way up. Firefighters hate them.", fireblock),
    (B, "Ramps", "", "A ramp goes up 1 inch for every 12 along. A 2-foot stoop needs 24 feet.", "With a flat place to rest for every 30 inches up, and a rail on both sides.", ramp),
    (B, "Footings", "", "Dig the footings below where the ground freezes, or winter will lift the house.", "Water gets a tenth bigger when it freezes. It isn\u2019t in a hurry, and you can\u2019t stop it.", frost),
    (B, "Decks", "", "Hold a deck to the house with bolts. Nails pull out, all at once, at a party.", "Nearly every deck that falls, falls there. Go look at yours. I\u2019ll wait.", ledger),
)

# (question, answers, which is right, why)
QUIZ = (
    ("What size wire for a 20-amp breaker?", ("No. 14", "No. 12", "No. 18"), 1, "No. 12, or fatter. No. 14 is for 15 amps, and 18 is for a doorbell."),
    ("How many amps can No. 14 wire have?", ("15", "20", "30"), 0, "15. On a 20-amp breaker, it could cook without tripping it."),
    ("A dryer wants 30 amps. What wire?", ("No. 14", "No. 12", "No. 10"), 2, "No. 10. And four wires, since 1996: two hots, a neutral and a ground."),
    ("What can carry 40 amps to a range?", ("No. 12", "No. 8", "No. 10"), 1, "No. 8. Smaller number, bigger wire. Nobody knows why it wasn\u2019t the other way."),
    ("Which trap is against the code?", ("The P", "The S", "Neither"), 1, "The S. It can siphon itself dry, and let the sewer gas in."),
    ("How full can conduit be, with 3 wires?", ("40%", "75%", "100%"), 0, "40 percent. The rest is for air."),
    ("The most bend between two boxes?", ("180\u00b0", "360\u00b0", "720\u00b0"), 1, "360 degrees: four right angles."),
    ("How far apart can outlets be on a wall?", ("6 feet", "12 feet", "20 feet"), 1, "12. Then nothing\u2019s over 6 feet from one."),
    ("Which one can be inside a wall?", ("Slip nut", "Rubber hose", "Solder"), 2, "Solder. The others have to be where you can reach them."),
    ("A drain, 2 inches wide. How much slope?", ('1/4" a foot', '1" a foot', "None"), 0, "A quarter inch every foot."),
    ("What mustn\u2019t fit through a railing?", ("A tennis ball", "A 4-inch ball", "A cat"), 1, "A 4-inch ball. A cat will always get through."),
    ("How deep do you bury plain cable?", ("6 inches", "12 inches", "24 inches"), 2, "24 inches. A shovel\u2019s blade is about 12."),
    ("Which wire is the neutral?", ("White", "Black", "Green"), 0, "White. Green is ground, and black is hot."),
    ("How far from the panel can you pile boxes?", ("Against it", "1 foot", "3 feet"), 2, "3 feet. Nothing goes in front of it. Not even for a minute."),
    ("The door swings in, and 200 people are inside.", ("Fine", "Violation", "Push harder"), 1, "Violation. At 50 people or more, it swings out."),
    ("How steep can a wheelchair ramp be?", ("1 in 4", "1 in 8", "1 in 12"), 2, "1 in 12. Try 1 in 4 yourself."),
)
