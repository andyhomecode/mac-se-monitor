"""What rock is it? A tree to walk down, with a question at every fork: vinegar, a hammer, a good look. At the end of each branch there's a rock. For the Geology app."""
import functools
import math

import numpy as np
from PIL import Image

from minigames.kit import Pen, ease

PW, PH = 504, 208                                           # the picture in the window

# question: what's done to the rock, what Dr. Gneiss asks, and the answers, each with where it goes
KEY = {
    "root": ("vinegar", "Start with vinegar. One drop. Does it fizz?", (("It fizzes", "fizz"), ("Nothing", "made"))),
    "fizz": ("board", "Then there\u2019s lime in it. Will it write on a blackboard?", (("It writes", "Chalk"), ("It won\u2019t", "sugar"))),
    "sugar": ("lens", "Look at a broken edge. Does it sparkle, like sugar?", (("Like sugar", "Marble"), ("No, it\u2019s dull", "Limestone"))),
    "made": ("lens", "No lime. Take the lens. What\u2019s it made of?", (("Crystals", "crystals"), ("Grains", "grains"), ("I can\u2019t tell", "fine"))),
    "crystals": ("lens", "Crystals! How are they arranged?", (("In stripes", "Gneiss"), ("Shiny flakes", "Schist"), ("Every which way", "color"))),
    "color": ("lens", "So it cooled slowly, deep down. Is it light or dark?", (("Light", "Granite"), ("Dark", "Diabase"))),
    "grains": ("lens", "Bits of older rocks, stuck together. How big are they?", (("Like pebbles", "pebbles"), ("Like sand", "sand"))),
    "pebbles": ("lens", "Did a river have them first? Are the pebbles round?", (("Round", "Conglomerate"), ("Sharp", "Breccia"))),
    "sand": ("hammer", "Hit it. Stand back. How does it break?", (("Around the grains", "Sandstone"), ("Right through", "Quartzite"))),
    "fine": ("lens", "Too small to see. Then how does it look?", (("Like glass", "Obsidian"), ("Full of holes", "holes"), ("Just plain", "plain"))),
    "holes": ("water", "Those were bubbles. Put it in water. Does it float?", (("It floats!", "Pumice"), ("It sinks", "Scoria"))),
    "plain": ("hammer", "Tap its edge. Does it split into sheets?", (("In sheets", "sheets"), ("In lumps", "lumps"))),
    "sheets": ("hammer", "Now listen. What does it sound like?", (("Clink", "Slate"), ("Thud", "Shale"))),
    "lumps": ("lens", "Pick it up. Is it light, and does it come off on your hands?", (("It\u2019s filthy", "Coal"), ("No, it\u2019s heavy", "Basalt")))}
FIRE, LAYERS, SQUEEZED = "Igneous: from fire", "Sedimentary: in layers", "Metamorphic: squeezed"
# rock: which kind, what she says about it, and what she adds
ROCKS = {
    "Chalk": (LAYERS, "It\u2019s made of shells too small to see. The White Cliffs of Dover are nothing else.", "What\u2019s at the blackboard isn\u2019t chalk any more. It\u2019s plaster."),
    "Marble": (SQUEEZED, "Limestone that was cooked. The Romans used it for everything.", "Tuckahoe, New York, had a quarry. It\u2019s in half of the old banks in Manhattan."),
    "Limestone": (LAYERS, "Old sea floor. The Empire State Building is wearing it. It\u2019s from Indiana.", "Rain eats it, very slowly. That\u2019s where caves come from."),
    "Gneiss": (SQUEEZED, "My favorite. The Bronx has some that\u2019s over a billion years old.", "It\u2019s the oldest thing you can touch in New York City. It isn\u2019t impressed."),
    "Schist": (SQUEEZED, "Manhattan stands on it. You can sit on some in Central Park. The shiny part is mica.", "It was mud, then mountains as high as the Alps. Now it holds up the skyscrapers."),
    "Granite": (FIRE, "It cooled miles down, for a million years. That\u2019s why the crystals are so big.", "It\u2019s in your kitchen counter, and in the curb outside."),
    "Diabase": (FIRE, "Look across the Hudson: the Palisades are a slab of it, and it\u2019s 200 million years old.", "It squeezed in between layers of sandstone, like jam, as the Atlantic opened."),
    "Conglomerate": (LAYERS, "Nature\u2019s concrete. The cliffs at New Paltz are made of it, and climbers love them.", "The pebbles there are white quartz, from mountains that aren\u2019t there any more."),
    "Breccia": (LAYERS, "Sharp pieces haven\u2019t traveled. Something fell down, right here.", "There\u2019s some under every big crater. That\u2019s how the ones that wore away are found."),
    "Sandstone": (LAYERS, "It was a beach, or a desert. Your brownstone is made of it. It\u2019s from New Jersey.", "The brown is rust. It was put up with the layers the wrong way around, so it peels."),
    "Quartzite": (SQUEEZED, "Sandstone that\u2019s been pressed until the grains gave up. Steel won\u2019t scratch it.", "It\u2019s about the last thing to wear away, so it\u2019s often what\u2019s on top of a mountain."),
    "Obsidian": (FIRE, "Lava that cooled too fast for crystals. The edge is sharper than a surgeon\u2019s knife.", "The Aztecs made mirrors of it. A queen\u2019s magician had one, to see ghosts in."),
    "Pumice": (FIRE, "Lava foam. It\u2019s the only rock that floats, and it\u2019s good for your feet.", "In 1883 there were rafts of it at sea after Krakatoa. You could walk on some of them."),
    "Scoria": (FIRE, "Lava that was fizzing when it froze. It\u2019s in your barbecue.", "It\u2019s red when the iron in it has rusted. Whole hills are made of it, out West."),
    "Slate": (SQUEEZED, "Shale that\u2019s been squeezed. It\u2019s a roof, a blackboard and a pool table.", "Red slate comes from Granville, New York, and hardly from anywhere else."),
    "Shale": (LAYERS, "It was mud. It\u2019s the commonest rock there is on land, and it\u2019s full of fossils.", "The Catskills are made of it, with sandstone. All of it\u2019s mud from bigger mountains."),
    "Coal": (LAYERS, "It\u2019s a swamp from 300 million years ago. That\u2019s sunlight that you\u2019re burning.", "It took ten feet of dead plants to make one foot of it."),
    "Basalt": (FIRE, "Plain, and it\u2019s everywhere. The floor of every ocean is made of it.", "It\u2019s the dark part of the Moon, too. The man in the Moon is lava.")}


def way(rock, at="root"):
    """[(question, which answer)], from the top of the tree to that rock, or that question."""
    for k, (_, to) in enumerate(KEY[at][2]):
        if to == rock:
            return [(at, k)]
        if to in KEY:
            more = way(rock, to)
            if more:
                return [(at, k), *more]
    return []


@functools.lru_cache(1)
def _tree():
    """Where each question and each rock is on the little map: {name: (x, y)}, and what comes from what."""
    spots, leaf = {}, [0]

    def put(name, deep):
        if name in ROCKS:
            spots[name] = 384 + deep * 19, 8 + leaf[0] * (PH - 16) / (len(ROCKS) - 1)
            leaf[0] += 1
        else:
            ys = [put(to, deep + 1) for _, to in KEY[name][2]]
            spots[name] = 384 + deep * 19, sum(ys) / len(ys)
        return spots[name][1]
    put("root", 0)
    return spots


def _map(p, gone, now, t):
    """The whole tree, small, and which way we came down it. gone: [(question, answer)]"""
    spots = _tree()
    p.box(368, -2, PW + 2, PH + 2, 1., 0., 3)
    been = {(a, KEY[a][2][k][1]) for a, k in gone}
    for bold in (0, 1):
        for a, (_, _, some) in KEY.items():
            for _, b in some:
                if ((a, b) in been) == bold:
                    (x0, y0), (x1, y1) = spots[a], spots[b]
                    p.line([(x0, y0), (x0 + 7, y1), (x1, y1)], 0. if bold else .45, 5 if bold else 1)
    for name, (x, y) in spots.items():
        r = 4 if name in KEY else 3
        p.disc(x, y, r, 0. if name in {a for a, _ in gone} else 1., 0., 1)
    x, y = spots[now]
    p.disc(x, y, 7 + 2 * math.sin(t * 7), 0.); p.disc(x, y, 3, 1.)


@functools.lru_cache(40)
def specimen(name, wide=150, tall=116):
    """A piece of it: (picture, where it is). "?" is a rock that nobody has looked at yet."""
    r = np.random.default_rng(sum(map(ord, name)))
    p = Pen({"Chalk": .98, "Marble": 1., "Limestone": .85, "Gneiss": .95, "Schist": .5, "Granite": .9, "Diabase": .3, "Conglomerate": .7, "Breccia": .55, "Sandstone": .72, "Quartzite": .95, "Obsidian": .05, "Pumice": .92, "Scoria": .35, "Slate": .4, "Shale": .62, "Coal": .08,
             "Basalt": .28}.get(name, .7), wide, tall)
    spots = lambda n: zip(r.uniform(0, wide, n), r.uniform(0, tall, n), r.random(n))
    if name == "Marble":
        for k in range(6):
            y = r.uniform(-10, tall)
            p.line([(x, y + x * .25 + 9 * math.sin(x / 17 + k * 2) + 4 * math.sin(x / 6)) for x in range(0, wide + 6, 5)], .45 if k % 2 else .7, 3 if k % 2 else 6)
        for x, y, _ in spots(40):
            p.disc(x, y, 1, .3, None)
    elif name == "Limestone":
        for x, y, q in spots(16):                           # shells
            p.cap(x - 9, y - 7, x + 9, y + 9, 180, 360, .95, .1, 1); [p.line([(x, y + 1), (x + a, y - 6)], .3, 1) for a in (-6, 0, 6)]
        for x, y, q in spots(10):
            p.disc(x, y, 4, 1., .2, 1); p.disc(x, y, 1, 0., None)
    elif name == "Gneiss":
        for k in range(9):
            p.line([(x, k * 15 + 6 * math.sin(x / 21 + k * .35) + 3 * math.sin(x / 8)) for x in range(-4, wide + 6, 4)], (.12, .55)[k % 2], 7 if k % 2 == 0 else 4)
    elif name == "Schist":
        for x, y, q in spots(150):
            p.line([(x - 6, y + 2 * math.sin(x / 15)), (x + 6, y + 2 * math.sin((x + 12) / 15))], 1. if q > .5 else .15, 2)
        for x, y, q in spots(8):
            p.line([(x - 5, y), (x + 5, y)], 1., 1); p.line([(x, y - 5), (x, y + 5)], 1., 1); p.disc(x, y, 2, 1., None)
    elif name in ("Granite", "Diabase", "Quartzite"):
        n = dict(Granite=150, Diabase=90, Quartzite=60)[name]
        for x, y, q in spots(n):
            s, a = 3 + 5 * r.random(), r.uniform(0, 3)
            g = dict(Granite=(0., .5, 1., .75)[int(q * 4)], Diabase=(.75, 0., .5, .15)[int(q * 4)], Quartzite=(1., .85, .75, 1.)[int(q * 4)])[name]
            if name == "Diabase":
                p.line([(x - s * math.cos(a), y - s * math.sin(a)), (x + s * math.cos(a), y + s * math.sin(a))], g, 2)
            else:
                p.poly([(x + s * math.cos(a + k * 1.3), y + s * (1 if k % 2 else .7) * math.sin(a + k * 1.3)) for k in range(5)], g, .4 if name == "Quartzite" else None, 1)
    elif name in ("Conglomerate", "Breccia"):
        for x, y, q in spots(46):
            s = 5 + 11 * r.random()
            if name == "Conglomerate":
                p.oval(x - s, y - s * .75, x + s, y + s * .75, (1., .9, .45)[int(q * 3)], 0., 2)
            else:
                p.poly([(x + s * (.6 + .8 * r.random()) * math.cos(k * 1.5), y + s * (.6 + .8 * r.random()) * math.sin(k * 1.5)) for k in range(4)], (1., .8, .2)[int(q * 3)], 0., 2)
    elif name == "Sandstone":
        for x, y, q in spots(420):
            p.disc(x, y, 1, 0. if q > .4 else 1., None)
        for k in range(5):
            p.line([(x, 12 + k * 25 + x * .1) for x in range(0, wide, 9)], .35, 1)
    elif name == "Obsidian":
        for k in range(7):                                  # it breaks in curves
            p.arc(30, 14, 22 + k * 15, 5, 80, .75 if k % 2 else .4, 2); p.arc(wide - 20, tall - 6, 12 + k * 9, 180, 260, .6, 1)
        p.poly([(38, 20), (70, 26), (52, 40)], 1., None)
    elif name in ("Pumice", "Scoria"):
        for x, y, q in spots(130):
            s = 1.5 + 5 * q * q
            p.oval(x - s, y - s * .8, x + s, y + s * .8, .3 if name == "Pumice" else 0., .75 if name == "Scoria" else 0., 1)
    elif name in ("Slate", "Shale"):
        step = 9 if name == "Slate" else 6
        for k in range(tall // step + 2):
            p.line([(x, k * step + (0 if name == "Slate" else 2 * math.sin(x / 7 + k * 2))) for x in range(0, wide + 8, 8)], .1 if k % 3 == 0 else .75 if name == "Slate" else .3, 2 if k % 3 == 0 else 1)
    elif name == "Coal":
        for x, y, q in spots(26):
            p.poly([(x, y), (x + 16 * q + 4, y - 5), (x + 12 * q, y + 7)], (.95, .4, .2)[int(q * 3)], None)
    elif name == "Basalt":
        for x, y, q in spots(90):
            p.disc(x, y, 1, .7 if q > .5 else 0., None)
        for x, y, q in spots(9):
            p.disc(x, y, 3, .05, .6, 1)
    elif name == "Chalk":
        for x, y, q in spots(30):
            p.disc(x, y, 1, .5, None)
    flat = name in ("Slate", "Shale")
    q = np.linspace(0, 2 * np.pi, 13 if name != "Obsidian" else 9)[:-1]
    far = r.uniform(.84, 1., len(q))
    a, b = wide / 2 - 3, (tall / 2 - 3) * (.62 if flat else 1)
    if flat:
        pts = [(4, tall * .3), (wide * .3, tall * .2), (wide * .86, tall * .22), (wide - 5, tall * .42), (wide - 12, tall * .72), (wide * .55, tall * .8), (wide * .12, tall * .76)]
    else:
        pts = [(wide / 2 + a * f * np.cos(k), tall / 2 + b * f * np.sin(k)) for f, k in zip(far, q)]
    low = Pen(0., wide, tall)                               # darker at the bottom right
    low.poly([(x - 13, y - 15) for x, y in pts], 1., None)
    dark = np.asarray(p.im, float) * np.where(np.asarray(low.im) > 0, 1, .55)
    p.im.paste(Image.fromarray(dark.astype(np.uint8)))
    if name == "?":
        p.say("?", wide / 2, tall / 2 - 44, 72, 0., name="New York")
    p.line([*pts, pts[0]], 0., 4)
    m = Pen(0., wide, tall)
    m.d.polygon([(round(x), round(y)) for x, y in pts], 255, 255, 3)
    return p.im, m.im


def _put(p, name, cx, cy, wide=150, tall=116, turn=0):
    im, m = specimen(name, wide, tall)
    if turn:
        im, m = im.rotate(turn, expand=True), m.rotate(turn, expand=True)
    p.im.paste(im, (round(cx - im.width / 2), round(cy - im.height / 2)), m)


def _does(p, what, name, t, goes):
    """What's done to it: a drop of vinegar, a look, a tap. goes: the first of the answers is true of it, or None if nobody knows."""
    x, y = 96, 118
    if what == "water":
        up = 0 if goes else 34 * ease(t / 1.2)
        p.box(12, 84, 180, 200, .75, 0., 4)
        _put(p, name, x, 92 + up + 3 * math.sin(t * 3), 96, 72); p.im.paste(Pen(.55, 160, 82 if not goes else 74).im, (17, 114 if not goes else 122), Pen(.45, 160, 82 if not goes else 74).im)
        p.line([(a, 112 + 3 * math.sin(a / 11 + t * 4)) for a in range(16, 180, 5)], 0., 3)
        return
    jolt = 0
    if what == "hammer":
        k = t % 1.6
        a = 1.1 * ease(min(k / 1.1, 1)) * (1 if k < 1.1 else 0) if k < 1.22 else 0
        jolt = 3 * math.sin(k * 60) if 1.22 < k < 1.4 else 0
    _put(p, name, x + jolt, y + 14)
    if what == "hammer":
        hx, hy = x + 36, 62
        P = lambda u, v: (hx + 74 + (u - 74) * math.cos(-a) - v * math.sin(-a), hy + (u - 74) * math.sin(a) * 1. + v * math.cos(a) - 40 * math.sin(a))
        p.limb([P(4, 0), P(92, 0)], .75, 9); p.poly([P(-10, -16), P(9, -16), P(9, 22), P(-10, 22)], .15, 0., 2)
        if 1.2 < k < 1.42:
            for n in range(7):
                q = -.4 - n * .4
                p.line([(hx + 16 * math.cos(q), hy + 24 + 16 * math.sin(q)), (hx + 34 * math.cos(q), hy + 24 + 34 * math.sin(q))], 0., 3)
    elif what == "vinegar":
        p.box(x - 13, -8, x + 13, 18, .3, 0., 3, r=8); p.poly([(x - 9, 18), (x + 9, 18), (x + 3, 38), (x - 3, 38)], 1., 0., 2)
        k = t % 1.3
        if k < .4:
            p.oval(x - 4, 38 + 90 * k * k * 2, x + 4, 48 + 90 * k * k * 2, .4)
        if goes and t > .4:
            for n in range(12):
                q = (t * .9 + n / 12) % 1
                p.disc(x + (n * 37 % 60 - 30) * (.4 + q * .6), 82 - 52 * q, 2 + 6 * q, 1., 0., 2)
    elif what == "lens":
        lx, ly = x + 34 * math.sin(t * 1.1), y + 8 + 16 * math.sin(t * 1.7)
        im, m = specimen(name)
        r = 37
        big = im.crop((round(lx - x + 75 - r / 2), round(ly - y - 14 + 58 - r / 2), round(lx - x + 75 + r / 2), round(ly - y - 14 + 58 + r / 2))).resize((2 * r, 2 * r), Image.NEAREST)
        ring = Pen(0., 2 * r, 2 * r)
        ring.d.ellipse((0, 0, 2 * r - 1, 2 * r - 1), 255)
        p.im.paste(big, (round(lx - r), round(ly - r)), ring.im); p.disc(lx, ly, r, None, 0., 5); p.limb([(lx + r * .75, ly + r * .75), (lx + r * 1.5, ly + r * 1.5)], .3, 9)
    elif what == "board":
        p.box(8, 6, 184, 58, .12, 0., 4); long = 150 * min(t / 1.6, 1)
        if goes is not False:
            p.line([(20 + a, 32 + 12 * math.sin(a / 9)) for a in range(0, max(int(long), 2), 3)], 1., 4)


def ask(g, node, at, t, gone=(), rock=None, sure=0.):
    """A fork. at: the answer that's picked, or None. rock: the one that's really in her hand, if anybody knows."""
    what, _, some = KEY[node]
    p = Pen(1., PW, PH)
    goes = None if rock is None else some[0][1] == rock or some[0][1] in {a for a, _ in way(rock)}
    _does(p, what, rock or "?", t, goes if rock else node == "root")
    for k, (words, _) in enumerate(some):
        high = 48 if len(some) == 3 else 56
        y = PH / 2 - high * len(some) / 2 + k * high + 4
        on = k == at
        p.box(174, y, 362, y + high - 9, 0. if on else 1., 0., 3, r=11)
        size = 24 if len(words) < 12 else 18
        p.say(words, 268, y + (high - 9) / 2 - (17 if size == 24 else 13), size, 1. if on else 0., name="New York")
    _map(p, list(gone), node, t)
    g[:] = p.dots()


def answer(g, rock, t):
    """The end of the branch."""
    kind = ROCKS[rock][0]
    p = Pen(1., PW, PH)
    big = 1 + .25 * max(1 - t / .18, 0)
    _put(p, rock, 104, 134, round(188 * big), round(140 * big))
    size = 48 if len(rock) < 11 else 36
    p.say(rock, 184, {48: 0, 36: 8}[size], size, 0., name="New York")
    a, b = kind.split(": ")
    p.say(a, 284, 104, 24 if len(a) < 10 else 18, 0., name="New York"); p.say(b, 284, 134, 18, 0., name="New York", style="")
    _map(p, way(rock), rock, t)
    g[:] = p.dots()


def walk(g, rock, t, each=2.5):
    """All the way down the tree, by itself. Returns (what she says, since when)."""
    steps = way(rock)
    n = int(t / each)
    if n >= len(steps):
        answer(g, rock, t - len(steps) * each)
        return ROCKS[rock][1], t - len(steps) * each
    node, k = steps[n]
    u = t - n * each
    ask(g, node, k if u > each - .7 else None, u, steps[:n], rock)
    return KEY[node][1], u
