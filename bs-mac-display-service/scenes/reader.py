"""All of something long, in a Macintosh window that scrolls down by itself: what a click on a notice brings up."""
import numpy as np
from PIL import Image, ImageDraw, ImageOps

import macui
from paint import pattern, words, wrapped
from screen import H, W, atkinson, bits, font

PAPER = 5, 5, W - 12, H - 12                                # the window
REST, OPEN = 4, 30                                          # seconds it waits before it scrolls, and after; and that anything opened stays open, at least
SPEED = 15                                                  # dots a second: about as fast as it's read


class Page:
    def __init__(self, title, head, under, rows, photo=None):
        """title: the window's. head: large, at the top, with a line under it. rows: paragraphs. One that starts with "- " gets a bullet, and an empty one is a gap.
        photo: a picture to put over all that, across the window."""
        x, y, w, h = PAPER
        self.title, self.high = title, h - macui.TITLE_H - 1
        self.paper = self._set(w - macui.SCROLL_H - 28, [(head, 36, "bold"), (under, 18, ""), ("", 0, ""), *((r, 24, "") for r in rows)])
        if photo is not None:
            self.paper = np.vstack([self._photo(photo, self.paper.shape[1]), self.paper])
        self.far = max(len(self.paper) - self.high, 0)
        self.long = max(OPEN, self.far / SPEED + 2 * REST + 2)          # seconds to leave it open

    @staticmethod
    def _photo(im, wide):
        """In dots: across the paper, and no taller than leaves room for a headline. A portrait is all there instead, as tall as the window."""
        if im.height > .8 * im.width:
            tall = PAPER[3] - macui.TITLE_H - 22
            im = ImageOps.contain(im.convert("L"), (wide - 4, tall), Image.LANCZOS)
        else:
            im = ImageOps.fit(im.convert("L"), (wide - 4, min(round(im.height * (wide - 4) / im.width), 212)), Image.LANCZOS)
        ink = np.pad(atkinson(np.asarray(ImageOps.autocontrast(im, 1)) / 255.), 1)
        left = (wide - ink.shape[1]) // 2
        return np.pad(ink, ((10, 0), (left, wide - ink.shape[1] - left)), constant_values=True)

    @staticmethod
    def _set(width, rows):
        """All of it, as long as it takes."""
        out, y = [], 10
        for text, size, style in rows:
            if not text:
                y += 12
                continue
            f, dot = font(size, "New York", style), text.startswith("- ")
            for k, row in enumerate(wrapped(text[2:] if dot else text, f, width - 20 * dot)):
                out.append((20 * dot, y, row, f, dot and not k))
                y += f.line
            y += 4
        im = Image.new("1", (width + 4, y + 10), 1)
        d = ImageDraw.Draw(im)
        d.fontmode = "1"
        for x, top, row, f, dot in out:
            words(d, x, top, row, f, 0)
            if dot:
                d.ellipse((4, top + f.line // 2 - 3, 10, top + f.line // 2 + 3), 0)
        return bits(im)

    def at(self, age):
        """How it looks this many seconds after it was opened."""
        x, y, w, h = PAPER
        left, top = x + 14, y + macui.TITLE_H
        down = min(max(int((age - REST) * SPEED), 0), self.far)
        f = pattern(.5).copy()
        macui.window(f, *PAPER, self.title)
        if self.far:
            macui.scroll_bar_down(f, x + w - macui.SCROLL_H, top - 1, self.high + 2, down / self.far)
        part = self.paper[down:down + self.high]
        f[top:top + len(part), left:left + part.shape[1]] = part
        return f
