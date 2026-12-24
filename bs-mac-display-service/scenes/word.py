"""The word of the day, in a big old dictionary with a thumb index, and the worm who lives in it."""
import numpy as np

import art
import feeds
import icons
from paint import black, fill, lines, pattern, pen, shape, words
from screen import H, W, font

FPS, SECONDS = 12, 34
LETTERS = "AB CD EF GH IJ KL MN OP QR ST UV WZ".split()


class Word:
    name, fps, seconds, frames = "word", FPS, SECONDS, FPS * SECONDS
    uses = needs = "word",
    box, enter, title = None, "barn door", "Word"
    loading = "Looking it up\u2026", art.bigger(icons.BOOK)

    def __init__(self, sample=False, when=None):
        d, _, _ = feeds.facts("word", sample)
        f = black()
        fill(f, np.ones((H, W), bool), .12)
        with pen(f) as p:
            p.polygon([(10, 24), (502, 24), (506, 334), (6, 334)], 0, 1)          # the leather cover
            for k in range(6, -1, -2):                                            # the thickness of the pages
                for side in (-1, 1):
                    x = lambda a: 256 + side * a
                    p.polygon([(x(0), 24), (x(40), 14), (x(120), 10), (x(234 + k), 16), (x(234 + k), 322), (x(120), 316 + k), (x(40), 318 + k), (x(0), 328)], 1, 0)
            p.line((256, 24, 256, 328), 0, 2)
            for k in range(1, 7):                            # the page curves into the middle
                for y in range(26 + k % 2, 322, 3 + k * 2):
                    p.point([(256 - k * 2, y), (256 + k * 2, y)], 0)
            for n, pair in enumerate(LETTERS):               # the thumb index
                y = 24 + n * 24
                mine = d["word"][:1].upper() in pair or pair == "WZ" and d["word"][:1].upper() in "WXYZ"
                p.pieslice((482, y, 510, y + 20), 90, 270, 0 if mine else 1, 0)
                words(p, 485, y + 5, pair, font(9, "Geneva"), int(mine))
            size = next((s for s in (36, 24, 18) if font(s, "New York").getlength(d["word"]) < 208), 14)
            words(p, 34, 20, d["word"], font(9, "Geneva", "bold"), 0)
            words(p, 226, 20, "1988", font(9, "Geneva"), 0, 1)
            p.line((34, 34, 226, 34), 0)
            words(p, 32, 40, d["word"], font(size, "New York"), 0)
            y = 40 + font(size, "New York").line + 2
            words(p, 34, y, f"{d['says']}  \u2022  {d['kind']}" if d["says"] else d["kind"], font(12, "Geneva"), 0)
            y = self._fit(p, 34, y + 22, 196, 316 - 44 - y - 60, d["means"], (14, 12, 10))
            if d["example"]:
                p.line((34, y + 6, 100, y + 6), 0)
                self._fit(p, 34, y + 12, 196, 306 - y - 12, f"\u201c{d['example']}\u201d", (12, 10, 9))
            words(p, 274, 20, "Did You Know?", font(12), 0); p.line((274, 34, 472, 34), 0)
            self._fit(p, 274, 42, 204, 264, (d["did_you_know"] or d["means"]).replace("/", "/ "), (14, 12, 10, 9))
        self.still = f

    @staticmethod
    def _fit(d, x, y, width, tall, text, sizes):
        """The biggest type that fits."""
        for s in sizes:
            f = font(s, "New York")
            blank = black()
            with pen(blank) as p:
                rows = lines(p, 0, 0, width, text, f, 0, 99) // f.line
            if rows * f.line <= tall or s == sizes[-1]:
                return lines(d, x, y, width, text, f, 0, max(tall // f.line, 1))

    def frame(self, i):
        t = i / FPS
        f = self.still.copy()
        x = 40 + t * 13                                      # the bookworm, inching along the bottom
        hump = abs(np.sin(t * 2.6))
        with pen(f) as d:
            for k in range(8):
                px = x - k * (6 - 1.4 * hump)
                py = 326 - 10 * hump * np.sin(k / 7 * np.pi)
                d.ellipse((px - 5, py - 5, px + 5, py + 5), 1 if k else 1, 0)
            d.ellipse((x - 6, 318, x + 8, 332), 1, 0)
            for a in (-1, 4):                                # reading glasses, of course
                d.ellipse((x + a - 1, 321, x + a + 4, 326), 1, 0); d.point((x + a + 2, 324), 0)
            d.arc((x - 1, 322, x + 6, 330), 30, 140, 0)
        return f
