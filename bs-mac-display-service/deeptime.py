"""The long way round, for the Geology app: a staircase with a step for every period, the worst days there ever were, and what the sea gets up to. Each picture is PW x PH, t seconds after it began."""
import functools
import math
import random

import numpy as np
from PIL import Image

import art
import rocks
from minigames.kit import Pen, ease, head
from paint import pen
from rockkey import PH, PW
from screen import bayer, font

# The steps, from the bottom up. What was going on, and what Dr. Gneiss says about it. A different one each time
STEPS = {
    "Precambrian": ("Nine tenths of all time is on this one step. It\u2019s mostly slime. Keep climbing.", "The oldest bit of the Earth is a crystal from Australia. It\u2019s 4.4 billion years old.", "A day was shorter. The Moon was nearer, and it\u2019s been slowing us down ever since.",
                    "The iron in your car rusted out of the sea, when there was first some air.", "For a billion years so little happened that geologists call it the Boring Billion."),
    "Cambrian": ("Eyes! Shells! Teeth! Nearly every kind of animal turns up here, all at once.", "One had five eyes and a hose for a nose. When it was first shown, people laughed.", "There was nothing on land at all. Not a leaf.", "Saratoga was a warm sea. There\u2019s fossil slime from it that you can stand on."),
    "Ordovician": ("The first big reefs. The one to look out for was a squid in a 20-foot ice cream cone.", "Then the ice came, and the sea went down. Most kinds of animals went with it.", "The first plants on land were moss. Everybody has to start somewhere.", "Volcanoes from here buried everything as far as Wisconsin in ash."),
    "Silurian": ("Plants move onto the land, and the first bugs come right after them. Naturally.", "Niagara Falls runs over a sea floor from this step.", "A sea dried up at Syracuse, New York. We put the salt on our roads.", "Fish get jaws. It\u2019s downhill from there."),
    "Devonian": ("The age of fishes. One of them has legs, and it\u2019s looking at the beach.", "The first forest that we know of is in Cairo, New York. Its roots are still in the ground.", "The Catskills are mud from mountains as high as the Himalayas. Those are gone.", "There was a fish as long as a bus, with a face like a bear trap."),
    "Carboniferous": ("Swamps, and dragonflies as big as seagulls. There was more oxygen, so bugs got big.", "A millipede as long as a car lived here. It only ate salad. Probably.", "Nothing could rot wood yet, or not very fast. So it piled up, and that\u2019s our coal.", "Somebody lays an egg with a shell on it. Now you don\u2019t need a pond."),
    "Permian": ("All the land\u2019s in one piece. The middle of it is a very long way from the beach.", "The one with a sail on its back isn\u2019t a dinosaur. It\u2019s closer to you.", "It ends with the worst thing that ever happened. See under Disasters.", "An ocean dried up in Texas, and left a reef. You can hike up it."),
    "Triassic": ("Everybody who\u2019s left starts over. The first dinosaurs are about as big as a dog.", "There were crocodiles that ran around on two legs. It could have gone either way.", "It once rained for more than a million years, on and off. Bring an umbrella.", "New Jersey\u2019s red rock is from here. It\u2019s full of footprints."),
    "Jurassic": ("Long necks, big feet, and the first birds. New York and Africa are saying goodbye.", "The heaviest weighed as much as ten elephants. Their eggs were like footballs.", "There weren\u2019t any flowers yet. Imagine the birthdays.", "The Palisades came up, hot, as the ocean opened. That was just before this step."),
    "Cretaceous": ("Flowers! And bees. And Tyrannosaurus, who didn\u2019t care for either.", "The sea was so high that you could sail from Texas to the Arctic.", "Snakes used to have legs. They lost them about here.", "It ended on a spring day. We know from the fish: they stopped growing in spring."),
    "Paleogene": ("The rock came down, and the mice came out. That\u2019s us. That\u2019s your family.", "There were palm trees in Alaska and crocodiles in the Arctic.", "Whales walked into the sea. You can still find the hips in one.", "The horse was as big as a fox. It had toes."),
    "Neogene": ("Grass! It sounds dull, but everybody with hooves was very excited.", "The Mediterranean dried up, and then it filled again. See under Disasters.", "Some apes come down from the trees. They still haven\u2019t stopped talking about it.", "There was a shark as long as a city bus. Its teeth are as big as your hand."),
    "Quaternary": ("Ice comes and goes, dozens of times. This is one of the breaks.", "There were beavers in New York as big as bears.", "Everybody you ever heard of is in the top quarter inch of this step.", "People walked here from Asia. The sea was low, and there was a road.")}
ORDER = list(STEPS)
WIDE, HIGH = 214, 46                                        # a step


@functools.lru_cache(16)
def _bones(name):
    from scenes.geology import fossil
    return fossil(name, 104, 74)


def stairs(g, t, k, walker, periods, whole=False):
    """Up to step k, and there we are. periods: the scene's own, from the top down. walker: somebody small, (ink, mask)."""
    up = {name: (a, b, pattern, bones) for name, a, b, pattern, bones in periods}
    go = ease((t - .2) / 1.) if k else 1
    at = k - 1 + go
    x_of, y_of = lambda n: 150 + (n - at) * WIDE, lambda n: 158 - (n - at) * HIGH
    g[:] = True
    if at > 11.4:                                           # it's snowing up there
        for m in range(40):
            x, y = int((m * 71 + t * 30) % PW), int((m * 47 + t * 38) % PH)
            g[y:y + 2, x:x + 2] = False
    yy, xx = np.mgrid[:PH, :PW]
    for n, name in enumerate(ORDER):
        x0, x1, y = x_of(n) - 90, x_of(n) - 90 + WIDE, y_of(n)
        if x1 < 0 or x0 > PW:
            continue
        where = (xx >= x0) & (xx < x1) & (yy >= y)
        rocks.paint(g, where, up[name][2], round(x0), round(y))
        with pen(g) as d:
            d.line([(x0, PH), (x0, y), (x1, y)], 0, 4)
            for a in range(int(x0) + 6, int(x1), 9):        # moss, grass, whatever there was
                if n > 2:
                    d.line((a, y - 3, a + 2, y - 7 - (a * 7 % 4) * (n > 9)), 0)
        if up[name][3]:
            ink, mask = _bones(up[name][3])
            art.stamp(g, (ink, mask), round(x0 + WIDE - 8 - ink.shape[1]), round(y - ink.shape[0] - 2))
    hop = 26 * math.sin(math.pi * min(max((t - .2) / 1., 0), 1)) if k else 0
    ink, mask = walker
    art.stamp(g, (ink, mask), 104 - ink.shape[1] // 2 - 6, round(158 - ink.shape[0] - hop - 1))
    name = ORDER[k]
    a, b = up[name][:2]
    with pen(g) as d:
        f, small = font(36, "New York", "bold"), font(18, "New York", "bold")
        when = f"{a:g} to {b:g} million years ago" if b else f"{a:g} million years ago to now"
        if name == "Precambrian":
            when = "Before 539 million years ago"
        wide = max(f.getlength(name), small.getlength(when))
        d.rectangle((6, 6, 26 + wide, 72), 1, 0, 3)
        d.text((16, 5), name, 0, f); d.text((16, 46), when, 0, small)
        if whole:
            for n in range(13):                             # how far up
                d.rectangle((PW - 16, PH - 12 - n * 15, PW - 7, PH - 3 - n * 15), 0 if n <= k else 1, 0)


# -- the worst days -------------------------------------------------------------------------------


@functools.lru_cache(1)
def _sky():
    r = np.random.default_rng(5)
    return [(int(x), int(y), int(s)) for x, y, s in zip(r.uniform(0, PW, 90), r.uniform(0, PH, 90), r.uniform(1, 2.6, 90))]


def _space(p):
    p.box(0, 0, PW, PH, 0., None)
    for x, y, s in _sky():
        p.box(x, y, x + s - 1, y + s - 1, 1., None)


def _ball(p, x, y, r, light=.95, dark=.25, seed=1, spots=0, glow=False):
    """A world, lit from the left."""
    m = np.asarray(p.im, float).copy()
    yy, xx = np.mgrid[:PH, :PW]
    d2 = ((xx - x) ** 2 + (yy - y) ** 2) / (r * r)
    lit = np.clip(1.15 - ((xx - x + r * .6) ** 2 + (yy - y + r * .4) ** 2) / (r * r) / 2.6, 0, 1)
    face = dark + (light - dark) * lit
    q = np.random.default_rng(seed)
    for u, v, s in q.uniform((-1, -1, .08), (1, 1, .3), (spots, 3)):
        face = np.where((xx - x - u * r) ** 2 + (yy - y - v * r) ** 2 < (s * r) ** 2, face * (1.6 if glow else .6), face)
    m[d2 < 1] = np.clip(face, 0, 1)[d2 < 1] * 255
    p.im.paste(_picture(m))


def _picture(m):
    return Image.fromarray(np.clip(m, 0, 255).astype(np.uint8))


def moon(g, t):
    """Something as big as Mars, 4.5 billion years ago. What flew off became the Moon, in a hundred years or so. It may have been quicker."""
    p = Pen(0., PW, PH)
    _space(p)
    hit = 3.
    ex, ey, r = 200, 112, 56
    if t < hit:
        k = t / hit
        _ball(p, ex, ey, r, .9, .3, 3, 9, True)
        x, y = ex + 40 + 300 * (1 - k), ey - 26 - 90 * (1 - k)
        _ball(p, x, y, 29, .75, .15, 8, 5)
        p.loud("Theia", min(x, 440), y + 30, 24, 1., 0.)
        p.loud("Earth", ex, ey + 58, 24, 1., 0.)
    else:
        u = t - hit
        clump = ease((u - 2.4) / 4)
        rng = np.random.default_rng(2)
        bits = rng.uniform((0, .75, 0), (2 * math.pi, 1.25, 1), (170, 3))
        moon_a = 3.5 + 3.3 * ease(u / 9)                      # it ends up on the right, where there's room
        spots = []
        for a0, far, q in bits:
            a = a0 + u * (1.5 - .5 * far)
            d = (moon_a - a + math.pi) % (2 * math.pi) - math.pi
            a += d * clump
            out = 132 * (far + (1 - far) * clump) * ease(u / .9)
            spots.append((ex + out * 1.32 * math.cos(a), ey + out * .42 * math.sin(a), math.sin(a), 1 + 3 * q * (1 - clump * .5)))
        for x, y, s, big in spots:
            if s < 0:
                p.disc(x, y, big, .9, None)
        mx, my = ex + 132 * 1.32 * math.cos(moon_a), ey + 132 * .42 * math.sin(moon_a)
        if clump > .5 and math.sin(moon_a) < 0:
            _ball(p, mx, my, 17 * clump, 1., .3, 4, 5)
        _ball(p, ex, ey, r + 5, 1., .45 - .2 * ease(u / 6), 3, 11, True)
        for x, y, s, big in spots:
            if s >= 0:
                p.disc(x, y, big, .9, None)
        if clump > .5 and math.sin(moon_a) >= 0:
            _ball(p, mx, my, 17 * clump, 1., .3, 4, 5)
        if u < .5:
            p.disc(ex + 40, ey - 26, 20 + 420 * u, 1., None)
        if clump > .9:
            p.loud("The Moon", min(max(mx, 70), 430), my + 20 if my < 150 else my - 48, 24, 1., 0.)
    g[:] = p.dots()


def _globe(g, m, lon, cx, cy, r, ice=99.):
    """The Earth from space, with that map on it. ice: how far down the ice has come, in degrees."""
    yy, xx = np.mgrid[:PH, :PW]
    u, v = (xx - cx) / r, (cy - yy) / r
    d2 = u * u + v * v
    on = d2 < 1
    w = np.sqrt(np.clip(1 - d2, 0, 1))
    lat = np.degrees(np.arcsin(np.clip(v, -1, 1)))
    a = np.degrees(np.arctan2(u, np.maximum(w, 1e-6))) + lon
    land = m[np.clip(((90 - lat) * 2).astype(int), 0, 359), ((a + 180) % 360 * 2).astype(int) % 720]
    white = np.abs(lat) + 5 * np.sin(np.radians(a * 3)) > ice
    light = np.clip(.35 + .75 * (w * .6 - u * .6 + v * .3), .12, 1)
    face = np.where(white, .35 + light * .75, np.where(land, light * .62, light * .16))
    g[on] = bayer(np.clip(face, 0, 1))[on]
    edge = np.abs(np.sqrt(d2) - 1) < 1.3 / r
    g[edge] = True


def snowball(g, t):
    """All of it, or nearly. About 700 million years ago, and it stayed that way for 50 million."""
    from scenes.geology import _plates
    p = Pen(0., PW, PH)
    _space(p)
    k = ease((t - 1) / 6)
    back = ease((t - 9) / 2)
    ice = 78 - 82 * k + 60 * back
    p.say("700", 400, 40, 72, 1., name="New York"); p.say("million", 400, 122, 24, 1., name="New York"); p.say("years ago", 400, 150, 24, 1., name="New York")
    g[:] = p.dots()
    _globe(g, _plates()[0][-1], t * 14, 160, 104, 94, ice)


def dying(g, t):
    """Siberia, 252 million years ago. Nine kinds out of ten, in the sea."""
    p = Pen(.95 - .5 * ease(t / 6), PW, PH)
    for k in range(4):                                      # it's not a mountain, it's a crack in the ground, hundreds of miles long
        x = 40 + k * 142
        p.poly([(x - 60, 96), (x - 14, 62), (x + 14, 62), (x + 60, 96)], .25, 0., 3)
        for n in range(9):
            q = (t * .7 + n / 9 + k * .23) % 1
            p.disc(x + (n % 5 - 2) * 26 * q, 62 - 74 * q + 40 * q * q, 4 + 3 * (n % 3), 1., 0., 2)
        for n in range(4):
            q = (t * .25 + n / 4 + k * .1) % 1
            p.disc(x + 30 * q, 40 - 50 * q, 10 + 20 * q, .3, .1, 2)
        p.line([(x, 62), (x + 18 * math.sin(k), 78), (x + 6, 96)], 1., 7)
    p.box(0, 94, PW, PH, .55 - .25 * ease(t / 7), None); p.line([(x, 95 + 3 * math.sin(x / 13 + t * 3)) for x in range(0, PW + 6, 6)], 0., 4)
    dead = min(int(max(t - 2, 0) / .8), 9)
    order = (3, 7, 0, 5, 9, 2, 8, 4, 1)
    for n in range(10):
        gone = n in order[:dead]
        when = order.index(n) * .8 + 2.8 if n in order else 99
        x = 34 + (n % 5) * 106 + (n // 5) * 36 + (0 if gone else 9 * math.sin(t * 1.4 + n))
        y = 126 + (n // 5) * 46 - (12 * min((t - when) / 2, 1) if gone else 0)
        up = -1 if gone else 1
        p.poly([(x - 21, y), (x - 38, y - 12), (x - 38, y + 12)], .9 if not gone else .6, 0., 2); p.oval(x - 27, y - 12, x + 25, y + 12, 1. if not gone else .6, 0., 2)
        p.poly([(x - 8, y - up * 11), (x + 8, y - up * 11), (x - 3, y - up * 21)], .8, 0., 2)
        if gone:
            for s in (-1, 1):
                p.line([(x + 9, y - 4 * s), (x + 17, y + 4 * s)], 0., 2)
        else:
            p.disc(x + 14, y - 3, 3, 0.)
    if dead == 9:
        p.loud("9 out of 10", 256, 2, 48, 1., 0., 4)
    g[:] = p.dots()


def _rex(p, x, y, s, look=0., g=0.):
    """Tyrannosaurus, all black, standing there. look: its head goes up."""
    P = lambda a, b: (x + a * s, y - b * s)
    p.poly([P(-70, 40), P(-38, 50), P(-8, 58), P(14, 52 + 6 * look), P(20, 34), P(4, 22), P(-14, 24), P(-40, 36)], g, None)
    p.poly([P(6, 52), P(18, 72 + 6 * look), P(26, 76 + 8 * look), P(48, 70 + 18 * look), P(50, 63 + 18 * look), P(30, 60 + 10 * look), P(48, 57 + 14 * look), P(46, 53 + 14 * look), P(26, 53 + 5 * look), P(20, 40)], g, None)
    for d in (0, 13):
        p.limb([P(-8 + d, 32), P(3 + d, 17), P(-7 + d, 9), P(-3 + d, 1), P(6 + d, 0)], g, 7 * s, g, 0)
    p.line([P(19, 45), P(27, 41), P(26, 36)], g, 3 * s); p.disc(*P(29, 71 + 9 * look), 1.6 * s, 1., None)


def meteor(g, t):
    """Mexico, 66 million years ago, in the spring."""
    hit = 4.2
    u = t - hit
    r = random.Random(7)
    if u < 0:
        k = t / hit
        p = Pen(.92, PW, PH)
        x, y = 150 + 300 * k * k, -30 + 190 * k * k
        big = 5 + 17 * k
        p.poly([(x - 150 * k - 40, y - 120 * k - 26), (x - big * .7, y + big * .5), (x + big * .6, y - big * .8)], .7, None); p.poly([(x - 90 * k - 24, y - 72 * k - 14), (x - big * .5, y + big * .3), (x + big * .4, y - big * .6)], 1., None); p.disc(x, y, big, .1, 0., 2)
        p.poly([(0, 172), (120, 160), (300, 168), (PW, 158), (PW, PH), (0, PH)], .55, 0., 3)
        for q in range(7):                                  # ferns
            fx = 20 + q * 78
            for a in (-2.6, -2.1, -1.57, -1.04, -.5):
                p.line([(fx, 176), (fx + 15 * math.cos(a), 176 + 19 * math.sin(a))], 0., 3)
        _rex(p, 96, 184, 1.15, ease((t - 1.4) / .8))
        if t > 1.8:
            p.bubble("Hm.", 212, 60, (156, 86), 24, 100)
        g[:] = p.dots()
        return
    if u < .45:
        g[:] = True
        return
    dark = ease((u - 1) / 3)
    p = Pen(.85 - .75 * dark, PW, PH)
    cx = 390
    top = 175 - 210 * ease(u / 2.2)
    for n in range(16):                                     # up it goes
        q = n / 15
        w = 26 + 90 * (1 - q) ** 2 * min(u / 2, 1.4)
        y = 172 + (top - 172) * (1 - q)
        p.disc(cx + 9 * math.sin(n * 2.3 + u), y, w * .6, .75 if n % 2 else .4, .1, 2)
    for n in range(44):                                     # and down again, all over the world, red hot
        vx, vy, b = r.uniform(-1, .25), r.uniform(.5, 1), r.random()
        q = (u * .55 + b) % 1.3
        x, y = cx + vx * 420 * q, 160 - vy * 330 * q + 330 * q * q
        p.line([(x, y), (x - vx * 16, y - 12 * (2 * q - 1))], 1., 3)
    p.poly([(0, 172), (120, 160), (300, 168), (PW, 158), (PW, PH), (0, PH)], .4 - .25 * dark, 0., 3)
    if u < 3.6:
        _rex(p, 96 - 60 * max(u - 1, 0), 184, 1.15, 0.)
    if u > 4.4:                                             # and who's this?
        up = 24 * ease((u - 4.4) / .8)
        x, y = 250, 190
        p.disc(x, y - up + 10, 17, .85, 0., 2)
        for s in (-1, 1):
            p.disc(x + s * 13, y - up - 5, 8, .85, 0., 2); p.disc(x + s * 6, y - up + 7, 3, 0.)
            p.line([(x + s * 4, y - up + 15), (x + s * 21, y - up + 12)], 1., 1)
        p.disc(x, y - up + 14, 3, 0.); p.oval(x - 34, y + 4, x + 34, PH + 10, .1, 0., 2)
        if u > 5.6:
            p.bubble("Hello?", 330, 60, (270, y - up), 24, 130)
    g[:] = p.dots()
    if u < 2.2:
        g[:] = np.roll(g, int(5 * math.sin(t * 60) * (1 - u / 2.2)), 1)


def flood(g, t):
    """The Mediterranean, 5.3 million years ago. It was dry, and salt, a mile and a half down. Then Gibraltar gave way."""
    p = Pen(1., PW, PH)
    sea = 58
    k = ease((t - 4) / 7)
    level = 190 - (190 - sea) * k
    floor = [(150, 60), (176, 128), (230, 176), (310, 184), (400, 178), (466, 120), (PW, 60)]
    p.poly([(150, level), (PW, level), (PW, PH), (150, PH)], .3, None) if t > 4 else None
    p.box(-4, sea, 118, PH, .3, None)
    for x in range(8, 112, 26):
        p.arc(x, sea + 14, 9, 200, 340, 1., 2)
    p.poly([(-4, 176), (70, 160), (104, 96), (118, 46 + 22 * ease((t - 3) / 1.2)), (150, 48 + 22 * ease((t - 3) / 1.2)), *floor[1:], (PW, PH + 4), (-4, PH + 4)], .7, 0., 4)
    if t < 8:                                               # salt
        for n in range(26):
            x = 226 + n * 9
            y = float(np.interp(x, [a for a, _ in floor], [b for _, b in floor])) - 3
            p.poly([(x - 5, y + 3), (x, y - 5 - n % 3 * 2), (x + 5, y + 3)], 1., 0., 1)
    if t > 3.4 and k < 1:                                   # a thousand Niagaras
        for n in range(5):
            pts = [(112 + n * 3, sea + 4 + n), (150, 72 + n), (170 + n * 3, 108 + n * 3), (186 + n * 5, min(level, 180))]
            p.line(pts, 1. if n % 2 else .45, 5)
        for n in range(10):
            q = (t * 1.6 + n / 10) % 1
            p.disc(196 + 34 * (n % 5 - 2) * q, min(level, 176) - 26 * q, 3 + 7 * q, 1., .5, 1)
    p.say("Atlantic", 6, 6, 18, 0., 0, "New York"); p.loud("Mediterranean", 500, 6, 24, 0., 1., 3, align=1, name="New York")
    if t < 3:
        p.loud("Salt", 312, 128, 24, 0., 1., 3, name="New York")
    g[:] = p.dots()


# -- the sea ----------------------------------------------------------------------------------------


def shore(g, t):
    """New York, from the Empire State Building to the edge of the shelf, a hundred miles out. 20,000 years ago to now."""
    k = ease((t - 2.2) / 7)
    years = 20000 * (1 - k)
    feet = float(np.interp(years, (0, 4000, 6000, 8000, 10000, 12000, 14000, 17000, 20000), (0, -12, -25, -50, -120, -200, -260, -370, -400)))     # about: it came up fast, and then it nearly stopped
    p = Pen(1., PW, PH)
    y0, per = 96, 92 / 400
    ground = [(-4, 84), (70, 88), (92, y0 + 2), (380, y0 + 400 * per * .62), (440, y0 + 400 * per), (478, PH + 40), (PW, PH + 60)]
    sea = y0 - feet * per
    p.box(0, sea, PW, PH, .3, None); p.line([(x, sea + 2 * math.sin(x / 9 + t * 3)) for x in range(0, PW + 4, 4)], 0., 3)
    p.poly([*ground, (PW, PH + 80), (-4, PH + 80)], .72, 0., 4)
    p.poly([(26, 86), (26, 48), (32, 48), (32, 28), (38, 28), (38, 8), (40, 8), (40, 28), (46, 28), (46, 48), (52, 48), (52, 87)], .95 if k == 1 else 1., 0. if k > .97 else .6, 2)
    from scenes.geology import fossil
    out = [p.dots()]
    wet = lambda x: np.interp(x, [a for a, _ in ground], [b for _, b in ground]) > sea
    for n, (name, x) in enumerate((("mammoth", 300), ("mastodon", 170))):
        ink, mask = fossil(name, 84, 62)
        x -= 30 * ease((t - 2) / 3) + (200 * max(k - .35 - .2 * n, 0))
        if not wet(x + 30) and x > 80:
            art.stamp(out[0], (ink, mask), round(x - 42), round(np.interp(x, [a for a, _ in ground], [b for _, b in ground]) - ink.shape[0]))
    g[:] = out[0]
    p = Pen(1., 262, 62)
    p.box(0, 0, 261, 61, 1., 0., 3)
    p.say(f"{round(years / 500) * 500:,} years ago" if k < 1 else "Now", 130, 2, 24, 0., name="New York"); p.say(f"{round(-feet / 10) * 10 or round(-feet)} feet lower" if k < 1 else "The beach is here", 130, 32, 18, 0., name="New York")
    g[4:66, PW - 268:PW - 6] = p.dots()


CAUSES = ("Ice melts", "Water swells", "The floor rises", "The land sinks")


def causes(g, t):
    """Four ways to raise a sea."""
    each = 3.2
    n, u = min(int(t / each), 3), t - min(int(t / each), 3) * each
    k = ease(u / 2.4)
    p = Pen(1., PW, PH)
    y = 150 - 34 * k
    p.say(CAUSES[n], 252, 2, 48, 0., name="New York")
    if n == 0:
        p.poly([(0, 118), (190, 128), (240, PH), (0, PH)], .6, 0., 3); high = 62 * (1 - .75 * k)
        p.box(150, y, PW, PH, .35, None); p.line([(x, y + 2 * math.sin(x / 9 + t * 4)) for x in range(150, PW + 4, 4)], 0., 3); p.poly([(0, 118), (190, 128), (240, PH), (0, PH)], .6, 0., 3)
        p.poly([(0, 120), (0, 120 - high * .9), (60, 118 - high), (130, 122 - high * .7), (184 - 40 * k, 128)], 1., 0., 3); p.line([(40, 118 - high * .5), (80, 120 - high * .3)], .4, 2)
        for q in range(5):
            a = (u * .8 + q / 5) % 1
            p.oval(176 + a * 60 - 3, 126 + a * (y - 126) - 4, 176 + a * 60 + 3, 126 + a * (y - 126) + 5, .5)
        p.box(400, y - 20, 440, y + 3, .9, 0., 2); p.box(412, y - 32, 424, y - 20, 0.)
    elif n == 1:
        p.box(120, 70, 330, 204, 1., 0., 5); p.box(124, y - 18, 326, 201, .35, None); p.line([(x, y - 18 + 2 * math.sin(x / 9 + t * 4)) for x in range(124, 328, 4)], 0., 3)
        for q in range(14):                                 # it takes more room when it's warm
            a = q * 2.4 + t * (1 + 3 * k)
            p.disc(150 + (q * 53) % 156 + 7 * math.sin(a) * k, 146 + (q * 31) % 48 + 5 * math.cos(a) * k, 5, 1., 0., 2)
        p.box(380, 66, 402, 176, 1., 0., 3, r=11); p.disc(391, 184, 18, .1, 0., 3); p.box(387, 164 - 80 * k, 395, 180, .1, None)
        for q in range(6):
            p.line([(404, 82 + q * 15), (414, 82 + q * 15)], 0., 2)
    elif n == 2:
        p.box(0, y - 6, PW, PH, .35, None); p.line([(x, y - 6 + 2 * math.sin(x / 9 + t * 4)) for x in range(0, PW + 4, 4)], 0., 3)
        h = 14 + 40 * k
        p.poly([(-4, 196), *[(x, 196 - h * math.exp(-((x - 252) / 90) ** 2)) for x in range(0, PW + 8, 12)], (PW + 4, PH + 4), (-4, PH + 4)], .7, 0., 3)
        p.poly([(240, PH + 4), (248, 196 - h), (256, 196 - h), (264, PH + 4)], 1., 0., 2)
        for x in (60, 420):
            p.box(x - 20, y - 26, x + 20, y - 3, .9, 0., 2); p.box(x - 6, y - 38, x + 6, y - 26, 0.)
    else:
        d = 34 * k
        p.box(0, 156, PW, PH, .35, None)
        p.poly([(-4, 128 + d), (300, 140 + d), (380, PH), (-4, PH + 4)], .7, 0., 3)
        for x in (50, 120, 190):
            yy = 128 + (x / 300) * 12 + d
            p.box(x - 20, yy - 30, x + 20, yy + 2, 1., 0., 2); p.poly([(x - 26, yy - 30), (x, yy - 48), (x + 26, yy - 30)], .2, 0., 2); p.box(x - 5, yy - 16, x + 5, yy + 1, .1)
        m = np.asarray(p.im, float).copy()
        under = np.zeros_like(m, bool)
        under[156:] = True
        m[under & (m > 200)] = 150                          # what's under water
        p.im.paste(_picture(m)); p.line([(x, 156 + 2 * math.sin(x / 9 + t * 4)) for x in range(0, PW + 4, 4)], 0., 3)
        _down(p, 430, 118)
    g[:] = p.dots()


def _down(p, x, y):
    p.poly([(x - 9, y - 40), (x + 9, y - 40), (x + 9, y - 12), (x + 22, y - 12), (x, y + 14), (x - 22, y - 12), (x - 9, y - 12)], 1., 0., 3)


@functools.lru_cache(1)
def _america():
    """America now, and what was under water 80 million years ago, more or less."""
    from scenes.geology import _plates
    m = _plates()[0][0]
    lon, lat = np.meshgrid(np.linspace(-150, -55, 330), np.linspace(66, 20, PH))
    land = m[((90 - lat) * 2).astype(int), ((lon + 180) * 2).astype(int)]
    way = [(-134, 70), (-122, 62), (-114, 54), (-109, 46), (-107, 40), (-105, 34), (-108, 24), (-90, 24), (-88, 34), (-92, 37), (-95, 42), (-97, 48), (-101, 55), (-112, 63), (-120, 70)]
    coast = [(-100, 24), (-86, 33.5), (-83, 33), (-79, 35.5), (-76, 38.6), (-74, 40.4), (-69, 41), (-70, 20), (-100, 20)]
    p = Pen(0., 330, PH)
    at = lambda q: [((a + 150) / 95 * 330, (66 - b) / 46 * PH) for a, b in q]
    p.poly(at(way), 1., None); p.poly(at(coast), 1., None)
    return land, np.asarray(p.im) > 0


def inland(g, t):
    """The Western Interior Seaway. It came in from both ends."""
    land, wet = _america()
    k = ease((t - 1.5) / 4)
    yy, xx = np.mgrid[:PH, :330]
    mid = np.abs(yy - PH * .5) / (PH * .5)
    under = wet & (mid > 1 - k * 1.05)
    dry = land & ~under
    p = np.pad(dry, 1)
    coast = dry & ~(p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:])
    m = np.where(dry, bayer(np.full(dry.shape, .72)), ((xx + 3 * yy) % 13 == 0) & (yy % 6 == 0) & under) | coast
    g[:] = True
    g[:, :330] = m
    with pen(g) as d:
        d.line((331, 0, 331, PH), 0, 3)
        for y, w, size in ((22, "80 million", 24), (50, "years ago", 24)):
            f = font(size, "New York", "bold"); d.text((418 - f.getlength(w) / 2, y), w, 0, f)
        d.fontmode = "1"
    q = Pen(1., 166, 104)                                   # who lives in Kansas
    x, y = 84 + 6 * math.sin(t), 56 + 4 * math.sin(t * 1.3)
    q.poly([(x - 66, y - 14), (x - 38, y), (x - 66, y + 16)], .3, 0., 2); q.poly([(x - 44, y), (x - 10, y - 21), (x + 36, y - 15), (x + 72, y - 4), (x + 34, y + 4), (x + 68, y + 9), (x + 28, y + 17), (x - 12, y + 18)], .3, 0., 2); q.disc(x + 38, y - 8, 4, 1.); q.poly([(x - 6, y + 14), (x + 14, y + 16), (x - 8, y + 38)], .3, 0., 2)
    for n in range(6):
        q.poly([(x + 38 + n * 5, y + 1 - n * .7), (x + 42 + n * 5, y + 1 - n * .7), (x + 40 + n * 5, y + 7)], 1., 0., 1)
    g[86:190, 336:502] = q.dots()
    with pen(g) as d:
        f = font(18, "New York", "bold"); w = "Kansas, then"; d.text((418 - f.getlength(w) / 2, 184), w, 0, f)


def melt(g, t):
    """All the ice there is would raise the sea by 216 feet. The Statue of Liberty, to scale: 305 feet from the ground to the torch."""
    k = ease((t - 1.6) / 7)
    p = Pen(1., PW, PH)
    base, per = 200, 192 / 325                              # the ground's about 20 feet above the sea
    y = lambda feet: base - feet * per
    x = 130
    p.poly([(x - 74, y(20)), (x + 74, y(20)), (x + 84, PH), (x - 84, PH)], .7, 0., 3); p.poly([(x - 50, y(20)), (x + 50, y(20)), (x + 42, y(66)), (x - 42, y(66))], .8, 0., 2)
    p.poly([(x - 28, y(66)), (x + 28, y(66)), (x + 22, y(174)), (x - 22, y(174))], .9, 0., 2)
    for a in (-10, 0, 10):
        p.line([(x + a, y(80)), (x + a * .9, y(160))], .5, 2)
    p.poly([(x - 16, y(174)), (x + 16, y(174)), (x + 11, y(262)), (x - 10, y(262))], .55, 0., 2)
    for a in (-7, 0, 7):
        p.line([(x + a, y(178)), (x + a * .6, y(250))], .2, 1)
    p.limb([(x + 9, y(256)), (x + 17, y(286)), (x + 18, y(306))], .55, 5); p.box(x + 14, y(312), x + 23, y(307), .3); p.poly([(x + 14, y(312)), (x + 19, y(327)), (x + 23, y(312))], 1., 0., 1)
    p.limb([(x - 9, y(254)), (x - 15, y(238)), (x - 8, y(234))], .55, 5); p.poly([(x - 16, y(246)), (x - 7, y(248)), (x - 5, y(228)), (x - 14, y(226))], .95, 0., 1)
    for n in range(7):
        a = math.radians(200 + n * 23)
        p.line([(x + 6 * math.cos(a), y(276) + 6 * math.sin(a)), (x + 15 * math.cos(a), y(276) + 15 * math.sin(a))], 0., 2)
    head(p, x, y(274), 8, dict(skin=.6, hair="short", dye=.4), "wow" if k > .5 else "ok")
    level = y(216 * k)
    m = np.asarray(p.im, float).copy()
    yy = np.arange(PH)[:, None]
    m = np.where(yy > level, m * .35 + 45, m)
    p.im.paste(_picture(m)); p.line([(a, level + 2.5 * math.sin(a / 11 + t * 3)) for a in range(0, PW + 5, 5)], 0., 3)
    p.loud(f"{round(216 * k)} feet", 396, 2, 48, 0., 1., 4, name="New York")
    bx = 262 + 14 * math.sin(t * .4)                        # the ferry still goes
    p.poly([(bx - 40, level - 13), (bx + 40, level - 13), (bx + 32, level + 4), (bx - 32, level + 4)], .3, 0., 2); p.box(bx - 28, level - 28, bx + 28, level - 13, 1., 0., 2); p.box(bx - 6, level - 38, bx + 6, level - 28, .1)
    g[:] = p.dots()
