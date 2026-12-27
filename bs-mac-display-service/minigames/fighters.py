"""Who's in the Street Fight. Each is drawn at x, y, about a hundred dots tall, and looks to the side that f says: 1 is right."""
import math

from minigames.kit import head


def _rat(p, x, y, f):
    p.line([(x - f * 24, y + 40), (x - f * 60, y + 46), (x - f * 72, y + 14)], 0., 6); p.oval(x - 34, y - 26, x + 34, y + 58, .4, 0., 3); p.oval(x - 16, y, x + 20, y + 52, .8, None)
    p.disc(x - f * 14, y - 60, 15, .7, 0., 3); p.disc(x + f * 12, y - 62, 15, .7, 0., 3); p.oval(x - 28, y - 58, x + 28, y - 14, .4, 0., 3); p.poly([(x + f * 12, y - 52), (x + f * 52, y - 28), (x + f * 14, y - 16)], .4); p.disc(x + f * 50, y - 28, 6, 0.)
    p.disc(x + f * 14, y - 42, 6, 1.); p.disc(x + f * 16, y - 42, 2, 0.)
    for k in (-1, 1):
        p.line([(x + f * 40, y - 26), (x + f * 62, y - 26 + k * 10)], 0., 2)


def _pigeon(p, x, y, f):
    p.poly([(x - f * 20, y + 20), (x - f * 66, y + 40), (x - f * 60, y + 54), (x - f * 16, y + 50)], .3); p.oval(x - 36, y - 24, x + 36, y + 56, .7, 0., 3); p.oval(x - f * 34 - 14, y - 6, x - f * 4 + 14, y + 42, .5, 0., 3); p.line([(x - f * 34, y + 18), (x - f * 4, y + 30)], 0., 4)
    p.limb([(x + f * 12, y - 14), (x + f * 10, y - 46)], .2, 26, by=3); p.disc(x + f * 12, y - 56, 19, .3, 0., 3); p.poly([(x + f * 28, y - 62), (x + f * 52, y - 52), (x + f * 28, y - 47)], 1.); p.disc(x + f * 18, y - 60, 6, 1., 0., 2); p.disc(x + f * 19, y - 60, 2, 0.)


def _hotdog(p, x, y, f):
    p.limb([(x - 12, y - 48), (x - 12, y + 44)], .85, 30, by=3); p.limb([(x + 12, y - 48), (x + 12, y + 44)], .85, 30, by=3); p.limb([(x, y - 64), (x, y + 58)], .45, 26, by=3)
    p.line([(x + 9 * math.sin(k * 1.1), y - 20 + k * 6) for k in range(12)], 1., 6); _mug(p, x, y - 46, f)


def _halal(p, x, y, f):
    p.poly([(x - 46, y + 22), (x + 46, y + 22), (x + 36, y + 56), (x - 36, y + 56)], .97, 0., 3); p.say("HALAL", x, y + 28, 18, 0.); p.oval(x - 46, y - 4, x + 46, y + 40, .7, 0., 3); p.oval(x - 34, y - 58, x + 34, y + 20, .95, 0., 3); p.poly([(x - 46, y + 20), (x + 46, y + 20), (x + 36, y + 56), (x - 36, y + 56)], .97, 0., 3); p.say("HALAL", x, y + 26, 18, 0.)
    for k in (-1, 0, 1):
        p.disc(x + k * 10, y - 62 + abs(k) * 3, 8, .2)
    p.poly([(x + f * 30, y - 34), (x + f * 52, y - 26), (x + f * 30, y - 20)], .5); _mug(p, x + f * 6, y - 32, f, False)


def _mug(p, x, y, f, mouth=True):
    """A face for something that hasn't got one."""
    for s in (-1, 1):
        p.oval(x + f * 4 + s * 9 - 6, y - 7, x + f * 4 + s * 9 + 6, y + 7, 1., 0., 2); p.disc(x + f * 7 + s * 9, y, 3, 0., None); p.line([(x + f * 4 + s * 3, y - 6), (x + f * 4 + s * 17, y - 14)], 0., 4)
    if mouth:
        p.box(x + f * 4 - 10, y + 13, x + f * 4 + 10, y + 19, 1., 0., 2)


def _uptown(p, x, y, f):
    p.poly([(x - 30, y - 20), (x + 30, y - 20), (x + 44, y + 58), (x - 44, y + 58)], .85, 0., 3)
    for k in range(18):                                     # it's mink
        p.arc(x - 30 + (k * 23) % 62, y - 12 + (k * 13) % 62, 6, 20, 160, .2, 2)
    head(p, x, y - 44, 26, dict(skin=.97, hair="bob", dye=1., glasses=True), "mad", f * .9)
    for k in range(-3, 4):
        p.disc(x + k * 8, y - 14 + 5 - abs(k) * 2, 5, 1., 0., 2)


def _downtown(p, x, y, f):
    p.poly([(x - 34, y - 20), (x + 34, y - 20), (x + 28, y + 58), (x - 28, y + 58)], .08, 0., 3); p.poly([(x - 8, y - 20), (x + 8, y - 20), (x, y + 30)], 1.)
    for k in range(5):
        p.disc(x - 24 + 0, y - 8 + k * 13, 3, 1., None); p.disc(x + 24, y - 8 + k * 13, 3, 1., None)
    head(p, x, y - 42, 26, dict(skin=.8, hair="mohawk", dye=0.), "mad", f * .9); p.disc(x + f * 20, y - 30, 4, 1., 0., 1)


def _brooklyn(p, x, y, f):
    p.box(x - 40, y - 60, x + 40, y + 58, .7, 0., 3); p.box(x - 46, y - 68, x + 46, y - 56, .85, 0., 3)
    for s in (-1, 1):                                       # two arches
        p.box(x + s * 19 - 11, y + 4, x + s * 19 + 11, y + 58, .1, 0., 2); p.poly([(x + s * 19 - 11, y + 5), (x + s * 19, y - 14), (x + s * 19 + 11, y + 5)], .1, 0., 2)
    for k in range(5):
        p.line([(x - f * 40, y - 56), (x - f * (54 + k * 9), y - 20 + k * 18)], 0., 2)
    _mug(p, x, y - 38, f)


def _queens(p, x, y, f):
    p.poly([(x - 24, y + 40), (x + 24, y + 40), (x + 34, y + 58), (x - 34, y + 58)], .6, 0., 3); p.disc(x, y - 12, 52, .97, 0., 4)
    for r in (18, 36):
        p.oval(x - r, y - 64, x + r, y + 40, None, .3, 2)
    for k in (-26, 0, 26):
        q = math.sqrt(52 ** 2 - k * k)
        p.line([(x - q, y - 12 + k), (x + q, y - 12 + k)], .3, 2)
    p.poly([(x - 40, y - 34), (x - 14, y - 48), (x - 6, y - 26), (x - 22, y - 10), (x - 38, y - 16)], .4); p.poly([(x + 10, y - 2), (x + 34, y - 8), (x + 30, y + 18), (x + 14, y + 24)], .4); p.oval(x - 62, y - 26, x + 62, y + 2, None, 0., 3); _mug(p, x, y - 22, f)


def _empire(p, x, y, f):
    for w, top in ((42, 10), (32, -30), (21, -62)):
        p.box(x - w, y + top, x + w, y + 58, .85, 0., 3)
    for k in range(-3, 4):
        p.line([(x + k * 9, y + 14), (x + k * 9, y + 56)], .1, 3)
    p.poly([(x - 9, y - 62), (x - 5, y - 82), (x + 5, y - 82), (x + 9, y - 62)], .6); p.line([(x, y - 82), (x, y - 104)], 0., 4); _mug(p, x, y - 24, f)


def _chrysler(p, x, y, f):
    p.box(x - 34, y - 8, x + 34, y + 58, .6, 0., 3); p.box(x - 26, y - 46, x + 26, y + 10, .6, 0., 3)
    for k in range(4):
        w = 26 - k * 6
        p.cap(x - w, y - 72 - k * 11, x + w, y - 24 - k * 11, 180, 360, 1., 0., 2)
        for s in (-1, 0, 1):
            p.poly([(x + s * w * .55 - 3, y - 50 - k * 11), (x + s * w * .55 + 3, y - 50 - k * 11), (x + s * w * .5, y - 60 - k * 11)], 0., None)
    p.poly([(x - 4, y - 92), (x + 4, y - 92), (x, y - 118)], 1., 0., 2)
    for k in range(-2, 3):
        p.line([(x + k * 12, y + 14), (x + k * 12, y + 56)], .95, 3)
    _mug(p, x, y - 20, f)


def _bus(p, x, y, f):
    p.box(x - 46, y - 62, x + 46, y + 52, .95, 0., 3, r=8); p.box(x - 40, y - 56, x + 40, y - 38, 0.); p.say("M14", x, y - 58, 18, 1.); p.box(x - 40, y - 32, x + 40, y + 10, .35, 0., 3); p.disc(x - 32, y + 36, 7, 1.); p.disc(x + 32, y + 36, 7, 1.); p.box(x - 18, y + 28, x + 18, y + 42, .2); p.box(x - 46, y + 16, x + 46, y + 23, .1); _mug(p, x, y - 14, f)


def _train(p, x, y, f):
    p.box(x - 42, y - 66, x + 42, y + 54, .75, 0., 3, r=10); p.box(x - 14, y - 56, x + 14, y + 52, .85, 0., 2); p.disc(x - 27, y - 47, 11, 0.); p.say("F", x - 26, y - 57, 18, 1.); p.box(x + 17, y - 56, x + 38, y - 40, 0.); p.box(x - 37, y - 32, x + 37, y + 8, .25, 0., 3, r=4)
    for s in (-1, 1):
        p.disc(x + s * 28, y + 30, 7, 1.)
    p.box(x - 30, y + 44, x + 30, y + 58, .2); _mug(p, x, y - 14, f)


def _cup(p, x, y, f):
    """We are happy to serve you."""
    p.poly([(x - 40, y - 52), (x + 40, y - 52), (x + 28, y + 58), (x - 28, y + 58)], .3, 0., 3); p.poly([(x - 36, y - 18), (x + 36, y - 18), (x + 32, y + 26), (x - 32, y + 26)], 1.); p.box(x - 45, y - 66, x + 45, y - 50, 1., 0., 3, r=4)
    for k in range(-2, 3):
        p.box(x + k * 14 - 5, y - 46, x + k * 14 + 3, y - 38, None, 1., 2); p.box(x + k * 11 - 4, y + 34, x + k * 11 + 3, y + 41, None, 1., 2)
    p.say("SERVE", x, y + 6, 14, 0.); _mug(p, x, y - 6, f, False)


def _can(p, x, y, f):
    p.box(x - 32, y - 58, x + 32, y + 52, .95, 0., 3); p.oval(x - 32, y - 70, x + 32, y - 46, .8, 0., 3); p.oval(x - 10, y - 63, x + 10, y - 53, .3, 0., 2); p.cap(x - 32, y + 40, x + 32, y + 64, 0, 180, .8, 0., 3)
    p.say("diet", x, y - 44, 18, 0.); p.poly([(x - 31, y + 14), (x - 8, y + 6), (x + 10, y + 16), (x + 31, y + 8), (x + 31, y + 40), (x - 31, y + 40)], .2, None); p.say("COKE", x, y + 14, 18, 1.); _mug(p, x, y - 12, f, False)


def _taxi(p, x, y, f):
    """A Checker, as God intended."""
    p.box(x - 25, y - 82, x + 25, y - 62, 1., 0., 3); p.say("TAXI", x + 1, y - 81, 14, 0.)
    p.poly([(x - 30, y - 62), (x + 30, y - 62), (x + 40, y - 14), (x - 40, y - 14)], .35, 0., 3); p.box(x - 50, y - 16, x + 50, y + 44, .85, 0., 3, r=8)
    for k in range(12):
        for r in (0, 1):
            p.box(x - 48 + k * 8, y - 12 + r * 6, x - 41 + k * 8, y - 7 + r * 6, float((k + r) % 2), None)
    for s in (-1, 1):
        p.disc(x + s * 36, y + 16, 10, 1., 0., 3); p.box(x + s * 34 - 9, y + 42, x + s * 34 + 9, y + 58, .1, 0., 2)
    p.box(x - 22, y + 6, x + 22, y + 28, .2, 0., 2)
    for k in range(-2, 3):
        p.line([(x + k * 9, y + 8), (x + k * 9, y + 27)], 1., 3)
    p.box(x - 54, y + 34, x + 54, y + 43, 1., 0., 2, r=4); _mug(p, x, y - 40, f, False)


def _uber(p, x, y, f):
    """Four minutes away."""
    p.poly([(x - 28, y - 66), (x + 28, y - 66), (x + 40, y - 14), (x - 40, y - 14)], .75, 0., 4); p.box(x - 50, y - 16, x + 50, y + 44, .08, 0., 3, r=14)
    for s in (-1, 1):
        p.poly([(x + s * 46, y - 6), (x + s * 20, y + 4), (x + s * 24, y + 10), (x + s * 46, y + 8)], 1., 0., 1); p.box(x + s * 34 - 9, y + 42, x + s * 34 + 9, y + 58, .1, 0., 2)
    p.box(x - 30, y + 14, x + 30, y + 38, 1., 0., 2, r=4); p.say("UBER", x, y + 14, 18, 0.)
    _mug(p, x, y - 42, f, False)
    p.box(x - 27, y - 90, x + 27, y - 68, 1., 0., 2, r=5)                                                             # what one thinks of it
    for k in range(5):
        q = x - 20 + k * 10
        p.poly([(q + (5 if n % 2 == 0 else 2) * math.sin(n * math.pi / 5), y - 79 - (5 if n % 2 == 0 else 2) * math.cos(n * math.pi / 5)) for n in range(10)], 0. if k < 4 else 1., 0., 1)


def _express(p, x, y, f):
    """It doesn't stop for anybody."""
    for k in range(4):
        p.line([(x - f * 48, y - 44 + k * 24), (x - f * (70 + 8 * (k % 2)), y - 44 + k * 24)], 0., 3)
    p.poly([(x - 40, y - 66), (x + 40, y - 66), (x + 48, y - 20), (x + 48, y + 52), (x - 48, y + 52), (x - 48, y - 20)], .95, 0., 3); p.box(x - 34, y - 62, x + 34, y - 42, 0.); p.say("EXPRESS", x, y - 61, 14, 1.)
    p.poly([(x - 38, y - 36), (x + 38, y - 36), (x + 43, y + 8), (x - 43, y + 8)], .3, 0., 3)
    for k in range(3):                                      # it has stripes, so it's fast
        p.poly([(x - 47, y + 16 + k * 9), (x, y + 24 + k * 9), (x + 47, y + 16 + k * 9), (x + 47, y + 20 + k * 9), (x, y + 28 + k * 9), (x - 47, y + 20 + k * 9)], .1, None)
    for s in (-1, 1):
        p.box(x + s * 34 - 8, y + 44, x + s * 34 + 8, y + 50, 1., 0., 2)
    _mug(p, x, y - 16, f)


def _local(p, x, y, f):
    """It'll be along. There are three right behind it."""
    for k in (2, 1):
        p.box(x - f * k * 9 - 42, y - 56 - k * 5, x - f * k * 9 + 42, y + 44, .6, 0., 3, r=6)
    p.poly([(x - 46, y - 56), (x + 42, y - 60), (x + 46, y + 54), (x - 44, y + 52)], .85, 0., 3); p.box(x - 38, y - 54, x + 36, y - 35, 0.); p.say("LOCAL", x, y - 55, 18, 1.); p.poly([(x - 40, y - 30), (x + 38, y - 31), (x + 39, y + 8), (x - 39, y + 10)], .35, 0., 3)
    p.box(x - 26, y + 18, x + 26, y + 32, 1., 0., 2); p.say("STOP", x, y + 16, 14, 0.); p.disc(x - 34, y + 38, 7, 1.); p.disc(x + 34, y + 40, 6, .2)       # one of them's out
    p.line([(x - 6, y - 26), (x + 2, y - 18), (x - 3, y - 12)], 1., 1); p.line([(x - 20, y + 45), (x + 22, y + 43)], 0., 4); _mug(p, x, y - 12, f)


def _yankees(p, x, y, f):
    p.poly([(x - 36, y - 20), (x + 36, y - 20), (x + 30, y + 58), (x - 30, y + 58)], 1., 0., 3)
    for k in range(-3, 4):
        p.line([(x + k * 9.5, y - 18), (x + k * 8.3, y + 56)], .1, 2)
    p.box(x - 16, y - 6, x + 16, y + 22, 1., None); p.say("NY", x, y - 7, 24, 0.); p.box(x - 31, y + 46, x + 31, y + 55, 0.)
    head(p, x, y - 44, 27, dict(skin=.85, hair="cap", dye=.05), "mad", f * .9); p.say("NY", x, y - 74, 14, 1.)


def _mets(p, x, y, f):
    p.poly([(x - 34, y - 12), (x + 34, y - 12), (x + 28, y + 58), (x - 28, y + 58)], .85, 0., 3); p.line([(x, y - 10), (x, y + 56)], .3, 2)
    p.box(x - 29, y + 10, x + 29, y + 32, .85, None); p.say("METS", x, y + 8, 18, 0.); p.line([(x - 26, y + 32), (x + 26, y + 29)], 0., 3); p.box(x - 29, y + 46, x + 29, y + 54, .2)
    p.disc(x, y - 42, 34, 1., 0., 3)
    for s in (-1, 1):                                       # it's a ball. It's had a hard season
        p.arc(x + s * 46, y - 40, 27, 130 if s > 0 else -50, 230 if s > 0 else 50, .2, 2)
        for k in range(-2, 3):
            p.line([(x + s * 21 - s * abs(k), y - 40 + k * 9), (x + s * 27, y - 43 + k * 9)], .2, 2)
    p.cap(x - 29, y - 88, x + 29, y - 36, 180, 360, .3, 0., 3); p.poly([(x, y - 66), (x + f * 46, y - 60), (x + f * 44, y - 54), (x, y - 60)], .3, 0., 2); p.say("M", x, y - 88, 18, 1.); _mug(p, x, y - 40, f)


def _knicks(p, x, y, f):
    """Father Knickerbocker, in shorts."""
    p.poly([(x - 30, y - 14), (x - 14, y - 14), (x, y + 2), (x + 14, y - 14), (x + 30, y - 14), (x + 32, y + 34), (x - 32, y + 34)], .95, 0., 3); p.say("NEW", x, y + 3, 14, 0.); p.say("YORK", x, y + 15, 14, 0.); p.box(x - 34, y + 34, x + 34, y + 58, .3, 0., 3); p.line([(x, y + 36), (x, y + 58)], 1., 2)
    p.disc(x, y - 40, 33, .6, 0., 3); p.line([(x, y - 72), (x, y - 8)], 0., 2); p.arc(x - 40, y - 40, 22, -58, 58, 0., 2); p.arc(x + 40, y - 40, 22, 122, 238, 0., 2)
    p.poly([(x - 44, y - 60), (x - 30, y - 74), (x - 20, y - 94), (x + 20, y - 94), (x + 30, y - 74), (x + 44, y - 60), (x, y - 68)], .05, 1., 1); p.line([(x - 40, y - 62), (x, y - 70), (x + 40, y - 62)], 1., 2); _mug(p, x, y - 40, f)


def _nets(p, x, y, f):
    p.box(x - 48, y - 78, x + 48, y - 8, 1., 0., 3, r=5); p.box(x - 18, y - 74, x + 18, y - 56, None, 0., 2); _mug(p, x, y - 40, f)
    rim, low = 34, 22
    for k in range(7):                                      # the net's most of it
        a, b = x - rim + k * rim / 3, x - low + k * low / 3
        for q in (-1, 1):
            j = min(max(k + 2 * q, 0), 6)
            p.line([(a, y + 2), (x - low + j * low / 3, y + 56)], 0., 2)
    for q in (.35, .7, 1):
        w = rim - (rim - low) * q
        p.line([(x - w, y + 2 + 54 * q), (x + w, y + 2 + 54 * q)], 0., 2)
    p.oval(x - 38, y - 6, x + 38, y + 9, .5, 0., 3); p.oval(x - 30, y - 2, x + 30, y + 5, .1, None)


def _jets(p, x, y, f):
    """Now boarding. Now not boarding."""
    p.poly([(x - 22, y + 4), (x - 66, y + 30), (x - 66, y + 40), (x - 14, y + 26)], .7, 0., 3); p.poly([(x + 22, y + 4), (x + 66, y + 30), (x + 66, y + 40), (x + 14, y + 26)], .7, 0., 3); p.poly([(x - 5, y - 60), (x - 3, y - 96), (x + 7, y - 96), (x + 9, y - 60)], .3, 0., 3)
    for s in (-1, 1):
        p.disc(x + s * 42, y + 38, 12, .9, 0., 3); p.disc(x + s * 42, y + 38, 6, .1, None)
    p.oval(x - 34, y - 72, x + 34, y + 58, .95, 0., 3); p.poly([(x - 28, y - 40), (x - 16, y - 54), (x + 16, y - 54), (x + 28, y - 40), (x + 28, y - 18), (x - 28, y - 18)], .3, 0., 2)
    p.say("JETS", x, y + 10, 18, 0.); p.box(x - 24, y + 36, x + 24, y + 40, .2, None); _mug(p, x, y - 34, f)


def _giants(p, x, y, f):
    """They're from New Jersey, too."""
    p.poly([(x - 52, y - 24), (x - 30, y - 38), (x + 30, y - 38), (x + 52, y - 24), (x + 48, y + 2), (x + 34, y + 2), (x + 32, y + 58), (x - 32, y + 58), (x - 34, y + 2), (x - 48, y + 2)], .25, 0., 3)
    p.say("GIANT", x, y - 8, 18, 1.); p.box(x - 32, y + 24, x + 32, y + 58, .9, 0., 3)
    p.disc(x, y - 62, 32, .15, 0., 3); p.box(x - 4, y - 95, x + 4, y - 70, 1., None)                                       # the helmet
    p.poly([(x + f * -8, y - 72), (x + f * 30, y - 72), (x + f * 32, y - 42), (x + f * 6, y - 38), (x + f * -10, y - 50)], .8, 0., 2); _mug(p, x + f * 7, y - 60, f, False)
    for k in (0, 9):
        p.line([(x - f * 6, y - 48 + k), (x + f * 38, y - 46 + k)], 1., 5); p.line([(x - f * 6, y - 48 + k), (x + f * 38, y - 46 + k)], 0., 2)
    p.line([(x + f * 36, y - 50), (x + f * 36, y - 34)], 0., 3)


def _eastside(p, x, y, f):
    """She has a co-op, and you don't."""
    p.limb([(x - f * 26, y + 26), (x - f * 50, y - 4)], .95, 6); p.disc(x - f * 52, y - 10, 13, 1., 0., 3)
    for a, b, r in ((0, 24, 35), (-22, 40, 18), (22, 40, 18), (0, 44, 20), (-20, 4, 18), (20, 4, 18)):
        p.disc(x + a, y + b, r, 1., 0., 3)
    p.oval(x - 30, y - 4, x + 30, y + 52, 1., None)
    for k in range(9):
        p.arc(x - 26 + k * 23 % 55, y + 6 + k * 17 % 44, 6, 20, 200, .3, 2)
    p.oval(x + f * 2 - 20, y - 60, x + f * 2 + 24, y - 14, .97, 0., 3)
    for s in (-1, 1):
        p.disc(x + s * 27, y - 38, 13, 1., 0., 3); p.disc(x + s * 28, y - 22, 11, 1., 0., 3)
    for a, b in ((-15, -66), (15, -66), (0, -78), (0, -64)):
        p.disc(x + a, y + b, 15, 1., 0., 3)
    p.oval(x - 16, y - 78, x + 16, y - 58, 1., None); p.poly([(x - 12, y - 62), (x, y - 56), (x + 12, y - 62), (x + 12, y - 48), (x, y - 54), (x - 12, y - 48)], .2, 0., 1)                      # a bow
    _mug(p, x, y - 40, f, False); p.disc(x + f * 12, y - 26, 5, 0.); p.line([(x + f * 2, y - 19), (x + f * 16, y - 18)], 0., 2)
    for k in range(-3, 4):
        p.disc(x + k * 8, y - 6 - abs(k) * 2, 5, 1., 0., 2)


def _westside(p, x, y, f):
    """Everything on it. Read the whole Sunday paper."""
    p.box(x - 30, y + 10, x + 30, y + 58, .5, 0., 3); p.poly([(x - 14, y + 10), (x + 14, y + 10), (x + 10, y + 30), (x - 10, y + 30)], .1, 0., 2)                                                     # a turtleneck
    p.disc(x, y - 26, 47, .55, 0., 3)
    p.poly([(x + (31 + 5 * (k % 2)) * math.cos(k * math.pi / 10), y - 26 + (31 + 5 * (k % 2)) * math.sin(k * math.pi / 10)) for k in range(20)], 1., 0., 2); p.disc(x, y - 26, 25, .8, 0., 2)
    for k in range(22):
        a, r = k * 2.4, 39 + 4 * (k % 2)
        q, b = x + r * math.cos(a), y - 26 + r * math.sin(a)
        p.line([(q, b), (q + 3, b + 2)], 0. if k % 3 else 1., 3)
    _mug(p, x, y - 28, f, False)
    for s in (-1, 1):
        p.disc(x + f * 4 + s * 10, y - 28, 10, None, 0., 3)
    p.cap(x + f * 4 - 14, y - 26, x + f * 4 + 14, y - 2, 0, 180, .1, 0., 1)
    p.box(x - f * 24 - 24, y + 20, x - f * 24 + 24, y + 58, 1., 0., 3); p.arc(x - f * 24, y + 21, 13, 180, 360, 0., 3); p.say("LOX", x - f * 24, y + 28, 18, 0.)


def _body(p, x, y, g, wide=34, low=30, top=-18, edge=0.):
    p.poly([(x - wide, y + top), (x + wide, y + top), (x + low, y + 58), (x - low, y + 58)], g, edge, 3)


def _ferry(p, x, y, f):
    """It's free. That's the best that one can say."""
    p.box(x - 20, y - 92, x - 8, y - 70, .3, 0., 2); p.box(x + 8, y - 92, x + 20, y - 70, .3, 0., 2); p.box(x - 34, y - 72, x + 34, y - 50, .8, 0., 3); p.box(x - 44, y - 52, x + 44, y + 14, .6, 0., 3)
    p.poly([(x - 52, y + 12), (x + 52, y + 12), (x + 36, y + 58), (x - 36, y + 58)], .4, 0., 3)
    for k in range(-2, 3):
        p.box(x + k * 13 - 4, y - 66, x + k * 13 + 4, y - 57, .05, None)
    p.say("FERRY", x, y + 26, 18, 1.); _mug(p, x, y - 26, f)


def _everyone(p, x, y, f):
    """The other four."""
    _body(p, x, y, .35, 44, 40, 4)
    for a, b, r, w in ((-26, -52, 19, dict(skin=.95, hair="fedora", dye=.1, beard=True)), (24, -56, 19, dict(skin=.4, hair="afro", dye=0.)), (0, -28, 20, dict(skin=.7, hair="scarf", dye=.8, glasses=True)), (-32, -6, 18, dict(skin=.5, hair="beanie", dye=.2)), (32, -8, 18, dict(skin=1., hair="bun", dye=.9)), (2, 20, 18, dict(skin=.85, hair="cap", dye=0., beard=True))):
        head(p, x + a, y + b, r, w, "mad", f * .9)


def _biggie(p, x, y, f):
    _body(p, x, y, .85, 48, 44)
    for k in range(5):                                      # the sweater
        q = y - 10 + k * 13
        p.line([(x - 42 + n * 7, q + 6 * (n % 2)) for n in range(13)], (0., .4)[k % 2], 4)
    head(p, x, y - 42, 30, dict(skin=.35, hair="short", dye=0., shades=True), "mad", f * .9)
    p.poly([(x - 24, y - 62), (x - 30, y - 88), (x - 14, y - 74), (x + 2, y - 94), (x + 14, y - 74), (x + 32, y - 86), (x + 25, y - 60)], 1., 0., 3)
    for a, b in ((-30, -89), (2, -95), (32, -87)):
        p.disc(x + a, y + b, 4, .6, 0., 1)


def _jayz(p, x, y, f):
    _body(p, x, y, .12); p.arc(x, y - 18, 25, 10, 170, 1., 5); p.disc(x, y + 10, 10, 1., 0., 2)
    head(p, x, y - 44, 26, dict(skin=.45, hair="cap", dye=.05, beard=True), "mad", f * .9); p.poly([(x - 9, y + 36), (x, y + 26), (x + 9, y + 36), (x, y + 50)], 1., 0., 2)                      # a diamond


def _classical(p, x, y, f):
    """Two hundred years and it's still in tune."""
    p.oval(x - 34, y - 34, x + 34, y + 22, .5, 0., 3); p.oval(x - 42, y - 4, x + 42, y + 58, .5, 0., 3); p.oval(x - 30, y - 28, x + 30, y + 50, .5, None)
    for s in (-1, 1):
        p.arc(x + s * 25, y + 26, 9, 90 if s < 0 else -90, 270 if s < 0 else 90, 0., 3)
    for k in (-6, -2, 2, 6):
        p.line([(x + k, y - 20), (x + k, y + 46)], 1., 1)
    p.box(x - 10, y + 42, x + 10, y + 47, 0.)
    p.disc(x, y - 52, 22, .95, 0., 3)
    for s in (-1, 1):                                       # powdered
        for k in range(4):
            p.disc(x + s * (24 - (k == 0) * 6), y - 68 + k * 13, 9, 1., 0., 2)
    for k in (-1, 0, 1):
        p.disc(x + k * 13, y - 76, 10, 1., 0., 2)
    _mug(p, x, y - 54, f)


def _punk(p, x, y, f):
    """Three chords, and one of them's wrong."""
    for k in range(-3, 4):
        p.poly([(x + k * 9 - 6, y - 52), (x + k * 11, y - 90 + abs(k) * 5), (x + k * 9 + 6, y - 52)], .1, 1., 1)
    p.box(x - 44, y - 54, x + 44, y + 58, .1, 0., 3); p.box(x - 38, y - 48, x + 38, y - 34, .8, 0., 2)
    for k in range(5):
        p.disc(x - 28 + k * 14, y - 41, 4, 0.)
    p.box(x - 38, y - 28, x + 38, y + 52, .4, 1., 2); _mug(p, x, y - 10, f); p.poly([(x - 34, y + 26), (x + 30, y + 20), (x + 32, y + 42), (x - 32, y + 48)], 1., 0., 2); p.say("NO!", x, y + 21, 24, 0.)
    p.line([(x - f * 34, y - 4), (x - f * 26, y + 10)], 1., 3); p.disc(x - f * 26, y + 12, 3, 1., 0., 1)


def _ballet(p, x, y, f):
    p.oval(x - 58, y + 16, x + 58, y + 46, 1., 0., 3)
    for k in range(-5, 6):
        p.line([(x + k * 4, y + 20), (x + k * 10, y + 42 - abs(k))], .4, 1)
    p.poly([(x - 19, y - 18), (x + 19, y - 18), (x + 13, y + 24), (x - 13, y + 24)], .8, 0., 3); p.limb([(x, y - 14), (x, y - 26)], .9, 9); head(p, x, y - 50, 23, dict(skin=.9, hair="bun", dye=.1), "mad", f * .9)
    p.poly([(x - 12, y - 70), (x - 14, y - 84), (x - 5, y - 77), (x, y - 90), (x + 5, y - 77), (x + 14, y - 84), (x + 12, y - 70)], 1., 0., 2)


def _breaker(p, x, y, f):
    _body(p, x, y, .25)
    for s in (-1, 1):                                       # three stripes
        for k in range(3):
            p.line([(x + s * (31 - k * 5), y - 14), (x + s * (27 - k * 5), y + 56)], 1., 2)
    p.line([(x, y - 16), (x, y + 56)], 1., 2); head(p, x, y - 44, 26, dict(skin=.5, hair="cap", dye=.9, shades=True), "mad", f * .9)
    p.box(x - f * 30 - 26, y + 24, x - f * 30 + 26, y + 58, .15, 0., 3, r=4)
    for s in (-1, 1):
        p.disc(x - f * 30 + s * 13, y + 44, 9, 1., 0., 2); p.disc(x - f * 30 + s * 13, y + 44, 3, 0.)


def _central(p, x, y, f):
    """843 acres, as seen from above."""
    p.box(x - 36, y - 92, x + 36, y + 58, .6, 0., 4); p.oval(x - 26, y - 84, x + 24, y - 58, .97, 0., 2); p.poly([(x - 28, y + 22), (x - 6, y + 14), (x + 14, y + 24), (x + 26, y + 18), (x + 18, y + 34), (x - 18, y + 32)], .97, 0., 2)
    p.line([(x - 34, y + 6), (x - 10, y + 10), (x + 34, y - 2)], 1., 3); p.line([(x - 34, y + 48), (x, y + 42), (x + 34, y + 50)], 1., 3)
    for a, b in ((-24, -4), (24, 8), (-22, 46), (22, 42)):
        p.cairo("L", x + a, y + b, 1)
    _mug(p, x, y - 32, f)


def _prospect(p, x, y, f):
    """The same man made it, and he liked this one better."""
    p.poly([(x - 18, y - 80), (x + 20, y - 70), (x + 46, y - 20), (x + 40, y + 34), (x + 8, y + 58), (x - 34, y + 50), (x - 46, y + 4), (x - 38, y - 48)], .6, 0., 4); p.poly([(x - 30, y + 26), (x - 4, y + 32), (x + 12, y + 20), (x + 32, y + 24), (x + 12, y + 46), (x - 20, y + 44)], .97, 0., 2)
    p.oval(x - 12, y - 74, x + 14, y - 52, .8, None)
    for a, b in ((-30, -36), (32, -26), (-34, 10), (32, 6), (-14, 18)):
        p.cairo("^", x + a, y + b, 1)
    p.poly([(x + 14, y - 92), (x + 24, y - 80), (x + 14, y - 66), (x + 4, y - 80)], 1., 0., 2); p.line([(x + 14, y - 66), (x + 22, y - 56), (x + 14, y - 48)], 0., 2); _mug(p, x, y - 28, f)


def _italy(p, x, y, f):
    """With gravy."""
    p.poly([(x - 48, y - 2), (x + 48, y - 2), (x + 30, y + 36), (x - 30, y + 36)], 1., 0., 3); p.box(x - 42, y + 34, x + 42, y + 58, 1., 0., 3)
    for k in range(14):
        for r in range(4):
            if (k + r) % 2:
                p.box(x - 41 + k * 6, y + 35 + r * 6, x - 36 + k * 6, y + 40 + r * 6, .1, None)
    p.oval(x - 44, y - 42, x + 44, y + 14, .85, 0., 3)
    for k in range(9):
        p.arc(x - 28 + k * 7, y - 16 + 9 * (k % 3 - 1), 13, k * 40, k * 40 + 190, 0., 2)
    p.disc(x - 18, y - 46, 14, .35, 0., 3); p.disc(x + 18, y - 48, 15, .35, 0., 3); p.disc(x, y - 60, 15, .35, 0., 3); p.oval(x - 26, y - 34, x + 34, y + 6, .97, 0., 2); _mug(p, x, y - 18, f)


def _chinatown(p, x, y, f):
    for a, b in ((14, 30), (22, 40)):
        p.line([(x - f * a, y - 46), (x - f * b, y - 104)], .3, 4)
    for k in range(7):
        p.arc(x - 24 + k * 8, y - 50, 10, 170, 380, 0., 6); p.arc(x - 24 + k * 8, y - 50, 10, 170, 380, 1., 2)
    p.poly([(x - 46, y - 46), (x + 46, y - 46), (x + 32, y + 58), (x - 32, y + 58)], 1., 0., 3); p.poly([(x - 46, y - 46), (x - 30, y - 58), (x + 30, y - 58), (x + 46, y - 46)], None, 0., 2)
    p.arc(x, y - 44, 44, 200, 340, 0., 2); _mug(p, x, y - 26, f)
    for w, b in ((9, 18), (15, 27), (21, 36)):              # there's always a pagoda
        p.poly([(x - w - 5, y + b), (x, y + b - 9), (x + w + 5, y + b)], 0., None); p.box(x - w + 4, y + b, x + w - 4, y + b + 5, .3, None)
    p.box(x - 16, y + 41, x + 16, y + 50, .3, None)


def _bodegacat(p, x, y, f):
    """Head of loss prevention."""
    p.limb([(x - f * 26, y + 48), (x - f * 56, y + 34), (x - f * 50, y - 4)], .6, 10); p.oval(x - 38, y - 26, x + 38, y + 60, .6, 0., 3); p.oval(x - 18, y - 2, x + 18, y + 54, 1., None)
    for k in range(3):
        for s in (-1, 1):
            p.line([(x + s * 35, y + 4 + k * 14), (x + s * 22, y + 8 + k * 14)], .1, 4)
    for s in (-1, 1):
        p.poly([(x + s * 32, y - 48), (x + s * 30, y - 86), (x + s * 6, y - 66)], .6, 0., 3)
    p.oval(x - 36, y - 74, x + 36, y - 16, .6, 0., 3)
    for k in (-8, 0, 8):
        p.line([(x + k, y - 72), (x + k, y - 60)], .1, 4)
    _mug(p, x, y - 48, f, False); p.oval(x + f * 4 - 13, y - 38, x + f * 4 + 13, y - 20, 1., 0., 1); p.poly([(x + f * 4 - 4, y - 36), (x + f * 4 + 4, y - 36), (x + f * 4, y - 31)], 0., None)
    for s in (-1, 1):
        for k in (-1, 1):
            p.line([(x + f * 4 + s * 12, y - 29 + k), (x + f * 4 + s * 42, y - 30 + k * 7)], 0., 2)


def _inspector(p, x, y, f):
    _body(p, x, y, .95); p.poly([(x - 4, y - 18), (x + 4, y - 18), (x + 6, y + 24), (x, y + 32), (x - 6, y + 24)], .1, 0., 1); head(p, x, y - 44, 26, dict(skin=.92, hair="side", dye=.2, glasses=True), "mad", f * .9)
    a = x - f * 28
    p.box(a - 21, y + 4, a + 21, y + 58, .5, 0., 3); p.box(a - 16, y + 12, a + 16, y + 54, 1., 0., 1); p.box(a - 8, y, a + 8, y + 9, .2, 0., 2); p.say("C", a, y + 11, 36, 0.)


def _katz(p, x, y, f):
    """She'll have what it's having."""
    p.poly([(x - 44, y - 30), (x - 34, y - 62), (x + 34, y - 62), (x + 44, y - 30)], .8, 0., 3); p.poly([(x - 44, y + 38), (x + 44, y + 38), (x + 38, y + 58), (x - 38, y + 58)], .8, 0., 3)
    for k in range(6):                                      # four inches of pastrami
        a = 4 * math.sin(k * 2.2)
        p.limb([(x - 38 + a, y - 24 + k * 11), (x - 10 + a, y - 27 + k * 11), (x + 14 + a, y - 21 + k * 11), (x + 38 + a, y - 25 + k * 11)], (.45, .6, .35)[k % 3], 9, by=2)
    p.line([(x - f * 14, y - 62), (x - f * 14, y - 92)], 0., 3); p.disc(x - f * 14, y - 84, 9, .5, 0., 2); p.disc(x - f * 14, y - 84, 3, 0.); p.oval(x - 26, y - 48, x + 34, y - 2, .8, 0., 2); _mug(p, x, y - 30, f)


def _russ(p, x, y, f):
    """Whitefish. Since 1914."""
    p.poly([(x - 8, y + 34), (x + 8, y + 34), (x + 34, y + 60), (x, y + 50), (x - 34, y + 60)], .6, 0., 3); p.poly([(x - 28, y - 14), (x - 54, y + 8), (x - 26, y + 14)], .6, 0., 3); p.poly([(x + 28, y - 14), (x + 54, y + 8), (x + 26, y + 14)], .6, 0., 3)
    p.oval(x - 33, y - 88, x + 33, y + 46, .9, 0., 3)
    for r in range(5):
        for k in range(-2, 3):
            if abs(k) * 9 + r * 3 < 26:
                p.arc(x + k * 11 + 5 * (r % 2), y - 14 + r * 12, 6, 20, 160, .3, 2)
    p.arc(x, y - 50, 32, 40, 140, 0., 3); _mug(p, x, y - 58, f, False); p.oval(x + f * 4 - 9, y - 46, x + f * 4 + 9, y - 34, .1, 0., 2)
    p.box(x - 30, y + 14, x + 30, y + 32, 1., 0., 2); p.say("1914", x, y + 12, 18, 0.)


def _pie(p, x, y, dye):
    p.poly([(x - 48, y - 46), (x + 48, y - 46), (x + 4, y + 60), (x - 4, y + 60)], .9, 0., 3); p.limb([(x - 46, y - 50), (x + 46, y - 50)], dye, 15, by=3)


def _scarrs(p, x, y, f):
    """He mills his own flour."""
    _pie(p, x, y, .4)
    for a, b in ((-26, -32), (28, -30), (0, 12), (14, 26), (-12, 30)):
        p.disc(x + a, y + b, 8, .3, 0., 2); p.arc(x + a, y + b, 5, 30, 150, 1., 1)
    p.disc(x, y - 78, 22, .05, 0., 3); p.disc(x - 24, y - 66, 13, .05, 0., 3); p.disc(x + 24, y - 66, 13, .05, 0., 3); p.limb([(x - 46, y - 50), (x + 46, y - 50)], .4, 15, by=3); _mug(p, x, y - 22, f)


def _joes(p, x, y, f):
    """Plain. Folded."""
    _pie(p, x, y, .65)
    for a, b in ((-22, -30), (26, -26), (2, 14), (-6, 34)):
        p.oval(x + a - 10, y + b - 5, x + a + 10, y + b + 5, 1., .5, 1)
    p.poly([(x - 30, y - 58), (x + 30, y - 58), (x + 20, y - 84), (x - 20, y - 84)], 1., 0., 3); p.box(x - 32, y - 66, x + 32, y - 57, 1., 0., 2); p.say("JOE", x, y - 86, 18, 0.); _mug(p, x, y - 22, f)
    for k in range(3):
        p.disc(x + 7 - k * 2, y + 48 + k * 9, 3, .5, 0., 1)                                                                # grease


def _transplant(p, x, y, f):
    """In from Ohio. Needs light."""
    for k in range(-4, 5):
        a = k * .36
        p.limb([(x, y - 4), (x + 34 * math.sin(a), y - 14 - 34 * math.cos(a)), (x + 58 * math.sin(a * 1.2), y - 8 - 66 * math.cos(a * 1.35))], .5, 8)
    p.disc(x, y - 36, 29, .75, 0., 3); _mug(p, x, y - 40, f); p.poly([(x - 36, y + 2), (x + 36, y + 2), (x + 26, y + 58), (x - 26, y + 58)], 1., 0., 3); p.box(x - 41, y - 6, x + 41, y + 8, 1., 0., 3)
    p.say("I", x - 18, y + 15, 24, 0., .5, "New York"); p.disc(x - 5, y + 27, 5, 0.); p.disc(x + 4, y + 27, 5, 0.); p.poly([(x - 10, y + 29), (x + 9, y + 29), (x, y + 39)], 0., None); p.say("NY", x, y + 37, 18, 0., .5, "New York")


def _locals(p, x, y, f):
    """Since before you were born. He'll tell you."""
    _body(p, x, y, .92, 40, 40); p.poly([(x - 24, y - 20), (x - 14, y - 20), (x, y + 6), (x + 14, y - 20), (x + 24, y - 20), (x + 38, y - 14), (x + 40, y + 34), (x - 40, y + 34), (x - 38, y - 14)], 1., 0., 2); p.box(x - 40, y + 34, x + 40, y + 58, .3, 0., 3)
    for k in range(-3, 4):
        p.line([(x + k * 10, y + 10), (x + k * 10, y + 32)], .6, 1)
    head(p, x, y - 44, 27, dict(skin=.88, hair="fedora", dye=.25, beard=False), "mad", f * .9); p.limb([(x + f * 8, y - 28), (x + f * 32, y - 24)], .4, 5); p.disc(x + f * 34, y - 24, 4, 1., 0., 1)
    p.arc(x + f * 36, y - 44, 7, 60, 260, .3, 2); p.arc(x + f * 40, y - 56, 7, 240, 440, .3, 2)


def _bag(p, x, y, g):
    p.poly([(x - 16, y - 34), (x + 16, y - 34), (x + 24, y - 20), (x - 24, y - 20)], g, 0., 3); p.oval(x - 46, y - 26, x + 46, y + 62, g, 0., 3)


def _oldmoney(p, x, y, f):
    """It summers."""
    _bag(p, x, y, .8); p.box(x - 34, y - 46, x + 34, y - 37, .08, 0., 2); p.box(x - 22, y - 98, x + 22, y - 44, .08, 0., 3); p.box(x - 21, y - 56, x + 21, y - 49, .7, None)
    _mug(p, x, y, f, False); p.disc(x + f * 13, y, 11, None, 0., 3); p.line([(x + f * 22, y + 6), (x + f * 30, y + 30)], 0., 1)
    for s in (-1, 1):
        p.poly([(x + f * 4, y + 13), (x + f * 4 + s * 24, y + 10), (x + f * 4 + s * 14, y + 21)], 1., 0., 2)
    p.say("1870", x, y + 28, 24, 0.)
    for k in range(3):                                      # it hasn't been touched
        p.arc(x - f * 46, y - 22, 9 + k * 8, 0 if f > 0 else 90, 90 if f > 0 else 180, 0., 1)


def _newmoney(p, x, y, f):
    """A roll of it."""
    p.box(x - 36, y - 60, x + 36, y + 50, .85, 0., 3); p.oval(x - 36, y + 36, x + 36, y + 62, .85, 0., 3); p.box(x - 34, y + 32, x + 34, y + 50, .85, None); p.oval(x - 36, y - 74, x + 36, y - 46, 1., 0., 3)
    for r in (26, 16, 7):
        p.oval(x - r, y - 60 - r * .37, x + r, y - 60 + r * .37, None, 0., 2)
    p.box(x - 40, y + 6, x + 40, y + 16, .3, 0., 2); p.say("$$$", x, y + 23, 24, 0.)
    for s in (-1, 1):
        p.box(x + f * 4 + s * 14 - 12, y - 36, x + f * 4 + s * 14 + 12, y - 20, 0., 1., 1, r=4)
    p.line([(x - 34, y - 30), (x + 34, y - 30)], 0., 4); p.box(x + f * 4 - 11, y - 10, x + f * 4 + 11, y - 2, 1., 0., 2)
    for k in range(3):
        p.line([(x + f * 4 - 4 + k * 5, y - 9), (x + f * 4 - 4 + k * 5, y - 3)], 0., 1)


def _trust(p, x, y, f):
    """Daddy filled it."""
    p.arc(x - f * 50, y + 14, 8, 0, 330, 0., 4); p.oval(x - 46, y - 26, x + 46, y + 56, .9, 0., 3); p.box(x - 14, y - 30, x + 14, y - 24, 0.); p.disc(x + f * 4, y - 44, 13, 1., 0., 3); p.say("$", x + f * 4, y - 60, 24, 0.)
    for s in (-1, 1):
        p.poly([(x + s * 40, y - 6), (x + s * 40, y - 34), (x + s * 18, y - 22)], .7, 0., 3)
    _mug(p, x, y + 4, f, False); p.oval(x + f * 8 - 17, y + 14, x + f * 8 + 17, y + 36, .75, 0., 3)
    for s in (-1, 1):
        p.disc(x + f * 8 + s * 6, y + 25, 3, 0.)
    p.arc(x + f * 4, y + 32, 14, 40, 140, 0., 2); p.cap(x - 26, y - 62, x + 26, y - 4, 180, 360, .3, 0., 3); p.box(x - 28, y - 36, x + 28, y - 26, .6, 0., 2); p.disc(x, y - 65, 6, 1., 0., 2)


def _models(p, x, y, f):
    """She had a grape."""
    p.poly([(x - 19, y - 40), (x + 19, y - 40), (x + 11, y - 6), (x + 21, y + 58), (x - 21, y + 58), (x - 11, y - 6)], .1, 0., 3); p.limb([(x, y - 38), (x, y - 56)], .9, 8); head(p, x, y - 78, 21, dict(skin=.93, hair="long", dye=.75, shades=True), "ok", f * .9)
    p.box(x - 14, y - 10, x + 14, y - 2, 1., 0., 2); p.limb([(x - 18, y - 36), (x - 30, y - 12)], .1, 6) if f > 0 else p.limb([(x + 18, y - 36), (x + 30, y - 12)], .1, 6)


def _landlord(p, x, y, f):
    """He'll send somebody Tuesday."""
    _body(p, x, y, .3, 46, 44); p.poly([(x - 14, y - 18), (x + 14, y - 18), (x, y + 22)], 1., 0., 2); p.poly([(x - 4, y - 14), (x + 4, y - 14), (x + 3, y + 12), (x - 3, y + 12)], 0.)
    head(p, x, y - 44, 28, dict(skin=.95, hair="bald", dye=.3), "mad", f * .9); p.limb([(x + f * 10, y - 27), (x + f * 34, y - 22)], .3, 7); p.disc(x + f * 36, y - 22, 5, 1., 0., 2)
    p.disc(x - f * 28, y + 28, 10, None, 1., 3)
    for k in range(3):
        a = 1.1 + k * .5
        p.line([(x - f * 28 + 9 * math.cos(a), y + 28 + 9 * math.sin(a)), (x - f * 28 + 26 * math.cos(a), y + 28 + 26 * math.sin(a))], 1., 3)


def _tenant(p, x, y, f):
    """No heat since Tuesday."""
    _body(p, x, y, .6, 44, 46)
    for k in range(3):
        p.line([(x - 42, y + 4 + k * 18), (x + 42, y + 4 + k * 18)], 0., 2)
    head(p, x, y - 46, 26, dict(skin=.75, hair="beanie", dye=.2), "mad", f * .9); p.limb([(x - 26, y - 20), (x, y - 13), (x + 26, y - 20)], .95, 12); p.box(x - f * 22 - 8, y - 14, x - f * 22 + 8, y + 26, .95, 0., 3)
    for a, b in ((-40, -62), (42, -74), (-34, -86), (38, -38)):                                                        # that's in the kitchen
        for k in range(3):
            q = k * math.pi / 3
            p.line([(x + a - 6 * math.cos(q), y + b - 6 * math.sin(q)), (x + a + 6 * math.cos(q), y + b + 6 * math.sin(q))], 0., 1)


def _garbage(p, x, y, f):
    """It goes out Thursday."""
    p.poly([(x - 10, y - 46), (x - 26, y - 74), (x - 6, y - 64), (x + 4, y - 80), (x + 10, y - 62), (x + 28, y - 70), (x + 10, y - 46)], .15, 1., 1); p.poly([(x - 14, y - 48), (x + 14, y - 48), (x + 40, y - 18), (x + 48, y + 26), (x + 38, y + 58), (x - 38, y + 58), (x - 48, y + 26), (x - 40, y - 18)], .12, 0., 3)
    for a, b in ((-30, 14), (-22, 38), (26, 40), (32, 0)):
        p.line([(x + a, y + b), (x + a * .8, y + b + 12)], .9, 2)
    p.box(x - 15, y - 52, x + 15, y - 44, 1., 0., 2); _mug(p, x, y - 8, f)
    for k, (a, b) in enumerate(((-40, -48), (38, -56), (46, -30))):
        p.disc(x + a, y + b, 3, 0.); p.line([(x + a - 5, y + b - 5), (x + a, y + b), (x + a + 5, y + b - 5)], 0., 1)


def _trashcan(p, x, y, f):
    """Never where one is."""
    p.poly([(x - 40, y - 44), (x + 40, y - 44), (x + 30, y + 58), (x - 30, y + 58)], .9, 0., 3)
    for k in range(-4, 5):
        p.line([(x + k * 9, y - 42), (x + k * 6 + 14, y + 56)], .2, 2); p.line([(x + k * 9, y - 42), (x + k * 6 - 14, y + 56)], .2, 2)
    p.box(x - 45, y - 52, x + 45, y - 40, .5, 0., 3, r=5); p.box(x - 31, y + 50, x + 31, y + 60, .5, 0., 2); p.oval(x - 28, y - 32, x + 34, y + 12, .95, 0., 3); _mug(p, x, y - 14, f)
    p.poly([(x - 20, y - 52), (x - 32, y - 78), (x - 8, y - 70), (x - 4, y - 52)], 1., 0., 2); p.poly([(x + 6, y - 52), (x + 8, y - 76), (x + 28, y - 76), (x + 28, y - 52)], .3, 0., 2); p.box(x + 5, y - 80, x + 31, y - 74, 1., 0., 2)


def _sweeper(p, x, y, f):
    """Tuesdays and Fridays, 8 to 9:30."""
    p.box(x - 14, y - 90, x + 14, y - 76, 1., 0., 3, r=6); p.box(x - 46, y - 76, x + 46, y + 34, 1., 0., 3, r=6); p.box(x - 40, y - 70, x + 40, y - 20, .3, 0., 3); p.box(x - 44, y - 12, x + 44, y + 8, .1, None); p.say("SWEEP", x, y - 13, 18, 1.)
    for s in (-1, 1):
        p.disc(x + s * 36, y + 20, 6, 1., 0., 2)
        for k in range(12):
            a = k * math.pi / 6
            p.line([(x + s * 28, y + 42), (x + s * 28 + 24 * math.cos(a), y + 42 + 17 * math.sin(a))], (0., .6)[k % 2], 4)
        p.disc(x + s * 28, y + 42, 8, .8, 0., 3)
    _mug(p, x, y - 48, f)


def _car(p, x, y, f):
    """It was only for a minute."""
    p.poly([(x - 28, y - 58), (x + 28, y - 58), (x + 38, y - 14), (x - 38, y - 14)], .4, 0., 3); p.box(x - 48, y - 16, x + 48, y + 42, .6, 0., 3, r=8); p.box(x - 52, y + 28, x + 52, y + 40, .9, 0., 2, r=4)
    for s in (-1, 1):
        p.box(x + s * 36 - 10, y + 2, x + s * 36 + 10, y + 18, 1., 0., 3); p.box(x + s * 34 - 9, y + 40, x + s * 34 + 9, y + 58, .1, 0., 2)
    p.box(x - 22, y + 4, x + 22, y + 20, .1, 0., 2); _mug(p, x, y - 38, f, False); p.line([(x - 40, y - 8), (x + 10, y - 4)], .2, 2)
    p.box(x - f * 22 - 17, y - 38, x - f * 22 + 17, y - 16, 1., 0., 2); p.say("$65", x - f * 22 + 1, y - 37, 14, 0.)
    p.poly([(x - f * 48, y + 38), (x - f * 20, y + 38), (x - f * 20, y + 58), (x - f * 48, y + 58)], 1., 0., 3); p.disc(x - f * 34, y + 48, 6, .2)      # and the boot


def _doorman(p, x, y, f):
    """He knows what you did."""
    _body(p, x, y, .25, 38, 40)
    for s in (-1, 1):
        p.box(x + s * 32 - 11, y - 24, x + s * 32 + 11, y - 15, 1., 0., 2)
        for k in range(5):
            p.disc(x + s * 13, y - 6 + k * 13, 4, 1., 0., 1)
        for k in range(4):
            p.line([(x + s * 32 - 8 + k * 5, y - 15), (x + s * 32 - 8 + k * 5, y - 8)], 1., 2)
    head(p, x, y - 44, 26, dict(skin=.7, hair="bald", dye=.9, beard=False), "mad", f * .9)
    p.poly([(x - 30, y - 80), (x + 30, y - 80), (x + 25, y - 62), (x - 25, y - 62)], .25, 0., 3); p.box(x - 25, y - 66, x + 25, y - 58, 1., 0., 2); p.poly([(x + f * -16, y - 58), (x + f * 32, y - 58), (x + f * 34, y - 52), (x + f * -10, y - 53)], 0.); p.disc(x, y - 71, 5, 1., 0., 1)
    for s in (-1, 1):                                       # that's a mustache
        p.poly([(x + f * 4, y - 34), (x + f * 4 + s * 16, y - 29), (x + f * 4 + s * 3, y - 27)], .1, None)


def _delivery(p, x, y, f):
    """Who's there? It's him. Buzz him up."""
    a = x - f * 34
    p.box(a - 26, y - 44, a + 26, y + 18, .95, 0., 4, r=4); p.line([(a - 24, y - 30), (a + 24, y - 30)], 0., 2); _body(p, x, y, .55, 32, 28)
    for s in (-1, 1):
        p.line([(x + s * 18, y - 18), (x + s * 16, y + 20)], .05, 5)
    head(p, x, y - 44, 26, dict(skin=.65, hair="short", dye=0.), "mad", f * .9); p.cap(x - 30, y - 82, x + 30, y - 26, 180, 360, .95, 0., 3); p.box(x - 31, y - 57, x + 31, y - 52, .95, 0., 2)
    for k in (-14, 0, 14):
        p.limb([(x + k, y - 74 + abs(k) * .3), (x + k * 1.2, y - 62)], .1, 3, by=0)
    p.line([(x - 23, y - 52), (x - 10, y - 20), (x + 10, y - 20), (x + 23, y - 52)], 0., 2); p.box(x - 31, y + 25, x + 31, y + 43, 1., 0., 2); p.say("THANKS", x, y + 26, 12, 0.)


def _times(p, x, y, f):
    """All of it. Every word."""
    p.poly([(x - 42, y - 70), (x + 38, y - 76), (x + 46, y + 52), (x - 38, y + 58)], .75, 0., 3); p.poly([(x - 46, y - 74), (x + 40, y - 74), (x + 40, y + 56), (x - 46, y + 56)], 1., 0., 3)
    p.say("The Times", x - 3, y - 73, 14, 0., .5, "New York"); p.line([(x - 40, y - 54), (x + 35, y - 54)], 0., 2)
    for c in range(3):
        for k in range(17):
            if k > 6:
                p.line([(x - 41 + c * 27, y - 48 + k * 6), (x - 41 + c * 27 + (22 if (k + c) % 5 else 12), y - 48 + k * 6)], .35, 2)
    _mug(p, x, y - 34, f)
    for s in (-1, 1):
        p.disc(x + f * 4 + s * 10, y - 34, 11, None, 0., 2)


def _post(p, x, y, f):
    """None of it. In very large type."""
    p.poly([(x - 42, y - 62), (x + 42, y - 66), (x + 44, y + 54), (x - 40, y + 58)], 1., 0., 3); p.poly([(x - 41, y - 60), (x + 41, y - 64), (x + 41, y - 42), (x - 41, y - 39)], .1, None); p.say("POST", x, y - 64, 24, 1.)
    _mug(p, x, y - 22, f, False); p.say("OH NO", x + 1, y + 6, 24, 0.); p.say("HE DID!", x + 1, y + 30, 18, 0.); p.line([(x - 36, y + 5), (x + 38, y + 4)], 0., 3)


def _ewr(p, x, y, f):
    """It's in New Jersey. It's closer."""
    p.poly([(x - 14, y - 10), (x + 14, y - 10), (x + 22, y + 58), (x - 22, y + 58)], .85, 0., 3); p.poly([(x - 44, y - 60), (x + 44, y - 60), (x + 28, y - 8), (x - 28, y - 8)], .3, 0., 3); p.box(x - 48, y - 70, x + 48, y - 58, .9, 0., 3); p.line([(x, y - 70), (x, y - 96)], 0., 3); p.disc(x, y - 96, 5, 1., 0., 2)
    for k in (-1, 1):
        p.line([(x + k * 22, y - 57), (x + k * 14, y - 9)], .9, 2)
    p.box(x - 27, y + 26, x + 27, y + 48, 0., 1., 2); p.say("EWR", x, y + 26, 18, 1.); _mug(p, x, y - 34, f)


def _jfk(p, x, y, f):
    """The one with wings."""
    p.poly([(x - 60, y - 40), (x - 26, y - 30), (x, y - 44), (x + 26, y - 30), (x + 60, y - 40), (x + 44, y + 4), (x + 28, y + 58), (x - 28, y + 58), (x - 44, y + 4)], .95, 0., 3); p.poly([(x - 34, y - 14), (x, y - 26), (x + 34, y - 14), (x + 28, y + 14), (x - 28, y + 14)], .3, 0., 2)
    p.poly([(x - 60, y - 40), (x - 34, y - 58), (x - 12, y - 52), (x, y - 40), (x - 26, y - 28)], .95, 0., 3); p.poly([(x + 60, y - 40), (x + 34, y - 58), (x + 12, y - 52), (x, y - 40), (x + 26, y - 28)], .95, 0., 3)
    _mug(p, x, y - 6, f, False); p.box(x - 25, y + 26, x + 25, y + 48, 0., 1., 2); p.say("JFK", x, y + 26, 18, 1.); p.poly([(x - 8, y - 80), (x + 24, y - 84), (x + 30, y - 78), (x + 4, y - 72), (x - 4, y - 62), (x - 8, y - 62), (x - 6, y - 71), (x - 18, y - 70), (x - 22, y - 76)], 1., 0., 2)


def _wins(p, x, y, f):
    """You give it 22 minutes."""
    p.line([(x - f * 34, y - 40), (x - f * 50, y - 100)], 0., 3); p.disc(x - f * 50, y - 100, 4, 1., 0., 2); p.arc(x, y - 42, 28, 180, 360, 0., 5); p.box(x - 46, y - 44, x + 46, y + 58, .45, 0., 3, r=7); p.box(x - 40, y - 38, x + 40, y - 20, 1., 0., 2); p.say("1010", x, y - 39, 18, 0.)
    p.box(x - 34, y - 14, x + 38, y + 20, .9, 0., 2, r=4); _mug(p, x, y - 2, f)
    for k in range(5):
        p.line([(x - 38, y + 28 + k * 6), (x + 12, y + 28 + k * 6)], 0., 3)
    p.disc(x + 28, y + 39, 11, .95, 0., 3); p.line([(x + 28, y + 39), (x + 34, y + 32)], 0., 3)


def _ny1(p, x, y, f):
    """Weather on the ones."""
    for s in (-1, 1):
        p.line([(x, y - 54), (x + s * 26, y - 92)], 0., 3); p.disc(x + s * 26, y - 92, 4, 1., 0., 2)
    p.box(x - 50, y - 56, x + 50, y + 46, .3, 0., 3, r=8); p.box(x - 43, y - 49, x + 43, y + 24, .97, 0., 3, r=12); _mug(p, x, y - 24, f)
    p.box(x - 40, y + 4, x + 40, y + 21, .1, None); p.say("NY", x - 13, y + 2, 18, 1.); p.disc(x + 16, y + 12, 9, 1., None); p.say("1", x + 17, y + 1, 18, 0.)
    for k in range(3):
        p.disc(x - 30 + k * 13, y + 35, 4, 1., 0., 1)
    p.box(x + 14, y + 31, x + 42, y + 39, .8, 0., 1); p.box(x - 34, y + 46, x - 22, y + 58, .1); p.box(x + 22, y + 46, x + 34, y + 58, .1)


def _fdr(p, x, y, f):
    """Closed. It rained."""
    for s in (-1, 1):
        p.box(x + s * 34 - 4, y + 10, x + s * 34 + 4, y + 58, .4, 0., 2)
    p.box(x - 50, y - 66, x + 50, y + 18, .3, 0., 3, r=8); p.box(x - 46, y - 62, x + 46, y + 14, None, 1., 2, r=6); p.say("FDR", x, y - 61, 24, 1.); _mug(p, x, y - 16, f)
    p.box(x - 48, y - 86, x + 14, y - 66, .1, 0., 2); p.say("EXIT 7", x - 17, y - 84, 14, 1.)
    for r in range(3):                                      # it's always a little bit river
        p.line([(x - 50 + k * 10, y + 34 + r * 10 + 4 * (k % 2)) for k in range(11)], (0., 1., .3)[r], 4)


def _westsidehwy(p, x, y, f):
    """There's a stop light on it, so it isn't one."""
    p.poly([(x, y - 58), (x + 22, y - 66), (x + 42, y - 56), (x + 46, y - 20), (x + 38, y + 22), (x, y + 58), (x - 38, y + 22), (x - 46, y - 20), (x - 42, y - 56), (x - 22, y - 66)], 1., 0., 4); p.box(x - 40, y - 48, x + 40, y - 40, 0., None)
    _mug(p, x, y - 22, f); p.say("9A", x, y + 6, 24, 0.); p.poly([(x - 18, y - 62), (x + 18, y - 62), (x + 5, y - 104), (x - 5, y - 104)], .5, 0., 3)
    p.poly([(x - 14, y - 72), (x + 14, y - 72), (x + 10, y - 84), (x - 10, y - 84)], 1., None); p.box(x - 25, y - 64, x + 25, y - 57, .5, 0., 2)


def _bkbridge(p, x, y, f):
    """Yes, it's for sale."""
    for s in (-1, 1):
        for k in range(5):
            p.line([(x + s * 38, y - 60), (x + s * 66, y - 40 + k * 18)], 0., 2)
    p.box(x - 40, y - 68, x + 40, y + 58, .75, 0., 3); p.box(x - 45, y - 76, x + 45, y - 62, .85, 0., 3); p.line([(x, y - 76), (x, y - 104)], 0., 2); p.poly([(x, y - 104), (x - f * 24, y - 99), (x, y - 92)], 1., 0., 2)
    for r in range(9):
        p.line([(x - 38, y - 52 + r * 12), (x + 38, y - 52 + r * 12)], .55, 1)
    for s in (-1, 1):
        p.box(x + s * 19 - 11, y + 8, x + s * 19 + 11, y + 58, .1, 0., 2); p.poly([(x + s * 19 - 11, y + 9), (x + s * 19, y - 10), (x + s * 19 + 11, y + 9)], .1, 0., 2)
    p.box(x - 58, y + 40, x + 58, y + 48, .4, 0., 2); _mug(p, x, y - 36, f)


def _gwb(p, x, y, f):
    """Two levels. Neither one's moving."""
    for s in (-1, 1):
        p.line([(x + s * 30, y - 82), (x + s * 66, y - 14)], 0., 5)
        for k in range(3):
            p.line([(x + s * (40 + k * 10), y - 62 + k * 18), (x + s * (40 + k * 10), y + 30)], 0., 1)
    p.poly([(x - 34, y - 84), (x + 34, y - 84), (x + 42, y + 58), (x - 42, y + 58)], .9, 0., 3)
    for r in range(6):                                      # they never put the stone on
        a, b = y - 82 + r * 24, y - 58 + r * 24
        for q in (-34, -11, 12):
            p.line([(x + q, a), (x + q + 22, b)], .25, 2); p.line([(x + q + 22, a), (x + q, b)], .25, 2)
    p.box(x - 20, y + 16, x + 20, y + 58, .1, 0., 2); p.cap(x - 20, y - 4, x + 20, y + 36, 180, 360, .1, 0., 2)
    for q in (30, 44):
        p.box(x - 62, y + q, x + 62, y + q + 6, .5, 0., 2)
    p.box(x - 26, y - 50, x + 32, y - 4, .95, 0., 2); _mug(p, x, y - 30, f)


def _wheel(p, x, y):
    p.oval(x - 11, y - 34, x + 11, y + 34, .95, 0., 6)
    for k in range(-2, 3):
        p.line([(x - 8, y + k * 11), (x + 8, y - k * 11)], .4, 1)


def _citibike(p, x, y, f):
    """45 pounds of it. It's out of its dock."""
    _wheel(p, x, y + 28); p.limb([(x - 44, y - 50), (x - 30, y - 60), (x + 30, y - 60), (x + 44, y - 50)], .1, 6); p.disc(x - 46, y - 48, 7, .1); p.disc(x + 46, y - 48, 7, .1)
    p.poly([(x - 36, y - 46), (x + 36, y - 46), (x + 28, y + 2), (x - 28, y + 2)], .35, 0., 3); _mug(p, x, y - 26, f); p.box(x - 32, y + 2, x + 32, y + 20, 1., 0., 2); p.say("citi", x, y + 1, 18, 0.); p.disc(x, y - 62, 7, 1., 0., 2)


def _walkman(p, x, y, f):
    """She has the light. She didn't look."""
    _body(p, x, y, .8, 32, 34); p.poly([(x - 12, y - 18), (x, y + 6), (x + 12, y - 18)], .97, 0., 1); head(p, x, y - 44, 26, dict(skin=.8, hair="bob", dye=.15, shades=True), "mad", f * .9)
    p.arc(x, y - 46, 32, 195, 345, 0., 5)
    for s in (-1, 1):
        p.box(x + s * 31 - 7, y - 54, x + s * 31 + 7, y - 32, .5, 0., 2, r=5)
    p.line([(x - f * 31, y - 32), (x - f * 24, y + 6), (x - f * 18, y + 24)], 0., 2); p.box(x - f * 18 - 13, y + 24, x - f * 18 + 13, y + 50, .3, 0., 2, r=3); p.disc(x - f * 18 - 5, y + 37, 4, 1.); p.disc(x - f * 18 + 6, y + 37, 4, 1.)


def _suv(p, x, y, f):
    """It has never seen a mountain."""
    p.box(x - 40, y - 84, x + 40, y - 40, .3, 0., 3, r=8); p.box(x - 34, y - 78, x + 34, y - 44, .8, 0., 2, r=4); _mug(p, x, y - 62, f, False); p.box(x - 52, y - 42, x + 52, y + 40, .15, 0., 3, r=8)
    for s in (-1, 1):
        p.box(x + s * 38 - 10, y - 32, x + s * 38 + 10, y - 16, 1., 0., 2); p.box(x + s * 37 - 12, y + 36, x + s * 37 + 12, y + 58, .05, .6, 2); p.box(x + s * 48 - 8, y - 60, x + s * 48 + 8, y - 46, .3, 0., 2)
    p.box(x - 24, y - 34, x + 24, y + 6, 1., 0., 2)
    for k in range(6):
        p.line([(x - 18 + k * 7, y - 32), (x - 18 + k * 7, y + 5)], 0., 3)
    p.box(x - 48, y + 14, x + 48, y + 30, .8, 0., 2); p.say("HONK", x, y + 12, 18, 0.)


def _ebike(p, x, y, f):
    """The wrong way, on the sidewalk, with your soup."""
    _wheel(p, x, y + 28); a = x - f * 30
    p.box(a - 28, y - 62, a + 28, y - 8, .95, 0., 4, r=4); p.line([(a - 26, y - 48), (a + 26, y - 48)], 0., 2); p.disc(a, y - 28, 9, .5, 0., 2); p.limb([(x - 38, y - 6), (x - 20, y - 12), (x + 20, y - 12), (x + 38, y - 6)], .1, 6)
    head(p, x, y - 38, 25, dict(skin=.7, hair="beanie", dye=.1, beard=True), "mad", f * .9)
    for s in (-1, 1):                                       # those mitts that they have in winter
        p.oval(x + s * 38 - 14, y - 16, x + s * 38 + 14, y + 12, .2, 0., 3)
    p.disc(x, y - 4, 9, 1., 0., 3)
    for k in range(-2, 3):
        p.line([(x + k * 5, y + 7), (x + k * 9, y + 17)], 1., 2)


def _walksign(p, x, y, f):
    """It said WALK. It was about to."""
    p.box(x - 46, y - 70, x + 46, y + 56, .7, 0., 3, r=5); p.box(x - 40, y - 64, x + 40, y - 10, .05, 0., 2); p.box(x - 40, y - 4, x + 40, y + 50, .05, 0., 2); _mug(p, x, y - 42, f); p.say("DONT", x, y - 4, 18, 1.); p.say("WALK", x, y + 20, 24, 1.)
    for s in (-1, 1):
        p.poly([(x - 48, y - 70), (x + 48, y - 70), (x + 54, y - 80), (x - 54, y - 80)], .4, 0., 2)


def _offbway(p, x, y, f):
    """Ninety-nine seats, and a cat."""
    p.line([(x, y - 104), (x, y - 88)], 0., 2); p.disc(x, y - 82, 7, 1., 0., 2)
    for a in range(5):
        q = .5 + a * .54
        p.line([(x + 11 * math.cos(q), y - 82 + 11 * math.sin(q)), (x + 17 * math.cos(q), y - 82 + 17 * math.sin(q))], 0., 2)
    p.poly([(x - 34, y - 56), (x + 34, y - 56), (x + 32, y - 10), (x + 14, y + 18), (x - 14, y + 18), (x - 32, y - 10)], .97, 0., 3); _mug(p, x, y - 32, f, False); p.arc(x + f * 4, y + 6, 15, 205, 335, 0., 6)          # tragedy
    p.poly([(x + f * 16, y - 22), (x + f * 20, y - 12), (x + f * 13, y - 12)], .5, 0., 1)
    p.poly([(x - 38, y + 22), (x + 36, y + 18), (x + 38, y + 56), (x - 36, y + 58)], .85, 0., 3); p.say("PAY WHAT", x, y + 23, 12, 0.); p.say("YOU CAN", x, y + 38, 12, 0.)


def _broadway(p, x, y, f):
    """It was a movie first."""
    p.box(x - 20, y - 100, x + 20, y - 60, .15, 0., 3); p.poly([(x + (15 if n % 2 == 0 else 7) * math.sin(n * math.pi / 5), y - 80 - (15 if n % 2 == 0 else 7) * math.cos(n * math.pi / 5)) for n in range(10)], 1., 0., 1)
    p.box(x - 48, y - 62, x + 48, y + 34, .1, 0., 3); p.box(x - 36, y - 50, x + 36, y + 22, 1., 0., 2)
    for k in range(9):                                      # the lights
        for b in (y - 56, y + 28):
            p.disc(x - 42 + k * 10.5, b, 4, 1., 0., 1)
    for k in range(1, 8):
        for s in (-1, 1):
            p.disc(x + s * 42, y - 56 + k * 10.5, 4, 1., 0., 1)
    _mug(p, x, y - 30, f); p.say("$289", x, y - 6, 24, 0.); p.box(x - 40, y + 34, x + 40, y + 58, .5, 0., 3)
    for k in range(-1, 2):
        p.box(x + k * 24 - 8, y + 38, x + k * 24 + 8, y + 58, .9, 0., 1)


def _brunch(p, x, y, f):
    """Bottomless. There's a line."""
    p.oval(x - 56, y + 22, x + 56, y + 54, 1., 0., 3); p.oval(x - 44, y + 8, x + 44, y + 44, .6, 0., 3); p.oval(x - 40, y - 10, x + 40, y + 26, .45, 0., 3); p.oval(x - 38, y - 56, x + 38, y + 16, 1., 0., 3)
    p.poly([(x - 36, y - 26), (x - 26, y - 50), (x, y - 60), (x + 26, y - 50), (x + 36, y - 26), (x + 30, y - 12), (x + 22, y - 24), (x + 12, y - 28), (x, y - 30), (x - 12, y - 28), (x - 20, y - 2), (x - 28, y - 14)], .75, 0., 2)
    _mug(p, x, y - 24, f); a = x - f * 38
    p.poly([(a - 9, y - 92), (a + 9, y - 92), (a + 4, y - 48), (a - 4, y - 48)], .7, 0., 2); p.line([(a, y - 48), (a, y - 20)], 0., 3); p.disc(a + 9, y - 92, 8, .9, 0., 2)


def _bars(p, x, y, f):
    """Till four."""
    p.arc(x - f * 38, y + 6, 24, 0, 360, 0., 12); p.arc(x - f * 38, y + 6, 21, 0, 360, .95, 6); p.box(x - 34, y - 44, x + 34, y + 58, .6, 0., 3, r=5)
    for k in (-1, 1):
        p.line([(x + k * 22, y - 20), (x + k * 22, y + 48)], .9, 4)
    for a, b, r in ((-26, -48, 15), (26, -48, 15), (-10, -58, 17), (12, -58, 16), (0, -46, 18)):
        p.disc(x + a, y + b, r, 1., 0., 3)
    p.oval(x - 36, y - 58, x + 36, y - 36, 1., None); p.limb([(x - f * 24, y - 40), (x - f * 24, y - 14)], 1., 9); _mug(p, x, y - 14, f); p.box(x - 26, y + 22, x + 26, y + 46, 0., 1., 2, r=4); p.say("BAR", x, y + 23, 18, 1.)


FIGHTS = ((("RAT", _rat), ("PIGEON", _pigeon)), (("HOT DOG", _hotdog), ("HALAL", _halal)), (("UPTOWN", _uptown), ("DOWNTOWN", _downtown)), (("BROOKLYN", _brooklyn), ("QUEENS", _queens)), (("EMPIRE ST.", _empire), ("CHRYSLER", _chrysler)),
          (("BUS", _bus), ("SUBWAY", _train)), (("COFFEE", _cup), ("DIET COKE", _can)), (("UBER", _uber), ("TAXI", _taxi)), (("EXPRESS", _express), ("LOCAL", _local)), (("YANKEES", _yankees), ("METS", _mets)), (("NETS", _nets), ("KNICKS", _knicks)),
          (("JETS", _jets), ("GIANTS", _giants)), (("EAST SIDE", _eastside), ("WEST SIDE", _westside)),
          (("STATEN ISLAND", _ferry), ("EVERYONE", _everyone)), (("BIGGIE", _biggie), ("JAY-Z", _jayz)), (("CLASSICAL", _classical), ("PUNK ROCK", _punk)), (("BALLET", _ballet), ("BREAKDANCING", _breaker)), (("CENTRAL PARK", _central), ("PROSPECT PARK", _prospect)),
          (("LITTLE ITALY", _italy), ("CHINATOWN", _chinatown)), (("BODEGA CAT", _bodegacat), ("HEALTH INSPECTOR", _inspector)), (("KATZ\u2019S", _katz), ("RUSS & DAUGHTERS", _russ)), (("SCARR\u2019S", _scarrs), ("JOE\u2019S", _joes)), (("TRANSPLANTS", _transplant), ("LOCALS", _locals)),
          (("OLD MONEY", _oldmoney), ("NEW MONEY", _newmoney)), (("TRUST FUNDERS", _trust), ("MODELS", _models)), (("LANDLORD", _landlord), ("TENANT", _tenant)), (("GARBAGE", _garbage), ("TRASH CAN", _trashcan)), (("STREET SWEEPER", _sweeper), ("CAR", _car)),
          (("DOORMAN", _doorman), ("DELIVERY GUY", _delivery)), (("THE TIMES", _times), ("THE POST", _post)), (("EWR", _ewr), ("JFK", _jfk)), (("1010 WINS", _wins), ("NY 1", _ny1)),
          (("FDR", _fdr), ("WEST SIDE HWY", _westsidehwy)), (("BROOKLYN BRIDGE", _bkbridge), ("GW BRIDGE", _gwb)), (("CITI BIKE", _citibike), ("PEDESTRIANS", _walkman)), (("CITI BIKE", _citibike), ("CARS", _suv)), (("DELIVERY BIKES", _ebike), ("PEDESTRIANS", _walksign)),
          (("OFF-BROADWAY", _offbway), ("BROADWAY", _broadway)), (("BRUNCH", _brunch), ("BARS", _bars)))
TEAMS = "YANKEES", "METS", "NETS", "KNICKS", "JETS", "GIANTS", "TRANSPLANTS", "LOCALS", "TRUST FUNDERS", "MODELS", "PEDESTRIANS", "CARS", "DELIVERY BIKES", "BARS"                                                               # more than one of them


def called(name):
    """As it's written when it isn't shouted."""
    return name if name in ("EWR", "JFK", "NY 1", "1010 WINS", "FDR") else " ".join("-".join(q.capitalize() for q in w.split("-")) if w != "GW" else w for w in name.split())
