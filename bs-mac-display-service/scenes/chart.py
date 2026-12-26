"""An astrology program, of the kind that came on one floppy in a plastic bag: the real sky today, a planet at a time, then how a couple gets on.
A click shows where everything is, or what the couple have between them.

The couple is Virgo and Capricorn. If the data service has been told two birthdays, it's theirs, from where the planets really were."""
import numpy as np

import feeds
import glyphs
import macui
from paint import fill, large, paragraph, pen, shape, words
from scenes.slides import Slides
from screen import W, font

FPS, SKY, PAIR = 15, 8, 9                                   # seconds for each
BOX = 4, 24, 502, 312
CX, CY, OUT, RIM = 114, 140, 92, 68                         # the wheel: its middle, its edge, and where its ring of signs stops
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
# What a sign does to whatever's in it, and what each one that matters is in charge of
MOODS = dict(aries="in a hurry", taurus="stubborn", gemini="of two minds", cancer="homesick", leo="dramatic", virgo="very tidy", libra="undecided",
             scorpio="secretive", sagittarius="ready to travel", capricorn="all business", aquarius="a bit strange", pisces="half asleep")
CHARGE = dict(sun="Happy birthday! The rest of us are {}.", moon="Everybody is {} for a day or two.", mercury="So the talk is {}.",
              venus="So love is {}.", mars="So every argument is {}.")
BACKWARDS = dict(mercury="Save your work, back up your disks, and don\u2019t sign anything.", venus="Don\u2019t call them. Don\u2019t get bangs.",
                 mars="Not a good day to start a fight or a renovation.")


def spot(longitude, r):
    """Where on the wheel. It starts at the left and goes round the way the sky does."""
    a = np.radians(longitude)
    return CX - r * np.cos(a), CY + r * np.sin(a)


def angle(a, b):
    """Which big angle two longitudes make, as (degrees, how far off), or None."""
    apart = abs((a - b + 180) % 360 - 180)
    for exact, slack in ((0, 7), (60, 4), (90, 6), (120, 6), (180, 7)):
        if abs(apart - exact) <= slack:
            return exact, abs(apart - exact)
    return None


class Chart(Slides):
    name, fps = "chart", FPS
    uses = needs = "zodiac",
    box = BOX

    def __init__(self, sample=False, when=None):
        d, _, _ = feeds.facts("zodiac", sample)
        self.sky, people = d["bodies"], [p["bodies"] for p in d.get("people") or []]
        self.people = people if len(people) == 2 else None
        suns = [next(b["sign"] for b in p if b["name"] == "sun") for p in people]
        self.couple = tuple(suns) if len(suns) == 2 else COUPLE
        far = abs(glyphs.SIGNS.index(self.couple[0]) - glyphs.SIGNS.index(self.couple[1]))
        self.far = min(far, 12 - far)
        if self.people:
            self.ties = sorted(((a, b, hit) for a in people[0] for b in people[1] if (hit := angle(a["longitude_deg"], b["longitude_deg"]))), key=lambda t: t[2][1])
        named = {b["name"]: b for b in self.sky}
        back = next((n for n in BACKWARDS if named[n]["backwards"]), "mercury")
        self.shown = [named[n] for n in dict.fromkeys(("sun", "moon", back, "venus"))]
        self.lay_out([(lambda t, b=b: self._planet(b, t), SKY) for b in self.shown] + [(self._pair, PAIR), (self._meter, PAIR)])

    @staticmethod
    def _window(title):
        f = macui.desktop(("File", "Edit", "Chart", "Wheel", "Cosmos"), open="chart")
        macui.window(f, *BOX, "Star Chart: " + title)
        return f

    # -- the sky ----------------------------------------------------------------

    def _planet(self, b, t):
        """One of them, on the wheel of signs, and what that means for everybody."""
        f = self._window("The Sky Right Now")
        disc = shape((CX - RIM, CY - RIM, CX + RIM, CY + RIM), "ellipse")
        k = glyphs.SIGNS.index(b["sign"])
        fill(f, shape([(CX, CY), *(spot(k * 30 + a, OUT) for a in range(0, 31, 3))]) & ~disc, 0)
        f[disc] = False
        with pen(f) as d:
            d.ellipse((CX - OUT, CY - OUT, CX + OUT, CY + OUT), None, 0, 3)
            for n, sign in enumerate(glyphs.SIGNS):
                d.line((*spot(n * 30, RIM), *spot(n * 30, OUT)), 0, 2)
                glyphs.draw(d, sign, *spot(n * 30 + 15, (OUT + RIM) / 2), 8, int(n == k), 2)
            at = b["longitude_deg"] - (1 - min(t / 1.6, 1)) ** 2 * 200      # it goes round to where it is
            d.line((*spot(at, 22), *spot(at, RIM - 2)), 1, 3)
            d.ellipse((CX - 27, CY - 27, CX + 27, CY + 27), 0, 1, 3)
            glyphs.draw(d, b["name"], CX, CY, 15, 1, 3)
            name, joke = b["name"].title(), b["backwards"] and BACKWARDS.get(b["name"])
            words(d, 226, 56, f"The {name}" if b["name"] in ("sun", "moon") else name, font(48, "New York", "bold"), 0)
            large(d, 226, 120, "is backwards" if joke else f"in {b['sign'].title()}", 270, (48, 36), 0)
            paragraph(d, 18, 244, joke or CHARGE[b["name"]].format(MOODS[b["sign"]]), 480, 88, (36, 24), 0)
        return f

    # -- the couple -------------------------------------------------------------

    def _pair(self, t):
        f = self._window(" & ".join(s.title() for s in self.couple))
        name, _, says = ANGLES[self.far]
        if self.far == 4:
            says = TRINES[ELEMENTS[glyphs.SIGNS.index(self.couple[0]) % 4]]
        with pen(f) as d:
            far = max(1 - t / 1.2, 0) ** 2 * 60             # the two of them come together
            for sign, x in zip(self.couple, (150 - far, W - 150 + far)):
                glyphs.draw(d, sign, x, 92, 34, 0, 7)
                words(d, x, 134, sign.title(), font(24, "New York"), 0, .5)
            if t > 1.2:
                heart(d, W / 2, 92, 30 + 5 * (t * 1.9 % 1 < .3), 0)
            d.line((18, 172, W - 20, 172), 0, 2)
            words(d, W / 2, 178, name, font(48, "New York", "bold"), 0, .5)
            paragraph(d, W / 2, 238, says, 486, 92, (36, 24), 0, .5)
        return f

    def _score(self):
        if not self.people:
            return ANGLES[self.far][1]
        easy = sum(1.5 if e in (0, 120) else 1 if e == 60 else 0 for *_, (e, _) in self.ties)
        hard = sum(e in (90, 180) for *_, (e, _) in self.ties)
        return round(10 * (easy + 2) / (easy + hard * .7 + 2))

    def _meter(self, t):
        f, score = self._window(" & ".join(s.title() for s in self.couple)), self._score()
        full = int(min(max((t - 1.5) * 3, 0), score))
        with pen(f) as d:
            words(d, W / 2, 48, "Love-O-Meter", font(48, "Chicago"), 0, .5)
            for k in range(10):                             # hearts, filling up
                heart(d, 40 + k * 47.5, 150, 20, 0, full >= k + 1)
            words(d, W / 2, 190, f"{full} out of 10" if full else "Computing\u2026", font(72, "New York", "bold"), 0, .5)
            words(d, W / 2, 288, "Results may vary.", font(24, "New York"), 0, .5)
        return f

    # -- a click ----------------------------------------------------------------

    def more(self, n, age):
        """Where everything is, or what the two of them have between them."""
        big = font(24, "New York")
        if n < len(self.shown):
            f = self._window("The Sky Right Now")
            with pen(f) as d:
                for k, b in enumerate(self.sky[:10]):
                    x, y = 14 + k // 5 * 246, 74 + k % 5 * 55
                    glyphs.draw(d, b["name"], x + 16, y, 14, 0, 4)
                    words(d, x + 42, y - 17, ("Back in " if b["backwards"] else "") + b["sign"].title() if len(b["sign"]) < 9 or not b["backwards"] else b["sign"].title(), big, 0)
            return f
        f = self._window(" & ".join(s.title() for s in self.couple))
        with pen(f) as d:
            if self.people:
                for k, (a, b, (exact, _)) in enumerate(self.ties[:5]):
                    y = 74 + k * 55
                    glyphs.draw(d, a["name"], 36, y, 16, 0, 4); glyphs.draw(d, b["name"], 136, y, 16, 0, 4)
                    if exact in (0, 60, 120):
                        heart(d, 86, y, 14, 0)
                    else:                                   # sparks
                        d.line((74, y - 12, 98, y + 12), 0, 5); d.line((98, y - 12, 74, y + 12), 0, 5)
                    words(d, 172, y - 24, MATTERS[a["name"]].capitalize(), font(36, "New York"), 0)
            else:
                for k, sign in enumerate(self.couple):
                    at = glyphs.SIGNS.index(sign)
                    y = 56 + k * 92
                    glyphs.draw(d, sign, 56, y + 34, 30, 0, 6)
                    words(d, 112, y, sign.title(), font(36, "New York", "bold"), 0)
                    words(d, 112, y + 40, f"{MODES[at % 3]} {ELEMENTS[at % 4]}", font(24, "New York"), 0)
                d.line((18, 246, W - 20, 246), 0, 2)
                words(d, W / 2, 262, f"{self.far * 30}\u00b0 apart", font(48, "New York", "bold"), 0, .5)
        return f


def heart(d, x, y, r, ink, full=True):
    points = [(x, y + r), (x - r, y), (x - r, y - r * .5), (x - r * .6, y - r * .9), (x - r * .25, y - r * .8), (x, y - r * .4),
              (x + r * .25, y - r * .8), (x + r * .6, y - r * .9), (x + r, y - r * .5), (x + r, y)]
    points = [(round(a), round(b)) for a, b in points]
    d.polygon(points, ink if full else None, ink)
    if not full:
        d.line(points + points[:1], ink, 3)
