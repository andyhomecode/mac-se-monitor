"""The headlines, over the phone: Mac Kermit, a modem with a row of red lights, and somebody else's big computer.

The modem dials behind the frog's hello, and takes its time over it when somebody's opened the app, so they can hear it (effects.py). When that goes away, NPR's 1971 logo scrolls by in letters, and then it's straight to the news.
A click on a headline asks the big computer for the start of the story."""
import datetime as dt

import numpy as np

import art
import effects
import feeds
import macui
from paint import clause, pen, plain, sentences, words, wrapped
from screen import W, font

FPS, MOST = 15, 7
BOX = 6, 24, 500, 252
LEFT, TOP, TALL, ACROSS = 14, 47, 226, 476
SMALL, BIG = 15, 32                                         # how tall a line is, for the logo and for the news
HELLO, HELLO_BOX = 3, (106, 92, 300, 100)                   # seconds the frog's box stays up, and where
MODEM = 86, 288, 340, 44
SPEED, READ = 45, 3.2                                       # letters a second (a real one did 240, but you couldn't read it), and seconds to read each
LOGO = r"""
     .############.
     ##          ##
     ##          ##
     ##          ##
     ##          ##
##  ##'          '##  ##
##  ##.          .##  ##
###  ##          ##  ###    .########.   .########.   .########.
 ##  ##          ##  ##     ##      ##   ##      ##   ##      ##
 ##  ##          ##  ##     ##      ##   ##      ##   ##
 ##  ##          ##  ##     ##      ##   ##      ##   ##
 ##  '############'  ##     ##      ##   ##      ##   ##
  '########  ########'      ##      ##   ## '#####'   ##
         ##  ##                          ##
                                         ##
                                         ##"""             # after NPR's, 1971


class News:
    name, fps = "news", FPS
    has_more = lambda self, n: self.heads[n].lower() in self.more
    uses = needs = "news",
    box, title = BOX, "Modem"

    def __init__(self, sample=False, when=None):
        d, at, _ = feeds.facts("news", sample)
        self.type, self.large, small = font(12, "Monaco"), font(24, "Monaco"), font(9, "Geneva")
        self.page = macui.desktop(("File", "Edit", "Settings", "Remote", "Log"), open="news")
        self.inside = macui.window(self.page, *BOX, "Kermit 0.9(40)")
        x, y, w, h = MODEM
        with pen(self.page) as p:
            p.line((x + w - 30, y, x + w - 20, 276), 0, 2)
            p.rectangle((x + 3, y + 3, x + w + 2, y + h + 2), 0)
            p.rectangle((x, y, x + w, y + h), 1, 0); p.rectangle((x + 8, y + 8, x + w - 86, y + 36), 0)
            words(p, x + w - 78, y + 9, "Wonder", font(12), 0); words(p, x + w - 78, y + 23, "Modem 2400", small, 0)
            for k, name in enumerate(("HS", "AA", "CD", "OH", "RD", "SD", "TR", "MR")):
                words(p, x + 27 + k * 30, y + 24, name, small, 1, .5)

        self.day, self.din = dt.datetime.fromtimestamp(at), effects.Din()
        self.heads = [plain(h) for h in d["headlines"][:MOST]]
        self.more = {plain(s["title"]).lower(): plain(s["words"]) for s in d.get("stories") or ()}
        self._call(False)

    def hands_on(self, by_hand):
        self._call(by_hand)

    def _call(self, slowly):
        """All of it, from the first number. slowly: with time for the modems to sing to each other."""
        # What gets typed, how tall each line is, and when each letter arrives. "you" is slower than the computer at the other end.
        self.shown, self.tall, self.when, self.starts, self.noise, t = [], [], [], [], [], .2

        def send(text, speed=SPEED, wait=0., you=False, tall=BIG):
            nonlocal t
            for line in text.split("\n"):
                self.shown.append(line)
                self.tall.append(tall)
                self.when.append(t + np.arange(len(line)) / speed)
                self.starts.append(t)
                self.noise.append((t, t + len(line) / speed, you))
                t += len(line) / speed
            t += wait
        number = "ATDT 212 555-1988"
        send(number, 14, effects.CONNECTED - len(number) / 14 if slowly else .7, True)
        send("CONNECT 2400")
        self.online, self.hello = t, max(t + .4, HELLO)     # connected by the time the frog goes
        t = self.hello
        send(LOGO, 420, 1.2, tall=SMALL)
        send(f"\nNATIONAL PUBLIC RADIO\n{self.day:%A, %B %-d}", 60, .6)
        self.ends = []
        for n, head in enumerate(self.heads, 1):
            send("", tall=SMALL)
            send("\n".join(wrapped(f"{n}. {head}", self.large, ACROSS)))
            self.ends.append(t)
            t += READ
        send("\n+++ NO CARRIER", 9, 1.6)
        self.off = t - 1.6
        self.frames = round(t * FPS)
        self.seconds = t

    @staticmethod
    def _hello(f):
        """What Kermit says when it starts up: who it is, with the frog."""
        x, y, w, h = HELLO_BOX
        with pen(f) as d:
            macui.alert(d, w, h, x, y)
            words(d, x + 100, y + 20, "Mac Kermit", font(18, "New York", "bold"), 0)
            words(d, x + 100, y + 45, "Version 0.9(40), 1988", font(12), 0)
            words(d, x + 100, y + 65, "Columbia University, New York", font(9, "Geneva"), 0)
        art.stamp(f, art.bigger(art.kermit()), x + 20, y + 18)

    def _draw(self, rows, i, typing, lit):
        """The terminal with rows of (text, how tall) on it, the newest at the bottom, and the modem's lights."""
        f = self.page.copy()
        y = min(TOP, TOP + TALL - sum(tall for _, tall in rows))
        with pen(f) as d:
            x = LEFT
            for text, tall in rows:
                if y >= TOP:
                    d.text((LEFT, y), text, 0, self.large if tall == BIG else self.type)        # not words(), which closes up the logo's spaces
                y += tall
            if rows and (typing or i // 7 % 2):
                text, tall = rows[-1]
                big = tall == BIG
                x = LEFT + int((self.large if big else self.type).getlength(text)) + 1
                y -= tall
                d.rectangle((x, y + 1 + big, x + 6 + 6 * big, y + 12 + 13 * big), 0)
            for k, name in enumerate(("HS", "AA", "CD", "OH", "RD", "SD", "TR", "MR")):
                x, y = MODEM[0] + 21 + k * 30, MODEM[1] + 14
                d.rectangle((x, y, x + 12, y + 5), int(name in lit), 1)
        return f

    def frame(self, i):
        self.din.follow("call", i / FPS, [(.2, "Modem"), (self.off, "Hang Up")])
        return self._at(i)

    def _at(self, i):
        t = i / FPS
        rows = [(line[:int(np.searchsorted(at, t, "right"))], tall) for line, tall, at, a in zip(self.shown, self.tall, self.when, self.starts) if a <= t]
        lit = {"TR", "MR", "HS"}
        for a, b, you in self.noise:
            if a <= t < b and i % 3:
                lit.add("SD" if you else "RD")
        if self.online < t < self.off:
            lit.add("CD")
        if .2 < t < self.off:
            lit.add("OH")
        f = self._draw(rows, i, any(a <= t < b for a, b, _ in self.noise), lit)
        if t < self.hello:
            self._hello(f)
        return f

    # -- by hand: a headline at a time --------------------------------------------

    paged, settle = True, None

    def stops(self):
        return len(self.heads)

    def first_stop(self, i):
        return sum(e + READ <= i / FPS for e in self.ends[:-1])

    def pick(self, n, opened, t, age):
        """A headline, just as it's come in. Opened, we ask for the story."""
        if not opened:
            i = round((self.ends[n] - .4 + min(age, .4)) * FPS) + 1
            return self._at(i + int(max(age - .4, 0) * FPS) // 7 % 2 * 7 if age > .4 else i)
        ask = f"READ {n + 1}"
        text, most = self.more.get(self.heads[n].lower()), (TALL - BIG - SMALL) // BIG
        if text:
            text = clause(sentences(text, 3, self.large, ACROSS, most), self.large, ACROSS, most)
        rows, left = [(ask[:int(age * 14)], BIG)], int((age - .9) * 60)
        if left > 0:
            rows.append(("", SMALL))
            for row in wrapped(text or "THAT STORY HASN\u2019T COME IN YET.", self.large, ACROSS):
                rows.append((row[:left], BIG))
                left -= len(row)
                if left <= 0:
                    break
        typing = age < .5 or age > .9 and left <= 0
        return self._draw(rows, int(t * FPS), typing, {"TR", "MR", "HS", "CD", "OH"} | ({"SD"} if age < .5 else {"RD"} if typing else set()))
