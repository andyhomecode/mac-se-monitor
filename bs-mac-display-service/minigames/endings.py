"""How each game at the NYC Party ends: a picture that moves, and isn't about winning so much as about what became of everybody.

ENDS has one function for each game, by the name of its class: (p, g, t, s). g: the game, when it's over. t: seconds since the picture came on. s: who and what's in it
(s.them: nine New Yorkers, one of them maybe a cryptid; s.r: random; and whatever a picture wants to remember). Only what's above 258 is seen: the tokens are under it.
The Gallerist has its own (galleries.py). The ones that are indoors are in endings_indoors.py."""
import math
import random
from types import SimpleNamespace

from PIL import ImageChops, ImageFilter

from minigames.kit import Pen, ease, folk, front, head, nape, side
from minigames.nap import sheep
from minigames.street import Parking, _sight
from minigames.underground import seated, tiles
from screen import H, W, font

FLOOR = 254


def cast(g):
    r = random.Random(g.rng.random())
    s = SimpleNamespace(r=r, coin=r.random(), them=[folk(r, shades=False) for _ in range(9)])
    if g.visitor:
        s.them[r.randrange(1, 6)]["cryptid"] = g.visitor
    who = getattr(g, "me", None) or getattr(g, "who", None)
    s.me = who if isinstance(who, dict) else folk(r, shades=False, bag=False)
    return s


def draw(p, g, t):
    from minigames import endings_indoors                   # which uses this
    if getattr(g, "cast", None) is None:
        g.cast = cast(g)
    (ENDS.get(type(g).__name__) or endings_indoors.ENDS[type(g).__name__])(p, g, t, g.cast)


# -- what they're made of --------------------------------------------------------------------------


def cheer(t, k=0.):
    return (-24, 92 + 7 * math.sin(t * 11 + k)), (24, 92 - 7 * math.sin(t * 11 + k))


def sign(p, text, x, y, size=24, g=1., ink=0., edge=0., pad=12):
    """Words on a board. y: its top."""
    wide = font(size, "Geneva", "bold").getlength(text) / 2 + pad
    p.box(x - wide, y, x + wide, y + size * 1.33 + 6, g, edge, 3, r=4); p.say(text, x, y + 2, size, ink)


def skyline(p, foot, t=0., g=.55, high=1., dx=0):
    for k in range(13):
        h = (70, 118, 84, 150, 96, 64, 132, 88, 160, 76, 110, 92, 124)[k] * high
        x = k * 42 - 12 - dx
        p.box(x, foot - h, x + 38, foot + 2, g + .06 * (k % 3), 0., 1)
        for a in range(3):
            for b in range(int(h // 17)):
                if (k * 5 + a * 3 + b * 7 + int(t + k) // 3) % 4:
                    p.box(x + 6 + a * 10, foot - h + 7 + b * 17, x + 11 + a * 10, foot - h + 14 + b * 17, 1. if g < .5 else .15, None)


def confetti(p, t, n=46):
    for k in range(n):
        x, y = (k * 97 + 26 * math.sin(t * 2 + k)) % W, (k * 61 + t * (70 + k % 5 * 16)) % 262
        a = t * 5 + k
        p.poly([(x + 5 * math.cos(a), y + 3), (x + 5, y - 4 * math.sin(a)), (x - 5 * math.cos(a), y - 3), (x - 5, y + 4 * math.sin(a))], (0., 1., .5)[k % 3], 0., 1)


def flashes(p, t, spots):
    """Cameras."""
    for k, (x, y) in enumerate(spots):
        q = (t * 1.3 + k * .37) % 1
        if q < .16:
            p.poly([(x + (30 if n % 2 else 9) * math.cos(n * math.pi / 8), y + (30 if n % 2 else 9) * math.sin(n * math.pi / 8)) for n in range(16)], 1., 0., 2)


def notes(p, t, x, y, n=4, wide=120):
    for k in range(n):
        q = (t * .5 + k / n) % 1
        p.cairo("A", x + (k / max(n - 1, 1) - .5) * wide + 9 * math.sin(q * 9 + k), y - 80 * q, 2)


def pigeon(p, x, foot, s=1., way=1, bob=0., g=.55):
    q = lambda a, b: (x + way * a * s, foot + b * s)
    for a in (-5, 5):
        p.line([q(a, -10), q(a, 0), q(a + 5, 0)], 0., 3)
    p.poly([q(-14, -26), q(-36, -14), q(-30, -8), q(-8, -14)], .3)
    p.oval(*q(-20, -34), *q(16, -8), g, 0., 2); p.poly([q(-14, -30), q(6, -30), q(-10, -13)], .35)
    p.poly([q(4, -30), q(8 + bob, -50), q(20 + bob, -48), q(16, -22)], .3)
    p.poly([q(22 + bob, -54), q(33 + bob, -49), q(22 + bob, -46)], .95); p.disc(*q(15 + bob, -52), 10 * s, .4); p.disc(*q(17 + bob, -54), max(3 * s, 2), 1., 0., 1)


def rat(p, x, foot, s=1., t=0., way=1):
    q = lambda a, b: (x + way * a * s, foot + b * s)
    p.line([q(-22, -7), q(-40, -10 + 5 * math.sin(t * 9)), q(-56, -3), q(-66, -12)], 0., 3 * s)
    for a in (-14, 8):
        p.line([q(a, -5), q(a + 5 * math.sin(t * 16 + a), 0)], 0., 3 * s)
    p.oval(*q(-27, -28), *q(16, -1), .4, 0., 2); p.poly([q(6, -24), q(36, -9), q(8, -2)], .4); p.disc(*q(7, -24), 8 * s, .7); p.disc(*q(20, -15), 2.5 * s, 0., None); p.disc(*q(36, -9), 3 * s, 0., None)


def slice_(p, x, y, s=1., turn=0.):
    """A slice, with its middle at x, y, and its tip down unless it's turned."""
    c, z = math.cos(turn), math.sin(turn)
    q = lambda a, b: (x + (a * c - b * z) * s, y + (a * z + b * c) * s)
    p.poly([q(-34, -30), q(34, -30), q(0, 48)], .88, 0., 3); p.limb([q(-34, -32), q(34, -32)], .55, 10 * s)
    for a, b in ((-13, -13), (13, -15), (0, 10)):
        p.disc(*q(a, b), 8 * s, .3, 0., 2)


def bike(p, x, foot, t, s=1.):
    for a in (-46, 46):
        p.disc(x + a * s, foot - 27 * s, 27 * s, None, 0., 5)
        for k in range(4):
            q = t * 6 + k * math.pi / 4
            p.line([(x + a * s - 25 * s * math.cos(q), foot - 27 * s - 25 * s * math.sin(q)), (x + a * s + 25 * s * math.cos(q), foot - 27 * s + 25 * s * math.sin(q))], .3, 1)
    p.limb([(x - 46 * s, foot - 27 * s), (x - 6 * s, foot - 26 * s), (x + 34 * s, foot - 68 * s), (x + 46 * s, foot - 27 * s)], .9, 7 * s)
    p.limb([(x - 6 * s, foot - 26 * s), (x - 18 * s, foot - 66 * s)], .9, 6 * s); p.box(x - 32 * s, foot - 72 * s, x - 4 * s, foot - 64 * s, 0.); p.limb([(x + 34 * s, foot - 68 * s), (x + 32 * s, foot - 88 * s), (x + 46 * s, foot - 92 * s)], .3, 5 * s)


def auto(p, x, foot, g=.9, face=1, s=1.):
    """A car, from the side."""
    q = lambda a, b: (x + face * a * s, foot - b * s)
    p.poly([q(-58, 40), q(-40, 68), q(18, 68), q(42, 40)], .3, 0., 3); p.line([q(-10, 68), q(-10, 40)], 1., 4 * s)
    p.box(*q(-80, 42), *q(80, 14), g, 0., 3, r=9); p.box(*q(-84, 22), *q(84, 14), .6); p.disc(*q(75, 32), 5 * s, 1.)
    for a in (-48, 48):
        p.disc(*q(a, 13), 14 * s, .1); p.disc(*q(a, 13), 6 * s, .9)


def ferris(p, x, y, r, t):
    p.poly([(x - 5, y), (x + 5, y), (x + r * .6, 236), (x - r * .6, 236)], None, 0., 3)
    p.disc(x, y, r, None, 0., 3); p.disc(x, y, r * .5, None, 0., 2)
    for k in range(8):
        a = t * .5 + k * math.pi / 4
        cx, cy = x + r * math.cos(a), y + r * math.sin(a)
        p.line([(x, y), (cx, cy)], 0., 1); p.box(cx - 8, cy, cx + 8, cy + 13, (.3, .9)[k % 2], 0., 2)


def beach(p, t, sea=150):
    p.box(0, 0, W, sea, .97, None); p.cairo("@", 452, 58, 4)
    p.box(0, sea, W, 200, .6, 0., 2)
    for k in range(9):
        x = (k * 67 + 9 * math.sin(t + k) + t * 12) % (W + 40) - 20
        p.arc(x, sea + 14 + k % 3 * 13, 9, 200, 340, 1., 3)
    p.poly([(0, 198 + 3 * math.sin(t * 1.4)), (W, 190 - 3 * math.sin(t * 1.4)), (W, H), (0, H)], .93, 0., 2)
    for k in range(60):
        p.box((k * 83) % W, 206 + (k * 29) % 50, (k * 83) % W + 1, 207 + (k * 29) % 50, .4, None)


def parasol(p, x, y, foot):
    p.limb([(x, y), (x, foot)], .9, 5)
    rim = [(x + 84 * math.cos(math.pi * (1 + k / 12)), y + 10 + 48 * math.sin(math.pi * (1 + k / 12))) for k in range(13)]
    for k in range(6):
        p.poly([(x, y + 10), *rim[2 * k:2 * k + 3]], (1., .3)[k % 2], 0., 2)


def cut(s, name, wide, high, paint):
    """(a picture, and its mask) of something that's drawn once, to be turned or made bigger. paint: draws it on a pen of that size."""
    if not hasattr(s, name):
        a, b = Pen(0., wide, high), Pen(1., wide, high)
        paint(a); paint(b)
        setattr(s, name, (a.im, ImageChops.difference(a.im, b.im).point(lambda v: 0 if v else 255)))
    return getattr(s, name)


# -- underground --------------------------------------------------------------------------------------


def doors(p, g, t, s):
    if g.shut is None:                                      # he's at the end of the line, and he's got the hat
        beach(p, t); ferris(p, 92, 100, 74, t)
        parasol(p, 372, 74, 240)
        seated(p, 286, 156, dict(g.who, hair="cap", dye=.15, shades=True, glasses=False), "glad", .3 * math.sin(t), (-26, 26), 176)
        p.cairo("K", 430 + 26 * math.sin(t * 2), 238, 2)
        return p.bubble("Right on time!", 150, 14, (262, 66), 24)
    p.box(0, 0, W, H, .8, None)
    sign(p, "EMPLOYEE OF THE MONTH", 256, 16, 24, 0., 1.)
    p.box(160, 62, 352, 228, .4, 0., 4); p.box(174, 74, 338, 216, .97, 0., 2)
    p.poly([(206, 216), (224, 186), (288, 186), (306, 216)], .15); head(p, 256, 144, 42, g.boss, "glad", .5 * math.sin(t * 2))
    shut = 1 - ease((t - .3) / .5) + ease((t - 3.1) / .25)      # of course it has doors
    for a in (-1, 1):
        q = 82 * shut
        if q > 1:
            x = 256 + a * 82
            p.box(x, 74, x - a * q, 216, .85, 0., 3)
            if q > 40:
                p.box(x - a * 16, 90, x - a * (q - 14), 150, .3, 0., 2, r=5)
    p.box(0, 246, W, H, .5, 0., 3)
    for k, x in enumerate((48, 116, 396, 464)):
        c = 6 * abs(math.sin(t * 9 + k))
        front(p, x, FLOOR, 144, s.them[k], None, ((-3 - c, 66), (3 + c, 66)), "glad" if k % 2 else "ok", (1 if k < 2 else -1) * .8)
    flashes(p, t, ((150, 90), (366, 120)))


def turnstile(p, g, t, s):
    if g.fell is not None:                                  # which of these people
        p.box(0, 0, W, H, .92, None)
        for k in range(6):
            y = 226 - k * 30
            p.line([(0, y), (W, y)], .5, 2); p.say(f"{4 + k // 2}\u2019{(k % 2) * 6}\"", 4, y - 24, 18, .3, 0)
        p.box(0, 240, W, H, .6, 0., 3)
        for k, x in enumerate((96, 190, 290, 382, 466)):
            me = k == 2
            if k == 3:
                pigeon(p, x, 250, 1.5, -1, 3 * math.sin(t * 5)); p.box(x - 32, 194, x + 34, 222, 1., 0., 2); p.say("$1", x, 194, 24)
                continue
            front(p, x, 250, (150, 172, 160, 0, 138)[k], s.me if me else s.them[k], None, ((-13, 52), (13, 52)), "wow" if me else ("mad", "ok", "shut")[k % 3], .5 * math.sin(t * 1.5 + k))
            p.box(x - 32, 158, x + 32, 190, 1., 0., 2); p.say("$1", x, 160, 24)
        flashes(p, t, ((60, 60), (440, 60)))
        return p.bubble("It was number three!", 270, 14, None, 24, 440)
    p.box(0, 0, W, H, .88, None)                            # he made it. It's not going anywhere
    for x in (14, 184, 354):
        p.box(x, 40, x + 146, 128, .05, 0., 4, r=10)
    p.box(0, 14, W, 32, .4); p.box(0, 246, W, H, .5, 0., 3)
    for k in range(7):
        p.limb([(40 + k * 74, 32), (40 + k * 74, 54)], .9, 4); p.disc(40 + k * 74, 62, 9, None, 0., 4)
    late = t > 1.5
    for k, x in enumerate((46, 122, 198, 330, 404, 474)):
        front(p, x, FLOOR, 158, s.them[k], None, ((-10, 60), (10, 60)) if late else None, ("mad", "shut", "mad")[k % 3] if late else "ok", (1 if x < 256 else -1) * .9 if late else 0)
    front(p, 264, FLOOR, 172, s.me, None, None if late else cheer(t), "wow" if late else "glad", math.sin(t * 5) if late else 0)
    p.bubble("Made it!" if not late else "Out of service. Everybody off!", 256, 16, (264, 74) if not late else None, 24, 440)


def bench(p, g, t, s):
    guy = g.guys[g.hit or 0]
    if g.hit is not None:                                   # she's faster than she looks
        tiles(p, 0, 214, dx=t * 330)
        for n in range(-1, 4):
            x = n * 230 - t * 330 % 230
            p.box(x, 0, x + 24, 226, .4, 0., 3)
        p.box(0, 214, W, H, .75, 0., 3)
        x = 356 + 14 * math.sin(t * 3)
        side(p, x, FLOOR, 176, guy, 1, t, 17, [(18, 96), (26, 88)], "wow", .5)
        side(p, x - 214 + 16 * math.sin(t * 2), FLOOR, 160, g.mid, 1, t, 16, [(32, 88 + 10 * math.sin(t * 15)), (20, 60)], "shout", .6)
        a = .5 * math.sin(t * 15)
        x0, y0 = x - 158 + 16 * math.sin(t * 2), 112 - 14 * math.sin(t * 15)
        p.limb([(x0, y0), (x0 + 62 * math.cos(a - .5), y0 + 62 * math.sin(a - .5))], .2, 8)                               # an umbrella
        return p.bubble("AND SIT UP STRAIGHT!", 170, 16, (x - 206, 88), 24, 320)
    if g.tokens > 4:                                        # they put up a memorial
        p.box(0, 0, W, H, .97, None)
        p.poly([(40, 46), (256, 12), (472, 46)], .85, 0., 3)
        for k in range(6):
            x = 62 + k * 77
            p.box(x - 15, 46, x + 15, 232, .92, 0., 2)
            for a in (-6, 0, 6):
                p.line([(x + a, 52), (x + a, 228)], .65, 1)
        pale = dict(guy, skin=.93, dye=.8, top=.93, pants=.9)                                                             # him, in marble
        im, mask = cut(s, "stone", 300, 250, lambda q: (q.box(62, 30, 238, 206, .8, 0., 3), seated(q, 150, 140, pale, "ok", 0, (-82, 82), 200, ((-60, 4), (60, 4)))))
        p.im.paste(im, (106, 8), mask)
        p.box(0, 238, W, H, .8, 0., 3)
        for k, x in enumerate((44, 104, 164, 356, 418, 474)):
            nod = 2 * abs(math.sin(t * 3 + k))
            front(p, x, 256 - nod, 78, s.them[k], None, ((-8, 88), (8, 88)) if k % 2 else None, "wow", (1 if x < 256 else -1))
        flashes(p, t, ((110, 180), (424, 178), (352, 182)))
        return
    p.box(0, 0, W, H, .9, None); p.box(0, 60, W, 170, .55, 0., 3); p.box(0, 156, W, 180, .35, 0., 3); p.box(0, 236, W, H, .6, 0., 2)
    for k, x in enumerate((44, 128, 212, 300, 384, 468)):   # so everybody sat down
        if x != 212:
            seated(p, x + 4 * math.sin(t * 2 + k), 160, s.them[k], ("glad", "ok", "shut")[k % 3], .8 * math.sin(t + k), (-26, 26), 176)
    wide = 1 - .35 * ease(t / 1.5)
    seated(p, 214, 156, guy, "wow", math.sin(t * 6), (-14 * wide, 14 * wide), 168, ((-6, -30), (6, -30)))
    p.bubble("Room for my sister?", 330, 13, (300, 62), 24, 400)


def slept(p, g, t, s):
    if g.off == g.n:                                        # home, in bed
        p.box(0, 0, W, H, .3, None)
        p.box(300, 26, 440, 130, .05, 1., 4); p.cairo("7", 402, 64, 2); p.line([(370, 26), (370, 130)], 1., 4)
        for k in range(3):
            q = (t * .16 + k / 3) % 1
            up = max(1 - abs(q - .5) / .14, 0)
            sheep(p, 540 - 600 * q, 164 - 34 * math.sin(up * math.pi / 2), t)
        p.box(30, 96, 54, 256, .5, 0., 3); p.box(40, 206, 480, 256, .95, 0., 3, r=8)
        p.oval(56, 170, 176, 224, 1., 0., 3); head(p, 118, 180, 32, s.me, "wow", .9 * math.sin(t * 1.3))
        p.poly([(150, 212), (190, 178), (330, 172), (440, 186), (484, 214), (484, 258), (150, 258)], .75, 0., 3)
        for k in range(5):
            p.line([(190 + k * 62, 180 + k % 2 * 4), (182 + k * 66, 256)], .5, 2)
        p.box(206, 26, 280, 62, 0., 1., 2); p.say("3:07", 243, 27, 24, 1. if t % 1 < .7 else .5)
        return p.bubble("Now I\u2019m wide awake", 100, 66, (112, 140), 24, 190)
    p.box(0, 0, W, H, .2, None)                             # and that was the last one tonight
    for k in range(20):
        p.disc((k * 91) % W, 20 + (k * 37) % 90, 1 + k % 2, 1., None)
    ferris(p, 410, 120, 74, t); p.box(0, 208, W, H, .5, 0., 3)
    name = g.stops[g.off]
    p.line([(128, 110), (128, 208)], .8, 5); sign(p, name, 128, 66, 36 if len(name) < 10 else 24, 0., 1., 1.)
    p.box(192, 196, 364, 210, .8, 0., 3)
    seated(p, 278, 170, s.me, "shut" if t % 2.4 > 2.1 else "wow" if t < 1 else "mad", math.sin(t * 1.7), (-14, 14), 150)
    q = (t * 74) % 620 - 50
    pigeon(p, q, 252, 1.1, 1, 4 * math.sin(t * 9))
    p.bubble("Next train: 5:52" if t > 1.1 else "Hello?", 330, 14, (292, 84) if t < 1.1 else None, 24)


# -- on the street --------------------------------------------------------------------------------------


def tour(p, g, t, s):
    p.box(0, 0, W, H, .96, None)
    if not g.hits:                                          # the winner of it
        skyline(p, 176, t, .7, .8)
        p.box(0, 176, W, 200, .85, 0., 2)
        for k in range(8):
            front(p, 28 + k * 66, 208 - 5 * abs(math.sin(t * 8 + k)), 112, s.them[k], None, cheer(t, k), "shout" if k % 2 else "glad")
        p.box(0, 196, W, 226, .3, 0., 3); p.say("TOUR DE SIDEWALK", 256, 195, 24, 1.)
        p.box(0, 226, W, H, .8, None)
        x = -80 + 190 * t if t < 1.9 else 281 + 16 * math.sin(t)
        side(p, x - 16, 236, 128, dict(s.me, hair="beanie", dye=1., top="stripes"), 1, t, 8, list(((24, 98), (-10, 98))) if t > 1.9 else [(26, 66)], "glad", .3)
        bike(p, x, 256, t if t < 1.9 else 1.9)
        p.disc(x - 8, 172, 9, 1., 0., 2)
        confetti(p, t)
        return
    skyline(p, 200, t, .65, .9, 30 * math.sin(t * .4)); p.box(0, 200, W, H, .8, 0., 3)
    x, tip = 90 + 74 * t, 5 * math.sin(t * 5)
    side(p, x - 16, 234, 112, s.me, 1, t, 9, [(26, 66)], "wow", .3); bike(p, x, 254, t)                                 # and everybody he met
    for k in range(min(g.hits, 3)):
        front(p, x - 12 + tip * (k + 1) * .7, 124 - k * 47 if k < 2 else 190, 56, s.them[k], None, ((-24, 74), (24, 74)), ("mad", "glad", "shout")[k], 0, tip * .1) if k < 2 else front(p, x - 66, 200, 74, s.them[k], None, ((14, 70), (18, 66)), "shut")
    words = "Left on Bleecker!", "Is this the bus?", "I\u2019m still walkin\u2019!"
    p.bubble(words[min(g.hits, 3) - 1], x + 150 if x < 230 else x - 170, 40, (x + (18 if x < 230 else -26), 92), 24, 200)


def horns(p, g, t, s):
    if g.ms is not None:                                    # it's a concerto
        p.box(0, 0, W, H, .25, None)
        for a in (-1, 1):
            for k in range(4):
                x = 256 + a * (256 - k * 17)
                p.poly([(x, 0), (x - a * 20, 0), (x - a * (14 - k * 2), 232), (x, 232)], (.7, .5)[k % 2], 0., 2)
        p.box(0, 214, W, H, .8, 0., 3)
        toot = int(t * 3.2)
        for k in range(5):
            x, on = 92 + k * 82, (toot * 3) % 5 == k or toot % 6 == 5
            front(p, x, 236 - (5 if on else 0), 156, dict(s.them[k], top=.1, pants=.1, skirt=False), None, ((-14, 62), (14, 62)), "glad" if not on else "shut", (256 - x) / 300)
            p.disc(x, 142 - (5 if on else 0), 21, .4 if on else .9, 0., 5); p.disc(x, 142 - (5 if on else 0), 7, 0.)
            if on:
                p.loud(("HONK", "BEEP", "TOOT", "HONK", "AWOOGA")[k], x, 34 + k % 2 * 16, 24, 1., 0.)
        p.poly([(214, 258), (232, 226), (280, 226), (298, 258)], .1); nape(p, 256, 212, 20, s.me)
        a = math.sin(t * 6)
        p.limb([(286, 238), (312, 220 - 14 * a)], .1, 9); p.line([(312, 220 - 14 * a), (338, 196 - 24 * a)], 1., 3)
        return
    p.box(0, 0, W, H, .5, None)                             # nobody's going anywhere
    for x in (0, 194, 388):
        for y in (0, 164):
            p.box(x - 50, y - 60, x + 70, y + 42, .9, 0., 2)
    k = 0
    for y in (68, 118, 232):
        for n in range(6):
            Parking.car(p, 40 + n * 92 + (y % 40) + 3 * math.sin(t * 3 + n), y, (.9, .3, .7, .15, 1.)[(n + y) % 5], 1 if y != 118 else -1, 80, 36)
    for n, (x, y) in enumerate(((70, 24), (300, 176), (430, 30), (180, 180), (250, 24), (440, 172), (56, 172))):
        q = (t * 1.1 + n * .37) % 1.4
        if q < .6:
            p.bubble(("HONK!", "HEY!", "BEEP!", "MOVE!")[n % 4], x, y, (x + 20, y + 46 if y < 99 else y - 12), 24)


def race(p, g, t, s):
    p.box(0, 0, W, H, .96, None)
    skyline(p, 190, t, .75, .7)
    p.box(0, 190, W, H, .85, 0., 3)
    if g.tokens > 4:
        for k in range(4):                                  # they've stopped to look up
            front(p, 34 + k * 40, 214, 86, g.slow[k][1], None, ((-8, 60), (10, 92)), "wow", .8)
        p.box(300, 30, 312, 252, .3, 0., 2); p.box(476, 30, 488, 252, .3, 0., 2); p.box(296, 22, 492, 66, 0., 0., 2)
        for k in range(20):
            p.box(300 + k * 9.4, 58 + k % 2 * 4, 309 + k * 9.4, 62 + k % 2 * 4, 1., None)
        p.say("FINISH", 394, 22, 24, 1.)
        x = 190 + 190 * ease(t / 1.1)
        side(p, x, 254, 168, s.me, 1, t if t < 1.1 else 0, 12, [(-20, 104), (24, 104)] if t > .9 else None, "shout", .4)
        if t > .8:
            p.limb([(x + 16, 148), (x - 40, 156 + 8 * math.sin(t * 9)), (x - 96, 146 - 8 * math.sin(t * 9))], 1., 5)
            confetti(p, t, 30)
        return p.bubble("What\u2019s his hurry?", 132, 80, (112, 128), 24, 260)
    for k, x in enumerate((60, 150, 362, 452)):             # so they've adopted him
        front(p, x, 252, 164, dict(g.slow[k][1], top="I"), None, ((-15, 62), (30 if k == 1 else 15, 74 if k == 1 else 62)), "glad", (256 - x) / 300)
    front(p, 256, 252, 176, s.me, None, None, "mad", .3 * math.sin(t * 2))
    y = 252 - 1.76 * 97
    for k in range(-3, 4):                                  # it's foam
        p.poly([(256 + k * 7 - 5, y - 2), (256 + k * 7 + 5, y - 2), (256 + k * 15, y - 32 + abs(k) * 5)], .75, 0., 2)
    p.box(232, y - 6, 280, y + 6, .75, 0., 2, r=4)
    flashes(p, t, ((200, 40), (330, 60)))
    p.bubble("Everybody say cheesecake!", 256, 16, None, 24, 420) if t > .5 else None


def parked(p, g, t, s):
    if g.tokens > 0:                                        # he's never leaving
        year = int(t / .9) % 4
        p.box(0, 0, W, H, (.97, .97, .85, .7)[year], None)
        for k in range(4):
            p.box(k * 134 - 6, 30 + k % 2 * 22, k * 134 + 122, 204, (.75, .6, .8, .65)[k], 0., 2)
            for a in range(3):
                for b in range(4):
                    p.box(k * 134 + 12 + a * 34, 62 + b * 34, k * 134 + 32 + a * 34, 82 + b * 34, .2, 0., 1)
        p.box(0, 204, W, H, 1. if year == 3 else .8, 0., 3)
        for k in range(44):
            x, y = (k * 71 + t * (20, 0, 30, 14)[year] + 12 * math.sin(t * 2 + k)) % W, (k * 53 + t * (260, 0, 60, 46)[year]) % 256
            if year == 0:
                p.line([(x, y), (x - 3, y + 11)], 0., 2)    # spring
            elif year == 2 and k % 2:
                p.oval(x - 6, y - 3, x + 6, y + 4, .3, 0., 1)
            elif year == 3:
                p.disc(x, y, 3, 1., .3, 1)
        if year == 1:
            p.cairo("@", 460, 46, 3)
        p.limb([(424, 204), (424, 124)], .7, 5); p.box(390, 84, 458, 130, 1., 0., 3, r=5); p.say("LEGAL", 424, 94, 18, 0.)
        auto(p, 336, 250, 1.); p.say("ME", 336, 208, 24, 0.)
        if year == 3:
            p.oval(274, 176, 380, 196, 1., 0., 2)
        seated(p, 150, 158, dict(s.me, hair="beanie" if year == 3 else s.me["hair"], beard=year > 1), "glad", .4 * math.sin(t * 2), (-18, 18), 160)
        for a in (108, 192):
            p.limb([(a, 176), (a, 250)], .9, 5)
        return p.bubble("It\u2019s such a good spot", 160, 14, (150, 62), 24, 330)
    p.box(0, 0, W, H, .85, None)                            # to the pound, over the bridge
    skyline(p, 172, t, .7, .6, t * 14 % 40); p.box(0, 172, W, 214, .55, 0., 2)
    x0 = 256 - t * 60
    for x in (x0 - 170, x0 + 330):
        p.box(x - 26, 40, x + 26, 214, .6, 0., 3)
        for a in (-13, 13):
            p.poly([(x + a - 7, 214), (x + a - 7, 98), (x + a, 82), (x + a + 7, 98), (x + a + 7, 214)], .95, 0., 2)
        for k in range(9):
            for a in (-1, 1):
                p.line([(x, 44), (x + a * k * 30, 206)], .2, 1)
    p.box(0, 206, W, H, .5, 0., 3); p.box(0, 206, W, 216, .9, 0., 2)
    x, b = 330 + 30 * math.sin(t), 2 * abs(math.sin(t * 13))
    p.box(x - 40, 190 - b, x + 70, 240 - b, .8, 0., 3); p.poly([(x + 20, 190 - b), (x + 30, 154 - b), (x + 74, 154 - b), (x + 104, 196 - b), (x + 108, 240 - b), (x + 20, 240 - b)], .9, 0., 3)
    p.box(x + 42, 162 - b, x + 72, 190 - b, .3, 0., 2); p.say("TOW", x - 8, 200 - b, 24)
    for a in (-14, 76):
        p.disc(x + a, 242, 13, .1); p.disc(x + a, 242, 5, .9)
    sw = 9 * math.sin(t * 6)
    p.limb([(x - 24, 192 - b), (x - 60, 146 - b)], .3, 8); p.line([(x - 60, 146 - b), (x - 66 + sw * .4, 190)], 0., 3)
    im, mask = (a.rotate(-14 + sw * .4, expand=True) for a in cut(s, "wreck", 200, 90, lambda q: (auto(q, 100, 88, 1.), q.say("ME", 100, 46, 24))))
    p.im.paste(im, (round(x - 226), round(150 + sw * .3)), mask)
    p.bubble("Bring $75. And a book", 160, 16, (x + 52, 160), 24, 330)


def there(p, g, t, s):
    if g.over and g.tokens > 0:                             # and so is everybody
        p.box(0, 0, W, H, .3, None)
        p.box(322, 20, W + 4, 240, .7, 0., 3); p.box(352, 84, 422, 240, .1, 0., 3); p.box(438, 100, 500, 180, 1., 0., 3)
        sign(p, "THE GOOD PLACE", 408, 30, 18, 0., 1., 1.)
        p.box(0, 236, W, H, .7, 0., 3)
        for k in range(8):
            q = 318 - k * 45 + 3 * math.sin(t * 2 + k)
            who = s.me if k == 7 else s.them[k]
            front(p, q, FLOOR, 142 + k % 3 * 6, who, None, ((-6, 60), (6, 60)), "wow" if k == 7 and t > 1 else ("ok", "shut", "mad")[k % 3], .9)
        front(p, 388, 250, 158, dict(s.them[8], top=0., pants=0.), None, ((-24, 84), (16, 46)), "glad", -.8)
        return p.bubble("It\u2019s only a two-hour wait" if t < 2.4 else "Cash only", 200, 14 if t < 2.4 else 30, (374, 98), 24, 200)
    p.box(0, 0, W, H, .92, None)                            # he missed a turn
    p.box(0, 168, W, H, .8, 0., 2)
    for x, h in ((330, 90), (372, 116), (420, 78), (462, 102)):
        p.box(x - 9, 168 - h, x + 9, 170, .6, 0., 2)
        for k in range(4):
            q = (t * .5 + k / 4) % 1
            p.disc(x + 30 * q, 160 - h - 44 * q, 6 + 13 * q, .55, .3, 1)
    for k in range(26):
        x = (k * 43) % W
        y = 184 + (k * 31) % 70
        p.line([(x, y), (x + 5 * math.sin(t * 2 + k), y - 22)], .2, 3)
    p.box(32, 60, 306, 144, .2, 1., 3, r=8); p.say("WELCOME TO", 169, 64, 24, 1.); p.say("NEW JERSEY", 169, 96, 36, 1.); p.box(60, 144, 72, 236, .5, 0., 2); p.box(266, 144, 278, 236, .5, 0., 2)
    front(p, 388, 256, 150, s.me, None, ((-15, 66), (15, 66)), "wow", math.sin(t * 3))
    p.poly([(352, 156), (376, 148), (400, 156), (424, 148), (424, 188), (400, 196), (376, 188), (352, 196)], 1., 0., 2); p.line([(376, 148), (376, 188)], 0., 1); p.line([(400, 156), (400, 196)], 0., 1)
    for k in range(3):
        a = t * 5 + k * 2
        p.cairo("d", 388 + 56 * math.cos(a), 96 + 22 * math.sin(a * 1.6), 1)


def slides(p, g, t, s):
    """Back in Ohio, on the couch."""
    p.box(0, 0, W, H, .2, None)
    p.poly([(250, 262), (262, 262), (406, 14), (106, 14)], .35, None)
    p.box(116, 14, 396, 184, 1., 0., 4)
    shots = sorted(g.shots)
    n = int(t / 1.25)
    if t % 1.25 > .1:
        if shots:
            k = shots[n % len(shots)]
            good = g.shots[k]
            im = _sight(g.row[k], int(t * 5) % 4).resize((272, 162))
            if good < .7:
                im = im.filter(ImageFilter.GaussianBlur((.8 - good) * 7))
            p.im.paste(im, (120, 18))
            if good < .4:
                p.im.paste(120, (300, 90, 393, 181)); p.oval(268, 70, 470, 260, .7, 0., 3); p.box(393, 60, 480, 262, .2, None); p.box(262, 184, 396, 262, .2, None)
        else:
            p.box(120, 18, 392, 180, .05, None); p.say("(the lens cap)", 256, 84, 24, 1.)
    p.box(396, 14, 400, 184, 0., None)
    p.box(66, 214, 446, 262, .55, 0., 3, r=14)
    for k, x in enumerate((120, 204, 296, 384)):
        nape(p, x, 206 + (8 + 2 * math.sin(t * 2) if k == 2 else 0), 25, dict(s.them[k], cryptid=None))
    q = (t * .5) % 1
    p.say("Z", 320 + 24 * q, 168 - 40 * q, 24, 1.)
    lines = ("And this one\u2019s a hydrant", "We asked for directions", "That was $14") if shots else ("It was very dark there", "This one\u2019s Broadway", "And that\u2019s the same")
    p.bubble(lines[n % 3], 256, 218, None, 24, 440) if t % 1.25 > .25 else None


def door(p, g, t, s):
    if g.tokens > 5:                                        # there's a future in it
        p.box(0, 0, W, H, .8, None)
        for y in range(16, 250, 22):
            p.line([(0, y), (W, y)], .6, 1)
        p.box(156, 74, 356, 250, .95, 0., 4); p.box(168, 88, 254, 250, .2, 0., 3); p.box(258, 88, 344, 250, .2, 0., 3)
        for x in (246, 266):
            p.disc(x, 172, 6, 1.)
        p.poly([(120, 74), (392, 74), (420, 34), (92, 34)], .15, 0., 3); p.say("1 PARK AVENUE", 256, 37, 24, 1.)
        p.poly([(190, 250), (322, 250), (350, 262), (162, 262)], .4)
        q = min(t / 1.6, 1)
        side(p, -40 + 146 * q, FLOOR, 148, dict(s.them[0], top=.95, hair="bun", skirt=True, pants=.9), 1, t if q < 1 else 0, 6, None, "ok" if q < 1 else "glad")
        front(p, 392, FLOOR, 172, dict(s.me, hair="cap", dye=.1, top=.15, pants=.15), None, ((-26, 84 if q > .7 else 50), (15, 48)), "glad", -.8)
        for k in range(-1, 2, 2):
            p.box(392 + k * 20 - 8, 118, 392 + k * 20 + 8, 126, 1., 0., 2)
        for k in range(4):
            p.disc(392, 142 + k * 12, 3, 1., 0., 1)
        return p.bubble("Good evening, Mrs. Whitmore", 254, 100, (376, 108), 24, 220) if t > 1.3 else None
    p.box(0, 0, W, H, .75, None)                            # he's been replaced
    p.box(0, 14, W, 60, .1, 0., 3); p.say("DELI", 330, 14, 36, 1.); p.box(286, 66, 388, 250, .3, 0., 4); p.box(0, 246, W, H, .85, 0., 3)
    p.poly([(286, 66), (232, 84), (232, 268), (286, 250)], .9, 0., 4)
    q = min(t / 1.5, 1)
    side(p, 540 - 170 * q, FLOOR, 150, s.them[1], -1, t if q < 1 else 0, 6, None, "glad")
    pigeon(p, 262, 256, 2.3, 1, 5 * math.sin(t * 5)); p.poly([(200, 218), (226, 218), (222, 254), (204, 254)], 1., 0., 3)
    for k in range(5):
        p.disc(206 + k * 4, 216 - k % 2 * 5, 7, .8, 0., 2)
    seated(p, 88, 160, s.me, "wow" if t < 2 else "mad", .9, (-18, 18), 170, ((-10, -20), (10, -20)))
    p.bubble("Thanks, pal!" if t < 2.3 else "Coo.", 420 if t < 2.3 else 330, 62, (376, 112) if t < 2.3 else (306, 146), 24, 190)


def circle(p, g, t, s):
    if g.has == g.cop:                                      # they've never been in one
        p.box(0, 0, W, H, .4, None); skyline(p, 210, t, .3, 1., t * 34 % 42); p.box(0, 210, W, H, .55, 0., 3)
        for k in range(6):
            p.box((k * 110 - t * 260) % 640 - 70, 234, (k * 110 - t * 260) % 640 - 20, 240, 1., None)
        b = 3 * abs(math.sin(t * 9))
        p.box(52, 76 - b, 376, 226 - b, .92, 0., 4, r=8); p.poly([(376, 122 - b), (424, 122 - b), (456, 170 - b), (472, 178 - b), (472, 226 - b), (376, 226 - b)], .92, 0., 4)
        p.box(70, 92 - b, 358, 172 - b, .1, 0., 3)
        some = [k for k in range(g.n) if k != g.cop][:4]
        for n, k in enumerate(some):
            head(p, 108 + n * 72, 134 - b + 4 * math.sin(t * 4 + n), 26, g.who[k], ("glad", "wow", "shut", "shout")[(n + int(t)) % 4], math.sin(t * 2 + n), .1 * math.sin(t * 4 + n))
        for k in range(9):
            p.line([(78 + k * 34, 92 - b), (78 + k * 34, 172 - b)], 1., 4)
        p.say("POLICE", 214, 180 - b, 36)
        head(p, 410, 146 - b, 18, g.who[g.cop], "glad", 1); p.box(200, 60 - b, 250, 76 - b, 1. if t % .4 < .2 else .3, 0., 3, r=4)
        for x in (112, 410):
            p.disc(x, 232, 21, .1); p.disc(x, 232, 9, .9)
        for k in range(5):
            q = (t * .8 + k / 5) % 1
            p.disc(60 - 90 * q, 112 - 50 * q + 8 * math.sin(k), 9 + 15 * q, 1., .4, 2)
        return p.bubble("Free ride!", 170, 14, (180, 96), 24)
    none, less = g.left_out()                               # everybody else is a little over the park
    p.box(0, 0, W, H, .25, None); p.cairo("7", 456, 50, 3)
    for k in range(26):
        p.disc((k * 97) % W, 16 + (k * 41) % 130, 1 + k % 2, 1., None)
    p.box(190, 150, 322, 258, .85, 0., 3); p.box(182, 138, 330, 154, .85, 0., 3); p.poly([(224, 258), (224, 200), (240, 178), (272, 178), (288, 200), (288, 258)], .25, 0., 3)
    p.box(0, 242, W, H, .5, 0., 3)
    up = [k for k in range(g.n) if k != g.cop and k not in none and k not in less]
    for n, k in enumerate(up):
        x = 256 + (n - (len(up) - 1) / 2) * min(78, 440 / len(up))
        y = 100 + 16 * math.sin(t * 1.5 + n * 1.4) + 90 * (1 - ease(t / 1.4))
        w = g.who[k]
        if w.get("cryptid"):
            p.cryptid(w["cryptid"], x, y + 50, 100, "dance", t); continue
        top = 1. if isinstance(w["top"], str) else w["top"]
        p.limb([(x - 14, y + 34), (x - 32, y + 42), (x + 10, y + 46)], w["pants"], 11); p.limb([(x + 14, y + 34), (x + 32, y + 42), (x - 8, y + 48)], w["pants"], 11)
        p.poly([(x - 16, y), (x + 16, y), (x + 13, y + 36), (x - 13, y + 36)], top)
        for a in (-1, 1):
            p.limb([(x + a * 14, y + 4), (x + a * 25, y + 20), (x + a * 32, y + 34)], top, 7); p.disc(x + a * 32, y + 34, 5, w["skin"])
        head(p, x, y - 16, 17, w, "shut" if n % 2 else "glad", 0, .1 * math.sin(t * 2 + n))
    for n, k in enumerate(none + less):                     # and some aren't
        front(p, (52, 460, 112, 402, 160, 350, 30)[n % 7], FLOOR, 96, g.who[k], None, ((7, 60), (-7, 57)), "mad", 0)
    p.bubble("Are we the arch?" if not none + less else "Must be nice!", 110 if none + less else 256, 108 if none + less else 14, None if not none + less else (56, 162), 24)


def lot(p, g, t, s):
    """47th Street."""
    if g.paid is None and g.his and g.says.startswith(("\u201c", "That")):
        p.box(0, 0, W, H, .9, None)                         # he's still going
        for n in range(-1, 5):
            x = n * 150 - t * 150 % 150
            p.box(x, 14, x + 142, 210, (.7, .5)[n % 2], 0., 3); p.box(x + 14, 78, x + 128, 172, .15, 0., 3); p.say(("GOLD", "CASH")[(n + int(t)) % 2], x + 71, 28, 24, 0.)
        p.box(0, 210, W, H, .8, 0., 3)
        side(p, 396, FLOOR, 164, s.me, 1, t, 6, None, "glad")
        x = 150 + 34 * math.sin(t * 1.6)
        side(p, x, FLOOR, 160, g.dealer, 1, t, 16, [(32, 84), (34, 80)], "shout", .6)
        p.box(x + 44, 96, x + 98, 136, .3, 0., 3, r=5); p.box(x + 50, 101, x + 92, 116, 1., 0., 2)
        words = f"OK! ${g.secret:,}!", "And lunch!", "I\u2019ll throw in a lion!"
        return p.bubble(words[min(int(t / 1.45), 2)], 230, 16, (x + 26, 104), 24, 330)
    if g.paid and g.says == "What a deal!":                 # it goes with everything
        p.box(0, 0, W, H, .92, None); skyline(p, 204, t, .75, .9); p.box(0, 204, W, H, .85, 0., 3)
        for k, x in enumerate((52, 124, 392, 464)):
            front(p, x, FLOOR - 8, 138, dict(s.them[k], shades=not s.them[k].get("cryptid")), None, ((-6, 88), (8, 90)), "wow", (256 - x) / 200)
        x = 256 + 22 * math.sin(t * 1.4)
        front(p, x, FLOOR, 214, s.me, t * .8, ((-25, 54), (25, 54)), "glad", 0, math.sin(t * 5.6))
        p.arc(x, 62, 58, 38, 142, 1., 9); p.arc(x, 62, 61, 38, 142, 0., 2)
        g._jewel(p, x + 5 * math.sin(t * 5.6), 160)
        return
    if g.paid:                                              # he can close now
        beach(p, t); parasol(p, 372, 84, 240); p.cairo("1", 70, 150, 6)
        seated(p, 270, 156, dict(g.dealer, shades=True, glasses=False), "shout" if t % .5 < .25 else "glad", .3, (-26, 26), 176, ((-24, 4), (26, -56)))
        p.limb([(304, 76), (304, 108)], .1, 9); p.cairo("6", 380, 214, 3)
        return p.bubble(f"Cousin! {('Buy the boat', 'They paid it', 'Buy two boats')[int(t / 1.5) % 3]}!", 118, 14, (250, 66), 24, 200)
    p.box(0, 0, W, H, .7, None); p.box(90, 14, 422, 60, 0., 0., 3); p.say("DIAMONDS", 256, 16, 36, 1.)                    # out to lunch
    p.box(90, 64, 422, 256, .85, 0., 4)
    for y in range(74, 250, 12):
        p.line([(94, y), (418, y)], .5, 2)
    p.box(160, 104, 352, 196, 1., 0., 3); p.say("OUT TO LUNCH", 256, 110, 24); p.say("Back in June", 256, 148, 24)
    front(p, 58, FLOOR, 150, s.me, None, ((-15, 46), (20, 78 + 5 * math.sin(t * 14))), "mad", .8)
    q = 470 + 8 * math.sin(t * 3)
    pigeon(p, q, 254, 1.4, -1, 5 * math.sin(t * 7))


def slice_end(p, g, t, s):
    if g.tokens > 5:                                        # give me your tired, your hungry
        p.box(0, 0, W, H, .3, None)
        for k in range(5):                                  # over the harbor
            q = (t * .7 + k * .31) % 1
            x, y = (70, 440, 140, 390, 60)[k], (60, 80, 110, 40, 140)[k]
            for a in range(12):
                b = a * math.pi / 6
                p.line([(x + 46 * q * math.cos(b), y + 46 * q * math.sin(b)), (x + 58 * q * math.cos(b), y + 58 * q * math.sin(b))], 1. - .5 * q, 3)
        skyline(p, 226, t, .15, .45)
        p.poly([(170, 262), (186, 224), (326, 224), (342, 262)], .7, 0., 3)
        p.poly([(216, 226), (224, 128), (240, 112), (272, 112), (288, 128), (300, 226)], .75, 0., 3)
        for a, b in ((232, 226), (250, 226), (272, 226), (288, 226)):
            p.line([(244 + (a - 232) * .4, 124), (a, b)], .4, 2)
        w = 6 * math.sin(t * 5)
        p.limb([(284, 126), (314, 98), (324, 62 + w * .5)], .75, 14); p.limb([(228, 128), (212, 158), (236, 174)], .75, 13); p.poly([(206, 152), (232, 146), (240, 184), (214, 190)], .6, 0., 3)
        head(p, 256, 88, 25, dict(skin=.78, hair="bob", dye=.6), "glad" if t % 1.4 < .7 else "shout", .6)
        for k in range(-3, 4):
            p.poly([(256 + k * 7 - 4, 66 + abs(k)), (256 + k * 7 + 4, 66 + abs(k)), (256 + k * 13, 36 + abs(k) * 5)], .75, 0., 2)
        slice_(p, 330, 36 + w * .5, .72, math.pi + .15 * math.sin(t * 5))
        for k in range(10):
            x = (k * 58 + t * 22) % (W + 40) - 20
            p.arc(x, 244 + k % 2 * 8, 10, 200, 340, 1., 3)
        return p.bubble("Give me your folded!", 128, 60, (230, 96), 24, 160)
    p.box(0, 0, W, H, .92, None)                            # it wasn't wasted
    tiles(p, 0, 262)
    step = lambda x: 90 + int(max(x, 0) / 58) * 22
    for k in range(10):
        p.box(k * 58, 90 + k * 22, W + 4, 262, .7 + .05 * (k % 2), 0., 2)
    x = 60 + 78 * t
    y = step(x) + (6 * abs(math.sin(t * 9)))
    slice_(p, x + 74, step(x + 60) - 26 + 3 * math.sin(t * 9), 1.1, -1.45)
    rat(p, x, y, 1.5, t); p.limb([(0, -8), (W, 186)], .4, 8)
    p.bubble("Finally, a dollar slice", 340, 16, (x + 30, y - 34), 24, 300)


ENDS = dict(Conductor=doors, Turnstile=turnstile, Manspread=bench, Nap=slept, CitiBike=tour, Honk=horns, SpeedWalk=race, Parking=parked, Route=there, Tourist=slides, Pardon=door, WashRotation=circle, Haggle=lot, Pizza=slice_end)
