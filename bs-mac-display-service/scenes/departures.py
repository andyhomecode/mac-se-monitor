"""The next F trains and buses, on a departures board: three at a time, with flaps that carry whole words, as Solari's did."""
import time

import numpy as np

import art
import feeds
import icons
from paint import black, large, pen, words
from scenes.gazette import plain
from scenes.slides import Slides
from screen import H, W, font

FPS, EACH, ROWS = 15, 11, 3
TOP, STEP, TALL = 66, 92, 80
LINE, TO, MIN = (6, 104), (118, 286), (412, 94)             # where each kind of flap starts, and how wide it is
FLIP = .16                                                  # seconds for one flap to fall
SHORT = {"Battery Pk City": "Battery Park", "Union Sq": "Union Square"}


class Departures(Slides):
    name, fps = "departures", FPS
    uses, needs = ("subway", "bus", "citibike"), ("subway",)
    nothing = "there are no F trains. Take a walk."
    box, enter, title = None, "venetian blinds", "Departures"
    loading = "Stand clear of the closing doors\u2026", art.bigger(icons.SUBWAY)

    def __init__(self, sample=False, when=None):
        self.station = feeds.facts("subway", sample)[0].get("station") or "East Broadway"
        trains = feeds.facts("subway", sample)[0]["trains"]
        buses = (feeds.maybe("bus", sample) or dict(buses=[]))["buses"]
        self.bikes = feeds.maybe("citibike", sample)
        self.now = time.time()
        rows = [("F", t["to"], t["time"]) for t in trains if t["time"] > self.now + 20][:4]
        rows += [(b["line"].replace("-SBS", ""), b["to"], b["time"]) for b in buses if b["time"] > self.now + 20][:2 * ROWS - len(rows)]
        self.rows = sorted(rows, key=lambda r: r[2])
        self.places = list(dict.fromkeys(SHORT.get(r[1], r[1]) for r in self.rows)) + ["Canarsie", "Far Rockaway", "Woodlawn"]
        self.flaps = {}
        pages = 2 if len(self.rows) > ROWS + 1 else 1           # one more isn't worth a board to itself
        self.lay_out([lambda t, p=p: self._board(p, t) for p in range(pages)], EACH)

    def _flap(self, kind, text):
        """One flap: white on black, or for a train's line, its bullet."""
        if (kind, text) not in self.flaps:
            wide = dict(line=LINE, to=TO, min=MIN)[kind][1]
            f = black()
            with pen(f) as d:
                d.rounded_rectangle((0, 0, wide - 1, TALL - 1), 5, 0, 1, 2)
                if kind == "line" and len(text) == 1:
                    d.ellipse((wide // 2 - 33, 7, wide // 2 + 33, 73), 1)
                    words(d, wide // 2 + 1, 15, text, font(48), 0, .5)
                elif kind == "line" and text:
                    d.rounded_rectangle((7, 16, wide - 8, 63), 8, 1)
                    words(d, wide // 2, 25, text, font(24), 0, .5)
                elif kind == "to":
                    large(d, 14, 17 if font(36, "New York", "bold").getlength(plain(text)) <= wide - 24 else 24, text, wide - 24, (36, 24), style="bold")
                elif text:
                    big = len(text) < 3
                    words(d, wide // 2, 6 if big else 24, text, font(60 if big else 24), 1, .5)
            self.flaps[kind, text] = f[:TALL, :wide].copy()
        return self.flaps[kind, text]

    def _turning(self, kind, old, new, go):
        """Partway from one flap to the next: the top half falls, and lands as the bottom one."""
        a, b = self._flap(kind, old), self._flap(kind, new)
        if go >= 1:
            return b
        half = TALL // 2
        out = np.vstack([b[:half], a[half:]])
        if go < .5:                                         # the old top, squashed as it tips toward us
            tall = max(round(half * (1 - go * 2)), 1)
            out[half - tall:half] = a[:half][np.arange(tall) * half // tall]
        else:                                               # and the new bottom, opening out
            tall = max(round(half * (go * 2 - 1)), 1)
            out[half:half + tall] = b[half:][np.arange(tall) * half // tall]
        out[half - 1:half + 1] = True
        return out

    def _minutes(self, at, t):
        return str(max(int((at - self.now - t) // 60), 0) or "Due") if at else ""

    def _board(self, page, t):
        f = black()
        with pen(f) as d:
            words(d, 14, 8, self.station, font(36, "New York", "bold"))
            words(d, W - 12, 22, "minutes", font(24, "New York"), 1, 1)
        clock = page * EACH + t
        for n in range(ROWS):
            k = page * ROWS + n
            line, to, at = self.rows[k] if k < len(self.rows) else ("", "", 0)
            to, y = SHORT.get(to, to), TOP + n * STEP
            for kind, (x, wide), new, through in (("line", LINE, line, ["", "M14A", "F"]), ("to", TO, to, ["", *self.places[n:], *self.places[:n]]), ("min", MIN, self._minutes(at, clock), ["", "8", "15", "4", "23"])):
                many = min(len(through), 4 + n)             # how many go by before the right one
                step = (t - .1 * n) / FLIP
                if step < many and new:
                    k0 = max(int(step), 0)
                    new_ = through[k0 + 1] if k0 + 1 < many else new
                    pic = self._turning(kind, through[k0], new_, max(step, 0) - k0)
                elif kind == "min" and at and (at - self.now - clock) % 60 > 60 - FLIP * 2 and new != "Due":       # a minute's just gone by
                    pic = self._turning(kind, self._minutes(at, clock - 1), new, (60 - (at - self.now - clock) % 60) / FLIP / 2)
                else:
                    pic = self._flap(kind, new)
                f[y:y + TALL, x:x + wide] = pic
        return f

    def more(self, n, age):
        """What if you didn't wait: the Citi Bikes at the corner."""
        if not self.bikes:
            return None
        f = black()
        f[224:] = True
        art.stamp(f, art.bigger(icons.BIKE, 3), int(age * 90) % (W + 200) - 100, 236)
        with pen(f) as d:
            words(d, W // 2, 14, "Or ride there", font(36, "New York", "bold"), 1, .5)
            for x, many, what in ((128, self.bikes["bikes"], "bikes"), (384, self.bikes["docks"], "docks")):
                words(d, x, 56, many, font(108, "New York"), 1, .5)
                words(d, x, 172, what, font(36, "New York"), 1, .5)
            d.line((0, 330, W, 330), 0, 3)
        return f
