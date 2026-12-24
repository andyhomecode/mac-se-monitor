"""An astrology program, of the kind that came on one floppy in a plastic bag: the real sky today, then how a couple gets on.

The couple is Virgo and Capricorn. If the data service has been told two birthdays, it's theirs, from where the planets really were."""
import datetime as dt

import numpy as np

import art
import feeds
import glyphs
import macui
from paint import fill, lines, pen, shape, words
from screen import font

FPS, SKY, PAIR = 15, 20, 24                                 # seconds for each chart
BOX = 4, 24, 502, 312
CX, CY, OUT, RIM = 156, 189, 138, 112                       # the wheel: its middle, its edge, and where its ring of signs stops
COUPLE = "virgo", "capricorn"
ELEMENTS, MODES = ("fire", "earth", "air", "water"), ("cardinal", "fixed", "mutable")
# By how many signs apart: the angle's name, how it goes out of ten, and what a floppy from 1988 would say
ANGLES = [("Conjunction", 7, "Two of a kind. You finish each other\u2019s sentences, and each other\u2019s fries."),
          ("Semisextile", 5, "Next-door neighbors. You keep borrowing each other\u2019s sugar."),
          ("Sextile", 8, "An easy friendship. Conversation never runs out, and neither does the coffee."),
          ("Square", 4, "Sparks! Never dull, never quiet. Bring a helmet and a sense of humor."),
          ("Trine", 10, "The best angle there is."),
          ("Quincunx", 5, "Nobody can explain it, least of all you two. It works anyway."),
          ("Opposition", 7, "Opposites attract. One of you brings the map, the other gets you lost.")]
TRINES = dict(fire="Two bonfires. Somebody should keep an eye on the curtains.",
              earth="Both earth signs. The bills are paid, the garden is weeded, and nobody forgets an anniversary.",
              air="You\u2019ve been talking since you met. Nobody has done the dishes.", water="You both cried at the same commercial.")
MATTERS = dict(sun="who you are", moon="how you feel", mercury="how you talk", venus="how you love", mars="how you fight",
               jupiter="your luck", saturn="your homework", uranus="your surprises", neptune="your dreams", pluto="your secrets")


def spot(longitude, r):
    """Where on the wheel. It starts at the left and goes round the way the sky does."""
    a = np.radians(longitude)
    return CX - r * np.cos(a), CY + r * np.sin(a)


def spread(bodies, gap):
    """Longitudes to write the planets at, moved apart where they'd overlap."""
    order = sorted(bodies, key=lambda b: b["longitude_deg"])
    at = [b["longitude_deg"] for b in order]
    for _ in range(60):
        for k in range(len(at)):
            n = (k + 1) % len(at)
            near = gap - (at[n] - at[k]) % 360
            if 0 < near <= gap and len(at) > 1:
                at[k], at[n] = at[k] - near / 2, at[n] + near / 2
    return {b["name"]: v for b, v in zip(order, at)}


def angle(a, b):
    """Which big angle two longitudes make, as (degrees, how far off), or None."""
    apart = abs((a - b + 180) % 360 - 180)
    for exact, slack in ((0, 7), (60, 4), (90, 6), (120, 6), (180, 7)):
        if abs(apart - exact) <= slack:
            return exact, abs(apart - exact)
    return None


class Chart:
    name, fps, seconds, frames = "chart", FPS, SKY + PAIR, FPS * (SKY + PAIR)
    uses = needs = "zodiac",
    box = BOX

    def __init__(self, sample=False, when=None):
        d, at, _ = feeds.facts("zodiac", sample)
        self.sky, people = d["bodies"], [p["bodies"] for p in d.get("people") or []]
        self.time = dt.datetime.fromtimestamp(at)
        self.people = people if len(people) == 2 else None
        suns = [next(b["sign"] for b in p if b["name"] == "sun") for p in people]
        self.couple = tuple(suns) if len(suns) == 2 else COUPLE
        self.pages = [self._window("The Sky Right Now"), self._window(" & ".join(s.title() for s in self.couple))]
        self._wheel(self.pages[0])
        self._wheel(self.pages[1], self.couple)
        far = abs(glyphs.SIGNS.index(self.couple[0]) - glyphs.SIGNS.index(self.couple[1]))
        self.far = min(far, 12 - far)
        self.links = [(a, b, hit) for n, a in enumerate(self.sky) for b in self.sky[n + 1:] if (hit := angle(a["longitude_deg"], b["longitude_deg"]))]
        if self.people:
            self.ties = sorted(((a, b, hit) for a in people[0] for b in people[1] if (hit := angle(a["longitude_deg"], b["longitude_deg"]))), key=lambda t: t[2][1])

    # -- the still parts --------------------------------------------------------

    def _window(self, title):
        f = macui.desktop(("File", "Edit", "Chart", "Wheel", "Cosmos"), open="chart")
        macui.window(f, *BOX, "Star Chart: " + title)
        return f

    def _wheel(self, f, lit=()):
        disc = shape((CX - RIM, CY - RIM, CX + RIM, CY + RIM), "ellipse")
        for k, sign in enumerate(glyphs.SIGNS):
            if sign in lit:                                 # shade the couple's signs all the way in
                wedge = shape([(CX, CY), *(spot(k * 30 + a, OUT) for a in range(0, 31, 3))])
                fill(f, wedge & ~disc, 0)
        f[disc] = False
        with pen(f) as d:
            d.ellipse((CX - OUT, CY - OUT, CX + OUT, CY + OUT), None, 0, 2)
            for a in range(0, 360, 5):
                d.line((*spot(a, RIM), *spot(a, RIM - (6 if a % 10 == 0 else 3))), 1)
            for k, sign in enumerate(glyphs.SIGNS):
                d.line((*spot(k * 30, RIM), *spot(k * 30, OUT)), 0, 1)
                glyphs.draw(d, sign, *spot(k * 30 + 15, (OUT + RIM) / 2), 8, int(sign in lit), 2)

    def _planets(self, d, bodies, r, n, tick=True, gap=13):
        """The first n of them, at radius r."""
        at = spread(bodies, gap)
        for b in bodies[:n]:
            if tick:
                d.line((*spot(b["longitude_deg"], RIM - 7), *spot(b["longitude_deg"], RIM - 12), *spot(at[b["name"]], r + 10)), 1)
            glyphs.draw(d, b["name"], *spot(at[b["name"]], r), 8, 1, 2)

    def _link(self, d, a, b, exact, r, k=1.):
        """A line between two longitudes: solid for an easy angle, dotted for a hard one."""
        (x, y), (u, v) = spot(a, r), spot(b, r)
        long = max(np.hypot(u - x, v - y), 1)
        step = 1 if exact in (60, 120) else 4
        d.point([(x + (u - x) * n / long, y + (v - y) * n / long) for n in np.arange(0, long * k, step)], 1)

    # -- the moving parts -------------------------------------------------------

    def _today(self, i):
        f = self.pages[0].copy()
        n = min(max(i - 8, 0) // 8, len(self.sky))
        with pen(f) as d:
            self._planets(d, self.sky, 88, n)
            d.ellipse((CX - 72, CY - 72, CX + 72, CY + 72), None, 1)
            go = max(i - 8 - 8 * len(self.sky), 0) / 5
            for k, (a, b, (exact, _)) in enumerate(self.links):
                if exact and go > k:
                    self._link(d, a["longitude_deg"], b["longitude_deg"], exact, 72, min(go - k, 1))
            x = 312
            words(d, x, 50, f"{self.time:%A, %B %-d}", font(12), 0)
            words(d, 494, 50, f"{self.time:%-I:%M %p}", font(12), 0, 1)
            d.line((x, 67, 494, 67), 0)
            for k, b in enumerate(self.sky[:n]):
                y = 82 + k * 23
                glyphs.draw(d, b["name"], x + 8, y, 7, 0, 2)
                words(d, x + 24, y - 7, b["name"].title(), font(12), 0)
                words(d, 428, y - 7, f"{int(b['in_sign_deg'])}\u00b0", font(12), 0, 1)
                glyphs.draw(d, b["sign"], 444, y, 7, 0, 2)
                if b["backwards"]:
                    words(d, 459, y - 5, "back", font(9, "Geneva"), 0); d.polygon([(486, y - 4), (486, y + 4), (481, y)], 0)
            d.line((x, 308, 494, 308), 0)
            words(d, x, 314, "Solid lines are easy. Dotted are hard.", font(9, "Geneva"), 0)
        self._explain(f, i - 8 - 8 * len(self.sky) - FPS * 2)
        return f

    def _explain(self, f, i):
        moon = next(b for b in self.sky if b["name"] == "moon")
        back = next((b for b in self.sky if b["backwards"] and b["name"] in ("mercury", "venus", "mars")), None)
        avoid = 306, 200, 200, 100
        if i < FPS * 5 or not back:
            b, title, text = moon, f"The Moon in {moon['sign'].title()}", "The moon is in charge of moods. It moves on to the next sign every two and a half days, and so do they."
        else:
            i -= FPS * 5
            b, title, text = back, f"{back['name'].title()} Retrograde", dict(
                mercury="It looks as if it\u2019s going backwards. Save your work, back up your disks, and don\u2019t sign anything.",
                venus="It looks as if it\u2019s going backwards. Don\u2019t call them. Don\u2019t get bangs.",
                mars="It looks as if it\u2019s going backwards. Not a good day to start a fight or a renovation.")[back["name"]]
        k = self.sky.index(b)
        if i < FPS * 8:
            macui.explain(f, (330, 82 + k * 23), title, text, i, (480, 300), 170)

    def _pair(self, i):
        f = self.pages[1].copy()
        one, two = (glyphs.SIGNS.index(s) * 30 + 15 for s in self.couple)
        name, score, says = ANGLES[self.far]
        elements = [ELEMENTS[glyphs.SIGNS.index(s) % 4] for s in self.couple]
        modes = [MODES[glyphs.SIGNS.index(s) % 3] for s in self.couple]
        if self.far == 4:
            says = TRINES[elements[0]]
        drawn = min(max(i - FPS, 0) / 20, 1)
        with pen(f) as d:
            if self.people:
                self._planets(d, self.people[0], 88, max(i // 4, 0), gap=12)
                self._planets(d, self.people[1], 64, max(i // 4 - 10, 0), False, 17)
                d.ellipse((CX - 76, CY - 76, CX + 76, CY + 76), None, 1); d.ellipse((CX - 52, CY - 52, CX + 52, CY + 52), None, 1)
                go = max(i - 4 * 22, 0) / 4
                for k, (a, b, (exact, _)) in enumerate(self.ties[:14]):
                    if go > k:
                        self._link(d, a["longitude_deg"], b["longitude_deg"], exact, 52, min(go - k, 1))
            else:
                (ax, ay), (bx, by) = spot(one, 82), spot(two, 82)
                for x, y, sign in ((ax, ay, self.couple[0]), (bx, by, self.couple[1])):
                    d.ellipse((x - 17, y - 17, x + 17, y + 17), 1); glyphs.draw(d, sign, x, y, 11, 0, 3)
                if drawn:                                   # from the edge of one to the edge of the other, by way of the middle
                    path = [spot(one, 62), (CX, CY), spot(two, 62)]
                    for (x, y), (u, v), k in zip(path, path[1:], (min(drawn * 2, 1), max(drawn * 2 - 1, 0))):
                        if k:
                            d.line((x, y, x + (u - x) * k, y + (v - y) * k), 1, 3)
                if drawn == 1:
                    lo, turn = min(one, two), abs(one - two)
                    mid = lo + turn / 2 if turn <= 180 else lo + turn / 2 + 180
                    away = spot(mid + 180, 34) if self.far < 6 else spot(mid, 24)
                    words(d, away[0], away[1] - 14, f"{self.far * 30}\u00b0", font(24), 1, .5)
            for k, (sign, x) in enumerate(zip(self.couple, (352, 456))):
                glyphs.draw(d, sign, x, 74, 20, 0, 4)
                words(d, x, 100, sign.title(), font(12), 0, .5)
                words(d, x, 115, f"{modes[k]} {elements[k]}", font(9, "Geneva"), 0, .5)
            beat = 2 if i // 8 % 3 == 0 else 0
            self._heart(d, 404, 76, 9 + beat, 0)
            d.line((312, 131, 494, 131), 0)
            if i > FPS * 2.5:
                words(d, 403, 136, name, font(24), 0, .5)
                if self.people:
                    y = 166
                    for a, b, (exact, _) in self.ties[:6]:
                        good = exact in (0, 60, 120)
                        glyphs.draw(d, a["name"], 320, y + 8, 6, 0, 2); glyphs.draw(d, b["name"], 352, y + 8, 6, 0, 2)
                        if good:
                            self._heart(d, 336, y + 8, 4, 0)
                        else:                               # sparks
                            d.line((333, y + 5, 339, y + 11), 0, 2); d.line((339, y + 5, 333, y + 11), 0, 2)
                        words(d, 366, y + 2, f"{exact}\u00b0  {MATTERS[a['name']]}", font(9, "Geneva"), 0)
                        y += 17
                else:
                    lines(d, 403, 168, 180, says, font(14, "New York"), 0, 5, 17, .5)
            d.line((312, 270, 494, 270), 0)
            if self.people:
                easy = sum(1.5 if e in (0, 120) else 1 if e == 60 else 0 for *_, (e, _) in self.ties)
                hard = sum(e in (90, 180) for *_, (e, _) in self.ties)
                score = round(10 * (easy + 2) / (easy + hard * .7 + 2))
            full = min(max(i - FPS * 5, 0) / 6, score)
            words(d, 312, 276, "Love-O-Meter", font(12), 0)
            words(d, 494, 276, f"{int(full)} out of 10" if full else "Computing\u2026", font(12), 0, 1)
            for k in range(10):                             # hearts, filling up
                self._heart(d, 322 + k * 18.1, 304, 7, 0, full >= k + 1)
            words(d, 403, 318, "Results may vary.", font(9, "Geneva"), 0, .5)
        return f

    @staticmethod
    def _heart(d, x, y, r, ink, full=True):
        points = [(x, y + r), (x - r, y), (x - r, y - r * .5), (x - r * .6, y - r * .9), (x - r * .25, y - r * .8), (x, y - r * .4),
                  (x + r * .25, y - r * .8), (x + r * .6, y - r * .9), (x + r, y - r * .5), (x + r, y)]
        d.polygon([(round(a), round(b)) for a, b in points], ink if full else None, ink)

    def frame(self, i):
        i %= self.frames
        f = self._today(i) if i < FPS * SKY else self._pair(i - FPS * SKY)
        if FPS * SKY - 14 <= i < FPS * SKY:                 # over to the Chart menu for the next one
            art.stamp(f, art.POINTER, *macui.glide((440, 260), (138, 8), (i - FPS * SKY + 14) / 11))
            if i >= FPS * SKY - 3:
                f[1:18, 118:166] ^= True
        return f
