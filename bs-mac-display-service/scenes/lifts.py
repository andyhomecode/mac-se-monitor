"""Elevators and escalators that don't: how many of the subway's are out, where, and the buildings people call 311 about."""
import datetime as dt

import numpy as np

import art
import feeds
import icons
from paint import black, large, paragraph, pen, words
from screen import H, W, font

FPS, EACH, MOST = 15, 6, 5                                   # MOST: broken ones to show when nobody's choosing
SHAFT = 14, 176                                             # the shaft, left and right
RIDERS = "n", "z", "m", "o", "~", "c", "e"                  # who's stuck today: people, the dogcow, a baby, a duck, a frog, a turtle
LEFT = "nz~e"                                               # the ones Kare drew looking left
SHORT = {"Staten Island": "S.I.", "Manhattan": "Manh.", "Brooklyn": "Bklyn"}
SAYS = "Help?", "Hello?", "Again?", "Moof!", "Anyone?", "Hmm."


def clock(t, now):
    a, b = dt.datetime.fromtimestamp(t), dt.datetime.fromtimestamp(now)
    away = (a.date() - b.date()).days
    return f"{a:%-I %p}" if not away else "tomorrow" if away == 1 else "yesterday" if away == -1 else f"{a:%A}" if 1 < away < 7 else f"{a:%b %-d}"


class Lifts:
    name, fps = "lifts", FPS
    most = 120
    uses = needs = "lifts",
    nothing = "going down."
    box, enter, title = None, "barn door", "Elevators"
    loading = "Taking the stairs\u2026", art.bigger(icons.LIFT)

    def __init__(self, sample=False, when=None):
        self.d, self.now, _ = feeds.facts("lifts", sample)
        d = self.d
        self.out = sorted(d["subway"], key=lambda o: o["kind"] == "escalator")        # elevators first: they matter more
        self.pages = [(self._dial, None)] + [(self._stuck, k) for k in range(len(self.out))]
        extra = []
        if d.get("worst"):
            extra.append((self._worst, d["worst"][0]))
        if d.get("boroughs"):
            extra.append((self._boroughs, None))
        at = len(self.pages)
        self.pages += extra
        lifts = [k + 1 for k, o in enumerate(self.out) if o["kind"] == "elevator"][:MOST - 1]
        stairs = [k + 1 for k, o in enumerate(self.out) if o["kind"] == "escalator"][:MOST - len(lifts)]
        self.tour = [0, *lifts, *stairs, *range(at, len(self.pages))]
        self.seconds = EACH * len(self.tour)
        self.frames = FPS * self.seconds

    def _dial(self, f, _, t):
        """The dial over an old elevator's doors. The arrow stops at how many are out."""
        n = len(self.out)
        lifts = sum(o["kind"] == "elevator" for o in self.out)
        top = max(40, -(-n // 10) * 10)
        cx, cy, r = 256, 190, 164
        with pen(f) as d:
            d.pieslice((cx - r - 10, cy - r - 10, cx + r + 10, cy + r + 10), 180, 360, 1); d.pieslice((cx - r, cy - r, cx + r, cy + r), 180, 360, 0)
            d.pieslice((cx - r + 5, cy - r + 5, cx + r - 5, cy + r - 5), 180, 360, 1)
            for k in range(0, top + 1, top // 40 or 1):
                a = np.pi * (1 - k / top)
                long = 18 if k % 10 == 0 else 8
                d.line([(cx + q * np.cos(a), cy - q * np.sin(a)) for q in (r - 8, r - 8 - long)], 0, 3 if k % 10 == 0 else 1)
                if k % 10 == 0:
                    words(d, cx + (r - 44) * np.cos(a), cy - (r - 44) * np.sin(a) - 16 * (0 < k < top) - 24 * (k in (0, top)), k, font(24, "New York", "bold"), 0, .5)
            swing = min(t / 2.2, 1)
            k = n * (1 - (1 - swing) ** 3) + (np.sin(t * 9) * 1.2 if swing < 1 else np.sin(t * 9) * .3)
            a = np.pi * (1 - np.clip(k, 0, top) / top)
            d.line([(cx, cy), (cx + (r - 30) * np.cos(a), cy - (r - 30) * np.sin(a))], 0, 7)
            tip = [(cx + q * np.cos(a + b), cy - q * np.sin(a + b)) for q, b in ((r - 14, 0), (r - 40, .09), (r - 40, -.09))]
            d.polygon(tip, 0)
            d.ellipse((cx - 16, cy - 16, cx + 16, cy + 16), 0); d.ellipse((cx - 6, cy - 6, cx + 6, cy + 6), 1)
            d.rectangle((0, cy + 1, W, cy + 17), 0); d.rectangle((cx - r - 24, cy + 4, cx + r + 24, cy + 10), 1)
            words(d, 256, 208, f"{n} out of order" if n else "All of them work!", font(48, "New York", "bold"), 1, .5)
            words(d, 256, 268, f"{lifts} subway elevators," if n else "Quick, before", font(24, "New York"), 1, .5)
            words(d, 256, 298, f"{n - lifts} escalators" if n else "they notice.", font(24, "New York"), 1, .5)

    def _stuck(self, f, n, t):
        o = self.out[n]
        (self._stairs if o["kind"] == "escalator" else self._shaft)(f, n, t)
        with pen(f) as d:
            x, wide = 200, 304
            y = paragraph(d, x, 6, o["station"], wide, 92, (36, 24, 18)) + 6
            for k, line in enumerate(o["lines"][:9]):       # the lines, as on the signs
                long = len(line) > 1
                if x + k * 33 + (60 if long else 30) > W:
                    break
                if long:
                    words(d, x + k * 33 + 5, y, line, font(24, "New York"))
                    break
                d.ellipse((x + k * 33, y, x + k * 33 + 29, y + 29), 1)
                words(d, x + k * 33 + 15, y, line, font(24, "Geneva", "bold"), 0, .5)
            y += 40
            big = font(24, "New York")
            words(d, x, y, f"{o['kind'].capitalize()} out", font(24, "New York", "bold"))
            if o["since"]:
                words(d, x, y + 30, f"since {clock(o['since'], self.now)}.", big)
            if o["until"]:
                words(d, x, y + 72, f"Back {'by ' if o['until'] - self.now < 86400 else ''}{clock(o['until'], self.now)},", big)
                words(d, x, y + 102, "they say.", big)
            if o["why"] and y + 176 < H:
                large(d, x, y + 144, o["why"], wide, (24, 18))

    def _shaft(self, f, n, t):
        """A cab, stuck between two floors."""
        left, right = SHAFT
        mid = (left + right) // 2
        rng = np.random.default_rng(n)
        tug = t % 3
        shake = 3 * np.sin(t * 40) * (tug < .5)             # it tries again now and then
        cab = 118 + round(shake) + round(6 * max(.5 - tug, 0))
        with pen(f) as d:
            d.rectangle((left, 0, right, H), 0, 1, 2)
            for y in (92, 206, 320):                        # the floors, with doors at the side
                d.rectangle((left, y, left + 14, y + 5), 1); d.rectangle((right - 14, y, right, y + 5), 1)
            d.ellipse((mid - 18, -12, mid + 18, 24), 0, 1, 3)
            a = shake / 6
            d.line((mid - 14 * np.cos(a), 6 - 14 * np.sin(a), mid + 14 * np.cos(a), 6 + 14 * np.sin(a)), 1, 2)
            for dx in (-5, 5):                              # the cable, fraying
                d.line((mid + dx, 20, mid + dx, cab - 14), 1)
            for k in range(5):
                y = 44 + k * 9
                d.line((mid + 5, y, mid + 13, y - 6), 1)
            d.polygon([(mid - 26, cab), (mid, cab - 16), (mid + 26, cab)], 1)
            d.rectangle((left + 18, cab, right - 18, cab + 116), 1); d.rectangle((left + 23, cab + 5, right - 23, cab + 111), 0, 1)
            d.rectangle((left + 24, cab + 86, right - 24, cab + 88), 1)
        who = rng.permutation(len(RIDERS))[:2]
        for k, r in enumerate(who):
            pic = art.cairo(RIDERS[r], 2, night=True)
            if pic[0].shape[1] > 58:
                pic = art.cairo(RIDERS[r], 1, night=True)
            hop = 5 * (int(t * 3 + k) % 4 == 0)
            art.stamp(f, pic, left + 28 + k * 54 + (54 - pic[0].shape[1]) // 2, cab + 110 - pic[0].shape[0] - hop)
        if t % 3 > 1:
            with pen(f) as d:
                word = "Moof!" if RIDERS[who[0]] == "z" else SAYS[n % 3]
                w = font(24, "New York", "bold").getlength(word)
                d.rounded_rectangle((mid - w / 2 - 10, cab + 12, mid + w / 2 + 10, cab + 42), 10, 1)
                d.polygon([(mid - 16, cab + 41), (mid - 26, cab + 52), (mid - 4, cab + 41)], 1)
                words(d, mid, cab + 10, word, font(24, "New York", "bold"), 0, .5)

    def _stairs(self, f, n, t):
        """An escalator is never broken. It's stairs."""
        with pen(f) as d:
            d.line([(0, 336), (190, 128)], 1, 4)
            for k in range(11):
                x, y = k * 18 - 6, 330 - k * 20
                d.line([(x, y + 20), (x, y), (x + 18, y)], 1, 3)
            d.line([(0, 250), (190, 42)], 1, 6)
            d.rectangle((20, 14, 128, 74), 1); d.line((44, 74, 44, 100), 1, 3); d.line((104, 74, 104, 100), 1, 3)
            words(d, 74, 14, "Now", font(24, "New York", "bold"), 0, .5); words(d, 74, 42, "Stairs", font(24, "New York", "bold"), 0, .5)
        step = int(t * 1.4) % 8                             # someone climbs, a step at a time, puffing
        who = RIDERS[(n * 3) % len(RIDERS)]
        pic = art.cairo(who, 2, night=True)
        if who in LEFT:                                     # they're going right
            pic = tuple(a[:, ::-1] for a in pic)
        x, y = 12 + step * 18, 310 - step * 20
        art.stamp(f, pic, x, y - pic[0].shape[0] - 3 * (t * 1.4 % 1 < .3))
        if t * 1.4 % 1 > .6:
            with pen(f) as d:
                high = y - min(pic[0].shape[0], 32)         # out of breath, just behind whoever it is, and under the handrail
                for k in range(3):
                    d.ellipse((x - 6 - k * 6, high + 6 - k * 5, x - 2 - k * 5, high + 10 - k * 4), 1)

    def _worst(self, f, w, t):
        """The building with the most calls, and the only way up."""
        with pen(f) as d:
            d.rectangle((20, 26, 180, H), 0, 1, 2); d.rectangle((60, 8, 90, 26), 0, 1, 2)
            flights = 9
            for k in range(flights):                        # a zigzag of stairs, seen through the wall
                y = H - 6 - k * 34
                a, b = (34, 166) if k % 2 == 0 else (166, 34)
                d.line([(a, y), (b, y - 34)], 1, 3)
            at = t * .9 % flights                           # somebody with the shopping
            k, part = int(at), at % 1
            y = H - 6 - k * 34 - part * 34
            a, b = (34, 166) if k % 2 == 0 else (166, 34)
        pic = art.cairo("n", 2, night=True)
        pic = tuple(a_[:, ::-1] for a_ in pic) if k % 2 == 0 else pic     # drawn looking left
        x = round(a + (b - a) * part)
        f[max(int(y) - 38, 9):max(int(y) - 3, 0), max(x - 18, 23):x + 18] = False
        art.stamp(f, pic, x - pic[0].shape[1] // 2, int(y) - pic[0].shape[0] - 2)
        with pen(f) as d:
            words(d, 200, 6, "The worst in town", font(24, "New York", "bold"))
            y = paragraph(d, 200, 46, w["address"], 304, 92, (36, 24))
            words(d, 200, y, w["borough"], font(24, "New York"))
            words(d, 200, 176, w["calls"], font(72, "New York", "bold"))
            words(d, 200, 262, "calls to 311 in a year", font(24, "New York"))
            words(d, 200, 292, "about the elevator.", font(24, "New York"))

    def _boroughs(self, f, _, t):
        """Five shafts. Each cab goes as high as its borough complains."""
        rows = sorted(self.d["boroughs"].items(), key=lambda b: -b[1])[:5]
        most = max(n for _, n in rows)
        up = min(t / 2.2, 1)
        up = up * up * (3 - 2 * up)
        wide = W // len(rows)
        with pen(f) as d:
            words(d, 256, 2, f"Elevator calls to 311, {self.d['days']} days", font(24, "New York", "bold"), 1, .5)
            for k, (name, n) in enumerate(rows):
                x, foot = k * wide + 5, 304
                y = round(foot - 42 - (foot - 42 - 56) * n / most * up)
                d.rectangle((x, 40, x + wide - 10, foot), None, 1)
                d.line((x + wide // 2 - 5, 40, x + wide // 2 - 5, y), 1)
                d.rectangle((x + 6, y, x + wide - 16, y + 38), 1)
                words(d, x + wide // 2 - 5, y + 3, round(n * up), font(24, "New York", "bold"), 0, .5)
                words(d, x + wide // 2 - 5, 306, SHORT.get(name, name), font(24, "New York"), 1, .5)

    def _draw(self, n, t):
        f = black()
        draw, what = self.pages[n]
        draw(f, what, t)
        return f

    def frame(self, i):
        k, i = divmod(i, FPS * EACH)
        return self._draw(self.tour[k % len(self.tour)], i / FPS)

    # -- by hand ----------------------------------------------------------------

    paged = flat = True

    def stops(self):
        return len(self.pages)

    def first_stop(self, i):
        return self.tour[i // (FPS * EACH) % len(self.tour)]

    def pick(self, n, opened, t, age):
        return self._draw(n, age)
