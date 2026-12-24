"""Restaurant inspections, as a detective tells them. The voice is ours. The names, dates, points and grades are the city's, and nothing's added to them."""
import datetime as dt

import numpy as np

import art
import feeds
import icons
from paint import black, large, lines, paragraph, pattern, pen, shape, words
from screen import H, W, font

FPS, STREET, CLUE, VERDICT = 15, 4.4, 4.4, 4.2             # seconds outside, for each thing found, and for the grade
CLUES, VISIT = 2, 3                                         # things found in each place, and places
EACH = STREET + CLUE * CLUES + VERDICT
SAID = {                                                    # by the city's code for what was wrong
    "02B": "The hot food wasn\u2019t hot.", "02C": "Somebody forgot to warm things up again.", "02G": "The cold food was warming up to me.", "02H": "Things hadn\u2019t cooled off the way they should.",
    "04A": "Nobody in charge had the papers.", "04H": "The food had fallen in with bad company.", "04J": "I asked for a thermometer. Nobody knew a thing.", "04K": "A rat. There\u2019s always a rat.",
    "04L": "Mice. They weren\u2019t talking.", "04M": "Roaches. They\u2019d seen it all.", "04N": "Flies. They buzzed when I came in.", "04O": "An animal. It wasn\u2019t on the menu.",
    "05D": "There was nowhere to wash my hands of it.", "06C": "The goods were lying out in the open.", "06D": "The counter wouldn\u2019t come clean.", "06E": "The ladle was left out to take the rap.",
    "06F": "There was a rag. It didn\u2019t belong there.", "08A": "The place was too easy to get into, if you were small.", "08B": "The garbage had a lid. Somebody lost it.", "08C": "There was poison. It had no label.",
    "09B": "Something was thawing. Not the usual way.", "10B": "Somewhere, plumbing was up to something.", "10E": "The icebox had no thermometer.", "10F": "The walls had stories. They hadn\u2019t been wiped off.",
    "10G": "The dishes had a past.", "10H": "The straws had been around.", "09E": "No sign said wash your hands."}


class Inspections:
    name, fps = "inspections", FPS
    uses = needs = "inspections",
    box, enter, title = None, "wipe", "Inspections"
    loading = "Turning up our collar\u2026", art.bigger(icons.DETECTIVE)
    first, paged = -VISIT, True

    def __init__(self, sample=False, when=None):
        d, _, _ = feeds.facts("inspections", sample, when)
        self.cases = d["cases"]
        if not self.cases:
            raise feeds.Nothing
        self.frames, self.seconds = round(FPS * EACH) * len(self.cases), EACH * min(VISIT, len(self.cases))
        r = np.random.default_rng(1941)
        self.rain = np.stack([r.uniform(0, W + 120, 90), r.uniform(0, H, 90), r.uniform(420, 640, 90)], 1)
        self.streets = {}

    def begin(self):
        Inspections.first = (Inspections.first + VISIT) % len(self.cases)

    def _street(self, n):
        """Outside, at night: the place, a street lamp, and somebody under it."""
        if n in self.streets:
            return self.streets[n]
        c, f = self.cases[n], black()
        cone = shape([(396, 74), (446, 74), (508, 306), (334, 306)])
        f[cone] = pattern(.5)[cone]
        pool = shape((326, 292, 511, 322), "ellipse")
        f[pool] = pattern(.75)[pool]
        with pen(f) as d:
            d.line((0, 306, 336, 306), 1, 2)                # the curb
            d.rectangle((14, 28, 306, 146), 1); d.rectangle((19, 33, 301, 141), 0)                # its sign
            for k in range(9):                              # an awning, a window with somebody's light on, and a door
                x = 24 + k * 31
                d.polygon([(x, 156), (x + 31, 156), (x + 31, 184), (x, 184)], k % 2, 1); d.pieslice((x, 174, x + 31, 194), 0, 180, k % 2, 1)
            d.rectangle((34, 204, 194, 290), 0, 1, 3); d.line((114, 204, 114, 290), 1, 2)
            d.rectangle((220, 204, 282, 306), 0, 1, 3); d.rectangle((230, 214, 272, 262), 0, 1); d.ellipse((268, 270, 275, 277), 1)
            d.line((421, 58, 421, 40, 496, 40), 1, 5); d.line((496, 40, 496, 306), 1, 5)          # the lamp
            d.polygon([(396, 74), (446, 74), (430, 56), (412, 56)], 1)
            x, y = 420, 306                                 # him, or her: it's hard to say with the collar up
            d.polygon([(x - 26, y), (x - 24, y - 70), (x - 30, y - 112), (x - 14, y - 128), (x + 14, y - 128), (x + 30, y - 112), (x + 24, y - 70), (x + 26, y)], 0)
            d.ellipse((x - 13, y - 156, x + 13, y - 126), 0)
            d.polygon([(x - 15, y - 146), (x - 12, y - 170), (x - 3, y - 165), (x + 5, y - 171), (x + 14, y - 146)], 0)
            d.polygon([(x - 27, y - 148), (x + 27, y - 150), (x + 22, y - 143), (x - 23, y - 142)], 0)
            d.polygon([(x - 18, y - 118), (x - 6, y - 140), (x, y - 118)], 0); d.polygon([(x + 18, y - 118), (x + 6, y - 140), (x, y - 118)], 0)
            d.line((x - 24, y - 74, x + 24, y - 74), 1, 2); d.line((x, y - 118, x, y - 4), 1, 1)
            d.line((x - 13, y - 134, x - 24, y - 131), 1, 2)
        with pen(f) as d:
            rows = self._size(c["name"], 270, 98)
            d_ = font(rows, "New York", "bold")
            t = black()
            with pen(t) as q:
                end = lines(q, 160, 0, 270, c["name"], d_, 1, 3, align=.5)
            lines(d, 160, 87 - end // 2, 270, c["name"], d_, 1, 3, align=.5)
        self.streets[n] = f
        return f

    @staticmethod
    def _size(text, width, height):
        from scenes.gazette import plain, wrap
        for s in (48, 36, 24, 18):
            f = font(s, "New York", "bold")
            with pen(black()) as d:
                rows = wrap(d, plain(text), f, width, 9)
            if len(rows) * f.line <= height and all(f.getlength(r) <= width for r in rows):
                break
        return s

    def _raining(self, f, t):
        """Rain, in front of everything but the words."""
        with pen(f) as d:
            for x, y, fast in self.rain:
                y = (y + t * fast) % (H + 30) - 30
                x = (x - (y + 30) * .28) % (W + 120) - 60
                d.line((x, y, x - 5, y + 18), 1, 1)

    def _talk(self, text, t, small=""):
        """One thing he says, typed out."""
        f = black()
        self._raining(f, t)
        shown = text[:int(t * 26)]
        with pen(f) as d:
            d.rectangle((14, 60, 498, 282), 0)
            size = next((s for s in (48, 36, 24) if self._tall(text, s) <= 206), 24)
            # wrapped as the whole sentence, so words don't jump to the next line halfway through
            y, left = 68, len(shown)
            for row in self._rows(text, size):
                words(d, 24, y, row[:max(left, 0)], font(size, "New York"))
                left -= len(row) + 1
                y += font(size, "New York").line
            if small:
                words(d, 24, 306, small, font(18, "New York"))
        return f

    @staticmethod
    def _rows(text, size):
        from scenes.gazette import plain, wrap
        with pen(black()) as d:
            return wrap(d, plain(text), font(size, "New York"), 462, 9)

    def _tall(self, text, size):
        return len(self._rows(text, size)) * font(size, "New York").line

    def _verdict(self, c, t):
        """The card in the window. Only the city gives grades: without one, it says how many points, and that it's pending."""
        f = black()
        self._raining(f, t)
        grade, score = c["grade"], c["score"]
        x, y, w, h = 24, 24, 214, 294
        with pen(f) as d:
            d.rectangle((x - 6, y - 6, x + w + 6, y + h + 6), 0); d.rectangle((x, y, x + w, y + h), 1); d.rectangle((x + 6, y + 6, x + w - 6, y + h - 6), None, 0, 3)
            d.rectangle((252, 40, 500, 306), 0)
            if c["closed"]:
                large(d, x + w / 2, y + 100, "CLOSED", w - 30, (48, 36, 24), 0, .5, style="bold")
                paragraph(d, x + 20, y + 170, "by order of the Commissioner of Health", w - 36, 100, (18,), 0)
                line = "They\u2019d closed the joint."
            elif grade:
                big = font(216, "New York")
                words(d, x + w / 2, y + 14, grade, big, 0, .5)
                words(d, x + w / 2, y + h - 40, "Sanitary grade", font(18, "New York"), 0, .5)
                line = {"A": "An A. I ordered the soup.", "B": "It was a B. I\u2019d seen worse.", "C": "A C. I kept my hat on."}[grade]
            else:
                large(d, x + w / 2, y + 34, score, w - 30, (144, 96, 72), 0, .5)
                words(d, x + w / 2, y + 178, "points", font(36, "New York"), 0, .5)
                words(d, x + w / 2, y + 236, "Grade pending", font(24, "New York"), 0, .5)
                line = "Fewer is better. A C starts at 28." if score >= 14 else "Not bad. An A is 13 or less."
            if t > .6:
                paragraph(d, 262, 52, line, 236, 180, (36, 24))
            day = dt.date.fromisoformat(c["date"])
            words(d, 498, 276, f"{day:%B %-d}", font(24, "New York"), 1, 1)
        return f

    def _draw(self, n, t):
        c = self.cases[n]
        found = [v for v in c["violations"] if v["code"] in SAID][:CLUES]
        if t < STREET:
            f = self._street(n).copy()
            self._raining(f, t)
            if int(t * 3) in (2, 5):                        # the sign's got a loose wire
                f[33:142, 19:302] = False
            day = dt.date.fromisoformat(c["date"])
            with pen(f) as d:
                d.rectangle((0, 312, 324, H), 0)
                words(d, 14, 314, f"It was a {day:%A}." if t < 2.2 else c["address"], font(24, "New York"))
            return f
        t -= STREET
        k = int(t // CLUE)
        if k < CLUES:
            if k < len(found):
                more = len(c["violations"])
                return self._talk(SAID[found[k]["code"]], t - k * CLUE, f"{k + 1} of {more} violations" if more > 1 else "")
            if not c["violations"]:
                return self._talk(("I looked everywhere.", "I found nothing. Nothing at all.")[k], t - k * CLUE)
            return self._talk("That was all I had on them." if k and found else "It was a small thing. It\u2019s always a small thing.", t - k * CLUE)
        return self._verdict(c, t - CLUES * CLUE)

    def frame(self, i):
        long = round(FPS * EACH)
        return self._draw((max(self.first, 0) + i // long) % len(self.cases), i % long / FPS)

    # -- by hand: a place at a time, and a click for what they found ------------------------

    open_for = 40

    def stops(self):
        return len(self.cases)

    def first_stop(self, i):
        return (max(self.first, 0) + i // round(FPS * EACH)) % len(self.cases)

    def pick(self, n, opened, t, age):
        return self._draw(n, min(STREET + age, EACH - .1) if opened else age % 4)
