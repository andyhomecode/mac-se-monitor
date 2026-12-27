"""Geology: a program for school, with Dr. Ruby Gneiss (gneiss.py). The ages of the Earth, down a cliff and round a clock; the continents, going where they really went for 600 million years, and
New York with them; what shapes the land, in cutaway; and fossils, knocked out of the rock with a hammer. There's a staircase up through the periods, the worst days there ever were and what the
sea does (deeptime.py), photographs of places, a tree to find out what rock it is (rockkey.py), and facts (geofacts.py).

The right knob goes through all of it. A click on a fossil shows how it was pictured in 1893, or where on the Earth it lived. Anywhere else, it's a quiz. By itself it gives a short class,
dealt from a deck, so it's a different one each time. In the tree the knob goes between the answers, and a click takes that branch. The old coasts are from getplates.py and the engravings from getfossils.py."""
import functools
import os
import random

import numpy as np
from PIL import Image, ImageDraw

import art
import deeptime
import geofacts
import gneiss
import icons
import macui
import rockkey
import rocks
from engraved import turned
from paint import black, halo, large, pen, wrapped, words
from screen import DATA, H, W, atkinson, bayer, font

FPS, EACH, ALL = 15, 12, 20                                 # seconds for one thing, and for all of the continents' travels
BOX = 3, 21, 506, 228                                       # the window
PW, PH = 504, 208                                           # the picture in it
MENUS = "File", "Eras", "Disasters", "Plates", "Places", "Forces", "Sea", "Fossils", "Rocks"
CLIMB, FORK = 1.9, 2.4                                      # seconds for each step of the staircase, and each question in the tree
BORN = 4540                                                 # millions of years

# From the top down: its name, when it began and ended in millions of years, what it's drawn as, and a fossil in it
PERIODS = [("Quaternary", 2.6, 0, "till", "mammoth"), ("Neogene", 23, 2.6, "clay", "deinotherium"), ("Paleogene", 66, 23, "sandstone", "brontops"), ("Cretaceous", 143, 66, "chalk", "triceratops"),
           ("Jurassic", 201, 143, "limestone", "ammonite"), ("Triassic", 252, 201, "sandstone", "footprint"), ("Permian", 299, 252, "conglomerate", "platysomus"), ("Carboniferous", 359, 299, "coal", "lepidodendron"),
           ("Devonian", 420, 359, "sandstone", "pterichthys"), ("Silurian", 443, 420, "limestone", "eurypterus"), ("Ordovician", 487, 443, "shale", "horncoral"), ("Cambrian", 539, 487, "shale", "trilobite"),
           ("Precambrian", BORN, 539, "gneiss", None)]
WHEN = {name: (a, b) for name, a, b, *_ in PERIODS}
# name, its first and last layer, how long ago, and what she says. Then a question about it
ERAS = [("Cenozoic", 0, 2, "66 million years ago to now", "The age of mammals. It isn\u2019t over, so you\u2019re in it. Say hello.", ("What ended the dinosaurs?", ("A big rock", "The cold", "Cats"), 0, "A rock six miles wide. It came down in Mexico.")),
        ("Mesozoic", 3, 5, "252 to 66 million years ago", "The age of reptiles. Dinosaurs had it for 160 million years.", ("Who lived closer in time to Tyrannosaurus?", ("Stegosaurus", "You"), 1, "You. By about 14 million years.")),
        ("Paleozoic", 6, 11, "539 to 252 million years ago", "Fish, then forests, then things with legs to walk around in them.", ("What is coal made of?", ("Old lava", "Old swamps", "Old dinosaurs"), 1, "Swamps. Every lump was once a plant.")),
        ("Precambrian", 12, 12, "Everything before that", "Nearly nine tenths of all time, and nobody home but slime.", ("Who made the air we breathe?", ("Trees", "Slime", "Volcanoes"), 1, "Tiny green slime, over two billion years. Thank it."))]
DAY = [(4540, "The Earth begins", "Suppose it all happened in one day. It begins at midnight."), (3700, "Something\u2019s alive", "Half past four, and there\u2019s life. It\u2019s one cell. Give it time."),
       (2400, "Air to breathe", "Before lunch, a little oxygen. The slime made it."), (539, "Animals", "It\u2019s after nine at night before anybody has legs."),
       (230, "Dinosaurs", "Dinosaurs at a quarter to eleven."), (66, "No more dinosaurs", "And gone by twenty to twelve."), (.3, "You", "You came in six seconds before midnight. Wipe your feet.")]
TRAVELS = [(600, "Six hundred million years ago. Look for the star: that\u2019s New York."), (485, "New York is a beach, well south of the equator."), (400, "The land is coming together. Slowly. There\u2019s no hurry."),
           (335, "Pangaea! Everything\u2019s in one place. No boats needed."), (200, "It cracks, and the Atlantic Ocean pours in."), (120, "South America waves goodbye to Africa. Look how they fit!"),
           (50, "India runs into Asia. That\u2019s the Himalayas."), (4, "And here we are. Don\u2019t get comfortable.")]
EDGES = [("Coming Apart", "apart", "New sea floor comes up in the middle. The Atlantic gets an inch wider every year.",
          ("Where can you walk between two plates?", ("Iceland", "Bermuda", "New Jersey"), 0, "Iceland. It\u2019s coming apart, but very politely.")),
         ("Going Under", "under", "Sea floor slides under the land, and rock melts. That\u2019s how Japan got its volcanoes.",
          ("The top of Mount Everest is made of", ("Lava", "Sea floor", "Ice"), 1, "Sea floor. There are sea creatures in it.")),
         ("Sliding By", "past", "Los Angeles is on its way to San Francisco. It\u2019ll be there in 15 million years.",
          ("How fast does a continent go?", ("Like a snail", "Like a fingernail", "Like the M15 bus"), 1, "As fast as your nails grow. The bus is a little faster."))]
FORCES = [("Volcanoes", "volcano", "Rock melts, and it wants out. A volcano builds itself, one mess at a time.",
           ("Before it comes out, lava is called", ("Magma", "Soup", "Basalt"), 0, "Magma. Don\u2019t order it as a soup.")),
          ("Earthquakes", "quake", "Rock bends, and bends. Then it doesn\u2019t. What you feel is all of it letting go at once.",
           ("How much more does an 8 shake than a 7?", ("A little", "Twice", "Ten times"), 2, "Ten times. And there\u2019s 32 times the energy.")),
          ("Mountains", "fold", "Push a rug against a wall, and you\u2019ve made the Alps. It only takes longer.",
           ("Which mountains are the oldest?", ("Rockies", "Appalachians", "Himalayas"), 1, "The Appalachians. They\u2019re worn down. So would you be.")),
          ("Water", "water", "A river and six million years: that\u2019s all it took to make the Grand Canyon.",
           ("What wins in the end, rock or water?", ("Rock", "Water"), 1, "Water. It has all the time in the world.")),
          ("Ice", "ice", "Twenty thousand years ago, this sat on Manhattan. Long Island is dirt that it pushed.",
           ("What did the ice leave behind?", ("Long Island", "The subway", "Pizza"), 0, "Long Island. It\u2019s a pile of dirt, with beaches.")),
          ("Rocks", "cycle", "Rocks turn into other rocks. None of them ever really retires.",
           ("Marble used to be", ("Limestone", "Sand", "Lava"), 0, "Limestone, before it was squeezed and cooked."))]
# file, name, period, what she says, and under the picture from 1893
FOSSILS = [("trilobite", "Trilobite", "Cambrian", "One of the first animals with eyes. It could see trouble coming.", None),
           ("horncoral", "Horn Coral", "Ordovician", "Corals grow a line a day. From old ones we know a year once had 400 days.", None),
           ("eurypterus", "Sea Scorpion", "Silurian", "New York made it the state fossil in 1984. A good year.", "Its cousins grew bigger than you."),
           ("pterichthys", "Armored Fish", "Devonian", "A stonemason found it in Scotland. Nobody could say what it was.", None),
           ("lepidodendron", "Scale Tree", "Carboniferous", "A hundred feet tall. It fell in a swamp, and now it\u2019s coal.", None),
           ("platysomus", "Platysomus", "Permian", "Then came the Great Dying. About nine in ten kinds of sea animals were gone.", None),
           ("footprint", "Hand Beast", "Triassic", "For a century nobody knew whose foot it was. Likely a cousin of the crocodile.", None),
           ("ammonite", "Ammonite", "Jurassic", "It had gas in its shell to float, like a submarine.", None),
           ("ichthyosaur", "Ichthyosaur", "Jurassic", "Mary Anning was twelve when she dug up the first famous one.", "Fish-Lizards. They got the fin right!"),
           ("stegosaurus", "Stegosaurus", "Jurassic", "Twenty-five feet long, and its brain was the size of a lime.", "They thought its tail dragged."),
           ("brontosaurus", "Brontosaurus", "Jurassic", "At the museum in Pittsburgh it had the wrong head until 1979.", "They thought it had to live in water."),
           ("archaeopteryx", "First Bird", "Jurassic", "Feathers like a bird, and claws like a dinosaur. It\u2019s a bit of both.", None),
           ("triceratops", "Triceratops", "Cretaceous", "When its horns first turned up, they were taken for a buffalo\u2019s. A big buffalo.", "Only four years after it was found."),
           ("iguanodon", "Iguanodon", "Cretaceous", "For fifty years they put its thumb on its nose.", "It didn\u2019t really stand like that."),
           ("nummulites", "Coin Stone", "Paleogene", "One cell each, and as big as a quarter. The pyramids are full of them.", None),
           ("brontops", "Thunder Beast", "Paleogene", "The Sioux found its bones after storms, and said it made the thunder.", "It weighed as much as an elephant."),
           ("deinotherium", "Deinotherium", "Neogene", "An elephant with its tusks on its chin. Nobody\u2019s sure what for.", None),
           ("mammoth", "Mammoth", "Quaternary", "The last ones were still around when the pyramids were built.", "People painted it from life. In caves."),
           ("mastodon", "Mastodon", "Quaternary", "In 1801 they dug one up near Newburgh, New York. It cost 50 cents to see.", "This is the kind from New York."),
           ("megatherium", "Giant Sloth", "Quaternary", "A sloth as big as an elephant. It didn\u2019t climb trees. It pulled them down.", "Tourists from South America.")]
# When she says something on the way up the stairs
ON_THE_WAY = {0: "A step for each period, starting at the bottom. I\u2019ve had my coffee. Let\u2019s go!", 3: "Here come the plants. Then the bugs, and then somebody with legs.", 6: "Hold on to something here. Nine out of ten didn\u2019t.", 8: "Dinosaurs. For three whole steps!",
              10: "And mammals. We\u2019re nearly there.", 12: "Here we are. And that\u2019s the view: everything that ever happened."}
# name, the picture, what she says, and a question
DISASTERS = [("How We Got the Moon", deeptime.moon, "Something as big as Mars ran into us. The Moon is what flew off, we think.", ("What\u2019s the Moon made of?", ("Cheese", "Us", "Mars"), 1, "Us, mostly. Its rocks and ours are nearly the same.")),
             ("Snowball Earth", deeptime.snowball, "It froze over, right down to the equator, or nearly. Volcanoes thawed it out.", ("Who lived through it?", ("Slime", "Penguins", "Nobody"), 0, "Slime. Slime lives through everything.")),
             ("The Great Dying", deeptime.dying, "252 million years ago, Siberia split open, and it ran lava for ages. The sea went bad.", ("How long did life take to get over it?", ("A year", "A thousand years", "10 million years"), 2, "Ten million years. Be nice to the Earth. It holds a grudge.")),
             ("A Bad Day in Spring", deeptime.meteor, "A rock six miles wide, 66 million years ago. It took ten minutes to ruin everything.", ("Which dinosaurs lived through it?", ("None", "Birds", "The small ones"), 1, "Birds. One of them stole my sandwich once.")),
             ("The Biggest Waterfall", deeptime.flood, "The Mediterranean had dried up. Gibraltar broke, and it filled again in a few years.", ("What\u2019s under the Mediterranean?", ("Salt", "Atlantis", "Lava"), 0, "Salt. In places there\u2019s a mile of it."))]
SEAS = [("Where the Beach Was", deeptime.shore, "The beach was once a hundred miles out. Fishermen net mammoth teeth.", ("Where did all of the water go?", ("Into ice", "Into space", "New Jersey"), 0, "Into ice. It was two miles thick over Canada.")),
        ("Why the Sea Comes Up", deeptime.causes, "Four ways to raise a sea. Today it\u2019s the first two. In New York, the last one, too.", ("How much has it come up here since 1900?", ("An inch", "A foot", "Ten feet"), 1, "A foot, at the Battery. The land\u2019s been going down as well.")),
        ("When Kansas Was a Sea", deeptime.inland, "The sea was hundreds of feet higher, and it cut America in two. Kansas had sharks.", ("Why was it so high?", ("No ice at all", "More rain", "Bigger fish"), 0, "No ice, and a sea floor that was swollen and hot.")),
        ("If It All Melted", deeptime.melt, "All of the ice there is would raise it 216 feet. It would take thousands of years.", ("What would be gone?", ("Florida", "Denver", "The Catskills"), 0, "Florida, all of it. And Delaware, but give people time to notice."))]
TITLE = "I\u2019m Dr. Gneiss. You say it \u201cnice.\u201d Watch your thumbs, please."
TITLE_QUIZ = "How do you say \u201cgneiss\u201d?", ("Guh-niece", "Nice", "Geneva"), 1, "Nice! And thank you."
COME_BACK = "Hey! Come back here!", "They never do that.", "Well, it wasn\u2019t dead."

_Y, _X = np.mgrid[:PH, :PW]
_col = np.arange(PW)


def ease(k):
    k = min(max(k, 0), 1)
    return k * k * (3 - 2 * k)


def ago(a, b=None):
    """Millions of years, in words."""
    n = lambda v: f"{v:g}"
    return f"{n(a)} to {n(b)} million years ago" if b else f"{n(a)} million years ago to now"


# -- pictures ----------------------------------------------------------------------------


@functools.lru_cache(40)
def fossil(name, wide=300, tall=196):
    """An engraving, no larger than that: (ink, mask), black on white."""
    im = Image.open(os.path.join(DATA, "fossils", name + ".png")).convert("L")
    im.thumbnail((wide, tall), Image.LANCZOS)
    gray = np.asarray(im, float) / 255
    ink = atkinson(gray)
    solid = np.pad(gray < .93, 1)                           # what's paper, all the way round it, can be seen through
    around = Image.fromarray(np.where(solid, 255, 0).astype(np.uint8))
    ImageDraw.floodfill(around, (0, 0), 128)
    return ink, np.asarray(around)[1:-1, 1:-1] != 128


@functools.lru_cache(4)
def plate(name):
    """How it was pictured in 1893, on the whole screen."""
    return atkinson(np.asarray(Image.open(os.path.join(DATA, "fossils", name + "_1893.png")).convert("L"), float) / 255)


@functools.lru_cache(8)
def place(name):
    """A photograph, in dots, as big as the window."""
    return atkinson(np.asarray(Image.open(os.path.join(DATA, "places", name + ".png")).convert("L"), float) / 255)


@functools.lru_cache(1)
def _plates():
    with np.load(os.path.join(DATA, "plates.npz")) as z:
        land = np.unpackbits(z["land"], axis=1).reshape(-1, 360, 720).astype(bool)
        return land, z["york"], int(z["step"])


def earth(when, wide=416, tall=208):
    """(a map of the Earth that many million years ago, where New York is on it)"""
    land, york, step = _plates()
    k = min(max(round(when / step), 0), len(land) - 1)
    m = land[k][(np.arange(tall) + .5).astype(int) * 360 // tall][:, (np.arange(wide) + .5).astype(int) * 720 // wide]
    lon, lat = york[k]
    return m, ((lon + 180) / 360 * wide, (90 - lat) / 180 * tall)


def _map(g, when, t, left=0):
    """That, with the sea in black. The land's edge is white, and New York's a star."""
    m, (x, y) = earth(when)
    tall, wide = m.shape
    p = np.pad(m, 1)
    coast = m & ~(p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:])
    part = m & bayer(np.full(m.shape, .72)) | coast
    part[tall // 2, ::6] ^= True                            # the equator
    g[:tall, left:left + wide] = part
    with pen(g) as d:
        x += left
        d.ellipse((x - 9, y - 9, x + 9, y + 9), 0, 1, 2)
        q = [(x + (8 if k % 2 == 0 else 3.4) * np.sin(k * np.pi / 5), y - (8 if k % 2 == 0 else 3.4) * np.cos(k * np.pi / 5)) for k in range(10)]
        if t % 1 < .75:
            d.polygon(q, 1)
    return x, y


# -- cutaways: each draws a picture PW x PH, t seconds after it began. k, how far it's got ------------------------------


def _wave(seed, much=3.):
    r = np.random.default_rng(seed)
    a, b, c = r.uniform(0, 6.28, 3)
    return much * (np.sin(_col / 61 + a) + .6 * np.sin(_col / 27 + b) + .3 * np.sin(_col / 11 + c))


def _arrow(d, x, y, way, size=1.):
    s = size * way
    p = [(x, y - 7 * size), (x + 22 * s, y - 7 * size), (x + 22 * s, y - 16 * size), (x + 44 * s, y), (x + 22 * s, y + 16 * size), (x + 22 * s, y + 7 * size), (x, y + 7 * size)]
    d.polygon(p, 1)
    d.line([*p, p[0]], 0, 3)


def _smoke(g, x, y, t, much=1., n=12, high=90):
    """Puffs going up from a mountain."""
    for m in range(n):
        age = (t * .22 + m / n) % 1
        r = (5 + 24 * age) * much
        cx, cy = x + 10 * np.sin(m * 2.4 + t) * age + 44 * age * age, y - age * high
        puff = (_X - cx) ** 2 + (_Y - cy) ** 2 < r * r
        g[(_X - cx) ** 2 + (_Y - cy) ** 2 < (r + 1.6) ** 2] = False
        rocks.paint(g, puff, "gray" if (m % 3 == 0) else "sandstone" if m % 3 == 1 else "magma")


def _apart(g, t):
    """The middle of an ocean. The floor's in stripes, the same on both sides, since the magnetic poles change places now and then and the rock remembers."""
    go, mid = t * 9, PW // 2
    sea, floor = 34, 96 + 34 * (1 - np.exp(-np.abs(_col - mid) / 90.)) + _wave(4, 1.2)
    hot = floor + 46
    ridge = np.abs(_col - mid) < 7
    floor = np.where(ridge, floor + 10, floor)
    g[_Y >= sea] = False
    g[(_Y >= sea) & ((_X + 3 * _Y) % 11 == 0) & (_Y % 5 == 0)] = True
    way = np.where(_col < mid, -1, 1)
    rocks.layers(g, [floor, hot], ["basalt", "magma"], way * go, 0, _Y >= floor)
    far = np.abs(_col - mid) - go                           # stripes
    dark = (np.floor(far / 34).astype(int) % 2 == 0)[None] & (_Y > floor + 3) & (_Y < hot - 3)
    g[dark & ((_X + _Y) % 2 == 0)] = False
    up = np.abs(_X - mid) < 5 + np.clip(_Y - floor, 0, 99) * .22                                # what comes up in the middle
    up &= _Y >= floor
    g[up] = ((_Y + int(t * 22)) % 9 > 2)[up]
    with pen(g) as d:
        for m in range(9):                                  # bubbles
            age = (t * .3 + m / 9) % 1
            x, y, r = mid + 16 * np.sin(m * 2 + t) * age, 100 - age * 60, 2 + 4 * age
            d.ellipse((x - r, y - r, x + r, y + r), 0, 1, 2)
        _arrow(d, mid - 90, 172, -1); _arrow(d, mid + 90, 172, 1)
        for side in (-1, 1):                                # and two ships, further apart all the time
            x = mid + side * (54 + go * .9)
            d.polygon([(x - 24, 24), (x + 24, 24), (x + 17, 36), (x - 17, 36)], 0)
            d.rectangle((x - 9, 14, x + 9, 24), 1, 0, 2); d.rectangle((x - 3, 6, x + 4, 14), 0)
        d.line([(x, sea + 2 * np.sin(x / 9 + t * 3)) for x in range(0, PW, 4)], 1, 2)


def _under(g, t):
    """The sea floor going down under the land."""
    go, bend = t * 9, 205
    sea = 66
    down = np.where(_col < bend, 104, 104 + np.clip(_col - bend, 0, 999) ** 1.22 * .33)
    land = np.where(_col < bend - 14, 999, np.where(_col < 270, 104 - (_col - bend + 14) * .62, 54 + _wave(8, 1.5)))
    peak = np.clip(48 - np.abs(_col - 385) * .82, 0, 99)
    land = np.where(_col > 300, land - peak, land)
    g[(_Y >= sea) & (_X < 262)] = False
    g[(_Y >= sea) & (_X < 262) & ((_X + 3 * _Y) % 11 == 0) & (_Y % 5 == 0)] = True
    rocks.paint(g, (_Y >= np.minimum(land, down)), "magma")
    rocks.paint(g, (_Y >= land) & (_Y < down), "granite")
    slab = (_Y >= down) & (_Y < down + 38)
    rocks.paint(g, slab, "basalt", go, np.where(_col < bend, 0, down - 104))
    for edge in (land, down, down + 38):
        g[(_Y >= edge - 1.5) & (_Y <= edge + 1) & ((_Y >= land - 2) | (_Y >= down - 2))] = False
    x = 385                                                 # and what melts comes up
    pipe = (np.abs(_X - x - 4 * np.sin(_Y / 15 + 1)) < 5) & (_Y > land) & (_Y < down)
    g[pipe] = ((_Y + int(t * 20)) % 9 > 2)[pipe]
    pool = ((_X - x) / 40) ** 2 + ((_Y - 128) / 15) ** 2 < 1
    g[pool] = bayer(np.full(g.shape, .3))[pool]
    _smoke(g, x, 8, t, .8, 9, 40)
    with pen(g) as d:
        for m in range(5):                                  # quakes, on the way down
            age = (t * .7 + m * .37) % 1
            qx = 250 + m * 42
            qy = np.interp(qx, _col, down)
            r = 3 + 12 * age
            if age < .8:
                d.ellipse((qx - r, qy - r, qx + r, qy + r), None, 0, 2)
        _arrow(d, 40, 124, 1)
        hx = 60 + (t * 5) % 60
        d.polygon([(hx - 20, 57), (hx + 20, 57), (hx + 14, 68), (hx - 14, 68)], 0); d.polygon([(hx, 20), (hx, 54), (hx + 20, 54)], 1, 0)
        for x in (440, 462, 484):                           # houses
            d.rectangle((x - 7, 42, x + 7, 54), 1, 0); d.polygon([(x - 10, 42), (x, 32), (x + 10, 42)], 0)
        d.line([(x, sea + 2 * np.sin(x / 9 + t * 3)) for x in range(0, 262, 4)], 1, 2)


def _past(g, t):
    """From above: a road, a fence and a brook, and the two halves of the country going different ways."""
    jump = 14 * np.floor(t / 2) + 14 * ease((t % 2) / .18 if t % 2 < .18 else 1)
    go, line = jump, PH // 2
    g[:] = True
    for half, way in ((_Y < line, 1), (_Y >= line, -1)):
        dx = way * go
        rocks.paint(g, half & ((_X - dx) % 160 < 80), "clay", dx)
        rocks.paint(g, half & ((_X - dx) % 160 >= 80) & (_Y % 7 < 2), "gray", dx)
        x = _X - dx
        road = half & (np.abs((x - 250) - (_Y - line) * .25) < 17)
        g[road] = False
        g[half & (np.abs((x - 250) - (_Y - line) * .25) < 1.6) & (_Y % 22 < 12)] = True
        brook = half & (np.abs(x - 90 - 12 * np.sin(_Y / 17)) < 9)
        g[brook] = ((_Y * 2 + _X + int(t * 14)) % 7 > 1)[brook]
        g[half & (np.abs(np.abs(x - 90 - 12 * np.sin(_Y / 17)) - 9.5) < 1.2)] = False
    with pen(g) as d:
        for way, ys in ((1, (28, 74)), (-1, (134, 184))):
            for n, y in enumerate(ys):
                for bx in (-60, 30, 160, 340, 400, 470, 560):
                    x = bx + n * 18 + way * go
                    for grow, ink in ((2, 0), (0, 1)):     # a tree, from above
                        for q in range(6):
                            u, v = x + 8 * np.cos(q * np.pi / 3), y + 8 * np.sin(q * np.pi / 3)
                            d.ellipse((u - 5 - grow, v - 5 - grow, u + 5 + grow, v + 5 + grow), ink)
                    d.ellipse((x - 6, y - 6, x + 6, y + 6), 1)
                    d.line((x - 3, y - 2, x + 2, y + 3), 0, 2); d.line((x + 3, y - 4, x + 5, y - 1), 0, 2)
        d.line([(x, line + 3 * np.sin(x / 13) + 2 * np.sin(x / 5)) for x in range(0, PW + 4, 4)], 0, 6)
        d.line([(x, line + 3 * np.sin(x / 13) + 2 * np.sin(x / 5)) for x in range(0, PW + 4, 4)], 1, 2)
        _arrow(d, 390, 52, 1, 1.1); _arrow(d, 440, 160, -1, 1.1)
        cx, cy = 234 + go, 40                                             # somebody who was on the way somewhere
        d.rounded_rectangle((cx - 9, cy - 16, cx + 9, cy + 16), 5, 1, 0, 2); d.rectangle((cx - 6, cy + 2, cx + 6, cy + 8), 0)
    if t % 2 < .25:
        g[:] = np.roll(g, 3 if int(t * 30) % 2 else -3, 0)


def _volcano(g, t):
    """In half, so you can see the plumbing. It's taller after each time."""
    each = 4.
    n, u = int(t // each), t % each
    tall = 58 + min(n, 3) * 17 + 17 * ease((u - 1.6) / 2)
    x, foot = 250, 142
    ground = np.full(PW, float(foot)) + _wave(3, 1.5)
    slope = foot - np.clip(tall - np.abs(_col - x) * tall / (tall * 1.75), 0, None)
    top = np.minimum(ground, slope)
    crater = np.abs(_col - x) < 11
    top = np.where(crater, top + 7 - np.abs(_col - x) * .4, top)
    rocks.layers(g, [ground, ground + 22, ground + 40], ["limestone", "shale", "granite"], 0, 0, _Y >= ground)
    cone = (_Y >= top) & (_Y < ground)
    g[cone] = True
    shell = np.floor((_Y - top[None]) / 9).astype(int)       # one layer for each mess
    rocks.paint(g, cone & (shell % 2 == 0), "sandstone")
    g[cone & (((_Y - top[None]) % 9).astype(int) == 0)] = False
    g[np.abs(_Y - top) < 1.2] = False
    pressure = ease(u / 1.4)
    chamber = ((_X - x) / (84 + 10 * pressure)) ** 2 + ((_Y - 190) / (22 + 5 * pressure)) ** 2 < 1
    pipe = (np.abs(_X - x - 5 * np.sin(_Y / 19)) < 7) & (_Y > top + 3) & (_Y < 186)
    hot = chamber | pipe
    edge = np.pad(hot, 1)
    edge = edge[:-2, 1:-1] | edge[2:, 1:-1] | edge[1:-1, :-2] | edge[1:-1, 2:]
    g[edge & ~hot] = False
    g[hot] = (bayer(np.full(g.shape, .3)) | ((_Y + _X // 9 + int(t * 26)) % 15 < 3))[hot]
    mouth = foot - tall + 4
    going = 1.2 < u < 3.4
    _smoke(g, x, mouth, t, 1.1 if going else .55, 12 if going else 6, mouth + 10)
    if going:
        r = np.random.default_rng(n)
        with pen(g) as d:
            for vx, vy, b in r.uniform((-1, .6, 0), (1, 1, 1), (30, 3)):
                age = (u * .9 + b) % 1.1
                px, py = x + vx * 150 * age, mouth - vy * 190 * age + 190 * age * age
                d.rectangle((px - 3, py - 3, px + 3, py + 3), 0); d.rectangle((px - 1, py - 1, px + 1, py + 1), 1)
            for side in (-1, 1):                            # and down the sides
                long = ease((u - 1.4) / 1.8) * tall * 1.5
                pts = [(x + side * s + 2 * np.sin(s / 5), np.interp(x + side * s, _col, top) + 1) for s in np.arange(6, max(long, 8), 4)]
                if len(pts) > 1:
                    d.line(pts, 0, 11); d.line(pts, 1, 5)


def _quake(g, t):
    """Stress, for four seconds. Then it slips."""
    each = 4.6
    n, u = int(t // each), t % each
    slip = ease((u - 3) / .14)
    load = min(u / 3, 1) * (1 - slip)
    drop = 13 * (n + slip)
    lean = lambda y: (y - 60) * .55
    fault = _X > 262 + lean(_Y)
    base = 74 + _wave(6, 1.5)
    bend = 9 * load * np.exp(-np.abs(_col - 262) / 60.)      # the ground's pulled out of shape first
    for side, dy in ((~fault, -drop / 2 + bend), (fault, drop / 2 - bend)):
        dy = np.broadcast_to(dy, PW)
        rocks.layers(g, [base + dy, base + 26 + dy, base + 58 + dy, base + 92 + dy], ["sandstone", "limestone", "shale", "granite"], 0, dy, side & (_Y >= base + dy - 1))
    g[(np.abs(_X - 262 - lean(_Y)) < 2) & (_Y > 72 - drop / 2)] = False
    top = np.where(_col < 262, base - drop / 2 + bend, base + drop / 2 - bend)
    shaking = 0 < u - 3 < 1.5 or t > each and u < .1
    jolt = lambda k: (3.5 * np.sin(t * 60 + k) * np.exp(-(u - 3) * 1.6)) if shaking and u > 3 else 0
    with pen(g) as d:
        for x in (60, 130, 200, 330, 400, 466):             # a street
            y = np.interp(x, _col, top) + 1
            a = jolt(x) / 2
            tall = 26 + x % 3 * 7
            d.polygon([(x - 13, y), (x + 13, y), (x + 13 + a * 2, y - tall), (x - 13 + a * 2, y - tall)], 1)
            d.line([(x - 13, y), (x + 13, y), (x + 13 + a * 2, y - tall), (x - 13 + a * 2, y - tall), (x - 13, y)], 0, 2)
            d.polygon([(x - 17 + a * 2, y - tall), (x + a * 3, y - tall - 14), (x + 17 + a * 2, y - tall)], 0)
            d.rectangle((x - 4, y - 11, x + 4, y), 0)
        if u > 3:                                           # out it goes, in rings
            for m in range(4):
                r = (u - 3) * 190 - m * 26
                if 0 < r < 330:
                    d.ellipse((290 - r, 126 - r, 290 + r, 126 + r), None, 1, 5); d.ellipse((290 - r, 126 - r, 290 + r, 126 + r), None, 0, 2)
    if shaking:
        g[:] = np.roll(g, int(jolt(1)), 1)


def _fold(g, t):
    """Flat for a moment, and then the squeeze."""
    k = ease(t / 8.5)
    high, wide = 62 * k, 82.
    x = _col - PW / 2
    shape = np.exp(-(x / 170.) ** 2)
    fold = lambda depth: high * shape * (1 + .3 * np.sin(x / 47. + 1)) * (np.cos(x / wide * 2 * np.pi * (1 + .28 * k) + .7 * k * np.sin(x / 66.)) * .62 + .5) * np.exp(-depth / 150.)
    base = (112, 130, 148, 168, 190)
    tops = [b - fold(b - 112) + _wave(2, .8) for b in base]
    rocks.layers(g, tops, ["sandstone", "limestone", "shale", "chalk", "granite"], np.rint(-x * .12 * k), -fold(30), _Y >= tops[0] - 1)
    snow = (_Y >= tops[0]) & (_Y < tops[0] + 11 + 3 * np.sin(_X / 3.)) & (_Y < 72)
    g[snow] = True
    with pen(g) as d:
        gap = 34 * k
        for side, x0 in ((1, 6 + gap), (-1, PW - 6 - gap)):
            _arrow(d, x0, 172, side, 1.15)
        peak = int(np.argmin(tops[0]))
        y = tops[0][peak]
        d.line((peak, y, peak, y - 24), 0, 2); d.polygon([(peak, y - 24), (peak + 18, y - 19), (peak, y - 13)], 0)               # somebody has been up already
    art.stamp(g, art.cairo("z"), 96, int(np.interp(110, _col, tops[0])) - 17)                      # Clarus isn't worried


HARD = [("sandstone", 26, .35), ("shale", 24, 1.7), ("limestone", 32, .3), ("shale", 22, 1.6), ("sandstone", 30, .45), ("granite", 80, .35)]


def _water(g, t):
    """A canyon. Hard rock leaves cliffs, and soft rock leaves slopes."""
    deep = 8 + 140 * ease(t / 9.5) ** .9
    top, tops, y = 40, [], 40
    slope = np.zeros(PH + 40)
    for name, thick, soft in HARD:
        tops.append(np.full(PW, float(y)))
        slope[y:y + thick] = soft
        y += thick
    bed = int(min(top + deep, PH - 14))
    half = np.zeros(PH)
    half[:bed] = np.cumsum(slope[:bed][::-1])[::-1] + 13
    half[:top] = 999
    half[bed:] = 0
    mid = PW / 2 + 14 * np.sin(np.arange(PH) / 26)
    open_ = np.abs(_X - mid[:, None] - 5 * np.sin(_Y / 7) * (_Y < bed)) < half[:, None]
    rocks.layers(g, tops, [n for n, *_ in HARD], 0, 0, (_Y >= top) & ~open_)
    edge = np.pad(open_, 1)
    edge = (edge[:-2, 1:-1] | edge[2:, 1:-1] | edge[1:-1, :-2] | edge[1:-1, 2:]) & ~open_ & (_Y >= top - 1)
    g[edge] = False
    river = open_ & (_Y >= bed - 9) & (_Y > top)
    g[river] = ((_X * 2 + _Y * 5 + int(t * 40)) % 9 > 3)[river]
    with pen(g) as d:
        for m in range(3):                                  # birds
            x, y = (t * 26 + m * 190) % (PW + 60) - 30, 18 + 5 * m + 4 * np.sin(t * 2 + m)
            up = 5 * np.sin(t * 9 + m)
            d.line([(x - 9, y - up), (x, y), (x + 9, y - up)], 0, 2)
        for x in (24, 52, 470):                             # and pines
            for s in range(3):
                d.polygon([(x - 9 + s * 2, 40 - s * 8), (x, 28 - s * 8), (x + 9 - s * 2, 40 - s * 8)], 0)
        y = bed + 9                                         # how deep
        if t > 9.6:
            d.rectangle((PW - 132, 4, PW - 56, 34), 1, 0, 2); words(d, PW - 94, 7, "1 mile", font(18, "New York", "bold"), 0, .5)


def _ice(g, t):
    """The Empire State Building wasn't there. It's only to show how high."""
    front = 40 + 330 * ease(t / 8.5)
    foot = 162
    ground = foot + _wave(9, 1.2)
    rocks.layers(g, [ground, ground + 18], ["till", "gneiss"], 0, 0, _Y >= ground)
    with pen(g) as d:                                       # to scale: 1,250 feet to the roof
        tower = [(212, foot), (212, 122), (219, 122), (219, 74), (226, 74), (226, 60), (232, 60), (232, 48), (238, 48), (240, 34), (240, 14), (242, 14), (242, 34), (244, 48), (250, 48), (250, 60), (256, 60), (256, 74), (263, 74),
                 (263, 122), (270, 122), (270, foot)]
        d.polygon(tower, 1); d.line(tower, 0, 2)
        for x in range(217, 267, 7):
            d.line((x, 126, x, foot - 3), 0) if x < 268 else None
        for x in range(224, 262, 6):
            d.line((x, 78, x, 120), 0)
    surface = foot - 128 * np.sqrt(np.clip((front - _col) / 330., 0, 1)) ** .8
    ice = (_Y >= surface) & (_Y < ground) & (_X < front)
    inside = g.copy()
    g[ice] = True
    g[ice & (((_X * 3 + _Y * 7 - int(front) * 3) % 61 == 0) | ((_X - _Y - int(front)) % 97 == 0))] = False                         # cracks
    g[ice & ~inside & ((_X + _Y) % 2 == 0)] = False          # the tower, through the ice
    line = (np.abs(_Y - surface) < 1.6) & (_X < front + 1)
    g[line] = False
    pile = 12 + 26 * ease(t / 8.5)                          # and all that dirt in front
    hill = foot - np.clip(pile - np.abs(_col - front - pile) * .72, 0, None)
    heap = (_Y >= hill) & (_Y < ground) & (_X >= front - 4)
    rocks.paint(g, heap, "till", front)
    g[(np.abs(_Y - hill) < 1.3) & (_X >= front - 4) & (hill < foot - .5)] = False
    with pen(g) as d:
        for m in range(26):                                 # snow
            x, y = (m * 71 + t * 30 + 9 * np.sin(t + m)) % PW, (m * 47 + t * 38) % 150
            d.rectangle((x, y, x + 2, y + 2), 1, 0)
        if t > 9:
            words(d, 432, 96, "Long Island", font(18, "New York", "bold"), 0, .5)


def _cycle(g, t):
    """Three kinds, and how to get from one to the next."""
    k = int(t / 3.9) % 3
    kinds = ("Igneous", "from fire", "granite"), ("Sedimentary", "in layers", "limestone"), ("Metamorphic", "squeezed", "gneiss")
    for n, (name, how, pattern) in enumerate(kinds):
        cx, cy = 88 + n * 164, 96 - (6 * abs(np.sin(t * 5)) if n == k else 0)
        r = np.random.default_rng(n + 2)
        q = np.linspace(0, 2 * np.pi, 12)[:-1]
        far = r.uniform(.82, 1.1, 11)
        pts = [(cx + 62 * f * np.cos(a), cy + 46 * f * np.sin(a)) for f, a in zip(far, q)]
        m = black()[:PH, :PW]
        with pen(m) as d:
            d.polygon(pts, 1)
        rocks.paint(g, m, pattern, cx, int(cy))
        with pen(g) as d:
            d.line([*pts, pts[0]], 0, 3)
            if n == k:
                d.rounded_rectangle((cx - 78, 152, cx + 78, 204), 8, 0)
            large(d, cx, 154, name, 150, (24, 18), int(n == k), .5, style="bold")
            words(d, cx, 179, how, font(18, "New York"), int(n == k), .5)
            if n < 2:
                _arrow(d, cx + 66, 20, 1, .75)
        if n == 0:
            _smoke(g, cx, 40, t, .4, 5, 34)


CUTAWAYS = dict(apart=_apart, under=_under, past=_past, volcano=_volcano, quake=_quake, fold=_fold, water=_water, ice=_ice, cycle=_cycle)


# -- the cliff, all of it --------------------------------------------------------------------

LAYER, DEEP = 128, 300                                      # how thick a period is, and the last one


@functools.lru_cache(1)
def cliff():
    """Every period, from the grass down, with a fossil in each."""
    tall = 60 + LAYER * (len(PERIODS) - 1) + DEEP
    g = np.ones((tall, PW), bool)
    y = np.arange(tall)[:, None]
    tops = [60 + LAYER * n + (_wave(n + 20, 4) if n else np.zeros(PW)) for n in range(len(PERIODS))]
    for n, (name, _, _, pattern, bones) in enumerate(PERIODS):
        where = (y >= tops[n]) & (y < (tops[n + 1] if n + 1 < len(tops) else tall))
        rocks.paint(g, where, pattern)
        g[(np.abs(y - tops[n]) < 1.6)] = False
        if bones:
            ink, mask = fossil(bones, 150, 92)
            h, w = ink.shape
            x0, y0 = 56 + (n * 53) % 40, int(60 + LAYER * n + 14 + (96 - h) / 2)
            m = np.zeros((h + 16, w + 16), bool)
            m[8:-8, 8:-8] = mask
            for _ in range(5):                              # a little clear stone round it
                p = np.pad(m, 1)
                m = p[1:-1, 1:-1] | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
            art.stamp(g, (np.ones_like(m), m), x0 - 8, y0 - 8)
            art.stamp(g, (ink, mask), x0, y0)
    grass = (y > 52 + 3 * np.sin(_col * 1.7) + 2 * np.sin(_col * .9)) & (y < 60)
    g[grass] = (_col % 3 == 0)[None].repeat(tall, 0)[grass]
    r = np.random.default_rng(1)                            # at the bottom, hot
    start = tall - 90
    glow = np.clip((y - start) / 90., 0, 1) * np.ones(PW)
    g[:] &= ~(bayer(glow * .8) & (y > start))
    return g


class Geology:
    name, fps, title = "geology", FPS, "Geology"
    box, enter = BOX, None
    loading = "Knocking on rocks\u2026", art.bigger(icons.HAMMER)
    paged, settle, flat = True, None, False
    extra_for, too_for, open_for, short = 9, EACH, 12, (-1,)

    def __init__(self, sample=False, when=None):
        self.all, self.kinds = [], {}
        bind = functools.partial

        def add(kind, draw, chapter, said, about, long=EACH):
            """A page. about: the question behind it, or whatever a click shows."""
            self.kinds.setdefault(kind, []).append(len(self.all))
            self.all.append((draw, chapter, said, about, long))
        add("title", self._title, None, TITLE, TITLE_QUIZ, 6)
        add("clock", self._clock, "Eras", None, ("Which came first?", ("Trees", "Sharks", "Dinosaurs"), 1, "Sharks. They\u2019re older than trees."), 15)
        add("stairs", self._stairs, "Eras", None, ("Which step is the biggest, really?", ("The first", "The last"), 0, "The first. To scale, it\u2019d be seven times all the others."), len(PERIODS) * CLIMB + 2)
        for k, name in enumerate(deeptime.ORDER):
            add("step", bind(self._step, k), "Eras", None, None)
        for n, e in enumerate(ERAS):
            add("era", bind(self._era, n), "Eras", e[4], e[5])
        for e in DISASTERS:
            add("disaster", bind(self._film, e), "Disasters", e[2], e[3], 13)
        add("travels", self._travels, "Plates", None, ("New York used to be next to", ("Ohio", "Morocco", "Japan"), 1, "Morocco, about. They took different planes."), ALL)
        for e in EDGES:
            add("edge", bind(self._cut, e), "Plates", e[2], e[3])
        for name, (called, said, more) in geofacts.PLACES.items():
            add("place", bind(self._place, name, called), "Places", said, more)
        for e in FORCES:
            add("force", bind(self._cut, e), "Forces", e[2], e[3])
        for e in SEAS:
            add("sea", bind(self._film, e), "Sea", e[2], e[3], 13)
        for k, x in enumerate(FOSSILS):
            add("fossil", bind(self._fossil, k), "Fossils", x[3], k)
        add("key", self._key, "Rocks", None, None, 17)
        add("fact", self._fact, "Rocks", None, None, 9)
        self.first, self.pages = self.kinds["fossil"][0], len(self.all)
        self.kind = {n: kind for kind, some in self.kinds.items() for n in some}
        # and the tree. It has a stop for every answer, and one for every rock, which only a click leads to
        self.tree = [(node, k) for node in rockkey.KEY for k in range(len(rockkey.KEY[node][2]))] + [(rock, None) for rock in rockkey.ROCKS]
        self.rng, self.decks = random.Random(), {}
        self.said, self.fact, self.rock = {}, 0, "Gneiss"
        cliff()                                             # half a second's work, so not in the middle of the show
        self.begin()

    # -- what's shown by itself: a few of each, dealt ----------------------------------------

    def _deal(self, which, some):
        if not self.decks.get(which):
            self.decks[which] = list(some)
            self.rng.shuffle(self.decks[which])
        return self.decks[which].pop()

    def begin(self):
        """A new class."""
        self.shy = self.rng.random() < .3 and self.rng.choice(COME_BACK)                       # one fossil in three classes gets away
        a = self.kinds
        self.said = {name: self._deal("said " + name, range(len(some))) for name, some in deeptime.STEPS.items()}
        self.fact, self.rock = self._deal("facts", range(len(geofacts.FACTS))), self._deal("rocks", rockkey.ROCKS)
        course = [0, self._deal("time", [*a["clock"], *a["stairs"], *a["era"], *a["step"]]), self._deal("land", [*a["travels"], *a["edge"], *a["force"]]), self._deal("places", a["place"]),
                  self._deal("big", [*a["disaster"], *a["sea"]]), self._deal("fossils", a["fossil"]), self._deal("end", [*a["key"] * 2, *a["fact"]])]
        self.course = sorted(set(course))
        self.starts, n = [], 0
        for k in self.course:
            self.starts.append(n)
            n += round(self.all[k][4] * FPS)
        self.frames, self.seconds = n, n / FPS
        others = [k for k in range(self.pages) if k not in self.course and self.all[k][4] <= 13]
        self.too = self.rng.sample(others, len(others))
        self.extras = [k for k, n in enumerate(self.course) if self.kind[n] in ("fossil", "place", "disaster", "sea")]

    def _at(self, i):
        i %= self.frames
        k = next(n for n in range(len(self.starts) - 1, -1, -1) if self.starts[n] <= i)
        return self.course[k], (i - self.starts[k]) / FPS

    def first_stop(self, i):
        return self._at(i)[0]

    def frame(self, i):
        n, t = self._at(i)
        return self._draw(n, t, self.shy if self.kind[n] == "fossil" else None)

    # -- the knob ----------------------------------------------------------------------------

    def stops(self):
        return self.pages + len(self.tree)

    def turn(self, n, way):
        """From page to page. At a question in the tree, from answer to answer, and at a rock, on to the next page."""
        if n >= self.pages:
            node, k = self.tree[n - self.pages]
            if k is not None:
                return self.pages + self.tree.index((node, (k + way) % len(rockkey.KEY[node][2])))
            n = self.kinds["key"][0]
        return (n + way) % self.pages

    def jump(self, n):
        """What a click goes to, or None if there's something behind the page instead."""
        if n < self.pages:
            if self.kind[n] == "fact":
                self.fact = self._deal("facts", range(len(geofacts.FACTS)))
                return n
            return self.pages if self.kind[n] == "key" else None
        node, k = self.tree[n - self.pages]
        to = "root" if k is None else rockkey.KEY[node][2][k][1]                                # from a rock, all over again with the next one
        return self.pages + self.tree.index((to, None if to in rockkey.ROCKS else 0))

    def pick(self, n, opened, t, age):
        if n >= self.pages:
            return self._branch(*self.tree[n - self.pages], t if not opened else age, age)
        kind, about, long = self.kind[n], self.all[n][3], self.all[n][4]
        if kind == "step":
            return self._step(deeptime.ORDER.index(self._name(n)), "Eras", None, age, int(opened))
        if not opened or kind in ("key", "fact"):
            return self._draw(n, min(age, long - .05) if kind in ("clock", "travels", "stairs") else age)
        if kind == "place":
            return self._place(self.all[n][0].args[0], self.all[n][0].args[1], "Places", about, age + 1)
        return self._more(FOSSILS[about], age) if kind == "fossil" else self._quiz(n, about, age)

    def _name(self, n):
        return deeptime.ORDER[n - self.kinds["step"][0]]

    # -- the screen -------------------------------------------------------------------------

    @staticmethod
    @functools.lru_cache(8)
    def _desk(chapter, title):
        """The desktop, the menus with one of them down in black, and a window."""
        y, x = np.mgrid[:H, :W]
        f = (x + y) % 2 == 0
        with pen(f) as d:
            d.rectangle((0, 0, W, macui.MENU_H - 2), 1); d.line((0, macui.MENU_H - 1, W, macui.MENU_H - 1), 0)
            mx = 40
            for m in MENUS:
                wide = int(d.textlength(m, font(12)))
                if m == chapter:
                    d.rectangle((mx - 7, 1, mx + wide + 6, macui.MENU_H - 2), 0)
                d.text((mx, 3), m, int(m == chapter), font(12))
                mx += wide + 14
        art.stamp(f, art.TINY_MAC, 17, 2)
        inside = macui.window(f, *BOX, title)
        f[inside] = True
        return macui.round_corners(f), inside

    def _page(self, chapter, title, g, said, t, pose="point"):
        f, inside = self._desk(chapter, title)
        f = f.copy()
        part = f[inside]
        h, w = min(part.shape[0], g.shape[0]), min(part.shape[1], g.shape[1])
        part[:h, :w] = g[:h, :w]
        return gneiss.says(f, said, t, pose)

    def _draw(self, n, t, shy=None):
        draw, chapter, said, *_ = self.all[n]
        if shy and self.kind.get(n) == "fossil":
            return draw(chapter, said, t, shy)
        return draw(chapter, said, t)

    def _title(self, chapter, said, t):
        g = np.ones((PH, PW), bool)
        hits = [.8, 1.5, 2.2]
        with pen(g) as d:
            words(d, 330, 34, "Geology", font(72, "New York", "bold"), 0, .5)
            words(d, 330, 124, "with Dr. Gneiss", font(24, "New York"), 0, .5)
        self._stone(g, 88, 112, t, hits, "ammonite")
        return self._page(chapter, "Geology", g, said, t - 1, "wave")

    def _stone(self, g, cx, cy, t, hits, name, wide=150, tall=150):
        """A rock with something in it, and the hammer. After the last hit it's out."""
        out = t - hits[-1]
        ink, mask = fossil(name, wide, tall)
        h, w = ink.shape
        if out >= 0:
            art.stamp(g, (ink, mask), int(cx - w / 2), int(cy - h / 2))
        r = np.random.default_rng(len(name))
        q = np.linspace(0, 2 * np.pi, 15)[:-1]
        a, b = max(w / 2 + 14, 50), max(h / 2 + 10, 50)
        a, b = min(a, cx + 20), min(b, PH / 2 - 2)
        pts = [(cx + a * f * np.cos(k), cy + b * f * np.sin(k)) for f, k in zip(r.uniform(.9, 1.06, 14), q)]
        done = sum(t >= x for x in hits)
        if out < 0:
            m = np.zeros((PH, PW), bool)
            with pen(m) as d:
                d.polygon(pts, 1)
            rocks.paint(g, m, "granite")
            shade = m & ((_X - cx) / a + (_Y - cy) / b > .55)
            g[shade & ((_X + _Y) % 2 == 0)] = False
            with pen(g) as d:
                d.line([*pts, pts[0]], 0, 3)
                for k in range(done):                       # cracks
                    for j in range(3):
                        z = np.array([[0, 0], *np.cumsum(r.uniform((6, -10), (22, 10), (4 + k, 2)), 0)])
                        turn = j * 2.1 + k
                        x = cx + z[:, 0] * np.cos(turn) - z[:, 1] * np.sin(turn)
                        y = cy - b * .3 + z[:, 0] * np.sin(turn) + z[:, 1] * np.cos(turn)
                        d.line([*zip(x, y)], 0, 3)
        elif out < .9:                                      # bits of it, all over
            with pen(g) as d:
                for k in range(26):
                    v, s = r.uniform(120, 330), r.uniform(4, 13)
                    turn = r.uniform(0, 6.28)
                    x, y = cx + v * out * np.cos(turn) * 1.3, cy + v * out * np.sin(turn) + 260 * out * out
                    p = [(x + s * np.cos(j * 2.1 + out * 9), y + s * np.sin(j * 2.1 + out * 9)) for j in range(3)]
                    d.polygon(p, 1); d.line([*p, p[0]], 0, 2)
        if out < .5:                                        # the hammer: up slowly, and down fast
            coming = next((x for x in hits if x > t), None)
            back = min((coming - t) / .45, 1) if coming else 0
            after = min(t - max((x for x in hits if x <= t), default=-9), 1)
            turn = 62 * ease(back) - 6 * (after < .1) + (120 * out if out > 0 else 0)
            pic, u, v = turned(HAMMER(), turn)
            px, py = cx + 6, cy - b * .3 - 4                # where it hits
            c, s = np.cos(np.radians(turn)), np.sin(np.radians(turn))
            hand = px + 130, py - 30                        # somebody's holding it here, and that's where it turns
            dx, dy = 80, 0                                  # the hand, from the middle of its picture
            art.stamp(g, pic, int(hand[0] - (dx * c - dy * s) - u), int(hand[1] - (dx * s + dy * c) - v))
            if after < .12 and done:
                with pen(g) as d:
                    for k in range(8):
                        z = k * np.pi / 4 + .3
                        d.line((px + 10 * np.cos(z), py + 10 * np.sin(z), px + 26 * np.cos(z), py + 26 * np.sin(z)), 0, 3)

    def _clock(self, chapter, said, t):
        """All of it in one day."""
        stay = 2.
        n = min(int(t / stay), len(DAY) - 1)
        hour = lambda a: (1 - a / BORN) * 24
        was, now = hour(DAY[max(n - 1, 0)][0]), hour(DAY[n][0])
        k = ease((t - n * stay) / .9)
        h = was + (now - was) * k
        g = np.ones((PH, PW), bool)
        cx, cy, r = 106, 104, 96
        with pen(g) as d:
            d.ellipse((cx - r, cy - r, cx + r, cy + r), 1, 0, 5)
            for m in range(12):
                a = m * np.pi / 6
                d.line((cx + 78 * np.sin(a), cy - 78 * np.cos(a), cx + 87 * np.sin(a), cy - 87 * np.cos(a)), 0, 5 if m % 3 == 0 else 2)
            for a, long, wide in ((h / 12 * 2 * np.pi, 46, 9), (h % 1 * 2 * np.pi, 74, 5)):
                d.line((cx - 10 * np.sin(a), cy + 10 * np.cos(a), cx + long * np.sin(a), cy - long * np.cos(a)), 0, wide)
            d.ellipse((cx - 7, cy - 7, cx + 7, cy + 7), 0)
            s = min(int(h * 3600), 86399)
            hh, mm = s // 3600, s // 60 % 60
            clock = f"{(hh - 1) % 12 + 1}:{mm:02}" + (f":{s % 60:02}" if n == len(DAY) - 1 and k > .9 else "")
            words(d, 358, 18, clock + (" AM" if hh < 12 else " PM"), font(48, "New York", "bold"), 0, .5) if len(clock) < 7 else large(d, 358, 24, clock + " PM", 280, (36,), 0, .5, style="bold")
            if k > .8:
                y = 92
                for row in wrapped(DAY[n][1], font(36, "New York", "bold"), 280):
                    words(d, 358, y, row, font(36, "New York", "bold"), 0, .5)
                    y += 42
        return self._page(chapter, "If the Earth Were One Day Old", g, DAY[n][2], t - n * stay, "point" if n < len(DAY) - 1 else "wave")

    def _stairs(self, chapter, said, t):
        """All the way up, without stopping."""
        g = np.ones((PH, PW), bool)
        k = min(int(t / CLIMB), len(PERIODS) - 1)
        deeptime.stairs(g, t - k * CLIMB, k, _tiny(), PERIODS, True)
        at = max(n for n in ON_THE_WAY if n <= k)
        return self._page(chapter, "Up Through Time", g, ON_THE_WAY[at], t - at * CLIMB, "up" if at < 12 else "wave")

    def _step(self, k, chapter, said, t, more=0):
        """One of them. more: something else about it."""
        g = np.ones((PH, PW), bool)
        deeptime.stairs(g, t if not more else 9, k, _tiny(), PERIODS)
        some = deeptime.STEPS[deeptime.ORDER[k]]
        return self._page(chapter, f"Up Through Time: {deeptime.ORDER[k]}", g, some[(self.said[deeptime.ORDER[k]] + more) % len(some)], t - (1 if not more else 0), "point")

    def _film(self, about, chapter, said, t):
        name, draw, *_ = about
        g = np.ones((PH, PW), bool)
        draw(g, t)
        return self._page(chapter, name, g, said, t - .5, "shrug" if chapter == "Disasters" else "up")

    def _place(self, name, called, chapter, said, t):
        """A slide. The next one comes in from above, with a clunk."""
        g = np.zeros((PH, PW), bool)
        down = int(PH * (1 - ease((t - .25) / .2)))
        g[:PH - down] = place(name)[down:]
        f = font(24, "New York", "bold")
        if t > .6:
            with pen(g) as d:
                wide = f.getlength(called)
                d.rectangle((PW - wide - 26, PH - 40, PW - 6, PH - 6), 1, 0, 3); words(d, PW - 16, PH - 39, called, f, 0, 1)
        return self._page(chapter, "Slides from My Vacation", g, said, t - .7)

    def _key(self, chapter, said, t):
        """She walks one down the tree, to show how."""
        g = np.ones((PH, PW), bool)
        said, at = rockkey.walk(g, self.rock, t, FORK)
        return self._page(chapter, "What Rock Is It?  Press to try yours", g, said, at, "point" if t < len(rockkey.way(self.rock)) * FORK else "hammer")

    def _branch(self, node, k, t, age):
        """A question in the tree, or the rock at the end of it, for somebody with a rock."""
        g = np.ones((PH, PW), bool)
        if k is None:
            rockkey.answer(g, node, age)
            both = rockkey.ROCKS[node][1:]
            n = int(age / 8) % 2                            # there's time for both
            return self._page("Rocks", "It\u2019s " + node, g, both[n], age % 8, "wave" if age < 2 else "hammer")
        rockkey.ask(g, node, k, t, rockkey.way(node))
        return self._page("Rocks", "What Rock Is It?", g, rockkey.KEY[node][1], t)

    def _fact(self, chapter, said, t):
        """Carved, a row at a time."""
        g = np.ones((PH, PW), bool)
        f = font(36, "New York", "bold")
        rows = wrapped(geofacts.FACTS[self.fact], f, 476)
        with pen(g) as d:
            y = (PH - 44 * len(rows)) // 2
            for k, row in enumerate(rows):
                if t > .3 + .45 * k:
                    words(d, PW // 2, y + 44 * k, row, f, 0, .5)
        return self._page(chapter, "Did You Know?", g, "Press for another. I\u2019ve got a truck full." if t > 1.5 else "", t - 1.5, "hammer" if int(t * 2) % 2 and t < 2 else "shrug")

    def _era(self, n, chapter, said, t):
        name, a, b, when, *_ = ERAS[n]
        all_ = cliff()
        room = all_.shape[0] - PH
        start = 0 if n == 0 else 60 + LAYER * a - PH + 40
        end = min(60 + LAYER * (b + 1) - PH + 10, room) if n < 3 else room
        y = int(np.clip(start + (end - start) * ease((t - .8) / (EACH - 3)), 0, room))
        g = all_[y:y + PH].copy()
        with pen(g) as d:
            for k, p in enumerate(PERIODS):                 # each one's name, on the rock
                yy = 60 + LAYER * k - y + 50
                if (96 if t < 4.2 else -30) < yy < PH and a <= k <= b and n < 3:
                    wide = font(24, "New York", "bold").getlength(p[0])
                    d.rectangle((492 - wide - 12, yy, 494, yy + 32), 1, 0, 2)
                    words(d, 488, yy + 1, p[0], font(24, "New York", "bold"), 0, 1)
            sway = 5 * np.sin(t * 1.6)                      # somebody small, on a rope
            d.line((22, 0, 22 + sway, 118), 0, 4); d.line((22, 0, 22 + sway, 118), 1, 2)
        art.stamp(g, _tiny(), int(4 + sway), 112)
        if t < 4.2 or n == 3:
            with pen(g) as d:
                d.rectangle((206, 12, 494, 92), 1, 0, 3)
                large(d, 350, 14, name, 280, (36,), 0, .5, style="bold")
                large(d, 350, 58, when, 276, (24, 20, 18), 0, .5)
        return self._page(chapter, "Down Through the Ages", g, said, t - .3)

    def _travels(self, chapter, said, t):
        """600 million years in 15 seconds, with a stop at Pangaea."""
        u = t / (ALL - 3) * 1.08
        way = [(0, 600), (.42, 300), (.5, 250), (.98, 0), (9, 0)]
        when = float(np.interp(u, *zip(*way)))
        g = np.zeros((PH, PW), bool)
        x, y = _map(g, when, t)
        h = np.zeros_like(g)
        if t < 5 or when < 1:
            with pen(h) as d:
                words(d, min(max(x, 60), 350), y + 10 if y < 150 else y - 36, "New York", font(18, "New York", "bold"), 1, .5)
            halo(g, h)
        with pen(g) as d:
            d.rectangle((417, 0, PW, PH), 1); d.line((416, 0, 416, PH), 0, 3)
            if when < 2.5:
                words(d, 460, 74, "Now", font(36, "New York", "bold"), 0, .5)
            else:
                words(d, 460, 40, f"{round(when / 5) * 5 or 5}", font(36, "New York", "bold"), 0, .5)
                for k, w in enumerate(("million", "years", "ago")):
                    words(d, 460, 88 + 26 * k, w, font(18, "New York"), 0, .5)
        k = max(k for k, (a, _) in enumerate(TRAVELS) if when <= a)
        begun = float(np.interp(-TRAVELS[k][0], [-600, -300, -250, 0], [0, .42, .5, .98])) / 1.08 * (ALL - 3)
        return self._page(chapter, "Everything Moves", g, TRAVELS[k][1], t - begun)

    def _cut(self, about, chapter, said, t):
        name, how, *_ = about
        g = np.ones((PH, PW), bool)
        CUTAWAYS[how](g, t)
        return self._page(chapter, name, g, said, t - .5, "up" if how in ("volcano", "ice", "fold") else "shrug" if how in ("quake", "past") else "point")

    def _fossil(self, k, chapter, said, t, shy=None):
        name, called, period, *_ = FOSSILS[k]
        g = np.ones((PH, PW), bool)
        hits = [.7, 1.3, 1.9]
        away = max(t - (EACH - 3), 0) if shy else 0
        rows, wide = _title_rows(called)
        pic, cx, cy, mid = 300, 152, 104, 404
        if wide > 196:                                      # a long name, all in one word. The picture makes room, or if it's a flat one, goes under it
            if fossil(name)[0].shape[0] < 112:
                cy = 122
            else:
                pic = PW - 18 - wide
                cx, mid = pic // 2 + 2, PW - 6 - wide // 2
        if away:                                            # it's had enough
            ink, mask = fossil(name, pic)
            shaking, a, b = turned((ink, mask), 7 * np.sin(away * 16))
            art.stamp(g, shaking, int(cx - a - 150 * away ** 2 + 5 * np.sin(away * 30)), int(cy - b - 7 * abs(np.sin(away * 14))))
        else:
            self._stone(g, cx, cy, t, hits, name, pic, 196)
        with pen(g) as d:
            if t > hits[-1]:
                d.rectangle((min(cx + pic // 2 + 4, 306), 0, PW, PH), 1)
                y = 12
                if cy > 104:
                    d.rectangle((PW - 12 - wide, 0, PW, 52), 1)
                for row in rows:
                    words(d, min(mid, PW - 6 - wide // 2), y, row, font(36, "New York", "bold"), 0, .5)
                    y += 40
                d.line((mid - 74, y + 6, mid + 74, y + 6), 0, 2)
                y += 14
                large(d, mid, y, period, 188, (24, 18), 0, .5, style="bold")
                a, b = WHEN[period]
                for row in (f"{a:g} to {b:g}" if b else f"{a:g} to now", "million years ago"):
                    y += 28
                    large(d, mid, y, row, 192, (24, 20, 18), 0, .5)
        if away:
            return self._page(chapter, "Fossils", g, shy, away, "shrug")
        return self._page(chapter, "Fossils", g, said, t - hits[-1] - .3, "hammer" if t < hits[-1] + .3 else "point")

    # -- a click ---------------------------------------------------------------------------------

    def _more(self, about, t):
        """How it was pictured in 1893, or if nobody did, the Earth it lived on."""
        name, called, period, _, then = about
        if then:
            f = plate(name).copy()
            with pen(f) as d:
                d.rectangle((14, 268, 498, 334), 1, 0, 3); d.rectangle((18, 272, 494, 330), None, 0)
                words(d, 256, 272, f"{called}, as drawn in 1893", font(18, "New York"), 0, .5)
                large(d, 256, 296, then, 466, (24, 18), 0, .5, style="bold")
            return f
        a, b = WHEN[period]
        g = np.zeros((PH, PW), bool)
        x, y = _map(g, (a + b) / 2, t, 44)
        h = np.zeros_like(g)
        with pen(h) as d:
            words(d, min(max(x, 90), 400), y + 10 if y < 150 else y - 36, "New York", font(18, "New York", "bold"), 1, .5)
        halo(g, h)
        south = (y / PH - .5) * 180
        where = f"{round(abs(south))} degrees {'south' if south > 0 else 'north'} of the equator"
        return self._page("Fossils", f"The Earth in the {period}", g, f"This was its Earth. The star\u2019s New York, {where}.", t)

    def _quiz(self, n, about, t):
        """A question, time to think, and the answer."""
        asked, some, right, why = about
        think = 5.
        f, inside = self._desk(self.all[n][1], "Pop Quiz")
        f = f.copy()
        x0, y0 = BOX[0], BOX[1] + macui.TITLE_H
        done = t > think
        with pen(f) as d:
            large_ = wrapped(asked, font(24, "New York", "bold"), 470)
            y = y0 + 12
            for row in large_:
                words(d, x0 + 18, y, row, font(24, "New York", "bold"), 0)
                y += 30
            y += 12
            spots = []
            for k, a in enumerate(some):
                yy = y + k * 40
                spots.append((x0 + 46, yy + 16))
                d.ellipse((x0 + 40, yy + 10, x0 + 51, yy + 21), 1, 0)
                if done and k == right:
                    d.ellipse((x0 + 43, yy + 13, x0 + 48, yy + 18), 0)
                    wide = font(24, "New York", "bold").getlength(a)
                    d.rounded_rectangle((x0 + 60, yy - 1, x0 + 82 + wide, yy + 32), 6, 0)
                words(d, x0 + 70, yy, a, font(24, "New York", "bold"), int(done and k == right))
        if t > think - 1.4:
            at = macui.glide((W - 60, 300), spots[right], min((t - think + 1.4) / 1.2, 1))
            art.stamp(f, art.POINTER, *at)
        return gneiss.says(f, why if done else "Take your time. I\u2019ve got a few million years.", t - think if done else t, "up" if not done else "wave")


def _title_rows(called):
    """A fossil's name, in one or two lines, and how wide they are."""
    f = font(36, "New York", "bold")
    rows = [called] if f.getlength(called) <= 194 else wrapped(called, f, 194)
    return rows, int(max(f.getlength(row) for row in rows))


@functools.lru_cache(1)
def _tiny():
    """Dr. Gneiss, a long way off."""
    out = []
    ink, mask = gneiss.look("up")
    for a in (ink, mask):
        im = Image.fromarray(np.where(a, 255, 0).astype(np.uint8)).resize((62, 61), Image.BOX)
        out.append(np.asarray(im) > 110)
    p = np.pad(out[1], 1)
    fat = p[1:-1, 1:-1] | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
    return out[0], fat


@functools.lru_cache(1)
def HAMMER():
    """A geologist's, lying with its handle to the right: (ink, mask)."""
    ink, mask = np.zeros((80, 176), bool), np.zeros((80, 176), bool)
    parts = [([(44, 34), (170, 37), (172, 41), (170, 45), (44, 46)], .6), ([(112, 34), (172, 35), (175, 41), (172, 47), (112, 48)], .15),
             ([(26, 22), (26, 74), (46, 74), (48, 52), (48, 22), (44, 10), (34, 0), (38, 12)], .3)]
    for points, gray in parts:
        m = np.zeros(ink.shape, bool)
        im = Image.fromarray(m)
        ImageDraw.Draw(im).polygon(points, 1)
        m = np.asarray(im)
        p = np.pad(m, 1)
        thin = m & p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:]
        ink[m] = False
        ink[thin] = bayer(np.full(ink.shape, 1 - gray))[thin]
        mask |= m
    return ink, mask
