"""Pictures out of letters, for the bulletin board."""
import functools

import numpy as np
from PIL import Image, ImageFilter, ImageOps

import art
from screen import font

CW, CH = 6, 11                                              # one letter of 9-point Monaco
LETTERS = [chr(c) for c in range(32, 127)]


@functools.lru_cache(None)
def _shapes():
    """Every letter as a blurry little picture."""
    out = []
    for c in LETTERS:
        cell = np.zeros((CH, CW), bool)
        pic = font(9, "Monaco").picture(c)[:CH, :CW]
        cell[:pic.shape[0], :pic.shape[1]] = pic
        out.append(np.asarray(Image.fromarray(cell).convert("L").filter(ImageFilter.GaussianBlur(1.1)), float).ravel() / 255)
    return np.array(out)


def _match(tones, letters, even):
    """The letter most like each patch of an array of light, 0 to 1. even: how much its overall brightness matters more than its shape."""
    rows, cols = tones.shape[0] // CH, tones.shape[1] // CW
    shapes = _shapes()[[LETTERS.index(c) for c in letters]]
    cells = tones.reshape(rows, CH, cols, CW).swapaxes(1, 2).reshape(rows * cols, -1)
    off = (cells ** 2).sum(1)[:, None] - 2 * cells @ shapes.T + (shapes ** 2).sum(1)[None] + even * (cells.sum(1)[:, None] - shapes.sum(1)[None]) ** 2 / (CH * CW)
    return ["".join(letters[k] for k in row) for row in off.argmin(1).reshape(rows, cols)]


def picture(im, cols, rows):
    """A photo as lines of text. Bright is a busy letter, and lines come out as slashes and brackets."""
    g = ImageOps.autocontrast(ImageOps.fit(im.convert("L"), (cols * CW, rows * CH), Image.LANCZOS), 2).filter(ImageFilter.MedianFilter(5))
    fine, coarse = (np.asarray(g.filter(ImageFilter.GaussianBlur(r)), float) / 255 for r in (1.4, 16))
    return _match(np.clip(fine + .7 * (fine - coarse), 0, 1) ** 1.3 * .42, " .,:;-=+*%#@/\\|_()'`~<>vVoO8", 4)


def drawing(lit):
    """A black and white picture, one pixel to a dot, as lines of text. It's cut off to whole letters."""
    h, w = lit.shape[0] // CH * CH, lit.shape[1] // CW * CW
    soft = Image.fromarray(lit[:h, :w]).convert("L").filter(ImageFilter.GaussianBlur(1))
    return _match(np.asarray(soft, float) / 255 * .6, LETTERS, .5)


def glyph(char, cols, rows):
    """One of Cairo's pictures, very big, in letters."""
    mask = art.cairo(char)[1] & ~art.cairo(char)[0]
    ys, xs = np.where(mask)
    mask = np.pad(mask[ys.min():ys.max() + 1, xs.min():xs.max() + 1], 1)
    k = min(cols * CW / mask.shape[1], rows * CH / mask.shape[0])
    big = Image.fromarray(mask).convert("L").resize((int(mask.shape[1] * k), int(mask.shape[0] * k)), 0)
    page = Image.new("1", (cols * CW, rows * CH))
    page.paste(big, ((page.width - big.width) // 2, (page.height - big.height) // 2))
    return drawing(np.asarray(page))


def banner(text, ink="#"):
    """Big letters made of little ones, from Chicago's own dots."""
    pic = font(12).picture(text)
    ys = np.where(pic.any(1))[0]
    return ["".join(ink if dot else " " for dot in row) for row in pic[ys[0]:ys[-1] + 1]]
