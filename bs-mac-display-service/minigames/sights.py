"""What there is to see in New York, for somebody with a camera: 330 dots wide and 262 high."""
import math
import random

from minigames.kit import folk, front, head, side

WIDE, HIGH, GROUND = 330, 262, 232
MID = WIDE // 2


def _windows(p, x0, y0, x1, y1, dx=12, dy=14, w=5, h=8, g=.1):
    for y in range(int(y0), int(y1) - h, dy):
        for x in range(int(x0), int(x1) - w, dx):
            p.box(x, y, x + w, y + h, g if (x * 7 + y * 3) % 5 else 1., None)


def _guy(seed, **have):
    return folk(random.Random(seed), **have)


def times(p, n):
    for x, y, w, h, word, g in ((8, 60, 96, 70, "SONY", 0.), (112, 8, 100, 62, "JVC", 1.), (222, 44, 102, 74, "COKE", 0.), (112, 78, 100, 40, "$1.99", .2), (14, 138, 84, 34, "CATS", 1.), (230, 126, 84, 40, "TKTS", 1.)):
        p.box(x - 8, y - 12, x + w + 8, GROUND, .5)
        p.box(x, y, x + w, y + h, g, 0., 3)
        p.say(word, x + w / 2, y + h / 2 - 17, 24, 1 - round(g))
        for k in range(0, w, 9):
            for yy in (y - 5, y + h + 5):
                if (k // 9 + n) % 2:
                    p.disc(x + k + 4, yy, 2.5, 1., 0., 1)
    p.box(138, 122, 186, GROUND, .8); p.box(142, 128, 182, 146, 0.); p.say("NEWS", 162, 128, 14, 1.)
    front(p, 60, 254, 74, _guy(3), n * .22); front(p, 270, 256, 78, _guy(4), n * .22 + .4)


def empire(p, n):
    for x, h in ((0, 80), (44, 110), (250, 96), (290, 70)):
        p.box(x, GROUND - h, x + 46, GROUND, .7); _windows(p, x + 6, GROUND - h + 8, x + 44, GROUND)
    for w, y in ((120, 196), (96, 150), (72, 96), (52, 74), (34, 62)):
        p.box(MID - w / 2, y, MID + w / 2, GROUND, .9)
    for k in range(-5, 6):
        top = 196 if abs(k) > 4 else 150 if abs(k) > 3 else 98 if abs(k) > 2 else 76
        p.line([(MID + k * 10, top + 4), (MID + k * 10, GROUND)], .15, 3)
    p.poly([(MID - 13, 62), (MID - 8, 34), (MID + 8, 34), (MID + 13, 62)], .6); p.box(MID - 5, 24, MID + 5, 34, 1.); p.line([(MID, 24), (MID, 2)], 0., 3)


def liberty(p, n):
    p.box(0, 196, WIDE, HIGH, .55, None)
    for k in range(9):
        p.arc(k * 42 + 10 * (n % 2), 214 + 8 * (k % 3), 14, 200, 340, 1., 2)
    p.poly([(86, 214), (244, 214), (226, 192), (104, 192)], .75); p.box(122, 148, 208, 196, .85); p.box(130, 156, 200, 164, .5)
    p.poly([(138, 148), (192, 148), (184, 78), (148, 78)], .62)
    for k in range(5):
        p.line([(148 + k * 9, 82), (143 + k * 11, 146)], .1, 2)
    p.limb([(182, 88), (200, 58), (204, 32)], .62, 11); p.box(196, 24, 214, 32, .3); p.poly([(197, 24), (205, 2 + 2 * (n % 2)), (213, 24)], 1.)
    p.limb([(150, 90), (138, 112), (150, 116)], .62, 11); p.poly([(136, 100), (156, 96), (160, 122), (140, 126)], .9)
    for k in range(7):
        a = math.radians(200 + k * 23)
        p.poly([(166 + 14 * math.cos(a - .12), 60 + 14 * math.sin(a - .12)), (166 + 31 * math.cos(a), 60 + 31 * math.sin(a)), (166 + 14 * math.cos(a + .12), 60 + 14 * math.sin(a + .12))], .8, 0., 1)
    head(p, 166, 64, 18, dict(skin=.62, hair="short", dye=.4), "ok"); p.box(148, 46, 184, 54, .8)


def crazy(p, n):
    _wall(p); w = _guy(8, hair="curls", dye=.8, beard=True, top=.3, skirt=False, shades=False, glasses=False, skin=.95)
    j = (0, 5, 0, -5)[n]
    front(p, MID, 250, 196, w, None, ((-42, 86 + j), (40, 100 - j)), "shout", (-.8, .8)[n % 2])
    p.box(MID + 46, 6 - j, MID + 160, 92 - j, 1., 0., 3); p.say("THE END", MID + 103, 14 - j, 24, 0.); p.say("IS NEAR", MID + 103, 38 - j, 24, 0.); p.say("(2 STOPS)", MID + 103, 66 - j, 14, 0.); p.line([(MID + 78, 92 - j), (MID + 78, 130)], .3, 6)
    p.poly([(MID - 24, 48), (MID, 0), (MID + 24, 48)], .8, 0., 3)


def _wall(p, g=.85):
    p.box(0, 0, WIDE, GROUND, g, None)
    for y in range(0, GROUND, 18):
        p.line([(0, y), (WIDE, y)], .55, 1)
        for x in range(18 * (y // 18 % 2), WIDE, 36):
            p.line([(x, y), (x, y + 18)], .55, 1)


def showtime(p, n):
    p.box(0, 0, WIDE, HIGH, .8, None)
    for x in (10, 122, 234):
        p.box(x, 30, x + 92, 104, .1, 0., 3, r=8)
    p.box(0, 180, WIDE, 200, .4); p.line([(0, 14), (WIDE, 14)], 0., 6)
    p.line([(MID, 0), (MID, 250)], 0., 9); p.line([(MID, 0), (MID, 250)], .95, 5)
    a, b = _guy(21, hair="cap", skirt=False, top=1.), _guy(5, hair="afro", skirt=False, top="stripes")
    y = 118 + 6 * (n % 2)                                   # he's straight out from the pole, like a flag
    p.limb([(MID, y - 26), (MID + 34, y)], 1., 10); p.limb([(MID, y + 30), (MID + 34, y + 6)], 1., 10)
    p.box(MID + 30, y - 12, MID + 84, y + 14, 1., 0., 2, r=6); head(p, MID + 22, y - 34, 19, a, "glad")
    p.limb([(MID + 82, y), (MID + 116, y - 6 - 5 * n % 9), (MID + 146, y)], .15, 13); p.limb([(MID + 82, y + 4), (MID + 116, y + 10), (MID + 148, y + 14)], .15, 13); p.oval(MID + 140, y - 8, MID + 162, y + 6, 1.); p.oval(MID + 142, y + 8, MID + 164, y + 22, 1.)
    front(p, 76, 252, 164, b, n * .23, ((-36, 90 + 6 * (n % 2)), (36, 78 - 6 * (n % 2))), "glad", 0, (-1, 1)[n % 2])
    p.bubble("SHOWTIME!", 90, 2, (76, 88), 24)
    p.box(262, 214, 318, 250, .3); p.disc(276, 232, 11, .9); p.disc(304, 232, 11, .9)


def broadway(p, n):
    p.box(0, 0, WIDE, GROUND, .45, None); p.box(26, 0, 304, GROUND, .7)
    for x in (36, 236):
        p.box(x, 10, x + 58, 74, 1.); p.say("CATS" if x < 99 else "LES", x + 29, 12, 18, 0.); p.cairo("2" if x < 99 else "m", x + 29, 52, 2)
    p.poly([(8, 92), (322, 92), (300, 160), (30, 160)], 1., 0., 3); p.say("PHANTOM", MID, 94, 36, 0.); p.say("SOLD OUT \u2019TIL 1991", MID, 134, 14, 0.)
    for k in range(27):
        if (k + n) % 2:
            p.disc(18 + k * 11.3, 92, 4, 1., 0., 1); p.disc(36 + k * 9.9, 162, 4, 1., 0., 1)
    for x in (70, 138, 206):
        p.box(x, 172, x + 56, GROUND, .1); p.box(x + 25, 172, x + 31, GROUND, .9, None)
    for k in range(6):
        front(p, 22 + k * 57, 258, 82, _guy(40 + k), None, None, "ok", .7)


def un(p, n):
    p.box(118, 12, 206, 206, .55, 0., 3)
    for y in range(18, 204, 8):
        p.line([(120, y), (204, y)], .95, 3)
    for k in range(1, 6):
        p.line([(118 + k * 14.7, 14), (118 + k * 14.7, 204)], .2, 1)
    p.poly([(206, 206), (206, 176), (246, 160), (300, 172), (318, 206)], .95); p.disc(262, 166, 12, .8)
    for k in range(12):
        x = 10 + k * 27
        p.line([(x, 250), (x, 178)], 0., 3)
        f = [(x + 2, 180), (x + 13, 180 + 3 * math.sin(n * 1.6 + k)), (x + 23, 180), (x + 23, 195), (x + 13, 195 + 3 * math.sin(n * 1.6 + k)), (x + 2, 195)]
        p.poly(f, (0., 1., .5)[k % 3])
        if k % 3 == 1:
            p.disc(x + 12, 188, 4, 0.)
        elif k % 3 == 0:
            p.box(x + 4, 186, x + 21, 190, 1., None)
    p.box(0, 206, 118, 226, .8)


def cowboy(p, n):
    """He's been in Times Square in all weather, in a hat, boots, his underwear, and a guitar."""
    for x, y, w, g in ((0, 20, 70, .3), (72, 60, 48, .6), (214, 44, 50, .55), (262, 10, 70, .3)):
        p.box(x, y, x + w, GROUND, g); _windows(p, x + 7, y + 8, x + w - 4, GROUND, 14, 16, g=1.)
    x, sk = MID + (0, 2, 0, -2)[n], .93
    for s in (-1, 1):
        p.limb([(x + s * 10, 160), (x + s * 17, 196), (x + s * 18, 222)], sk, 15); p.poly([(x + s * 28, 204), (x + s * 8, 204), (x + s * 8, 250), (x + s * 34, 250), (x + s * 32, 240), (x + s * 27, 236)], 1., 0., 3); p.cairo("8", x + s * 18, 218, 1)
    p.poly([(x - 27, 84), (x + 27, 84), (x + 19, 144), (x - 19, 144)], sk); p.poly([(x - 20, 138), (x + 20, 138), (x + 21, 158), (x + 6, 170), (x - 6, 170), (x - 21, 158)], 1., 0., 3)
    p.limb([(x - 26, 90), (x - 46, 118), (x - 14, 128 + 4 * (n % 2))], sk, 12)
    p.oval(x - 34, 100, x + 6, 150, .6, 0., 3); p.oval(x - 8, 106, x + 26, 144, .6, 0., 3); p.box(x - 10, 110, x + 4, 140, .6, None); p.disc(x - 2, 125, 8, 0.); p.poly([(x + 22, 120), (x + 84, 92), (x + 87, 99), (x + 25, 130)], .2)
    p.limb([(x + 26, 90), (x + 50, 112), (x + 66, 104)], sk, 12); p.disc(x - 14, 128 + 4 * (n % 2), 7, sk); p.disc(x + 66, 103, 7, sk)
    head(p, x, 58, 24, dict(skin=sk, hair="long", dye=.75), "glad")
    p.poly([(x - 20, 44), (x - 17, 14), (x, 21), (x + 17, 14), (x + 20, 44)], 1., 0., 3); p.poly([(x - 48, 30), (x - 26, 42), (x + 26, 42), (x + 48, 30), (x + 34, 52), (x - 34, 52)], 1., 0., 3); p.line([(x - 19, 39), (x + 19, 39)], 0., 4)


def bull(p, n):
    for x, w in ((0, 60), (270, 60)):
        p.box(x, 0, x + w, GROUND, .6)
        for k in range(3):
            p.box(x + 8 + k * 16, 40, x + 18 + k * 16, 200, 1.)
    p.box(60, 0, 270, 200, .85)
    for k in range(6):
        p.box(74 + k * 33, 56, 90 + k * 33, 188, 1.)
    p.poly([(60, 50), (165, 6), (270, 50)], 1., 0., 3); p.box(60, 50, 270, 60, .7)
    g = .35
    p.limb([(110, 180), (104, 216), (96, 240)], g, 17); p.limb([(140, 184), (150, 214), (142, 242)], g, 17); p.limb([(214, 184), (232, 212), (222, 242)], g, 17); p.limb([(196, 184), (194, 216), (206, 240)], g, 17)
    p.oval(92, 132, 190, 202, g, 0., 3); p.oval(160, 118, 246, 204, g, 0., 3); p.oval(110, 136, 220, 198, g, None)
    p.limb([(96, 150), (76, 124), (92, 104), (82, 92)], g, 6); p.oval(222, 142, 272, 196, g, 0., 3); p.oval(244, 170, 280, 198, .5); p.disc(270, 186, 3, 0.); p.disc(248, 160, 4, 1.)
    p.limb([(232, 148), (222, 122), (238, 108)], 1., 7); p.limb([(262, 146), (278, 126), (270, 108)], 1., 7)
    front(p, 48, 256, 110, _guy(33, top="I"), None, ((-20, 60), (34, 74)), "glad", .8)


def park(p, n):
    for x, y, w in ((14, 70, 34), (56, 44, 26), (88, 78, 40), (196, 58, 30), (232, 34, 24), (264, 74, 44)):
        p.box(x, y, x + w, 160, .75); _windows(p, x + 5, y + 6, x + w, 150, 9, 12, 3, 5)
    p.box(0, 150, WIDE, HIGH, .85, None)
    for k in range(9):
        p.disc(k * 42 - 4, 146 + 8 * (k % 2), 26, .5)
    p.oval(20, 190, 310, 276, .6); p.arc(166, 262, 106, 214, 326, 0., 26); p.arc(166, 262, 104, 214, 326, 1., 20)
    for k in range(8):
        a = math.radians(222 + k * 14)
        p.line([(166 + 96 * math.cos(a), 262 + 96 * math.sin(a)), (166 + 108 * math.cos(a), 262 + 108 * math.sin(a))], .3, 2)
    x = 92 + 5 * n
    p.poly([(x - 34, 236), (x + 34, 236), (x + 24, 250), (x - 24, 250)], .3); front(p, x - 10, 252, 56, _guy(12), None); front(p, x + 12, 252, 56, _guy(13, hair="long"), None); p.line([(x - 22, 226), (x - 44, 254)], 0., 3)
    p.cairo("~", 236, 246, 2); p.cairo("^", 296, 150, 3); p.cairo("^", 30, 160, 3)


def coney(p, n):
    p.box(0, 214, WIDE, HIGH, .9, None)
    for k in range(20):
        p.line([(k * 18, 216), (k * 18, HIGH)], .4, 1)
    cx, cy, r = 116, 104, 88
    p.line([(cx, cy), (cx - 54, 216)], 0., 7); p.line([(cx, cy), (cx + 54, 216)], 0., 7); p.disc(cx, cy, r, None, 0., 5); p.disc(cx, cy, r - 14, None, 0., 2); p.disc(cx, cy, 13, 1., 0., 3)
    for k in range(16):
        a = k * math.pi / 8 + n * .1
        p.line([(cx + 13 * math.cos(a), cy + 13 * math.sin(a)), (cx + r * math.cos(a), cy + r * math.sin(a))], 0., 2)
        if k % 2:
            x, y = cx + r * math.cos(a), cy + r * math.sin(a)
            p.box(x - 9, y, x + 9, y + 15, (1., .4)[k // 2 % 2])
    p.line([(274, 216), (262, 40)], .2, 5); p.line([(274, 216), (286, 40)], .2, 5); p.disc(274, 34, 32, None, 0., 3)
    for k in range(9):
        p.line([(264 + k * .6, 56 + k * 18), (285 - k * .6, 66 + k * 18)], .2, 2)
    for k in range(5):
        p.cap(236 + k * 16, 24 + 8 * (k % 2), 252 + k * 16, 48 + 8 * (k % 2), 180, 360, 1., 0., 2)
    p.box(176, 176, 326, 216, 1., 0., 3); p.say("HOT DOGS", 251, 182, 24, 0.); p.limb([(196, 168), (300, 168)], .8, 15); p.limb([(190, 165), (306, 165)], .4, 9); p.line([(196, 164), (216, 168), (236, 162), (256, 168), (276, 162), (298, 166)], 1., 3)


def moma(p, n):
    p.box(0, 0, WIDE, 206, .96, None); p.box(0, 206, WIDE, HIGH, .7, None); p.line([(0, 206), (WIDE, 206)], 0., 2)
    p.box(18, 28, 120, 132, 1., 0., 4)
    for x0, y0, x1, y1, g in ((22, 32, 60, 66, .3), (64, 32, 116, 90, 1.), (22, 70, 60, 128, 1.), (64, 94, 96, 128, .6), (100, 94, 116, 128, .1)):
        p.box(x0, y0, x1, y1, g, 0., 4)
    p.box(136, 40, 226, 118, .25, 0., 4)                     # it's a starry night
    for x, y, r in ((156, 58, 7), (182, 74, 9), (210, 56, 8), (164, 88, 6)):
        p.disc(x, y, r, 1.); p.arc(x, y, r + 4, 20 * n, 200 + 20 * n, 1., 2)
    p.poly([(142, 116), (150, 76), (158, 116)], 0.)
    p.box(242, 28, 316, 132, 1., 0., 4); p.box(258, 46, 300, 118, .8); p.oval(258, 38, 300, 54, .8); p.box(258, 66, 300, 98, 1.); p.say("SOUP", 280, 72, 14, 0.)
    front(p, 80, 256, 132, _guy(61, hair="bun", top=0., pants=0., skirt=False, glasses=True), None, ((-12, 62), (6, 78)), "ok", .4); front(p, 200, 256, 132, _guy(62, hair="fedora", top=0., pants=0., skirt=False), None, None, "ok", -.4)
    p.bubble("My kid could do that", 140, 140, (190, 156), 14, 100)


def met(p, n):
    p.box(6, 30, 324, 190, .85)
    for k in range(3):
        x = 58 + k * 107
        p.box(x - 30, 66, x + 30, 190, .3); p.cap(x - 30, 42, x + 30, 100, 180, 360, .3, 0., 2)
        p.box(x - 24, 74, x + 24, 150, (1., .1, 1.)[k], 0., 2); p.say(("MUMMY", "ARMOR", "MONET")[k], x, 96, 12, (0., 1., 0.)[k])
    for x in (12, 104, 124, 211, 231, 304):
        p.box(x, 48, x + 14, 190, 1.); p.box(x - 3, 40, x + 17, 50, 1.)
    p.box(0, 18, WIDE, 38, 1.)
    for k in range(6):
        p.box(0, 190 + k * 11, WIDE, 201 + k * 11, 1. - .06 * k)
    for k, (x, y) in enumerate(((40, 246), (92, 224), (150, 250), (206, 230), (262, 248), (300, 222))):
        w = _guy(70 + k); front(p, x, y + 8, 62, w | dict(skirt=False), None)


def yankees(p, n):
    p.box(0, 0, WIDE, 96, .5, None)
    for y in range(6, 92, 9):
        for x in range(5 * (y % 2), WIDE, 10):
            p.disc(x + (n * 3 + y) % 3, y, 3.4, (.95, .7, .2, 1.)[(x + y * 3) % 4], None)
    p.box(0, 60, WIDE, 74, 1.)
    for k in range(17):                                     # that white frieze
        p.cap(k * 20, 60, k * 20 + 20, 86, 180, 360, .3, 0., 1)
    p.box(0, 92, WIDE, 128, .15); p.say("408 FT", 60, 96, 24, 1.); p.say("BLEACHERS", 262, 100, 18, 1.); p.box(0, 128, WIDE, HIGH, .85, None)
    p.poly([(MID - 130, 262), (MID, 170), (MID + 130, 262)], .97, .5)
    x = MID
    w = dict(skin=.95, hair="cap", dye=.05, top="stripes", pants=1.)
    p.limb([(x - 8, 190), (x - 20, 222), (x - 16, 250)], 1., 15); p.limb([(x + 10, 190), (x + 26, 220), (x + 22, 250)], 1., 15)
    p.box(x - 21, 126, x + 21, 194, 1., 0., 2, r=8)
    for k in range(-3, 4):
        p.line([(x + k * 6, 128), (x + k * 6, 192)], .1, 1)
    p.disc(x - 1, 156, 13, 1., None); p.say("NY", x, 144, 18, 0.)
    a = (-1.1, -.9, -.4, .6)[n]
    hx, hy = x + 34, 142
    p.line([(hx, hy), (hx + 74 * math.cos(a), hy + 74 * math.sin(a))], 0., 13); p.line([(hx, hy), (hx + 73 * math.cos(a), hy + 73 * math.sin(a))], .7, 8)
    p.limb([(x - 18, 136), (x + 8, 152), (hx, hy + 3)], 1., 11); p.limb([(x + 18, 134), (x + 32, 150), (hx, hy)], 1., 11); p.disc(hx, hy, 8, .95)
    head(p, x + 2, 104, 22, w, "mad", .9)
    if n > 1:
        p.disc(286, 40 - 10 * n + 20, 8, 1.)


SIGHTS = dict(times=("Times Square", times), empire=("Empire State", empire), liberty=("Statue of Liberty", liberty), crazy=("A Crazy Person", crazy), showtime=("Showtime!", showtime), broadway=("A Broadway Show", broadway),
              un=("The U.N.", un), cowboy=("The Naked Cowboy", cowboy), bull=("Wall Street", bull), park=("Central Park", park), coney=("Coney Island", coney), moma=("MoMA", moma), met=("The Met", met), yankees=("The Yankees", yankees))


def scene(p, name, n):
    p.box(0, 0, WIDE, HIGH, .97, None); p.box(0, GROUND, WIDE, HIGH, .8, None); p.line([(0, GROUND), (WIDE, GROUND)], .3, 1)
    SIGHTS[name][1](p, n)
