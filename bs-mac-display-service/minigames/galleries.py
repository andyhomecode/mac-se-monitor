"""What the shops on the block say to a checkbook, what goes on show when they take it, and how they dance when they don't."""
import math

import art
from minigames.kit import ease, front
from paint import wrapped
from screen import H, W, font

# -- no, in many ways. How far off it is can be heard: that's the game ---------------------------

FAR_OFF = ("Ha!", "For the sign?", "That\u2019s a month\u2019s rent", "Is this a tip?", "You\u2019re adorable", "I have a line here", "Who let you in?", "That\u2019s for the doorknob", "My cat said no",
           "I paid more for parking", "What\u2019s this, a coupon?", "Next!", "No. Next question", "I raised 4 kids in here", "Mami! Come see this", "Did you lose a zero?", "I found this in the drain", "Get a haircut",
           "What do I look like? Chopped liver?", "That doesn\u2019t cover moving costs", "This neighborhood is way more expensive than that now!", "I pay that for eggs", "My mother-in-law offered more", "That buys you the awning", "I have pickles older than you", "Is your father home?",
           "For that you get the mop", "Is this a check or a bookmark?", "Have a nice day. Over there", "Keep it. Buy a personality", "And I\u2019m the Queen of Queens", "They pay you to do this?", "Aww. Somebody\u2019s first check")
CURSES = "Esp\u00e8ce de|c:u", "Testa di|\"`~", "\u00a1Vete a la|*z!", "Gey in|KP|", "Du alter|]5m", "Ty stary|e:~", "Mais quel|~*c", "Porca|!Ku", "\u00a1Hijo de la|z`*"                                      # and the rest of it's in Cairo
NEARER = ("Keep writing", "And?", "My wife says more", "Hm. Go on", "I\u2019d miss the smell", "You spelled it wrong", "Now add the basement", "My brother owns half", "I\u2019m not saying yes",
          "The cat comes extra", "So buy me lunch", "Put it on the counter", "I didn\u2019t hear a number", "Is that a one or a seven?", "Warmer. Still an insult", "That\u2019s one kidney. I have two", "Now say it like you mean it", "My son the dentist says no", "And the pickle money?", "You\u2019re not even blushing", "Half my cousins just fainted")
CLOSE = ("I\u2019m listening\u2026", "One more\u2026", "Boca\u2019s nice\u2026", "My knees do hurt\u2026", "Do I leave the keys?", "I\u2019ve seen condos\u2026", "Don\u2019t tell my mother", "Is it warm in Tampa?", "I could learn golf\u2026", "Let me sit down\u2026")
TRADE = {"pole": "Sit. I\u2019ll take off an inch", "tray": "You\u2019re thin. Eat first", "barrel": "That\u2019s a sour deal", "boot": "You walked here for that?", "steam": "8 for $5. That\u2019s a deal", "record": "You\u2019re skipping", "dummy": "It\u2019s a little short", "tools": "You\u2019ve a screw loose"}
AIRS = "wag", "fold", "laugh", "heart", "away"              # and what they do with themselves


def airs(how, t):
    """((left hand), (right hand)), which way they look, and the mood: how somebody says no."""
    if how == "curse":
        return ((-24, 88 + 5 * math.sin(t * 19)), (24, 88 - 5 * math.sin(t * 19))), math.sin(t * 13) * .5, "shout"
    if how == "wag":
        return ((-15, 46), (20 + 5 * math.sin(t * 16), 92)), math.sin(t * 8), "mad"
    if how == "fold":
        return ((7, 60), (-7, 57)), math.sin(t * 9), "mad"
    if how == "laugh":
        return ((-6, 52), (6, 52)), math.sin(t * 20) * .3, "glad"
    if how == "heart":
        return ((-22, 48), (-3, 64)), -.4, "shout"
    return ((-24, 80), (-30, 72)), 1., "shut"               # talk to the hand


def reply(p, said, x, y, tail):
    """In a balloon, with its bottom always about as high. After a | come pictures, for what one can't print."""
    if "|" not in said:
        rows = len(wrapped(said, font(24, "Geneva", "bold"), 306))
        return p.bubble(said, x, y - 30 * max(rows - 2, 0), tail, 24, 330)
    words, what = said.split("|", 1)
    pics = [art.cairo(c, 2) for c in what]
    wide = sum(ink.shape[1] for ink, _ in pics) + 12 * (len(pics) - 1)
    most = max(wide, font(24, "Geneva", "bold").getlength(words)) + 32
    x0, y0 = min(max(x - most / 2, 4), W - 5 - most), y - 28
    bx = min(max(tail[0], x0 + 22), x0 + most - 22)
    p.poly([(bx - 9, y0 + 82), tail, (bx + 9, y0 + 82)], 1.); p.box(x0, y0, x0 + most, y0 + 86, 1., r=12); p.poly([(bx - 7, y0 + 82), (bx + (tail[0] - bx) * .3, y0 + 82 + (tail[1] - y0 - 82) * .3), (bx + 7, y0 + 82)], 1., None)
    p.say(words, x0 + most / 2, y0 + 5, 24)
    a = x0 + (most - wide) / 2
    for ink, mask in pics:
        p.paste(ink, mask, a, y0 + 58 - ink.shape[0] / 2)
        a += ink.shape[1] + 12


# -- the art. x, y: its middle. s: 1 is a hundred dots wide ---------------------------------------

ART = "banana", "dot", "chair", "pin", "blank", "egg", "bricks", "hydrant", "phone", "pigeon"
SEEN = {"banana": "Is it ripe? Are any of us?", "dot": "It\u2019s looking at my shoes", "chair": "You can\u2019t sit. So powerful", "pin": "It\u2019s about lunch", "blank": "He almost finished it", "egg": "Shh. It can hear us",
        "bricks": "That\u2019s my old landlord", "hydrant": "Finally, a warm hydrant", "phone": "It\u2019s for you", "pigeon": "Is that one real?"}
HM = "I could\u2019ve made that. I didn\u2019t", "Wasn\u2019t there a barber?", "It\u2019s about the rent", "I hate it. I\u2019ll take two", "Where\u2019s the free wine?", "I knew it before it was art", "Is that the mop?", "It changed me. Slightly", "So brave", "My dentist has one"


def piece(p, kind, x, y, s=1., t=0.):
    q = lambda a, b: (x + a * s, y + b * s)
    w = 3 if s > .9 else 2
    poly = lambda pts, g, edge=0., by=w: p.poly([q(*a) for a in pts], g, edge, by)
    line = lambda pts, g=0., by=4: p.line([q(*a) for a in pts], g, by * s)
    box = lambda a, b, c, d, g, edge=0., by=w: p.box(*q(a, b), *q(c, d), g, edge, by)
    oval = lambda a, b, c, d, g, edge=0., by=w: p.oval(*q(a, b), *q(c, d), g, edge, by)
    if kind == "banana":                                     # taped to the wall. It has somewhere to be
        for a, k in ((-14, 0), (12, 1)):
            step = 4 * math.sin(t * 5 + k * math.pi)
            line([(a, 18), (a + step, 42)], 0., 4); poly([(a + step - 5, 38), (a + step + 5, 38), (a + step + 16, 46), (a + step + 16, 50), (a + step - 6, 50)], 1.)
        curve = [(-44, -30), (-36, -6), (-18, 12), (6, 18), (28, 10), (42, -8), (46, -24), (38, -28), (28, -14), (8, -6), (-14, -12), (-30, -28), (-36, -40), (-43, -40)]
        poly(curve, .92); line([(-34, -18), (-14, 2), (8, 6), (30, -4)], .5, 2); poly([(-44, -30), (-36, -40), (-40, -48), (-48, -44)], .2)
        poly([(-10, -26), (4, -30), (16, 26), (2, 30)], .6)
    elif kind == "dot":                                      # it follows you round the room
        box(-48, -42, 48, 42, 1.); oval(-30, -18, 30, 18, 1.)
        a = 14 * math.sin(t * 1.3)
        if t % 2.6 > 2.4:
            line([(-30, 0), (30, 0)], 0., 5)
        else:
            oval(a - 14, -14, a + 14, 14, 0.); oval(a + 1, -9, a + 8, -2, 1., None)
        for k in (-20, -7, 7, 20):
            line([(k, -20 + abs(k) * .15), (k * 1.2, -29 + abs(k) * .15)], 0., 3)
    elif kind == "chair":                                    # on its head, in slippers
        for a, b in ((-24, 46), (22, 46)):
            line([(a, -30), (a, b)], 0., 6)
        for a in (-24, 22):
            poly([(a - 7, -30), (a + 5, -30), (a + 5, -38), (a + 18, -44), (a + 16, -50), (a - 7, -48)], .75)
        box(-30, -8, 28, 2, .5)
        for b in (18, 32):
            line([(-24, b), (22, b)], 0., 5)
    elif kind == "pin":                                      # through a slice
        poly([(-34, -30), (34, -30), (2, 46)], .9); p.limb([q(-34, -31), q(34, -31)], .55, 9 * s)
        for a, b in ((-14, -12), (12, -14), (0, 12)):
            oval(a - 8, b - 8, a + 8, b + 8, .3)
        line([(-46, 16), (42, -14)], 0., 5); line([(-46, 28), (44, -4)], 0., 5); p.disc(*q(-46, 22), 8 * s, 1., 0., w); poly([(38, -22), (50, -20), (52, 0), (42, 4)], .6)
    elif kind == "blank":                                    # and a bit of it got out
        poly([(-46, -38), (44, -46), (50, 28), (-40, 36)], 1.)
        poly([(14, 31), (15, 40), (18, 44), (21, 40), (22, 30)], 0., None)
        fall = (t * .8) % 1.
        oval(15, 42 + fall * 8, 21, 49 + fall * 8, 0., None)
    elif kind == "egg":                                      # with an ear
        oval(-32, -48, 32, 40, 1.); poly([(-24, 40), (24, 40), (30, 50), (-30, 50)], .5)
        oval(-6, -22, 20, 12, .8); oval(0, -15, 14, 1, .5, 0., 2); oval(-4, 2, 8, 18, .8); oval(-22, -34, -14, -22, .93, None)
    elif kind == "bricks":                                   # in a wig, and glasses
        for r in range(4):
            for n in range(3):
                a = -36 + n * 24 + (0 if r % 2 else 3)
                box(a, -14 + r * 16, a + 24, 2 + r * 16, .5 + .12 * ((n + r) % 3))
        for a in range(-40, 41, 10):
            oval(a - 11, -36 - (40 - abs(a)) * .3, a + 11, -10 - (40 - abs(a)) * .15, .15)
        for a in (-18, 14):
            oval(a - 13, -6, a + 13, 16, 0.)
        line([(-6, 4), (4, 4)], 0., 4); poly([(-12, 34), (12, 30), (12, 36), (-12, 40)], 0.)
    elif kind == "hydrant":                                  # in a fur coat, and pearls
        box(-14, -34, 14, 48, .35); p.cap(*q(-16, -50), *q(16, -18), 180, 360, .35, 0., w); box(-5, -52, 5, -46, .35); box(-20, 44, 20, 50, .35)
        coat = [(-16, -12), (16, -12), (36, 40), (-36, 40)]
        poly(coat, .8)
        for k in range(26):
            a, b = (k * 37 % 57) - 28, -6 + k * 23 % 44
            if abs(a) < 14 + (b + 12) * .36:
                line([(a, b), (a + 2, b + 6)], .1, 2)
        for a in (-32, 20):
            box(a, -4, a + 12, 12, .35)
        line([(0, -12), (0, 40)], 0., 3)
        for k in range(7):
            p.disc(*q(-15 + k * 5, -13 + 7 * math.sin(k / 6 * math.pi)), max(3.2 * s, 2), 1., 0., 1)
    elif kind == "phone":                                    # there was a lobster on one in 1938
        ring = math.sin(t * 40) * 2 if t % 2 < .8 else 0
        poly([(-30, 48), (-20, 8), (20, 8), (30, 48)], .15); oval(-15, 14, 15, 42, 1.); oval(-5, 23, 5, 33, .3)
        for a in (-14, 14):
            box(a - 4, -4, a + 4, 10, .15)
        b = -14 + ring
        for k in range(4):
            line([(-14 + k * 9, b), (-18 + k * 11, b + 14)], 0., 2.5)
        oval(-26, b - 12, 20, b + 8, .6)
        for a in (-12, -2, 8):
            line([(a, b - 11), (a + 2, b + 7)], 0., 2)
        poly([(18, b - 4), (44, b - 14), (48, b), (42, b + 10)], .6)
        for c, d in ((-34, -24), (-34, 8)):
            line([(-24, b - 2), (c, b + d * .6)], 0., 4); oval(c - 13, b + d - 8, c + 8, b + d + 8, .6); poly([(c - 15, b + d - 2), (c - 4, b + d), (c - 15, b + d + 3)], 1., None)
        for d in (-36, -30):
            line([(-24, b - 8), (-20, b + d + 6), (2, b + d)], 0., 2)
    else:                                                   # a pigeon, in a glass box. It isn't sure how it got in
        a = 2.5 * math.sin(t * 9) if t % 3 < 1.6 else 0
        box(-40, 30, 40, 50, .6)
        for c in (-6, 6):
            line([(c, 16), (c, 28), (c - 6, 29)], 0., 3)
        poly([(12, -2), (36, 16), (30, 22), (6, 18)], .3); oval(-20, -12, 18, 20, .55); poly([(-20, 2), (-18, -26), (-4, -26), (4, -4)], .35); oval(-22 + a, -40, 0 + a, -18, .45)
        p.disc(*q(-14 + a, -31), max(3.4 * s, 2), 1., 0., 1); poly([(-21 + a, -30), (-32 + a, -26), (-20 + a, -24)], .9); line([(-4, 0), (14, 8)], 0., 3)
        box(-40, -48, 40, 30, None); line([(-32, -26), (-18, -42)], 1., 3); line([(24, 20), (34, 8)], 1., 3)


# -- what the shops have to dance with --------------------------------------------------------------

def ware(p, kind, x, y, s, t):
    """One of what's sold here, with its middle at x, y, tipped a little by t."""
    turn = .22 * math.sin(t)
    c, z = math.cos(turn), math.sin(turn)
    q = lambda a, b: (x + (a * c - b * z) * s, y + (a * z + b * c) * s)
    poly = lambda pts, g, edge=0., by=2: p.poly([q(*a) for a in pts], g, edge, by)
    line = lambda pts, g=0., by=4: p.line([q(*a) for a in pts], g, by * s)
    disc = lambda a, b, r, g, edge=0., by=2: p.disc(*q(a, b), r * s, g, edge, by)
    if kind == "pole":
        poly([(-42, -9), (42, -9), (42, 9), (-42, 9)], 1.)
        slide = t * 6 % 20
        for k in range(-3, 3):
            a = k * 20 + slide - 20
            pts = [(min(max(v, -42), 42), b) for v, b in ((a, 8), (a + 10, 8), (a + 20, -8), (a + 10, -8))]
            if pts[0][0] < pts[2][0]:
                poly(pts, .1, None)
        disc(-46, 0, 9, .6); disc(46, 0, 9, .6)
    elif kind == "barrel":
        poly([(-24, -30), (24, -30), (30, 0), (24, 30), (-24, 30), (-30, 0)], .6)
        for b, a in ((-16, 27), (16, 27)):
            line([(-a, b), (a, b)], 0., 5)
        for a in (-14, 0, 13):
            p.limb([q(a, -32), q(a + 2, -44)], .35, 9 * s)
    elif kind == "boot":
        poly([(-18, -34), (10, -34), (12, 2), (38, 14), (38, 28), (-20, 28)], .25); poly([(-20, 26), (38, 26), (38, 34), (-20, 34)], .8); line([(-18, -24), (10, -24)], 1., 3)
        for b in (-14, -6, 2):
            line([(2, b), (13, b)], 1., 3)
    elif kind == "steam":
        for k in range(3):
            poly([(-34, -16 + k * 15), (34, -16 + k * 15), (34, -2 + k * 15), (-34, -2 + k * 15)], .85); line([(-34, -9 + k * 15), (34, -9 + k * 15)], .5, 2)
        for a in (-20, 0, 20):
            disc(a, -20, 9, 1.)
        for a in (-16, 8):
            rise = (t * .5 + a) % 1
            p.arc(*q(a, -38 - rise * 10), 7 * s, 60, 260, .3, 2)
    elif kind == "record":
        disc(0, 0, 32, .08)
        for r in (25, 19):
            p.arc(*q(0, 0), r * s, t * 200 % 360, t * 200 % 360 + 60, 1., 1); p.arc(*q(0, 0), r * s, t * 200 % 360 + 180, t * 200 % 360 + 240, 1., 1)
        disc(0, 0, 11, 1.); disc(0, 0, 2.5, 0., None)
    elif kind == "dummy":
        line([(0, 30), (0, 62)], 0., 5); line([(-14, 62), (14, 62)], 0., 5); poly([(-5, -48), (5, -48), (5, -34), (-5, -34)], .4)
        poly([(-22, -36), (22, -36), (13, -4), (24, 30), (-24, 30), (-13, -4)], .8); line([(0, -34), (0, 28)], 0., 2); line([(-16, -10), (16, -14)], 0., 3)
    elif kind == "tools":                                   # a hammer
        poly([(-5, -24), (5, -24), (5, 38), (-5, 38)], .8); poly([(-26, -38), (14, -38), (26, -28), (14, -22), (-26, -22)], .15)
    elif kind == "wrench":
        poly([(-5, -20), (5, -20), (5, 38), (-5, 38)], .45); poly([(-18, -44), (-8, -44), (-8, -30), (8, -30), (8, -44), (18, -44), (18, -24), (6, -14), (-6, -14), (-18, -24)], .45)
    else:
        poly([(-46, 6), (46, 6), (40, 14), (-40, 14)], .3)
        for a, b in ((-30, -4), (-10, -4), (10, -4), (30, -4), (-20, -18), (0, -18), (20, -18), (0, -32)):
            p.oval(*q(a - 11, b - 8), *q(a + 11, b + 9), .8, 0., 2)
            p.disc(*q(a, b), max(2.5 * s, 1), .1, None)


# -- the ends ------------------------------------------------------------------------------------------

def opening(p, arts, them, lines, t):
    """One piece from each gallery, on a white wall, and who comes to see it."""
    p.box(0, 0, W, H, 1., None)
    n = len(arts)
    for k in range(9):                                      # the floor
        p.line([(k * 64, 252), (256 + (k * 64 - 256) * 1.6, H)], .75, 1)
    p.line([(0, 252), (W, 252)], 0., 2)
    room, size = 316 / n, (1.45, 1.35, 1., .9, .88)[n - 1]
    for k, a in enumerate(arts):
        x = 256 + (k - (n - 1) / 2) * room
        y = 166 if n < 4 else 120 if k % 2 else 200         # up and down, so that they can be bigger
        p.poly([(x - 4, 0), (x + 4, 0), (x + room * .46, 246), (x - room * .46, 246)], .93, None)
        piece(p, a, x, y, size, t + k * .7)
    for k, who in enumerate(them):                          # in from the sides, two and two
        side = -1 if k % 2 == 0 else 1
        row = k // 2
        go = ease((t - .15 - k * .18) / .5)
        lean = 3 * math.sin(t * 1.6 + k * 2)
        x = 256 + side * (256 - (26 if row else 58) * 1. + 110 * (1 - go) + lean)
        chin = ((-4 * side - 5, 72), (17 * side, 58)) if side > 0 else ((-17, 58), (9, 72))
        front(p, x, 352 - row * 34, 236, who, None, chin if row == 0 else None, "wow" if row == 0 and t % 3 > 1.9 else "ok", -side * 1., -side * .6)
    first = t < 2.6
    if t > .7:
        k = 0 if first else 1
        side = -1 if k == 0 else 1
        p.bubble(lines[k], 256 + side * 120, 6, (256 + side * 204, 122), 24, 300)


def party(p, shops, kinds, owners, t):
    """Nobody sold. shops: their fronts. All five of them in the street."""
    p.box(0, 0, W, H, .86, None)
    for k, im in enumerate(shops):
        p.im.paste(im.point(lambda v: 130 + v // 2), (k * 103 - 1, 34))                                                     # far off, so that it's the dancing one sees
    p.box(0, 0, W, 34, .15, None)
    sag = lambda x: 10 + 16 * math.sin((x % 171) / 171 * math.pi)
    p.line([(x, sag(x)) for x in range(0, W + 8, 8)], 1., 1)
    for k, x in enumerate(range(12, W, 24)):                # the lights
        p.disc(x, sag(x) + 5, 5, 1. if (k + int(t * 4)) % 2 else .3, 0., 1)
    p.box(-3, 136, W + 3, 142, .95, 0., 1)
    beat = t * 7
    for k in (1, 3, 0, 2, 4):
        who, kind = owners[k], kinds[k]
        x, foot, h = 54 + k * 101, 256 - (14 if k % 2 else 0), 134
        x += 9 * math.sin(beat / 2 + k)
        hop = 7 * abs(math.sin(beat / 2 + k * .8))
        partner = kind == "dummy"
        beast = who.get("cryptid")
        if partner:                                         # it leads
            hands = ((-20, 72), (20, 72)) if k > 2 else ((-20, 72), (20, 72))
        elif kind in ("record", "tools"):
            hands = (-24, 94 + 6 * math.sin(beat)), (24, 94 - 6 * math.sin(beat))
        else:
            hands = (-17, 105), (17, 105)
        front(p, x, foot - hop, h, who, t + k * .3, hands, "glad", math.sin(beat / 4 + k), math.sin(beat / 2 + k))
        if partner:
            ware(p, kind, x + (20 if k < 4 else -20), foot - hop - 62, .92, beat / 2)
        elif kind in ("record", "tools") and not beast:
            for s in (-1, 1):
                ware(p, "wrench" if kind == "tools" and s > 0 else kind, x + s * 33, foot - hop - 142 - s * 6 * math.sin(beat), .75 if kind == "tools" else .62, beat / 2 + s)
        else:
            ware(p, kind, x, foot - hop - (158 if beast else 154), .8, beat / 2 + k)
    for k in range(4):                                      # there's always a radio
        a = (t * .55 + k / 4) % 1
        x, y = 30 + k * 146 + 10 * math.sin(a * 9 + k), 150 - a * 110
        p.disc(x, y, 6, 0., 1., 1); p.line([(x + 5, y), (x + 5, y - 20), (x + 14, y - 16)], 1., 5); p.line([(x + 5, y), (x + 5, y - 20), (x + 14, y - 16)], 0., 3)
