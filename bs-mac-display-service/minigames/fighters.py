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


FIGHTS = ((("RAT", _rat), ("PIGEON", _pigeon)), (("HOT DOG", _hotdog), ("HALAL", _halal)), (("UPTOWN", _uptown), ("DOWNTOWN", _downtown)), (("BROOKLYN", _brooklyn), ("QUEENS", _queens)), (("EMPIRE ST.", _empire), ("CHRYSLER", _chrysler)),
          (("BUS", _bus), ("SUBWAY", _train)), (("COFFEE", _cup), ("DIET COKE", _can)), (("UBER", _uber), ("TAXI", _taxi)), (("EXPRESS", _express), ("LOCAL", _local)), (("YANKEES", _yankees), ("METS", _mets)), (("NETS", _nets), ("KNICKS", _knicks)),
          (("JETS", _jets), ("GIANTS", _giants)), (("EAST SIDE", _eastside), ("WEST SIDE", _westside)))
TEAMS = "YANKEES", "METS", "NETS", "KNICKS", "JETS", "GIANTS"                                                               # more than one of them
