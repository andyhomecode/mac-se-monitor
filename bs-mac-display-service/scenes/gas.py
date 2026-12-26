"""A gallon of regular in New York City: the station's sign, a tank filling up at the pump, how that compares, and every week since 2000.

The government asks the stations on Mondays. Its price has three decimals, and so does a station's: that's what the 9/10 is.
A click on the sign gives the whole state's; on the pump, the same tank in 1987; on the rest, when it was dearest and cheapest."""
import datetime as dt

import numpy as np

import art
import feeds
import icons
from paint import black, large, pattern, pen, shape, words
from scenes.slides import Slides
from screen import H, W, font

FPS, EACH = 15, 8
TANK, IN_1987 = 15, .948                                    # gallons, and what one cost, on average, in the United States (EIA, unleaded regular)
GROUND = 306


def tenths(dollars):
    """(3.37, 9) for 3.379"""
    mills = round(dollars * 1000)
    return mills // 10 / 100, mills % 10


def cents(change):
    c = abs(round(change * 100))
    return f"{c}\u00a2" if c < 100 else f"${c / 100:.2f}"


class Gas(Slides):
    name, fps = "gas", FPS
    short = 0, 2
    uses = needs = "gasoline",
    box, enter, title = None, "wipe", "Gasoline"
    loading = "Checking the oil\u2026", art.bigger(icons.PUMP)
    holds = True

    def __init__(self, sample=False, when=None):
        d, _, _ = feeds.facts("gasoline", sample, when)
        self.d, self.now = d, d["dollars"]
        self.weeks = [(dt.date.fromisoformat(day), p) for day, p in d["weeks"]]
        self.asked = dt.date.fromisoformat(d["week"])
        self.night, self.graph = self._station(), self._years()
        slides = [self._sign, (self._pump, 11)]
        self.then = [(words_, self._before(days)) for words_, days in (("last month", 28), ("last year", 364))]
        if all(p for _, p in self.then):
            slides.append(self._compared)
        self.lay_out(slides + [self._chart], EACH)

    def _before(self, days):
        """The price that long ago, to the nearest week."""
        when = self.asked - dt.timedelta(days)
        day, price = min(self.weeks, key=lambda w: abs(w[0] - when))
        return price if abs(day - when).days < 15 else None

    # -- the sign ---------------------------------------------------------------

    def _station(self):
        """The corner at night: the pumps under their roof, and the sign's pole."""
        f = black()
        rng = np.random.default_rng(10)
        for x, y in zip(rng.integers(0, W, 60), rng.integers(0, 200, 60)):
            f[y, x] = True
        light = shape([(12, 212), (158, 212), (176, GROUND), (-6, GROUND)])
        f[light] = pattern(.2)[light]
        with pen(f) as d:
            d.rectangle((0, 188, 168, 210), 1); d.rectangle((0, 206, 168, 210), 0, 1)
            words(d, 82, 191, "OPEN ALL NIGHT", font(12), 0, .5)
            for x in (14, 150):
                d.rectangle((x, 211, x + 5, GROUND), 1)
            for x in (46, 100):
                d.rounded_rectangle((x, 246, x + 28, GROUND), 3, 1, 0); d.rectangle((x + 5, 252, x + 23, 266), 0); d.line((x + 8, 259, x + 20, 259), 1, 2)
                d.arc((x + 22, 262, x + 40, 296), 260, 90, 0, 3)
            d.rectangle((322, 200, 334, GROUND), 1); d.rectangle((352, 200, 364, GROUND), 1)
            d.rectangle((0, GROUND, W, GROUND + 3), 1)
        return f

    def _panel(self, f, price, name, t):
        """The sign, with its numbers. Somebody with a long pole changes them, one at a time."""
        whole, last = tenths(price)
        x, y, w, h = 178, 14, 326, 190
        text = f"{whole:.2f}"
        with pen(f) as d:
            d.rounded_rectangle((x, y, x + w, y + h), 16, 1); d.rounded_rectangle((x + 5, y + 5, x + w - 5, y + h - 5), 12, 1, 0, 3)
            words(d, x + w / 2, y + 12, name, font(36, "New York", "bold"), 0, .5)
            d.line((x + 18, y + 56, x + w - 18, y + 56), 0, 3)
            big = font(108, "New York", "bold")
            at = x + 12
            for n, c in enumerate(text):
                step = int(big.getlength(c))
                if t > .3 + .3 * n:
                    words(d, at, y + 58, c, big, 0)
                at += step
            if t > 1.5:
                small = font(24, "New York", "bold")
                words(d, x + w - 28, y + 72, str(last), small, 0, .5); d.line((x + w - 46, y + 102, x + w - 12, y + 102), 0, 3); words(d, x + w - 28, y + 106, "10", small, 0, .5)

    def _sign(self, t):
        f = self.night.copy()
        self._panel(f, self.now, "Regular", t)
        with pen(f) as d:
            words(d, 90, 24, "New York", font(36, "New York"), 1, .5); words(d, 90, 62, "City", font(36, "New York"), 1, .5)
            words(d, W - 10, 312, f"{self.asked:%B %-d}", font(24, "New York"), 1, 1)
        return f

    # -- the pump ---------------------------------------------------------------

    def _wheels(self, d, x, y, value, digits, point):
        """Numbers on wheels, as pumps had. The last one's always partly round to the next."""
        f, wide, high = font(48, "New York", "bold"), 40, 60
        for n in range(digits):
            place = 10 ** (digits - 1 - n)
            v = value / place
            turn = v % 1 if n == digits - 1 else max(v % 1 * place - (place - 1), 0)                    # it moves when the next one goes round
            d.rectangle((x, y, x + wide - 3, y + high - 1), 1)
            self._roll(x, y, wide - 3, high, int(v) % 10, turn, f)
            x += wide
            if n == digits - 1 - point:
                d.ellipse((x, y + high - 10, x + 7, y + high - 3), 1)
                x += 11
        return x

    def _roll(self, x, y, w, h, digit, turn, f):
        self.rolls.append((x, y, w, h, digit, turn, f))

    def _filling(self, t, price, title, note):
        f = black()
        self.rolls = []
        k = min(max(t - .8, 0) / 6.2, 1)
        gallons = TANK * (k if k == 1 else k * (1.12 - .12 * k))                                         # slower as it tops up
        with pen(f) as d:
            d.rounded_rectangle((18, 6, 404, 330), 20, 1); d.rounded_rectangle((25, 13, 397, 323), 15, 1, 0, 3)
            words(d, 211, 20, title, font(36, "New York", "bold"), 0, .5)
            for y in (74, 186):
                d.rectangle((40, y - 6, 382, y + 66), 0)
            words(d, 211, 144, "dollars", font(24, "New York"), 0, .5); words(d, 211, 256, "gallons", font(24, "New York"), 0, .5)
            words(d, 211, 288, note, font(24, "New York", "bold"), 0, .5)
            q = np.linspace(0, 1, 40)[:, None]              # one bend, and then another
            bend = lambda a, b, c, e: [tuple(p) for p in (1 - q) ** 3 * a + 3 * q * (1 - q) ** 2 * b + 3 * q * q * (1 - q) * c + q ** 3 * e]
            hose = bend(*np.array([(405, 60), (520, 60), (400, 310), (492, 262)]))
            d.line(hose, 1, 9, "curve"); d.line(hose, 0, 3, "curve")
            d.polygon([(476, 254), (512, 236), (512, 262), (484, 280)], 1)
            more = TANK * price >= 100
            self._wheels(d, 119 - 40 * more, 74, gallons * price * 100, 4 + more, 2)
            self._wheels(d, 119, 186, gallons * 10, 3, 1)
        for x, y, w, h, digit, turn, big in self.rolls:
            strip = black()[:h * 2, :w].copy()
            for n in (0, 1):
                g = big.picture(str((digit + n) % 10))
                gh, gw = g.shape
                top = n * h + (h - gh) // 2
                strip[max(top, 0):top + gh, (w - gw) // 2:(w - gw) // 2 + gw] |= g[max(-top, 0):]
            off = int(turn * h) if k < 1 else round(turn) * h
            f[y:y + h, x:x + w] = ~strip[off:off + h]
        return f

    def _pump(self, t):
        return self._filling(t, self.now, "This Sale", f"${tenths(self.now)[0]:.2f} {tenths(self.now)[1]}/10 a gallon")

    # -- compared ---------------------------------------------------------------

    def _compared(self, t):
        f = black()
        with pen(f) as d:
            for n, (when, before) in enumerate(self.then):
                y, change = 8 + n * 166, self.now - before
                same = abs(change) < .005
                words(d, 144, y + 6, "Same as" if same else cents(change), font(72, "New York", "bold"))
                large(d, 144, y + 92, when if same else f"{'more' if change > 0 else 'less'} than {when}", W - 150, (36, 24))
            d.line((16, 166, W - 16, 166), 1, 2)
        for n, (_, before) in enumerate(self.then):
            if abs(self.now - before) >= .005:
                up = self.now > before
                pic = art.cairo("+" if up else "[", 7, night=True)
                h, w = pic[0].shape
                bob = round(5 * np.sin(t * 3)) * (-1 if up else 1)
                art.stamp(f, pic, 74 - w // 2, 86 + n * 166 - h // 2 + bob)
        return f

    # -- since 2000 -------------------------------------------------------------

    def _years(self):
        days = np.array([w[0].toordinal() for w in self.weeks])
        prices = np.array([w[1] for w in self.weeks])
        x0, x1, top, foot = 8, W - 12, 92, 300
        most = max(prices.max() * 1.02, 1)
        px = lambda day: x0 + (day - days[0]) / (days[-1] - days[0]) * (x1 - x0)
        py = lambda p: foot - p / most * (foot - top)
        xs = np.arange(x0, x1 + 1)
        return dict(px=px, py=py, xs=xs, ys=np.interp(xs, px(days), py(prices)), foot=foot, high=self.weeks[int(prices.argmax())], low=self.weeks[int(prices.argmin())])

    def _chart(self, t, click=False):
        g, f = self.graph, black()
        n = max(int(len(g["xs"]) * min(t / 2.2, 1)), 2)
        xs, ys = g["xs"][:n], g["ys"][:n]
        gy = np.arange(H)[:, None]
        area = np.zeros((H, W), bool)
        area[:, xs] = (gy > ys) & (gy < g["foot"])
        f[area] = pattern(.4)[area]
        high, low = g["high"], g["low"]
        with pen(f) as d:
            d.line([(int(a), round(b)) for a, b in zip(xs, ys)], 1, 4)
            d.line((0, g["foot"], W, g["foot"]), 1, 2)
            for year in range(self.weeks[0][0].year // 5 * 5 + (0 if self.weeks[0][0].year % 5 == 0 else 5), self.asked.year + 1, 5):
                x = g["px"](dt.date(year, 1, 1).toordinal() if year > self.weeks[0][0].year else self.weeks[0][0].toordinal())
                if x < W - 50:
                    d.line((x, g["foot"], x, g["foot"] + 8), 1, 2); words(d, max(x, 4), g["foot"] + 8, year, font(24, "New York"), 1, 0)
            if click:
                words(d, 10, 2, f"Highest: ${high[1]:.2f}, {high[0]:%B %Y}", font(24, "New York", "bold")); words(d, 10, 32, f"Lowest: ${low[1]:.2f}, {low[0]:%B %Y}", font(24, "New York", "bold"))
            else:
                large(d, 10, 2, f"The most: ${high[1]:.2f}", 400, (48, 36), style="bold")
                words(d, 12, 58, f"{high[0]:%B %Y}", font(24, "New York"))
            for day, p in (high, low) if click else (high,):
                x, y = g["px"](day.toordinal()), g["py"](p)
                if x <= xs[-1]:
                    r = 7 + (int(t * 3) % 2) * 2
                    d.ellipse((x - r, y - r, x + r, y + r), 1, 0, 2)
        return f

    def more(self, n, age):
        if n == 0:
            f = self.night.copy()
            self._panel(f, self.d["state_dollars"], "Regular", age + .6)
            with pen(f) as d:
                words(d, 90, 24, "New York", font(36, "New York"), 1, .5); words(d, 90, 62, "State", font(36, "New York"), 1, .5)
                words(d, W - 10, 312, f"{dt.date.fromisoformat(self.d['state_week']):%B %-d}", font(24, "New York"), 1, 1)
            return f
        if n == 1:
            return self._filling(age, IN_1987, "In 1987", "95\u00a2 a gallon, nationwide")
        return self._chart(age, True)
