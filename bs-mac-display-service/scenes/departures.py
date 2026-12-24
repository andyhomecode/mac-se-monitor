"""The F train, the buses and the Citi Bikes, on a departures board whose letters flip over."""
import time

import numpy as np

import art
import feeds
import icons
from paint import black, pen, words
from scenes.gazette import plain
from screen import H, W, font

FPS, SECONDS = 15, 22
ROWS = 6
PARTS = 4, 12, 3                                            # flaps for the line, where to, and minutes
CW, CH, GAP, STEP = 24, 34, 14, 43                          # one flap, the gap between the parts, and from row to row
COLS = sum(PARTS)
LEFT, TOP = (W - COLS * CW - 2 * GAP) // 2 + 1, 82
WHEEL = " ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-:.&"         # the order the flaps come round
SHORT = {"Battery Pk City": "Battery Park", "Abingdon Sq": "Abingdon Sq", "Union Sq": "Union Square"}


class Departures:
    name, fps, seconds, frames = "departures", FPS, SECONDS, FPS * SECONDS
    uses, needs = ("subway", "bus", "citibike"), ("subway",)
    nothing = "there are no F trains. Take a walk."
    box, enter, title = None, "venetian blinds", "Departures"
    loading = "Stand clear of the closing doors\u2026", art.bigger(icons.SUBWAY)

    def __init__(self, sample=False, when=None):
        trains = feeds.facts("subway", sample)[0]["trains"]
        buses = (feeds.maybe("bus", sample) or dict(buses=[]))["buses"]
        self.bikes = feeds.maybe("citibike", sample)
        self.now = time.time()
        rows = [("F", t["to"], t["time"]) for t in trains if t["time"] > self.now + 20][:4]
        rows += [(b["line"].replace("-SBS", ""), b["to"], b["time"]) for b in buses if b["time"] > self.now + 20][:ROWS - len(rows)]
        self.rows = sorted(rows, key=lambda r: r[2])
        self.glyphs = {c: self._flap(c) for c in WHEEL}
        self.x = [LEFT + c * CW + GAP * ((c >= PARTS[0]) + (c >= PARTS[0] + PARTS[1])) for c in range(COLS)]
        self.head = self._head()

    def _head(self):
        f = black()
        with pen(f) as d:
            words(d, LEFT, 12, "Departures", font(36, "New York"))
            words(d, W - LEFT, 14, "East Broadway", font(18, "New York", "bold"), 1, 1)
            if self.bikes:
                b = self.bikes
                words(d, W - LEFT, 38, f"Citi Bikes: {b['bikes']}, {b['electric']} electric. Docks: {b['docks']}", font(9, "Geneva"), 1, 1)
            for c, label in ((0, "Line"), (PARTS[0], "To"), (PARTS[0] + PARTS[1], "Minutes")):
                words(d, self.x[c], 62, label, font(12))
        return f

    @staticmethod
    def _flap(c):
        """A white letter in the middle of a black flap, with room all round. A nick in each side is the hinge."""
        f = np.zeros((CH, CW - 2), bool)
        f[0, 1:-1] = f[-1, 1:-1] = f[1:-1, 0] = f[1:-1, -1] = True
        f[CH // 2 - 2:CH // 2 + 2, [0, -1]] = False
        pic = font(24).picture(c)
        if pic.any():
            across = np.where(pic.any(0))[0]
            pic = pic[:, across[0]:across[-1] + 1][:, :CW - 6]
            down = np.where(font(24).picture("H").any(1))[0]
            pic = pic[down[0]:][:CH - 8]
            y, x = (CH - (down[-1] - down[0] + 1)) // 2, (CW - 2 - pic.shape[1]) // 2
            f[y:y + pic.shape[0], x:x + pic.shape[1]] |= pic[:CH - y]
        return f

    def _words(self, n, t):
        if n >= len(self.rows):
            return " " * COLS
        line, to, at = self.rows[n]
        left = max(int((at - self.now - t) // 60), 0)
        to = plain(SHORT.get(to, to)).upper()[:PARTS[1]]
        return f"{line[:PARTS[0]]:<{PARTS[0]}}{to:<{PARTS[1]}}{left or 'DUE':>{PARTS[2]}}"[:COLS]

    def frame(self, i):
        t = i / FPS
        f = self.head.copy()
        for n in range(ROWS):
            now, before = self._words(n, t), self._words(n, max(t - .3, 0))
            y = TOP + n * STEP
            for c, x in enumerate(self.x):
                ch = now[c] if now[c] in WHEEL else "."
                turned = i * 2 - n * 4 - c                  # each flap starts a little after the last
                moving = turned < WHEEL.index(ch)
                if moving:
                    ch = WHEEL[max(turned, 0)]
                elif before[c] != now[c]:                   # a minute has gone by
                    ch, moving = WHEEL[(i * 7 + c) % len(WHEEL)], True
                flap = self.glyphs[ch]
                f[y:y + CH, x:x + CW - 2] = flap
                if moving:                                  # caught halfway: a line right across
                    f[y + CH // 2 - 1:y + CH // 2 + 1, x:x + CW - 2] = True
        return f
