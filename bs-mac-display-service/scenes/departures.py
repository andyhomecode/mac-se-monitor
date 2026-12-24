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
ROWS, COLS = 9, 28
CW, CH = 17, 25                                             # one flap
LEFT, TOP = 18, 74
WHEEL = " ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-:.&"         # the order the flaps come round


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
        self.rows = [("F", t["to"], t["time"]) for t in trains if t["time"] > self.now + 20][:5]
        lately = [b for b in buses if b["time"] > self.now + 20]
        self.rows += [(b["line"].replace("-SBS", ""), b["to"], b["time"]) for b in lately][:ROWS - len(self.rows)]
        self.rows.sort(key=lambda r: r[2])
        self.glyphs = {c: self._flap(c) for c in WHEEL}
        self.before = [" " * COLS] * ROWS
        self.first = [self._words(n, 0) for n in range(ROWS)]
        self.head = self._head()

    def _head(self):
        f = black()
        with pen(f) as d:
            words(d, LEFT, 10, "Departures", font(36, "New York"))
            words(d, W - LEFT, 12, "East Broadway", font(18, "New York", "bold"), 1, 1)
            if self.bikes:
                b = self.bikes
                words(d, W - LEFT, 36, f"Citi Bikes: {b['bikes']}, {b['electric']} electric. Docks: {b['docks']}", font(9, "Geneva"), 1, 1)
            for x, label in ((0, "LINE"), (5, "TO"), (21, "MINUTES")):
                words(d, LEFT + x * CW, 60, label, font(9, "Geneva"))
        return f

    def _flap(self, c):
        """A white letter on a black flap, split across the middle."""
        f = np.zeros((CH, CW), bool)
        pic = font(24, "Monaco", "bold").picture(c)
        pic = pic[:, :15]
        f[0:min(pic.shape[0], CH), 1:1 + pic.shape[1]] |= pic[:CH, :CW - 1]
        return f

    def _words(self, n, t):
        if n >= len(self.rows):
            return " " * COLS
        line, to, at = self.rows[n]
        left = max(int((at - self.now - t) // 60), 0)
        say = f"{left:>3} MIN" if left else "DUE"
        return f"{line[:4]:<5}{plain(to).upper()[:15]:<16}{say:>7}"[:COLS].ljust(COLS)

    def frame(self, i):
        t = i / FPS
        f = self.head.copy()
        for n in range(ROWS):
            late = self._words(n, t)
            y = TOP + n * (CH + 4)
            for c in range(COLS):
                ch = late[c] if late[c] in WHEEL else "."
                x = LEFT + c * CW
                goal = WHEEL.index(ch)
                turned = i * 2 - n * 4 - c                  # each flap starts a little after the last
                shown, half = ch, False
                if turned < goal:
                    shown, half = WHEEL[max(turned, 0)], True
                else:                                       # a minute has gone by
                    was = self._words(n, max(t - .3, 0))[c]
                    if was != late[c]:
                        shown, half = WHEEL[(i * 7 + c) % len(WHEEL)], True
                if c in (4, 20):                            # the gaps between columns
                    continue
                f[y:y + CH, x:x + CW - 1] = self.glyphs[shown][:, :CW - 1]
                f[y - 1, x:x + CW - 2] = True; f[y + CH, x:x + CW - 2] = True
                f[y:y + CH, x - 1] = f[y:y + CH, x + CW - 2] = True
                f[y + CH // 2, x:x + CW - 2] = half
        return f
