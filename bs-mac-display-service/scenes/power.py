"""What's keeping the lights on in New York State right now, as a city in SimCity (1989, and on the Mac first).

It has twenty blocks, shared out by where the electricity comes from, and flashes the little lightning bolt.
Then a box comes up with how much it is, in hair dryers, and the budget: a pie, and an icon for each kind of power."""
import datetime as dt

import numpy as np

import art
import feeds
import icons
import macui
import transitions
from paint import fill, pattern, pen, shape, words
from screen import font

FPS, EACH, BLOCKS = 15, 3, 20                               # EACH: seconds for each kind of power, in the box
CITY, HAIR, AFTER = 4, 5, 3                                 # seconds of just the city, of hair dryers, and of the city again
NAMES = {"hydro": "Water", "nuclear": "Nuclear", "gas_oil": "Gas and oil", "wind": "Wind", "other": "The rest"}
FILLS = {"gas_oil": 0, "nuclear": "stripes", "hydro": "waves", "wind": .5, "other": 1.}
DIALOG = 28, 36, 456, 292
PIE = 122, 180, 76                                          # its middle, and its radius
OK = 80, 292, 84                                            # the button: where, and how wide
BOX = 3, 23, 505, 315
LEFT, TOP, DOWN, ACROSS = 43, 61, 4, 7                      # the map: where it starts, and how many blocks
PX, PY, Z = 66, 69, 50                                      # from one block to the next, and a block's size. The rest is road


def shares(mw, of=100):
    """Whole numbers that add up to exactly `of`."""
    total = sum(mw.values())
    exact = {k: v / total * of for k, v in mw.items()}
    out = {k: int(v) for k, v in exact.items()}
    for k in sorted(exact, key=lambda k: out[k] - exact[k])[:of - sum(out.values())]:
        out[k] += 1
    return out


# ---- buildings, on a 50 x 50 block, seen from above and a little in front as in the game ----

def tower(d, x, y, w, h, roof=6, step=5):
    """A building: a roof, a front with windows, and a shadow down its right side."""
    d.rectangle((x + w, y + 3, x + w + 3, y + h), 0)
    d.rectangle((x, y, x + w, y + h), 1, 0); d.line((x, y + roof, x + w, y + roof), 0)
    for b in range(y + roof + 3, y + h - 2, step):
        for a in range(x + 3, x + w - 1, 4):
            d.line((a, b, a + 1, b), 0); d.line((a, b + 1, a + 1, b + 1), 0)


def house(d, x, y):
    d.polygon([(x, y + 5), (x + 5, y), (x + 10, y + 5)], 0); d.rectangle((x + 1, y + 5, x + 9, y + 11), 1, 0); d.rectangle((x + 4, y + 8, x + 6, y + 11), 0)


def tree(d, x, y):
    d.ellipse((x, y, x + 6, y + 6), 0); d.point((x + 2, y + 2), 1); d.line((x + 3, y + 7, x + 3, y + 9), 0)


def block(kind):
    """What stands on one block."""
    f = np.ones((Z, Z), bool)
    with pen(f) as d:
        if kind == 0:                                       # houses around a small park
            for n, (x, y) in enumerate(((3, 3), (19, 3), (35, 3), (3, 19), (35, 19), (3, 35), (19, 35), (35, 35))):
                house(d, x, y)
            tree(d, 19, 19); tree(d, 26, 21)
        elif kind == 1:                                     # apartments
            tower(d, 4, 10, 14, 36); tower(d, 25, 3, 17, 28); house(d, 27, 35); tree(d, 40, 36)
        elif kind == 2:                                     # offices
            tower(d, 5, 2, 18, 44, 5, 4); tower(d, 29, 17, 14, 29); d.line((14, 0, 14, 2), 0)
        elif kind == 3:                                     # shops
            tower(d, 4, 4, 39, 16, 8); tower(d, 4, 28, 16, 17); tower(d, 27, 28, 16, 17)
        elif kind == 4:                                     # a factory, with a saw-tooth roof
            for x in (4, 17, 30):
                d.polygon([(x, 22), (x, 10), (x + 13, 22)], 0)
            d.rectangle((4, 22, 43, 44), 1, 0); d.rectangle((44, 25, 46, 44), 0)
            for x in range(8, 41, 7):
                d.rectangle((x, 28, x + 3, 32), 0)
            d.rectangle((20, 36, 27, 44), 0)
        elif kind == "park":
            for x, y in ((4, 4), (14, 7), (38, 5), (4, 34), (40, 33), (30, 38), (12, 38), (41, 19), (3, 19)):
                tree(d, x, y)
            d.ellipse((13, 17, 37, 34), 0); d.arc((18, 21, 26, 27), 200, 340, 1); d.arc((25, 25, 33, 31), 200, 340, 1)
        elif kind == "stadium":
            d.ellipse((2, 5, 48, 45), 0); d.ellipse((4, 6, 46, 42), 1, 0); d.ellipse((9, 11, 41, 37), None, 0); d.ellipse((14, 15, 36, 33), 1, 0)
            d.polygon([(25, 17), (32, 24), (25, 31), (18, 24)], None, 0)
        elif kind == "gas_oil":
            tower(d, 4, 24, 40, 22, 7)
            for x in (8, 20, 32):
                d.rectangle((x, 6, x + 6, 28), 1, 0); d.rectangle((x, 9, x + 6, 11), 0); d.rectangle((x + 6, 8, x + 8, 28), 0)
        elif kind == "nuclear":
            for x in (3, 26):
                d.polygon([(x, 30), (x + 4, 16), (x + 3, 7), (x + 17, 7), (x + 16, 16), (x + 20, 30)], 1, 0); d.ellipse((x + 3, 4, x + 17, 10), 0, 0)
                d.polygon([(x + 14, 11), (x + 17, 11), (x + 16, 16), (x + 20, 30), (x + 15, 30), (x + 13, 17)], 0)
            tower(d, 4, 33, 26, 13, 4); d.ellipse((34, 32, 46, 46), 1, 0); d.rectangle((34, 39, 46, 46), 1, 0)
        elif kind == "hydro":
            d.rectangle((0, 0, Z, 20), 0)
            for y in (4, 10, 16):
                for x in range(3 + y % 4 * 2, 48, 11):
                    d.arc((x, y - 2, x + 6, y + 3), 200, 340, 1)
            d.rectangle((0, 18, Z, 25), 1, 0); d.rectangle((0, 25, Z, 40), 1, 0)
            for x in range(4, 48, 11):
                d.rectangle((x, 20, x + 3, 23), 0)
            d.rectangle((0, 41, Z, Z), 0)
        elif kind == "other":                               # solar panels
            for x in (3, 27):
                for y in (4, 19, 34):
                    d.rectangle((x, y, x + 19, y + 11), 0, 0); d.line((x + 1, y + 6, x + 18, y + 6), 1)
                    for a in (5, 10, 15):
                        d.line((x + a, y + 1, x + a, y + 10), 1)
    return f


def bolt():
    f = np.zeros((19, 15), bool)
    with pen(f) as d:
        d.rectangle((0, 0, 14, 18), 0); d.polygon([(8, 2), (3, 10), (7, 10), (5, 16), (12, 7), (8, 7), (10, 2)], 1)
    return f, np.ones_like(f)


class Power:
    name, fps, seconds, frames = "power", FPS, 24, FPS * 24
    short, long_for = (0, -1), 60                           # the hair dryers, and the city
    uses = needs = "power",
    box, title = BOX, "Power"
    loading = "Reading the meter\u2026", art.bigger(icons.BULB)

    def __init__(self, sample=False, when=None):
        d, at, _ = feeds.facts("power", sample)
        mw = {k: max(v, 0) for k, v in d["megawatts"].items()}
        total, blocks, percent = sum(mw.values()), shares(mw, BLOCKS), shares(mw)
        kinds = sorted((k for k in mw if percent[k]), key=lambda k: -mw[k])
        # Each plant, then its blocks, along the streets: right on the first, left on the next
        spots = [(c if r % 2 == 0 else ACROSS - 1 - c, r) for r in range(DOWN) for c in range(ACROSS)]
        plots, self.plants, rng = [], [], np.random.default_rng(1989)
        for k in kinds:
            self.plants.append((k, len(plots), blocks[k]))
            plots += [k] + [int(rng.choice(5, p=(.3, .25, .2, .13, .12))) for _ in range(blocks[k])]
        plots += ["park", "stadium", "park", "park", "park"][:len(spots) - len(plots)]
        self.at = [(LEFT + 8 + c * PX, TOP + 4 + r * PY) for c, r in spots]
        self.dino = next((self.at[n] for n in range(len(plots) - 1, -1, -1) if plots[n] == "park"), None)

        f = self.page = macui.desktop(("File", "Speed", "Options", "Disasters", "Windows"), open="power")
        inside = macui.window(f, *BOX, "New York", (f"{total:,} megawatts", f"{total / 1650:.1f} million hair dryers", f"{dt.datetime.fromtimestamp(at):%a %-I:%M %p}"))
        ys, xs = inside
        self.right, self.bottom = xs.stop, ys.stop
        gy, gx = np.mgrid[0:f.shape[0], 0:f.shape[1]]
        roads = (gx >= LEFT) & (gx < self.right) & (gy >= TOP) & (gy < self.bottom)
        f[roads] = pattern(.35)[roads]
        with pen(f) as p:
            for r in range(1, DOWN):                         # the white line down the middle of the street
                y = TOP + r * PY - 6
                for x in range(LEFT + 4, self.right - 6, 14):
                    p.line((x, y, x + 5, y), 1, 2)
        for (x, y), kind in zip(self.at, plots):
            f[y - 1:y + Z + 1, x - 1:x + Z + 1] = False
            f[y:y + Z, x:x + Z] = block(kind)
        with pen(f) as p:                                    # power lines, over the streets
            for _, first, many in self.plants:
                for a, b in zip(self.at[first:first + many], self.at[first + 1:first + many + 1]):
                    if a[1] == b[1]:
                        x0, x1, y = min(a[0], b[0]) + Z, max(a[0], b[0]), a[1] + 24
                        p.rectangle((x0 - 1, y - 4, x1 + 1, y + 4), 1); p.line((x0, y - 2, x1, y - 2), 0); p.line((x0, y + 2, x1, y + 2), 0)
                        p.line(((x0 + x1) // 2, y - 4, (x0 + x1) // 2, y + 5), 0, 2)
                    else:
                        x, y0, y1 = a[0] + 24, a[1] + Z, b[1]
                        p.rectangle((x - 4, y0 - 1, x + 4, y1 + 1), 1); p.line((x - 2, y0, x - 2, y1), 0); p.line((x + 2, y0, x + 2, y1), 0)
                        p.line((x - 4, (y0 + y1) // 2, x + 5, (y0 + y1) // 2), 0, 2)
        self._tools(f)
        self.bolt = bolt()
        self.percent, self.total = percent, total
        self.shares = [(k, mw[k] / total) for k in kinds]
        self.seconds = CITY + HAIR + max(EACH * len(kinds) + 3, 12) + AFTER
        self.frames = FPS * self.seconds
        self.looks = {k: self._dialog(k) for k in [None, *range(len(kinds))]}
        self.looks["hair"] = self._hair()

    # -- the box ----------------------------------------------------------------

    def _slice(self, k, out=0):
        """Where a slice of the pie is, moved out from the middle by so much. It starts at the top."""
        x, y, r = PIE
        before = sum(share for _, share in self.shares[:k])
        a, b = (2 * np.pi * q - np.pi / 2 for q in (before, before + self.shares[k][1]))
        x, y = x + out * np.cos((a + b) / 2), y + out * np.sin((a + b) / 2)
        return shape([(x, y), *((x + r * np.cos(q), y + r * np.sin(q)) for q in np.linspace(a, b, max(int((b - a) * 24), 3)))])

    def _dialog(self, picked):
        f = self.page.copy()
        x, y, w, h = DIALOG
        with pen(f) as d:
            macui.alert(d, w, h, x, y)
            words(d, x + w / 2, y + 8, "New York\u2019s Power, Right Now", font(24, "New York", "bold"), 0, .5)
            d.line((x + 14, y + 40, x + w - 15, y + 40), 0)
        for k, (kind, _) in enumerate(self.shares):
            fill(f, self._slice(k, 10 if k == picked else 0), FILLS[kind], 0)
        with pen(f) as d:
            row = self._row()
            for k, (kind, _) in enumerate(self.shares):
                yy = y + 48 + k * row
                if k == picked:
                    d.rectangle((218, yy, 472, yy + row - 3), 0)
                on = int(k == picked)
                words(d, 264, yy + row // 2 - 17, NAMES[kind], font(24, "New York"), on)
                words(d, 466, yy + row // 2 - 17, f"{self.percent[kind]}%", font(24), on, 1)
            macui.button(d, *OK, "OK")
        return f

    def _hair(self):
        """How much that is, in something you can hold."""
        f = self.page.copy()
        x, y, w, h = DIALOG
        many = f"{self.total / 1650:.1f}"
        with pen(f) as d:
            macui.alert(d, w, h, x, y)
            words(d, x + 24, y + 14, "New York is using", font(24, "New York"), 0)
            words(d, x + 22, y + 44, f"{self.total:,}", font(72, "New York", "bold"), 0)
            words(d, x + 24, y + 122, "megawatts. That runs", font(24, "New York"), 0)
            words(d, x + 24, y + 152, f"{many} million", font(48, "New York", "bold"), 0)
            words(d, x + 24, y + 212, "hair dryers.", font(36, "New York"), 0)
            macui.button(d, x + w - 108, y + h - 36, 84, "OK")
        return f

    def _dryer(self, d, x, y, t):
        """A hair dryer, blowing."""
        d.ellipse((x + 34, y, x + 104, y + 62), 0); d.polygon([(x + 60, y + 6), (x + 6, y + 14), (x + 6, y + 44), (x + 60, y + 56)], 0)
        d.polygon([(x + 62, y + 52), (x + 88, y + 52), (x + 98, y + 116), (x + 74, y + 116)], 0)
        d.ellipse((x + 52, y + 14, x + 88, y + 48), 1); d.ellipse((x + 57, y + 19, x + 83, y + 43), 0)
        d.rectangle((x + 78, y + 64, x + 83, y + 78), 1)
        for k in range(3):                                  # the air, on its way out: gusts that leave the nozzle and thin out
            for m in range(2):
                go = (t * 1.3 + k * .37 + m / 2) % 1
                far, long = 6 + go * 54, 24 - 10 * go
                q = np.arange(far, far + long, 3)
                d.line([(x - a, y + 16 + k * 10 + (k - 1) * a * .06 + 2.5 * np.sin(a / 5)) for a in q], 0, 4 if go < .5 else 3 if go < .8 else 2)

    def _row(self):
        return min(232 // len(self.shares), 48)

    @staticmethod
    def _sign(d, kind, x, y, t):
        """A little picture of each kind of power, on 36 x 36, that moves."""
        d.rounded_rectangle((x, y, x + 35, y + 35), 4, 1, 0)
        if kind == "gas_oil":                                # a flame, licking
            q = 2.5 * np.sin(t * 7)
            d.polygon([(x + 18 + q, y + 3), (x + 24, y + 13), (x + 28, y + 19), (x + 27, y + 27), (x + 22, y + 32), (x + 13, y + 32), (x + 8, y + 27),
                       (x + 8, y + 19), (x + 12 - q / 2, y + 11), (x + 14, y + 17)], 0)
            d.polygon([(x + 18 - q, y + 17), (x + 22, y + 24), (x + 20, y + 30), (x + 15, y + 30), (x + 13, y + 25)], 1)
        elif kind == "nuclear":                              # an atom
            for k in range(3):
                turn = k * np.pi / 3
                spot = lambda a: (x + 17.5 + 15 * np.cos(a) * np.cos(turn) - 5 * np.sin(a) * np.sin(turn),
                                  y + 17.5 + 15 * np.cos(a) * np.sin(turn) + 5 * np.sin(a) * np.cos(turn))
                d.line([spot(a) for a in np.linspace(0, 2 * np.pi, 30)], 0)
                ex, ey = spot(t * 4 + k * 2)
                d.ellipse((ex - 2, ey - 2, ex + 2, ey + 2), 0)
            d.ellipse((x + 14, y + 14, x + 21, y + 21), 0)
        elif kind == "hydro":                                # drops into the waves
            for k in range(2):
                q = (t * .9 + k / 2) % 1
                dx, dy = x + 12 + k * 12, y + 3 + q * 15
                d.polygon([(dx, dy - 5), (dx + 3, dy + 1), (dx - 3, dy + 1)], 0); d.ellipse((dx - 3, dy - 2, dx + 3, dy + 4), 0)
            for k in range(3):
                d.line([(x + 3 + a, y + 22 + k * 4 + 1.6 * np.sin(a * .7 + t * 4 + k)) for a in range(30)], 0, 2)
        elif kind == "wind":                                 # a windmill
            d.polygon([(x + 17, y + 15), (x + 19, y + 15), (x + 21, y + 33), (x + 15, y + 33)], 0)
            for k in range(3):
                a = t * 3 + k * 2 * np.pi / 3
                d.line((x + 18, y + 14, x + 18 + 12 * np.cos(a), y + 14 + 12 * np.sin(a)), 0, 3)
            d.ellipse((x + 15, y + 11, x + 21, y + 17), 0)
        else:                                                # the sun, turning
            d.ellipse((x + 11, y + 11, x + 24, y + 24), 0)
            for k in range(8):
                a = t * .8 + k * np.pi / 4
                d.line((x + 17.5 + 10 * np.cos(a), y + 17.5 + 10 * np.sin(a), x + 17.5 + 15 * np.cos(a), y + 17.5 + 15 * np.sin(a)), 0, 2)

    def _box(self, f, i, t):
        """The box over the city, i frames after it came up. left: how many it has."""
        left = self.frames - (CITY + AFTER) * FPS - i
        x, y, w, h = DIALOG
        if i < 6:
            go = (i + 1) / 6
            transitions.outline(f, x + w * (1 - go) / 2, y + h * (1 - go) / 2, w * go, h * go, i % 2 == 0)
            return
        if i < HAIR * FPS:
            f[y:y + h, x:x + w] = self.looks["hair"][y:y + h, x:x + w]
            with pen(f) as d:
                self._dryer(d, x + 338, y + 9, t)
            return
        i -= HAIR * FPS
        k = (i - FPS) // (EACH * FPS)
        picked = k if i >= FPS and k < len(self.shares) else None
        look = self.looks[picked].copy()
        with pen(look) as d:
            for n, (kind, _) in enumerate(self.shares):
                self._sign(d, kind, 222, y + 48 + n * self._row() + (self._row() - 3 - 35) // 2, t)
            if left < 6:
                macui.button(d, *OK, "OK", pressed=True)
        f[y:y + h, x:x + w] = look[y:y + h, x:x + w]
        if left < 30:
            art.stamp(f, art.POINTER, *macui.glide((230, 330), (OK[0] + 50, OK[1] + 8), (30 - left) / 18))

    def _tools(self, f):
        """The palette: bulldozer, road, power line and the rest. The power line is picked."""
        with pen(f) as d:
            d.rectangle((BOX[0] + 1, TOP - 1, LEFT - 2, self.bottom - 1), 1); d.line((LEFT - 1, TOP - 1, LEFT - 1, self.bottom), 0)
            d.line((LEFT - 2, TOP - 1, LEFT - 2, self.bottom), 0)
        for n, c in enumerate("l^`%\\DEQ$8@t1>:i]K"):
            x, y = BOX[0] + 1 + n % 2 * 19, TOP + n // 2 * 22
            with pen(f) as d:
                d.rectangle((x, y - 1, x + 18, y + 21), 1, 0)
            pic = bolt()[0] if n == 2 else None
            if pic is not None:
                f[y + 1:y + 20, x + 2:x + 17] = pic
            else:
                ink, mask = art.cairo(c)
                h, w = ink.shape
                art.stamp(f, (ink[:18, :17], mask[:18, :17]), x + 10 - min(w, 17) // 2, y + 11 - min(h, 18) // 2)
        for n, (name, high) in enumerate((("R", 26), ("C", 14), ("I", 34))):        # how much of each the city wants
            x, y = BOX[0] + 5 + n * 11, self.bottom - 16
            with pen(f) as d:
                d.rectangle((x, y - high, x + 7, y), 0); words(d, x + 1, y + 2, name, font(9, "Geneva"), 0)

    def _alive(self, d, kind, x, y, t):
        """What moves at a power plant."""
        if kind in ("gas_oil", "nuclear"):
            for n, a in enumerate((11, 23, 35) if kind == "gas_oil" else (13, 36)):
                for k in range(3):
                    q = (t * .45 + k / 3 + n * .2) % 1
                    r, cx, cy = 2 + 3 * q, x + a + 11 * q, y + 7 - 8 * q
                    d.ellipse((cx - r, cy - r, cx + r, cy + r), 1, 0)
        elif kind == "hydro":
            for a in range(3, 48, 4):
                q = (t * 26 + a * 5) % 16
                d.line((x + a, y + 26 + q * .8, x + a, y + 28 + q * .8), 0)
        elif kind == "wind":
            for n, (a, b) in enumerate(((12, 17), (36, 14), (24, 34))):
                d.line((x + a, y + b, x + a, y + b + 14), 0, 2)
                for k in range(3):
                    s = t * 3 + n + k * 2.094
                    d.line((x + a, y + b, x + a + 11 * np.cos(s), y + b + 11 * np.sin(s)), 0, 2)

    def frame(self, i):
        t = i / FPS
        f = self.page.copy()
        with pen(f) as d:
            for r in range(1, DOWN):                         # traffic, on the right
                for m in range(6):
                    way = 1 if m % 2 else -1
                    x = LEFT + (m * 83 + r * 40 + way * t * (22 + m * 3)) % (self.right - LEFT - 9)
                    y = TOP + r * PY - (4 if way > 0 else 11)
                    d.rectangle((x, y, x + 7, y + 3), 0); d.rectangle((x + 2, y + 1, x + 4, y + 2), 1)
            for kind, first, _ in self.plants:
                self._alive(d, kind, *self.at[first], t)
        if self.dino:
            art.stamp(f, art.cairo("]"), self.dino[0] + 14 + round(12 * np.sin(t * .7)), self.dino[1] + 27)
        if i // 6 % 4 == 0:                                  # who has the power
            for _, first, many in self.plants:
                for x, y in self.at[first + 1:first + many + 1]:
                    art.stamp(f, self.bolt, x + 17, y + 15)
        if CITY * FPS <= i < self.frames - AFTER * FPS:
            self._box(f, i - CITY * FPS, t)
        return f

    # -- by hand: the hair dryers, then each kind of power ----------------------------

    paged = flat = True

    def stops(self):
        return 1 + len(self.shares)

    def first_stop(self, i):
        return min(max((i - (CITY + HAIR + 1) * FPS) // (EACH * FPS) + 1, 0), len(self.shares))

    def pick(self, n, opened, t, age):
        i = CITY * FPS + (6 + int(age * FPS) % (HAIR * FPS - 6) if not n else (HAIR + 1 + (n - 1) * EACH) * FPS + int(age * FPS) % (EACH * FPS))
        return self.frame(i)
