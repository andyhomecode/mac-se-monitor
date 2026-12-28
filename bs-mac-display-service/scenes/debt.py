"""An application in Macro Econ (macro.py): the national debt clock, on its wall near Times Square, where Seymour Durst put it up in 1989. It's in a window, and the sign turns over now and then.

The Treasury counts once a day; in between, this counts along at the past year's average speed. The slider (tools.py) is for how long somebody waits, and says what that adds."""
import datetime as dt
import time

import numpy as np

from paint import fill, large, pattern, pen, shape, words
from screen import H, W, font
from scenes.tools import DEEP, App, steps

VIEW, STREET = (5, 43, 505, 230), 184                       # the inside of its window, and where the street begins
SIGN = 32, 50, 478, 158
TURN, FACE = .6, 4.4                                        # seconds that the sign takes to turn over, and that each side stays
HOMES = 134e6                                               # American households, roughly
DAY = 86400
WAITS = (("A second", 1), ("A minute", 60), ("An hour", 3600), ("A day", DAY), ("A week", 7 * DAY), ("A month", 30.44 * DAY), ("A year", 365.25 * DAY))


class Debt(App):
    kind, menus, seconds, room, many = "debt", ("File", "Edit", "Borrow", "Owe", "Forget"), 3 * FACE, 160, len(WAITS)
    windows, tool = (((4, 24, 502, 208), "National Debt"),), (DEEP, "While You Wait")

    def __init__(self, d, at):
        self.now, self.since = d["dollars"] + d["dollars_a_second"] * (time.time() - at), time.time()
        self.speed = d["dollars_a_second"]
        self.change, self.day = d["change"], dt.datetime.fromtimestamp(at)
        self.ready()
        f, (left, top, right, foot) = self.still, VIEW
        f[top:foot + 1, left:right] = False
        rng = np.random.default_rng(1989)
        for a, b, y in ((left, 22, 70), (488, right - 1, 56)):                       # the buildings either side
            f[y:STREET, a:b] = pattern(.12)[y:STREET, a:b]
            with pen(f) as p:
                p.rectangle((a, y, b, STREET), None, 1)
                for wy in range(y + 8, STREET - 10, 14):
                    for wx in range(a + 4, b - 5, 8):
                        p.rectangle((wx, wy, wx + 3, wy + 7), int(rng.random() < .45))
        wall = shape([(22, top), (488, top), (488, STREET), (22, STREET)])
        fill(f, wall, "bricks", 1)
        f[wall] ^= True
        x0, y0, x1, y1 = SIGN
        with pen(f) as p:
            p.rectangle((x0 - 3, y0 - 3, x1 + 3, y1 + 3), 0, 1); p.rectangle((x0, y0, x1, y1), 1)
            for x in (80, 190, 322, 432):                   # lamps along the bottom
                p.line((x, y1 + 3, x, y1 + 8), 1, 2); p.polygon([(x - 8, y1 + 13), (x + 8, y1 + 13), (x + 3, y1 + 7), (x - 3, y1 + 7)], 1, 0)
            p.rectangle((left, STREET, right - 1, foot), 0); p.line((left, STREET, right - 1, STREET), 1); p.line((left, STREET + 4, right - 1, STREET + 4), 1)
            for x in range(left, right - 24, 44):
                p.line((x, 208, x + 22, 208), 1, 2)
            p.rectangle((40, STREET - 12, 47, STREET), 1); p.rectangle((38, STREET - 9, 49, STREET - 7), 1)             # a fire hydrant

    def auto(self, t):
        return steps(t, range(self.many), self.seconds / self.many)

    def says(self, n):
        return WAITS[n][0]

    def under(self, n):
        return f"${abs(self.speed) * WAITS[n][1]:,.0f} {'more' if self.speed >= 0 else 'less'}"

    def _digits(self, d, y, text):
        """Light bulbs, in a black window."""
        big, step = font(36, "Monaco"), 22
        w = step * len(text)
        x = (SIGN[0] + SIGN[2]) // 2 - w // 2
        d.rectangle((x - 8, y, x + w + 6, y + 46), 0)
        for n, c in enumerate(text):
            for thick in (0, 1):
                words(d, x + n * step + thick, y + 3, c, big)

    def _sign(self, side):
        """What's painted on the sign: all of it, a family's share, and what the last day did."""
        x0, y0, x1, y1 = SIGN
        f = np.ones((H, W), bool)
        owed = self.now + self.speed * (time.time() - self.since)
        said, number = (("Our National Debt", owed), ("Your family\u2019s share", owed / HOMES), (f"On {self.day:%B %-d}", None))[side]
        with pen(f) as d:
            words(d, (x0 + x1) // 2, y0 + 6, said, font(36, "New York", "bold"), 0, .5)
            if number is None:
                large(d, (x0 + x1) // 2, y0 + 50, f"{'up' if self.change >= 0 else 'down'} ${abs(self.change) / 1e9:,.0f} billion", x1 - x0 - 16, (48, 36), 0, .5, style="bold")
            else:
                self._digits(d, y0 + 53, f"${number:,.0f}")
        return f[y0:y1 + 1, x0:x1 + 1]

    def _taxi(self, d, x, y, way=1):
        s = lambda pts: [(x + way * a, y + b) for a, b in pts]
        d.polygon(s([(-34, 0), (-34, -10), (-22, -12), (-14, -22), (10, -22), (19, -12), (33, -9), (34, 0)]), 1, 0)
        d.polygon(s([(-18, -12), (-12, -19), (-3, -19), (-3, -12)]), 0); d.polygon(s([(1, -12), (1, -19), (8, -19), (14, -12)]), 0)
        d.rectangle((x - 6, y - 27, x + 4, y - 23), 1, 0)
        for k in range(-30, 30, 6):                         # Checker cab
            d.rectangle((x + k, y - 9, x + k + 2, y - 7), 0); d.rectangle((x + k + 3, y - 6, x + k + 5, y - 4), 0)
        for a in (-20, 21):
            cx = x + way * a
            d.ellipse((cx - 7, y - 6, cx + 7, y + 8), 0, 1); d.ellipse((cx - 2, y - 1, cx + 2, y + 3), 1)

    def draw(self, f, at, t, age):
        g, (x0, y0, x1, y1) = f.copy(), SIGN
        side, since = int(t / FACE) % 3, t % FACE
        c = np.cos(np.pi * min(since / TURN, 1)) if t >= FACE else -1
        sign = self._sign(side if c < 0 else (side - 1) % 3)                            # turning over, top to bottom
        tall = max(round(abs(c) * len(sign)), 4)
        if tall < len(sign):
            g[y0:y1 + 1, x0:x1 + 1] = pattern(.1)[y0:y1 + 1, x0:x1 + 1]
        top = y0 + (len(sign) - tall) // 2
        g[top:top + tall, x0:x1 + 1] = sign[np.arange(tall) * len(sign) // tall]
        with pen(g) as d:
            for n, (where, speed) in enumerate(((60, 13), (300, -17), (420, 9))):      # people walking by
                px, foot = (where + t * speed) % (W + 20) - 10, STREET
                step = 3 * np.sin(t * 8 + n)
                d.ellipse((px - 3, foot - 27, px + 3, foot - 21), 1, 0); d.rectangle((px - 3, foot - 20, px + 3, foot - 9), 1, 0)
                d.line((px, foot - 9, px + step, foot), 1, 2); d.line((px, foot - 9, px - step, foot), 1, 2)
            self._taxi(d, W + 60 - (t * 70 + 210) % 700, 202, -1)
            self._taxi(d, (t * 92) % 760 - 120, 222)
        left, top, right, foot = VIEW                       # only what's in the window
        f[top:foot + 1, left:right] = g[top:foot + 1, left:right]
