"""Today's horoscope for every sign: its real stars, then what they say. The three signs in this house go first, and each visit has
the next three. A click gives all of what they say. Holding the right knob brings up which signs to show, and which zodiac their dates are from.
The curtain, and how it gets from one to the next, are in mystic.py."""
import csv
import os

import numpy as np

import effects
import feeds
import glyphs
import mystic
import prefs
from paint import black, large, paragraph, pen, sentences, words, wrapped
from screen import DATA, H, W, font

FPS, STARS, READ, VISIT = 20, 8, 12, 3                       # seconds for the stars and for the words, and signs at a time
EACH = STARS + READ
TURN = 1.1                                                  # seconds from one sign to the next, and from its stars to its words
VIEW = 0, 0, W, 250                                         # where the stars go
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

# When the sun's really in front of those stars, or near enough: the equinoxes have slipped about 24 days since the usual dates were settled. By Lahiri's reckoning, as in India
SIDEREAL = dict(aries="Apr 14 \u2013 May 14", taurus="May 15 \u2013 Jun 14", gemini="Jun 15 \u2013 Jul 15", cancer="Jul 16 \u2013 Aug 16", leo="Aug 17 \u2013 Sep 16", virgo="Sep 17 \u2013 Oct 16",
                libra="Oct 17 \u2013 Nov 15", scorpio="Nov 16 \u2013 Dec 14", sagittarius="Dec 15 \u2013 Jan 13", capricorn="Jan 14 \u2013 Feb 12", aquarius="Feb 13 \u2013 Mar 13", pisces="Mar 14 \u2013 Apr 13")
ZODIAC = prefs.Menu("zodiac", "Zodiac:", ("Traditional", "Sidereal"), "Traditional")


def _sky():
    with open(os.path.join(DATA, "stars.csv")) as f:
        return np.array([[float(v) for v in row] for row in list(csv.reader(f))[1:]])


class Horoscope:
    name, fps = "horoscope", FPS
    turns, short_for, extra_for = True, 20, 14
    uses = needs = "horoscope",
    box, enter, title = None, "iris", "Horoscope"
    first = -VISIT                                          # which sign this visit starts with; kept when new data comes

    def __init__(self, sample=False, when=None):
        d, _, _ = feeds.facts("horoscope", sample)
        self.sky, self.din = _sky(), effects.Din()
        found = {s["sign"]: s["words"] for s in d["signs"]}
        self.words, self.pages = found, {}
        self.on = self.last = self.turning = None           # which sign's up, its latest picture, and what it's turning from: (that one's picture, how, since when)
        self._choose()

    def curtain(self, a, b):
        return mystic.curtain(a, b, self.din.play)

    def settings(self):
        return [ZODIAC, *(prefs.Check(s, s.title(), group="sign") for s in glyphs.SIGNS)]

    def _choose(self):
        """Only the signs that somebody wants."""
        want = [s.key for s in self.settings() if s is not ZODIAC and s.now(self.name) and s.key in self.words] or list(self.words)
        self.signs = [s for s in (*HOUSE, *(g for g in glyphs.SIGNS if g not in HOUSE)) if s in want]
        self.frames = FPS * EACH * len(self.signs)
        self.seconds = EACH * min(VISIT, len(self.signs))
        self.__dict__.pop("_extras", None)                  # tour.py's: which of them have more to say

    def chosen(self):
        Horoscope.first = 0
        self.pages, self.on = {}, None
        self._choose()

    def begin(self):
        """It's about to be shown: carry on with the signs after the last ones."""
        Horoscope.first = (Horoscope.first + VISIT) % len(self.signs)
        self.on = None

    def _page(self, sign):
        """The sky around it, and where its lines go."""
        f = black()
        x0, y0, w, h = VIEW
        dates, stars, joins, _ = SIGNS.get(sign, ("", "", "", ""))
        if ZODIAC.now(self.name) == "Sidereal":
            dates = SIDEREAL.get(sign, "")
        p = stars.split()
        spots = {p[k]: (float(p[k + 1]), float(p[k + 2])) for k in range(0, len(p), 3)}
        c = np.mean(list(spots.values()), 0) if spots else np.array([80., 20.])
        lean = np.cos(np.radians(c[1]))

        def flat(ra, dec):
            return -((np.asarray(ra) - c[0] + 180) % 360 - 180) * lean, -(np.asarray(dec) - c[1])
        xy = np.array([flat(*v) for v in spots.values()]) if spots else np.array([[-15, -15], [15, 15]])
        mid, size = (xy.min(0) + xy.max(0)) / 2, np.ptp(xy, 0)
        zoom = min((w - 80) / size[0], (h - 44) / size[1])

        def at(ra, dec):
            x, y = flat(ra, dec)
            return x0 + w / 2 + (x - mid[0]) * zoom, y0 + h / 2 + (y - mid[1]) * zoom
        sx, sy = at(self.sky[:, 0], self.sky[:, 1])
        with pen(f) as d:
            for x, y, m in zip(sx, sy, self.sky[:, 2]):
                if x0 < x < x0 + w and y0 < y < y0 + h and m < 4.8:
                    r = 0 if m > 4 else 1 if m > 3 else 2
                    d.ellipse((x - r, y - r, x + r, y + r), 1)
            d.rectangle((0, y0 + h, W, H), 0)
            large(d, 78, 254, sign.title(), 225, (72, 60, 48, 36), style="bold")
            words(d, W - 10, 302, dates.replace(" \u2013 ", "\u2013"), font(24, "New York"), 1, 1)
            if sign in glyphs.SHAPES:
                glyphs.draw(d, sign, 38, 296, 26, 1, 5)
        return f, [[at(*spots[s]) for s in run] for run in joins.split()], [at(*v) for v in spots.values()]

    def frame(self, i):
        k, into = divmod(i, FPS * EACH)
        sign = self.signs[(max(self.first, 0) + k) % len(self.signs)]
        return self._turn(sign, self._draw(sign, into / FPS), into / FPS)

    def _turn(self, sign, f, t):
        """Its picture, but first it comes in over the last sign's, some mystical way. t: seconds that count up while it's on."""
        if sign != self.on:
            how = mystic.WAYS[(mystic.WAYS.index(self.turning[1]) + 1) % len(mystic.WAYS)] if self.turning else mystic.WAYS[0]
            if self.on:
                self.din.play("Sparkle")
            self.turning = (self.last if self.on else None), how, t
            self.on = sign
        was, how, since = self.turning
        self.last = f
        return mystic.change(was, f, (t - since) / TURN, how) if was is not None and 0 <= t - since < TURN else f

    def _draw(self, sign, t, stars=STARS):
        """Its stars for so long, and then its words, which come in some other way than the sign did."""
        self.din.follow((sign, stars), t, [(stars, "Sparkle")])
        if t < stars:
            return self._stars(sign, t)
        if t >= stars + TURN:
            return self._says(sign)
        came = mystic.WAYS.index(self.turning[1]) if self.turning else 0
        return mystic.change(self._stars(sign, t), self._says(sign), (t - stars) / TURN, mystic.WAYS[(came + len(mystic.WAYS) // 2) % len(mystic.WAYS)])

    def _says(self, sign, reading=None):
        """The first of what they say, or all of it, a page at a time, for how long it's been read."""
        f, text = black(), self.words[sign]
        with pen(f) as d:
            if sign in glyphs.SHAPES:
                glyphs.draw(d, sign, 36, 34, 22, 1, 5)
            words(d, 74, 2, sign.title(), font(48, "New York", "bold"))
            d.line((0, 68, W, 68), 1, 3)
            if reading is not None:
                small, most = font(24, "New York"), (H - 80) // font(24, "New York").line
                rows = wrapped(text, small, W - 24)
                pages = -(-len(rows) // most)
                page, most = int(reading / READ) % pages, -(-len(rows) // pages)
                for k, row in enumerate(rows[page * most:(page + 1) * most]):
                    words(d, 12, 78 + k * small.line, row, small)
            else:
                paragraph(d, 14, 82, sentences(text, 2, font(36, "New York"), W - 28, 5), W - 28, H - 84, (48, 36, 24))
        return f

    def _stars(self, sign, t):
        if sign not in self.pages:
            self.pages[sign] = self._page(sign)
        f, runs, stars = self.pages[sign]
        f = f.copy()
        go = max(t - .8, 0) * 170                           # the lines draw themselves, this many dots so far
        with pen(f) as d:
            for run in runs:
                left = go
                for (ax, ay), (bx, by) in zip(run, run[1:]):
                    long = np.hypot(bx - ax, by - ay)
                    q = min(left / long, 1)
                    if q <= 0:
                        break
                    d.line((ax, ay, ax + (bx - ax) * q, ay + (by - ay) * q), 1, 3)
                    left -= long
            for n, (x, y) in enumerate(stars):
                r = 8 if (int(t * 2.4) + n * 3) % 11 else 12
                d.polygon([(x, y - r), (x + 2, y - 2), (x + r, y), (x + 2, y + 2), (x, y + r), (x - 2, y + 2), (x - r, y), (x - 2, y - 2)], 1)
        return f

    # -- by hand: all of them, in order --------------------------------------------

    paged, settle = True, None

    def _round(self):
        return [s for s in glyphs.SIGNS if s in self.signs]

    def stops(self):
        return len(self._round())

    def first_stop(self, i):
        return self._round().index(self.signs[(max(self.first, 0) + i // (FPS * EACH)) % len(self.signs)])

    def pick(self, n, opened, t, age):
        sign = self._round()[n]
        f = self._says(sign, age) if opened else self._draw(sign, age, 3)      # sooner to the words
        return self._turn(sign, f, age)
