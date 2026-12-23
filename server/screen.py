"""The Mac SE screen: 512 x 342, one bit per pixel. True = lit (white)."""
import functools
import os
import numpy as np
from PIL import Image, ImageDraw

W, H = 512, 342
FRAME_BYTES = W * H // 8
HERE = os.path.dirname(os.path.abspath(__file__))
DATA, CACHE = os.path.join(HERE, "data"), os.path.join(HERE, "cache")


class Strike:
    """One of the 1984 bitmap fonts at one size. Works as the font for ImageDraw.text and textlength.

    Plain, or bold / outline, which the Mac made out of the plain one just as this does."""

    def __init__(self, strip, edges, offsets, metrics, times=1, style=""):
        self.strip, self.edges, self.offsets = strip, edges, offsets
        self.first, self.last, self.ascent, self.descent, self.leading = map(int, metrics)
        self.times, self.style = times, style
        self.height = self.ascent + self.descent
        self.line = (self.height + self.leading) * times            # from one line of text to the next

    def _glyph(self, code):
        """(picture, how far right it starts, how far to move on)"""
        k = code - self.first if self.first <= code <= self.last else -1
        if k < 0 or self.offsets[k] == -1:
            k = self.last - self.first + 1                          # the "missing" box
        return (self.strip[:, self.edges[k]:self.edges[k + 1]], int(self.offsets[k]) >> 8,
                (int(self.offsets[k]) & 255) + bool(self.style))

    def picture(self, text):
        """The text as a bool array, True where there's ink."""
        glyphs = [self._glyph(c) for c in text.encode("mac_roman", "replace")]
        out = np.zeros((self.height + 2, sum(g[2] for g in glyphs) + 40), bool)
        x, right = 0, 0
        for pic, left, move in glyphs:
            if pic.shape[1]:
                ink = np.zeros((self.height + 2, pic.shape[1] + 2), bool)
                ink[1:-1, :-2] = pic
                if self.style == "bold":
                    ink[:, 1:] |= ink[:, :-1].copy()
                elif self.style == "outline":
                    ink = np.pad(ink, ((0, 0), (1, 0)))
                    fat = ink.copy()
                    for dy in (-1, 0, 1):
                        for dx in (-1, 0, 1):
                            fat |= np.roll(ink, (dy, dx), (0, 1))
                    ink = fat & ~ink
                out[:, x + left:x + left + ink.shape[1]] |= ink
                right = max(right, x + left + ink.shape[1])
            x += move
        out = out[1:-1] if self.style != "outline" else out
        return out[:, :max(x, right, 1)].repeat(self.times, 0).repeat(self.times, 1)

    def getmask(self, text, mode="", *args, **kwargs):
        return Image.fromarray(self.picture(text)).im

    def getlength(self, text, *args, **kwargs):
        return sum(self._glyph(c)[2] for c in text.encode("mac_roman", "replace")) * self.times

    def getbbox(self, text, *args, **kwargs):
        return 0, 0, int(self.getlength(text)), self.height * self.times


@functools.lru_cache(None)
def _strikes():
    path = os.path.join(DATA, "fonts.npz")
    if not os.path.exists(path):
        raise SystemExit("The Mac fonts aren't here yet. Get them with: python3 server/getfonts.py")
    out = {}
    with np.load(path) as z:
        for key in z.files:
            name, part = key.split("/")
            out.setdefault(name, {})[part] = z[key]
    return out


@functools.lru_cache(None)
def font(size=12, name="Chicago", style=""):
    """A font from the first Mac. style: "", "bold" or "outline".

    Sizes: Chicago 12; New York 9 10 12 14 18 20 24 36; Geneva 9 10 12 14 18 20 24; Monaco 9 12, the
    fixed-width one; London, San Francisco and Cairo 18. Exact multiples of those are pixel-doubled."""
    have = {int(k.rsplit("-", 1)[1]): v for k, v in _strikes().items() if k.rsplit("-", 1)[0] == name}
    for own in sorted(have, reverse=True):
        if size % own == 0:
            return Strike(**have[own], times=size // own, style=style)
    raise ValueError(f"no {name} {size}: there's {sorted(have)}")


def canvas():
    """A black 1-bit image and something to draw on it with (no anti-aliasing)."""
    im = Image.new("1", (W, H), 0)
    d = ImageDraw.Draw(im)
    d.fontmode = "1"
    return im, d


def bits(im):
    return np.asarray(im.convert("1"), bool)


def _bayer(n):
    return np.zeros((1, 1)) if n == 1 else np.block(
        [[4 * _bayer(n // 2), 4 * _bayer(n // 2) + 2],
         [4 * _bayer(n // 2) + 3, 4 * _bayer(n // 2) + 1]])


def bayer(gray, n=4):
    """Fixed-pattern dither of a 0..1 array. Holds still, so use it for animation."""
    h, w = gray.shape
    t = (np.tile(_bayer(n), (h // n + 1, w // n + 1))[:h, :w] + 0.5) / (n * n)
    return gray > t


def atkinson(gray):
    """Atkinson dither of a 0..1 array: MacPaint's look, with clean blacks and whites.

    Dither once and keep the result. Redone per frame on something moving, it crawls."""
    h, w = gray.shape
    out = np.zeros((h, w), bool)
    # three rows of error, with room at both ends
    row, nxt, after = [0.0] * (w + 4), [0.0] * (w + 4), [0.0] * (w + 4)
    busy = 0                        # rows of leftover error still to work through
    for y in range(h):
        line = gray[y]
        if busy or line.any():
            busy = 2 if line.any() else busy - 1
            g, lit = line.tolist(), []
            for x in range(w):
                v = g[x] + row[x + 1]
                if v >= 0.5:
                    lit.append(x)
                    v -= 1
                if v:
                    e = v / 8
                    row[x + 2] += e; row[x + 3] += e
                    nxt[x] += e; nxt[x + 1] += e; nxt[x + 2] += e
                    after[x + 1] += e
            out[y, lit] = True
        row, nxt, after = nxt, after, [0.0] * (w + 4)
    return out


def pack(frame):
    """One frame as the FPGA would get it: rows top down, leftmost pixel in the high bit."""
    return np.packbits(frame, axis=1).tobytes()
