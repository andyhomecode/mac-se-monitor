"""What money's worth: a balloon for inflation now, a century of it, a dollar that shrinks, and things that have grown or shrunk since 1987, when this Mac came out.

The pictures are as large as the price is next to everything else's: a hamburger that went up twice as much as the rest is twice the size."""
import datetime as dt

import numpy as np
from PIL import Image, ImageDraw

import art
import feeds
import icons
import macui
from paint import fill, large, pen, shape, words
from screen import W, font

FPS, EACH, MOST = 15, 6, 6                                   # seconds a page stays, and how many things to show when nobody's choosing
MAIN = 14, 28, 484, 288
X, Y, WIDE = 14, 28 + macui.TITLE_H, 484
GROUND = 236                                                # what the things stand on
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


class Inflation:
    name, fps = "inflation", FPS
    short, turns = (0,), range(3, 9)                        # the rate, and some of the prices
    uses = needs = "inflation",
    nothing = "nobody knows what anything costs."
    box, enter, title = MAIN, "wipe", "Inflation"
    loading = "Counting the change\u2026", art.bigger(icons.BURGER)

    def __init__(self, sample=False, when=None):
        d = self.d = feeds.facts("inflation", sample)[0]
        self.desk = macui.desktop(("File", "Edit", "Prices", "Wages", "Complain"), open="inflation")
        macui.window(self.desk, *MAIN, "Inflation")
        self.pics, self.bill = pictures(), bill()
        self.things = [t for t in d["things"] if t["id"] in WHAT]
        self.pages = [(self._now, None), (self._century, None), (self._dollar, None)] + [(self._thing, t) for t in self.things]
        start = dt.date.today().toordinal() * MOST          # others every day
        self.tour = [0, 1, 2] + sorted({3 + (start + k) % len(self.things) for k in range(MOST)}) if self.things else [0, 1, 2]
        self.seconds = EACH * len(self.tour)
        self.frames = FPS * self.seconds

    def _now(self, f, _, t):
        d = self.d
        rate, before = d["rate_pct"], d.get("year_ago_pct")
        month = dt.date(2000, d["month"], 1).strftime("%B")
        push = t * 1.3 % 1                                  # the pump
        r = 34 + min(max(rate, 0), 12) * 5 * min(t / 3.5, 1) + 3 * np.sin(t * 8) * (t < 3.5)
        cx, cy = 372, 148
        fill(f, shape((cx - r, cy - r * 1.08, cx + r, cy + r * 1.08), "ellipse"), .82, 0)
        with pen(f) as p:
            large(p, X + 16, Y + 6, "Prices are up", 240, (24,), 0, style="bold")
            words(p, X + 14, Y + 34, f"{rate:g}%", font(72, "New York", "bold"), 0)
            words(p, X + 16, Y + 124, "in a year", font(24, "New York"), 0)
            words(p, X + 16, Y + 152, f"to {month}.", font(24, "New York"), 0)
            if before is not None:
                words(p, X + 16, Y + 196, f"A year ago: {before:g}%", font(24, "New York"), 0)
            p.ellipse((cx - r * .5, cy - r * .7, cx - r * .2, cy - r * .35), 1)
            p.polygon([(cx, cy + r * 1.08), (cx - 7, cy + r * 1.08 + 9), (cx + 7, cy + r * 1.08 + 9)], 0)
            p.line([(cx, cy + r * 1.08 + 8), (cx + 6, 262), (cx + 40, 290), (440, 292)], 0, 3)
            up = 18 * abs(push - .5) * 2 * (t < 3.5)
            p.rectangle((440, 262, 456, 298), 1, 0, 2); p.line((448, 262 - up, 448, 262), 0, 3); p.line((436, 262 - up, 460, 262 - up), 0, 5); p.rectangle((430, 298, 466, 303), 0)

    def _century(self, f, _, t):
        rates = self.d["rates"]
        x = lambda k: X + 20 + k * (WIDE - 40) / len(rates)
        foot, tall = 246, 5.6                               # where zero is, and pixels to a percent
        known = [k for k, (y, _) in enumerate(rates) if y in TIMES] + [len(rates) - 1]
        at = known[min(int(t / EACH * 1.02 * len(known)), len(known) - 1)]
        with pen(f) as p:
            for k, (year, rate) in enumerate(rates):
                p.rectangle((x(k), min(foot, foot - rate * tall), x(k) + 2, max(foot, foot - rate * tall)), 0)
            p.line((X + 12, foot, X + WIDE - 14, foot), 0)
            year, rate = rates[at]
            cx = x(at) + 1
            end = foot - rate * tall
            p.rectangle((cx - 5, min(foot, end) - 3, cx + 5, max(foot, end) + 3), 1, 0, 2)
            p.rectangle((cx - 1, min(foot, end), cx + 1, max(foot, end)), 0)
            right = cx < X + WIDE / 2
            tx, side = (X + WIDE - 16, 1) if right else (X + 16, 0)
            words(p, tx, Y + 4, year, font(48, "New York", "bold"), 0, side)
            words(p, tx, Y + 58, f"{rate:+g}%".replace("-", "\u2013"), font(36, "New York"), 0, side)
            words(p, tx, Y + 98, TIMES.get(year, "Right now"), font(24, "New York"), 0, side)

    def _dollar(self, f, _, t):
        d = self.d
        worth = 1 / d["times"]
        k = min(max((t - 1) / 2.5, 0), 1)
        size = 1 + (worth - 1) * k * k * (3 - 2 * k)
        pic = sized(self.bill, size)
        h, w = pic[0].shape
        art.stamp(f, pic, W // 2 - w // 2, 156 - h // 2)
        with pen(f) as p:
            words(p, W // 2, Y + 8, f"A dollar from {d['then']}", font(24, "New York", "bold"), 0, .5)
            words(p, W // 2, 232, f"buys {size * 100:.0f}\u00a2 worth now.", font(36, "New York", "bold"), 0, .5)
            words(p, W // 2, 278, f"What cost $1 costs {money(d['times'])}.", font(24, "New York"), 0, .5)

    def _thing(self, f, thing, t):
        k = min(max((t - .8) / 1.8, 0), 1)
        k = k * k * (3 - 2 * k)
        pic = self.pics[thing["id"]]
        most = min(158 / pic[0].shape[0], 230 / pic[0].shape[1])
        now = min(1 + (thing["against"] - 1) * k, most)
        for cx, p in ((X + 104, pic), (X + 348, sized(pic, now))):
            art.stamp(f, p, cx - p[0].shape[1] // 2, GROUND - p[0].shape[0])
        with pen(f) as d:
            words(d, W // 2, Y + 4, WHAT[thing["id"]], font(24, "New York", "bold"), 0, .5)
            d.line((X + 12, GROUND + 1, X + WIDE - 14, GROUND + 1), 0, 2)
            price = thing["was"] + (thing["now"] - thing["was"]) * k
            words(d, X + 104, GROUND + 2, f"{self.d['then']}: {money(thing['was'])}", font(24, "New York"), 0, .5)
            words(d, X + 348, GROUND + 2, f"{thing['year']}: {money(price)}", font(24, "New York", "bold"), 0, .5)
            words(d, W // 2, GROUND + 34, "In today\u2019s dollars" if thing["id"] == "macintosh" else verdict(thing["against"]), font(24, "New York"), 0, .5)

    def _draw(self, n, t):
        f = self.desk.copy()
        draw, what = self.pages[n]
        draw(f, what, t)
        return f

    def frame(self, i):
        k, i = divmod(i, FPS * EACH)
        return self._draw(self.tour[k % len(self.tour)], i / FPS)

    # -- by hand ----------------------------------------------------------------

    paged = flat = True

    def stops(self):
        return len(self.pages)

    def first_stop(self, i):
        return self.tour[i // (FPS * EACH) % len(self.tour)]

    def pick(self, n, opened, t, age):
        return self._draw(n, age if self.pages[n][0] != self._century else age % (EACH + 1))
