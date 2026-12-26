"""The S&P 500, the Nasdaq and gold, the way a 1984 Mac would chart them: a big quote, how far it's come, and its shape in MacPaint patterns.

The mouse picks today, then three months, a year and ten years, and the wheel does the same, through all of them. Its click goes to
the next market, over the same stretch. The fill runs between the line and
where that stretch began: diagonal stripes above it, dots below. Drawn in black on white, then
swapped, because a white full screen would wear the tube."""
import datetime as dt
import numpy as np
from screen import W, H, font
import art
import feeds
import icons
import macui
from paint import large, pen, words

EACH = 6                                                    # seconds per view
DRAW = 1.2                                                  # seconds the line takes to draw itself
LEFT, RIGHT, TOP, FOOT = 0, W - 10, 134, 312                # the plot
BUTTONS = ((22, "Today"), (112, "3 Months"), (222, "1 Year"), (312, "10 Years"))      # the last only if we have them
BUTTON_Y = 322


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
        decade = [p for p in s["decade"] if p[0] < s["time"]] + [now]
        self.buttons = BUTTONS[:4 if len(decade) > 100 else 3]
        views = [self._view(0, day, s["before"], (s["opens"], s["closes"])), self._view(1, quarter, quarter[0][1], (quarter[0][0], now[0])),
                 self._view(2, year, year[0][1], (year[0][0], now[0]))]
        if len(self.buttons) > 3:
            views.append(self._view(3, decade, decade[0][1], (decade[0][0], now[0])))
        return views

    def _view(self, k, points, start, span):
        """(everything but the line and its fill, everything, how wide the line is, the buttons)"""
        s = self.s
        change = s["price"] - start
        percent = change / start * 100
        today = s["time"].date() == dt.datetime.now(s["time"].tzinfo).date()
        blank = np.ones((H, W), bool)
        with pen(blank) as d:
            words(d, 12, 0, self.label, font(36, "New York", "bold"), 0)
            words(d, W - 12, 0, ("today" if today else f"{s['time']:%A}", "in 3 months", "in a year", "in 10 years")[k] if s["live"] else "made up", font(36, "New York"), 0, 1)
            price = (self.money if s["price"] < 1000 else self.money.replace(".2f", ".0f")).format(s["price"])
            large(d, 12, 42, price, 270, (72, 60, 48), 0)
            how = f"{abs(percent):.1f}%" if abs(percent) < 100 else f"{abs(percent):,.0f}%"
            large(d, W - 12, 54, how, 170, (48, 36), 0, 1, "Chicago")
            wide = min(font(48).getlength(how), 170)
        if round(percent, 1):
            art.stamp(blank, art.cairo("+" if change > 0 else "[", 4), round(W - 12 - wide - 60), 60)
        values = [p[1] for p in points]
        lo, hi = min(values + [start]), max(values + [start])
        pad = max((hi - lo) * .06, .01)
        lo, hi = lo - pad, hi + pad
        px = lambda t: LEFT + min((t - span[0]) / (span[1] - span[0]), 1) * (RIGHT - LEFT)          # prices can come in after the bell
        py = lambda v: FOOT - (v - lo) / (hi - lo) * (FOOT - TOP)
        with pen(blank) as d:
            d.line((0, FOOT + 1, W, FOOT + 1), 0, 2)
            for n, (bx, label) in enumerate(self.buttons):
                macui.radio_button(d, bx, BUTTON_Y, label, n == k)
        # the line, and patterns between it and where it started
        xs = np.arange(LEFT, round(px(points[-1][0])) + 1)
        ys = np.interp(xs, [px(p[0]) for p in points], [py(v) for v in values])
        base = round(py(start))
        f = blank.copy()
        gy, gx = np.mgrid[0:H, 0:W]
        curve = np.full(W, float(base))
        curve[xs] = ys
        f[(gy > curve) & (gy < base) & ((gx + gy) % 6 < 2)] = False
        f[(gy < curve) & (gy > base) & (gy % 4 < 2) & ((gx + gy // 4 * 2) % 6 < 2)] = False
        f[base - 1:base + 1, LEFT:W] = np.arange(W - LEFT) % 14 >= 9               # dashes where it started
        with pen(f) as d:
            d.line([(int(a), round(b)) for a, b in zip(xs, ys)], 0, 4)
            ex, ey = int(xs[-1]), round(ys[-1])
            d.ellipse((ex - 8, ey - 8, ex + 8, ey + 8), 0, 1, 2)
        return ~blank, ~f, len(xs), self.buttons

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
            f[TOP - 4:FOOT, edge:] = blank[TOP - 4:FOOT, edge:]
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
