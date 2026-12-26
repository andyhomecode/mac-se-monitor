"""What everybody looked up on Wikipedia yesterday, counted down from ten in a HyperCard stack, with the pages' own pictures.

Each card has the picture, the title and what it is, in a few words. A click fills the screen with the picture and says how many looked."""
import datetime as dt
import re

import numpy as np
from PIL import Image, ImageOps

import art
import feeds
import icons
import macui
from paint import black, fill, large, lines, pen, sentences, words, wrapped
from screen import H, W, atkinson, font

FPS, EACH, TURN, LAST = 15, 5, 8, 9
PIC = 22, 42, 216, 236                                      # where a card's picture goes
EFFECTS = "wipe", "barn door", "checkerboard", "iris"


def short(title):
    """"King (2026 film)" is King."""
    return re.sub(r" \(.*\)$", "", title)


class Wikipedia:
    name, fps = "wikipedia", FPS
    short, extra_for = (-1, -2), 8                          # the list, and the first on it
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
        left, wide = x + w + 12, 480 - x - w - 12
        name = short(title)
        with pen(f) as d:
            words(d, left, 26, str(n), font(72, "New York", "bold"), 0)
            about, small = page.get("about") or "", font(24, "New York")
            about = "" if about == title else about
            for size in (48, 36, 24):                       # as large as leaves room for what it is
                big = font(size, "New York")
                rows = wrapped(name, big, wide)
                yy = 104 + len(rows) * big.line + 6
                room = (286 - yy) // small.line
                if max(map(big.getlength, rows)) <= wide and len(wrapped(about, small, wide)) <= room:
                    break
            yy = lines(d, left, 104, wide, name, big, 0, 4) + 6
            if about and room > 0:
                lines(d, left, yy, wide, about, small, 0, room)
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

    def _list(self, pages):
        f = self._paper(f"Card {len(pages) + 1} of {len(pages) + 1}")
        with pen(f) as d:
            for k, (n, title, _, _) in enumerate(pages[:5]):
                y = 38 + k * 49
                words(d, 62, y, str(n), font(36, "New York", "bold"), 0, 1)
                large(d, 78, y + 6 * (font(36, "New York").getlength(short(title)) > 400), short(title), 400, (36, 24), 0)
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
            if pic is None:                                 # no picture: the start of what there is to say about it
                with pen(full) as d:
                    y = lines(d, 14, 10, W - 28, short(page["title"]), font(48, "New York", "bold"), 1, 2) + 8
                    say, big = page.get("words") or page.get("about") or "", font(24, "New York")
                    room = (H - y) // big.line
                    lines(d, 14, y, W - 28, sentences(say, 3, big, W - 28, room), big, 1, room)
            else:
                ph, pw = pic.shape
                full[max((H - 44 - ph) // 2, 0):max((H - 44 - ph) // 2, 0) + ph, (W - pw) // 2:(W - pw) // 2 + pw] = pic
                full[H - 44:] = False
                with pen(full) as d:
                    d.line((0, H - 44, W, H - 44), 1, 2)
                    words(d, W / 2, H - 38, f"{page['views']:,} people looked", font(24, "New York"), 1, .5)
            self.large[n] = full
        import transitions
        return transitions.effect("iris", f, self.large[n], age / .5) if age < .5 else self.large[n].copy()
