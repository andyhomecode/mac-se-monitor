"""Wanted: the rats of 10002. A poster for each building where the city's last inspection found them.

The address, the day and what the inspector said are the city's. The rats' names are ours: nobody's been able to ask. These are real buildings, so nothing
here says more about one than the city did. A click says whether it was the first look, or the second. Then the lineup, with how many buildings in all."""
import datetime as dt
import hashlib

import numpy as np

import art
import cryptids
import feeds
import icons
from paint import black, fill, large, pattern, pen, shape, words, wrapped
from scenes.slides import Slides
from screen import H, W, font

FPS, EACH, MOST = 15, 7, 6
NAMES = ("Big Cheese", "Whiskers", "Two-Tail Tony", "Crumbs", "The Professor", "Lefty", "Slim", "Nibbles", "Dutch", "Mister Pink", "The Duchess", "Pizza Pete", "Subway Sal", "Knuckles", "Little Caesar", "Scurry Mary",
         "The Accountant", "Baby Face", "Greasy Thumb", "Delancey Dan", "Midnight", "Fingers", "Uncle Morty", "Lucky")


HEAD = (11, 22), (17, 12), (29, 9), (41, 12), (47, 22), (43, 32), (35, 46), (29, 51), (23, 46), (15, 32)


def alias(address):
    """The same rat for the same building, every time."""
    return int(hashlib.md5(address.encode()).hexdigest(), 16)


def rat(size=1, hat=0, blink=False, twitch=0):
    """(ink, mask) of a rat, sitting up and looking right at you, 62 x 80 at size 1. hat: none, a fedora, an eyepatch, a bow, a scar."""
    k = size
    P = lambda pts: [(x * k, y * k) for x, y in pts]
    E = lambda x, y, rx, ry: tuple(v * k for v in (x - rx, y - ry, x + rx, y + ry))

    def fur(s, l):                                          # the gray parts
        s(E(29, 60, 19, 18), 1, "ellipse"); s(E(29, 63, 11, 13), 0, "ellipse")
        for x in (13, 45):
            s(E(x, 15, 10, 10), 1, "ellipse"); s(E(x, 15, 5, 5), 0, "ellipse")
        s(P(HEAD)); s(P([(22, 38), (29, 34), (36, 38), (33, 50), (29, 52), (25, 50)]), 0)

    def paint(s, l):
        l(P([(40, 70), (52, 74), (58, 66), (54, 56), (58, 48)]), 0, 5 * k); l(P([(40, 70), (52, 74), (58, 66), (54, 56), (58, 48)]), 1, 2 * k)                    # tail
        s(E(29, 60, 19, 18), 1, "ellipse"); s(E(29, 63, 11, 13), 0, "ellipse"); s(E(29, 63, 10, 12), 1, "ellipse")
        for x in (17, 41):                                  # feet
            s(E(x, 75, 8, 3), 1, "ellipse")
        for x in (13, 45):                                  # ears
            s(E(x, 15, 10, 10), 1, "ellipse"); s(E(x, 15, 5, 5), 0, "ellipse")
        s(P(HEAD))
        for x in (20, 38):
            if blink:
                l(P([(x - 4, 26), (x + 4, 26)]), 0, k)
            else:
                s(E(x, 25, 5, 5.5), 1, "ellipse"); s(E(x, 25, 3.5, 4), 0, "ellipse"); s(E(x + 1, 24, 1, 1), 1, "ellipse")
        s(E(29, 43, 3.5, 2.5), 0, "ellipse")
        s(P([(26, 50), (32, 50), (32, 56), (26, 56)])); l(P([(29, 50), (29, 56)]), 0, max(k // 2, 1))                                    # teeth
        for way in (-1, 1):
            for n in (-1, 0, 1):
                l(P([(29 + way * 7, 42 + n * 2), (29 + way * 23, 41 + n * 5 + twitch * way)]), 0, max(k // 2, 1))
        for x in (20, 38):                                  # hands
            s(E(x, 58, 4, 3), 1, "ellipse")
        if hat == 1:
            s(P([(6, 13), (52, 13), (50, 17), (8, 17)]), 0); s(P([(15, 13), (17, 1), (27, 3), (41, 1), (43, 13)]), 0); l(P([(16, 10), (42, 10)]), 1, 2 * k)
        elif hat == 2:
            l(P([(12, 17), (47, 30)]), 0, 2 * k); s(E(38, 26, 6, 6), 0, "ellipse")
        elif hat == 3:
            s(P([(29, 9), (18, 3), (18, 15)]), 0); s(P([(29, 9), (40, 3), (40, 15)]), 0); s(E(29, 9, 3, 3), 1, "ellipse")
        elif hat == 4:
            l(P([(33, 14), (43, 34)]), 0, k); [l(P([(x - 3, y + 1), (x + 3, y - 1)]), 0, k) for x, y in ((35, 18), (38, 24), (41, 30))]
    (ink, mask), (gray, _) = art._draw(62 * k, 80 * k, paint), art._draw(62 * k, 80 * k, fur)
    gy, gx = np.indices(ink.shape)
    return ink & ~(gray & (gy % 4 < 2) & ((gx + gy // 4 * 2) % 4 < 2)) if k > 1 else ink, mask


class Rats(Slides):
    name, fps = "rats", FPS
    short, turns, extra_for = (0,), True, 7
    uses = needs = "rats",
    box, enter, title = None, "wipe", "Rat Patrol"
    loading = "Setting out the cheese\u2026", art.bigger(icons.RAT)

    def __init__(self, sample=False, when=None):
        d, _, _ = feeds.facts("rats", sample, when)
        self.d, self.rats = d, d["rats"][:MOST]
        if not d["looked"]:
            raise feeds.Nothing("no inspections")
        taken, self.names, self.hats = set(), [], []
        for r in self.rats:                                 # no two alike
            n = alias(r["address"])
            while n % len(NAMES) in taken:
                n += 1
            taken.add(n % len(NAMES))
            self.names.append(NAMES[n % len(NAMES)])
            hat = n // 97 % 5
            self.hats.append((hat + 1) % 5 if self.hats[-1:] == [hat] else hat)
        self.wall = {}
        self.visitor = cryptids.Somebody(6, ("jackalope",))
        self.lay_out([self._lineup] + [lambda t, n=n: self._poster(n, t) for n in range(len(self.rats))], EACH)

    def _still(self, n):
        if n in self.wall:
            return self.wall[n]
        r, f = self.rats[n], ~pattern("bricks")
        day = dt.date.fromisoformat(r["date"])
        with pen(f) as d:
            d.rectangle((14, 12, 510, 341), 0); d.rectangle((8, 5, 503, 335), 1, 0, 2); d.rectangle((14, 11, 497, 329), None, 0)
            for x in (20, 485):                             # nails
                d.ellipse((x, 16, x + 6, 22), 0)
            words(d, 256, 6, "WANTED", font(72, "New York", "bold"), 0, .5)
            d.line((26, 88, 486, 88), 0, 3)
            name = f"\u201c{self.names[n]}\u201d"
            large(d, 344, 96, name if font(36, "New York").getlength(name) <= 304 else self.names[n], 304, (48, 36, 24), 0, .5)
            words(d, 344, 152, "Last seen at", font(24, "New York"), 0, .5)
            y = 182
            big = next((font(s, "New York", "bold") for s in (36, 24) if all(font(s, "New York", "bold").getlength(w) <= 296 for w in wrapped(r["address"], font(s, "New York", "bold"), 296))
                        and len(wrapped(r["address"], font(s, "New York", "bold"), 296)) < 3), font(24, "New York", "bold"))
            for w in wrapped(r["address"], big, 296)[:2]:
                words(d, 344, y, w, big, 0, .5)
                y += big.line
            words(d, 344, 290, f"{day:%A, %b %-d}", font(24, "New York"), 0, .5)
            d.rectangle((28, 100, 186, 318), 1, 0, 3)
        where = shape((32, 104, 182, 314), "rectangle")
        fill(f, where, .72)
        self.wall[n] = f
        return f

    def _poster(self, n, t):
        f = self._still(n).copy()
        blink = t % 3.1 > 2.95
        pic = rat(2, self.hats[n], blink, 1.5 * np.sin(t * 9) if t % 2.5 < .6 else 0)
        h, w = pic[0].shape
        art.stamp(f, pic, 107 - w // 2 + 3, 314 - h)
        return f

    def _lineup(self, t):
        """Five of them, against the wall with the feet and inches on it."""
        f = black()
        with pen(f) as d:
            large(d, W / 2, 0, f"{self.d['found']} buildings with rats", W - 12, (48, 36), 1, .5, style="bold")
            words(d, W / 2, 58, f"of {self.d['looked']:,} looked at in {self.d['days']} days", font(24, "New York"), 1, .5)
            d.rectangle((0, 94, W, 330), 1)
            for k in range(5):
                y = 118 + k * 44
                d.line((0, y, W, y), 0, 2)
                words(d, 4, y - 26, f"{10 - k * 2}\u201d", font(24, "New York"), 0)
            d.rectangle((0, 326, W, H), 0)
        other = self.visitor.now(t)                         # one of these isn't like the others
        for k in range(5):
            blink = (t + k * .7) % 3.3 > 3.1
            pic = rat(2, k, blink, 1.5 * np.sin(t * 9 + k) if (t + k) % 3 < .5 else 0)
            if other and k == 3:
                pic = art.bigger(cryptids.look(other), 2)
            h, w = pic[0].shape
            come = min(max((t - k * .15) / .4, 0), 1)      # they shuffle in
            x = 268 + (k - 2) * 86 - w // 2 - round((1 - come) * 560)
            art.stamp(f, pic, x, 330 - h + (4 if come < 1 and int(t * 12) % 2 else 0))
        return f

    def more(self, n, age):
        f = black()
        with pen(f) as d:
            if n:
                r = self.rats[n - 1]
                words(d, W / 2, 20, "Inspector\u2019s report", font(36, "New York", "bold"), 1, .5); d.line((40, 68, W - 40, 68), 1, 2)
                rows = ("The city had been", "here before,", "and came back", "to check.", "So did the rat.") if r["again"] else ("The city\u2019s first look", "found signs of rats.")
                y = 86 if len(rows) > 3 else 130
                for w in rows:
                    words(d, W / 2, y, w, font(36, "New York"), 1, .5)
                    y += 46
                if not r["again"]:
                    words(d, W / 2, y + 16, "They\u2019ll be back. Both of them.", font(24, "New York"), 1, .5)
                return f
            words(d, W / 2, 6, f"The last {self.d['days']} days", font(36, "New York", "bold"), 1, .5); d.line((40, 54, W - 40, 54), 1, 2)
            for k, (many, what) in enumerate(((self.d["passed"], "had none"), (self.d["found"], "had rats"), (self.d["baited"], "got rat bait"))):
                words(d, 210, 66 + k * 86, f"{many:,}", font(72, "New York", "bold"), 1, 1); words(d, 232, 94 + k * 86, what, font(36, "New York"))
        return f
