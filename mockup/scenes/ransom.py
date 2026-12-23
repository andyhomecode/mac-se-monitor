"""A ransom note, in San Francisco: the 1984 font that was cut out of magazines for you."""
import numpy as np
from screen import W, H, font
import art
import macui

NOTE = ("WE HAVE YOUR", "DOGCOW.", "Leave 128K in the", "TRASH by midnight.", "Do not tell the", "FINDER.")
EVERY = 2                                                   # frames between scraps landing
START, PHOTO, HOLD = 10, 14, 90
LINE_H, SPACE = 45, 13


class Ransom:
    name, fps = "ransom", 15
    box = 6, 24, W - 14, H - 30

    def __init__(self, sample=False, when=None):
        rng = np.random.default_rng(7)
        self.desk = macui.desktop(("File", "Edit", "Search", "Format", "Font", "Style"), open="ransom")
        self.inside = macui.window(self.desk, *self.box, "Untitled")
        rows, cols = self.inside
        self.scraps = []
        for n, text in enumerate(NOTE):
            line = [None if c == " " else self._scrap(c, rng) for c in text]
            wide = sum(SPACE if s is None else s[0].shape[1] - 1 for s in line)
            x = cols.start + 12 + (0 if n in (1, 4, 5) else max((cols.stop - cols.start - 24 - wide) // 4, 0))
            for s in line:
                if s is None:
                    x += SPACE
                    continue
                y = rows.start + 6 + n * LINE_H + (42 - s[0].shape[0]) // 2 + int(rng.integers(-3, 4))
                self.scraps.append((s, x, y))
                x += s[0].shape[1] - 1
        self.photo = self._photo()
        self.photo_at = cols.stop - self.photo[0].shape[1] - 14, rows.stop - self.photo[0].shape[0] - 8
        self.last = START + len(self.scraps) * EVERY
        self.frames = self.last + PHOTO + HOLD
        self.done = {0: self.desk}

    def _scrap(self, char, rng):
        """One letter on its own bit of paper, not cut very straight."""
        ink = font(36, "San Francisco").picture(char)
        ink = ink[np.ix_(ink.any(1), ink.any(0))]
        ink = np.pad(ink, ((5, 5), (5, 5)))
        h, w = ink.shape
        y, x = np.mgrid[0:h, 0:w]
        a, b, c, e = rng.integers(0, 4, 4)
        mask = (y >= a * x / w) & (y < h - b * (1 - x / w)) & (x >= c * y / h) & (x < w - e * (1 - y / h))
        m = np.pad(mask, 1)
        inner = m[:-2, 1:-1] & m[2:, 1:-1] & m[1:-1, :-2] & m[1:-1, 2:]
        lit = ink if rng.random() < .3 else ~ink            # some are white on black
        return lit & inner, mask

    def _photo(self):
        """Proof of life."""
        cow = art.cairo("z", 3)
        h, w = cow[0].shape
        f = np.ones((h + 36, w + 24), bool)
        f[0] = f[-1] = f[:, 0] = f[:, -1] = False
        y, x = np.indices(f.shape)
        dark = (y >= 6) & (y < h + 18) & (x >= 6) & (x < w + 18)
        f[dark] = ((x + y) % 2 == 0)[dark]
        art.stamp(f, cow, 12, 12)
        return f, np.ones_like(f)

    def frame(self, i):
        n = min(max((i - START) // EVERY, 0), len(self.scraps))
        if n not in self.done:
            f = self.desk.copy()
            for s, x, y in self.scraps[:n]:
                art.stamp(f, s, x, y)
            self.done[n] = f
        f = self.done[n].copy()
        if i >= self.last + PHOTO:
            art.stamp(f, self.photo, *self.photo_at)
        return f
