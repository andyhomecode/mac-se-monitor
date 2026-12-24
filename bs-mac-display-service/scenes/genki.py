"""Beginner's Japanese, in four parts: numbers on an abacus, hiragana written stroke by stroke, flash cards, and small talk.

Each shows the Japanese first, leaves a moment to guess, and then says what it is. Each visit goes on from the last one."""
import functools
import json
import os

import numpy as np

import art
import icons
import kanji
import lessons
import macui
from paint import black, lines, pen, words
from screen import DATA, H, W, font

FPS = 15


def japanese(f, x, y, text, width, times, ink=1, align=0):
    """A line of Japanese as large as fits, up to times. Returns how tall it is."""
    lit = kanji.picture(text)
    while times > 1 and lit.shape[1] * times > width:
        times -= 1
    lit = lit.repeat(times, 0).repeat(times, 1)
    x = round(x - lit.shape[1] * align)
    f[y:y + len(lit), x:x + lit.shape[1]][lit[:, :W - x]] = ink
    return len(lit)


def broken(text, width):
    """Words in rows no wider than that."""
    rows = [""]
    for word in text.split():
        longer = f"{rows[-1]} {word}".strip()
        if rows[-1] and kanji.picture(longer).shape[1] > width:
            longer = word
            rows.append("")
        rows[-1] = longer
    return rows


def size_for(texts, width, times):
    """The largest size, up to times, that they all fit in."""
    return max(min(times, *(width // kanji.picture(t).shape[1] for t in texts)), 1)


def picture(char, wide, high, edge=False):
    """One of Cairo's, or the frog, as large as fits. edge: with a white one, for what's black in it to show on black."""
    ink, mask = art.kermit() if char == "kermit" else art.cairo(char)
    if edge:
        m = np.pad(mask, 2)
        fat = np.array(m)
        for way in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            fat |= np.roll(m, way, (0, 1))
        ink, mask = (np.pad(ink & mask, 2) | (fat & ~m))[1:-1, 1:-1], fat[1:-1, 1:-1]
    pic = ink, mask
    h, w = pic[0].shape
    return art.bigger(pic, max(min(wide // w, high // h), 1))


class Lesson:
    """One card after another. A card is drawn by _card(n, seconds since it came up), and what's behind it by _more(f, n)."""
    fps, uses, needs, visit, each = FPS, (), (), 4, 9
    box, enter, first = None, "iris", 0
    paged, opens = True, (56, 40, 400, 262)

    def __init__(self, sample=False, when=None):
        self.many = len(self.cards)
        self.first = type(self).first
        self.frames, self.seconds = self.many * self.each * FPS, self.visit * self.each

    def window_for(self, n):
        return self.opens

    def begin(self):
        """It's about to be shown: go on from last time."""
        self.first = type(self).first
        type(self).first = (self.first + self.visit) % self.many

    def frame(self, i):
        k, into = divmod(i, self.each * FPS)
        return self._card((self.first + k) % self.many, into / FPS)

    def stops(self):
        return self.many

    def first_stop(self, i):
        return (self.first + i // (self.each * FPS)) % self.many

    def pick(self, n, opened, t, age):
        f = self._card(n, 99 if opened else age)
        if opened and age < .3:
            macui.opening(f, (W // 2 - 20, H // 2 - 10, 40, 20), self.window_for(n), age / .3)
        elif opened:
            self._more(f, n)
        return f


# -- numbers ----------------------------------------------------------------------

RODS, STEP, BEAD = 7, 38, 17


def soroban(f, x, y, was, now, k):
    """An abacus, its beads k (0 to 1) of the way from one number to another. Beads count when they touch the bar."""
    w, h = RODS * STEP + 16, 7 * BEAD + 22
    with pen(f) as d:
        d.rectangle((x, y, x + w, y + h), 0, 1, 4)
        top, bar = y + 7, y + 7 + 2 * BEAD
        for r in range(RODS):
            cx = x + 8 + STEP * r + STEP // 2
            d.line((cx, y + 4, cx, y + h - 4), 1, 2)
            a, b = (n // 10 ** (RODS - 1 - r) % 10 for n in (was, now))
            q = min(max(k * 1.6 - (RODS - 1 - r) * .1, 0), 1)
            q = q * q * (3 - 2 * q)
            spots = [top + BEAD * (a // 5 + (b // 5 - a // 5) * q)]                              # the one worth five comes down
            spots += [bar + 6 + BEAD * (j + (j >= a % 5) * (1 - q) + (j >= b % 5) * q) for j in range(4)]      # the ones go up
            for s in spots:
                s = round(s)
                d.polygon([(cx - 15, s + 8), (cx - 6, s + 1), (cx + 7, s + 1), (cx + 16, s + 8), (cx + 7, s + 15), (cx - 6, s + 15)], 1, 0)
        d.rectangle((x + 4, bar, x + w - 4, bar + 4), 1)
        for r in range(RODS - 1, -1, -3):                    # a dot on every third rod, to find the ones by
            d.point((x + 8 + STEP * r + STEP // 2, bar + 2), 0)


class Numbers(Lesson):
    name, title, each = "numbers", "Numbers", 8
    loading = "Counting on our fingers\u2026", art.bigger(icons.NUMBERS)
    cards = lessons.NUMBERS
    opens = 26, 30, 460, 286

    def _card(self, n, t):
        num, note = self.cards[n]
        said = lessons.parts(num)
        f = black()
        with pen(f) as d:
            end = words(d, 24, 6, f"{num:,}", font(72, "New York"))
        japanese(f, 488, 24, "".join(p[2] for p in said), 460 - end, 4, align=1)
        if t > 2.5:
            japanese(f, 24, 96, " ".join(p[1] for p in said), 464, 3)
            with pen(f) as d:
                words(d, 25, 146, " ".join(lessons.romaji(p[1]) for p in said) + (f" ({lessons.romaji(lessons.ALSO[num][3:])})" if num in lessons.ALSO else ""), font(18, "New York"))
        soroban(f, 24, 188, self.cards[n - 1][0], num, min(t / .9, 1))
        if note and t > 3.5:
            with pen(f) as d:
                lines(d, 326, 200, 166, note, font(14, "New York"), 1, 7, 18)
        return f

    def _more(self, f, n):
        num, _ = self.cards[n]
        said = lessons.parts(num)
        x, y, w, h = self.opens
        small = font(10, "Geneva")
        if len(said) > 1:                                    # how it's put together
            macui.window(f, *self.opens, f"{num:,}")
            times = size_for([p[1] for p in said], 172, 2)
            for k, (much, kana, sign) in enumerate(said):
                yy = y + 38 + k * 48
                with pen(f) as d:
                    words(d, x + 96, yy, f"{much:,}", font(24, "New York"), 0, 1)
                    words(d, x + 362, yy + 8, lessons.romaji(kana), font(12), 0)
                japanese(f, x + 112, yy + 2, sign, 60, 2, 0)
                japanese(f, x + 182, yy + 2, kana, 172, times, 0)
                with pen(f) as d:
                    d.line((x + 16, yy + 38, x + w - 17, yy + 38), 0)
            with pen(f) as d:
                words(d, x + 16, y + h - 26, "Say them one after another, biggest first. That\u2019s the whole system.", small, 0)
        elif 1 <= num <= 10:                                 # counting things with it
            macui.window(f, *self.opens, f"Counting with {num}")
            for k, (what, list_) in enumerate(lessons.COUNTERS):
                yy, kana = y + 34 + k * 42, list_.split()[num - 1]
                with pen(f) as d:
                    words(d, x + 16, yy + 7, what, font(12), 0); words(d, x + 300, yy + 7, lessons.romaji(kana), font(12), 0)
                    d.line((x + 16, yy + 34, x + w - 17, yy + 34), 0)
                japanese(f, x + 120, yy, kana, 176, 2, 0)
            with pen(f) as d:
                words(d, x + 16, y + h - 32, "What you count changes the number. The right one for things is good for almost anything.", font(9, "Geneva"), 0)
        else:                                                # its own kind: all the tens, or hundreds, or whatever they are
            unit = 10 ** (len(str(num)) - 1) if num else 10
            macui.window(f, *self.opens, f"Counting in {unit:,}s")
            times = size_for([lessons.parts(k * unit)[0][1] for k in range(1, 10)], 144, 2)
            for k in range(1, 10):
                p = lessons.parts(k * unit)[0]
                xx, yy = x + 12 + (k - 1) // 5 * 222, y + 32 + (k - 1) % 5 * 48
                with pen(f) as d:
                    words(d, xx, yy, f"{k * unit:,}", font(12), 0); words(d, xx, yy + 18, lessons.romaji(p[1]), small, 0)
                japanese(f, xx + 74, yy + 2, p[1], 146, times, 0)


# -- hiragana -----------------------------------------------------------------------

@functools.lru_cache(None)
def _strokes():
    with open(os.path.join(DATA, "kana.json"), encoding="utf-8") as f:
        return {c: [np.array(s).reshape(-1, 2) for s in v] for c, v in json.load(f).items() if len(c) == 1}


def write(d, char, x, y, size, go, wide, ink=0):
    """Write a letter with a brush, as much of it as go (0 to 1) says. Returns where the brush is, or None between strokes."""
    strokes = [x + (s - (0, 0)) * size / 109 + (0, y - x) for s in _strokes()[char]]
    long = [np.hypot(*np.diff(s, axis=0).T).sum() + size * .25 for s in strokes]         # and a moment to get to the next
    left, tip = go * sum(long), None
    for s, n in zip(strokes, long):
        if left <= 0:
            break
        run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(s, axis=0).T))])
        at = np.arange(0, min(left, run[-1]) + .5, 1.)
        r = wide / 2
        for px, py in zip(np.interp(at, run, s[:, 0]), np.interp(at, run, s[:, 1])):
            d.ellipse((round(px - r), round(py - r), round(px + r), round(py + r)), ink)
            tip = px, py
        left -= n
    return tip if go < 1 else None


class Hiragana(Lesson):
    name, title, each = "hiragana", "Hiragana", 10
    loading = "Grinding the ink\u2026", art.bigger(icons.HIRAGANA)
    cards = list(lessons.KANA)
    opens = 36, 34, 440, 276

    def _card(self, n, t):
        kana = self.cards[n]
        word, means, pic, looks = lessons.KANA[kana]
        f = black()
        x, y, size = 24, 24, 224
        with pen(f) as d:
            d.rectangle((x, y, x + size, y + size), 1); d.rectangle((x + 4, y + 4, x + size - 4, y + size - 4), None, 0)
            mid = x + size // 2, y + size // 2
            d.point([(mid[0], q) for q in range(y + 8, y + size - 6, 6)] + [(mid[0], q + 1) for q in range(y + 8, y + size - 6, 6)], 0)
            d.point([(q, mid[1]) for q in range(x + 8, x + size - 6, 6)] + [(q + 1, mid[1]) for q in range(x + 8, x + size - 6, 6)], 0)
            tip = write(d, kana, x + 12, y + 12, size - 24, min(max(t - .4, 0) / 2.8, 1), 15)
            for c, column in enumerate(lessons.CHART):       # all of them, the first column on the right, as in Japan
                for r, one in enumerate(column):
                    if one == kana:
                        cx, cy = 472 - c * 21, 176 + r * 21
                        d.rectangle((cx - 3, cy - 3, cx + 16, cy + 16), 1)
        for c, column in enumerate(lessons.CHART):
            for r, one in enumerate(column):
                if one != " ":
                    kanji.write(f, 472 - c * 21, 176 + r * 21, one, ink=one != kana)
        if tip:                                              # Kare's brush, its bristles where the ink is
            ink, mask = art.cairo("i", 2)
            art.stamp(f, (ink, mask), round(tip[0]) - ink.shape[1] // 2, round(tip[1]) - ink.shape[0] - 4 if tip[1] > 90 else round(tip[1]) + 8)
        if t > 4.2:
            with pen(f) as d:
                words(d, 268, 2, lessons.romaji("お" if kana == "を" else kana), font(72, "New York"))
        if t > 5.2:
            if pic:
                p = picture(pic, 84, 84, True)
                art.stamp(f, p, 484 - p[0].shape[1], 98 - p[0].shape[0])
            japanese(f, 268, 104, lessons.written(word), 220, 2)
            with pen(f) as d:
                words(d, 268, 140, lessons.romaji(word), font(12), 1)
                words(d, 484, 140, means, font(12, "New York"), 1, 1)
        if t > 6.2:
            with pen(f) as d:
                lines(d, 24, 286, 464, looks, font(14, "New York"), 1, 2, 18)
        return f

    def _rows(self, n):
        """What's in a letter's window: its column, with dots and circles, and run together with ya, yu and yo."""
        column = next(c for c in lessons.CHART if self.cards[n] in c)
        rows = [list(r) for r in (column, *lessons.VOICED.get(column[0], ()))]
        rows += [[r[1] + small for small in "ゃゅょ"] for r in list(rows) if len(column.replace(" ", "")) == 5 and r[1] not in "いぢ"]
        return column, rows, 36 if len(rows) > 5 else 44

    def window_for(self, n):
        x, _, w, _ = self.opens
        _, rows, step = self._rows(n)
        h = 72 + step * len(rows)
        return x, (H - h) // 2, w, h

    def _more(self, f, n):
        column, rows, step = self._rows(n)
        first = column[0]
        x, y, w, h = box = self.window_for(n)
        macui.window(f, *box, "The last one" if first == "ん" else f"The {lessons.romaji(first)} column")
        for k, row in enumerate(rows):
            for j, c in enumerate(row):
                if c != " ":
                    xx, yy = x + 20 + j * (82 if len(row) != 3 else 136), y + 30 + k * step
                    tall = japanese(f, xx, yy, c, 60, 2, 0)
                    with pen(f) as d:
                        words(d, xx + tall * len(c) + 6, yy + 8, lessons.romaji(c), font(12), 0)
        said = {"あ": "These are the vowels: ah, ee, oo, eh, oh. Every other column goes in the same order.", "や": "There\u2019s no yi and no ye. The gaps have been there for a thousand years.",
                "わ": "There used to be a wi and a we in the gaps. Nobody has any use for them now.", "ん": "The only letter with no vowel. It gets a whole beat to itself."}.get(first)
        if not said:
            said = {"は": "Two small dots make a b of it, and a small circle a p. ", "か": "Two small dots make a g of it. ", "さ": "Two small dots make a z of it. ",
                    "た": "Two small dots make a d of it. "}.get(first, "") + "A small ya, yu or yo runs together with the letter before it."
        with pen(f) as d:
            lines(d, x + 16, y + h - 32, w - 32, said, font(9, "Geneva"), 0, 2)


# -- vocabulary ---------------------------------------------------------------------

class Vocabulary(Lesson):
    name, title, each = "vocabulary", "Vocabulary", 8
    loading = "Shuffling the cards\u2026", art.bigger(icons.VOCABULARY)
    cards = lessons.WORDS
    opens = 36, 96, 440, 160
    CARD, TURN = (56, 36, 400, 262), (3.4, .5)               # when it turns over, and how long that takes

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.sides = {}

    def _side(self, n, back):
        """One side of a card, on its own."""
        if (n, back) in self.sides:
            return self.sides[n, back]
        pic, kana, kan, means, *_ = self.cards[n]
        _, _, w, h = self.CARD
        f = np.zeros((h, w), bool)
        with pen(f) as d:
            d.rounded_rectangle((0, 0, w - 1, h - 1), 10, 1, 0)
            if back:                                         # ruled, as index cards are
                d.line((1, 52, w - 2, 52), 0); d.line((1, 54, w - 2, 54), 0)
                words(d, 20, 14, means, font(24, "New York"), 0)
                d.point([(q, 200) for q in range(20, w - 20, 3)], 0)
                words(d, w - 20, 212, lessons.romaji(kana), font(18, "New York"), 0, 1)
            words(d, w - 14, h - 18, f"{n + 1} of {self.many}", font(9, "Geneva"), 0, 1)
        plain = lessons.written(kana)
        if back:
            p = picture(pic, 156, 126)
            art.stamp(f, p, 98 - p[0].shape[1] // 2, 127 - p[0].shape[0] // 2)
            tall = japanese(f, 286, 74 if kan else 102, plain, 212, 3, 0, .5)
            if kan:
                japanese(f, 286, 88 + tall, kan, 212, 4, 0, .5)
        else:
            tall = japanese(f, w // 2, 60 if kan else 100, plain, w - 40, 5, 0, .5)
            if kan:
                japanese(f, w // 2, 100 + tall, kan, w - 40, 4, 0, .5)
        self.sides[n, back] = f
        return f

    def _card(self, n, t):
        x, y, w, h = self.CARD
        f = black()
        with pen(f) as d:
            for k in (12, 8, 4):                             # the rest of the pack
                d.rounded_rectangle((x + k, y + k, x + w - 1 + k, y + h - 1 + k), 10, 1, 0)
        turn = (t - self.TURN[0]) / self.TURN[1]
        side = self._side(n, turn > .5)
        if t < .3:                                           # it slides in from the side
            side, x = side, x + round((1 - t / .3) ** 2 * 420)
            f[y:y + h, x:min(x + w, W)] = side[:, :max(min(x + w, W) - x, 0)]
            return f
        if 0 < turn < 1:                                     # edge on in the middle
            wide = max(round(w * abs(np.cos(turn * np.pi))), 2)
            f[y:y + h, x:x + w] = False
            f[y:y + h, x + (w - wide) // 2:x + (w - wide) // 2 + wide] = side[:, np.arange(wide) * w // wide]
            return f
        corner = np.zeros((h, w), bool)
        with pen(corner) as d:
            d.rounded_rectangle((0, 0, w - 1, h - 1), 10, 1)
        f[y:y + h, x:x + w][corner] = side[corner]
        return f

    def _more(self, f, n):
        _, kana, _, means, sentence, that = self.cards[n]
        x, y, w, h = self.opens
        macui.window(f, *self.opens, lessons.romaji(kana))
        rows = broken(lessons.written(sentence), (w - 32) // 2)
        for k, row in enumerate(rows):
            japanese(f, x + 16, y + 32 + k * 32, row, w - 32, 2, 0)
        with pen(f) as d:
            yy = lines(d, x + 16, y + 36 + len(rows) * 32, w - 32, lessons.romaji(sentence), font(12), 0, 2)
            lines(d, x + 16, yy + 6, w - 32, that, font(14, "New York"), 0, 2)


# -- phrases ------------------------------------------------------------------------

class Phrases(Lesson):
    name, title, each = "phrases", "Phrases", 10
    loading = "Clearing our throats\u2026", art.bigger(icons.PHRASES)
    cards = lessons.PHRASES
    opens = 66, 100, 380, 142
    ANSWER = 4.6

    def _say(self, f, text, right, top, t):
        """A speech balloon, its words coming out one letter at a time."""
        rows = broken(lessons.written(text), 184)
        said = broken_latin(lessons.romaji(text), 368)
        w = max(*(kanji.picture(r).shape[1] * 2 for r in rows), *(font(12).getlength(r) for r in said)) + 28
        h = len(rows) * 30 + len(said) * 16 + 18
        x = 496 - w if right else 16
        w, x = int(w), int(x)
        with pen(f) as d:
            tx, up = (440, 1) if right else (72, 1)
            d.rounded_rectangle((x, top, x + w, top + h), 12, 1)
            d.polygon([(tx - 9, top + h - 1), (tx + 9, top + h - 1), (tx + (4 if right else -4), top + h + 14)], 1)
        left = int(t * 14)
        for k, row in enumerate(rows):
            if left > 0:
                japanese(f, x + 14, top + 9 + k * 30, row[:left], w, 2, 0)
            left -= len(row)
        if left > 0:
            with pen(f) as d:
                for k, row in enumerate(said):
                    words(d, x + 14, top + 11 + len(rows) * 30 + k * 16, row, font(12), 0)
        return h

    def _card(self, n, t):
        one, means, other, that, _ = self.cards[n]
        f = black()
        talking = t < .4 + len(one) / 14 or self.ANSWER < t < self.ANSWER + len(other) / 14
        for char, x, mine in (("o", 16, t < self.ANSWER), ("n", 0, t > self.ANSWER)):
            ink, mask = picture(char, 130, 108, True)
            hop = 4 if mine and talking and int(t * 7) % 2 else 0
            art.stamp(f, (ink, mask), x or 496 - ink.shape[1], 304 - ink.shape[0] - hop)
        high = self._say(f, one, False, 12, t - .3) if t > .2 else 0
        if t > self.ANSWER:
            self._say(f, other, True, max(high + 24, 84) if high > 80 else 84, t - self.ANSWER)
        english = that if t > self.ANSWER + 1.6 else means if 2.4 < t < self.ANSWER else ""
        if english:                                          # as under a foreign film
            with pen(f) as d:
                words(d, W // 2, 310, english, font(18, "New York"), 1, .5)
        return f

    def _more(self, f, n):
        one, means, *_, when = self.cards[n]
        x, y, w, h = self.opens
        macui.window(f, *self.opens, means)
        with pen(f) as d:
            lines(d, x + 16, y + 34, w - 32, when, font(14, "New York"), 0, 6, 18)


def broken_latin(text, width):
    rows = [""]
    for word in text.split():
        longer = f"{rows[-1]} {word}".strip()
        if rows[-1] and font(12).getlength(longer) > width:
            rows.append(word)
        else:
            rows[-1] = longer
    return rows
