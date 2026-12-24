"""Today's horoscope for the three signs in this house, next to their real stars."""
import csv
import os

import numpy as np

import art
import feeds
import icons
from paint import black, lines, pen, words
from screen import DATA, H, W, font

FPS, EACH = 12, 22
VIEW = 14, 40, 226, 290                                     # where the stars go
SIGNS = {                                                   # dates, stars (ra, dec) by letter, and the lines between them
    "virgo": ("Aug 23 \u2013 Sep 22", "a 201.30 -11.16 g 190.42 -1.45 n 184.98 -.67 b 177.67 1.76 v 176.46 6.53 d 193.90 3.40 e 195.54 10.96 z 203.67 -.60 "
              "q 197.49 -5.54 i 214.00 -6.00 t 210.41 1.54 l 221.56 1.89 m 220.77 -5.66 k 213.22 -10.27", "vbngde gqakim dztl", "Spica a"),
    "capricorn": ("Dec 22 \u2013 Jan 19", "a 304.51 -12.54 b 305.25 -14.78 r 307.22 -17.82 s 311.52 -25.27 w 312.96 -26.92 z 321.67 -22.41 e 324.27 -19.47 "
                  "d 326.76 -16.13 g 325.02 -16.66 i 320.56 -16.83 q 316.49 -17.23", "abrswzedgiqb", "Deneb,Algedi d"),
    "aquarius": ("Jan 20 \u2013 Feb 18", "e 311.92 -9.50 b 322.89 -5.57 a 331.45 -.32 g 335.41 -1.39 z 337.21 -.02 h 338.84 -.12 q 334.21 -7.78 l 343.15 -7.58 "
                 "f 348.58 -6.05 s 348.97 -9.09 k 350.74 -20.10 j 347.36 -21.17 i 331.61 -13.87 t 342.40 -13.59 d 343.66 -15.82", "ebagzh aqlfskj ltdj bi", "Sadalmelik a")}
OTHERS = {"aries": "Mar 21 \u2013 Apr 19", "taurus": "Apr 20 \u2013 May 20", "gemini": "May 21 \u2013 Jun 20", "cancer": "Jun 21 \u2013 Jul 22", "leo": "Jul 23 \u2013 Aug 22",
          "libra": "Sep 23 \u2013 Oct 22", "scorpio": "Oct 23 \u2013 Nov 21", "sagittarius": "Nov 22 \u2013 Dec 21", "pisces": "Feb 19 \u2013 Mar 20"}


def _sky():
    with open(os.path.join(DATA, "stars.csv")) as f:
        return np.array([[float(v) for v in row] for row in list(csv.reader(f))[1:]])


class Horoscope:
    name, fps = "horoscope", FPS
    uses = needs = "horoscope",
    box, enter, title = None, "iris", "Horoscope"
    loading = "Asking the stars\u2026", art.bigger(icons.STARS)

    def __init__(self, sample=False, when=None):
        d, _, _ = feeds.facts("horoscope", sample)
        self.sky = _sky()
        self.pages = [self._page(s["sign"], s["words"]) for s in d["signs"]]
        self.frames = FPS * EACH * len(self.pages)
        self.seconds = EACH * len(self.pages)

    def _page(self, sign, text):
        f = black()
        x0, y0, w, h = VIEW
        dates, stars, joins, star = SIGNS.get(sign, (OTHERS.get(sign, ""), "", "", ""))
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
            words(d, 256, 34, sign.title(), font(36, "New York"))
            words(d, 256, 78, dates, font(12))
            d.line((256, 96, 498, 96), 1)
            for name, step in ((font(14, "New York"), 17), (font(12, "New York"), 15), (font(10, "New York"), 13)):
                blank = black()
                with pen(blank) as q:
                    rows = lines(q, 0, 0, 242, text, name, 1, 99, step) // step
                if rows * step <= 228:
                    break
            lines(d, 256, 104, 242, text, name, 1, 228 // step, step)
            for x in range(0, W, 24):                        # a border of moons and stars
                n = x // 24
                d.ellipse((x + 6, 8, x + 16, 18), 1); d.ellipse((x + 6 + n % 5 * 3 - 6, 8, x + 16 + n % 5 * 3 - 6, 18), 0 if n % 5 != 2 else 1)
            d.line((0, 25, W, 25), 1); d.line((0, 1, W, 1), 1)
        order = [[at(*spots[s]) for s in run] for run in joins.split()]
        label = (star.split()[0].replace(",", " "), at(*spots[star.split()[1]])) if star else None
        return f, order, [at(*v) for v in spots.values()], label

    def frame(self, i):
        k, into = divmod(i, FPS * EACH)
        f, runs, stars, label = self.pages[k % len(self.pages)]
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
                words(d, max(label[1][0], 44), label[1][1] + 9, label[0], font(9, "Geneva"), 1, .5)
        return f
