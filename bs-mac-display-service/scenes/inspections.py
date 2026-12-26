"""Restaurant inspections downtown, as a detective tells them, and then the city's own report. The voice is ours. The names, dates, points and grades are the city's, and nothing's added to them."""
import collections
import datetime as dt

import random

import numpy as np
from PIL import Image, ImageDraw

import art
import feeds
import icons
from paint import black, fill, large, lines, paragraph, pattern, pen, shape, words
from scenes.noir import CLEAN, ENDS, REST, SAID, STARTS, TASTES, UNSAID, goodbyes, kind
from screen import H, W, font

FPS, STREET, TASTE, CLUE, END, VERDICT = 15, 4.4, 4, 4, 3.4, 7    # seconds outside, for the food, for each thing found, for his last word, and for the report
CLUES, VISIT = 2, 3                                         # things found in each place, and places
EACH = STREET + TASTE + CLUE * CLUES + END + VERDICT
PLACES = 40                                                 # in a deck
MOST = 3                                                    # things wrong that fit next to the card

PESTS = "04K", "04L", "04M", "04N"                          # what everybody wants to know first
PLAIN = {                                                   # by the city's code. These are real places, so nothing here says more than the code does
    "02A": "Undercooked food", "02B": "Hot food not hot", "02C": "Food not reheated", "02D": "Food not reheated", "02F": "Food served raw", "02G": "Cold food too warm", "02H": "Food cooled wrong", "02I": "Food cooled wrong",
    "03A": "Unapproved source", "03B": "Untagged shellfish", "03C": "Unclean eggs", "04A": "No food certificate", "04C": "Bare hands on food", "04D": "Hands not washed", "04H": "Contaminated food",
    "04J": "No thermometer", "04K": "Rats", "04L": "Mice", "04M": "Roaches", "04N": "Flies", "04O": "Live animal inside", "04P": "Banned ingredient", "05A": "Sewage disposal", "05C": "Unsafe equipment",
    "05D": "No sink for hands", "05E": "No toilet", "05F": "Lacks cold storage", "05H": "No plan for refills", "06A": "Staff hygiene", "06B": "Eating or smoking", "06C": "Food unprotected",
    "06D": "Unwashed surfaces", "06E": "Utensils misplaced", "06F": "Wiping cloths", "06G": "No safety plan", "08A": "Attracts pests", "08B": "Open garbage", "08C": "Pesticide misuse",
    "09A": "Damaged cans", "09B": "Improper thawing", "09C": "Worn surfaces", "09E": "No hand wash sign", "10A": "Toilet upkeep", "10B": "Plumbing", "10C": "Poor lighting", "10D": "Poor ventilation",
    "10E": "No fridge gauge", "10F": "Unclean equipment", "10G": "Dishwashing", "10H": "Cups and straws", "20-04": "Missing posters", "20-06": "Grade not posted", "20-08": "Missing notice",
    "28-01": "Nuisance", "28-05": "Mislabeled food", "28-06": "No pest contract"}


def ordered(case):
    """What was wrong: pests first, then the critical ones, then the rest."""
    return sorted(case["violations"], key=lambda v: (PESTS.index(v["code"]) if v["code"] in PESTS else 9, not v["critical"]))


def findings(case):
    """The same in a few words each, for the report."""
    return list(dict.fromkeys(PLAIN[v["code"]] for v in ordered(case) if v["code"] in PLAIN))


def choose(cases):
    """The ones worth a visit: closed, or points enough that it's no A, with neighborhoods taking turns so one of them can't have them all. And every fourth one's an A."""
    clean = sorted((c for c in cases if not c["closed"] and c["grade"] == "A"), key=lambda c: c["date"], reverse=True)[:PLACES // 4]
    bad = [c for c in cases if c["closed"] or c["grade"] != "A" and (c["score"] or 0) >= 14]          # the worst first, from the feed
    turn = {id(c): k for where in {c["zip"] for c in bad} for k, c in enumerate(x for x in bad if x["zip"] == where)}
    return sorted(bad, key=lambda c: (turn[id(c)], c["zip"]))[:PLACES - len(clean)] + clean


class Inspections:
    name, fps = "inspections", FPS
    turns, short_for = True, EACH                           # one case, from start to finish
    long_for = property(lambda self: EACH * min(VISIT + 2, len(self.cases)))
    uses = needs = "inspections",
    box, enter, title = None, "wipe", "Inspections"
    loading = "Turning up our collar\u2026", art.bigger(icons.DETECTIVE)
    first, paged = -VISIT, True
    deck = {}                                               # {place: its card, a random number}. Kept when new data comes

    def __init__(self, sample=False, when=None):
        d, _, _ = feeds.facts("inspections", sample, when)
        self.cases = choose(d["cases"])
        if not self.cases:
            raise feeds.Nothing
        self.frames, self.seconds = round(FPS * EACH) * len(self.cases), EACH * min(VISIT, len(self.cases))
        r = np.random.default_rng(1941)
        self.rain = np.stack([r.uniform(0, W + 120, 90), r.uniform(0, H, 90), r.uniform(420, 640, 90)], 1)
        self._deal()

    def _deal(self):
        """The places in the order of their cards. A new one gets a card, and comes up when it comes up."""
        card = lambda c: Inspections.deck.setdefault((c["name"], c["address"]), random.random())
        self.cases = sorted(self.cases, key=card)
        self.streets = {}
        self.script = self._script()

    def begin(self):
        Inspections.first += VISIT
        if Inspections.first >= len(self.cases):            # that's all of them, so shuffle
            Inspections.first = 0
            Inspections.deck.clear()
            self._deal()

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

    @staticmethod
    def _desk():
        f = black()
        fill(f, shape((0, 0, W, H), "rectangle"), .25)
        return f

    def _card(self, f, c, x=14, y=16, w=190, h=310):
        """The card in the window. Only the city gives grades."""
        with pen(f) as d:
            d.rectangle((x + 5, y + 5, x + w + 5, y + h + 5), 0)
            d.rectangle((x, y, x + w, y + h), 1, 0); d.rectangle((x + 6, y + 6, x + w - 6, y + h - 6), None, 0, 3)
            mid = x + w / 2
            if c["closed"]:
                d.rectangle((x + 9, y + 9, x + w - 9, y + h - 9), 0)
                large(d, mid, y + 84, "CLOSED", w - 22, (48, 36, 24), 1, .5, style="bold")
                paragraph(d, mid, y + 158, "by order of the Health Department", w - 40, 110, (24, 18), 1, .5)
                return
            words(d, mid, y + 10, "Sanitary", font(24, "New York", "bold"), 0, .5)
            words(d, mid, y + 36, "Inspection", font(24, "New York"), 0, .5)
            d.rectangle((x + 16, y + h - 34, x + 74, y + h - 11), 0)          # the city's name, white on black
            words(d, x + 45, y + h - 34, "NYC", font(18, "New York", "bold"), 1, .5); words(d, x + 82, y + h - 34, "Health", font(18, "New York"), 0)
            if c["grade"]:
                g = self._letter(c["grade"])
            else:
                words(d, mid, y + 134, "Grade", font(36, "New York"), 0, .5)
                words(d, mid, y + 180, "Pending", font(36, "New York"), 0, .5)
        if c["grade"]:
            gh, gw = g.shape
            gx, gy = round(mid - gw / 2), y + 74
            f[gy:gy + gh, gx:gx + gw] &= ~g

    @staticmethod
    def _letter(grade, w=150, h=196, thick=40):
        """The letter, as heavy as the real one."""
        im = Image.new("1", (w, h), 0)
        d = ImageDraw.Draw(im)
        if grade == "A":
            d.polygon([(w / 2 - 25, 0), (w / 2 + 25, 0), (w - 1, h), (w - 43, h), (w / 2, 46), (42, h), (0, h)], 1)
            d.rectangle((36, 116, w - 37, 149), 1)
        elif grade == "B":
            for y0, y1, x1 in ((0, 108, w - 10), (88, h - 1, w - 1)):
                d.rounded_rectangle((0, y0, x1, y1), (y1 - y0) // 2, 1); d.rectangle((0, y0, x1 // 2, y1), 1)
            for y0, y1, x1 in ((34, 82, w - 50), (118, h - 35, w - 42)):
                d.rounded_rectangle((thick, y0, x1, y1), (y1 - y0) // 2, 0); d.rectangle((thick, y0, (thick + x1) // 2, y1), 0)
        else:
            d.ellipse((0, 0, w + 8, h - 1), 1); d.ellipse((thick, 36, w + 8 - thick, h - 37), 0)
            d.polygon([(w / 2 + 16, h / 2), (w, 66), (w + 9, 66), (w + 9, h - 66), (w, h - 66)], 0)
        return np.asarray(im)

    def _report(self, f, c, t):
        """What they found, checked off one at a time."""
        x, y, w, h = 218, 16, 280, 310
        found = findings(c)
        day = dt.date.fromisoformat(c["date"])
        with pen(f) as d:
            d.rectangle((x + 5, y + 5, x + w + 5, y + h + 5), 0); d.rectangle((x, y, x + w, y + h), 1, 0)
            end = paragraph(d, x + 12, y + 8, c["name"].split(" / ")[0], w - 20, 88, (36, 24, 18), 0)
            end += large(d, x + 12, end, c["address"], w - 20, (24, 18), 0)
            if c.get("cuisine") and end < 110:
                large(d, x + 12, end, c["cuisine"], w - 20, (24, 18), 0)
            y0 = 146
            d.line((x + 12, y0 - 4, x + w - 12, y0 - 4), 0, 3)
            if not found:
                paragraph(d, x + 12, y0 + 14, "No violations" if not c["violations"] else "Other violations", w - 20, 100, (36, 24), 0)
            for k, text in enumerate(found[:MOST]):
                if t < .8 + k * .7:
                    break
                yy = y0 + 6 + k * 43
                self._check(d, x + 12, yy + 8)
                large(d, x + 35, yy, text, w - 40, (24, 18), 0)
            d.line((x + 12, 282, x + w - 12, 282), 0)
            words(d, x + 12, 288, f"{day:%b %-d}", font(24, "New York"), 0)
            if c["score"] is not None:
                words(d, x + w - 12, 288, f"{c['score']} point{'s' * (c['score'] != 1)}", font(24, "New York"), 0, 1)

    @staticmethod
    def _check(d, x, y):
        d.rectangle((x, y, x + 17, y + 17), 1, 0, 2)
        d.line((x + 4, y + 4, x + 13, y + 13), 0, 3); d.line((x + 13, y + 4, x + 4, y + 13), 0, 3)

    def _verdict(self, c, t):
        f = self._desk()
        self._card(f, c)
        self._report(f, c, t)
        return f

    def _script(self, today=None):
        """What he says at each place: how it starts, what he makes of the food, a line for each clue with its small print, and how it ends. Lines take turns, and start from another one each day."""
        turn = collections.Counter()
        day = (today or dt.date.today()).toordinal()

        def one(which, lines):
            turn[which] += 1
            return lines[(day + turn[which]) % len(lines)]
        out = []
        for c in self.cases:
            many = len(c["violations"])
            clues = [(one(v["code"], SAID[v["code"]]), f"{k + 1} of {many} violations" if many > 1 else "")
                     for k, v in enumerate([v for v in ordered(c) if v["code"] in SAID][:CLUES])]
            if not many:
                clues = [(x, "") for x in one("clean", CLEAN)]
            elif len(clues) < CLUES:
                clues += [(one("rest", REST) if clues else UNSAID[k], "") for k in range(CLUES - len(clues))]
            bye = goodbyes(c)
            how = "X" if c["closed"] else c["grade"] or "-"
            end = one(("bye", bye), bye) if turn["bye", bye] < len(bye) and (how != "A" or turn["A"] >= turn["praise"]) else one(how, ENDS[how])     # each of those only once
            turn["praise"] += how == "A" and end in bye       # half the time, for an A
            out.append((one("start", STARTS).format(day=f"{dt.date.fromisoformat(c['date']):%A}"), one(("taste", kind(c)), TASTES[kind(c)]), clues, end))
        return out

    def _draw(self, n, t):
        c = self.cases[n]
        start, taste, clues, end = self.script[n]
        if t < STREET:
            f = self._street(n).copy()
            self._raining(f, t)
            if int(t * 3) in (2, 5):                        # the sign's got a loose wire
                f[33:142, 19:302] = False
            with pen(f) as d:
                d.rectangle((0, 312, 324, H), 0)
                words(d, 14, 314, start if t < 2.2 else c["address"], font(24, "New York"))
            return f
        t -= STREET
        if t < TASTE:
            return self._talk(taste, t)
        t -= TASTE
        if t < CLUE * CLUES:
            return self._talk(clues[int(t // CLUE)][0], t % CLUE, clues[int(t // CLUE)][1])
        t -= CLUE * CLUES
        return self._talk(end, t) if t < END else self._verdict(c, t - END)

    def frame(self, i):
        long = round(FPS * EACH)
        return self._draw((max(self.first, 0) + i // long) % len(self.cases), i % long / FPS)

    # -- by hand: a place at a time, and a click for what they found ------------------------

    open_for, settle, story = 40, STREET, True              # he's outside for as long as ever, and then goes in

    def stops(self):
        return len(self.cases)

    def first_stop(self, i):
        return (max(self.first, 0) + i // round(FPS * EACH)) % len(self.cases)

    def pick(self, n, opened, t, age):
        return self._draw(n, min(STREET + age, EACH - .1) if opened else age % 4)
