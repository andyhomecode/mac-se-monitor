"""Sixteen more lessons from the national codes, for scenes/codes.py. They're drawn like the ones in building.py, and go after them."""
import math
import random

from building import FLOOR, TOP, B, E, P, _basin, along, arc, big, dim, pipe, plug, smell, spark, studs, verdict
from minigames.kit import ease, folk, front, head, side
from screen import W

_r = random.Random(23)
WHO = [folk(_r, shades=False) for _ in range(6)]


def _floor(p, y=226, g=.5):
    p.box(-3, y, W + 3, FLOOR + 6, g, 0., 3)


# -- plumbing --------------------------------------------------------------------------------------


def hotleft(p, t):
    p.box(-3, TOP - 4, W + 3, 176, .93, None)
    p.poly([(60, 176), (452, 176), (410, FLOOR + 6), (102, FLOOR + 6)], 1., 0., 4)
    p.limb([(256, 176), *arc(256 + 0, 96, 30, 180, 360)[7:], (286, 124)], .85, 20)
    k = int(t / 2.2) % 2
    p.box(279, 126, 293, 228, .75 if k else .95, None)
    for n in range(5):
        y = 128 + (t * 150 + n * 22) % 100
        p.line([(283 + n % 2 * 6, y), (283 + n % 2 * 6, y + 12)], .3, 2)
    for n, (x, name, far) in enumerate(((150, "HOT", "H"), (370, "COLD", "C"))):
        a = (t * 3 if n == k else 0) % (math.pi / 2)
        p.box(x - 12, 130, x + 12, 176, .85, 0., 3)
        for m in range(4):
            q = a + m * math.pi / 2 + math.pi / 4
            p.limb([(x, 122), (x + 34 * math.cos(q), 122 + 20 * math.sin(q))], .95, 13, by=2)
        p.disc(x, 122, 15, 1., 0., 3); p.say(far, x, 111, 18, 0.)
        big(p, name, x, 46, 48 if n == k else 36)
    if not k:
        smell(p, 296, 196, t, 4, 60)


def scald(p, t):
    p.box(-3, TOP - 4, W + 3, FLOOR + 6, .93, None)
    for x in range(0, 250, 26):
        p.line([(x, TOP), (x, FLOOR)], .7, 1)
    for y in range(TOP + 8, FLOOR, 26):
        p.line([(0, y), (250, y)], .7, 1)
    heat = .5 - .5 * math.cos(t * 1.1)
    p.limb([(30, 52), (96, 52), (112, 62)], .8, 9); p.poly([(98, 60), (126, 60), (138, 78), (86, 78)], .7, 0., 3)
    for k in range(18):
        q = (t * 1.8 + k * .37) % 1
        p.line([(90 + k * 2.6 - 6 * q, 82 + 130 * q), (90 + k * 2.6 - 7 * q, 92 + 130 * q)], .3, 2)
    head(p, 118 + (30 * (heat > .75)), 148, 24, WHO[0], "wow" if heat > .75 else "glad", 0)
    p.poly([(20, 172), (250, 172), (236, FLOOR + 6), (34, FLOOR + 6)], 1., 0., 4)                                        # the tub, in the way
    if heat > .75:
        smell(p, 180, 150, t, 5, 60); p.loud("YOW", 206, 72, 36, 1., 0., 4)
    p.box(304, 44, 332, 206, 1., 0., 3, r=13); p.disc(318, 212, 20, .25, 0., 3)
    y = 190 - 134 * heat
    p.box(311, y, 325, 206, .25, None)
    for k in range(7):
        p.line([(334, 58 + k * 20), (344, 58 + k * 20)], 0., 2)
    p.line([(296, 90), (356, 90)], 0., 5)
    big(p, "120\u00b0", 430, 62, 48); p.say("at most", 430, 120, 24, 0., .5, "New York")


def hammer(p, t):
    q = t % 3.4
    shut = q > 1.6
    j = 5 * math.sin(q * 60) * max(1 - (q - 1.6) / .9, 0) if shut else 0
    p.box(-3, TOP - 4, W + 3, FLOOR + 6, .9, None); studs(p, (60, 190), wide=20)
    p.limb([(-10, 170 + j), (330, 170 - j), (330, 206)], .85, 26, by=3); p.line([(-10, 170 + j), (326, 170 - j)], .4, 14)
    for k in range(6):
        x = (k * 58 + (t * 170 if not shut else 0)) % 330
        p.poly([(x, 164), (x + 16, 170), (x, 176)], 1., None)
    p.box(304, 200, 356, 226, .3 if shut else .9, 0., 3); p.say("shut" if shut else "open", 330, 200, 18, 1. if shut else 0.)
    p.box(270, 70, 300, 158, 1., 0., 4, r=10)                 # the arrestor: a pocket of air, and a piston
    up = 26 * math.exp(-max(q - 1.6, 0) * 3) * abs(math.sin((q - 1.6) * 14)) if shut else 0
    p.box(274, 126 - up, 296, 156, .4, None); p.box(273, 118 - up, 297, 128 - up, .1)
    big(p, "Air", 226, 78, 24)
    if shut and q < 2.4:
        p.loud("BANG!", 118, 62, 48, 1., 0., 5)
    big(p, "Cushion", 418, 60, 36); p.say("near valves", 418, 106, 24, 0., .5, "New York"); p.say("that snap", 418, 134, 24, 0., .5, "New York")


def highloop(p, t):
    p.box(-3, 48, W + 3, 66, .8, 0., 3); p.box(-3, 66, W + 3, FLOOR + 6, .95, None); _floor(p)
    p.box(276, 72, 452, 226, .9, 0., 4); p.box(276, 72, 452, 98, .6, 0., 3); p.disc(300, 85, 6, 1. if int(t * 2) % 2 else .3)
    p.box(294, 110, 434, 214, 1., 0., 3, r=8)
    for k in range(4):
        p.disc(322 + k * 28, 146, 18, 1., 0., 2); p.disc(322 + k * 28, 146, 10, None, .5, 1)
    for k in range(10):
        a = t * 3 + k
        p.line([(364, 206), (364 + 60 * math.sin(a), 206 - 70 * abs(math.cos(a)))], .5, 1)
    p.poly([(60, 52), (180, 52), (166, 98), (74, 98)], 1., 0., 3)
    pipe(p, along([(120, 98), (120, 150)], arc(142, 150, 22, 180, 0), [(164, 150), (164, 144), (212, 144), (212, 226)]), 18)
    loop = along([(276, 200), (244, 200), (244, 88)], arc(226, 88, 18, 0, -180), [(208, 88), (208, 110), (124, 126)])
    p.limb(loop, .7, 11, by=3)
    k = int(t * 24) % len(loop)
    for m in range(0, len(loop), 9):
        x, y = loop[(m + k) % len(loop)]
        p.disc(x, y, 4, .1, None)
    p.disc(226, 70, 5, 0.)
    p.poly([(226, 90), (218, 104), (234, 104)], 0., None); p.say("Up", 226, 106, 18, 0.)


def dripleg(p, t):
    p.box(-3, TOP - 4, W + 3, FLOOR + 6, .93, None); _floor(p)
    p.box(310, 60, 480, 226, .85, 0., 4, r=10); p.say("Furnace", 395, 72, 24, 0.)
    for k in range(6):
        h = 26 + 7 * math.sin(t * 11 + k * 2)
        x = 335 + k * 24
        p.poly([(x - 9, 200), (x, 200 - h), (x + 9, 200)], .2, 0., 1)
    p.limb([(170, TOP - 10), (170, 200)], .75, 26, by=3); p.limb([(170, 126), (312, 126)], .75, 26, by=3)
    p.box(150, 108, 190, 144, .75, 0., 3); p.box(152, 194, 188, 212, .4, 0., 3)
    for k in range(4):                                      # the gas turns the corner
        q = (t * .6 + k / 4) % 1
        x, y = (170, TOP + 200 * q) if q < .47 else (170 + (q - .47) * 260, 126)
        p.disc(x, y, 5, 1., 0., 1)
    for k in range(3):                                      # the dirt doesn't
        q = (t * .5 + k / 3 + .15) % 1
        p.box(163 + k * 4, TOP + 156 * q, 168 + k * 4, TOP + 5 + 156 * q, 0., None)
    p.box(160, 184, 180, 193, 0., None)
    dim(p, 128, 144, 128, 200, None); big(p, '3"', 84, 146, 48)
    big(p, "Gas", 70, 48, 36)


# -- electrical --------------------------------------------------------------------------------------


def rods(p, t):
    p.box(-3, 92, W + 3, FLOOR + 6, .6, 0., 3)
    for k in range(40):
        p.disc((k * 73) % 512, 104 + (k * 47) % 130, 2, .3, None)
    p.box(20, 40, 92, 92, .9, 0., 3); p.disc(56, 62, 16, 1., 0., 3); a = t * 2; p.line([(56, 62), (56 + 11 * math.cos(a), 62 + 11 * math.sin(a))], 0., 2)
    down = ease((t - .6) / 1.4), ease((t - 2.4) / 1.4)
    p.line([(92, 80), (150, 80), (150, 88), (320, 88)] if t > 2.4 else [(92, 80), (150, 80), (150, 88)], 0., 4)
    for x, k in zip((150, 320), down):
        y = 34 + 48 * k
        p.box(x - 5, y, x + 5, y + 142 * max(k, .32), .95, 0., 2)
        if 0 < k < 1:
            j = abs(math.sin(t * 14)) * 20
            p.box(x - 16, y - 18 - j, x + 16, y - 4 - j, .2)
    if t > 4:
        dim(p, 164, 116, 308, 116, "6 feet")
        for x in (150, 320):
            for r in (18, 34, 50):
                p.arc(x, 214, r + (t * 14) % 16, 200, 340, 1., 2)
    dim(p, 366, 92, 366, 226, None); big(p, "8 feet", 434, 124, 36); big(p, "each", 434, 164, 24)


def closet(p, t):
    p.box(-3, TOP - 4, W + 3, FLOOR + 6, .93, None); p.box(70, TOP + 2, 330, FLOOR + 6, .95, 0., 5)
    q = t % 6
    p.box(76, 118, 244, 126, .5, 0., 2)                      # the shelf
    for k in range(3):
        p.box(84, 100 - k * 17, 176 - k * 8, 116 - k * 17, (.8, .5, .95)[k], 0., 2, r=5)
    p.line([(76, 146), (324, 146)], 0., 5)
    for k in range(6):
        x = 100 + k * 26
        p.poly([(x, 148), (x + 13, 162), (x + 11, 226), (x - 11, 226), (x - 13, 162)], (.7, .3, .9)[k % 3], 0., 2)
    p.line([(278, TOP + 4), (278, 48)], 0., 4)
    p.disc(278, 62, 15, 1., 0., 3)
    for k in range(8):
        a = k * math.pi / 4 + t * .5
        p.line([(278 + 20 * math.cos(a), 62 + 20 * math.sin(a)), (278 + 29 * math.cos(a), 62 + 29 * math.sin(a))], 0., 3)
    dim(p, 180, 60, 256, 60, None)
    big(p, '12"', 420, 54, 48); p.say("from a bulb", 420, 112, 24, 0., .5, "New York"); p.say("in a cover", 420, 138, 24, 0., .5, "New York")
    p.disc(420, 198, 20, 1., 0., 3); p.box(412, 214, 428, 228, .7, 0., 2); verdict(p, 448, 184, False, q - 1.5, 17) if q > 1.5 else None


def tublamp(p, t):
    p.box(-3, TOP - 4, W + 3, FLOOR + 6, .93, None); _floor(p, 228)
    p.poly([(140, 172), (340, 172), (322, 228), (158, 228)], 1., 0., 4); p.box(130, 164, 350, 176, 1., 0., 3)
    for k in range(9):
        p.disc(166 + k * 19, 162 - 5 * abs(math.sin(t + k)), 11, 1., 0., 1)
    head(p, 196, 140, 21, WHO[1], "glad", 1)
    for x in range(84, 424, 16):                             # the part where nothing hangs
        p.line([(x, 46), (x + 8, 46)], 0., 3) if x < 416 else None
    for y in range(46, 172, 16):
        for x in (84, 420):
            p.line([(x, y), (x, y + 8)], 0., 3)
    a = .22 * math.sin(t * 2)
    x, y = 276 + 60 * math.sin(a), TOP + 60 * math.cos(a)
    p.line([(276, TOP - 4), (x, y)], 0., 3)
    for k in range(7):
        q = -1.2 + k * .4
        p.limb([(x, y), (x + 34 * math.sin(q), y + 14 + 8 * math.cos(q))], .9, 4); p.disc(x + 34 * math.sin(q), y + 20 + 8 * math.cos(q), 5, 1., 0., 1)
    verdict(p, 326, 96, False, t - 1.4, 22)
    dim(p, 352, 188, 418, 188, None); big(p, "3 feet", 386, 194, 24)
    dim(p, 108, 50, 108, 164, None); big(p, "8", 42, 78, 36); p.say("feet", 42, 116, 24, 0., .5, "New York")
    p.say("No", 468, 60, 24, 0., .5, "New York"); p.say("lamps", 468, 86, 24, 0., .5, "New York")


def ceilingfan(p, t):
    p.box(-3, TOP - 4, W + 3, FLOOR + 6, .95, None)
    for n, (x, good) in enumerate(((128, False), (384, True))):
        p.box(x - 124, TOP - 4, x + 124, 46, .7, 0., 3)
        q = t % 6
        wob = 0 if good else .05 * q * math.sin(t * 13)
        fall = 0 if good else max(q - 3.4, 0) ** 2 * 170
        if good:
            p.box(x - 26, 40, x + 26, 58, .3, 0., 3); [p.line([(x + s * 60, 40), (x + s * 22, 50)], 0., 6) for s in (-1, 1)]
        else:
            p.box(x - 18, 42, x + 18, 54, 1., 0., 2)
        y = min(100 + fall, 214)
        p.line([(x, 56 + fall), (x, y)], 0., 6)
        a = t * 9 if y < 214 else 1
        for k in range(5):
            b = a + k * math.tau / 5
            p.limb([(x + 16 * math.cos(b), y + 5 * math.sin(b)), (x + 92 * math.cos(b), y + 20 * math.sin(b) + 92 * math.cos(b) * wob)], .6, 13, by=2)
        p.oval(x - 28, y - 12, x + 28, y + 14, 1., 0., 3); p.disc(x, y + 18, 11, 1., 0., 2)
        if good or q < 3.2:
            big(p, "Fan box" if good else "Lamp box", x, 152, 24)
        verdict(p, x + 98, 66, good, q - (2 if good else 3.6))
    if t % 6 > 4.2:
        p.loud("CRASH", 128, 150, 36, 1., 0., 4)
    p.line([(256, TOP), (256, FLOOR)], 0., 3); big(p, "70 pounds, at most", 384, 196, 18)


def cords(p, t):
    p.box(-3, TOP - 4, W + 3, FLOOR + 6, .93, None); _floor(p)
    plug(p, 40, 170, 1.2)
    path = along([(40, 180), (74, 214), (130, 206), (176, 218), (226, 210), (260, 218)])
    p.line(path, 0., 5)
    p.poly([(120, 226), (300, 226), (320, FLOOR + 4), (100, FLOOR + 4)], .8, 0., 2)
    p.box(254, 206, 330, 226, .9, 0., 3, r=5)                # and the strip, and what's in it
    things = "LAMP", "TV", "HEAT", "FAN", "IRON"
    for k, name in enumerate(things):
        q = ease((t - .8 - k * .8) / .5)
        if q:
            x = 150 + k * 78
            p.line(along([(264 + k * 14, 212), (x, 170 - 6 * k % 11), (x, 128)]), 0., 3)
            y = 92 - 60 * (1 - q)
            p.box(x - 33, y, x + 33, y + 38, 1., 0., 3, r=5); p.say(name, x, y + 7, 18, 0.)
    if t > 4.8:
        smell(p, 180, 204, t, 6, 60)
        r = 7 + 3 * math.sin(t * 15)
        spark(p, 292, 206, 20 + r, t); verdict(p, 402, 188, False, t - 5.4, 26)
    big(p, "Not wiring", 110, 44, 36)


# -- building ----------------------------------------------------------------------------------------


def headroom(p, t):
    q = t % 4.6
    pts = [(20, FLOOR + 6), (20, 214)]
    for k in range(5):
        pts += [(20 + k * 46, 214 - k * 20), (66 + k * 46, 214 - k * 20)]
    p.box(-3, TOP - 4, W + 3, FLOOR + 6, .95, None)
    p.poly(pts + [(250, 134), (344, 134), (344, FLOOR + 6)], .7, 0., 3)
    p.poly([(150, TOP - 8), (W, TOP - 8), (W, 54), (150, 54)], .6, 0., 4)
    x = 20 + min(q * 78, 142)
    k = min(int((x - 20) / 46), 4)
    bonk = q * 78 > 142
    side(p, x, 214 - k * 20, 102, WHO[2], 1, 0 if bonk else t, 7, None, "wow" if bonk else "ok", -.25 if bonk else 0)
    if bonk:
        p.loud("BONK", 82, 40, 36, 1., 0., 4)
        for n in range(3):
            a = t * 5 + n * 2.1
            p.disc(158 + 24 * math.cos(a), 58 + 8 * math.sin(a), 4, 1., 0., 2)
    dim(p, 300, 56, 300, 132, None)
    big(p, "6 feet", 424, 78, 48); big(p, "8 inches", 424, 134, 36)


def glass(p, t):
    p.box(-3, TOP - 4, W + 3, FLOOR + 6, .93, None); _floor(p)
    q = t % 5
    p.box(176, 40, 272, 226, .8, 0., 5); p.disc(260, 136, 6, 0.)
    for n, (x, good) in enumerate(((40, False), (302, True))):
        hit = q - (1.2 if n == 0 else 2.2)
        p.box(x, 60, x + 108, 206, .5 if hit > 0 else 1., 0., 5)
        if hit <= 0:
            for k in range(3):
                p.line([(x + 18 + k * 26, 120), (x + 48 + k * 26, 76)], .6, 2)
            continue
        r = random.Random(n)
        for k in range(12 if n == 0 else 110):
            a, b, d = r.random() * 108, r.random() * 140, min(hit, 1.2)
            y = min(62 + b + 220 * d * d, 222)
            if n == 0:
                s = 13 + r.random() * 20
                p.poly([(x + a, y), (x + a + s * .5, y - s * 1.7), (x + a + s * .7, y + 3)], 1., 0., 2)
            else:
                p.disc(x + a, y, 3, 1., 0., 1)
    for n, x in enumerate((40, 302)):
        d = q - (.7 if n == 0 else 1.7)
        if 0 < d < .6:
            p.disc(x + 54, 226 - 96 * d / .5, 15, 1., 0., 3)
    p.loud("Knives", 94, 36, 24, 0., 1., 4) if q > 1.5 else None
    p.loud("Crumbs", 356, 36, 24, 0., 1., 4) if q > 2.5 else None
    dim(p, 274, 214, 300, 214, None); big(p, '24"', 462, 88, 36); p.say("from", 462, 132, 24, 0., .5, "New York"); p.say("a door", 462, 158, 24, 0., .5, "New York")


def garage(p, t):
    p.box(-3, TOP - 4, W + 3, FLOOR + 6, .95, None); _floor(p)
    p.box(232, TOP - 6, 252, 226, .4, 0., 3)
    q = t % 5
    shut = ease((q - 1) / 1.6)
    car = [(20, 212), (20, 176), (54, 168), (76, 136), (150, 136), (178, 168), (214, 176), (214, 212)]
    p.poly(car, .6, 0., 4); p.poly([(82, 144), (112, 144), (112, 168), (66, 168)], 1., 0., 2); p.poly([(118, 144), (146, 144), (166, 168), (118, 168)], 1., 0., 2)
    for x in (60, 172):
        p.disc(x, 212, 17, .1, 0., 2); p.disc(x, 212, 8, .9)
    for k in range(7):                                       # what it leaves in the air
        d = (t * .35 + k / 7) % 1
        x = 212 + (110 * d if shut < .8 else 6 * d)
        p.disc(x, 196 - 90 * d, 7 + 11 * d, .75, .5, 1)
    p.box(232, 82, 252, 226, .95, 0., 2)
    a = (1 - shut) * 1.25
    p.poly([(236, 82), (248, 82), (248 + 70 * math.sin(a), 82 + 16 * math.sin(a)), (248 + 70 * math.sin(a), 226 + 9 * math.sin(a)), (248, 226), (236, 226)], .3, 0., 4)
    if shut > .97:
        p.loud("CLUNK", 170, 60, 24, 1., 0., 3); verdict(p, 286, 90, True, q - 2.7, 20)
    big(p, '1 3/8"', 414, 52, 48); p.say("of solid wood", 414, 112, 24, 0., .5, "New York")
    p.say("or 20 minutes", 414, 160, 24, 0., .5, "New York"); p.say("of fire", 414, 188, 24, 0., .5, "New York")


def lowsill(p, t):
    p.box(-3, TOP - 4, 220, FLOOR + 6, .95, None); p.box(220, TOP - 4, W + 3, FLOOR + 6, .8, None)
    p.box(-3, 150, 220, 166, .5, 0., 3); p.box(206, TOP - 6, 226, FLOOR + 6, .6, 0., 3)
    p.box(203, 52, 229, 124, 1., 0., 3); p.box(212, 54, 220, 122, .9, None)
    p.box(220, 224, W + 3, FLOOR + 6, .4, 0., 3)
    p.cairo("m", 20, 118, 2)
    q = t % 5
    y = 116 if q < 2 else min(116 + 220 * (q - 2) ** 2, 212)
    x = 70 + 72 * q if q < 2.2 else 230 + 20 * min(q - 2, 1.)
    p.disc(min(x, 250), y if q >= 2 else 138 - 28 * abs(math.sin(q * 4)), 11, .4, 0., 3)
    dim(p, 180, 126, 180, 148, None); big(p, '24"', 128, 74, 36)
    dim(p, 290, 124, 290, 222, None); big(p, "6 feet", 384, 140, 48); p.say("or more down", 390, 188, 24, 0., .5, "New York")
    big(p, "Guard it", 380, 54, 36)


def room(p, t):
    p.box(-3, TOP - 4, W + 3, FLOOR + 6, .95, None)
    squeeze = 26 * (.5 - .5 * math.cos(t * 1.2))
    x0, x1 = 50 + squeeze, 290 - squeeze
    p.poly([(x0, 60), (x1, 60), (x1 - 34, 84), (x0 + 34, 84)], .9, 0., 3); p.poly([(x0, 226), (x1, 226), (x1 - 34, 194), (x0 + 34, 194)], .6, 0., 3)
    p.poly([(x0, 60), (x0 + 34, 84), (x0 + 34, 194), (x0, 226)], .8, 0., 3); p.poly([(x1, 60), (x1 - 34, 84), (x1 - 34, 194), (x1, 226)], .8, 0., 3); p.box(x0 + 34, 84, x1 - 34, 194, 1., 0., 3)
    front(p, 170, 220, 128, WHO[3], None, ((-(x1 - x0) / 2 + 26, 84), ((x1 - x0) / 2 - 26, 84)), "mad" if squeeze > 13 else "ok", 0)
    dim(p, 26, 62, 26, 224, None); p.loud("7'", 28, 128, 36, 0., 1., 4)
    p.say("7 feet", 170, TOP - 1, 24, 0., .5, "New York")
    big(p, "70", 402, 54, 72); p.say("square feet", 402, 134, 24, 0., .5, "New York"); p.say("Kitchens can", 402, 176, 18, 0., .5, "New York"); p.say("be smaller", 402, 198, 18, 0., .5, "New York")


def bathfan(p, t):
    p.box(-3, TOP - 4, W + 3, FLOOR + 6, .97, None)
    p.poly([(10, 108), (176, 38), (342, 108)], .85, 0., 5); p.box(30, 108, 322, FLOOR + 6, 1., 0., 4); p.box(30, 104, 322, 114, .5, 0., 2)
    out = t % 8 > 4
    a = t * 14
    p.box(150, 100, 202, 118, .9, 0., 3)
    for k in range(4):
        p.line([(176, 109), (176 + 20 * math.cos(a + k * math.pi / 2), 109 + 5 * math.sin(a + k * math.pi / 2))], 0., 4)
    if out:
        p.limb([(176, 100), (176, 82), (246, 82), (246, 48)], .8, 14, by=3); p.box(234, 40, 258, 52, .3, 0., 2)
    for k in range(9):
        q = (t * .45 + k / 9) % 1
        if q < .55:
            p.disc(120 + 56 * q / .55 + 7 * math.sin(k + t), 186 - 74 * q / .55, 11, .85, .5, 1)
        elif out:
            p.disc(246 + 60 * (q - .55), 40 - 10 * (q - .55), 7 + 12 * (q - .55), .8, .4, 1)
        else:
            d = (q - .55) / .45
            p.disc(176 + 90 * d * (1 if k % 2 else -1), 90 - 16 * math.sin(d * 3), 12, .5, .2, 1)
    p.poly([(56, 194), (170, 194), (160, 230), (66, 230)], 1., 0., 3); head(p, 100, 178, 17, WHO[4], "glad", 1)
    p.limb([(56, 194), (56, 140), (78, 140)], .8, 7)
    if not out:                                              # what grows up there
        for k in range(12):
            p.disc(70 + k * 19, 100 - (k * 7) % 5, 4 + k % 3, .1, None)
    verdict(p, 296, 146, out, t % 4 - .8, 22)
    big(p, "Outside" if out else "In the attic", 426, 120, 36 if out else 24); p.say("Yes" if out else "No", 426, 164, 36, 0., .5, "New York")


LESSONS = (
    (P, "Hot on the Left", "", "Hot is on the left, cold on the right. It\u2019s not manners. It\u2019s in the code.", "People reach without looking. So it had better be where they think it is.", hotleft),
    (P, "Not Too Hot", "", "A shower\u2019s valve has to stop at 120 degrees, whatever somebody flushes.", "At 120 you\u2019ve got minutes before it burns you. At 140, you\u2019ve got 5 seconds.", scald),
    (P, "Water Hammer", "", "When a washer\u2019s valve snaps shut, the water\u2019s still running. Give it a cushion.", "It\u2019s a pocket of air behind a piston. Otherwise it\u2019s your ghost, at 11 every night.", hammer),
    (P, "The High Loop", "", "A dishwasher\u2019s hose goes up under the counter, before it goes down to the drain.", "Or what\u2019s in the sink ends up on the dishes. You\u2019d wonder about the spinach.", highloop),
    (P, "The Drip Leg", "", "A gas pipe goes 3 inches past its last turn, to nowhere. That\u2019s where the dirt falls.", "The gas can turn the corner. Rust can\u2019t. It looks like a mistake, and it isn\u2019t.", dripleg),
    (E, "Two Rods", "", "A ground rod goes 8 feet into the dirt. If one isn\u2019t good enough, put in another.", "At least 6 feet away from the first, or they\u2019re just standing in the same puddle.", rods),
    (E, "Closet Lights", "", "No bare bulbs in a closet. With a cover, it stays 12 inches from the shelves.", "6 inches, if it\u2019s set into the ceiling. Sweaters are patient. Then they aren\u2019t.", closet),
    (E, "Over the Tub", "", "Nothing hangs within 3 feet of a tub, unless it\u2019s more than 8 feet above the rim.", "Everybody who wants a chandelier over the tub has seen the same movie.", tublamp),
    (E, "Ceiling Fans", "", "A fan needs a box that\u2019s made for a fan. A lamp just hangs there. A fan wiggles.", "It\u2019s marked on the box. Over 70 pounds, hang it from the house itself.", ceilingfan),
    (E, "Extension Cords", "", "A cord isn\u2019t wiring. Not through a wall, not under a rug, and not forever.", "\u201cIt\u2019s temporary.\u201d The Christmas tree was still up. It was April.", cords),
    (B, "Headroom", "", "Over a stair, there has to be 6 feet 8 inches of nothing, all the way up.", "You find out about it while you\u2019re carrying the laundry.", headroom),
    (B, "Safety Glass", "", "Glass within 2 feet of a door has to be the kind that breaks into crumbs.", "By the tub, too. Look in the corner of the pane: there\u2019s a little label.", glass),
    (B, "The Garage Door", "", "The other one, to the house. It\u2019s solid, and closes itself. Gas and cars burn well.", "And it can\u2019t open into a bedroom. Someone must have tried it.", garage),
    (B, "Low Windows", "", "Is the sill under 24 inches, and the ground 6 feet down? Then it mustn\u2019t open wide.", "Or put a guard on it. A screen keeps bugs in line. It won\u2019t hold a child.", lowsill),
    (B, "A Room", "", "It\u2019s 70 square feet or more, 7 feet each way, with a ceiling at 7 feet.", "Under that it\u2019s storage, whatever you\u2019ve put in it. Or whoever.", room),
    (B, "Bathroom Fans", "", "No window in the bathroom? Then there\u2019s a fan, and it blows outside. Not in the attic.", "Everyone\u2019s showers have been up there for years. Bring a flashlight, and a friend.", bathfan),
)

# (question, answers, which is right, why)
QUIZ = (
    ("Which side is the hot water on?", ("Left", "Right", "It varies"), 0, "Left. If it varies, that\u2019s a violation."),
    ("How hot can a shower get?", ("100\u00b0", "120\u00b0", "160\u00b0"), 1, "120 degrees. At 160 you\u2019re making soup."),
    ("A gas pipe has a stub that goes nowhere.", ("A mistake", "For dirt", "A spare"), 1, "It\u2019s the drip leg. The dirt falls in there, and not in your furnace."),
    ("How far apart are two ground rods?", ("Touching", "6 inches", "6 feet"), 2, "6 feet, at least. Give each one its own dirt."),
    ("A bare bulb in the closet?", ("Violation", "Cozy", "Handy"), 0, "Violation. It needs a cover, and room around it."),
    ("What\u2019s wrong with a cord under the rug?", ("It\u2019s lumpy", "Everything", "Nothing"), 1, "Everything. You can\u2019t see it wear out, and rugs burn."),
    ("How high is the ceiling over a stair?", ("6 feet", "6 feet 8", "8 feet"), 1, "6 feet 8 inches. Basketball players know this one by heart."),
    ("A bathroom fan blows into", ("The attic", "The hall", "Outdoors"), 2, "Outdoors. An attic isn\u2019t outdoors, no matter how drafty it is."),
)
ABOUT = 0, 0, 0, 1, 1, 1, 2, 2                               # which chapter each question's in
