"""What everybody looked up yesterday, counted down from ten in a HyperCard stack."""
import datetime as dt

import numpy as np

import art
import feeds
import icons
import macui
from paint import black, fill, lines, pen, shape, words
from screen import H, W, font

FPS, EACH, TURN, LAST = 15, 2.5, 8, 9
EFFECTS = "wipe", "barn door", "checkerboard", "iris"


class Wikipedia:
    name, fps = "wikipedia", FPS
    uses = needs = "wikipedia",
    box, enter, title = None, "wipe", "Top Ten"
    loading = "Shuffling the cards\u2026", art.bigger(icons.CARDS)

    def __init__(self, sample=False, when=None):
        d, _, _ = feeds.facts("wikipedia", sample)
        self.day = dt.date.fromisoformat(d["date"])
        pages = [(n, p["title"], p["views"]) for n, p in enumerate(d["pages"][:10], 1)]
        self.cards = [self._card(*p, len(pages)) for p in reversed(pages)] + [self._list(pages)]
        self.each = round(EACH * FPS)
        self.frames = self.each * len(pages) + LAST * FPS
        self.seconds = self.frames / FPS

    def _paper(self, where):
        """A blank card, with the stack behind it and HyperCard's buttons along the bottom."""
        f = black()
        fill(f, np.ones((H, W), bool), .5)
        with pen(f) as d:
            for k in (12, 8, 4):
                d.rectangle((10 + k, 8 + k, 488 + k, 320 + k), 1, 0)
            d.rectangle((10, 8, 488, 320), 1, 0)
            d.rectangle((11, 9, 487, 30), 0)
            words(d, 20, 13, "Everybody\u2019s Asking About\u2026", font(12)); words(d, 478, 13, f"{self.day:%A, %B %-d}", font(12), 1, 1)
            d.line((11, 288, 487, 288), 0)
            for x, way in ((400, -1), (450, 1)):            # the arrows
                d.polygon([(x + way * 14, 304), (x, 293), (x, 299), (x - way * 14, 299), (x - way * 14, 309), (x, 309), (x, 315)], 1, 0)
            words(d, 249, 298, where, font(12), 0, .5)
        art.stamp(f, art.cairo("%"), 24, 295)
        return f

    def _card(self, n, title, views, of):
        f = self._paper(f"Card {of + 1 - n} of {of + 1}")
        with pen(f) as d:
            big = font(72, "New York")
            words(d, 86, 46, str(n), big, 0, .5)
            size = next((s for s in (36, 24, 18) if self._tall(title, s) <= 2), 18)
            f_ = font(size, "New York")
            lines(d, 160, 50 if self._tall(title, size) > 1 else 68, 316, title, f_, 0, 2)
            words(d, 160, 140, f"{views:,} people looked", font(12), 0)
            d.line((30, 166, 468, 166), 0)
        # One eye for every fifty thousand people, up to a cardful
        eyes = max(round(views / 50000), 1)
        for k in range(min(eyes, 100)):
            art.stamp(f, art.cairo("2"), 34 + k % 20 * 22, 176 + k // 20 * 21)
        return f

    def _tall(self, title, size):
        im = shape([(0, 0), (1, 1)])
        with pen(im) as d:
            f = font(size, "New York")
            return max((lines(d, 0, 0, 316, title, f, 0, 9) - 0) // f.line, 1)

    def _list(self, pages):
        f = self._paper(f"Card {len(pages) + 1} of {len(pages) + 1}")
        with pen(f) as d:
            for k, (n, title, views) in enumerate(pages):
                y = 38 + k * 25
                words(d, 52, y, f"{n}.", font(18, "New York"), 0, 1)
                kind = font(18, "New York", "bold" if n == 1 else "")
                while kind.getlength(title) > 310 and " " in title:
                    title = title.rsplit(" ", 1)[0].rstrip(",:") + "\u2026" if "\u2026" not in title else title[:-1].rsplit(" ", 1)[0] + "\u2026"
                right = words(d, 62, y, title, kind, 0)
                left = words(d, 472, y + 3, f"{views:,}", font(12), 0, 1) - int(font(12).getlength(f"{views:,}"))
                d.point([(x, y + 15) for x in range(right + 8, left - 6, 4)], 0)
        return f

    def frame(self, i):
        import transitions
        k = min(i // self.each, len(self.cards) - 1)
        into = i - k * self.each
        if k and into < TURN:
            return transitions.effect(EFFECTS[k % 4], self.cards[k - 1], self.cards[k], (into + 1) / TURN)
        f = self.cards[k].copy()
        if k < len(self.cards) - 1:                          # the hand, on its way to the next card
            step = np.clip((into - self.each + 16) / 9, 0, 1)
            art.stamp(f, art.cairo("p"), round(330 + 112 * step), round(260 + 40 * step))
            if into >= self.each - 4:
                f[290:318, 432:468] ^= True
        return f
