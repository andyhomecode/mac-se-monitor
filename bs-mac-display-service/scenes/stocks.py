"""The S&P 500, the Nasdaq and gold, the way a 1984 Mac would chart them: a big quote, radio buttons, MacPaint patterns.

The mouse picks today, then three months, a year and ten years, and the wheel does the same, through all of them. Its click goes to
the next market, over the same stretch. The fill runs between the line and
where that stretch began: diagonal stripes above it, dots below. Drawn in black on white, then
swapped, because a white full screen would wear the tube."""
import datetime as dt
import numpy as np
from PIL import Image, ImageDraw
from screen import W, H, font
import art
import feeds
import icons
import macui

EACH = 6                                                    # seconds per view
DRAW = 1.2                                                  # seconds the line takes to draw itself
LEFT, RIGHT, TOP, FOOT = 20, 456, 80, 302                  # the plot
BUTTONS = ((22, "Today"), (112, "3 Months"), (222, "1 Year"), (312, "10 Years"))      # the last only if we have them
BUTTON_Y = 322


def ticks(lo, hi, most=5):
    """Round numbers between lo and hi, no more than most of them."""
    step = next(s * 10 ** e for e in range(-2, 6) for s in (1, 2, 2.5, 5) if (hi - lo) / (s * 10 ** e) < most)
    return np.arange(np.ceil(lo / step), np.floor(hi / step) + 1) * step


class Stocks:
    name, fps = "stocks", 15
    seconds = EACH * len(BUTTONS)
    frames = fps * seconds
    paged = flat = True
    uses, needs = ("sp500", "nasdaq", "gold"), ("sp500",)
    box, enter = None, "wipe"
    title, splash = "Stocks", staticmethod(art.stocks_logo)
    label, money = "S&P 500", "{:,.2f}"
    others = ("nasdaq", "Nasdaq", "{:,.2f}"), ("gold", "Gold", "${:,.2f}")               # in the same app, if we have them

    def __init__(self, sample=False, when=None):
        self.markets = [self._market(sample, self.uses[0], self.label, self.money)]
        for name, label, money in self.others:
            if feeds.maybe(name, sample):
                try:
                    self.markets.append(self._market(sample, name, label, money))
                except (KeyError, ValueError, TypeError, IndexError) as e:         # the first will do
                    print(f"{name}: {type(e).__name__}: {e}", flush=True)
        self.all = [(m, k) for m, views in enumerate(self.markets) for k in range(len(views))]
        # By itself, all of the first one, then only today and the year of the others
        self.tour = [n for n, (m, k) in enumerate(self.all) if not m or k in (0, 2)]
        self.seconds = EACH * len(self.tour)
        self.frames = self.fps * self.seconds

    def _market(self, sample, name, label, money):
        """One market's views."""
        s = feeds.stocks(sample, name)
        self.s, self.label, self.money = s, label, money
        now = (s["time"], s["price"])
        self.extremes = lambda points: (min(min(p[2:], default=p[1]) for p in points), max(max(p[2:], default=p[1]) for p in points))
        low, high = self.extremes(s["day"] + [now])
        now += low, high                                    # today so far
        day = [p for p in s["day"] if p[0] < s["time"]] + [now]
        year = [p for p in s["year"] if p[0].date() < s["time"].date()] + [now]
        quarter = [p for p in year if p[0] >= s["time"] - dt.timedelta(days=92)]
        open_for = (s["closes"] - s["opens"]).total_seconds() / 3600
        hours = [(s["opens"].replace(minute=0) + dt.timedelta(hours=k)) for k in (range(1, 8) if open_for < 12 else range(3, 24, 3))]
        decade = [p for p in s["decade"] if p[0] < s["time"]] + [now]
        self.buttons = BUTTONS[:4 if len(decade) > 100 else 3]
        views = [
            self._view(0, day, s["before"], (s["opens"], s["closes"]), "last close",
                       [(t, f"{t:%-I}" if t.hour != 12 else "noon") for t in hours if t <= s["closes"]]),
            self._view(1, quarter, quarter[0][1], (quarter[0][0], now[0]), "3 months ago", self._months(quarter)),
            self._view(2, year, year[0][1], (year[0][0], now[0]), "a year ago", self._months(year))]
        if len(self.buttons) > 3:
            firsts = [b[0] for a, b in zip(decade, decade[1:]) if a[0].year != b[0].year]
            views.append(self._view(3, decade, decade[0][1], (decade[0][0], now[0]), "10 years ago", [(t, f"{t:%Y}") for t in firsts]))
        return views

    def _months(self, points):
        """The first trading day of each month, with its name."""
        firsts = [b[0] for a, b in zip(points, points[1:]) if a[0].month != b[0].month]
        return [(t, f"{t:%b}") for t in firsts]

    def _view(self, k, points, start, span, since, marks):
        """(everything but the line and its fill, everything)"""
        s = self.s
        small, chicago = font(9, "Geneva"), font(12)
        im = Image.new("1", (W, H), 1)
        d = ImageDraw.Draw(im)
        d.fontmode = "1"
        # the quote
        big = font(36, "New York", "bold")
        price = self.money.format(s["price"])
        d.text((LEFT, 4), self.label, 0, font(24, "New York", "bold"))
        d.text((LEFT, 30), price, 0, big)
        x = LEFT + int(d.textlength(price, big)) + 16
        change = s["price"] - start
        percent = change / start * 100
        f = np.array(im)
        if round(percent, 2):
            art.stamp(f, art.cairo("+" if change > 0 else "[", 2), x, 38)
        im = Image.fromarray(f)
        d = ImageDraw.Draw(im)
        d.fontmode = "1"
        d.text((x + 34, 28), f"{percent:+,.2f}%" if abs(percent) < 1000 else f"{percent:+,.0f}%", 0, font(24))
        d.text((x + 34, 56), f"{change:+,.2f} " + ("today" if s["time"].date() == dt.datetime.now(s["time"].tzinfo).date()
               else f"{s['time']:%A}" if k == 0 else "") if k == 0 else f"{change:+,.2f} in " + ("3 months", "a year", "10 years")[k - 1],
               0, chicago)
        values = [p[1] for p in points]
        low, high = self.extremes(points)
        for n, (label, value) in enumerate((("", "" if s["live"] else "made up"), ("High", f"{high:,.0f}" if high > 1000 else f"{high:,.2f}"), ("Low", f"{low:,.0f}" if low > 1000 else f"{low:,.2f}"),
                                            ("As of", f"{s['time']:%-I:%M %p}"))):
            d.text((410, 14 + n * 13), label, 0, small)
            d.text((496 - int(d.textlength(value, small)), 14 + n * 13), value, 0, small)
        for n, (bx, label) in enumerate(self.buttons):
            macui.radio_button(d, bx, BUTTON_Y, label, n == k)
        # axes
        lo, hi = min(values + [start]), max(values + [start])
        pad = max((hi - lo) * .06, .01)
        lo, hi = lo - pad, hi + pad
        px = lambda t: LEFT + min((t - span[0]) / (span[1] - span[0]), 1) * (RIGHT - LEFT)          # prices can come in after the bell
        py = lambda v: FOOT - (v - lo) / (hi - lo) * (FOOT - TOP)
        for v in ticks(lo, hi):
            y = round(py(v))
            d.point([(xx, y) for xx in range(LEFT, RIGHT, 4)], 0)
            d.text((RIGHT + 6, y - 6), f"{v:,.0f}" if v == round(v) else f"{v:,.1f}", 0, small)
        d.line((LEFT, FOOT, RIGHT, FOOT), 0)
        d.line((RIGHT, TOP, RIGHT, FOOT), 0)
        for t, label in marks:
            x = round(px(t))
            w = int(d.textlength(label, small))
            if LEFT + w // 2 <= x <= RIGHT - w // 2:
                d.line((x, FOOT, x, FOOT + 3), 0)
                d.text((x - w // 2, FOOT + 4), label, 0, small)
        blank = np.array(im)
        # the line, and patterns between it and where it started
        xs = np.arange(LEFT, round(px(points[-1][0])) + 1)
        ys = np.interp(xs, [px(p[0]) for p in points], [py(v) for v in values])
        base = round(py(start))
        f = blank.copy()
        gy, gx = np.mgrid[0:H, 0:W]
        curve = np.full(W, float(base))
        curve[xs] = ys
        f[(gy > curve) & (gy < base) & ((gx + gy) % 4 == 0)] = False
        f[(gy < curve) & (gy > base) & (gy % 4 == 0) & ((gx + gy // 2) % 4 == 0)] = False
        f[base, LEFT:RIGHT] = np.arange(RIGHT - LEFT) % 6 >= 4                  # dashes where it started
        im = Image.fromarray(f)
        d = ImageDraw.Draw(im)
        d.fontmode = "1"
        d.line([(int(a), round(b)) for a, b in zip(xs, ys)], 0, 2)
        ex, ey = int(xs[-1]), round(ys[-1])
        d.rectangle((ex - 4, ey - 4, ex + 4, ey + 4), 1)
        d.rectangle((ex - 3, ey - 3, ex + 3, ey + 3), 0)
        # name the dashed line, on whichever side of it the curve isn't
        w = int(d.textlength(since, small))
        best = None
        for x in (LEFT + 4, RIGHT - w - 8, (LEFT + RIGHT - w) // 2):
            for y in (base + 3, base - 14):
                if TOP - 4 <= y <= FOOT - 12:
                    near = curve[x - 2:x + w + 3]
                    ink = int(((near > y - 2) & (near < y + 13)).sum() + (~np.array(im)[y:y + 12, x:x + w]).sum() / 12)
                    if best is None or ink < best[0]:
                        best = ink, x, y
        _, x, y = best
        d.rectangle((x - 2, y, x + w + 1, y + 11), 1)
        d.text((x, y), since, 0, small)
        return ~blank, ~np.array(im), len(xs), self.buttons

    def frame(self, i):
        k, i = divmod(i, self.fps * EACH)
        return self._look(self.tour[k], i / self.fps, self.tour[(k + 1) % len(self.tour)])

    def stops(self):
        return len(self.all)

    def first_stop(self, i):
        return self.tour[i // (self.fps * EACH)]

    def jump(self, n):
        """The next market, over the same stretch of time."""
        m, k = self.all[n]
        m = (m + 1) % len(self.markets)
        return self.all.index((m, min(k, len(self.markets[m]) - 1)))

    def pick(self, n, opened, t, age):
        return self._look(n, min(age, EACH - 1.2))

    def _look(self, n, t, after=None):
        m, k = self.all[n]
        blank, full, wide, buttons = self.markets[m][k]
        to = self.all[after][1] if after is not None else k + 1
        f = full.copy()
        if t < DRAW:                                        # draw it from the left
            edge = LEFT + int(wide * t / DRAW)
            f[TOP - 4:FOOT, edge:RIGHT + 5] = blank[TOP - 4:FOOT, edge:RIGHT + 5]
        spot = lambda n: (buttons[n % len(buttons)][0] + 5, BUTTON_Y + 5)
        at = macui.glide(spot(k), spot(to), (t - (EACH - 1.2)) / .8)         # on its way to the next button
        art.stamp(f, art.POINTER, *at)
        return f


class Yen(Stocks):
    name = "yen"
    uses = needs = "yen",
    others = ()
    title, splash, label, money = "Yen", None, "Yen to $1", "{:,.2f}"
    loading = "Counting out the yen\u2026", art.bigger(icons.YEN)


class Bitcoin(Stocks):
    name = "bitcoin"
    uses = needs = "bitcoin",
    others = ()
    title, splash, label, money = "Bitcoin", None, "Bitcoin", "${:,.0f}"
    loading = "Doing pointless arithmetic\u2026", art.bigger(icons.COIN)
