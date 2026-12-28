"""Applications in Macro Econ (macro.py) about what money's worth: a century of inflation and a balloon that it blows up, a dollar that shrinks, and things that have grown or shrunk since 1987, when this Mac came out.
Each has a slider (tools.py): for the year, or for which thing.

The pictures are as large as the price is next to everything else's: a hamburger that went up twice as much as the rest is twice the size."""
import datetime as dt

import numpy as np
from PIL import Image, ImageDraw

import art
import icons
from paint import fill, large, pen, shape, words
from screen import font
from scenes.tools import DEEP, TOOL, App, slide, steps

EACH = 6                                                    # seconds that one thing stays
GROUND, HIGH, WIDE = 188, 140, 226                          # what the things stand on, and the most room there is for one
WHAT = dict(beef="A pound of hamburger", eggs="A dozen eggs", bread="A pound of bread", coffee="A pound of coffee", bananas="A pound of bananas", gas="A gallon of gas",
            power="A kilowatt-hour", car="$100 of new car", tv="$100 of television", college="$100 of college", rent="$100 of rent", doctor="$100 of doctor", toys="$100 of toys",
            flight="$100 of flying", house="A new house", subway="A subway ride", macintosh="This Macintosh")
TIMES = {1918: "The Great War", 1921: "Prices fall", 1932: "The Depression", 1946: "After the war", 1974: "The oil shock", 1979: "Lines for gas", 1987: "This Mac came out",
         2008: "The crash", 2021: "After the virus"}


def burger(shape, line):
    shape((2, 2, 45, 30), 1, "ellipse"); shape([(1, 16), (46, 16), (46, 24), (1, 24)])
    shape([(3, 20), (44, 20), (44, 26), (3, 26)], 0)
    line([(1, 18), (6, 21), (11, 17), (17, 21), (23, 17), (29, 21), (35, 17), (41, 21), (46, 18)], 1, 2)
    shape([(3, 28), (44, 28), (41, 36), (6, 36)])
    for x, y in ((14, 8), (22, 6), (31, 8), (18, 12), (27, 12)):
        line([(x, y), (x + 2, y)])


def bananas(shape, line):
    for dx, dy in ((8, 0), (4, 4), (0, 8)):                 # three, fanned out
        bend = lambda cx, cy, r, a, b: [(cx + dx + r * np.cos(np.radians(q)), cy + dy + r * np.sin(np.radians(q))) for q in np.linspace(a, b, 14)]
        shape(bend(12, 0, 24, 5, 125) + bend(10, -5, 20, 115, 15))
    shape([(34, 0), (41, 0), (41, 6), (30, 6)], 0)


def pump(shape, line):
    shape([(4, 4), (26, 4), (26, 40), (4, 40)]); shape([(1, 40), (29, 40), (29, 43), (1, 43)], 0)
    shape([(8, 8), (22, 8), (22, 18), (8, 18)], 0); line([(26, 22), (32, 22), (32, 34), (37, 34), (37, 12), (32, 7)], 0, 2)
    line([(11, 13), (19, 13)], 1, 2); line([(8, 24), (22, 24)]); line([(8, 28), (22, 28)])


def loaf(shape, line):
    shape([(4, 14), (44, 14), (44, 32), (4, 32)]); shape((1, 4, 24, 18), 1, "ellipse"); shape((22, 4, 47, 18), 1, "ellipse"); shape((12, 3, 36, 18), 1, "ellipse")
    shape([(5, 13), (43, 13), (43, 20), (5, 20)], 1); line([(5, 13), (43, 13)], 1, 2)
    for x in (14, 24, 34):
        line([(x, 9), (x - 4, 17)])


def token(shape, line):
    shape((1, 1, 36, 36), 1, "ellipse"); shape((5, 5, 32, 32), 1, "ellipse")
    line([(12, 13), (12, 24), (18, 13), (18, 24)], 0, 2); line([(24, 13), (21, 18), (21, 24)], 0, 2); line([(24, 13), (27, 18)], 0, 2)


def bill():
    """A dollar, more or less."""
    im = Image.new("1", (300, 128), 1)
    d = ImageDraw.Draw(im)
    d.fontmode = "1"
    d.rectangle((0, 0, 299, 127), 1, 0, 2); d.rectangle((8, 8, 291, 119), 1, 0, 3); d.rectangle((13, 13, 286, 114), None, 0)
    for x, y in ((20, 18), (256, 18), (20, 76), (256, 76)):
        d.text((x, y), "1", 0, font(36, "New York", "bold"))
    d.ellipse((104, 18, 196, 110), 1, 0, 3)
    words(d, 60, 56, "ONE", font(18, "New York", "bold"), 0); words(d, 240, 56, "ONE", font(18, "New York", "bold"), 0, 1)
    f = np.array(im)
    pic = art.original("mac")
    art.stamp(f, art.bigger(pic), 150 - pic[0].shape[1], 64 - pic[0].shape[0])
    return f, np.ones_like(f)


def pictures():
    c = art.cairo
    made = lambda w, h, paint: art._draw(w, h, paint)
    out = dict(beef=made(48, 38, burger), eggs=c("`"), bread=made(48, 34, loaf), coffee=c("\\"), bananas=made(46, 34, bananas), gas=made(40, 45, pump), power=c("?"),
               car=c("\u00c5"), tv=c("D"), college=icons.TEMPLE, rent=c("f"), doctor=c("x"), toys=c("~"), flight=art.JET, house=c("%"), subway=made(38, 38, token), macintosh=art.original("mac"))
    return {k: art.bigger(p, max(min(round(70 / p[0].shape[0]), 130 // p[0].shape[1]), 1)) for k, p in out.items()}


def sized(pic, times):
    """A picture larger or smaller. Lines stay when it's small."""
    ink, mask = pic
    h, w = (max(round(n * times), 4) for n in ink.shape)
    if times >= 1:
        r, c = (np.arange(n) * m // n for n, m in ((h, ink.shape[0]), (w, ink.shape[1])))
        return ink[np.ix_(r, c)], mask[np.ix_(r, c)]
    if h < 9:                                               # a speck
        return np.zeros((h, w), bool), np.ones((h, w), bool)
    small = lambda a: np.asarray(Image.fromarray(a.astype(np.uint8) * 255).resize((w, h), Image.BOX), float) / 255
    dark, solid = small(mask & ~ink), small(mask)
    return ~(dark > .42 - .2 * times), solid > .4


def money(v):
    return f"${v:,.0f}" if v >= 100 else f"{v * 100:.0f}\u00a2" if v < 1 else f"${v:,.2f}"


def verdict(against):
    more = round(abs(against - 1) * 100)
    if against < .02:
        return "Practically free, after inflation"
    return "Kept up with inflation" if more < 8 else f"{more}% dearer, after inflation" if against > 1 else f"{more}% cheaper, after inflation"


class Century(App):
    """Every year's inflation, and a balloon as big as it was. In the years when prices fell, it lies on the floor."""
    kind, always, menus, room = "prices", False, ("File", "Edit", "Inflate", "Deflate", "Pop"), 116
    CHART, BALLOON = (4, 24, 366, 242), (376, 24, 130, 242)
    windows, tool = ((CHART, "A Century of Inflation"), (BALLOON, "Balloon")), (TOOL, "Year")
    ZERO, TALL, DWELL = 212, 4.5, 1.25                      # where nothing is, dots to a percent, and seconds at each year worth a stop

    def __init__(self, d):
        self.d, self.rates = d, d["rates"]
        self.many = len(self.rates)
        self.stops = sorted({k for k, (y, _) in enumerate(self.rates) if y in TIMES} | {self.many - 1})
        self.seconds = self.DWELL * len(self.stops) + 1
        self.ready()

    def auto(self, t):
        return steps(t, self.stops, self.DWELL, False)

    def says(self, n):
        return str(self.rates[n][0])

    def draw(self, f, at, t, age):
        x, y, w, _ = self.CHART
        n, step = round(at), (w - 24) / self.many
        year, rate = self.rates[n]
        end = lambda r: self.ZERO - min(r, 21) * self.TALL
        with pen(f) as d:
            for k, (_, r) in enumerate(self.rates):
                d.rectangle((x + 12 + k * step, min(self.ZERO, end(r)), x + 13 + k * step, max(self.ZERO, end(r))), 0)
            d.line((x + 8, self.ZERO, x + w - 10, self.ZERO), 0)
            cx = x + 12 + at * step
            d.rectangle((cx - 4, min(self.ZERO, end(rate)) - 3, cx + 5, max(self.ZERO, end(rate)) + 3), 1, 0, 2)
            d.rectangle((cx, min(self.ZERO, end(rate)), cx + 1, max(self.ZERO, end(rate))), 0)
            words(d, x + w - 14, y + 20, f"{rate:+.1f}%".replace("-", "\u2013"), font(48, "New York", "bold"), 0, 1)
            note = f"The year to {dt.date(2000, self.d['month'], 1):%B}" if n == self.many - 1 else TIMES.get(year) or ("Prices rise" if rate > 0 else "Prices fall" if rate else "No change")
            large(d, x + w - 14, y + 76, note, w - 50, (24, 18), 0, 1)
        self._balloon(f, float(np.interp(at, range(self.many), [r for _, r in self.rates])), t)

    def _balloon(self, f, rate, t):
        x, y, w, h = self.BALLOON
        cx, floor = x + w // 2, y + h - 6
        r = min(13 + 10.5 * max(rate, 0) ** .5, 58)
        full = min(max(rate + 1, 0), 1)                     # it needs some air to get off the floor
        cy = floor - r - 6 - full * (floor - y - 34 - 2 * r) + 3 * np.sin(t * 2) * full
        bx = cx + 3 * np.sin(t * 1.3) * full
        fill(f, shape((bx - r, cy - r * 1.08, bx + r, cy + r * 1.08), "ellipse"), .82, 0)
        with pen(f) as d:
            d.ellipse((bx - r * .5, cy - r * .7, bx - r * .2, cy - r * .35), 1)
            knot = cy + r * 1.08
            d.polygon([(bx, knot - 1), (bx - 5, knot + 6), (bx + 5, knot + 6)], 0)
            if floor - knot > 12:
                d.line([(bx, knot + 6), (bx + 4 * np.sin(t * 2), (knot + floor) / 2), (cx, floor)], 0, 2)


class Dollar(App):
    """A dollar from 1987, and how much of it's left. Its size is what it buys."""
    kind, always, menus, seconds, room = "things", False, ("File", "Edit", "Earn", "Spend", "Sigh"), 9, 116
    BILL, COSTS = (4, 24, 326, 242), (336, 24, 170, 242)
    windows, tool = ((BILL, "One Dollar"), (COSTS, "The Same Thing")), (TOOL, "Year")

    def __init__(self, d):
        self.d, self.bill = d, bill()
        level, levels = 1., [1.]
        for year, rate in d["rates"]:
            if year > d["then"]:
                level *= 1 + rate / 100
                levels.append(level)
        # Those go from one December to the next, and what it's all come to is since the middle of 1987. So the difference is what was left of that year
        self.levels = [1., *(v * d["times"] / level for v in levels[1:])]
        self.many = len(self.levels)
        self.ready()

    def auto(self, t):
        return slide(t, self.many - 1, 4.5, 1.5)

    def says(self, n):
        return str(self.d["then"] + n)

    def draw(self, f, at, t, age):
        level = float(np.interp(at, range(self.many), self.levels))
        pic = sized(self.bill, 1 / level)
        h, w = pic[0].shape
        x, y, wide, _ = self.BILL
        art.stamp(f, pic, x + wide // 2 - w // 2, y + 118 - h // 2)
        with pen(f) as d:
            words(d, x + wide // 2, y + 22, f"A dollar from {self.d['then']}", font(24, "New York"), 0, .5)
            words(d, x + wide // 2, y + 182, f"buys {money(1 / level) if level > 1.004 else '$1'}", font(48, "New York", "bold"), 0, .5)
            x, y, wide, _ = self.COSTS
            words(d, x + wide // 2, y + 50, "What cost $1", font(24, "New York"), 0, .5)
            words(d, x + wide // 2, y + 80, "costs", font(24, "New York"), 0, .5)
            large(d, x + wide // 2, y + 122, money(level), wide - 10, (48, 36), 0, .5, style="bold")


class Things(App):
    """What things cost in 1987 and now, side by side, as large as their prices. The slider's for which thing."""
    kind, menus, room = "things", ("File", "Edit", "Prices", "Wages", "Complain"), 296
    THEN, NOW = (4, 24, 248, 208), (258, 24, 248, 208)
    tool, sizes, big = (DEEP, "Shopping"), (24,), False

    def __init__(self, d):
        self.d, self.pics = d, pictures()
        self.things = [t for t in d["things"] if t["id"] in WHAT]
        self.many, self.first = len(self.things), 0
        self.windows = (self.THEN, str(d["then"])), (self.NOW, "Now")
        self.shows(2, 0)
        self.ready()

    def shows(self, many, first):
        """How many of them are in the tour, and where that begins. If it's on for longer, it goes on to the others."""
        self.seconds, self.first = EACH * min(many, self.many), first % max(self.many, 1)

    def auto(self, t):
        return steps(t, [(self.first + k) % self.many for k in range(self.many)], EACH)

    def says(self, n):
        return WHAT[self.things[n]["id"]]

    def under(self, n):
        thing = self.things[n]
        return "In today\u2019s dollars" if thing["id"] == "macintosh" else verdict(thing["against"])

    def draw(self, f, at, t, age):
        thing = self.things[round(at)]
        k = min(max((age - .8) / 1.8, 0), 1) if at == round(at) else 0
        k = k * k * (3 - 2 * k)
        pic = self.pics[thing["id"]]
        most = min(HIGH / pic[0].shape[0], WIDE / pic[0].shape[1])
        now = min(1 + (thing["against"] - 1) * k, most)
        price = thing["was"] + (thing["now"] - thing["was"]) * k
        says = f"{self.d['then']}: {money(thing['was'])}", f"{thing['year']}: {money(price)}"
        size = next((s for s in (36, 24) if max(font(s, "New York").getlength(f"{y}: {money(v)}") for y, v in ((self.d["then"], thing["was"]), (thing["year"], thing["now"]))) <= WIDE + 10), 24)
        with pen(f) as d:
            for (x, y, w, _), text in zip((self.THEN, self.NOW), says):
                d.line((x + 10, GROUND, x + w - 12, GROUND), 0, 2)
                words(d, x + w // 2, GROUND + (2 if size == 36 else 8), text, font(size, "New York"), 0, .5)
        for (x, _, w, _), p in zip((self.THEN, self.NOW), (sized(pic, min(1, most)), sized(pic, now))):
            art.stamp(f, p, x + w // 2 - p[0].shape[1] // 2, GROUND - 1 - p[0].shape[0])


def apps(d):
    return [Century(d), Dollar(d), *([Things(d)] if any(t["id"] in WHAT for t in d["things"]) else [])]
