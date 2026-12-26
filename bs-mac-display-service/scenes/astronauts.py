"""Who's in space right now: how many there are, the station they're on, and then everybody in it, with their flag on their sleeve.

A click on somebody has their portrait and their story. The names are in Geneva, the nearest the Macintosh has to what NASA used in the 1970s."""
import time

import numpy as np

import art
import feeds
import flags
import logos
from craft import Pencil
from paint import black, large, paragraph, pattern, pen, shape, words, wrapped
from scenes import reader
from scenes.slides import Slides
from screen import H, W, bayer, font

FPS, EACH = 12, 7
STATIONS = {"ISS": ("The Space Station", "It\u2019s as wide as a football field, and they\u2019ve kept somebody in it since November 2, 2000. It goes around the Earth 16 times a day, about 260 miles up. The first piece went up in 1998. It weighs 925,000 pounds, "
                    "and it has six bedrooms, two bathrooms, and a window with seven panes."),
            "Tiangong": ("Tiangong", "Its name means the Palace in the Sky. China put up the first piece in April 2021, and all three were there by the end of 2022. It has room for three people, and for six while one crew hands over to the next. It goes around the "
                         "Earth every 92 minutes, about 240 miles up."),
            "Tesla": ("Starman", "He\u2019s a dummy in a real spacesuit, at the wheel of a red sports car. They sent him up on February 6, 2018, because the biggest rocket there was needed something heavy to carry on its first trip. He\u2019s going around the sun, out past Mars and back, "
                      "about once every 557 days. The radio was playing David Bowie.")}
NUMBERS = "no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"


def nth(n):
    return {1: "First", 2: "Second", 3: "Third", 4: "Fourth", 5: "Fifth", 6: "Sixth", 7: "Seventh"}.get(n, f"{n}th")


def iss(d, x, y, s, t):
    """The space station from in front: eight wings on a long truss, and the rooms across the middle."""
    p = Pencil(d, x, y, s, .06 * np.sin(t * .3))
    for side in (-1, 1):
        for a in (62, 88):
            for up in (-1, 1):
                p.panel(side * a - 10, 6 if up > 0 else -66, 20, 60, 2, 9)
        p.poly((side * 24, 4), (side * 44, 4), (side * 44, 34), (side * 24, 34))        # radiators
        p.line((side * 24, 14), (side * 44, 14)); p.line((side * 24, 24), (side * 44, 24))
    p.poly((-106, -5), (106, -5), (106, 5), (-106, 5))      # the truss
    for a in range(-106, 106, 10):
        p.line((a, -5), (a + 10, 5)); p.line((a, 5), (a + 10, -5))
    for y0, y1, w in ((-52, -34, 7), (-34, -12, 9), (-12, 14, 10), (14, 34, 9), (34, 56, 7)):
        p.poly((-w, y0), (w, y0), (w, y1), (-w, y1), fill=1)
        p.poly((-w + 3, y0 + 3), (-w + 5, y0 + 3), (-w + 5, y1 - 3), (-w + 3, y1 - 3))
    for side in (-1, 1):                                    # Columbus and Kibo
        p.poly((side * 10, -10), (side * 30, -10), (side * 30, 2), (side * 10, 2), fill=1)
    p.poly((-6, 56), (6, 56), (4, 68), (-4, 68), fill=1); p.panel(-26, 58, 18, 7, 3, 1); p.panel(8, 58, 18, 7, 3, 1)         # a Soyuz


def tiangong(d, x, y, s, t):
    """A T: the core, with a laboratory on each side at one end, and the ship they came on."""
    p = Pencil(d, x, y, s, .06 * np.sin(t * .3))
    for side in (-1, 1):
        p.panel(side * 78 - 11, -76, 22, 56, 2, 8); p.panel(side * 78 - 11, 6, 22, 56, 2, 8)
        p.line((side * 78, -20), (side * 78, 6))
        p.poly((side * 12, -17), (side * 70, -15), (side * 70, 3), (side * 12, 5), fill=1)
        p.poly((side * 70, -11), (side * 84, -11), (side * 84, -1), (side * 70, -1), fill=1)
        p.line((side * 40, -16), (side * 40, 4)); p.line((side * 56, -15), (side * 56, 3))
    p.ball(0, -6, 14, 1)
    for y0, y1, w in ((8, 34, 9), (34, 60, 13)):
        p.poly((-w, y0), (w, y0), (w, y1), (-w, y1), fill=1)
    p.panel(-44, 16, 34, 12, 4, 1); p.panel(10, 16, 34, 12, 4, 1)
    p.line((-13, 40), (13, 40)); p.line((-13, 54), (13, 54))
    for a in (-24, -38):                                    # Shenzhou, docked in front
        p.poly((-8, a), (8, a), (8, a - 14), (-8, a - 14), fill=1)
    p.panel(-34, -46, 24, 8, 3, 1); p.panel(10, -46, 24, 8, 3, 1)


def roadster(d, x, y, s, t):
    """A car, and who's in it."""
    p = Pencil(d, x, y, s, .1 * np.sin(t * .4) - .1)
    p.poly((-96, 14), (-92, -4), (-60, -14), (-20, -20), (8, -20), (54, -18), (84, -14), (96, -2), (98, 14), (90, 22), (-90, 22), fill=1)
    p.poly((-30, -20), (-10, -44), (-6, -44), (-20, -20))   # the windshield
    for run in ([(-88, 4), (-40, 0), (40, -2), (92, 2)], [(-14, -18), (-12, 2), (-8, 21)], [(34, -18), (34, 0), (30, 21)], [(-8, 21), (30, 21)], [(20, -8), (28, -9)], [(-60, -13), (-22, -18)]):
        d.line([p.at(q) for q in run], 0, 2)
    p.poly((-92, -2), (-80, -6), (-78, 0), (-90, 4)); p.poly((92, -2), (97, 2), (96, 8), (90, 4))
    for a in (-60, 62):
        p.ball(a, 20, 17); p.ball(a, 20, 10, 1); p.ball(a, 20, 4)
    p.poly((0, -20), (4, -36), (26, -36), (32, -20), fill=1)               # him
    p.ball(14, -50, 16, 1); p.poly((-1, -58), (12, -60), (12, -44), (0, -44))
    p.poly((4, -32), (-16, -26), (-14, -20), (6, -24), fill=1)
    p.line((-20, -34), (-12, -18), wide=2)
    p.poly((24, -20), (30, -40), (38, -40), (40, -20))


DRAWN = {"ISS": (iss, 1.45), "Tiangong": (tiangong, 1.5), "Tesla": (roadster, 1.7)}


class Astronauts(Slides):
    name, fps = "astronauts", FPS
    uses = needs = "astronauts",
    nothing = "nobody\u2019s told us who\u2019s in space."
    box, enter, title, splash = None, "iris", "Astronauts", staticmethod(logos.nasa)
    wipe = "wipe"

    def __init__(self, sample=False, when=None):
        d, _, _ = feeds.facts("astronauts", sample)
        self.now = time.time()
        rng = np.random.default_rng(1961)
        self.sky = black()
        for x, y, big in zip(rng.integers(2, W - 2, 90), rng.integers(2, H - 2, 90), rng.random(90)):
            self.sky[y:y + 1 + (big > .8), x:x + 1 + (big > .8)] = True
        self.earth = self._earth(rng)
        self.people = [p for p in d["people"] if p["craft"] != "Tesla"]
        self.pages, slides, self.what = {}, [], []
        for craft in ("ISS", "Tiangong", ""):
            crew = [p for p in self.people if p["craft"] == craft]
            if craft and crew:
                slides.append((lambda t, c=craft, n=len(crew): self._craft(c, n, t), 8)); self.what.append(craft)
            for p in crew:
                slides.append(lambda t, p=p: self._person(p, t)); self.what.append(p)
        if self.people:
            slides.insert(0, self._count); self.what.insert(0, None)
        if len(self.people) < len(d["people"]):
            slides.append((lambda t: self._craft("Tesla", 0, t), 8)); self.what.append("Tesla")
        self.short = 0, 1
        self.lay_out(slides, EACH)

    @staticmethod
    def _earth(rng):
        """The edge of the Earth across the bottom, twice as wide as the screen, with clouds. It slides by under them."""
        wide = 2 * W
        x, y = np.meshgrid(np.arange(wide), np.arange(H))
        cloud = sum(np.sin(2 * np.pi * (a * x / wide + b * y / 90) + c) for a, b, c in zip(rng.integers(3, 14, 9), rng.uniform(.4, 3, 9), rng.uniform(0, 6.3, 9)))
        return .16 + .5 * np.clip(cloud / 3, 0, 1)

    def _limb(self, f, t, top):
        """The Earth under everything, its highest point there."""
        gx = np.arange(W)
        edge = top + (gx - W / 2) ** 2 / 2600
        gy = np.arange(H)[:, None]
        off = int(t * 9)
        gray = self.earth[:, (gx + off) % (2 * W)]
        under = gy > edge
        f[under] = bayer(np.clip(gray + .5 * np.exp(-(gy - edge) / 9), 0, 1))[under]
        f[np.abs(gy - edge) < 1.6] = True
        haze = (gy < edge - 3) & (gy > edge - 12)
        f[haze] |= pattern(.2)[haze]

    def _count(self, t):
        f, n = self.sky.copy(), len(self.people)
        self._limb(f, t, 250)
        with pen(f) as d:
            for craft, x, y, s in (("ISS", 74 + t * 2, 74, .5), ("Tiangong", 440 - t * 2, 130, .4)):
                if craft in self.what:
                    DRAWN[craft][0](d, x, y, s, t)
            words(d, 256, 26, str(n), font(144, "New York", "bold"), 1, .5)
            large(d, 256, 188, "person in space" if n == 1 else "people in space", 300, (36,), 1, .5, "Geneva", "bold")
        return f

    def _craft(self, craft, n, t):
        f = self.sky.copy()
        with pen(f) as d:
            if craft == "Tesla":                            # a long way from home
                d.ellipse((430, 30, 460, 60), 1); d.ellipse((440, 24, 474, 58), 0)
        if craft != "Tesla":
            self._limb(f, t, 196)
        with pen(f) as d:
            draw, s = DRAWN[craft]
            draw(d, W // 2 + 8 * np.sin(t * .4), (150 if craft == "Tesla" else 118) + 3 * np.sin(t * .9), s, t)
            d.rectangle((0, 252, W, H), 0); d.line((0, 252, W, 252), 1, 2)
            large(d, W // 2, 256, STATIONS[craft][0], W - 20, (48, 36), 1, .5, "Geneva", "bold")
            words(d, W // 2, 308, "A dummy in a car, since 2018" if craft == "Tesla" else f"{NUMBERS[n].capitalize() if n < 11 else n} {'person' if n == 1 else 'people'} aboard", font(24, "Geneva"), 1, .5)
        return f

    # -- somebody ---------------------------------------------------------------

    def _suit(self, d, country, t):
        """Somebody in a suit, down to the waist, waving now and then. Everybody's visor is down, so there's the Earth in it."""
        soft = country == "RU"                              # theirs has a hood
        y = round(4 * np.sin(t * 1.1))
        wave = .35 * np.sin(t * 5) if t % 7 < 3 else 0
        d.rounded_rectangle((38, 96 + y, 186, 360), 18, 1, 0); d.rounded_rectangle((44, 102 + y, 180, 360), 14, None, 0)         # the backpack
        a = -1.75 + wave                                    # the arm that waves: up from its elbow
        ex, ey = 30, 244 + y
        hx, hy = ex + 74 * np.cos(a), ey + 74 * np.sin(a)
        for ink, wide in ((0, 48), (1, 42)):
            d.line((64, 186 + y, ex, ey), ink, wide); d.ellipse((ex - wide / 2, ey - wide / 2, ex + wide / 2, ey + wide / 2), ink)
            d.line((ex, ey, hx, hy), ink, wide - 4); d.ellipse((hx - wide / 2, hy - wide / 2, hx + wide / 2, hy + wide / 2), ink)
        for k in (.35, .5):                                 # folds
            mx, my = ex + (hx - ex) * k, ey + (hy - ey) * k
            d.line((mx - 17 * np.sin(-a), my - 17 * np.cos(a), mx + 17 * np.sin(-a), my + 17 * np.cos(a)), 0)
        mx, my = ex + (hx - ex) * .78, ey + (hy - ey) * .78
        d.line((mx - 21 * np.sin(-a), my - 21 * np.cos(a), mx + 21 * np.sin(-a), my + 21 * np.cos(a)), 0, 5)
        d.line((hx, hy, hx + 30 * np.cos(a + 1.1), hy + 30 * np.sin(a + 1.1)), 0, 20); d.line((hx, hy, hx + 28 * np.cos(a + 1.1), hy + 28 * np.sin(a + 1.1)), 1, 14)          # a thumb
        d.line((hx, hy, hx + 22 * np.cos(a), hy + 22 * np.sin(a)), 1, 38); d.ellipse((hx + 22 * np.cos(a) - 19, hy + 22 * np.sin(a) - 19, hx + 22 * np.cos(a) + 19, hy + 22 * np.sin(a) + 19), 1)
        for k in (-.3, .05, .4):                            # and a glove
            d.line((hx + 16 * np.cos(a + k * 1.6), hy + 16 * np.sin(a + k * 1.6), hx + 36 * np.cos(a + k), hy + 36 * np.sin(a + k)), 0, 2)
        d.polygon([(56, 164 + y), (168, 164 + y), (206, 186 + y), (218, 250 + y), (222, 360), (176, 360), (174, 262 + y), (170, 360), (54, 360), (50, 262 + y), (48, 190 + y)], 1, 0, 3)
        d.line((174, 262 + y, 174, 360), 0, 3); d.line((178, 300 + y, 221, 296 + y), 0, 2); d.line((178, 306 + y, 221, 302 + y), 0, 2)
        if soft:
            d.polygon([(72, 180 + y), (112, 250 + y), (152, 180 + y)], None, 0, 3); d.line((112, 250 + y, 112, 360), 0, 3)
            d.ellipse((92, 268 + y, 132, 308 + y), 1, 0, 3); d.ellipse((104, 280 + y, 120, 296 + y), 0)
        else:
            d.rounded_rectangle((66, 256 + y, 158, 326 + y), 6, 1, 0, 3)          # what's on the chest
            for k, x in enumerate((78, 98, 118)):
                d.ellipse((x, 268 + y, x + 13, 281 + y), None, 0, 2); d.line((x + 6, 274 + y, x + 6 + 5 * np.cos(k * 2.), 274 + y + 5 * np.sin(k * 2.)), 0)
            d.rectangle((140, 266 + y, 148, 310 + y), 0); d.rectangle((78, 292 + y, 130, 310 + y), 0)
            d.line((82, 301 + y, 90, 301 + y, 94, 295 + y, 99, 307 + y, 103, 301 + y, 126, 301 + y), 1)
        d.rounded_rectangle((58, 146 + y, 166, 168 + y), 9, 1, 0, 3); d.line((64, 158 + y, 160, 158 + y), 0)
        d.ellipse((48, 22 + y, 176, 154 + y), 1, 0, 3)
        d.ellipse((60, 40 + y, 164, 138 + y), 0); d.arc((54, 30 + y, 170, 146 + y), 200, 340, 0, 2)
        if country == "CN":                                 # with a lamp on each side
            for x in (44, 166):
                d.rounded_rectangle((x, 66 + y, x + 14, 104 + y), 4, 1, 0, 2)
        return y

    def _person(self, p, t):
        f = self.sky.copy()
        f[:, 228:] = False
        with pen(f) as d:
            y = self._suit(d, p["country"], t)
        gy, gx = np.mgrid[0:H, 0:W]                         # the Earth, in the visor
        visor = ((gx - 112) / 48) ** 2 + ((gy - 89 - y) / 45) ** 2 < 1
        world = visor & ((gx - 100) ** 2 + (gy - 190 - y) ** 2 < 92 ** 2)
        f[world] = bayer(self.earth[:, :W][:, ::-1] + .25)[world]
        f[visor & (np.abs(np.hypot(gx - 100, gy - 190 - y) - 92) < 1.2)] = True
        with pen(f) as d:
            d.arc((74, 52 + y, 150, 126 + y), 205, 245, 1, 5)
        fl = flags.flag(p["country"])
        fy, fx = 194 + y, 150
        f[fy - 2:fy + 42, fx - 2:fx + 62] = True
        f[fy:fy + 40, fx:fx + 60] = fl
        x, room = 240, W - 246
        days = int((self.now - p["since"]) // 86400)
        with pen(f) as d:
            first, _, last = p["name"].partition(" ")
            large(d, x, 14, first, room, (36, 24), 1, 0, "Geneva")
            large(d, x, 56, last, room, (36, 24), 1, 0, "Geneva", "bold")
            d.line((x, 108, W - 12, 108), 1, 2)
            words(d, x, 118, str(days), font(72, "New York", "bold"))
            words(d, x, 202, f"day{'s' * (days != 1)} up there", font(24, "Geneva"))
            rows = [f"{nth(p['flights'])} trip"]
            if p["spacewalks"]:
                rows.append(f"{p['spacewalks']} spacewalk{'s' * (p['spacewalks'] != 1)}")
            for k, row in enumerate(rows):
                words(d, x, 250 + k * 36, row, font(24, "Geneva"))
        return f

    def more(self, n, age):
        what = self.what[n]
        if what is None:                                    # everybody
            what = "all"
        key = what if isinstance(what, str) else what["name"]
        if key not in self.pages:
            if key == "all":
                rows = [r for craft in ("ISS", "Tiangong", "") for r in ([f"{STATIONS[craft][0]}:" if craft else "Elsewhere:"] + [f"- {p['name']}, {p['nationality']}" for p in self.people if p["craft"] == craft] + [""])
                        if any(p["craft"] == craft for p in self.people)]
                self.pages[key] = reader.Page("Astronauts", "Who\u2019s Up There", "", rows)
            elif key in STATIONS:
                self.pages[key] = reader.Page("Astronauts", STATIONS[key][0], "", [STATIONS[key][1]])
            else:
                self.pages[key] = self._story(what)
        return self.pages[key].at(age)

    @staticmethod
    def _story(p):
        photo = None
        try:
            photo = p.get("picture") and feeds.picture(p["picture"])
        except (OSError, ValueError) as e:
            print("astronauts:", e, flush=True)
        ever = f"{p['days_ever']:,} days in space, all told." if p["flights"] > 1 else ""
        about = [f"{p['nationality']}{', ' + str(p['age']) if p['age'] else ''}. Went up on {p['came_on']}. {ever}".strip(), p["about"]]
        return reader.Page("Astronauts", p["name"], "", [r for r in about if r], photo or None)
