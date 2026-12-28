"""The Supreme Court, as a Macintosh application. When it sits next, what's coming up, what it's decided, what it's just agreed to hear, and what else it did this week.

A case that's coming is weighed first, one side in each pan, and then there's the question. A decision comes with the gavel.
A click on the building shows who's on the bench. On a case, it's the whole story, in a window that scrolls."""
import datetime as dt
import functools

import numpy as np

import effects
import feeds
import flags
import icons
import art
import macui
from paint import clause, fill, large, paragraph, pattern, pen, sentences, shape, words, wrapped
from scenes import reader
from scenes.reader import Page
from scenes.slides import Slides
from screen import W, font

FPS, EACH = 15, 12                                          # seconds for a case
HITS = .55, 1.15, 1.75                                      # when the gavel comes down
WEIGH, BANG = 5, 3                                          # of which on the scales, and under the gavel
CASES, DECIDED, NEW, SAID = 4, 3, 3, 2                      # how many of each
SEATS = 4, 3, 5, 2, 6, 1, 7, 0, 8                           # where they sit, seen from the front: the chief in the middle, then by how long they've been there, one side and then the other
BOX = 4, 23, 502, 313                                       # the window
LEFT, TOP, RIGHT, FOOT = 18, 48, 494, 332                   # what there is to write on
GROUND = 236


@functools.lru_cache(None)
def _window(title):
    f = macui.desktop(menus=("File", "Edit", "View", "Docket"))
    f[macui.window(f, *BOX, title)] = True
    return f


def window(title):
    return _window(title).copy()


def day(date):
    return f"{dt.date.fromisoformat(date):%A, %B %-d}"


def sides(name):
    """Who's against whom. A matter of just one side is against nobody."""
    a, _, b = name.partition(" v. ")
    return a, b


@functools.lru_cache(None)
def court():
    """The building, from across First Street, as somebody would have drawn it in MacPaint."""
    f = window("The Court")
    sky = shape((5, 43, 504, GROUND), "rectangle")
    fill(f, sky, .9)
    for x, y, s in ((96, 74, 1), (400, 62, 1.2)):           # clouds
        for dx, dy, r in ((-26, 4, 12), (-8, -4, 17), (14, 0, 14), (32, 6, 10)):
            f[shape((x + dx * s - r * s, y + dy * s - r * s * .8, x + dx * s + r * s, y + dy * s + r * s * .8), "ellipse") & sky] = True
    fill(f, shape((5, GROUND, 504, GROUND + 14), "rectangle"), .5)
    for x in (22, 366):                                     # its wings
        fill(f, shape((x, 136, x + 124, GROUND - 12), "rectangle"), 1., 0)
        with pen(f) as d:
            d.rectangle((x - 4, 128, x + 128, 136), 1, 0)
            for k in range(5):
                a = x + 9 + k * 23
                d.rectangle((a, 150, a + 13, 172), 0); d.rectangle((a, 184, a + 13, 212), 0)
                d.line((a + 6, 150, a + 6, 212), 1); d.line((a, 161, a + 13, 161), 1); d.line((a, 198, a + 13, 198), 1); d.rectangle((a, 173, a + 13, 183), 1)
    fill(f, shape((138, 118, 374, 206), "rectangle"), .12)  # in the shade behind the columns
    with pen(f) as d:
        d.rectangle((240, 146, 272, 206), 1, 0); d.line((256, 146, 256, 206), 0)              # the bronze doors
        for y in range(152, 206, 13):
            d.rectangle((244, y, 252, y + 8), 1, 0); d.rectangle((260, y, 268, y + 8), 1, 0)
    for k in range(8):
        x = 141 + k * 31
        fill(f, shape((x + 8, 124, x + 14, 200), "rectangle"), .5)
        with pen(f) as d:
            d.rectangle((x, 124, x + 8, 200), 1); d.line((x, 124, x, 200), 0); d.line((x + 14, 124, x + 14, 200), 0); d.line((x + 4, 128, x + 4, 198), 0)
            d.rectangle((x - 3, 118, x + 17, 124), 1, 0); d.rectangle((x - 3, 200, x + 17, 206), 1, 0)
    with pen(f) as d:
        d.rectangle((132, 98, 380, 118), 1, 0)
        words(d, 256, 101, "EQUAL JUSTICE UNDER LAW", font(12), 0, .5)
        d.polygon([(124, 98), (256, 50), (388, 98)], 1, 0); d.polygon([(148, 94), (256, 55), (364, 94)], 0)
        for k, tall in enumerate((8, 13, 17, 21, 25, 30, 25, 21, 17, 13, 8)):                 # Liberty, and who's with her
            x = 256 + (k - 5) * 17
            d.ellipse((x - 3, 93 - tall, x + 3, 99 - tall), 1); d.polygon([(x - 2, 98 - tall), (x + 2, 98 - tall), (x + 5, 93), (x - 5, 93)], 1)
        for k in range(6):                                  # the steps
            d.rectangle((130 - k * 6, 206 + k * 5, 382 + k * 6, 211 + k * 5), 1, 0)
        for x in (78, 398):                                 # two people in marble, who've been there since 1935
            d.rectangle((x, 212, x + 36, GROUND), 1, 0); d.rectangle((x + 8, 196, x + 28, 212), 1, 0)
            d.polygon([(x + 9, 211), (x + 11, 184), (x + 25, 184), (x + 27, 211)], 1, 0); d.ellipse((x + 13, 172, x + 23, 184), 1, 0)
        d.line((5, GROUND, 504, GROUND), 0)
    return f


@functools.lru_cache(None)
def _flag():
    return np.kron(flags.flag("US"), np.ones((1, 1), bool))


def flying(f, x, y, t):
    """The flag, on its pole."""
    old = _flag()
    with pen(f) as d:
        d.rectangle((x - 3, y - 4, x, GROUND), 1, 0); d.ellipse((x - 5, y - 11, x + 2, y - 4), 1, 0)
    for k in range(old.shape[1]):
        dy = round(3.2 * np.sin(k / 8 - t * 6) * min(k / 18, 1))
        f[y + dy:y + dy + old.shape[0], x + 1 + k] = old[:, k]


def walker(d, x, y, t, tall=20):
    """Somebody on the steps, with a briefcase."""
    s, leg = tall / 20, 4 * np.sin(t * 7)
    d.ellipse((x - 3 * s, y - 20 * s, x + 3 * s, y - 14 * s), 0)
    d.line((x, y - 14 * s, x, y - 7 * s), 0, 5); d.line((x, y - 8 * s, x + leg, y), 0, 2); d.line((x, y - 8 * s, x - leg, y), 0, 2)
    d.rectangle((x + 4, y - 8 * s, x + 10, y - 4 * s), 0)


def gavel(f, up, x=256, y=214):
    """A gavel over its block, `up` radians from having hit it."""
    turn = lambda pts: [(x + 150 + (px - 150) * np.cos(up) - py * -np.sin(up) * -1, y - 22 + py * np.cos(up) + (px - 150) * np.sin(up)) for px, py in pts]
    fill(f, shape((x - 78, y + 14, x + 78, y + 34), "ellipse"), .25, 0)
    fill(f, shape((x - 78, y + 4, x + 78, y + 24), "rectangle"), .25)
    fill(f, shape((x - 78, y - 6, x + 78, y + 14), "ellipse"), .75, 0)
    for pts, gray in (([(18, -9), (210, -7), (222, -10), (222, 10), (210, 7), (18, 9)], .5), ([(-34, -66), (34, -66), (34, 24), (-34, 24)], .38),
                      ([(-40, -78), (40, -78), (40, -60), (-40, -60)], .75), ([(-40, 10), (40, 10), (40, 28), (-40, 28)], .75), ([(-36, -36), (36, -36), (36, -18), (-36, -18)], 1.)):
        fill(f, shape(turn(pts)), gray, 0)


class Scotus(Slides):
    name, fps = "scotus", FPS
    uses = needs = "scotus",
    short, turns, short_for = (0,), True, 21               # the building, and then one of the others, each in its turn
    box, enter, title = None, "iris", "Supreme Court"
    loading = "All rise\u2026", art.bigger(icons.GAVEL)

    def __init__(self, sample=False, when=None):
        d, self.time, _ = feeds.facts("scotus", sample, when)
        self.term, self.waiting, self.bench, self.next = d["term"], d["waiting"], d["bench"], d["coming"][0]["date"] if d["coming"] else None
        self.today = dt.date.fromtimestamp(when or self.time)
        new = [c for c in d["granted"] if c["question"]][:NEW]
        self.new, self.pages, self.din = new, {}, effects.Din()
        what = [("court", None, 9, self._court)]
        what += [("case", c, EACH, self._case) for c in d["coming"][:CASES]]
        what += [("decided", c, EACH, self._decided) for c in d["decided"][:DECIDED]]
        what += [("new", c, 6, self._new) for c in new]
        what += [("news", c, 6, self._news) for c in d["news"][:SAID]]
        self.what = what
        self.lay_out([(lambda t, c=c, draw=draw: draw(c, t), long) for _, c, long, draw in what])

    # -- the building -----------------------------------------------------------

    def _court(self, _, t):
        f = court().copy()
        flying(f, 60, 62, t)
        with pen(f) as d:
            for k, (start, pace) in enumerate(((150, 11), (330, -9), (226, 7))):
                x = start + pace * (t % 12)
                walker(d, x, GROUND - 2 - 5 * k, t + k)
            if self.next is None:
                line, under = "In recess", "The next term starts in October" if self.today.month in (6, 7, 8, 9) else "No arguments on the calendar"
            else:
                left = (dt.date.fromisoformat(self.next) - self.today).days
                line, under = day(self.next), "The court sits today" if left == 0 else "The court sits tomorrow" if left == 1 else "The next cases are heard on"
            if self.waiting and t % 9 > 6:
                line, under = f"{self.waiting} case{'s' * (self.waiting != 1)}", "heard, and waiting for a decision"
                large(d, 256, 252, line, 480, (48,), 0, .5, style="bold"); words(d, 256, 302, under, font(24, "New York"), 0, .5)
            else:
                words(d, 256, 254, under, font(24, "New York"), 0, .5); large(d, 256, 282, line, 480, (48, 36), 0, .5, style="bold")
        return f

    def _bench(self, t):
        """All nine, and one at a time who they are."""
        n = len(self.bench)
        seats = [s for s in SEATS if s < n]
        up = int(t // 3) % n
        f = window("The Bench")
        inside = shape((5, 43, 504, 232), "rectangle")
        fill(f, inside, .25)
        for k in range(9):                                  # curtains
            f[shape([(5 + k * 62, 43), (5 + k * 62 + 5, 43), (5 + k * 62 + 5, 180), (5 + k * 62, 180)]) & inside] = pattern(.6)[shape([(5 + k * 62, 43), (5 + k * 62 + 5, 43), (5 + k * 62 + 5, 180), (5 + k * 62, 180)]) & inside]
        with pen(f) as d:
            for k, s in enumerate(seats):
                x, y = 256 + (k - (n - 1) / 2) * 53, 170 - 16 * (s == up)
                d.rounded_rectangle((x - 21, 92, x + 21, 180), 9, 0, 1)                         # a chair
                d.polygon([(x - 23, 182), (x - 19, y - 26), (x - 8, y - 34), (x + 8, y - 34), (x + 19, y - 26), (x + 23, 182)], 0, 1)
                d.polygon([(x - 6, y - 34), (x + 6, y - 34), (x, y - 22)], 1)
                d.ellipse((x - 11, y - 62, x + 11, y - 34), 1, 0)
                if s == up:
                    d.polygon([(x - 9, 66), (x + 9, 66), (x, 80)], 1, 0)
        fill(f, shape((5, 176, 504, 232), "rectangle"), .5)
        with pen(f) as d:
            d.rectangle((5, 172, 504, 180), 1, 0)
            for k in range(9):
                d.rectangle((14 + k * 55, 188, 58 + k * 55, 226), None, 0)
            d.line((5, 232, 504, 232), 0)
            j = self.bench[up]
            large(d, 256, 236, f"{'Chief ' * j['chief']}Justice {j['name']}", 484, (48, 36), 0, .5, style="bold")
            words(d, 256, 292, f"Since {j['since']}" + f", named by {j['by']}" * bool(j["by"]), font(24, "New York"), 0, .5)
        return f

    # -- a case -----------------------------------------------------------------

    def _case(self, c, t):
        return self._scales(c, t) if t < WEIGH and all(sides(c["name"])) else self._question(c)

    @staticmethod
    def _party(d, x, foot, name):
        """A name, as a weight that sits on a pan."""
        for size in (36, 24, 18):
            f = font(size, "New York", "bold")
            rows = wrapped(name, f, 212)
            if len(rows) * f.line <= 92 and all(f.getlength(r) <= 212 for r in rows):
                break
        rows = rows[:92 // f.line]
        wide, tall = max(f.getlength(r) for r in rows) / 2 + 10, len(rows) * f.line + 8
        d.rectangle((x - wide + 3, foot - tall + 3, x + wide + 3, foot), 0); d.rectangle((x - wide, foot - tall, x + wide, foot), 1, 0, 2)
        for k, r in enumerate(rows):
            words(d, x, foot - tall + 4 + k * f.line, r, f, 0, .5)

    def _scales(self, c, t):
        f = window("Docket")
        tip = .13 * np.sin(t * 1.9) * (1 - .1 * t)          # they're not going to say
        with pen(f) as d:
            words(d, 256, 46, day(c["date"]), font(36, "New York", "bold"), 0, .5)
            d.polygon([(250, 112), (262, 112), (266, 304), (246, 304)], 0); d.ellipse((247, 92, 265, 110), 0)
            d.polygon([(196, 328), (210, 312), (240, 304), (272, 304), (302, 312), (316, 328)], 0)
            ends = [(256 + s * 122 * np.cos(tip), 118 + s * 122 * np.sin(tip)) for s in (-1, 1)]
            d.line((*ends[0], *ends[1]), 0, 7); d.ellipse((248, 110, 264, 126), 1, 0, 2)
            for (x, y), name in zip(ends, sides(c["name"])):
                foot = y + 152
                d.line((x, y, x - 104, foot), 0, 2); d.line((x, y, x + 104, foot), 0, 2)
                d.chord((x - 112, foot - 20, x + 112, foot + 24), 0, 180, 0)
                self._party(d, x, foot + 1, name)
        return f

    @staticmethod
    def _sheet(f, date):
        """A leaf of the desk calendar."""
        on = dt.date.fromisoformat(date)
        with pen(f) as d:
            for k in (6, 3, 0):
                d.rectangle((LEFT + k, 52 + k, LEFT + 82 + k, 134 + k), 1, 0)
            d.rectangle((LEFT, 52, LEFT + 82, 78), 0); words(d, LEFT + 41, 53, f"{on:%b}", font(24, "Chicago"), 1, .5)
            words(d, LEFT + 41, 82, str(on.day), font(48, "New York", "bold"), 0, .5)

    def _text(self, f, title, body, top=146):
        """A case's name next to the calendar, and what it's about under them."""
        with pen(f) as d:
            for size in (36, 24):
                g = font(size, "New York", "bold")
                rows = wrapped(title, g, RIGHT - 118)
                if len(rows) * g.line <= 94:
                    break
            for k, r in enumerate(rows[:3]):
                words(d, 118, 50 + max(88 - len(rows) * g.line, 0) // 2 + k * g.line, r, g, 0)
            d.line((LEFT, top, RIGHT, top), 0, 2)
            g = font(24, "New York")
            fit = (FOOT - top - 8) // g.line
            paragraph(d, LEFT, top + 6, clause(sentences(body, 2, g, RIGHT - LEFT, fit), g, RIGHT - LEFT, fit), RIGHT - LEFT, FOOT - top - 8, (36, 24), 0)

    def _question(self, c):
        f = window("Docket")
        self._sheet(f, c["date"])
        self._text(f, c["name"], c["question"] or "The court will hear arguments in this case.")
        return f

    def _decided(self, c, t):
        self.din.follow(c["name"], t, [(h, "Gavel") for h in HITS])
        if t < BANG:
            f = window("Decided")
            up = min(abs(t - h) / .3 for h in HITS) if t < HITS[-1] else 0
            hit = any(0 <= t - h < .14 for h in HITS)
            gavel(f, .5 * min(up, 1) ** .7)
            f[:43] = window("Decided")[:43]                 # it's inside the window
            with pen(f) as d:
                if hit:
                    for a in np.radians((200, 215, 325, 340, 165, 15)):
                        d.line((256 + 100 * np.cos(a), 214 + 60 * np.sin(a), 256 + 150 * np.cos(a), 214 + 100 * np.sin(a)), 0, 5)
                large(d, 256, 276, day(c["date"]), 480, (48, 36), 0, .5, style="bold")
            return np.roll(f, 2, 0) if hit else f
        f = window("Decided")
        self._sheet(f, c["date"])
        self._text(f, c["name"], self._held(c), 146)
        return f

    @staticmethod
    def _held(c):
        """In plain English, once somebody's put it that way."""
        plain = c.get("question") or ""
        return plain if plain and not plain.startswith("Whether") else c["held"] or plain or "The court has decided this case."

    # -- what's new -------------------------------------------------------------

    def _new(self, c, t):
        """The cases it's just taken, as a folder's list, with one of them picked."""
        f = window("New Cases")
        g, one = font(24, "New York"), font(24, "New York", "bold")
        with pen(f) as d:
            y = 48
            for q in self.new:
                on = q is c
                if on:
                    d.rectangle((LEFT - 8, y - 1, RIGHT + 6, y + g.line - 1), 0)
                d.polygon([(LEFT, y + 4), (LEFT + 11, y + 4), (LEFT + 17, y + 10), (LEFT + 17, y + 24), (LEFT, y + 24)], 1, 0); d.line((LEFT + 11, y + 4, LEFT + 11, y + 10, LEFT + 17, y + 10), 0)
                large(d, LEFT + 26, y, q["name"], RIGHT - LEFT - 28, (24,), int(on), style="bold" if on else "")
                y += g.line
            y += 4
            d.line((LEFT, y, RIGHT, y), 0, 2)
            fit = (FOOT - y - 6) // g.line
            paragraph(d, LEFT, y + 5, clause(c["question"], g, RIGHT - LEFT, fit), RIGHT - LEFT, FOOT - y - 6, (24,), 0)
        return f

    def _news(self, c, t):
        f = macui.desktop(menus=("File", "Edit", "View", "Docket"))
        f[macui.MENU_H:] = pattern(.5)[macui.MENU_H:]
        x, y, w, h = 26, 52, 460, 262
        with pen(f) as d:
            macui.alert(d, w, h, x, y)
        art.stamp(f, art.bigger(icons.GAVEL), x + 20, y + 20)
        with pen(f) as d:
            words(d, x + 104, y + 20, "This week", font(24, "New York"), 0); words(d, x + 104, y + 48, "at the court", font(24, "New York"), 0)
            paragraph(d, x + 20, y + 92, c["title"], w - 40, 126, (36, 24), 0)
            macui.button(d, x + w - 84, y + h - 34, 60, "OK")
        return f

    # -- a click ----------------------------------------------------------------

    def more(self, n, age):
        kind, c, _, _ = self.what[n]
        if kind == "court":
            return self._bench(age) if self.bench else None
        if n not in self.pages:
            self.pages[n] = self._page(kind, c)
        return reader.show(self, self.pages[n], age)

    def _page(self, kind, c):
        if kind == "news":
            return Page("This week", c["title"], f"SCOTUSblog, {dt.date.fromtimestamp(c['time']):%B %-d}", [c["words"]] if c["words"] else [])
        if kind == "decided":
            by = "By the whole court" if c["all"] else f"Written by Justice {c['by']}" if c["by"] else "Decided"
            rows = [self._held(c)] + ["", "In the court\u2019s words:", c["held"]] * (self._held(c) != c["held"] and bool(c["held"]))
            under = f"{by}, {day(c['date'])}"
        else:
            under = f"No. {c['docket']}. " + ("To be heard" if kind == "case" else "Taken up") + f" {day(c['date'])}"
            rows = [c["question"]]
        return Page("The case", c["name"], under, rows + ["", *c["facts"].split("\n")] * bool(c["facts"]))
