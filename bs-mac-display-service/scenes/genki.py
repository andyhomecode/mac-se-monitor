"""Beginner's Japanese, in four parts: numbers on an abacus, hiragana written stroke by stroke, flash cards, and small talk.

Each shows the Japanese first, leaves a moment to guess, and then says what it is. Each visit goes on from the last one.

All of it's to be read from across a room: 24 points or more, and one thing at a time."""
import functools
import json
import os
import time

import numpy as np

import art
import icons
import kanji
import lessons
import macui
import prefs
from paint import black, large, lines, paragraph, pen, words, wrapped
from screen import DATA, H, W, font

FPS = 15


def size_for(texts, width, size):
    """The largest size, up to size, that they all fit in."""
    while size > 18 and max(kanji.wide(t, size) for t in texts) > width:
        size -= 1
    return size


def japanese(f, x, y, text, width, size, ink=1, align=0):
    """A line of Japanese as large as fits, up to size. Returns how tall it is."""
    lit = kanji.large(text, size_for([text], width, size))
    x = round(x - lit.shape[1] * align)
    f[y:y + len(lit), x:x + lit.shape[1]][lit[:H - y, :W - x]] = ink
    return len(lit)


def broken(text, width, size):
    """Words in rows no wider than that."""
    rows = [""]
    for word in text.split():
        longer = f"{rows[-1]} {word}".strip()
        if rows[-1] and kanji.wide(longer, size) > width:
            longer = word
            rows.append("")
        rows[-1] = longer
    return rows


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
    settle = None                                           # the card's the thing: time to guess, and only a click has more
    turns, short_for = True, 20                             # when it's on for a short time, a card or two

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
    name, title, each = "numbers", "Numbers", 10
    loading = "Counting on our fingers\u2026", art.bigger(icons.NUMBERS)
    cards = lessons.NUMBERS
    opens = 12, 14, 488, 314

    def _card(self, n, t):
        num, note = self.cards[n]
        said = lessons.parts(num)
        f = black()
        with pen(f) as d:
            end = words(d, 24, 6, f"{num:,}", font(72, "New York"))
        japanese(f, 492, 4, "".join(p[2] for p in said), 452 - end, 72, align=1)
        if t > 2.5:
            japanese(f, 24, 88, " ".join(p[1] for p in said), 464, 46)
            with pen(f) as d:
                large(d, 24, 142, " ".join(lessons.romaji(p[1]) for p in said) + (f" ({lessons.romaji(lessons.ALSO[num][3:])})" if num in lessons.ALSO else ""), 464, (36, 24, 18))
        if note and t > 5.6:                                 # what's special about it, in place of the abacus
            with pen(f) as d:
                paragraph(d, 24, 204, note, 464, 130, (36, 24))
        else:
            soroban(f, 115, 190, self.cards[n - 1][0], num, min(t / .9, 1))
        return f

    def _more(self, f, n):
        num, _ = self.cards[n]
        said = lessons.parts(num)
        x, y, w, h = self.opens
        if len(said) > 1:                                    # how it's put together
            macui.window(f, *self.opens, f"{num:,}")
            size = size_for([p[1] for p in said], 140, 32)
            step = min(236 // len(said), 72)
            for k, (much, kana, sign) in enumerate(said):
                yy = y + 30 + k * step
                with pen(f) as d:
                    words(d, x + 92, yy + 8, f"{much:,}", font(24, "New York"), 0, 1)
                    large(d, x + 312, yy + 8, lessons.romaji(kana), 166, (24, 18), 0)
                    d.line((x + 16, yy + step - 3, x + w - 17, yy + step - 3), 0)
                japanese(f, x + 106, yy + 3, sign, 48, 42, 0)
                japanese(f, x + 162, yy + 6, kana, 142, size, 0)
            with pen(f) as d:
                words(d, x + w // 2, y + h - 40, "Say them in a row, biggest first.", font(24, "New York"), 0, .5)
        elif 1 <= num <= 10:                                 # counting things with it
            macui.window(f, *self.opens, f"Counting with {num}")
            for k, (what, list_) in enumerate(lessons.COUNTERS):
                yy, kana = y + 28 + k * 56, list_.split()[num - 1]
                with pen(f) as d:
                    words(d, x + 14, yy + 10, what, font(24, "New York"), 0); large(d, x + 334, yy + 10, lessons.romaji(kana), 146, (24, 18), 0)
                    if k < len(lessons.COUNTERS) - 1:
                        d.line((x + 16, yy + 52, x + w - 17, yy + 52), 0)
                japanese(f, x + 146, yy + 4, kana, 180, 38, 0)
        else:                                                # its own kind: all the tens, or hundreds, or whatever they are
            unit = 10 ** (len(str(num)) - 1) if num else 10
            macui.window(f, *self.opens, f"Counting in {unit:,}s")
            many = [lessons.parts(k * unit)[0][1] for k in range(1, 10)]
            size = size_for(many, 222, 30)
            for k, kana in enumerate(many):
                xx, yy = x + 14 + k // 5 * 240, y + 26 + k % 5 * 57
                japanese(f, xx, yy, kana, 222, size, 0)
                with pen(f) as d:
                    large(d, xx, yy + 31, lessons.romaji(kana), 228, (24, 18), 0)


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
    name, title, each = "hiragana", "Hiragana", 11
    extras = -1,                                            # its column, once
    loading = "Grinding the ink\u2026", art.bigger(icons.HIRAGANA)
    cards = list(lessons.KANA)
    opens = 12, 34, 488, 276

    def _card(self, n, t):
        kana = self.cards[n]
        word, means, pic, looks = lessons.KANA[kana]
        f = black()
        x, y, size = 16, 12, 224
        with pen(f) as d:
            d.rectangle((x, y, x + size, y + size), 1); d.rectangle((x + 4, y + 4, x + size - 4, y + size - 4), None, 0)
            mid = x + size // 2, y + size // 2
            d.point([(mid[0], q) for q in range(y + 8, y + size - 6, 6)] + [(mid[0], q + 1) for q in range(y + 8, y + size - 6, 6)], 0)
            d.point([(q, mid[1]) for q in range(x + 8, x + size - 6, 6)] + [(q + 1, mid[1]) for q in range(x + 8, x + size - 6, 6)], 0)
            tip = write(d, kana, x + 12, y + 12, size - 24, min(max(t - .4, 0) / 2.8, 1), 15)
        if tip:                                              # Kare's brush, its bristles where the ink is
            ink, mask = art.cairo("i", 2)
            art.stamp(f, (ink, mask), round(tip[0]) - ink.shape[1] // 2, round(tip[1]) - ink.shape[0] - 4 if tip[1] > 90 else round(tip[1]) + 8)
        if t > 4.2:
            with pen(f) as d:
                words(d, 260, 4, lessons.romaji("お" if kana == "を" else kana), font(72, "New York"))
        if t > 5.2:
            if pic:
                p = picture(pic, 100, 84, True)
                art.stamp(f, p, 496 - p[0].shape[1], 98 - p[0].shape[0])
            japanese(f, 260, 104, lessons.written(word), 238, 50)
            with pen(f) as d:
                end = 164 + large(d, 260, 164, lessons.romaji(word), 238, (36, 24))
                large(d, 260, end - 2, means, 238, (36, 24, 18))
        if t > 6.4:
            with pen(f) as d:
                paragraph(d, 16, 248, looks, 482, 92, (24,), 1)
        return f

    def _rows(self, n):
        """What's in a letter's window: its column, with dots and circles, and run together with ya, yu and yo."""
        column = next(c for c in lessons.CHART if self.cards[n] in c)
        rows = [list(r) for r in (column, *lessons.VOICED.get(column[0], ()))]
        rows += [[r[1] + small for small in "ゃゅょ"] for r in list(rows) if len(column.replace(" ", "")) == 5 and r[1] not in "いぢ"]
        return column, rows, 40 if len(rows) > 5 else 46

    def window_for(self, n):
        x, _, w, _ = self.opens
        _, rows, step = self._rows(n)
        h = 94 + step * len(rows)
        return x, (H - h) // 2, w, h

    def _more(self, f, n):
        column, rows, step = self._rows(n)
        first = column[0]
        x, y, w, h = box = self.window_for(n)
        macui.window(f, *box, "The last one" if first == "ん" else f"The {lessons.romaji(first)} column")
        for k, row in enumerate(rows):
            for j, c in enumerate(row):
                if c != " ":
                    xx, yy = x + 14 + j * (94 if len(row) != 3 else 156), y + 26 + k * step
                    japanese(f, xx, yy, c, 74, 36, 0)
                    with pen(f) as d:
                        words(d, xx + kanji.wide(c, 36) + 4, yy + 5, lessons.romaji(c), font(24, "New York"), 0)
        said = {"あ": "The vowels. The rest go in the same order.", "や": "No yi and no ye, for a thousand years.",
                "わ": "There used to be a wi and a we in the gaps.", "ん": "The only letter with no vowel."}.get(first)
        if not said:
            said = {"は": "Two dots make a b, and a circle a p.", "か": "Two dots make a g of it.", "さ": "Two dots make a z of it.", "た": "Two dots make a d of it."}.get(first, "A small ya, yu or yo joins the one before.")
        with pen(f) as d:
            paragraph(d, x + 14, y + h - 64, said, w - 28, 60, (24,), 0)


# -- vocabulary ---------------------------------------------------------------------

class Vocabulary(Lesson):
    """The hiragana first, and then what it means."""
    name, title, each = "vocabulary", "Vocabulary", 8
    loading = "Shuffling the cards\u2026", art.bigger(icons.VOCABULARY)
    cards = lessons.WORDS
    opens = 10, 44, 492, 254
    CARD, TURN = (14, 12, 472, 306), (3.4, .5)               # when it turns over, and how long that takes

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
                d.line((1, 64, w - 2, 64), 0); d.line((1, 66, w - 2, 66), 0)
                large(d, 20, 6, means, w - 40, (48, 36, 24), 0)
                large(d, w // 2, 256, lessons.romaji(kana), w - 40, (36, 24), 0, .5)
        plain = lessons.written(kana)
        if back:
            p = picture(pic, 170, 150)
            art.stamp(f, p, 104 - p[0].shape[1] // 2, 160 - p[0].shape[0] // 2)
            tall = japanese(f, 330, 76 if kan else 128, plain, 262, 60, 0, .5)
            if kan:
                japanese(f, 330, 84 + tall, kan, 262, 90, 0, .5)
        else:
            self._front(f, n, w, h)
        self.sides[n, back] = f
        return f

    def _front(self, f, n, w, h):
        text = lessons.written(self.cards[n][1])
        size = size_for([text], w - 40, 150)
        japanese(f, w // 2, h // 2 - round(size * .57), text, w - 40, size, 0, .5)

    def _card(self, n, t):
        x, y, w, h = self.CARD
        f = black()
        with pen(f) as d:
            for k in (12, 8, 4):                             # the rest of the pack
                d.rounded_rectangle((x + k, y + k, x + w - 1 + k, y + h - 1 + k), 10, 1, 0)
        turn = (t - self.TURN[0]) / self.TURN[1]
        side = self._side(n, turn > .5)
        if t < .3:                                           # it slides in from the side
            side, x = side, x + round((1 - t / .3) ** 2 * 490)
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
        size = next(s for s in range(48, 17, -2) if len(broken(lessons.written(sentence), w - 32, s)) <= 2)
        rows, tall = broken(lessons.written(sentence), w - 32, size), round(size * 1.2)
        for k, row in enumerate(rows):
            japanese(f, x + 16, y + 28 + k * tall, row, w - 32, size, 0)
        with pen(f) as d:
            yy = lines(d, x + 16, y + 38 + len(rows) * tall, w - 32, lessons.romaji(sentence), font(24, "New York"), 0, 2)
            d.line((x + 16, yy + 4, x + w - 17, yy + 4), 0)
            paragraph(d, x + 16, yy + 9, that, w - 32, y + h - yy - 12, (36, 24), 0)



class SayIt(Vocabulary):
    """The same cards the other way around: a picture and the English, and you say it in Japanese."""
    name, title = "sayit", "Say It in Japanese"
    loading = "Shuffling them again\u2026", art.bigger(icons.SAY_IT)
    first = len(lessons.WORDS) // 2                         # so the two don't ask the same words one after the other

    def _front(self, f, n, w, h):
        pic, _, _, means, *_ = self.cards[n]
        p = picture(pic, 260, 192)
        art.stamp(f, p, w // 2 - p[0].shape[1] // 2, 108 - p[0].shape[0] // 2)
        with pen(f) as d:
            large(d, w // 2, 216, means, w - 40, (72, 48, 36), 0, .5)


# -- phrases ------------------------------------------------------------------------

class Phrases(Lesson):
    """Small talk, one speech balloon at a time (Andy, December 27, 2026).

    It asks in Japanese or in English, and the answer's in the other. By itself the answer comes after a moment, if answers are on. Once somebody's here,
    the knob goes from balloon to balloon and on into the next card, and a press shows or hides the answers until they've gone. Two quick presses, or
    holding it, bring up the options. When to say it is only in the Long version now: a press used to show that."""
    name, title, each = "phrases", "Phrases", 12
    loading = "Clearing our throats\u2026", art.bigger(icons.PHRASES)
    cards = lessons.PHRASES
    opens = 10, 60, 492, 200
    ANSWER, GUESS = 5.8, 2.4                                # seconds until the other one talks, and until the answer
    AWAY, DOUBLE, hands = 90, .45, 90                       # seconds until they've gone, and between two quick presses
    ASKS = prefs.Menu("asks", "Ask me in", ("English", "Japanese"), "Japanese")
    ANSWERS = prefs.Check("answers", "Show the answers", note="A press of the right knob shows or hides them, too, until you go.")

    def __init__(self, sample=False, when=None):
        super().__init__(sample, when)
        self.hand, self.on, self.pressed_at = None, (0, 0, False), 0.

    def settings(self):
        return [self.ASKS, self.ANSWERS]

    def chosen(self):
        """What they've just said goes, whatever they'd pressed before."""
        if self.hand:
            self.hand.update(shown=None, touched=time.time())

    def begin(self):
        super().begin()
        self.hand = None

    # -- by hand: at is which balloon, two to a card. shown: the answers, if they've said; since: when this balloon came up

    def _touch(self):
        now = time.time()
        if not self.hand:
            card, second, seen = self.on
            self.hand = dict(at=card * 2 + second, since=now - 99, shown=None, seen=seen)
        self.hand["touched"] = now
        return self.hand, now

    def _shown(self):
        return self.ANSWERS.now(self.name) if self.hand["shown"] is None else self.hand["shown"]

    def turned(self, way):
        h, now = self._touch()
        h.update(at=(h["at"] + way) % (2 * self.many), since=now, seen=None)

    def pressed(self):
        """Another one right after the first takes that back, and asks for the options."""
        h, now = self._touch()
        seen = self._shown() if h["seen"] is None else h["seen"]                            # what's on the screen now
        if now - self.pressed_at < self.DOUBLE:
            h["shown"], h["seen"], self.pressed_at = *self.before, 0.
            return "options"
        self.before, self.pressed_at = (h["shown"], h["seen"]), now
        h["shown"], h["seen"] = not seen, None

    def frame(self, i):
        f = self._by_hand()
        return super().frame(i) if f is None else f

    def pick(self, n, opened, t, age):
        f = self._by_hand()
        return super().pick(n, opened, t, age) if f is None else f

    def _by_hand(self):
        h = self.hand
        if not h:
            return None
        if time.time() - h["touched"] > self.AWAY:
            self.hand = None
            return None
        shown = self._shown() if h["seen"] is None else h["seen"]
        return self._balloon(h["at"] // 2, h["at"] % 2, time.time() - h["since"], shown, "" if shown else "Press for the answer")

    # -- the picture

    def _say(self, f, text, right, t, english=False):
        """A speech balloon, its words coming out one letter at a time."""
        if english:
            for size in (48, 36, 24):
                latin = font(size, "New York")
                rows, said, tall = [], wrapped(text, latin, 448), 0
                if len(said) * latin.line + 18 <= 160:
                    break
        else:
            latin = font(24, "New York")
            for size in (52, 46, 40, 34, 30):               # as large as leaves room for whoever's talking
                rows, said = broken(lessons.written(text), 448, size), broken_latin(lessons.romaji(text), 448)
                tall = round(size * 1.16)
                if len(rows) * tall + len(said) * latin.line + 18 <= 166:
                    break
        h = len(rows) * tall + len(said) * latin.line + 18
        top = 174 - h                                       # just over their heads
        w = int(max(*(kanji.wide(r, size) for r in rows), *(latin.getlength(r) for r in said), 60)) + 30
        x = 500 - w if right else 12
        with pen(f) as d:
            tx = 440 if right else 72
            d.rounded_rectangle((x, top, x + w, top + h), 12, 1)
            d.polygon([(tx - 11, top + h - 1), (tx + 11, top + h - 1), (tx + (4 if right else -4), top + h + 16)], 1)
        left = int(t * (24 if english else 14))
        for k, row in enumerate(rows):
            if left > 0:
                japanese(f, x + 15, top + 6 + k * tall, row[:left], w, size, 0)
            left -= len(row)
        if left > 0:
            with pen(f) as d:
                for k, row in enumerate(said):
                    if english:                             # the first letters stay where they are
                        row, left = row[:max(left, 0)], left - len(row)
                    words(d, x + 15, top + 9 + len(rows) * tall + k * latin.line, row, latin, 0)

    def _balloon(self, n, second, t, shown, hint="", since=0.):
        """Whoever's talking, and what they say. shown: the answer, too. since: how long after the balloon that came."""
        one, means, other, that, _ = self.cards[n]
        said, meant = (other, that) if second else (one, means)
        english = self.ASKS.now(self.name) == "English" and not shown                       # and the answer takes its place
        t -= since if self.ASKS.now(self.name) == "English" and shown else 0
        self.on = n, second, shown
        f = black()
        talking = .1 < t < .4 + (len(meant) / 24 if english else len(said) / 14)
        for char, x, mine in (("o", 16, not second), ("n", 0, second)):
            ink, mask = picture(char, 130, 108, True)
            hop = 4 if mine and talking and int(t * 7) % 2 else 0
            art.stamp(f, (ink, mask), x or 496 - ink.shape[1], 298 - ink.shape[0] - hop)
        if t > .1:
            self._say(f, meant if english else said, bool(second), t - .1, english)
        under = meant if shown else hint
        if under:                                           # as under a foreign film
            with pen(f) as d:
                large(d, W // 2, 300, under, 500, (36, 24) if shown else (24,), 1, .5)
        return f

    def _card(self, n, t):
        """Both of them, one after the other, so each can be large."""
        second = t > self.ANSWER
        t -= self.ANSWER * second
        return self._balloon(n, int(second), t, self.ANSWERS.now(self.name) and t > self.GUESS, since=self.GUESS)

    def _more(self, f, n):
        one, means, *_, when = self.cards[n]
        x, y, w, h = self.opens
        macui.window(f, *self.opens, means)
        with pen(f) as d:
            paragraph(d, x + 16, y + 32, when, w - 32, h - 40, (36, 24), 0)


def broken_latin(text, width):
    rows = [""]
    for word in text.split():
        longer = f"{rows[-1]} {word}".strip()
        if rows[-1] and font(24, "New York").getlength(longer) > width:
            rows.append(word)
        else:
            rows[-1] = longer
    return rows
