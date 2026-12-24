"""The headlines, over the phone: MacTerminal, a modem with a row of red lights, and somebody else's big computer."""
import datetime as dt

import numpy as np

import art
import feeds
import icons
import macui
from paint import pen, plain, wrap, words
from screen import W, font

FPS, MOST = 15, 9
BOX = 6, 24, 500, 252
LEFT, TOP, ROWS, STEP = 14, 47, 15, 15
MODEM = 86, 288, 340, 44
SPEED = 75                                                  # letters a second. A real one did 240, but you couldn't read it


class News:
    name, fps = "news", FPS
    uses = needs = "news",
    box, title = BOX, "News"

    def __init__(self, sample=False, when=None):
        d, at, _ = feeds.facts("news", sample)
        self.type, small = font(12, "Monaco"), font(9, "Geneva")
        across = (BOX[2] - 34) // int(self.type.getlength("m"))
        self.page = macui.desktop(("File", "Edit", "Commands", "Phone"), open="news")
        self.inside = macui.window(self.page, *BOX, "MacTerminal")
        x, y, w, h = MODEM
        with pen(self.page) as p:
            p.line((x + w - 30, y, x + w - 20, 276), 0, 2)
            p.rectangle((x + 3, y + 3, x + w + 2, y + h + 2), 0)
            p.rectangle((x, y, x + w, y + h), 1, 0); p.rectangle((x + 8, y + 8, x + w - 86, y + 36), 0)
            words(p, x + w - 78, y + 9, "Wonder", font(12), 0); words(p, x + w - 78, y + 23, "Modem 2400", small, 0)
            for k, name in enumerate(("HS", "AA", "CD", "OH", "RD", "SD", "TR", "MR")):
                words(p, x + 27 + k * 30, y + 24, name, small, 1, .5)

        # What gets typed, and when each letter arrives. "you" is slower than the computer at the other end.
        self.shown, self.when, self.noise, t = [], [], [], .5
        day = dt.datetime.fromtimestamp(at)

        def send(text, speed=SPEED, wait=0., you=False):
            nonlocal t
            for line in text.split("\n"):
                self.shown.append(line)
                self.when.append(t + np.arange(len(line)) / speed)
                self.noise.append((t, t + len(line) / speed, you))
                t += len(line) / speed
            t += wait
        send("ATDT 212 555-1988", 14, 1.1, True)
        send("CONNECT 2400", wait=.4)
        self.online = t
        send(f"\nWELCOME TO NATIONAL PUBLIC RADIO\n{day:%A, %B %-d, %-I:%M %p}\n", wait=.5)
        send("news", 8, .4, True)
        self.shown[-1] = "> news"; self.when[-1] = np.r_[self.when[-1][0] - .3, self.when[-1][0] - .3, self.when[-1]]
        for n, head in enumerate(d["headlines"][:MOST], 1):
            rows, row = [], f"{n}."
            for word in plain(head).split():
                if len(row) + 1 + len(word) > across:
                    rows.append(row); row = ""
                row += (" " if row else "") + word
            send("\n" + "\n".join(rows + [row]), wait=1.7)
        send("\n*** END OF NEWS. HAVE A NICE DAY.", wait=.8)
        send("+++ NO CARRIER", 9, 1.6)
        self.off = t - 1.6
        self.frames = round(t * FPS)
        self.seconds = t

    def frame(self, i):
        t = i / FPS
        f = self.page.copy()
        so_far = [line[:int(np.searchsorted(at, t, "right"))] for line, at in zip(self.shown, self.when)]
        n = sum(a <= t for a, _, _ in self.noise)
        so_far = so_far[max(n - ROWS, 0):n]
        lit = {"TR", "MR", "HS"}
        for a, b, you in self.noise:
            if a <= t < b and i % 3:
                lit.add("SD" if you else "RD")
        if self.online - .4 < t < self.off:
            lit.add("CD")
        if .5 < t < self.off:
            lit.add("OH")
        with pen(f) as d:
            for k, line in enumerate(so_far):
                words(d, LEFT, TOP + k * STEP, line, self.type, 0)
            k, last = max(len(so_far) - 1, 0), so_far[-1] if so_far else ""
            if i // 7 % 2 or any(a <= t < b for a, b, _ in self.noise):
                x = LEFT + int(self.type.getlength(last)) + 1
                d.rectangle((x, TOP + k * STEP + 1, x + 6, TOP + k * STEP + 12), 0)
            for k, name in enumerate(("HS", "AA", "CD", "OH", "RD", "SD", "TR", "MR")):
                x, y = MODEM[0] + 21 + k * 30, MODEM[1] + 14
                d.rectangle((x, y, x + 12, y + 5), int(name in lit), 1)
        return f
