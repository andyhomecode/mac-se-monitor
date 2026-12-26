"""The S&P 500, the Nasdaq, gold and the VIX, the way a 1984 Mac would chart them: a big quote, how far it's come, and its shape in MacPaint patterns.

The mouse picks today, then three months, a year and ten years, and the wheel does the same, through all of them. Its click goes to
the next market, over the same stretch. The fill runs between the line and
where that stretch began: diagonal stripes above it, dots below. Drawn in black on white, then
swapped, because a white full screen would wear the tube.

The VIX is how much Wall Street's paying for insurance against itself, so it has a page of its own first: a meter, and how everybody seems, in two words
that nobody uses (moods.py)."""
import datetime as dt
import time

import numpy as np
from screen import W, H, font
import art
import feeds
import icons
import macui
import moods
from paint import black, large, pattern, pen, words

EACH = 6                                                    # seconds per view
DRAW = 1.2                                                  # seconds the line takes to draw itself
LEFT, RIGHT, TOP, FOOT = 0, W - 10, 134, 312                # the plot
BUTTONS = ((22, "Today"), (112, "3 Months"), (222, "1 Year"), (312, "10 Years"))      # the last only if we have them
BUTTON_Y = 322
MOOD = -1                                                   # instead of a stretch of time: the meter


class Stocks:
    name, fps = "stocks", 15
    # What's most important: how each one is today. For one by itself, today and the year
    short = property(lambda self: [k for k, n in enumerate(self.tour) if self.all[n][1] in (0, MOOD)] + [2] * (len(self.markets) == 1))
    seconds = EACH * len(BUTTONS)
    frames = fps * seconds
    paged = flat = True
    uses, needs = ("sp500", "nasdaq", "gold", "vix"), ("sp500",)
    box, enter = None, "wipe"
    title, splash = "Stocks", staticmethod(art.stocks_logo)
    label, money = "S&P 500", "{:,.2f}"
    others = ("nasdaq", "Nasdaq", "{:,.2f}"), ("gold", "Gold", "${:,.2f}"), ("vix", "VIX", "{:,.2f}")               # in the same app, if we have them

    def __init__(self, sample=False, when=None):
        self.markets, self.names = [self._market(sample, self.uses[0], self.label, self.money)], [self.uses[0]]
        for name, label, money in self.others:
            if feeds.maybe(name, sample):
                try:
                    self.markets.append(self._market(sample, name, label, money))
                    self.names.append(name)
                except (KeyError, ValueError, TypeError, IndexError) as e:         # the first will do
                    print(f"{name}: {type(e).__name__}: {e}", flush=True)
        self.fear = {}                                      # {which market: the VIX's own numbers}
        for m, views in enumerate(self.markets):
            if self.names[m] == "vix":
                self.fear[m] = self.s
        self.all = [(m, k) for m, views in enumerate(self.markets) for k in [MOOD] * (m in self.fear) + list(range(len(views)))]
        # By itself, all of the first one, then only today and the year of the others. The VIX's mood, and its year
        self.tour = [n for n, (m, k) in enumerate(self.all) if not m or k in ((MOOD, 2) if m in self.fear else (0, 2))]
        self.mood = moods.pick(self.s["price"], time.time() // 3600) if self.fear else None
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
        return self.all.index((m, MOOD if m in self.fear and k < 1 else min(max(k, 0), len(self.markets[m]) - 1)))

    def pick(self, n, opened, t, age):
        return self._look(n, min(age, EACH - 1.2))

    def _look(self, n, t, after=None):
        m, k = self.all[n]
        if k == MOOD:
            return self._meter(t)
        blank, full, wide, buttons = self.markets[m][k]
        to = max(self.all[after][1], 0) if after is not None else k + 1
        f = full.copy()
        if t < DRAW:                                        # draw it from the left
            edge = LEFT + int(wide * t / DRAW)
            f[TOP - 4:FOOT, edge:] = blank[TOP - 4:FOOT, edge:]
        spot = lambda n: (buttons[n % len(buttons)][0] + 5, BUTTON_Y + 5)
        at = macui.glide(spot(k), spot(to), (t - (EACH - 1.2)) / .8)         # on its way to the next button
        art.stamp(f, art.POINTER, *at)
        return f

    # -- how frightened everybody is ----------------------------------------------

    def _meter(self, t):
        """A needle on a dial, from asleep to panic, that shivers more the higher it is."""
        s = self.fear[self.names.index("vix")]
        f, cx, cy, r = black(), W // 2, 190, 168
        level = lambda v: min(max((v - 8) / 42, 0), 1) ** .75                # 8 to 50, with the usual part spread out
        at = lambda k, far: (cx - far * np.cos(k * np.pi), cy - far * np.sin(k * np.pi))
        gy, gx = np.mgrid[0:H, 0:W]
        far, turn = np.hypot(gx - cx, gy - cy), 1 - np.arctan2(cy - gy, gx - cx) / np.pi
        for a, b, look in zip((0, .17, .34, .5, .67, .84), (.17, .34, .5, .67, .84, 1), (.08, .2, .35, .55, .8, 1.)):
            where = (far > r - 34) & (far < r) & (turn >= a) & (turn < b) & (gy < cy)
            f[where] = pattern(look)[where]
        k = level(s["before"]) + (level(s["price"]) - level(s["before"])) * min(t / .9, 1)               # from yesterday's
        shiver = (.004 + .03 * k * k) * (np.sin(t * 21) + np.sin(t * 34)) / 2
        with pen(f) as d:
            for q in np.linspace(0, 1, 7):
                d.line([at(q, r - 34), at(q, r + 5)], 1, 3)
            d.arc((cx - r, cy - r, cx + r, cy + r), 180, 360, 1, 3)
            words(d, 8, cy - 28, "Calm", font(24, "New York", "bold")); words(d, W - 6, cy - 28, "Panic", font(24, "New York", "bold"), 1, 1)
            tip = k + shiver
            d.line([at(tip, 0), at(tip, r - 12)], 0, 15)
            side = [at(tip + .5, 7), at(tip, r - 14), at(tip - .5, 7)]
            d.polygon(side, 1); d.ellipse((cx - 15, cy - 15, cx + 15, cy + 15), 1, 0, 2)
            words(d, cx - 28, cy - 78, f"{s['price']:.1f}", font(36, "New York", "bold"), 1, 1) if k > .5 else words(d, cx + 28, cy - 78, f"{s['price']:.1f}", font(36, "New York", "bold"))
            words(d, 8, 4, "VIX", font(36, "New York", "bold"))
            words(d, cx, 210, "Wall Street is", font(24, "New York"), 1, .5)
            both = [m for m in (60, 48, 36) if max(font(m, "New York", "bold").getlength(w) for w in self.mood) < W - 12][:1] or [24]
            big = font(48 if both[0] == 60 else both[0], "New York", "bold")
            y = 238
            for w in self.mood:
                words(d, cx, y, w, big, 1, .5)
                y += big.line - 8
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
