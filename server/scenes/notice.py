"""Two engraved hands from 1880s type-foundry catalogs: one holds a card, the other makes sure you read it.

The card is the latest message sent to our ntfy topic. With no message, it's about the moon.

The kind of clip art everybody pasted into MacPaint around 1990."""
import datetime as dt
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from screen import W, H, DATA, atkinson, font
import art
import emoji
import feeds
import macui
from scenes.gazette import plain, wrap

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
    fresh = True                                # look for a new message each time it comes round
    box = 8, 28, W - 17, H - 36

    def __init__(self, sample=False, when=None):
        m = feeds.moon(when or dt.datetime.now(dt.timezone.utc))
        full = m["next_full"].astimezone()
        self.cards = [("To-Night!", "The Moon,", f"{m['lit'] * 100:.0f}% lit."),
                      ("Take Notice", "Full moon", full.strftime("%A, %b %-d."))]
        self.message = feeds.message(sample)
        self.frames = self.fps * EACH * (2 if self.message else len(self.cards))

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
        self.stills = [self._letter(self.message)] * 2 if self.message else [self._still(words) for words in self.cards]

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

    def _letter(self, m):
        """A message on the card, in the biggest type that fits."""
        im = Image.fromarray(self.page)
        d = ImageDraw.Draw(im)
        d.fontmode = "1"
        width, mid = CARD_W - 34, CARD[0] + (CARD_W - 14) // 2
        centered = lambda y, text, f: d.text((mid - int(d.textlength(text, f)) // 2, y), text, 0, f)
        head = ("Urgent! " if m["urgent"] else "") + plain(m["title"]) or "Take Notice"
        centered(CARD[1] - 5, wrap(d, head, font(12), width, 1)[0], font(12))
        top, foot = CARD[1] + 12, CARD[1] + CARD_H - 18
        if m.get("sent"):
            foot -= 12
            small = font(9, "Geneva")
            centered(foot + 1, dt.datetime.fromtimestamp(m["sent"]).strftime("%a %-I:%M %p"), small)
        words = emoji.swap(m["text"], plain) or "(Something a 1984 Mac can\u2019t say.)"      # nothing but strange emoji
        if any(map(emoji.is_picture, words)) and not self._fit(d, words, width, foot - top):
            words = "".join(c for c in words if not emoji.is_picture(c))     # no room for the pictures
        lines = self._fit(d, words, width, foot - top)
        f = np.array(im)
        y = top + (foot - top - sum(len(p) for p in lines)) // 2
        for p in lines:
            art.stamp(f, (~p, p), mid - p.shape[1] // 2, y)
            y += len(p)
        return f

    def _fit(self, d, words, width, tall):
        """The lines, as pictures, in the biggest type that fits. Without emoji the smallest always does, if cut short."""
        pictures = [emoji.is_picture(c) for c in words if c != " "]
        sizes = [(24, "Chicago", 1), (18, "New York", 1), (14, "New York", 1), (12, "New York", 1), (10, "Geneva", 1), (9, "Geneva", 1)]
        if all(pictures):
            sizes = [(24, "Chicago", 3), (24, "Chicago", 2)] + sizes
        for size, name, times in sizes:
            f = emoji.Illustrated(font(size, name), times)
            if size == 9:                                   # last chance: break up anything too long for a line
                words = " ".join(w[k:k + 24] for w in words.split() for k in range(0, len(w), 24))
            lines = [f.picture(s) for s in wrap(d, words, f, width, 99)]
            if sum(map(len, lines)) <= tall and all(p.shape[1] <= width + 2 for p in lines):
                return lines
        return None if any(pictures) else [f.picture(s) for s in wrap(d, words, f, width, tall // f.words.line)]

    def frame(self, i):
        k, i = divmod(i, self.fps * EACH)
        t = i / self.fps
        f = self.stills[k].copy()
        away, near = -HAND_W - 4, CARD[0] - HAND_W + 4
        go = np.clip(min((t - .5) / .6, (EACH - .3 - t) / .5), 0, 1)
        x = away + (near - away) * (1 - (1 - go) ** 2)
        if 1.5 < t < (4.6 if self.message and self.message["urgent"] else 3.1):    # two insistent little jabs, or more
            x -= 12 * abs(np.sin((t - 1.5) * np.pi / .8))
        layer = f.copy()
        art.stamp(layer, self.hand, int(x), CARD[1] + 34)
        f[self.inside] = layer[self.inside]
        return f
