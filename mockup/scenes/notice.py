"""Two engraved hands from 1880s type-foundry catalogs: one holds a card, the other makes sure you read it.

The kind of clip art everybody pasted into MacPaint around 1990."""
import datetime as dt
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from screen import W, H, DATA, atkinson, font
import art
import feeds
import macui

TILT = 28.2                                     # the card's slope in the engraving, degrees
SCALE = .40
CARD_CORNER = (41, 363)                         # its left-hand corner in the engraving, pixels
CARD = (198, 104)                               # where that corner goes on the screen
CARD_W, CARD_H = int(528 * SCALE), int(301 * SCALE)
HAND_W = 190
EACH = 5                                        # seconds a card stays


def _cut(name):
    return Image.open(os.path.join(DATA, "cuts", name + ".png")).convert("L")


class Notice:
    name, fps = "notice", 20
    box = 8, 28, W - 17, H - 36

    def __init__(self, sample=False, when=None):
        m = feeds.moon(when or dt.datetime.now(dt.timezone.utc))
        full = m["next_full"].astimezone()
        self.cards = [("To-Night!", "The Moon,", f"{m['lit'] * 100:.0f}% lit."),
                      ("Take Notice", "Full moon", full.strftime("%A, %b %-d."))]
        self.frames = self.fps * EACH * len(self.cards)

        self.page = macui.desktop(("File", "Edit", "Goodies", "Font", "Style"), open="notice")
        self.inside = macui.window(self.page, *self.box, "Clip Art")
        # Level the card by turning the whole engraving, then dither it once.
        t = np.radians(TILT)
        c, s = np.cos(t) / SCALE, np.sin(t) / SCALE
        (sx, sy), (x, y) = CARD_CORNER, CARD
        big = _cut("hand_with_card").filter(ImageFilter.GaussianBlur(.5 / SCALE))
        cut = big.transform((W, H), Image.AFFINE, (c, s, sx - c * x - s * y, -s, c, sy + s * x - c * y),
                            Image.BICUBIC, fillcolor=255)
        self.page[self.inside] = atkinson(np.asarray(cut) / 255.)[self.inside]
        self.hand = self._pointer()
        self.stills = [self._still(words) for words in self.cards]

    def _pointer(self):
        im = _cut("pointing_hand")
        im = im.resize((HAND_W, round(im.height * HAND_W / im.width)), Image.LANCZOS)
        ink = atkinson(np.asarray(im) / 255.)
        # What the outline encloses covers what's behind it. Thicken it first to close gaps.
        edge = Image.new("L", (im.width + 8, im.height + 8), 255)
        edge.paste(im.point(lambda v: 0 if v < 170 else 255), (4, 4))
        edge = edge.filter(ImageFilter.MinFilter(5))
        ImageDraw.floodfill(edge, (0, 0), 128)
        out = Image.fromarray(np.asarray(edge) == 128).convert("L").filter(ImageFilter.MaxFilter(3))
        return ink, np.asarray(out)[4:-4, 4:-4] == 0

    def _still(self, words):
        im = Image.fromarray(self.page)
        d = ImageDraw.Draw(im)
        d.fontmode = "1"
        for text, size, y in zip(words, (12, 24, 12), (18, 40, 82)):
            d.text((CARD[0] + (CARD_W - 14 - int(d.textlength(text, font(size)))) // 2, CARD[1] + y), text, 0, font(size))
        return np.asarray(im)

    def frame(self, i):
        k, i = divmod(i, self.fps * EACH)
        t = i / self.fps
        f = self.stills[k].copy()
        away, near = -HAND_W - 4, CARD[0] - HAND_W + 4
        go = np.clip(min((t - .5) / .6, (EACH - .3 - t) / .5), 0, 1)
        x = away + (near - away) * (1 - (1 - go) ** 2)
        if 1.5 < t < 3.1:                       # two insistent little jabs
            x -= 12 * abs(np.sin((t - 1.5) * np.pi / .8))
        layer = f.copy()
        art.stamp(layer, self.hand, int(x), CARD[1] + 34)
        f[self.inside] = layer[self.inside]
        return f
