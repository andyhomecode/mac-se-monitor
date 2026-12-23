"""The S&P 500 the way a 1984 Mac would chart it: a big quote, radio buttons, MacPaint patterns.

The mouse picks today, then three months, then a year. The fill runs between the line and
where that stretch began: diagonal stripes above it, dots below."""
import datetime as dt
import numpy as np
from PIL import Image, ImageDraw
from screen import W, H, font
import art
import feeds
import macui

EACH = 6                                                    # seconds per view
DRAW = 1.2                                                  # seconds the line takes to draw itself
LEFT, RIGHT, TOP, FOOT = 20, 448, 112, 298                  # the plot
BUTTONS = ((22, "Today"), (112, "3 Months"), (222, "1 Year"))
BUTTON_Y = 317


def ticks(lo, hi, most=5):
    """Round numbers between lo and hi, no more than most of them."""
    step = next(s * 10 ** e for e in range(-2, 6) for s in (1, 2, 2.5, 5) if (hi - lo) / (s * 10 ** e) < most)
    return np.arange(np.ceil(lo / step), np.floor(hi / step) + 1) * step


class Stocks:
    name, fps = "stocks", 15
    frames = fps * EACH * len(BUTTONS)
    box = 6, 24, W - 14, H - 30

    def __init__(self, sample=False, when=None):
        self.s = s = feeds.stocks(sample)
        desk = macui.desktop(("File", "Edit", "Gallery", "Chart", "Format"), open="stocks")
        macui.window(desk, *self.box, "Standard & Poor\u2019s 500" + ("" if s["live"] else " (made-up numbers)"))
        self.desk = desk
        now = (s["time"], s["price"])
        self.extremes = lambda points: (min(min(p[2:], default=p[1]) for p in points), max(max(p[2:], default=p[1]) for p in points))
        low, high = self.extremes(s["day"] + [now])
        now += low, high                                    # today so far
        day = [p for p in s["day"] if p[0] < s["time"]] + [now]
        year = [p for p in s["year"] if p[0].date() < s["time"].date()] + [now]
        quarter = [p for p in year if p[0] >= s["time"] - dt.timedelta(days=92)]
        hours = [(s["opens"].replace(minute=0) + dt.timedelta(hours=k)) for k in range(1, 8)]
        self.views = [
            self._view(0, day, s["before"], (s["opens"], s["closes"]), "last close",
                       [(t, f"{t:%-I}" if t.hour != 12 else "noon") for t in hours if t <= s["closes"]]),
            self._view(1, quarter, quarter[0][1], (quarter[0][0], now[0]), "3 months ago", self._months(quarter)),
            self._view(2, year, year[0][1], (year[0][0], now[0]), "a year ago", self._months(year))]

    def _months(self, points):
        """The first trading day of each month, with its name."""
        firsts = [b[0] for a, b in zip(points, points[1:]) if a[0].month != b[0].month]
        return [(t, f"{t:%b}") for t in firsts]

    def _view(self, k, points, start, span, since, marks):
        """(everything but the line and its fill, everything)"""
        s = self.s
        small, chicago = font(9, "Geneva"), font(12)
        im = Image.fromarray(self.desk)
        d = ImageDraw.Draw(im)
        d.fontmode = "1"
        # the quote
        big = font(36, "New York", "bold")
        price = f"{s['price']:,.2f}"
        d.text((LEFT, 50), price, 0, big)
        x = LEFT + int(d.textlength(price, big)) + 16
        change = s["price"] - start
        percent = change / start * 100
        f = np.array(im)
        if round(percent, 2):
            art.stamp(f, art.cairo("+" if change > 0 else "[", 2), x, 58)
        im = Image.fromarray(f)
        d = ImageDraw.Draw(im)
        d.fontmode = "1"
        d.text((x + 34, 50), f"{percent:+.2f}%", 0, font(24))
        d.text((x + 34, 78), f"{change:+,.2f} " + ("today" if s["time"].date() == dt.datetime.now(s["time"].tzinfo).date()
               else f"{s['time']:%A}" if k == 0 else "") if k == 0 else f"{change:+,.2f} in " + ("3 months", "a year")[k - 1],
               0, chicago)
        values = [p[1] for p in points]
        low, high = self.extremes(points)
        for n, (label, value) in enumerate((("High", f"{high:,.0f}"), ("Low", f"{low:,.0f}"),
                                            ("As of", f"{s['time']:%-I:%M %p}"))):
            d.text((412, 56 + n * 13), label, 0, small)
            d.text((492 - int(d.textlength(value, small)), 56 + n * 13), value, 0, small)
        for n, (bx, label) in enumerate(BUTTONS):
            macui.radio_button(d, bx, BUTTON_Y, label, n == k)
        # axes
        lo, hi = min(values + [start]), max(values + [start])
        pad = max((hi - lo) * .06, .01)
        lo, hi = lo - pad, hi + pad
        px = lambda t: LEFT + (t - span[0]) / (span[1] - span[0]) * (RIGHT - LEFT)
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
        return blank, np.array(im), len(xs)

    def frame(self, i):
        k, i = divmod(i, self.fps * EACH)
        t = i / self.fps
        blank, full, wide = self.views[k]
        f = full.copy()
        if t < DRAW:                                        # draw it from the left
            edge = LEFT + int(wide * t / DRAW)
            f[TOP - 4:FOOT, edge:RIGHT + 5] = blank[TOP - 4:FOOT, edge:RIGHT + 5]
        spot = lambda n: (BUTTONS[n % len(BUTTONS)][0] + 5, BUTTON_Y + 5)
        go = np.clip((t - (EACH - 1.2)) / .8, 0, 1)         # on its way to the next button
        go = go * go * (3 - 2 * go)
        art.stamp(f, art.POINTER, *(round(a + (b - a) * go) for a, b in zip(spot(k), spot(k + 1))))
        return f
