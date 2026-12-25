"""What everybody looked up on Wikipedia yesterday, counted down from ten in a HyperCard stack, with the pages' own pictures."""
import datetime as dt

import numpy as np
from PIL import Image, ImageOps

import art
import feeds
import icons
import macui
from paint import black, fill, lines, pen, shape, words
from screen import H, W, atkinson, font

FPS, EACH, TURN, LAST = 15, 4, 8, 9
PIC = 24, 46, 196, 232                                      # where a card's picture goes
EFFECTS = "wipe", "barn door", "checkerboard", "iris"


class Wikipedia:
    name, fps = "wikipedia", FPS
    uses = needs = "wikipedia",
    box, enter, title = None, "wipe", "Wikipedia\u2019s Top Ten"
    loading = "Looking it up on Wikipedia\u2026", art.bigger(icons.CARDS)

    def __init__(self, sample=False, when=None):
        d, _, _ = feeds.facts("wikipedia", sample)
        self.day = dt.date.fromisoformat(d["date"])
        pages = [(n, p["title"], p["views"], p) for n, p in enumerate(d["pages"][:10], 1)]
        self.cards = [self._card(*p, len(pages)) for p in reversed(pages)] + [self._list(pages)]
        self.each, self.pages, self.large = round(EACH * FPS), d["pages"][:10], {}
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
            words(d, 20, 13, "Wikipedia\u2019s Top Ten", font(12)); words(d, 478, 13, f"Most read {self.day:%A, %B %-d}", font(12), 1, 1)
            d.line((11, 288, 487, 288), 0)
            for x, way in ((400, -1), (450, 1)):            # the arrows
                d.polygon([(x + way * 14, 304), (x, 293), (x, 299), (x - way * 14, 299), (x - way * 14, 309), (x, 309), (x, 315)], 1, 0)
            words(d, 249, 298, where, font(12), 0, .5)
        art.stamp(f, art.cairo("%"), 24, 295)
        return f

    def _card(self, n, title, views, page, of):
        f = self._paper(f"Card {of + 1 - n} of {of + 1}")
        x, y, w, h = PIC
        pic = None
        try:
            pic = page.get("picture") and self._photo(feeds.picture(page["picture"]), w, h)
        except OSError as e:
            print("wikipedia:", e, flush=True)
        if not pic:                                         # Wikipedia's puzzle globe isn't ours to draw, so a plain one
            pic = np.ones((h, w), bool)
            art.stamp(pic, art.cairo("g", 8), (w - 144) // 2, (h - 130) // 2)
        else:
            pic = pic[0]
        ph, pw = pic.shape
        px, py = x + (w - pw) // 2, y + (h - ph) // 2
        with pen(f) as d:
            d.rectangle((px + 2, py + 2, px + pw + 3, py + ph + 3), 0); d.rectangle((px - 2, py - 2, px + pw + 1, py + ph + 1), 1, 0)
        f[py:py + ph, px:px + pw] = pic
        left, wide = x + w + 16, 478 - x - w - 16
        with pen(f) as d:
            big = font(72, "New York")
            words(d, left, 32, str(n), big, 0)
            words(d, 476, 52, f"{views:,}", font(18, "New York", "bold"), 0, 1); words(d, 476, 72, "people looked", font(9, "Geneva"), 0, 1)
            d.line((left, 98, 476, 98), 0)
            size = next((s for s in (36, 24, 18) if self._tall(title, s, wide) <= 2 and max(font(s, "New York").getlength(w_) for w_ in title.split()) <= wide), 18)
            yy = lines(d, left, 102, wide, title, font(size, "New York"), 0, 3) + 3
            if page.get("about") and page["about"] != title:
                yy = lines(d, left, yy, wide, page["about"], font(12), 0, 2, 15) + 4
            step = 13
            room = max((280 - yy) // step, 0)
            if page.get("words") and room > 1:
                lines(d, left, yy, wide, page["words"], font(10, "Geneva"), 0, room, step)
        return f

    @staticmethod
    def _photo(im, w, h):
        """(the picture in dots,), as big as fits."""
        im = im.convert("RGBA")
        paper = Image.new("RGBA", im.size, "white")
        paper.alpha_composite(im)
        g = ImageOps.autocontrast(paper.convert("L"), 1)
        k = min(w / g.width, h / g.height)
        g = g.resize((max(int(g.width * k), 1), max(int(g.height * k), 1)), Image.LANCZOS)
        return atkinson((np.asarray(g, float) / 255) ** .85),

    def _tall(self, title, size, wide):
        im = shape([(0, 0), (1, 1)])
        with pen(im) as d:
            f = font(size, "New York")
            return max((lines(d, 0, 0, wide, title, f, 0, 9)) // f.line, 1)

    def _list(self, pages):
        f = self._paper(f"Card {len(pages) + 1} of {len(pages) + 1}")
        with pen(f) as d:
            for k, (n, title, views, _) in enumerate(pages):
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
            if step:
                art.stamp(f, art.cairo("p"), round(492 - 50 * step), round(330 - 30 * step))
            if into >= self.each - 4:
                f[290:318, 432:468] ^= True
        return f

    # -- by hand ----------------------------------------------------------------

    paged, settle = True, None                              # the card's the thing: only a click covers it with the picture

    def stops(self):
        return len(self.cards)

    def first_stop(self, i):
        return min(i // self.each, len(self.cards) - 1)

    def pick(self, n, opened, t, age):
        """A card, and if it's open its picture as large as the screen."""
        f = self.cards[n]
        if not opened or n == len(self.cards) - 1:
            return f.copy()
        page = self.pages[-1 - n]
        if n not in self.large:
            full = black()
            try:
                pic = self._photo(feeds.picture(page["picture"]), W, H)[0] if page.get("picture") else None
            except OSError:
                pic = None
            if pic is None:                                 # no picture: all there is to say about it
                with pen(full) as d:
                    y = lines(d, 24, 20, W - 48, page["title"], font(36, "New York"), 1, 2)
                    lines(d, 24, y + 8, W - 48, page.get("words") or page.get("about") or "", font(14, "New York"), 1, (H - y - 20) // 18, 18)
            else:
                ph, pw = pic.shape
                full[(H - ph) // 2:(H - ph) // 2 + ph, (W - pw) // 2:(W - pw) // 2 + pw] = pic
                macui.caption(full, page["title"], 12, H - 18)
            self.large[n] = full
        import transitions
        return transitions.effect("iris", f, self.large[n], age / .5) if age < .5 else self.large[n].copy()
