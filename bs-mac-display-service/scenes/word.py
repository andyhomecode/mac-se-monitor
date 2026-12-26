"""The word of the day, in a big old dictionary with a thumb index, and the worm who lives in it.

One page fills the screen: the word and what it means, then how it's used, then a story about it. A click reads all of that page."""
import numpy as np

import art
import feeds
import icons
from paint import black, fill, large, paragraph, pen, sentences, turn_page, words, wrapped
from scenes.slides import Slides
from screen import H, W, font

FPS, TURN = 12, .7
LETTERS = "AB CD EF GH IJ KL MN OP QR ST UV WZ".split()
SPINE, EDGE, TOP, BOTTOM = 26, 480, 8, 326                  # the page
LEFT, WIDE = 52, 400                                        # the words on it


class Word(Slides):
    name, fps = "word", FPS
    uses = needs = "word",
    box, enter, title = None, "barn door", "Word"
    loading = "Looking it up\u2026", art.bigger(icons.BOOK)

    def __init__(self, sample=False, when=None):
        d, _, _ = feeds.facts("word", sample)
        self.type = font(24, "New York")
        self.room = 236 // self.type.line                   # rows on a page under its heading
        self.blank = self._book(d["word"][:1].upper())
        self.texts = [d["means"]]
        self.pages = [self._first(d)]
        self.word = d["word"]
        for head, text, most in (("For example", f"\u201c{d['example']}\u201d" if d["example"] else "", 9), ("Did you know?", (d["did_you_know"] or "").replace("/", "/ "), 2)):
            if text:
                self.texts.append(text)
                self.pages.append(self._page(head, sentences(text, most, self.type, WIDE, self.room - 1)))
        self.whole = {}
        self.lay_out([(lambda age, n=n: self.pages[n], (9, 9, 13)[n]) for n in range(len(self.pages))])

    @staticmethod
    def _book(letter):
        """The book, open at a page with nothing on it."""
        f = black()
        fill(f, np.ones((H, W), bool), .12)
        with pen(f) as p:
            p.rectangle((0, 22, 508, H), 0); p.line((0, 22, 508, 22), 1); p.line((508, 22, 508, H), 1)          # the leather cover
            for k in range(8, -1, -2):                       # the thickness of the pages
                p.polygon([(SPINE, TOP + 14), (SPINE + 40, TOP + 3), (SPINE + 120, TOP), (EDGE + k, TOP + 5), (EDGE + k, BOTTOM - 4 + k), (SPINE + 120, BOTTOM - 10 + k),
                           (SPINE + 40, BOTTOM - 7 + k), (SPINE, BOTTOM + 2)], 1, 0)
            p.polygon([(-2, TOP + 5), (SPINE, TOP + 14), (SPINE, BOTTOM + 2), (-2, BOTTOM - 8)], 1, 0)           # the page before
            p.line((SPINE, TOP + 14, SPINE, BOTTOM + 2), 0, 3)
            for k in range(1, 9):                            # the page curves into the middle
                for y in range(TOP + 20 + k % 2, BOTTOM - 6, 3 + k * 2):
                    p.point([(SPINE - k * 2, y), (SPINE + k * 2 + 1, y)], 0)
            for n, pair in enumerate(LETTERS):               # the thumb index
                y = 20 + n * 25
                mine = letter in pair or pair == "WZ" and letter in "WXYZ"
                p.pieslice((456, y, 502, y + 23), 90, 270, 0 if mine else 1, 0)
                words(p, 461, y + 5, pair, font(12), int(mine))
        return f

    def _first(self, d):
        """The word, how it's said, and what it means."""
        f = self.blank.copy()
        with pen(f) as p:
            size = next((s for s in (72, 48, 36) if font(s, "New York", "bold").getlength(d["word"]) <= WIDE), 24)
            words(p, LEFT, 14, d["word"], font(size, "New York", "bold"), 0)
            y = 14 + font(size, "New York", "bold").line
            how = "  \u2022  ".join(w for w in (d["says"], d["kind"]) if w)
            if self.type.getlength(how) > WIDE:
                how = d["says"] or d["kind"]
            large(p, LEFT, y, how, WIDE, (24, 18), 0)
            y += 34
            p.line((LEFT, y, LEFT + WIDE, y), 0, 2)
            room = BOTTOM - 24 - y
            paragraph(p, LEFT, y + 6, sentences(d["means"], 2, self.type, WIDE, room // self.type.line), WIDE, room, (36, 24), 0)
        return f

    def _page(self, head, text):
        f = self.blank.copy()
        with pen(f) as p:
            words(p, LEFT, 14, head, font(36, "New York", "bold"), 0)
            p.line((LEFT, 58, LEFT + WIDE, 58), 0, 2)
            paragraph(p, LEFT, 66, text, WIDE, self.room * self.type.line, (36, 24), 0)
        return f

    def _worm(self, f, t):
        """The bookworm, inching along the bottom."""
        x, hump, f = 60 + t * 24 % 520, abs(np.sin(t * 2.6)), f.copy()
        at = lambda a, b, c, d: (x + 2 * a, 322 + 2 * b, x + 2 * c, 322 + 2 * d)
        with pen(f) as d:
            for k in range(8):
                px, py = -k * (6 - 1.4 * hump), -10 * hump * np.sin(k / 7 * np.pi)
                d.ellipse(at(px - 5, py - 5, px + 5, py + 5), 1, 0, 2)
            d.ellipse(at(-6, -8, 8, 6), 1, 0, 2)
            for a in (-1, 4):                                # reading glasses, of course
                d.ellipse(at(a - 1, -5, a + 4, 0), 1, 0, 2); d.rectangle(at(a + 1.5, -2.5, a + 2, -2), 0)
            d.arc(at(-1, -4, 6, 4), 30, 140, 0, 2)
        return f

    def frame(self, i):
        n, k = self.at(i)
        f, go = self.pages[n], (k + 1) / (FPS * TURN)
        if n and go < 1:
            f = turn_page(self.pages[n - 1], f, go, SPINE, EDGE, TOP, BOTTOM)
        return self._worm(f, i / FPS)

    def pick(self, n, opened, t, age):
        """A page, or everything it has to say, a few lines at a time."""
        if not opened:
            return self._worm(self.pages[n], t)
        if n not in self.whole:
            rows = wrapped(self.texts[n].replace("/", "/ "), self.type, WIDE)
            most = self.room + 1
            self.whole[n] = []
            for k in range(0, len(rows), most):
                f = self.blank.copy()
                with pen(f) as p:
                    for m, row in enumerate(rows[k:k + most]):
                        words(p, LEFT, 24 + m * self.type.line, row, self.type, 0)
                self.whole[n].append(f)
        pages, long = self.whole[n], 11
        k = int(age // long) % len(pages)
        go = (age % long + .08) / TURN
        if go < 1 and age >= long:
            return self._worm(turn_page(pages[k - 1], pages[k], go, SPINE, EDGE, TOP, BOTTOM), t)
        return self._worm(pages[k], t)
