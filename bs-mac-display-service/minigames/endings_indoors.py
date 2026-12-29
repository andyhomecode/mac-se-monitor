"""How the other games at the NYC Party end: the ones at home, at work, in a store and after dark. endings.py says how that works."""
import math

import numpy as np
from PIL import Image

import kitty
from minigames import galleries
from minigames.endings import FLOOR, cheer, confetti, flashes, notes, pigeon, seated, sign, skyline
from minigames.fighters import TEAMS, called
from minigames.kit import Pen, ease, front, head, side
from screen import H, W, font


def room(p, g=.85, floor=.6):
    p.box(0, 0, W, H, g, None); p.box(0, 232, W, H, floor, 0., 3)


def cat(p, pose, x, foot, t, coat="tabby", times=2, way=1):
    ink, mask = kitty.look(pose, int(t * 8) % 24, coat, kitty.blink(t))
    if way < 0:
        ink, mask = ink[:, ::-1], mask[:, ::-1]
    ink, mask = (np.repeat(np.repeat(a, times, 0), times, 1) for a in (ink, mask))
    p.paste(ink, mask, x - kitty.MID * times, foot - kitty.FLOOR * times)


# -- at work, and in between ------------------------------------------------------------------------------


def lift(p, g, t, s):
    p.box(0, 0, W, H, .5, None)
    for k in range(9):                                      # paneling
        p.box(k * 58 - 4, 60, k * 58 + 48, 224, .62, .3, 2)
    p.box(0, 14, W, 52, .2, 0., 3); p.box(0, 150, W, 158, .95, 0., 2); p.box(0, 232, W, H, .35, 0., 3)
    if g.shut is not None:                                  # all to himself
        p.say(f"{g.want + 1 + int(t * 9)}", 256, 13, 36, 1.); p.poly([(306, 44), (330, 44), (318, 22)], 1.)
        a = t * 7
        p.line([(256, 52), (256, 66)], 0., 2); p.disc(256, 78, 13, .8, 0., 2)
        for k in range(6):
            q = math.pi * (.15 + k * .14) + .1 * math.sin(t * 2)
            p.poly([(256, 88), (256 + 330 * math.cos(q), 88 + 330 * math.sin(q)), (256 + 330 * math.cos(q + .06), 88 + 330 * math.sin(q + .06))], .9, None)
        front(p, 256 + 52 * math.sin(t * 2.4), FLOOR, 160, s.me if s.me is not g.who else s.them[0], t * 1.4, ((-27, 84 + 14 * math.sin(a)), (27, 84 - 14 * math.sin(a))), "glad" if t % 1 < .6 else "shout", math.sin(a), math.sin(a))
        notes(p, t, 96, 170, 3, 90); notes(p, t + .4, 420, 170, 3, 90)
        return
    p.say(f"{max(12 - int(t * 1.2), 1)}", 256, 13, 36, 1.); p.poly([(306, 24), (330, 24), (318, 46)], 1.)
    for row in range(3):                                    # she had friends
        for k in range(6 - row % 2):
            w = s.them[(row * 5 + k) % 9]
            x, y = 44 + k * 86 + row % 2 * 42 + 3 * math.sin(t * 9 + k + row), 92 + row * 44
            head(p, x, y, 25, dict(w, cryptid=None), ("mad", "shut", "ok")[(k + row) % 3], math.sin(t * 2 + k))
            if row == 2:
                p.box(x - 32, y + 26, x + 32, 262, (.3, .8, .55, 1.)[k % 4], 0., 2)
    head(p, 256, 172, 27, dict(skin=.9, hair="bald", dye=0.), "wow", math.sin(t * 7))
    front(p, 352, 262, 208, g.who, None, ((-24, 46), (24, 46)), "glad", -.4)
    for k in range(2):
        p.poly([(284 + k * 128, 172), (318 + k * 128, 172), (322 + k * 128, 250), (280 + k * 128, 250)], (1., .6)[k], 0., 3); p.arc(301 + k * 128, 172, 12, 180, 360, 0., 3)
    p.bubble("Room for one more!" if t < 2.2 else "Is that your elbow?", 190, 56, (330, 80) if t < 2.2 else (250, 152), 24, 330)


def office(p, g, t, s):
    if not g.sent:                                          # nobody knows what they do up there
        p.box(0, 0, W, H, .9, None); p.box(24, 16, 488, 170, .97, 0., 4); skyline(p, 168, t, .6, .8)
        for x in (24, 178, 334, 488):
            p.box(x - 4, 16, x + 4, 170, .9, 0., 2)
        p.box(24, 168, 488, 174, .9, 0., 2); p.box(0, 236, W, H, .5, 0., 3)
        p.box(330, 88, 398, 196, .2, 0., 3, r=12); head(p, 356, 118, 27, s.me, "glad" if t % 2.4 < 2 else "shut", -.6)
        p.poly([(330, 196), (338, 146), (376, 146), (390, 196)], .2)
        p.limb([(342, 190), (270, 178), (206, 172)], .3, 17); p.limb([(342, 196), (262, 184), (190, 176)], .3, 17)
        for x, y in ((200, 152), (184, 156)):
            p.poly([(x - 8, y - 22 + 3 * math.sin(t * 4)), (x + 8, y - 22 + 3 * math.sin(t * 4)), (x + 10, y + 26), (x - 10, y + 26)], .1)
        p.box(96, 190, 430, 206, .5, 0., 3); p.box(112, 206, 414, 256, .4, 0., 3); p.box(148, 212, 378, 248, .95, 0., 2); p.say("VICE PRESIDENT", 263, 214, 24)
        return p.bubble("So what do we make here?", 180, 26, (330, 108), 24, 240)
    if g.sent < 5:                                          # there's always a cake
        room(p, .9); p.box(20, 22, 120, 120, .95, 0., 3)
        for y in range(28, 118, 8):
            p.line([(22, y), (118, y)], .5, 1)
        for k, x in enumerate((60, 146, 366, 452)):
            front(p, x, 246, 160, s.them[k], None, ((-10, 62), (10, 62)), ("glad", "ok", "shut")[k % 3], (256 - x) / 220)
            if not s.them[k].get("cryptid"):
                p.poly([(x - 13, 102), (x + 13, 102), (x + 5 * math.sin(t * 3 + k), 70)], (1., .3)[k % 2], 0., 2); p.disc(x + 5 * math.sin(t * 3 + k), 70, 5, 1.)
        front(p, 256, 246, 164, s.me, None, None, "wow", math.sin(t * 2))
        p.box(104, 188, 408, 246, 1., 0., 4); p.box(104, 230, 408, 256, .6, 0., 3); p.say("SORRY, DOUG", 256, 187, 36)
        confetti(p, t, 18)
        return p.bubble("Who\u2019s Doug?" if t > 1.4 else "To Doug!", 256, 14, (256, 82) if t > 1.4 else (164, 86), 24)
    room(p, .8)                                             # they all wrote back
    p.box(332, 40, 470, 170, .95, 0., 4); p.box(340, 48, 462, 162, .3); p.cairo("7", 438, 74, 1)
    rise = 84 + 76 * ease(t / 2.6)
    for k in range(9):
        q = (t * 1.5 + k * .37) % 1
        p.cairo("S", 24 + (k * 127) % 470, -20 + q * (270 - rise), 2, False, k % 2)
    y = 258 - rise
    head(p, 220 + 10 * math.sin(t * 2), y - 14 + 5 * math.sin(t * 3), 34, s.me, "wow", math.sin(t * 3))
    p.limb([(262, y + 14), (296, y - 40 + 9 * math.sin(t * 9))], .8, 11); p.disc(296, y - 44 + 9 * math.sin(t * 9), 9, s.me["skin"])
    for row in range(int(rise // 26) + 2):
        for k in range(10):
            x = k * 58 - 20 + row % 2 * 28 + 3 * math.sin(k * 5 + row)
            yy = y + row * 26 + 6 * math.sin(k * 2.4 + t * 2) * (row < 2)
            p.box(x, yy, x + 54, yy + 34, (1., .93)[(k + row) % 2], 0., 2); p.line([(x, yy), (x + 27, yy + 18), (x + 54, yy)], 0., 2)
    p.bubble(("Noted.", "Noted again.", "Please advise!")[min(int(t / 1.4), 2)], 120, 18, (204, max(y - 40, 52)), 24)


def bill(p, g, t, s):
    if g.tip > g.right_ + g.step_:                          # to the big spender
        p.box(0, 0, W, 170, .95, None); p.cairo("@", 60, 56, 3); p.box(0, 176, W, H, .55, 0., 2)
        for k in range(16):
            p.arc((k * 61 + t * 30) % (W + 40) - 20, 196 + k % 4 * 17, 10, 200, 340, 1., 3)
        b = 4 * math.sin(t * 2.2)
        for k, x in enumerate((210, 278, 346)):
            front(p, x, 184 + b, 112, dict(s.them[k], top=1., pants=0., shades=not s.them[k].get("cryptid")), None, cheer(t * .5, k) if k == 1 else ((-20, 80), (17, 46)), "glad")
            p.cairo("6", x - 24, 88 + b, 1) if k != 1 else None
        p.poly([(110, 176 + b), (440, 168 + b), (400, 226 + b), (156, 226 + b)], 1., 0., 4); p.say("S.S. TIP", 270, 184 + b, 24)
        p.poly([(396, 168 + b), (420, 116 + b), (424, 168 + b)], .3, 0., 2)
        return p.bubble("Table nine! We love you!", 256, 14, (278, 66), 24, 400)
    if g.tip < g.sum - g.step_ or g.tokens < 5:             # he's working it off
        room(p, .9); p.box(0, 176, W, 262, .7, 0., 4); p.box(150, 168, 362, 188, .95, 0., 3)
        front(p, 256, 250, 190, s.me, None, None, "wow" if t % 2 > 1.5 else "mad", .6 * math.sin(t * 2))
        a = 9 * math.sin(t * 9)
        p.box(150, 176, 362, 262, .9, 0., 4)
        for k in range(12):
            q = (t * .6 + k / 12) % 1
            p.disc(166 + (k * 53) % 184, 176 - 60 * q * (k % 3 == 0), 8 + k % 4 * 3, 1., .3, 2)
        p.oval(216 + a, 128, 296 + a, 168, 1., 0., 3); p.oval(232 + a, 136, 280 + a, 160, None, .4, 2); p.limb([(196, 190), (226 + a, 156)], s.me["skin"], 11); p.limb([(316, 190), (274 - a, 148)], s.me["skin"], 11)
        for x, n, ph in ((66, 15, 0), (446, 12, 2)):        # and there's brunch tomorrow
            for k in range(n):
                q = x + 9 * math.sin(t * 3 + ph) * (k / n) ** 1.6
                p.oval(q - 42, 246 - k * 12 - 8, q + 42, 246 - k * 12 + 8, 1., 0., 2)
        return p.bubble("But the toast was $90!", 256, 14, (262, 70), 24, 330)
    room(p, .92)                                            # they carry him out
    for x in range(0, W, 128):
        p.oval(x + 34, 40, x + 94, 116, .8, 0., 3)
    for k, x in enumerate((34, 104, 408, 478)):
        front(p, x, 250 - 5 * abs(math.sin(t * 8 + k)), 128, s.them[k], None, cheer(t, k), "shout" if k % 2 else "glad")
    j = 8 * abs(math.sin(t * 7))
    for k, x in enumerate((204, 308)):
        front(p, x, FLOOR - (4 if int(t * 7 + k) % 2 else 0), 136, dict(s.them[k + 5], top=1., pants=0.), t, ((-13, 104), (13, 104)), "glad")
    p.box(196, 118 - j, 316, 128 - j, .5, 0., 3); p.box(218, 40 - j, 294, 122 - j, .7, 0., 3)
    seated(p, 256, 92 - j, s.me, "shout", math.sin(t * 3), (-16, 16), 116, ((-36, -76), (36, -76)))
    confetti(p, t, 26)


def scan(p, g, t, s):
    if g.tokens > 5:                                        # does he want a receipt?
        room(p, .9); p.box(20, 60, 132, 250, .5, 0., 4); p.box(34, 74, 118, 134, 0., 0., 3); p.say("THANK", 76, 74, 18, 1.); p.say("YOU!", 76, 100, 18, 1.)
        p.box(40, 150, 112, 160, 0.)
        far = min(t / 2.2, 1)
        front(p, 330, 252, 186, s.me, None, None, "wow", math.sin(t * 4))
        pts = [(76 + 30 * k * .28, 158 + 78 * min(k / 6, 1) + 9 * math.sin(k * .8 + t * 5)) for k in range(31)]
        for k in range(int(far * 30)):                      # it isn't up to him
            (a, b), (c, d) = pts[k], pts[k + 1]
            p.poly([(a, b - 15), (c, d - 15), (c, d + 15), (a, b + 15)], 1., 0., 2)
            if k % 2:
                p.line([(a + 1, b - 6), (a + 6, b - 6)], 0., 2); p.line([(a + 1, b + 4), (a + 5, b + 4)], 0., 2)
        for k in range(int(max(t - .7, 0) * 4.2)):          # around and around
            if k < 9:
                y = 236 - k * 15
                p.poly([(290 - k % 2 * 4, y - 9), (372, y - 16 - k % 2 * 4), (372, y - 1 - k % 2 * 4), (290 - k % 2 * 4, y + 6)], 1., 0., 2)
                for a in range(4):
                    p.line([(300 + a * 17, y - 4), (308 + a * 17, y - 5)], 0., 2)
        return p.bubble("Would you like a receipt?", 270, 14, (110, 76), 24, 360)
    room(p, .3, .5)                                         # it's called somebody
    lit = t % .5 < .25
    for a in (-1, 1):
        p.poly([(256 + a * 200, 14), (256 + a * 200 + (90 if lit else -60), 262), (256 + a * 200 + (190 if lit else 40), 262)], .75, None)
    p.box(52, 62, 190, 250, .8, 0., 4); p.box(66, 76, 176, 150, 0., 0., 3)
    for x in (96, 146):
        p.disc(x, 104, 13, 1.); p.disc(x + 5, 106, 5, 0.); p.line([(x - 16, 82 if x > 120 else 92), (x + 14, 92 if x > 120 else 82)], 1., 4)
    p.arc(121, 150, 18, 200, 340, 1., 4); p.disc(121, 50, 14, 1. if lit else .3, 0., 3)
    p.limb([(188, 170), (236, 150), (282, 172 + 4 * math.sin(t * 20))], .6, 13)
    front(p, 352, 268, 156, s.me, None, ((-20, 92), (20, 92)), "wow", math.sin(t * 5))
    p.poly([(290, 144), (414, 144), (422, 256), (282, 256)], .95, 0., 3); p.say("THANK", 352, 152, 24); p.say("YOU", 352, 180, 24); p.arc(352, 144, 36, 180, 360, 0., 4)
    if lit or t > 1:
        p.bubble("Unexpected shopper in the bagging area!", 336, 14, (180, 80), 24, 330)


def around(p, g, t, s):
    if g.out:                                               # from the judges
        p.box(0, 0, W, H, .92, None)
        for x in range(0, W, 64):
            p.box(x, 14, x + 34, 200, .82, None)
        p.box(0, 214, W, H, .8, 0., 3); p.poly([(30, 226), (190, 226), (214, 258), (6, 258)], .4, 0., 2)
        up = min(t / .5, 1)
        front(p, 110, 248 - 40 * math.sin(math.pi * up), 176, s.me, None, ((-24, 106), (24, 106)), "glad", .3)
        score = ("10", "9.9", "2") if g.tokens > 7 else ("7.5", "8", "1")
        for k, x in enumerate((262, 352, 442)):
            front(p, x, 262, 140, s.them[k], None, ((-10, 104), (10, 104)) if t > .8 + k * .5 else None, "glad" if k < 2 else "mad", -.8)
            if t > .8 + k * .5:
                p.box(x - 38, 78, x + 38, 124, 1., 0., 3, r=4); p.say(score[k], x, 78, 36)
        p.box(216, 206, W + 4, 262, .6, 0., 3)
        for x, w in ((262, "NY"), (352, "NY"), (442, "NJ")):
            p.say(w, x, 218, 24)
        return
    room(p, .75)                                            # he's got used to it
    p.box(120, 14, 392, 246, .95, 0., 5); p.box(108, 14, 122, 246, .4, 0., 3); p.box(390, 14, 404, 246, .4, 0., 3)
    a = t * 2.4
    for k in range(4):
        q = math.cos(a + k * math.pi / 2)
        if math.sin(a + k * math.pi / 2) < 0:
            p.line([(256 + 130 * q, 18), (256 + 130 * q, 242)], .5, 5)
    x = 256 + 84 * math.cos(a + .8)
    old = dict(s.me, beard=False, dye=1.)
    side(p, x, 242, 170, old, -1 if math.sin(a + .8) > 0 else 1, t, 7, None, "shut")
    p.poly([(x - 14, 108), (x + 14, 108), (x + 9, 160), (x + 3 * math.sin(t * 5), 190), (x - 9, 160)], 1., 0., 2)
    for k in range(4):
        q = math.cos(a + k * math.pi / 2)
        if math.sin(a + k * math.pi / 2) >= 0:
            p.line([(256 + 130 * q, 18), (256 + 130 * q, 242)], .1, 6)
    p.box(250, 14, 262, 246, .5, 0., 2)
    p.box(412, 60, 504, 142, 1., 0., 3); p.say("DAY", 458, 62, 24); p.say(412 + int(t * 9), 458, 90, 36)
    front(p, 50, FLOOR, 146, s.them[0], None, ((-12, 46), (26, 66)), "ok", .9); p.box(76, 148, 104, 162, .8, 0., 2)
    p.bubble("Lunch!", 62, 34, (54, 100), 24)


# -- home ----------------------------------------------------------------------------------------------------


def flat(p, g, t, s):
    if g.tokens > 5:                                        # it won't be on the market long
        wall = getattr(s, "wall", None)
        if wall is None:
            wall = s.wall = Image.composite(g.after_, g.before, g.been).crop((0, 0, W, 316)).resize((W, 224), Image.BOX)
        p.im.paste(wall, (0, 11)); p.box(0, 234, W, H, .8, 0., 3)
        front(p, 256, FLOOR, 160, dict(s.them[0], top=.15, pants=.15), None, ((-24, 84 + 5 * math.sin(t * 4)), (24, 72)), "glad" if t % .6 > .25 else "shout", math.sin(t * 2))
        for k, x in enumerate((60, 118, 398, 456)):
            front(p, x, FLOOR, 148, s.them[k + 1], None, None, ("wow", "ok")[k % 2], (256 - x) / 200)
        sign(p, "$4,200 A MONTH", 256, 220, 24, 0., 1.)
        return p.bubble("All new everything!" if t < 1.7 else "Is that a cat?" if any(k == "cat" for k, _, _ in g.things) else "Was that a window?", 200 if t < 1.7 else 330, 14, (250, 88) if t < 1.7 else (392, 100), 24, 300)
    p.box(0, 0, W, H, .95, None)                            # the tenants have met
    for k in range(3):
        p.box(k * 180 - 10, 14, k * 180 + 162, 204, (.6, .75, .5)[k], 0., 3)
        for a in range(3):
            for b in range(2):
                p.box(k * 180 + 14 + a * 48, 32 + b * 78, k * 180 + 44 + a * 48, 80 + b * 78, .15 if (a + b + k) % 3 else 1., 0., 2)
    p.box(0, 204, W, H, .85, 0., 3)
    for k in range(5):
        x = (k * 124 + t * 62) % 620 - 60
        side(p, x, FLOOR, 134, s.them[k], 1, t + k, 6, [(12, 88 + 4 * math.sin(t * 8 + k)), (14, 60)], "shout" if (int(t * 3) + k) % 2 else "mad")
        y = 116 - 6 * math.sin(t * 8 + k)
        p.limb([(x + 17, y + 24), (x + 17, y - 26)], .9, 5); p.box(x - 40, y - 90, x + 74, y - 24, 1., 0., 3)
        for n, w in enumerate((("NO", "HEAT"), ("HE", "MISSED"), ("MICE", "PAY"), ("PAINT", "THIS"), ("SOUP", "ALSO"))[k]):
            p.say(w, x + 17, y - 88 + n * 29, 24)


def hair(p, g, t, s):
    if g.tokens > 5:                                        # and he's on the cover
        p.box(0, 0, W, H, .25, None)
        if not hasattr(s, "photo"):
            q = Pen()
            seen, g.visitor = g.visitor, None
            g.draw(q)
            g.visitor = seen
            s.photo = q.im.crop((130, 24, 382, 262)).resize((208, 196), Image.BOX)
        up = ease(t / .4)
        x, y = 256, 262 - 246 * up
        p.box(x - 112 + 8, y + 8, x + 112 + 8, y + 270, 0., None); p.box(x - 112, y, x + 112, y + 270, 1., 0., 3); p.im.paste(s.photo, (x - 104, round(y + 46)))
        p.say("HAIR", x, y - 5, 48); p.box(x - 104, y + 46, x + 104, y + 242, None, 0., 2)
        for k, (w, a, b) in enumerate((("10 CUTS", 74, 70), ("YOUR MOM", 74, 98), ("WILL CRY", 74, 126), ("$1.95", 442, 70), ("THE CITY\u2019S", 442, 98), ("FRESHEST", 442, 126))):
            p.say(w, a, b, 24, 1.)
        flashes(p, t, ((60, 40), (460, 30), (40, 200), (470, 210)))
        return
    room(p, .9)                                             # it's winter anyway
    for k in range(3):
        p.box(40 + k * 170, 30, 142 + k * 170, 150, .97, 0., 3); p.line([(60 + k * 170, 120), (120 + k * 170, 50)], .7, 3)
    x = 256
    p.poly([(x - 96, 262), (x - 70, 226), (x + 70, 226), (x + 96, 262)], .4); p.box(x - 16, 206, x + 16, 232, g.who["skin"], 0., 2)
    head(p, x, 182, 44, g.who, "glad" if t > 2.3 else "wow", math.sin(t * 2))
    y = 148
    for k in range(5):                                      # one after the other
        q = min(max(t - .3 - k * .5, 0) / .25, 1)
        if q <= 0:
            break
        yy = y - 170 * (1 - q) + 2 * math.sin(t * 6 + k)
        dx = 5 * math.sin(k * 2.2)
        if k % 2:
            p.cap(x + dx - 40, yy - 34, x + dx + 40, yy + 26, 180, 360, .9, 0., 3); p.box(x + dx - 42, yy - 10, x + dx + 42, yy + 4, .3, 0., 3); p.disc(x + dx, yy - 36, 7, 1.)
        else:
            p.poly([(x + dx - 34, yy), (x + dx - 27, yy - 34), (x + dx, yy - 27), (x + dx + 27, yy - 34), (x + dx + 34, yy)], .5, 0., 3); p.oval(x + dx - 62, yy - 8, x + dx + 62, yy + 8, .5, 0., 3)
        y -= 24
    p.bubble("Nobody will know", 412, 60, (300, 166), 24, 150) if t > 2.3 else None


def party(p, g, t, s):
    p.box(0, 0, W, H, .8, None)
    for x in range(0, W, 64):
        p.line([(x, 0), (x, 214)], .65, 2)
    p.box(150, 26, 362, 128, .1, 0., 4)
    for k in range(12):
        h = 20 + (k * 29) % 58
        p.box(154 + k * 17, 126 - h, 169 + k * 17, 126, .35, None)
        for b in range(int(h // 12)):
            p.box(159 + k * 17, 130 - h + b * 12, 163 + k * 17, 134 - h + b * 12, 1. if (k + b + int(t)) % 3 else .3, None)
    p.box(0, 214, W, H, .5, 0., 3)
    if g.tokens > 5:                                        # and he's in front
        for k in range(6, -1, -1):
            x = 420 - k * 66 + 40 * math.sin(t * .9)
            kick = abs(math.sin(t * 5)) ** 6
            side(p, x, FLOOR - 5 * abs(math.sin(t * 5 + k)), 150, s.me if k == 0 else s.them[k - 1], 1, t, 5, [(28, 74), (28, 70)] if k else [(20, 98), (26, 84)], ("shout", "glad")[(k + int(t * 2)) % 2], .25 * math.sin(t * 5), (.9 * kick, -.2))
        notes(p, t, 256, 110, 5, 420)
        return
    for k in range(5):                                      # they're having a nice time over there
        front(p, 300 + k * 46, 220, 92, s.them[k], None, None, ("glad", "shout")[(k + int(t * 2)) % 2], math.sin(t + k))
    front(p, 148, FLOOR, 172, s.me, None, ((-12, 48), (14, 66)), "shout" if t < 1.6 and t % .4 < .2 else "ok", .9); p.cairo("6", 176, 134, 1)
    p.poly([(248, 214), (308, 214), (298, 258), (258, 258)], .6, 0., 3)
    for k in range(-5, 6):
        a = k * .27 + .05 * math.sin(t * 3 + k)
        p.limb([(278, 214), (278 + 40 * math.sin(a), 214 - 52 * math.cos(a)), (278 + 74 * math.sin(a * 1.2), 206 - 82 * math.cos(a * 1.5))], .4, 7)
    p.bubble("So, what do you do?", 150, 14, (150, 82), 24, 300) if t < 1.9 else p.bubble("I make air. You?", 340, 20, (284, 120), 24, 300)


# -- food -----------------------------------------------------------------------------------------------------


def _bec(p, x, y, s=1.):
    """Bacon, egg and cheese."""
    p.cap(x - 44 * s, y - 40 * s, x + 44 * s, y + 24 * s, 180, 360, .75, 0., 3)
    p.poly([(x - 46 * s, y - 8 * s), (x + 46 * s, y - 8 * s), (x + 30 * s, y + 8 * s), (x + 16 * s, y - 2 * s), (x, y + 10 * s), (x - 20 * s, y - 2 * s)], .95, 0., 2); p.limb([(x - 42 * s, y + 4 * s), (x + 42 * s, y + 4 * s)], .35, 7 * s)
    p.box(x - 42 * s, y + 9 * s, x + 42 * s, y + 24 * s, .75, 0., 3, r=6)


def sandwich(p, g, t, s):
    w = g.them[max(g.n - 1, 0) % 6]
    if g.done and g.tokens > 4:                             # it was that good
        p.box(0, 0, W, H, .92, None); skyline(p, 270 + 34 * t, t, .65, 1.)
        for k in range(5):
            x, y = (k * 131 + 20) % W, (k * 71 + t * 46) % 300 - 20
            for a in (-26, 0, 26):
                p.disc(x + a, y + abs(a) * .3, 24 - abs(a) * .2, 1., None)
        x, y = 256 + 26 * math.sin(t * 1.3), 226 - 5 * t + 5 * math.sin(t * 5)
        for a in (-1, 1):                                   # wings
            q = .35 * math.sin(t * 9)
            for k in range(4):
                b = -.2 - k * .3 + q
                p.limb([(x + a * 16, y - 96), (x + a * (16 + (92 - k * 12) * math.cos(b)), y - 96 + (92 - k * 12) * math.sin(b))], 1., 15 - k, .3)
        front(p, x, y, 150, w, None, ((-11, 76), (11, 76)), "shut", 0, .5 * math.sin(t * 2)); _bec(p, x, y - 104, .42)
        p.oval(x - 26, y - 178, x + 26, y - 164, None, 0., 7); p.oval(x - 25, y - 177, x + 25, y - 165, None, 1., 3)
        return p.bubble("Salt, pepper, ketchup\u2026", 108, 14, (x - 16, y - 122), 24, 200)
    p.box(0, 0, W, H, .9, None)                             # somebody was hungry
    for y in (60, 122):
        p.box(0, y, W, y + 6, .3)
        for k in range(23):
            h = 20 + (k * 7 + y) % 26
            p.box(4 + k * 22, y - h, 20 + k * 22, y, (1., .3, .7, .1, .85)[(k * 3 + y) % 5], 0., 1)
    front(p, 420, 262, 186, w, None, ((-18, 46), (18, 46)), "mad" if t > 1.2 else "wow", -.9)
    p.box(0, 212, W, H, .55, 0., 3)
    p.poly([(110, 254), (134, 216), (354, 216), (378, 254)], 1., 0., 2); _bec(p, 286, 226, 1.); p.disc(322, 200, 17, 1., None); p.disc(334, 222, 14, 1., None)
    for k in range(6):
        p.disc(318 + k * 9, 240 + k % 3 * 5, 3, .7, 0., 1)
    cat(p, "wash" if t % 3 > 1.4 else "sit", 170, 242, t, g.coat, 2)
    p.bubble("Where\u2019s my sandwich?" if t < 2 else "Prrp.", 330 if t < 2 else 240, 14, (406, 92) if t < 2 else (188, 118), 24, 330)


# -- after dark --------------------------------------------------------------------------------------------------


def block(p, g, t, s):
    if g.tokens > 6:                                        # the neighbors aren't complaining, the neighbors are dancing
        p.box(0, 0, W, H, .15, None); p.cairo("7", 470, 40, 2)
        for k in range(24):
            p.disc((k * 97) % W, 14 + (k * 41) % 60, 1 + k % 2, 1., None)
        for k in range(6):
            a = t * 7 + k * 1.1
            x, wide, h = 48 + k * 84, 58, (118, 158, 100, 176, 128, 108)[k]
            lean, hop = 13 * math.sin(a), 11 * abs(math.sin(a))
            foot = 240 - hop
            q = lambda u, v: (x + u + lean * v / h, foot - v)
            for d in (-1, 1):                               # it's got legs
                p.limb([q(d * 14, 4), (x + d * (17 + 4 * math.sin(a)), 252)], .9, 7)
                p.limb([q(d * 30, h * .55), (x + d * 44 + lean * .5, foot - h * .55 - 26 * math.sin(a * d + k)), (x + d * 38 + lean, foot - h * .55 - 46 - 16 * math.sin(a * d + k))], .9, 6)
            g_ = (.75, .5, .9, .65)[k % 4]
            p.poly([q(-wide / 2, 0), q(wide / 2, 0), q(wide / 2, h), q(-wide / 2, h)], g_, 0., 3)
            if k in (1, 3):
                p.poly([q(-14, h), q(14, h), q(0, h + 26)], g_, 0., 3); p.line([q(0, h + 24), q(0, h + 40)], .9, 3)
            for d in (-1, 1):
                p.disc(*q(d * 12, h - 24), 8, 1., 0., 2); p.disc(*q(d * 12 + 3 * math.sin(a), h - 24), 3, 0., None)
            p.cap(*(v - 11 for v in q(0, h - 46)), *(v + 11 for v in q(0, h - 46)), 0, 180, 0., 0., 1)
            for b in range(int((h - 66) // 20)):
                for d in (-16, 0, 16):
                    p.poly([q(d - 5, 8 + b * 20), q(d + 5, 8 + b * 20), q(d + 5, 19 + b * 20), q(d - 5, 19 + b * 20)], 1. if (b + d + int(t * 4)) % 3 else .1, 0., 1)
        p.box(0, 250, W, H, .5, 0., 3); notes(p, t, 256, 86, 5, 460)
        return
    p.box(0, 0, W, H, .5, None); p.box(0, 222, W, H, .75, 0., 3)                                                          # the lights are on
    p.line([(476, 0), (476, 30)], 0., 2); p.disc(476, 46, 17, .8, 0., 3)
    for x in (54, 128, 440):
        p.box(x - 30, 156, x + 30, 164, .8, 0., 2); p.line([(x - 22, 164), (x - 22, 224)], 0., 4); p.line([(x + 22, 164), (x + 22, 224)], 0., 4)
        for d in (-14, 14):
            p.box(x + d - 9, 126, x + d + 9, 150, .4, 0., 2); p.line([(x + d - 7, 126), (x + d - 7, 98)], 0., 3); p.line([(x + d + 7, 126), (x + d + 7, 98)], 0., 3)
    a = t * 6
    x = 278 + 46 * math.sin(t * 1.5)
    p.limb([(x + 34, 118 - 20 * math.sin(a)), (x + 52, 234)], .9, 5); p.poly([(x + 40, 228), (x + 64, 228), (x + 74, 256), (x + 34, 256)], .8, 0., 2)
    front(p, x, FLOOR, 158, dict(skin=.88, hair="bun", dye=.95, glasses=True, top=.7, pants=.3, skirt=True), t * 1.2, ((-28, 88 + 14 * math.sin(a)), (22, 80 + 12 * math.sin(a))), "shout" if t % 1.2 < .7 else "glad", math.sin(a), math.sin(a) * 1.2)
    notes(p, t, 400, 130, 3, 90)
    p.bubble("NOW they play my song!", 256, 14, (x - 6, 82), 24, 400)


def rope(p, g, t, s):
    if g.tokens > 5:                                        # everybody else has been here since ten
        p.box(0, 0, W, H, .2, None)
        for y in range(14, 220, 16):
            p.line([(0, y), (W, y)], .12, 2)
        size = next(z for z in (36, 24, 18) if font(z, "Geneva", "bold").getlength(g.club) < 262)
        p.box(238, 22, 504, 70, 0., 1. if t % 1.7 > .08 else .4, 3, r=8); p.say(g.club, 371, 24 + (36 - size) * .6, size, 1.)
        p.box(392, 84, 474, 236, .9, 0., 4); p.box(402, 94, 464, 236, 1. if int(t * 5) % 2 else .6, None); p.box(0, 232, W, H, .5, 0., 3)
        for k in range(5):
            front(p, 28 + k * 44, 238, 136, s.them[k], None, ((7, 60), (-7, 57)) if k % 2 else None, ("mad", "shut", "ok")[k % 3], .9)
        front(p, 350, 252, 186, dict(skin=s.them[7]["skin"], hair="bald", dye=0., shades=True, top=.05, pants=.05), None, ((-24, 62), (13, 46)), "ok", -.5)
        x = min(200 + 78 * t, 452)
        up = 40 * ease((t - .4) / .4) * (1 - ease((t - 2.6) / .4))
        p.box(244, 190, 252, 250, .9, 0., 2); p.disc(248, 188, 7, 1.); p.line([(248, 194), (280, 216 - up), (310, 158 + 16 - up * .3)], .9, 6)
        side(p, x, 256, 160, g.me, 1, t if x < 452 else 0, 5, [(-15, 62), (17, 60)], "glad")
        return p.bubble("Right this way", 112, 26, (322, 84), 24)
    p.box(0, 0, W, H, .8, None); skyline(p, 190, t, .6, .8); p.cairo("@", 440, 50, 3)                                    # it's morning, and they're better than he was
    p.box(0, 190, W, 216, .9, 0., 2); p.box(0, 216, W, H, .55, 0., 3)
    beat = int(t * 2.6)
    pose = beat % 4
    dx = (-26, 0, 26, 0)[pose] * ease((t * 2.6 % 1) * 3)
    for k in range(5):
        x = (70, 150, 362, 442, 256)[k]
        y = (244, 226, 226, 244, 0)[k]
        if y:
            pigeon(p, x + dx, y - 12 * abs(math.sin(t * 2.6 * math.pi)), 1.35, 1 if pose < 2 else -1, 5 * math.sin(t * 16))
    late = t - .3
    a = math.sin(late * 2.6 * math.pi)
    front(p, 256 + dx * .7, 256, 158, g.me, None, ((-28, 84 + 14 * a), (28, 84 - 14 * a)), "wow" if pose == 3 else "ok", a, a * .8)
    p.bubble("Five, six, seven, COO", 170, 14, (152, 150), 24, 330)


def wall(p, g, t, s):
    if g.far < 60:                                          # less is more
        return galleries.opening(p, ["blank"], s.them[:4], (galleries.SEEN["blank"], "So brave"), t)
    p.box(0, 0, W, H, .9, None)                             # all the way to 241st Street
    skyline(p, 256, t, .7, 1.15, 8 * math.sin(t * .3))
    for k in range(7):
        x = k * 96 - 30
        p.box(x, 196, x + 14, 262, .4, 0., 2); p.line([(x + 7, 200), (x + 100, 256)], .3, 4)
    p.box(0, 178, W, 198, .35, 0., 3)
    for k in range(27):
        p.line([(k * 20, 180), (k * 20 + 10, 196)], .8, 1)
    if not hasattr(s, "tag"):
        s.tag = g.paint.im.crop((66, 40, 506, 336)).resize((166, 92), Image.BOX).point(lambda v: 255 if v > 70 else 0)
    x0, b = 540 - 250 * t, 2 * abs(math.sin(t * 15))
    for k in range(5):
        x = x0 + k * 240
        if -240 < x < W + 10:
            p.box(x, 66 - b, x + 232, 172 - b, .93, 0., 4, r=5)
            for d in (10, 196):
                p.box(x + d, 82 - b, x + d + 26, 170 - b, .75, 0., 2); p.box(x + d + 5, 90 - b, x + d + 21, 122 - b, .2, 0., 1)
            for d in (40, 192):
                p.disc(x + d, 172, 9, .1); p.disc(x + d, 172, 3, .9)
            p.im.paste(0, (round(x + 33), round(74 - b)), s.tag)
    p.box(0, 176, W, 182, .1, None)
    for k, x in enumerate((60, 420)):
        front(p, x, 262, 72, s.them[k], None, cheer(t, k), "shout")
    p.bubble("That\u2019s MINE!" if t > .8 else "Here it comes!", 160, 14, (78, 192), 24, 300)


def bout(p, g, t, s):
    won = 1 - g.down if g.down is not None else (0 if g.hp[0] > g.hp[1] else 1)
    if g.down is None or s.coin < .4:                                                  # they only needed to talk
        p.box(0, 0, W, H, .35, None)
        for a in (-1, 1):
            p.poly([(256 + a * 256, 11), (256 + a * 160, 11), (256 + a * 236, 210), (256 + a * 256, 210)], .7, 0., 3)
        p.limb([(256, 11), (256, 40)], .9, 3); p.poly([(236, 40), (276, 40), (292, 62), (220, 62)], .9, 0., 3); p.poly([(222, 62), (290, 62), (380, 220), (132, 220)], .6, None)
        for k, x in ((0, 128), (1, 384)):
            f = 1 if k == 0 else -1
            y = 134 + 3 * math.sin(t * 3 + k * 2)
            g.who[k][1](p, x, y, f)
        p.poly([(76, 214), (436, 214), (470, 262), (42, 262)], 1., 0., 3)
        for k in range(8):
            for n in range(2):
                if (k + n) % 2:
                    p.box(66 + k * 48, 220 + n * 20, 112 + k * 48, 238 + n * 20, .5, None)
        p.box(250, 186, 262, 220, 1., 0., 2); q = 3 * math.sin(t * 11); p.poly([(249, 184), (263, 184), (256 + q, 162)], 1., 0., 2)
        for x in (196, 316):
            p.cairo("6", x, 206, 3)
        return p.bubble("You fight beautifully" if t < 2 else "No, YOU do", 230 if t < 2 else 300, 14, (150, 96) if t < 2 else (362, 96), 24, 330)
    p.box(0, 0, W, H, .3, None)                             # it's all over the front page
    if not hasattr(s, "page"):
        q = s.page = Pen(.97, 360, 238)
        q.box(0, 0, 359, 237, None, 0., 3); q.say("The Daily Punch", 180, 0, 36, 0., .5, "New York"); q.line([(10, 42), (350, 42)], 0., 2)
        name, other = called(g.who[won][0]), called(g.who[1 - won][0])
        head_ = f"{name} WIN{'S' * (g.who[won][0] not in TEAMS)}!".upper()
        size = next((z for z in (48, 36, 24, 18) if font(z, "Geneva", "bold").getlength(head_) < 344), 14)
        q.say(head_, 180, 44 + (48 - size) * .5, size); q.box(12, 102, 184, 230, .7, 0., 2)
        pic = Pen(.7, 200, 200); g.who[won][1](pic, 100, 104, 1); q.im.paste(pic.im.crop((14, 36, 186, 164)), (12, 102)); q.box(12, 102, 184, 230, None, 0., 2)
        for k, w in enumerate(((other + ":").upper(), "\u201cI slipped", "on a knish\u201d")):
            z = 24 if font(24, "Geneva", "bold").getlength(w) < 164 else 18 if font(18, "Geneva", "bold").getlength(w) < 164 else 12
            q.say(w, 194, 104 + k * 30, z, 0., 0)
        for k in range(3):
            q.line([(196, 204 + k * 10), (346 - k * 20, 204 + k * 10)], .3, 3)
    k = ease(t / .8)
    wide, high = max(round(360 * k), 4), max(round(238 * k), 4)
    turn = 900 * (1 - k)
    im = s.page.im.resize((wide, high), Image.BILINEAR).rotate(turn + 3, expand=True); mask = Image.new("L", (wide, high), 255).rotate(turn + 3, expand=True)
    p.im.paste(im, (256 - im.width // 2, 136 - im.height // 2), mask)


ENDS = dict(Elevator=lift, Office=office, Brunch=bill, SelfScan=scan, Revolving=around, Landlord=flat, ShapeUp=hair, Cocktail=party, Bodega=sandwich, DJ=block, Club=rope, Tag=wall, Fighter=bout)


# -- December, and the trains ----------------------------------------------------------------------------------------


def _suit(p, u):
    """A hat, and what goes with it, for front()'s hold."""
    def dressed(P, bob):
        hx, hy = P(0, 98 + bob)
        r = 12 * u
        p.box(*P(-11, 52), *P(11, 48), 0., None); p.box(*P(-12, 45), *P(12, 41), 1., 0., 2)
        p.poly([(hx - r, hy), (hx + r, hy), (hx + r * 1.5, hy - r * .5), (hx, hy - r * 1.6)], .35, 0., 2); p.disc(hx + r * 1.5, hy - r * .3, r * .34, 1., 0., 2); p.box(hx - r * 1.15, hy - r * .15, hx + r * 1.15, hy + r * .35, 1., 0., 2, r=3)
    return dressed


def santas(p, g, t, s):
    red = dict(top=.35, pants=.35, skirt=False, beard=True, dye=1., hair="side")
    if g.tokens > 6:                                        # the real one has seen them
        p.box(0, 0, W, H, .15, None); p.cairo("7", 60, 56, 3)
        for k in range(34):
            p.disc((k * 71 + t * 14) % W, (k * 53 + t * 40) % 262, 2, 1., None)
        x, y = 600 - 118 * t, 84 + 12 * math.sin(t * 3)
        for k in range(3):                                  # they've seen better parties
            a = x - 100 - k * 74
            b = y + 14 + 6 * math.sin(t * 9 + k)
            for d in (-16, -8, 10, 18):
                p.line([(a + d, b + 8), (a + d + 9 * math.sin(t * 13 + d), b + 30)], .8, 4)
            p.oval(a - 26, b - 10, a + 24, b + 13, .7, 0., 2); p.limb([(a - 20, b - 2), (a - 32, b - 20)], .7, 8); p.oval(a - 48, b - 30, a - 24, b - 14, .7, 0., 2); p.disc(a - 48, b - 22, 4, 1. if k == 2 else .1)
            p.line([(a - 30, b - 28), (a - 26, b - 46), (a - 38, b - 52)], .9, 3); p.line([(a - 26, b - 46), (a - 14, b - 50)], .9, 3)
        p.line([(x - 270, y + 12), (x - 30, y + 10)], .9, 2)
        p.poly([(x - 40, y - 6), (x - 28, y + 32), (x + 50, y + 32), (x + 64, y - 30), (x + 44, y - 6)], .4, 1., 3); p.line([(x - 54, y + 40), (x + 58, y + 40), (x + 70, y + 30)], 1., 4)
        front(p, x + 8, y + 54, 104, dict(s.them[0], **red) | dict(cryptid=None, glasses=True, skin=.95), None, ((-24, 72 + 6 * math.sin(t * 14)), (14, 54)), "mad", -.6, 0, _suit(p, 1.04))
        for k in range(5):
            h = (66, 92, 54, 80, 62)[k]
            p.box(k * 108 - 10, 258 - h, k * 108 + 96, 262, (.4, .55, .35, .5, .45)[k], 0., 3); p.box(k * 108 + 60, 240 - h, k * 108 + 80, 260 - h, .3, 0., 2)
        for k in range(4):                                  # and there's coal for all of them
            q = (t * .9 + k * .27) % 1
            p.disc(x + 40 + k * 20 + 60 * q, y + 40 + 130 * q * q, 6, 0., 1., 1)
        return p.bubble("NONE of them are mine!", min(max(x, 150), 370), 150, (min(max(x, 60), 450), y + 30), 24, 240) if x < 500 else None
    p.box(0, 0, W, H, .8, None); p.box(0, 214, W, H, .55, 0., 3)                                                          # the last PATH train
    for y in range(20, 210, 16):
        p.line([(0, y), (W, y)], .65, 1)
    sign(p, "HOBOKEN", 256, 13, 24, 0., 1.)
    p.box(14, 196, 498, 210, .9, 0., 3)
    for k, x in enumerate((56, 134, 212, 300, 378, 456)):
        me = k == 3
        w = s.me if me else dict(s.them[k], **red)
        if not w.get("cryptid"):
            seated(p, x, 164, w, "wow" if me and t % 2.6 < 2.2 else "shut", math.sin(t * 2) if me else (-.8, .8)[k % 2], (-16, 16), 150)
            if not me or t > .1:
                y = 164 - 6 - 70.5 - 11
                p.poly([(x - 16, y), (x + 16, y), (x + 28, y + 6), (x, y - 24)], .35, 0., 2); p.disc(x + 28, y + 8, 6, 1.); p.box(x - 20, y - 4, x + 20, y + 5, 1., 0., 2, r=3)
        else:
            seated(p, x, 164, w)
        if not me:
            q = (t * .5 + k * .3) % 1
            p.say("Z", x + 18 + 14 * q, 78 - 24 * q, 18)


def posters(p, g, t, s):
    if g.tokens > 0:                                        # he talks to millions
        for y in range(0, 262, 16):
            p.box(0, y, W, y + 16, .93, .7, 1)
        p.box(0, 232, W, H, .7, 0., 3); p.box(16, 96, 172, 250, .4, 0., 4); p.box(28, 108, 160, 188, .97, 0., 3)
        head(p, 92, 152, 30, dict(s.me, hair="cap", dye=.1), "shout" if t % .3 < .18 else "ok", .5); p.limb([(134, 188), (118, 168)], .1, 5); p.disc(116, 166, 7, .3); p.box(28, 188, 160, 196, .1)
        p.box(40, 204, 148, 238, 1., 0., 2); p.say("MTA", 94, 204, 24)
        p.box(196, 14, 232, 44, .5, 0., 3); p.poly([(204, 44), (224, 44), (244, 74), (184, 74)], .8, 0., 3)
        for k, x in enumerate((262, 334, 406, 474)):
            front(p, x, FLOOR, 142, s.them[k], None, ((-6, 94), (17, 46)) if (k + int(t)) % 2 else ((-24, 72), (24, 72)), ("wow", "mad", "ok")[(k + int(t * 1.4)) % 3], math.sin(t * 2 + k))
            p.loud("?", x + 22, 74 + 5 * math.sin(t * 5 + k), 36, 1., 0.) if (k + int(t * 2)) % 2 else None
        words = "KRRSH\u2026 the F mmf grbl", "krrk\u2026 TRANSFER at bzzt", "fffft\u2026 thank you"
        return p.bubble(words[min(int(t / 1.45), 2)], 380, 14, (238, 62), 24, 262)
    p.box(0, 0, W, 150, .95, None); p.box(0, 150, W, H, .6, 0., 2)                                                        # it does end somewhere
    for k in range(14):
        p.arc((k * 61 + t * 22) % (W + 40) - 20, 170 + k % 4 * 22, 10, 200, 340, 1., 3)
    p.box(0, 206, 372, 224, .85, 0., 3)
    for x in range(20, 372, 70):
        p.box(x, 224, x + 14, 262, .5, 0., 2)
    p.box(94, 96, 106, 206, .6, 0., 2); sign(p, "CANARSIE PIER", 104, 60, 24, 0., 1.)
    front(p, 242, 208, 128, s.me, None, None, "wow", .9); p.cairo("_", 280, 192, 2)
    front(p, 336, 208, 124, dict(s.them[0], hair="cap", beard=True), None, ((14, 60), (20, 66)), "ok", -.6 if t > 1 else .8)
    q = 3 * math.sin(t * 3)
    p.line([(350, 132), (438, 86 + q)], 0., 4); p.line([(438, 86 + q), (446, 214 + q)], 0., 1); p.disc(446, 214 + q, 5, 1.)
    p.cairo("~", 470 - 9 * t, 190 + 3 * math.sin(t * 4), 2)
    p.bubble("Is this the express?" if t < 2 else "No fish, either", 300, 14, (246, 86) if t < 2 else (336, 88), 24, 330)


ENDS |= dict(SantaCon=santas, Confusion=posters)
