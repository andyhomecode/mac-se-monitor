"""All of something long, in a Macintosh window: what a click on a notice brings up. It scrolls down by itself, until somebody turns the knob. From then on it's theirs."""
import time

import numpy as np
from PIL import Image, ImageDraw, ImageOps

import macui
import qr
from paint import pattern, words, wrapped
from screen import H, W, atkinson, bits, font

PAPER = 5, 5, W - 12, H - 12                                # the window
REST = 4                                                    # seconds it waits before it scrolls, and after
CODE, POINT = 262, 20                                       # how large the code for a link may be, and seconds more that it's left there, to get a telephone out
SPEED = 15                                                  # dots a second: about as fast as it's read
STEP, GLIDE = 58, .25                                       # dots that a click of the knob scrolls, two lines, and the seconds that takes


class Scroll:
    """How far down something long is. A scene leaves the one that's in sight in its `reading`, and then the knob is for that (show.py)."""

    def __init__(self, far, speed=SPEED, stays=True):
        """far: how many dots don't fit. stays: at either end, the knob does nothing more. Otherwise it goes on to the next thing."""
        self.far, self.speed, self.stays = far, speed, stays
        self.long = far / speed + 2 * REST + 2              # seconds to leave it open
        self.begin()

    def begin(self, age=0):
        """From the top, this many seconds after whatever it's in came up."""
        self.began, self.hand, self.here = age, None, 0

    def down(self, age):
        if self.hand:
            a, b, since = self.hand
            left = 1 - min((time.time() - since) / GLIDE, 1)
            self.here = round(b + (a - b) * left ** 2)
        else:
            self.here = min(max(int((age - self.began - REST) * self.speed), 0), self.far)
        return self.here

    def follow(self, other):
        """Be where that one is: the same page, in slightly different words."""
        self.began, self.here = other.began, min(other.here, self.far)
        self.hand = other.hand and (min(other.hand[0], self.far), min(other.hand[1], self.far), other.hand[2])

    def turn(self, way):
        """A click of the knob. Was it for this?"""
        was = self.hand[1] if self.hand else self.here
        to = min(max(was + way * STEP, 0), self.far)
        if not self.far or to == was and not self.stays:
            return False
        self.hand = self.here, to, time.time()
        return True


def show(scene, page, age):
    """A page in a scene, this many seconds after it was opened."""
    scene.reading = page.scroll
    return page.at(age)


class Page:
    def __init__(self, title, head, under, rows, photo=None, link=None):
        """title: the window's. head: large, at the top, with a line under it. rows: paragraphs. One that starts with "- " gets a bullet, and an empty one is a gap.
        photo: a picture to put over all that, across the window. link: an address, to put under it as a code for a telephone."""
        x, y, w, h = PAPER
        self.title, self.high = title, h - macui.TITLE_H - 1
        self.paper = self._set(w - macui.SCROLL_H - 28, [(head, 36, "bold"), (under, 18, ""), ("", 0, ""), *((r, 24, "") for r in rows)])
        if photo is not None:
            self.paper = np.vstack([self._photo(photo, self.paper.shape[1]), self.paper])
        code = qr.picture(link, CODE) if link else None
        if code is not None:
            self.paper = np.vstack([self.paper, self._code(code, self.paper.shape[1])])
        self.scroll = Scroll(max(len(self.paper) - self.high, 0))
        self.scroll.long += POINT * (code is not None)

    @staticmethod
    def _code(code, wide):
        """A link's code, and what to do with it."""
        (high, across), f = code.shape, font(24)
        im = Image.new("1", (wide, high + 16), 1)
        d = ImageDraw.Draw(im)
        d.fontmode = "1"
        d.line((0, 3, wide, 3), 0)
        for k, row in enumerate(("Point a", "telephone", "at this.")):
            d.text(((across + wide - int(f.getlength(row))) // 2, 10 + high // 2 - 48 + 32 * k), row, 0, f)
        out = bits(im).copy()
        out[10:10 + high, :across] = code
        return out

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
        down, far = self.scroll.down(age), self.scroll.far
        f = pattern(.5).copy()
        macui.window(f, *PAPER, self.title)
        if far:
            macui.scroll_bar_down(f, x + w - macui.SCROLL_H, top - 1, self.high + 2, down / far)
        part = self.paper[down:down + self.high]
        f[top:top + len(part), left:left + part.shape[1]] = part
        return f
