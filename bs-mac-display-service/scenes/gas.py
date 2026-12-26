"""A gallon of regular in New York City: the sign on its pole, a Honda Odyssey filling up, how that compares, and every week since 2000.

The government asks the stations on Mondays. Its price has three decimals, and so does a station's: that's what the 9/10 is.
A click on the sign gives the whole state's; on the pump, the same tank in 1987, in a minivan of the day; on the rest, when it was dearest and cheapest."""
import datetime as dt

import numpy as np

import art
import feeds
import icons
from paint import black, large, pattern, pen, shape, words
from scenes.slides import Slides
from screen import H, W, font

FPS, EACH = 15, 8
TANK, IN_1987 = 20, .948                                    # gallons, and what one cost, on average, in the United States (EIA, unleaded regular)
GROUND, ROAD = 312, 322                                     # at the station, and at the pump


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
        """The corner at night: the pumps under their roof, and the sign's two poles."""
        f = black()
        rng = np.random.default_rng(10)
        for x, y in zip(rng.integers(0, W, 60), rng.integers(0, 200, 60)):
            f[y, x] = True
        light = shape([(6, 222), (120, 222), (136, GROUND), (-10, GROUND)])
        f[light] = pattern(.2)[light]
        with pen(f) as d:
            d.rectangle((0, 196, 128, 220), 1); d.rectangle((0, 214, 128, 217), 0)
            words(d, 64, 199, "OPEN ALL NIGHT", font(12), 0, .5)
            for x in (8, 114):
                d.rectangle((x, 221, x + 5, GROUND), 1)
            for x in (30, 72):
                d.rounded_rectangle((x, 254, x + 26, GROUND), 3, 1, 0); d.rectangle((x + 5, 260, x + 21, 272), 0); d.line((x + 8, 266, x + 18, 266), 1, 2)
                d.arc((x + 19, 268, x + 36, 300), 260, 90, 0, 3)
            for x in (204, 432):
                d.rectangle((x, 240, x + 13, GROUND), 1); d.line((x + 9, 240, x + 9, GROUND), 0, 1)
            d.rectangle((0, GROUND, W, GROUND + 3), 1)
        return f

    def _panel(self, f, price, where, t):
        """The sign: whose it is in an oval, what's for sale, and the numbers, each on a panel of its own. Somebody with a long pole puts them up."""
        whole, last = tenths(price)
        x, y, w = 142, 4, 366
        with pen(f) as d:
            d.rounded_rectangle((x, y, x + w, y + 90), 20, 1); d.ellipse((x + 8, y + 5, x + w - 8, y + 85), 0); d.ellipse((x + 13, y + 9, x + w - 13, y + 81), None, 1, 2)
            large(d, x + w / 2, y + 18, where, w - 44, (48, 36), 1, .5, "New York", "bold")
            y += 94
            d.rectangle((x, y, x + w, y + 34), 1)
            words(d, x + w / 2, y + 2, "Regular Unleaded", font(24, "Chicago"), 0, .5)
            y += 38
            d.rectangle((x, y, x + w, y + 112), 1)
            big, at = font(96, "Geneva", "bold"), x + 8
            for n, c in enumerate(f"{whole:.2f}".replace(".", "")):
                d.rectangle((at, y + 6, at + 86, y + 106), 1, 0, 2)
                if t > .3 + .4 * n:
                    self._number(d, at + 43, y + 6, 100, c, big)
                at += 90
                if n == 0:
                    d.rectangle((at + 2, y + 90, at + 11, y + 99), 0)
                    at += 17
            if t > 1.7:
                small, mid = font(36, "Geneva", "bold"), x + w - 34
                words(d, mid, y + 4, str(last), small, 0, .5); d.rectangle((mid - 24, y + 53, mid + 24, y + 57), 0); words(d, mid, y + 60, "10", small, 0, .5)

    @staticmethod
    def _number(d, x, y, tall, c, f):
        """A digit in the middle of its panel, wherever its font puts it."""
        g = f.picture(c)
        rows = np.flatnonzero(~g.all(1)) if g.mean() > .5 else np.flatnonzero(g.any(1))
        for dx in (-3, 0, 3):                               # painted thick, to be read from the highway
            for dy in (-2, 0, 2):
                words(d, x + dx, y + dy + (tall - (rows[-1] - rows[0] + 1)) // 2 - rows[0], c, f, 0, .5)

    def _sign(self, t):
        f = self.night.copy()
        self._panel(f, self.now, "New York City", t)
        with pen(f) as d:
            words(d, W - 10, GROUND + 4, f"{self.asked:%B %-d}", font(18, "New York"), 1, 1)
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

    @staticmethod
    def _van(d, down, old):
        """The Odyssey, or what there was in 1987, with the paneling. Its cap's on this side, at the back. down: how much lower a full tank sits."""
        def at(*pts):
            return [(x, y + down) for x, y in pts]
        if old:
            d.polygon(at((52, 304), (50, 268), (56, 256), (124, 246), (164, 200), (172, 196), (394, 196), (400, 202), (408, 250), (410, 304)), 1)
            for a, b, c, e in ((178, 174, 230, 230), (238, 238, 308, 308), (316, 316, 386, 394)):
                d.polygon(at((a, 204), (e if e > 390 else e, 204) if e < 390 else (386, 204), (e, 244), (b if a > 200 else 144, 244)), 0)
            d.rectangle((62, 262 + down, 404, 292 + down), 1, 0, 2)
            for y in range(267, 292, 5):                    # wood, sort of
                d.line([(x, y + down + round(1.3 * np.sin(x / 13 + y))) for x in range(66, 402, 6)], 0)
            d.rectangle((50, 262 + down, 60, 272 + down), 1, 0, 2); d.rectangle((404, 256 + down, 409, 284 + down), 0)
            d.rectangle((46, 292 + down, 414, 300 + down), 1, 0)
        else:
            d.polygon(at((56, 306), (50, 296), (50, 276), (58, 262), (78, 250), (122, 240), (176, 204), (206, 195), (260, 192), (340, 193), (380, 198), (394, 208), (404, 246), (410, 262), (410, 296), (404, 306)), 1)
            d.polygon(at((136, 242), (182, 209), (208, 202), (222, 201), (222, 243)), 0)
            d.polygon(at((229, 201), (308, 200), (308, 243), (229, 243)), 0)
            d.polygon(at((315, 200), (372, 204), (384, 212), (393, 250), (326, 250), (315, 243)), 0)      # the belt line drops here: that's how you know it's an Odyssey
            d.line(at((52, 288), (116, 284)), 0); d.line(at((160, 292), (300, 288), (404, 280)), 0)
            d.line(at((130, 248), (134, 300)), 0); d.line(at((225, 246), (225, 302)), 0); d.line(at((311, 246), (311, 262), (302, 290)), 0)
            d.line(at((314, 258), (398, 258)), 0, 2)        # the sliding door's rail
            d.rectangle((204, 254 + down, 218, 257 + down), 0); d.rectangle((234, 254 + down, 248, 257 + down), 0)
            d.polygon(at((54, 268), (64, 258), (96, 252), (88, 262), (58, 272)), 0); d.polygon(at((57, 268), (66, 261), (86, 257), (82, 260), (60, 270)), 1)
            d.polygon(at((398, 214), (404, 238), (410, 262), (400, 264), (396, 246)), 0)
            d.polygon(at((140, 238), (152, 238), (152, 248), (138, 248)), 1, 0)          # its mirror
        for x in (108, 336):
            d.pieslice((x - 31, 298 - 31 + down, x + 31, 298 + 31 + down), 180, 360, 0)
            d.ellipse((x - 25, ROAD - 49, x + 25, ROAD + 1), 0, 1, 1); d.ellipse((x - 16, ROAD - 40, x + 16, ROAD - 8), 1)
            for a in range(5):
                a = a * 1.2566 + .3
                d.line((x + 5 * np.cos(a), ROAD - 24 + 5 * np.sin(a), x + 15 * np.cos(a), ROAD - 24 + 15 * np.sin(a)), 0, 3)
        d.rectangle((374, 264 + down, 388, 278 + down), 1, 0, 2)

    def _filling(self, t, price, note, old=False):
        f = black()
        self.rolls = []
        k = min(max(t - .8, 0) / 6.2, 1)
        gallons = TANK * (k if k == 1 else k * (1.12 - .12 * k))                                         # slower as it tops up
        down = round(3 * k)
        with pen(f) as d:
            d.rounded_rectangle((6, 4, W - 7, 118), 14, 1); d.rounded_rectangle((11, 9, W - 12, 113), 10, None, 0, 2)
            more = TANK * price >= 100
            left = 34 - 14 * more
            for x, wide, name in ((left, 171 + 40 * more, "dollars"), (330, 131, "gallons")):
                d.rectangle((x - 6, 16, x + wide + 2, 82), 0)
                words(d, x + wide / 2 - 2, 82, name, font(24, "New York"), 0, .5)
            words(d, W // 2 + 12, 122, note, font(36, "New York"), 1, .5)
            d.rectangle((0, ROAD, W, ROAD + 2), 1)
            d.rounded_rectangle((446, 180, 500, ROAD), 6, 1); d.rectangle((453, 188, 493, 212), 0); d.rectangle((453, 222, 493, 226), 0); d.rectangle((453, 232, 493, 236), 0); d.rectangle((440, ROAD - 6, 506, ROAD), 1)
            for x, end in ((460, 1), (474, 2)):
                d.line((x, 206, x + 12, 206), 1, 2)
                if k < 1 or end == 1:                       # a little of the same going round in there
                    d.line((x, 194 + int(t * 6 + end) % 3 * 5, x + 10, 194 + int(t * 6 + end) % 3 * 5), 1, 2)
            self._van(d, down, old)
            q = np.linspace(0, 1, 40)[:, None]
            a, b, c, e = np.array([(446, 200), (416, 196), (440, 330), (400, 280 + down)])
            hose = [tuple(p) for p in (1 - q) ** 3 * a + 3 * q * (1 - q) ** 2 * b + 3 * q * q * (1 - q) * c + q ** 3 * e]
            d.line(hose, 0, 9, "curve"); d.line(hose, 1, 5, "curve")
            d.polygon([(378, 268 + down), (396, 262 + down), (408, 274 + down), (402, 288 + down), (394, 278 + down), (380, 276 + down)], 0); d.line((380, 272 + down, 398, 268 + down), 1, 3); d.line((398, 268 + down, 403, 280 + down), 1, 4)
            self._wheels(d, left, 19, gallons * price * 100, 4 + more, 2)
            self._wheels(d, 330, 19, gallons * 10, 3, 1)
        for x, y, w, h, digit, turn, big in self.rolls:
            strip = black()[:h * 2, :w].copy()
            for n in (0, 1):
                g = big.picture(str((digit + n) % 10))
                gh, gw = g.shape
                top = n * h + (h - gh) // 2
                strip[max(top, 0):top + gh, (w - gw) // 2:(w - gw) // 2 + gw] |= g[max(-top, 0):]
            off = int(turn * h) if k < 1 else round(turn) * h
            f[y:y + h, x:x + w] = ~strip[off:off + h]
        rider = art.cairo("z", 1, night=True)               # somebody's along for the ride
        art.stamp(f, rider, 254, 243 + down - rider[0].shape[0])
        return f

    def _pump(self, t):
        whole, last = tenths(self.now)
        return self._filling(t, self.now, f"${whole:.2f} {last}/10 a gallon")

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
            self._panel(f, self.d["state_dollars"], "New York State", age + .6)
            with pen(f) as d:
                words(d, W - 10, GROUND + 4, f"{dt.date.fromisoformat(self.d['state_week']):%B %-d}", font(18, "New York"), 1, 1)
            return f
        if n == 1:
            return self._filling(age, IN_1987, "95\u00a2 a gallon, in 1987", True)
        return self._chart(age, True)
