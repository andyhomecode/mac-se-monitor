"""The front page of a hundred years ago today. It comes spinning in, as in the movies, and then its headlines, each cut out and held up."""
import datetime as dt
import re

import numpy as np
from PIL import Image, ImageOps

import art
import feeds
import icons
from paint import black, large, paragraph, pen, words
from screen import H, W, font

FPS, SPIN, LOOK, EACH = 15, 1.3, 8, 6                       # seconds
FALL = .5
# In 1926 these were ordinary words in a headline. They aren't going up on a wall here
NOT_THESE = re.compile(r"\b(negro\w*|colored|coons?|dark(y|ies)|japs?|chinam[ae]n|chinks?|nigg\w*|squaws?|lynch\w*|savages?|gyps\w*|klan\w*|rap(e|ed|ist)s?|half-?breeds?)\b", re.I)


def _ink(im, dark=.55):
    """A scan as plain black and white: letters want a clean edge, not dots."""
    a = np.asarray(ImageOps.autocontrast(im.convert("L"), 2), float) / 255
    return a > dark


class OldPaper:
    name, fps = "oldpaper", FPS
    uses = needs = "old_paper",
    box, enter, title = None, "iris", "100 Years Ago"
    loading = "Going down to the archive\u2026", art.bigger(icons.PRESS)
    paged = flat = True

    def __init__(self, sample=False, when=None):
        d, _, _ = feeds.facts("old_paper", sample, when)
        self.day, self.paper, self.city = dt.date.fromisoformat(d["date"]), d["paper"], d["city"]
        self.page = feeds.picture(d["picture"]).convert("L")
        self.page.load()
        self.whole = self._small(H - 16)
        self.clips = []
        for g in d["headlines"]:
            if not NOT_THESE.search(g["text"]):
                try:
                    self.clips.append((self._clip(feeds.picture(g["picture"])), g))
                except OSError as e:
                    print("oldpaper:", e, flush=True)
        self.clips = self.clips[:6]
        self.seconds = SPIN + LOOK + EACH * len(self.clips)
        self.frames = round(FPS * self.seconds)
        self.first = self._front()

    def _small(self, high):
        im = ImageOps.autocontrast(self.page, 2)
        im = im.resize((round(im.width * high / im.height), high), Image.LANCZOS)
        return np.asarray(im, float) / 255 > .62

    @staticmethod
    def _clip(im):
        """A clipping, as large as the screen allows, with its edges cut by hand."""
        k = min(484 / im.width, 314 / im.height)
        lit = _ink(im.resize((max(round(im.width * k), 1), max(round(im.height * k), 1)), Image.LANCZOS))
        h, w = lit.shape
        out, mask = np.ones((h + 16, w + 20), bool), np.ones((h + 16, w + 20), bool)
        out[8:8 + h, 10:10 + w] = lit
        r = np.random.default_rng(w * h)
        for side in range(4):
            long = mask.shape[side % 2 == 0]
            cut = np.interp(np.arange(long), np.linspace(0, long, 9), r.uniform(0, 6, 9)).astype(int)
            view = mask if side == 0 else mask.T if side == 1 else mask[::-1] if side == 2 else mask.T[::-1]
            view[np.arange(view.shape[0])[:, None] < cut[None, :]] = False
        return out, mask

    def _front(self):
        f = black()
        h, w = self.whole.shape
        f[8:8 + h, 8:8 + w] = self.whole
        x = 8 + w + 14
        with pen(f) as d:
            wide = 500 - x
            large(d, x, 18, "100 years", wide, (48, 36))
            large(d, x, 66, "ago today", wide, (48, 36))
            d.line((x, 126, 500, 126), 1, 3)
            words(d, x, 142, f"{self.day:%A}", font(24, "New York"))
            words(d, x, 172, f"{self.day:%B %-d}", font(36, "New York") if font(36, "New York").getlength(f"{self.day:%B %-d}") <= wide else font(24, "New York"))
            words(d, x, 214, self.day.year, font(48, "New York"))
            paragraph(d, x, 276, f"{self.paper}, {self.city}", wide, 60, (24, 18))
        return f

    def _spin(self, t):
        k = min(t / SPIN, 1)
        size = max(round((H - 16) * (.08 + .92 * k ** 1.5)), 8)
        im = self.page.resize((round(size * self.page.width / self.page.height), size), Image.BILINEAR)
        paper = Image.new("LA", im.size, (0, 255))
        paper.paste(im, (0, 0))
        paper = np.asarray(paper.rotate(-1080 * (1 - k), Image.BILINEAR, expand=True))
        f, (h, w) = black(), paper.shape[:2]
        cx, cy = round(256 + (8 + self.whole.shape[1] / 2 - 256) * k), H // 2
        x, y = cx - w // 2, cy - h // 2
        x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, W), min(y + h, H)
        part = paper[y0 - y:y1 - y, x0 - x:x1 - x]
        f[y0:y1, x0:x1] = (part[..., 0] > 140) & (part[..., 1] > 128)
        return f

    def _held(self, n, t):
        """A clipping, dropped on the page."""
        f = self.first.copy()
        f &= (np.indices(f.shape).sum(0) % 2 == 0)          # the page goes gray behind it
        (lit, mask), _ = self.clips[n]
        h, w = lit.shape
        k = min(t / FALL, 1)
        art.stamp(f, (np.zeros_like(lit), mask), (W - w) // 2 + 5, round((H - h) // 2 + 5 - (1 - k * k) * 380))
        art.stamp(f, (lit, mask), (W - w) // 2, round((H - h) // 2 - (1 - k * k) * 380))
        return f

    def frame(self, i):
        t = i / FPS
        if t < SPIN:
            return self._spin(t)
        if t < SPIN + LOOK:
            return self.first.copy()
        n, t = divmod(t - SPIN - LOOK, EACH)
        return self._held(min(int(n), len(self.clips) - 1), t)

    def stops(self):
        return 1 + len(self.clips)

    def first_stop(self, i):
        t = i / FPS - SPIN - LOOK
        return 0 if t < 0 else min(int(t // EACH), len(self.clips) - 1) + 1

    def pick(self, n, opened, t, age):
        return self._held(n - 1, age) if n else self.first.copy()
