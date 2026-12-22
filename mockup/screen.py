"""The Mac SE screen: 512 x 342, one bit per pixel. True = lit (white)."""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 512, 342
FRAME_BYTES = W * H // 8
HERE = os.path.dirname(os.path.abspath(__file__))
DATA, CACHE = os.path.join(HERE, "data"), os.path.join(HERE, "cache")

# ChicagoFLF isn't in the repo (its file says "All Rights Reserved").
FONTS = [os.environ.get("CHICAGO_TTF", ""), os.path.expanduser("~/ChicagoFLF.ttf"),
         "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]


def font(size=12):
    """Chicago is a 12-pixel bitmap design: 12, 24, 36... are the crisp sizes."""
    for path in FONTS:
        if path and os.path.exists(path):
            return ImageFont.truetype(path, size)
    raise SystemExit("no usable font; set CHICAGO_TTF")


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
