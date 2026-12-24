"""Today's horoscope for every sign, next to its real stars. The three signs in this house go first, and each visit has the next three."""
import csv
import os

import numpy as np

import art
import feeds
import glyphs
import icons
from paint import black, lines, pen, words
from screen import DATA, H, W, font

FPS, EACH, VISIT = 12, 22, 3                                 # VISIT: signs at a time
VIEW = 14, 46, 226, 284                                     # where the stars go
SIGNS = {                                                   # dates, stars (ra, dec) by letter, and the lines between them
    "virgo": ("Aug 23 \u2013 Sep 22", "a 201.30 -11.16 g 190.42 -1.45 n 184.98 -.67 b 177.67 1.76 v 176.46 6.53 d 193.90 3.40 e 195.54 10.96 z 203.67 -.60 "
              "q 197.49 -5.54 i 214.00 -6.00 t 210.41 1.54 l 221.56 1.89 m 220.77 -5.66 k 213.22 -10.27", "vbngde gqakim dztl", "Spica a"),
    "capricorn": ("Dec 22 \u2013 Jan 19", "a 304.51 -12.54 b 305.25 -14.78 r 307.22 -17.82 s 311.52 -25.27 w 312.96 -26.92 z 321.67 -22.41 e 324.27 -19.47 "
                  "d 326.76 -16.13 g 325.02 -16.66 i 320.56 -16.83 q 316.49 -17.23", "abrswzedgiqb", "Deneb,Algedi d"),
    "aquarius": ("Jan 20 \u2013 Feb 18", "e 311.92 -9.50 b 322.89 -5.57 a 331.45 -.32 g 335.41 -1.39 z 337.21 -.02 h 338.84 -.12 q 334.21 -7.78 l 343.15 -7.58 "
                 "f 348.58 -6.05 s 348.97 -9.09 k 350.74 -20.10 j 347.36 -21.17 i 331.61 -13.87 t 342.40 -13.59 d 343.66 -15.82", "ebagzh aqlfskj ltdj bi", "Sadalmelik a")}
HOUSE = tuple(SIGNS)                                        # these come first
SIGNS.update({
    "aries": ("Mar 21 \u2013 Apr 19", "a 31.79 23.46 b 28.66 20.81 g 28.38 19.29 o 42.50 27.26", "oabg", "Hamal a"),
    "taurus": ("Apr 20 \u2013 May 20", "a 68.98 16.51 q 67.17 15.87 g 64.95 15.63 d 65.73 17.54 e 67.15 19.18 b 81.57 28.61 z 84.41 21.14 l 60.17 12.49 x 51.79 9.73", "bedgqaz glx", "Aldebaran a"),
    "gemini": ("May 21 \u2013 Jun 20", "a 113.65 31.89 b 116.33 28.03 g 99.43 16.40 m 95.74 22.51 e 100.98 25.13 n 93.72 22.51 d 110.03 21.98 z 106.03 20.57 l 109.52 16.54 x 101.32 12.90 t 107.78 30.25 u 113.98 26.90 q 103.20 33.96 k 116.11 24.40", "atemn tq budzg dlx uk ut", "Castor a"),
    "cancer": ("Jun 21 \u2013 Jul 22", "a 134.62 11.86 b 124.13 9.19 d 131.17 18.15 g 130.82 21.47 i 131.67 28.76", "igda db", "Acubens a"),
    "leo": ("Jul 23 \u2013 Aug 22", "a 152.09 11.97 n 151.83 16.76 g 154.99 19.84 z 154.17 23.42 m 148.19 26.01 e 146.46 23.77 d 168.53 20.52 b 177.26 14.57 q 168.56 15.43", "emzgnaqbdg qd", "Regulus a"),
    "libra": ("Sep 23 \u2013 Oct 22", "a 222.72 -16.04 b 229.25 -9.38 g 233.88 -14.79 s 226.02 -25.28 u 234.26 -28.14 t 234.66 -29.78", "sabgut ag", "Zubeneschamali b"),
    "scorpio": ("Oct 23 \u2013 Nov 21", "a 247.35 -26.43 b 241.36 -19.81 d 240.08 -22.62 p 239.71 -26.11 s 245.30 -25.59 t 248.97 -28.22 e 252.54 -34.29 m 252.97 -38.05 z 253.65 -42.36 n 258.04 -43.24 q 264.33 -43.00 i 266.90 -40.13 k 265.62 -39.03 l 263.40 -37.10", "bdp dsatemznqikl", "Antares a"),
    "sagittarius": ("Nov 22 \u2013 Dec 21", "e 276.04 -34.38 d 275.25 -29.83 l 276.99 -25.42 f 281.41 -26.99 s 283.82 -26.30 t 286.74 -27.67 z 285.65 -29.88 g 271.45 -30.42 n 274.41 -36.76", "gedg dlfd fstzf zen", "Kaus,Australis e"),
    "pisces": ("Feb 19 \u2013 Mar 20", "a 30.51 2.76 o 26.35 9.16 n 22.87 15.35 f 18.44 24.58 t 17.92 30.09 u 19.87 27.26 v 25.36 5.49 e 15.74 7.89 d 12.17 7.59 w -.17 6.86 i -5.01 5.63 q -8.01 6.38 g -10.71 3.28 k -8.27 1.26 l -4.49 1.78", "tufnoavedwiqgkli", "Alrescha a")})


def _sky():
    with open(os.path.join(DATA, "stars.csv")) as f:
        return np.array([[float(v) for v in row] for row in list(csv.reader(f))[1:]])


class Horoscope:
    name, fps = "horoscope", FPS
    uses = needs = "horoscope",
    box, enter, title = None, "iris", "Horoscope"
    first = -VISIT                                          # which sign this visit starts with; kept when new data comes
    loading = "Asking the stars\u2026", art.bigger(icons.STARS)

    def __init__(self, sample=False, when=None):
        d, _, _ = feeds.facts("horoscope", sample)
        self.sky = _sky()
        found = {s["sign"]: s["words"] for s in d["signs"]}
        order = [s for s in (*HOUSE, *(g for g in glyphs.SIGNS if g not in HOUSE)) if s in found]
        self.words, self.signs, self.pages = found, order, {}
        self.frames = FPS * EACH * len(order)
        self.seconds = EACH * min(VISIT, len(order))

    def begin(self):
        """It's about to be shown: carry on with the signs after the last ones."""
        Horoscope.first = (Horoscope.first + VISIT) % len(self.signs)

    def _page(self, sign, text):
        f = black()
        x0, y0, w, h = VIEW
        dates, stars, joins, star = SIGNS.get(sign, ("", "", "", ""))
        p = stars.split()
        spots = {p[k]: (float(p[k + 1]), float(p[k + 2])) for k in range(0, len(p), 3)}
        c = np.mean(list(spots.values()), 0) if spots else np.array([80., 20.])
        lean = np.cos(np.radians(c[1]))

        def flat(ra, dec):
            return -((np.asarray(ra) - c[0] + 180) % 360 - 180) * lean, -(np.asarray(dec) - c[1])
        xy = np.array([flat(*v) for v in spots.values()]) if spots else np.array([[-15, -15], [15, 15]])
        mid, size = (xy.min(0) + xy.max(0)) / 2, np.ptp(xy, 0)
        zoom = min((w - 40) / size[0], (h - 70) / size[1])

        def at(ra, dec):
            x, y = flat(ra, dec)
            return x0 + w / 2 + (x - mid[0]) * zoom, y0 + h / 2 + (y - mid[1]) * zoom
        sx, sy = at(self.sky[:, 0], self.sky[:, 1])
        seen = [(x, y, m) for x, y, m in zip(sx, sy, self.sky[:, 2]) if x0 < x < x0 + w and y0 < y < y0 + h]
        with pen(f) as d:
            for x, y, m in seen:
                r = 0 if m > 4 else 1 if m > 3 else 2
                d.ellipse((x - r, y - r, x + r, y + r), 1)
            big = font(36 if font(36, "New York").getlength(sign.title()) < 188 else 24, "New York")
            words(d, 310, 42 if big.line > 34 else 48, sign.title(), big)
            words(d, 310, 82, dates, font(12))
            if sign in glyphs.SHAPES:
                glyphs.draw(d, sign, 279, 70, 21, 1, 3)
            d.line((256, 102, 498, 102), 1)
            for name, step in ((font(14, "New York"), 17), (font(12, "New York"), 15), (font(10, "New York"), 13)):
                blank = black()
                with pen(blank) as q:
                    rows = lines(q, 0, 0, 242, text, name, 1, 99, step) // step
                if rows * step <= 222:
                    break
            lines(d, 256, 110, 242, text, name, 1, 222 // step, step)
            for k, g in enumerate(glyphs.SIGNS):             # all twelve, and which one this is
                x = 5 + round(k * 41.9)
                if g == sign:
                    d.rounded_rectangle((x + 4, 1, x + 37, 28), 6, 1)
                glyphs.draw(d, g, x + 20, 15, 9, int(g != sign), 2)
            d.line((0, 32, W, 32), 1)
        order = [[at(*spots[s]) for s in run] for run in joins.split()]
        label = (star.split()[0].replace(",", " "), at(*spots[star.split()[1]])) if star else None
        return f, order, [at(*v) for v in spots.values()], label

    def frame(self, i):
        k, into = divmod(i, FPS * EACH)
        return self._draw(self.signs[(max(self.first, 0) + k) % len(self.signs)], into)

    def _draw(self, sign, into):
        if sign not in self.pages:
            self.pages[sign] = self._page(sign, self.words[sign])
        f, runs, stars, label = self.pages[sign]
        f = f.copy()
        go = max(into / FPS - .8, 0) * 90                    # the lines draw themselves, this many dots so far
        with pen(f) as d:
            for run in runs:
                left = go
                for (ax, ay), (bx, by) in zip(run, run[1:]):
                    long = np.hypot(bx - ax, by - ay)
                    q = min(left / long, 1)
                    if q <= 0:
                        break
                    n = int(long * q / 4)
                    d.point([(ax + (bx - ax) * j * 4 / long, ay + (by - ay) * j * 4 / long) for j in range(n)], 1)
                    d.point([(ax + (bx - ax) * j * 4 / long + 1, ay + (by - ay) * j * 4 / long) for j in range(n)], 1)
                    left -= long
            for n, (x, y) in enumerate(stars):
                r = 3 if (into // 5 + n * 3) % 11 else 5
                d.line((x - r, y, x + r, y), 1); d.line((x, y - r, x, y + r), 1); d.rectangle((x - 1, y - 1, x + 1, y + 1), 1)
            if label and into > FPS * 4:
                words(d, min(max(label[1][0], 54), 196), min(label[1][1] + 9, 328), label[0], font(9, "Geneva"), 1, .5)
        return f

    # -- by hand: all twelve, in the order they are along the top -----------------

    paged = flat = True

    def _round(self):
        return [s for s in glyphs.SIGNS if s in self.words]

    def stops(self):
        return len(self._round())

    def first_stop(self, i):
        return self._round().index(self.signs[(max(self.first, 0) + i // (FPS * EACH)) % len(self.signs)])

    def pick(self, n, opened, t, age):
        return self._draw(self._round()[n], int(age * FPS))
