"""The Planetarium: a HyperCard stack in the dark, on the whole screen. The sky over New York tonight, the solar system as it stands today, a star quiz, and cards
about the planets and the stars.

Everything's computed (sky.py), so it needs no feed. By hand, the first card is the contents: the knob picks a chapter and a press opens
it. In a chapter the knob goes from card to card (tonight's sky is
one card, and the knob looks around it, five clicks from north to east), and a press goes Home, except in the quiz, where it gives the answer, then the next question.
Holding it calls the flying saucer."""
import datetime as dt
import functools
import json
import os
import time

import numpy as np
from PIL import Image

import art
import glyphs
import icons
import sky
import vector
from paint import black, fill, halo, large, paragraph, pen, shape, words
from scenes.visitors import Visitors
from screen import DATA, H, W, atkinson, font

FPS = 15
LOW = {"home": 230, "sky": 250, "orbit": 290, "quiz": 200, "answer": 200}      # how far down there's sky on each kind of card
STEP, REST = 18, 12                                         # degrees the knob turns the sky, so 20 clicks go all the way round, and seconds until it turns by itself again
COMPASS = 326                                              # how far down its letters are
ROUND, TURN = 2, 5.5                                       # the sky holds still for so many seconds, and then goes all the way round at so many degrees a second
SKY, ORBIT, QUIZ, PLANET, STAR = 68, 20, 14, 15, 11         # seconds each part of a visit lasts
LAP = SKY + ORBIT + QUIZ + PLANET + STAR
ASK, PAGE = 8, 7.5                                          # seconds to think, and until a planet's card says something else
STRIP = 304                                                 # where the strip along the bottom starts. The rest is all picture: it's dark in here, and there's no menu bar
WAYS = ("north", 0), ("east", 90), ("south", 180), ("west", 270)
CHAPTERS = "Tonight\u2019s Sky", "Solar System", "Star Quiz", "The Planets", "The Stars"

# How it turns, its year, how many miles wide, its largest moon, and two things to know about it
PLANETS = {
    "sun": ("27 days", "", "865,000 miles", "", "Its light takes eight minutes to get here. If it went out, you\u2019d have time for one more song.",
            "More than a million Earths would fit inside. It weighs 700 times as much as all the planets together."),
    "mercury": ("176 of ours", "88 days", "3,032 miles", "", "One day there, from sunrise to sunrise, is twice as long as its year. So every day is your birthday. Twice.",
                "It\u2019s 800 degrees at noon and 290 below at night. There\u2019s no air to keep the heat in."),
    "venus": ("117 of ours", "225 days", "7,521 miles", "", "The hottest planet: about 870 degrees, day and night, under clouds of acid. This picture is by radar, through the clouds.",
              "It turns backwards, so the sun comes up in the west. After the sun and moon, it\u2019s the brightest thing in our sky."),
    "earth": ("24 hours", "365\u00bc days", "7,918 miles", "The Moon", "The only planet known to have oceans you can swim in, and the only one with coffee.",
              "The crew of Apollo 17 took this picture in 1972, on the way to the moon."),
    "mars": ("24 h 40 min", "687 days", "4,212 miles", "Phobos", "Its canyon, across the middle, would reach from New York to Los Angeles.",
             "Olympus Mons, a volcano, is two and a half times as high as Mount Everest. The sunsets are blue."),
    "jupiter": ("9 h 56 min", "12 years", "88,846 miles", "Ganymede", "Its Great Red Spot is a storm wider than the Earth. People have watched it for well over a century.",
                "It weighs more than twice as much as all the other planets together. Its largest moon is bigger than Mercury."),
    "saturn": ("10 h 42 min", "29 years", "74,900 miles", "Titan", "Its rings are 175,000 miles across, but mostly only about 30 feet thick. They\u2019re made of ice.",
               "It\u2019s lighter than water. It would float, if you had a big enough bathtub. It would leave a ring."),
    "uranus": ("17 h 14 min", "84 years", "31,763 miles", "Titania", "It rolls around the sun on its side, so each pole gets 42 years of day and then 42 years of night.",
               "William Herschel found it from his garden in 1781, and wanted to name it after King George."),
    "neptune": ("16 h 6 min", "165 years", "30,775 miles", "Triton", "It was found with arithmetic: in 1846 it was just where the sums said something had to be.",
                "It has the fastest winds of any planet: over 1,200 miles an hour."),
    "pluto": ("6 of ours", "248 years", "1,477 miles", "Charon", "An eleven-year-old, Venetia Burney, thought of its name over breakfast in 1930.",
              "It\u2019s smaller than our moon, and for 20 years of each trip around it\u2019s closer to the sun than Neptune."),
}
# Where it is (right ascension, declination), how bright, which constellation, how many light years away, how many suns wide, and something about it
STARS = {
    "Sirius": (101.287, -16.716, -1.46, "CMa", 8.6, 1.7, "The brightest star in the night sky. It has a tiny companion, as heavy as the sun but only as big as the Earth."),
    "Arcturus": (213.915, 19.182, -.05, "Boo", 37, 25, "Follow the curve of the Big Dipper\u2019s handle to find it. Its light switched on the Chicago World\u2019s Fair in 1933."),
    "Vega": (279.235, 38.784, .03, "Lyr", 25, 2.5, "In 1850 it was the first star, after the sun, to have its picture taken. In 12,000 years it will be near the north pole of the sky."),
    "Capella": (79.172, 45.998, .08, "Aur", 43, 12, "It looks like one star, but it\u2019s four: a pair of yellow giants, and a pair of red dwarfs far away from them."),
    "Rigel": (78.634, -8.202, .13, "Ori", 860, 75, "Orion\u2019s left foot. It\u2019s one of the brightest stars for thousands of light years around."),
    "Procyon": (114.825, 5.225, .34, "CMi", 11.5, 2, "Its name is Greek for \u201cbefore the dog\u201d: it comes up a little ahead of Sirius, the Dog Star."),
    "Betelgeuse": (88.793, 7.407, .5, "Ori", 550, 700, "Orion\u2019s shoulder. One day it will blow up, and we\u2019ll see it in the daytime. It may take 100,000 years, so do sit down."),
    "Altair": (297.696, 8.868, .77, "Aql", 17, 1.8, "It turns around in about nine hours, so fast that it\u2019s flattened, like a pumpkin."),
    "Aldebaran": (68.980, 16.509, .85, "Tau", 65, 45, "The eye of the bull. Its name is Arabic for \u201cthe follower\u201d, since it follows the Pleiades across the sky."),
    "Spica": (201.298, -11.161, 1.0, "Vir", 250, 7.5, "Two stars, so close that they go around each other in four days, and pull each other into eggs."),
    "Antares": (247.352, -26.432, 1.0, "Sco", 550, 680, "The heart of the scorpion. Its name means \u201crival of Mars\u201d, because it\u2019s just as red."),
    "Pollux": (116.329, 28.026, 1.14, "Gem", 34, 9, "The brighter twin, though his brother Castor comes first in every list. It has a planet bigger than Jupiter."),
    "Fomalhaut": (344.413, -29.622, 1.16, "PsA", 25, 1.8, "The loneliest bright star: there\u2019s nothing else much to see around it. It has a huge ring of dust."),
    "Deneb": (310.358, 45.280, 1.25, "Cyg", 2600, 200, "The swan\u2019s tail, and the farthest of the bright stars. Nobody\u2019s quite sure how far."),
    "Regulus": (152.093, 11.967, 1.35, "Leo", 79, 4, "The heart of the lion. It turns around in 16 hours. Our sun takes nearly a month."),
    "Castor": (113.650, 31.888, 1.58, "Gem", 51, 2, "One star to the eye, two in a telescope, and really six: three pairs, all going around each other."),
    "Polaris": (37.955, 89.264, 1.98, "UMi", 430, 45, "The North Star. The whole sky turns around it. It\u2019s only about the 50th brightest, whatever people say."),
    "Mirfak": (51.081, 49.861, 1.79, "Per", 510, 60, "Look at it through binoculars: there\u2019s a crowd of young stars around it, all its brothers and sisters."),
    "Algol": (47.042, 40.956, 2.12, "Per", 90, 2.9, "The Demon Star. It winks: every 69 hours a dimmer star passes in front of it, and it fades for a few hours."),
    "Hamal": (31.793, 23.463, 2.0, "Ari", 66, 15, "The head of the ram. 2,000 years ago, spring started when the sun was near here."),
    "Alpheratz": (2.097, 29.091, 2.06, "And", 97, 2.7, "It\u2019s in two pictures at once: Andromeda\u2019s head, and a corner of the great square of Pegasus."),
    "Schedar": (10.127, 56.537, 2.24, "Cas", 230, 45, "The brightest corner of the big W. Cassiopeia was a queen who talked too much about her looks."),
    "Denebola": (177.265, 14.572, 2.14, "Leo", 36, 1.7, "The lion\u2019s tail, which is what its name means in Arabic."),
    "Dubhe": (165.932, 61.751, 1.79, "UMa", 123, 27, "The lip of the Big Dipper. A line from Merak through Dubhe points to the North Star."),
    "Mizar": (200.981, 54.925, 2.04, "UMa", 83, 2.4, "The bend in the Dipper\u2019s handle. Can you see faint Alcor next to it? It\u2019s an old test of good eyes."),
    "Alkaid": (206.885, 49.313, 1.86, "UMa", 104, 3.4, "The end of the Big Dipper\u2019s handle. Its name is Arabic for \u201cthe leader\u201d."),
}
FACTS = tuple(STARS)[:16] + ("Polaris", "Algol", "Mizar")   # these have a card. The rest are only in the quiz
SIZES = dict(sun=.24, mercury=.045, venus=.065, earth=.07, mars=.055, jupiter=.17, saturn=.14, uranus=.1, neptune=.1, pluto=.035)
MILES = 92.956                                              # million, from the sun to the Earth


@functools.lru_cache(None)
def figures():
    with open(os.path.join(DATA, "constellations.json"), encoding="utf-8") as f:
        return json.load(f)


@functools.lru_cache(None)
def photo(name):
    a = np.asarray(Image.open(os.path.join(DATA, "planets", name + ".png")), float) / 255
    return atkinson(np.clip(a * 1.12, 0, 1) ** .85 * (.72 if name == "uranus" else 1))


def smooth(k):
    k = min(max(k, 0), 1)
    return k * k * (3 - 2 * k)


def evening(now):
    """(when to look at the sky, is that now?). In the daytime, it's nine in the evening, or once it's dark, if that's later."""
    sun = lambda t: sky.where_is(*sky.planets(t)["sun"], t)[0]
    if sun(now) < -8:
        return now, True
    t = now.replace(minute=0, second=0, microsecond=0)
    for _ in range(144):
        t += dt.timedelta(minutes=10)
        if sun(t) < -13 and t.hour in (21, 22, 23, 0):
            break
    return t, False


def way(az):
    return ("north", "northeast", "east", "southeast", "south", "southwest", "west", "northwest")[round(az / 45) % 8]


def height(alt):
    return "low down" if alt < 25 else "halfway up" if alt < 58 else "high up"


# -- the parts of a card ------------------------------------------------------------


def card(f):
    """Room for the strip along the bottom that every card in the stack has."""
    f[STRIP:] = False


def strip(f, text, page=None, home=True):
    """What the strip says, and its buttons: Home, and arrows with which card this is."""
    with pen(f) as d:
        if home:
            d.rounded_rectangle((7, 309, 37, 337), 5, 0, 1)
            d.polygon([(22, 312), (12, 322), (32, 322)], 1); d.rectangle((15, 322, 29, 332), 1); d.rectangle((20, 326, 24, 332), 0)
        right = 504
        if page:
            words(d, 452, 316, page, font(12), 1, .5)
            for x, a in ((406, -1), (498, 1)):
                d.polygon([(x + 9 * a, 323), (x, 314), (x, 319), (x - 9 * a, 319), (x - 9 * a, 327), (x, 327), (x, 332)], 1)
            right = 388
        room = right - (48 if home else 14)
        size = next((s for s in (24, 18, 14) if font(s, "New York").getlength(text) <= room), 14)
        words(d, 48 if home else 14, 323 - font(size, "New York").line // 2, text, font(size, "New York"), 1)


def effect(before, after, k, kind):
    """HyperCard's visual effects: from one card to another, k from 0 to 1."""
    if k >= 1:
        return after
    if kind == "dissolve":
        new = np.random.default_rng(9).random((H // 4 + 1, W // 4 + 1)).repeat(4, 0).repeat(4, 1)[:H, :W] < k
    elif kind == "iris":
        y, x = np.ogrid[:H, :W]
        new = np.maximum(abs(x - W / 2) / W, abs(y - H / 2) / H) < k / 2
    elif kind == "venetian":
        new = np.broadcast_to((np.arange(H)[:, None] % 38) < k * 38, (H, W))
    else:                                                   # wipe
        new = np.broadcast_to(np.arange(W)[None] > W * (1 - k), (H, W))
    return np.where(new, after, before)


# -- the scene ---------------------------------------------------------------------


class Planetarium:
    name, title, fps, seconds, frames = "planetarium", "Planetarium", FPS, LAP, FPS * LAP * 12
    turns, short_for, too_for = True, 20, 12                # one chapter at a time
    box, enter, paged, flat = None, "iris", True, True
    loading = "Waiting for it to get dark\u2026", art.bigger(icons.PLANETARIUM)
    visitors = Visitors()                                   # they go by the time on the screen, over all visits
    first = -1                                              # each visit has the next planet, star and question

    def __init__(self, sample=False, when=None):
        self.when, self.asked_for, self.answered = when, (None, None), None
        self.stills, self.orbits = {}, None
        self.facing, self.hands = 0, 30                     # which way the sky's looking, and how long a card chosen by hand stays
        self.aim = None                                     # which way the knob has it looking, on past 360, or None if nobody's touched it
        rng = np.random.default_rng(4)
        v = rng.normal(size=(260, 3))
        self.far = v / np.linalg.norm(v, axis=1)[:, None]
        self.cards = ([("home", k) for k in range(5)] + [("sky", k) for k in range(4)] + [("orbit", n) for n in (None, *PLANETS)]
                      + [(kind, k) for k in range(8) for kind in ("quiz", "answer")] + [("planet", n) for n in PLANETS] + [("star", n) for n in FACTS])

    def begin(self):
        Planetarium.first += 1

    @property
    def too(self):
        """More planets and stars, in turn, when it's on for a long time."""
        some = [k for k, (kind, _) in enumerate(self.cards) if kind in ("planet", "star")]
        at = max(self.first, 0) * 4
        on = [self.cards.index(card) for _, _, card in self._parts(max(self.first, 0))]
        some = [n for n in some if n not in on]
        return [some[(at + k * 5) % len(some)] for k in range(4)]

    def look(self, n, t):
        kind, what = self.cards[n]
        return self.visitors.over((self._planet if kind == "planet" else self._star)(what, t), kind, 60, LOW.get(kind, 0))

    # -- when, and what's up ------------------------------------------------------

    def _now(self):
        return self.when or dt.datetime.now().astimezone()

    def _tonight(self):
        """What the sky is like, worked out again every five minutes: dict(t, live, bodies, quiz)"""
        now = self._now()
        key = int(now.timestamp()) // 300
        if self.asked_for[0] != key:
            t, live = evening(now)
            bodies = {k: v for k, v in sky.planets(t).items() if k not in ("sun", "uranus", "neptune", "pluto")}
            bodies["moon"] = sky.moon_place(t)
            self.asked_for = key, dict(t=t, live=live, bodies=bodies, quiz=self._questions(t))
            self.stills = {k: v for k, v in self.stills.items() if k[0] in ("planet", "star")}
        return self.asked_for[1]

    @staticmethod
    def _questions(t):
        """Eight questions, two for each way to look: (star, azimuth to look toward, its altitude, three names to pick from)"""
        up = []
        for name, (ra, dec, mag, *_) in STARS.items():
            alt, az = sky.where_is(ra, dec, t)
            if 12 < alt < 72:
                up.append((name, mag, float(alt), float(az)))
        out = []
        for turn in range(2):
            for _, a in WAYS:
                here = sorted((s for s in up if abs((s[3] - a + 180) % 360 - 180) <= 45), key=lambda s: s[1])
                new = [s for s in here if s[0] not in [q[0] for q in out]] or [s for s in up if s[0] not in [q[0] for q in out]] or up
                name, _, alt, az = new[0]
                rng = np.random.default_rng(len(name) * 31 + t.toordinal() + len(out))
                names = [name, *rng.choice([s for s in STARS if s != name], 2, replace=False)]
                out.append((name, az, alt, [str(names[k]) for k in rng.permutation(3)]))
        return out

    # -- the cards -----------------------------------------------------------------

    def _home(self, pick, t):
        f = black()
        x, y, z = self.far.T                                # a few stars, going slowly round
        a = np.arctan2(y, x) + t * .02
        sx, sy = (256 + 330 * np.hypot(x, y) * np.cos(a)).astype(int), (150 + 330 * np.hypot(x, y) * np.sin(a)).astype(int)
        ok = (sx >= 0) & (sx < W - 1) & (sy >= 0) & (sy < STRIP - 1)
        f[sy[ok], sx[ok]] = True
        with pen(f) as d:
            words(d, 256, 24, "Planetarium", font(48, "New York"), 1, .5)
        for k, pic in enumerate((icons.STARS, icons.VOYAGER, art.original("question"), icons.PLANETARIUM, icons.STAR)):
            x, mine = 52 + k * 102, k == pick
            with pen(f) as d:
                d.rounded_rectangle((x - 42, 104, x + 42, 188), 8, int(mine), 1, 2)
            ink, mask = art.bigger(pic)
            art.stamp(f, (ink == mine, mask), x - ink.shape[1] // 2, 146 - ink.shape[0] // 2)
            if mine:
                with pen(f) as d:
                    y = 199 + 4 * (int(t * 2) % 2)
                    d.polygon([(x, y), (x - 18, y + 27), (x + 18, y + 27)], 1)
        with pen(f) as d:
            words(d, 256, 252, CHAPTERS[pick], font(36, "New York"), 1, .5)
        strip(f, "Turn to choose, press to open", home=False)
        return f

    def _heavens(self, f, toward, up, cy, scale, foot, faintest=4.6, only=None, names=True, corner=None):
        """The sky on the card, from the top down to foot. only: one constellation to show, rather than all of them. corner: how much
        room to leave at the top left, on the card that's all sky: that has the ecliptic, too, and a compass under the horizon. A function
        that says where a place in the sky is on the card comes back."""
        now = self._tonight()
        t = now["t"]
        at = lambda ra, dec: sky.looking(ra, dec, t, toward, up, W / 2, cy, scale)
        g = black()
        ra, dec, mag = sky.STARS[sky.STARS[:, 2] <= faintest].T
        x, y, ok = at(ra, dec)
        sky.draw(g, x[ok], y[ok], mag[ok] - 1.1)     # larger than life: they're seen from across a room
        if corner:                                          # the way the sun goes, and the moon and the planets near it
            along, tilt = np.radians(np.arange(0, 360, 2)[:, None] + (0, .3, .6, .9)).ravel(), np.radians(23.439)          # in dashes: the constellations have dots
            x, y, ok = at(np.degrees(np.arctan2(np.sin(along) * np.cos(tilt), np.cos(along))), np.degrees(np.arcsin(np.sin(along) * np.sin(tilt))))
            x, y = np.rint(x[ok]).astype(int), np.rint(y[ok]).astype(int)
            ok = (x >= 0) & (x < W) & (y >= 0) & (y < H)
            g[y[ok], x[ok]] = True
        labels = []
        with pen(g) as d:
            for key, c in figures().items():
                if only is not None and key != only or only is None and c["rank"] > 2:
                    continue
                for run in c["lines"]:
                    x, y, ok = at(*np.array(run).T)
                    for k in range(len(run) - 1):
                        if ok[k] and ok[k + 1]:
                            long = np.hypot(x[k + 1] - x[k], y[k + 1] - y[k])
                            n = np.arange(5, long - 4, 4) / max(long, 1)
                            d.point(list(zip(np.rint(x[k] + (x[k + 1] - x[k]) * n).tolist(), np.rint(y[k] + (y[k + 1] - y[k]) * n).tolist())), 1)
                x, y, ok = at(*np.array(c["at"])[:, None])
                if ok[0] and names:
                    labels.append((c["rank"], c["name"], x[0], y[0], 24))
        f[:foot] = g[:foot]
        taken = [(0, 0, *corner)] if corner else []
        low = 268 if corner else foot - 24                  # names stay above this

        def write(name, x, y, size, always=False):
            face = font(size, "New York")
            w, h = face.getlength(name) + 8, face.line
            box = x - w / 2, y - h / 2, x + w / 2, y + h / 2
            if not always and (box[0] < 4 or box[2] > W - 4 or box[1] < 3 or box[3] > low):
                return
            if any(box[0] < b[2] and b[0] < box[2] and box[1] < b[3] and b[1] < box[3] for b in taken):
                return
            taken.append(box)
            h = black()
            with pen(h) as d:
                words(d, x, box[1], name, face, 1, .5)
            halo(f, h, 2)
        seen = []
        for name, (ra, dec) in now["bodies"].items():       # the planets, and the moon as it is
            x, y, ok = at(np.array([ra]), np.array([dec]))
            x, y, r = float(x[0]), float(y[0]), 11 if name == "moon" else 4
            if ok[0] and -20 < x < W + 20 and 4 < y < foot - 4:
                seen.append((name, x, y, r))
                fill(f, shape([(x - r - 3, y - r - 3), (x + r + 3, y + r + 3)], "ellipse"), 0)
                f[shape([(x - r, y - r), (x + r, y + r)], "ellipse")] = True
                if name == "moon":
                    self._shade_moon(f, x, y, r, now)
        if names:
            taken += [(x - r - 4, y - r - 4, x + r + 4, y + r + 4) for _, x, y, r in seen]
            for name, x, y, r in seen:
                write(name.capitalize(), x, y + r + 20 if y + r + 34 < low else y - r - 20, 24)
        for _, name, x, y, size in sorted(labels, key=lambda q: (q[0], q[1])):
            write(name, x, y, size)
        az = np.arange(-75, 79, 3) - toward % 3             # the roofs of the neighborhood
        rng = np.random.default_rng(12)
        roofs = rng.integers(2, 6, 120) * rng.choice((1, 1, 1, 2), 120) if not corner else rng.choice((7, 9, 12, 14, 17, 22), 120)          # taller where there's room
        a = np.radians(az)
        u, c0 = np.radians(up), np.cos(a)
        c = c0 * np.cos(u)
        k = 2 / (1 + np.maximum(c, -.5)) * np.degrees(1) * scale
        hx, hy = W / 2 + k * np.sin(a), cy + k * c0 * np.sin(u)
        line = []
        for k in range(len(az) - 1):
            r = roofs[round((toward + az[k]) / 3) % 120]
            line += [(hx[k], hy[k] - r), (hx[k + 1], hy[k + 1] - r)]
        ground = shape([(line[0][0], H), *line, (line[-1][0], H)])
        ground[foot:] = False
        fill(f, ground, 0)
        with pen(f) as d:
            d.line([p for p in line if p[1] < foot], 1)
            if corner:
                self._windows(f, d, toward, az, hx, hy, roofs)
                for a in range(0, 360, 15):
                    off = (a - toward + 180) % 360 - 180
                    if abs(off) > 62:
                        continue
                    z = np.radians(off)
                    x = W / 2 + 2 / (1 + np.cos(z) * np.cos(u)) * np.degrees(1) * scale * np.sin(z)
                    if a % 90:
                        d.line((x, COMPASS - 3, x, COMPASS + 3), 1, 2)
                    else:
                        words(d, x, COMPASS - font(36, "New York", "bold").line // 2, "NESW"[a // 90], font(36, "New York", "bold"), 1, .5)
        return at

    @staticmethod
    def _windows(f, d, toward, az, hx, hy, roofs):
        """Who's still up: lit windows in the neighborhood, brick on some of the buildings, and a water tank here and there. They stay with
        their buildings as the sky turns."""
        for k in range(len(az) - 1):
            n = round((toward + az[k]) / 3) % 120
            rng = np.random.default_rng(700 + n)
            x, y, wide, foot = round(hx[k]), round(hy[k] - roofs[n]), round(hx[k + 1] - hx[k]), round(hy[k]) + 5
            if x + wide < 0 or x > W or y > H:
                continue
            if n % 5 == 2:                                  # a tank, on its legs
                a = x + wide // 2
                d.polygon([(a - 4, y - 9), (a, y - 13), (a + 4, y - 9)], 1)
                d.rectangle((a - 4, y - 9, a + 4, y - 4), 0, 1); d.line((a - 3, y - 4, a - 3, y), 1); d.line((a + 3, y - 4, a + 3, y), 1)
            if n % 4 == 1:
                part = f[max(y + 2, 0):foot, max(x + 2, 0):max(x + wide - 1, 0)]
                gy, gx = np.mgrid[:part.shape[0], :part.shape[1]]
                part[(gy % 3 == 0) & ((gx + gy // 3 * 2 + (2 - x if x < -2 else 0)) % 4 != 0) & (gx % 2 == 0)] = True
                continue
            for row, b in enumerate(range(y + 3, foot - 1, 4)):
                lit = rng.random(12) < .5
                for col, a in enumerate(range(x + 3, x + wide - 2, 4)):
                    if lit[col % 12]:
                        d.rectangle((a, b, a + 1, b + 1), 1)

    @staticmethod
    def _shade_moon(f, x, y, r, now):
        """The dark part of the moon, on the side away from the sun as it's seen from here."""
        T = now["t"]
        (ra1, dec1), (ra2, dec2) = now["bodies"]["moon"], sky.planets(T)["sun"]
        a1, d1, a2, d2 = map(np.radians, (ra1, dec1, ra2, dec2))
        e = np.arccos(np.clip(np.sin(d1) * np.sin(d2) + np.cos(d1) * np.cos(d2) * np.cos(a1 - a2), -1, 1))
        side = 1 if np.sin(a2 - a1) < 0 else -1             # lit on the right in the evening, as it's growing
        v, u = np.ogrid[:H, :W]
        gx, gy = (u - x) / r * side, (v - y) / r
        inside = gx * gx + gy * gy <= 1
        dark = gx < np.cos(e) * np.sqrt(np.clip(1 - gy * gy, 0, 1))
        f[inside & dark & ((np.add(u, v) % 3 > 0) | (gx * gx + gy * gy < .75))] = False

    def _clock(self):
        """(when the sky's like this, whether that's now or later on)"""
        now = self._tonight()
        t = (self._now() if now["live"] else now["t"]).astimezone(self._now().astimezone().tzinfo)
        return t.strftime("%-I:%M %p" if t.minute else "%-I %p"), "" if now["live"] else "tonight"

    def _sky(self, begin, t):
        """The whole screen, turning all the way round to the right. This card hasn't got a strip: there's a compass instead."""
        return self._look((begin + TURN * min(max(t - ROUND, 0), 360 / TURN)) % 360)

    def _around(self):
        """Looking around by hand. It glides to where the knob says, and once that's been left alone for a while it goes on turning by itself."""
        now = time.monotonic()
        gone, self.last = min(now - self.last, .25), now
        if now - self.touched > REST:
            self.aim += TURN * gone
        self.gaze += (self.aim - self.gaze) * (1 - np.exp(-7 * gone))
        return self._look(self.gaze % 360)

    def _look(self, toward):
        self.facing = toward
        f, (at, later) = black(), self._clock()
        big, small = font(36, "New York"), font(24, "New York")
        self._heavens(f, toward, 34, 158, 4.4, H, corner=(max(big.getlength(at), small.getlength(later)) + 16, 72 if later else 46))
        g = black()
        with pen(g) as d:
            words(d, 10, 2, at, big)
            words(d, 10, 42, later, small)
        halo(f, g, 3)
        return f

    # -- the solar system ------------------------------------------------------------

    @staticmethod
    def _shrunk(p):
        """Closer together, or the outer planets would be off by themselves."""
        p = np.asarray(p, float)
        r = np.linalg.norm(p, axis=-1, keepdims=True)
        return p / np.maximum(r, 1e-9) ** .5

    def _places(self):
        T = sky.centuries(self._now())
        key = int(self._now().timestamp()) // 3600
        if not self.orbits or self.orbits[0] != key:
            real = {n: np.array(sky.around_the_sun(n, T)) for n in sky.ELEMENTS}
            loops = {n: self._shrunk([sky.around_the_sun(n, T + k / 96 * sky.ELEMENTS[n][0] ** 1.5 / 100) for k in range(97)]) for n in sky.ELEMENTS}
            self.orbits = key, {"sun": np.zeros(3), **{n: self._shrunk(p) for n, p in real.items()}}, loops, {"sun": np.zeros(3), **real}
        return self.orbits[1:]

    def _orbit(self, near, t, tour=False, page=None):
        """Flying around the solar system, near a planet or far from all of them. tour: from one to another."""
        spots, loops, real = self._places()
        away = lambda n: (11 if n is None else SIZES[n] * 6.5 if n != "sun" else 2.6)
        middle = lambda n: spots[n or "sun"]
        if tour:
            stops = [(0, None), (4.5, None), (7.5, "saturn"), (10, "saturn"), (12.5, "jupiter"), (14.5, "jupiter"), (17, "earth"), (30, "earth")]
            k = next(k for k in range(len(stops) - 1) if t < stops[k + 1][0])
            (t0, a), (t1, b) = stops[k], stops[k + 1]
            q = smooth((t - t0) / (t1 - t0))
            target, dist = middle(a) + (middle(b) - middle(a)) * q, np.exp(np.log(away(a)) + (np.log(away(b)) - np.log(away(a))) * q)
            if a != b:                                      # back off on the way
                dist += 2.2 * np.sin(np.pi * q)
            near = b if q > .5 else a
        else:
            q = smooth(t / 1.6)
            target, dist = middle(near) * q, np.exp(np.log(11) + (np.log(away(near)) - np.log(11)) * q)
        turn, lift = np.radians(200 + t * 11), np.radians(24 + 14 * np.sin(t * .33))
        back = np.array([np.cos(lift) * np.cos(turn), np.cos(lift) * np.sin(turn), np.sin(lift)])
        eye, ahead = target + back * dist, -back
        right = np.cross(ahead, (0, 0, 1)); right /= np.linalg.norm(right)
        up = np.cross(right, ahead)
        view = np.stack([right, up, ahead])
        mid = STRIP / 2
        LENS = 330

        def at(p):
            c = (np.asarray(p, float) - eye) @ view.T
            z = np.maximum(c[..., 2], .02)
            return W / 2 + LENS * c[..., 0] / z, mid - LENS * c[..., 1] / z, c[..., 2]
        f = black()
        c = self.far @ view.T
        ok = c[:, 2] > .2
        sx, sy = np.rint(W / 2 + LENS * c[ok, 0] / c[ok, 2]).astype(int), np.rint(mid - LENS * c[ok, 1] / c[ok, 2]).astype(int)
        ok = (sx >= 0) & (sx < W) & (sy >= 0) & (sy < H)
        f[sy[ok], sx[ok]] = True
        with pen(f) as d:
            def path(p, wide=1, gone=None):
                """A line in space, without what's behind us."""
                x, y, z = at(p)
                for k in range(len(x) - 1):
                    if z[k] > .03 and z[k + 1] > .03 and (gone is None or not (gone[k] or gone[k + 1])):
                        if max(abs(x[k]), abs(x[k + 1]), abs(y[k]), abs(y[k + 1])) < 4000:
                            d.line((x[k], y[k], x[k + 1], y[k + 1]), 1, wide)
            for n, loop in loops.items():
                path(loop)
            names = []
            for n in sorted(spots, key=lambda n: -at(spots[n])[2]):
                x, y, z = at(spots[n])
                if z < .05:
                    continue
                r = LENS * SIZES[n] / z
                if not (-r - 60 < x < W + r + 60 and -r < y < H + r):
                    continue
                ring = None
                if n == "saturn" and r > 2:
                    lean = np.radians(26.7)
                    a = np.linspace(0, 2 * np.pi, 49)
                    ring = [spots[n] + SIZES[n] * k * np.column_stack([np.cos(a), np.sin(a) * np.cos(lean), np.sin(a) * np.sin(lean)]) for k in (1.35, 1.6, 1.9, 2.2)]
                    for q in ring:
                        path(q)
                d.ellipse((x - r, y - r, x + r, y + r), 0 if r > 5 else 1, 1)
                if r > 5:
                    spin, e = t * (.5 if n != "venus" else -.3), eye - spots[n]
                    e = e / np.linalg.norm(e)
                    a = np.linspace(0, 2 * np.pi, 25 if r < 60 else 37)
                    fine = 30 if r > 26 else 45
                    for lat in range(-90 + fine, 90, fine):
                        b = np.radians(lat)
                        p = np.column_stack([np.cos(b) * np.cos(a), np.cos(b) * np.sin(a), np.full(len(a), np.sin(b))])
                        path(spots[n] + SIZES[n] * p, 1, p @ e < SIZES[n] / np.linalg.norm(eye - spots[n]))
                    for lon in range(0, 180, fine):
                        b = np.radians(lon) + spin
                        p = np.column_stack([np.cos(a) * np.cos(b), np.cos(a) * np.sin(b), np.sin(a)])
                        path(spots[n] + SIZES[n] * p, 1, p @ e < SIZES[n] / np.linalg.norm(eye - spots[n]))
                if n == "sun":
                    for k in range(12):
                        b = k * np.pi / 6 + t * .4
                        d.line((x + np.cos(b) * (r + 3), y + np.sin(b) * (r + 3), x + np.cos(b) * r * 1.5, y + np.sin(b) * r * 1.5), 1)
                if ring:
                    for q in ring:
                        path(q, 1, (q - spots[n]) @ ahead > 0)
                names.append((n, x, y, r))
        taken = []
        for n, x, y, r in sorted(names, key=lambda q: -np.linalg.norm(spots[q[0]])) if dist > 6 else names[::-1]:         # nearest first, or from the outside in
            tall = 18
            w = vector.width(n, tall)
            box = x - w / 2 - 8, y + r + 3, x + w / 2 + 8, y + r + 12 + tall
            if n == near or box[0] < 4 or box[2] > W - 4 or box[1] < 4 or box[3] > STRIP - 4 or any(box[0] < b[2] and b[0] < box[2] and box[1] < b[3] and b[1] < box[3] for b in taken):
                continue
            if dist > 6 and n not in ("sun", "jupiter", "saturn", "uranus", "neptune", "pluto"):
                continue                                    # from far away, the inner ones are all in a heap
            taken.append(box)
            g = black()
            with pen(g) as d:
                vector.write(d, x, y + r + 8, n, tall, 1, 2, .5)
            halo(f, g, 2)
        card(f)
        if near is None:
            text = "The solar system, today" if page is None else "Where they are today"
        elif near == "sun":
            text = f"The Sun: {np.linalg.norm(real['earth']) * MILES:.1f} million miles"
        elif near == "earth":
            text = "Earth: you are here"
        else:
            text = f"{near.capitalize()}: {np.linalg.norm(real[near] - real['earth']) * MILES:,.0f} million miles"
        strip(f, text, page, page is not None)
        return f

    # -- the quiz --------------------------------------------------------------------

    def _ask(self, k, t, told, page=None):
        name, az, alt, choices = self._tonight()["quiz"][k % 8]
        ra, dec, _, group, away, *_ = STARS[name]
        foot = 214
        key = "quiz", k % 8, told
        if key not in self.stills:
            f = black()
            at = self._heavens(f, az, max(min(alt - 4, 60), 14), 112, 5.2, foot, 3.4, group if told else "", False)
            x, y, _ = at(np.array([ra]), np.array([dec]))
            self.stills[key] = f, (float(x[0]), float(y[0]))
        f, (x, y) = self.stills[key]
        f = f.copy()
        card(f)
        f[foot:foot + 2] = True
        with pen(f) as d:
            r = 15 + 3 * abs(np.sin(t * 3))
            if told or t % 1 < .7:
                for a, b in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                    d.line((x + a * r, y + b * r, x + a * (r + 13), y + b * (r + 13)), 1, 3)
            if told:
                words(d, 256, foot + 4, name, font(48 if font(48, "New York").getlength(name) < 480 else 36, "New York"), 1, .5)
                large(d, 256, foot + 59, f"{figures()[group]['name']}, {self._away(away)}", 496, (24, 18), 1, .5)
            else:
                words(d, 16, foot + 8, "What star is this?", font(24, "New York"), 1)
                face, x = next((q for q in (font(24, "New York"), font(18, "New York")) if sum(q.getlength(c) + 28 for c in choices) < W - 40), font(18, "New York")), 18
                room = (W - 36 - sum(face.getlength(c) + 24 for c in choices)) / 2
                for c in choices:
                    d.ellipse((x, foot + 53, x + 15, foot + 68), 0, 1, 2)
                    x = words(d, x + 23, foot + 61 - face.line // 2, c, face, 1) + min(room, 40)
                left = max(1 - t / ASK, 0)                  # time to think
                d.rectangle((330, foot + 18, 494, foot + 30), 0, 1); d.rectangle((330, foot + 18, 330 + 164 * left, foot + 30), 1)
        strip(f, f"Look {way(az)}, {height(alt)}", page, page is not None)
        return f

    @staticmethod
    def _away(ly):
        return f"{ly:,} light years away"

    # -- the encyclopedia ------------------------------------------------------------

    def _page(self, name, title):
        """A plate on the left, and the title. (the card, how far down the title goes)"""
        f = black()
        with pen(f) as d:
            d.rectangle((8, 28, 257, 277), None, 1); d.rectangle((11, 31, 254, 274), None, 1)
            tall = large(d, 276, 20, title, 226, (48, 36, 24), 1)
        return f, 20 + tall

    def _planet(self, name, t, page=None):
        story = int(t // PAGE) % 3
        key = "planet", name, story
        if key not in self.stills:
            day, year, wide, moon, *stories = PLANETS[name]
            f, y = self._page(name, "The Sun" if name == "sun" else name.capitalize())
            f[35:35 + 236, 15:15 + 236] = photo(name)
            with pen(f) as d:
                d.line((276, y + 2, 500, y + 2), 1, 2)
                if story == 0:
                    rows = [(a, b) for a, b in (("Day", day), ("Year", year), ("Width", wide), ("Biggest moon", moon)) if b]
                    y += 5
                    for label, value in rows:
                        words(d, 276, y, label, font(18, "New York"), 1)
                        y += 19 + large(d, 276, y + 19, value, 226, (24, 18), 1)
                    if len(rows) < 4:
                        glyphs.draw(d, name, 460, 250, 22, 1, 3)
                else:
                    paragraph(d, 276, y + 10, stories[story - 1], 226, STRIP - y - 16, (24, 18), 1)
            self.stills[key] = f
        f = self.stills[key].copy()
        strip(f, self._find(name), page, page is not None)
        return f

    def _find(self, name):
        """Where to look for a planet tonight."""
        if name == "earth":
            return "Tonight: look down"
        now = self._tonight()
        if name == "sun":
            at = lambda t: float(sky.where_is(*sky.planets(t)["sun"], t)[0])
            return "Don\u2019t look straight at it" if at(self._now()) > 0 else "Back in the morning"
        t, seen = now["t"], []
        for k in range(0, 13):                              # through the night, an hour at a time
            u = t + dt.timedelta(hours=k)
            p = sky.planets(u)
            if sky.where_is(*p["sun"], u)[0] > -6:
                break
            alt, az = sky.where_is(*p[name], u)
            if alt > 12:
                seen.append((k, alt, az, u))
        if not seen:
            return "Too near the sun to see"
        glass = {"uranus": "binoculars, ", "neptune": "telescope, ", "pluto": "big telescope, "}.get(name, "")
        k, alt, az, u = seen[0]
        if k == 0:
            return ("Up now: " if now["live"] else "Tonight: ") + glass + way(az)
        return f"After {u.astimezone(self._now().astimezone().tzinfo).strftime('%-I %p')}: {glass}{way(az)}"

    def _star(self, name, t, page=None):
        ra, dec, mag, group, away, size, about = STARS[name]
        story = int(t // PAGE) % 2 if page else int(t // (STAR / 2)) % 2
        key = "star", name, story
        if key not in self.stills:
            f, y = self._page(name, name)
            r = min(100, 110 / (1 + 1 / size))
            cx, cy = 15 + 8 + r, 35 + 8 + r
            v, u = np.mgrid[0:236, 0:236]
            gray = np.zeros((236, 236))
            sun = max(r / size, 1)
            for x, y0, q in ((cx - 15, cy - 35, r), (228 - sun, 206 - sun, sun)):
                k = np.hypot(u - x, v - y0) / q
                gray = np.where(k < 1, .28 + .72 * np.sqrt(np.clip(1 - k * k, 0, 1)), gray)
            f[35:271, 15:251] = atkinson(gray)
            with pen(f) as d:
                words(d, 15 + 226, 35 + 208, "Our sun", font(18, "New York"), 1, 1)
                d.line((276, y + 2, 500, y + 2), 1, 2)
                if story == 0:
                    y += 10
                    wide = f"{size:,} suns wide"
                    left = self._now().year - round(away)
                    for label, value in (("In", figures()[group]["name"]), ("Its light left", f"in {left}" if away < 130 else f"{away:,} years ago"), ("Size", wide)):
                        words(d, 276, y, label, font(18, "New York"), 1)
                        y += 20 + large(d, 276, y + 20, value, 226, (24, 18), 1) + 8
                else:
                    paragraph(d, 276, y + 10, about, 226, STRIP - y - 16, (24, 18), 1)
            self.stills[key] = f
        f = self.stills[key].copy()
        strip(f, self._away(away).capitalize(), page, page is not None)
        return f

    # -- by itself -------------------------------------------------------------------

    def _parts(self, lap):
        """What a visit goes through: (how long, the card, its place in the stack)"""
        questions, planets = [0, 5, 2, 7, 4, 1, 6, 3], tuple(PLANETS)
        q, p, s = questions[lap % 8], planets[(lap * 3 + 6) % len(planets)], FACTS[lap % len(FACTS)]
        begin = WAYS[(lap + 1) % 4][1]
        return ((SKY, lambda t: self._sky(begin, t), ("sky", (lap + 1) % 4)), (ORBIT, lambda t: self._orbit(None, t, True), ("orbit", None)),
                (QUIZ, lambda t: self._ask(q, t, t >= ASK), ("quiz", q)), (PLANET, lambda t: self._planet(p, t), ("planet", p)), (STAR, lambda t: self._star(s, t), ("star", s)))

    def _where(self, i):
        lap, t = divmod(i / FPS, LAP)
        parts, before = self._parts(max(self.first, 0) + int(lap)), None
        for part in parts:
            if t < part[0]:
                return part, t, before
            t, before = t - part[0], part

    def frame(self, i):
        (long, draw, (kind, _)), t, before = self._where(i)
        self.aim = None
        f = draw(t)
        if before and t < .7:
            f = effect(before[1](before[0] - .05), f, t / .7, ("dissolve", "iris", "venetian", "wipe")[long % 4])
        return self.visitors.over(f, kind, long - t, LOW.get(kind, 0))

    # -- by hand ---------------------------------------------------------------------

    def stops(self):
        return len(self.cards)

    def first_stop(self, i):
        return self.cards.index(self._where(i)[0][2])

    def _chapter(self, n):
        """The cards in the same chapter as this one."""
        kind = {"answer": "quiz"}.get(self.cards[n][0], self.cards[n][0])
        return [k for k, c in enumerate(self.cards) if c[0] == kind]

    def turn(self, n, way):
        """The next card in this chapter, or the one before. An answer is on its question's card."""
        inside = self._chapter(n)
        if self.cards[n][0] == "sky":                       # on from the way it's looking now
            self.touched = time.monotonic()
            if self.aim is None:
                self.aim = self.gaze = self.facing
                self.last = self.touched
            self.aim = STEP * (np.floor(self.aim / STEP + 1e-6) + 1 if way > 0 else np.ceil(self.aim / STEP - 1e-6) - 1)
            return inside[round(self.aim / 90) % 4]
        return inside[(inside.index(n - (self.cards[n][0] == "answer")) + way) % len(inside)]

    def held(self):
        """Holding the knob calls the flying saucer."""
        self.visitors.call()

    def _back(self, n):
        """This chapter's place on the contents card. From there, None."""
        kind = {"answer": "quiz"}.get(self.cards[n][0], self.cards[n][0])
        return None if kind == "home" else ("sky", "orbit", "quiz", "planet", "star").index(kind)

    def jump(self, n):
        self.aim = None
        kind, what = self.cards[n]
        if kind == "home":
            return self.cards.index((("sky", 0), ("orbit", None), ("quiz", 0), ("planet", "sun"), ("star", FACTS[0]))[what])
        if kind == "quiz" and self.answered != n:
            return n + 1
        if kind in ("quiz", "answer"):
            return self._back(n) if what == 7 else self.turn(n, 1)      # after the last answer, and that's the quiz
        return self._back(n)

    def pick(self, n, opened, t, age):
        kind = self.cards[n][0]
        return self.visitors.over(self._pick(n, t, age), kind, 60, LOW.get(kind, 0))

    def _pick(self, n, t, age):
        kind, what = self.cards[n]
        inside = self._chapter(n)
        page = f"{inside.index(n - (kind == 'answer')) + 1} of {len(inside)}"
        self.answered = n if kind == "quiz" and age >= ASK else None
        self.hands = SKY if kind == "sky" else 30
        if kind == "home":
            return self._home(what, t)
        if kind == "sky":
            return self._sky(WAYS[what][1], age) if self.aim is None else self._around()
        if kind == "orbit":
            return self._orbit(what, age, page=page)
        if kind in ("quiz", "answer"):
            return self._ask(what, age, kind == "answer" or age >= ASK, page)
        return (self._planet if kind == "planet" else self._star)(what, age, page)
