"""The Daily Macintosh, a story to a page: today in history, then today's news. London for the masthead, New York for the news.

The pages turn by themselves. The history is Wikipedia's hand-picked stories for the date. The news is NPR's, and a click on a story reads all of it. One from history goes on as Wikipedia's page about it does."""
import time
import unicodedata

import numpy as np
from PIL import Image, ImageOps
from screen import W, H, atkinson, font
import effects
import feeds
import macui

EACH, TURN = 8, .6                                          # seconds for each page, and to turn it
HISTORY, NEWS = 3, 5                                        # pages of each, at most, counting the front page
SHORT = 170                                                 # letters: the longest story from history that fits a page
FIRST_ISSUE = 1983                                          # so 1984 is volume 1


def roman(n):
    out = ""
    for value, letters in ((100, "C"), (90, "XC"), (50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")):
        out += letters * (n // value)
        n %= value
    return out


def plain(text):
    """Swap letters the 1984 Mac didn't have for the nearest it did."""
    out = ""
    for c in text.replace("\u02bc", "\u2019").replace("\u2212", "-").replace("\u00a0", " "):
        try:
            c.encode("mac_roman")
        except UnicodeEncodeError:
            c = "".join(k for k in unicodedata.normalize("NFKD", c) if ord(k) < 128)
        out += c
    return " ".join(out.split())


def wrap(d, text, f, width, most):
    """Lines no wider than width, and no more of them than most; ends in ... if cut short."""
    lines, words = [], text.split()
    while words and len(lines) < most:
        line = words.pop(0)
        while words and d.textlength(f"{line} {words[0]}", f) <= width:
            line += " " + words.pop(0)
        lines.append(line)
    if words and lines:
        while " " in lines[-1] and d.textlength(lines[-1] + "\u2026", f) > width:
            lines[-1] = lines[-1].rsplit(" ", 1)[0]
        lines[-1] += "\u2026"
    return lines


class Gazette:
    name, fps = "gazette", 15
    short, extra_for = (1, 2), 18                            # the news, not the front page
    uses, needs = ("history", "news"), ("history",)
    box = 6, 24, W - 14, H - 30
    paged, settle = True, None

    def __init__(self, sample=False, when=None):
        day, stories = feeds.on_this_day(when, sample)
        stories = [dict(s, text=plain(s["text"])) for s in stories]
        rest = sorted([s for s in stories[1:] if len(s["text"]) <= SHORT][:HISTORY - 1], key=lambda s: -s["year"])
        news = [] if when else self._news(sample)
        many = 1 + len(rest) + len(news)
        self.pages = [self._front(day, stories[0])]
        self.pages += [self._page("Today in History", n, many, str(s["year"]), s["text"], s["picture"]) for n, s in enumerate(rest, 2)]
        self.first_news, self.news, self.history = len(self.pages), news, [stories[0], *rest]
        self.pages += [self._page("Today\u2019s News", n, many, "", s["title"], s["picture"]) for n, s in enumerate(news, len(self.pages) + 1)]
        self.read, self.din = {}, effects.Din()
        self.frames = self.fps * EACH * len(self.pages)
        self.seconds = EACH * len(self.pages)

    @staticmethod
    def _news(sample):
        """Today's stories, with their photos."""
        out = []
        for s in ((feeds.maybe("news", sample) or {}).get("stories") or ())[:NEWS]:
            pic = None
            if s["picture"]:
                try:
                    pic = feeds.picture(s["picture"])
                    pic.load()
                except OSError as e:
                    print("gazette:", e, flush=True)
            out.append(dict(title=plain(s["title"]), text=plain(s["words"]), picture=pic, by=plain(s.get("by") or ""), sent=s.get("sent"), link=s.get("link"),
                            whole=[plain(p) for p in s.get("whole") or ()]))
        return out

    # -- the pages --------------------------------------------------------------

    def _window(self, title):
        """An empty page: (the frame, left, right, top, bottom) with a margin."""
        f = macui.desktop(("File", "Edit", "Search", "Format", "Font", "Style"), open="gazette")
        inside = macui.window(f, *self.box, title)
        self.inside = inside
        return f, inside[1].start + 10, inside[1].stop - 10, inside[0].start, inside[0].stop - 6

    def _front(self, day, s):
        """The front page: the masthead, and the best story from this day in history."""
        from paint import clause, paragraph, pen, sentences, words
        f, left, right, top, foot = self._window("The Daily Macintosh")
        with pen(f) as d:
            words(d, (left + right) / 2, top + 1, "The Daily Macintosh", font(36, "London"), 0, .5)
            d.line((left, top + 48, right, top + 48), 0, 2)
            words(d, left, top + 51, f"{day:%A, %B} {day.day}", font(24, "New York"), 0)
            words(d, right, top + 51, f"Vol. {roman(day.year - FIRST_ISSUE)}", font(24, "New York"), 0, 1)
            d.line((left, top + 82, right, top + 82), 0, 2)
        y = top + 90
        beside = self._place(f, s["picture"], left, y, foot)
        with pen(f) as d:
            words(d, beside, y - 6, f"In {s['year']}", font(48, "New York", "bold"), 0)
            small = font(24, "New York")
            text = clause(sentences(s["text"], 1), small, right - beside, (foot - y - 48) // small.line)
            paragraph(d, beside, y + 50, text, right - beside, foot - y - 48, (36, 24), 0)
        return f

    def _page(self, section, n, many, head, text, picture):
        """An inside page: a year or a headline, as large as it fits, and its picture."""
        from paint import paragraph, pen, sentences, words
        f, left, right, top, foot = self._window("The Daily Macintosh")
        with pen(f) as d:
            words(d, left, top + 2, section, font(24, "New York", "bold"), 0)
            words(d, right, top + 2, f"Page {n}", font(24, "New York"), 0, 1)
            d.line((left, top + 34, right, top + 34), 0, 2)
        y = top + 44
        beside = self._place(f, picture, left, y, foot)
        with pen(f) as d:
            if head:
                words(d, beside, y - 8, head, font(72, "New York", "bold"), 0)
                y += 78
                text = sentences(text, 1)
            paragraph(d, beside, y, text, right - beside, foot - y, (48, 36, 24), 0)
        return f

    def _place(self, f, picture, x, y, foot):
        """Put a picture at the left. Returns where there's room beside it."""
        pic = self._picture(picture, 200, foot - y - 4)
        if pic is None:
            return x
        ph, pw = pic.shape
        f[y:y + ph + 4, x:x + pw + 4] = False
        f[y + 2:y + ph + 2, x + 2:x + pw + 2] = pic
        return x + pw + 18

    @staticmethod
    def _picture(im, wide, tall):
        if not im:
            return None
        im = im.convert("RGBA")
        paper = Image.new("RGBA", im.size, "white")
        paper.alpha_composite(im)
        g = ImageOps.autocontrast(paper.convert("L"), 1)
        if g.width > g.height:                              # a wide one loses its sides, so it isn't a strip
            keep = min(g.width, round(g.height * max(wide / tall, .95)))
            g = g.crop(((g.width - keep) // 2, 0, (g.width - keep) // 2 + keep, g.height))
        k = min(wide / g.width, tall / g.height)
        g = g.resize((max(round(g.width * k), 1), max(round(g.height * k), 1)), Image.LANCZOS)
        a = np.asarray(g, float) / 255
        return atkinson(a ** .8)                            # a little lighter: the tube is small

    def _story(self, n):
        """All there is about what's on a page, as long as that is."""
        from paint import ago
        from scenes import reader
        if n < self.first_news:
            s = self.history[n]
            return reader.Page("The Daily Macintosh", plain(s.get("about") or s["title"]), f"In {s['year']}. From Wikipedia", [s["text"], "", plain(s["words"])], link=s.get("link"))
        s = self.news[n - self.first_news]
        under = ", ".join(w for w in (f"By {s['by']}" if s["by"] else "NPR", ago(s["sent"], time.time()) if s["sent"] else "") if w)
        return reader.Page("The Daily Macintosh", s["title"], under, s["whole"] or [s["text"]], link=s["link"])

    def frame(self, i):
        from paint import turn_page
        k, n = divmod(i, self.fps * EACH)
        go = (n + 1) / (self.fps * TURN)
        self.din.step("page", k, "Page")
        if k and go < 1:
            y, x = self.inside
            return turn_page(self.pages[k - 1], self.pages[k], go, x.start, x.stop, y.start, y.stop)
        return self.pages[k].copy()

    # -- by hand ----------------------------------------------------------------

    def stops(self):
        return len(self.pages)

    def has_more(self, n):
        s = self.history[n] if n < self.first_news else self.news[n - self.first_news]
        return bool(s.get("words") or s.get("whole") or n >= self.first_news and s["text"])

    def first_stop(self, i):
        return i // (self.fps * EACH)

    def pick(self, n, opened, t, age):
        """A page, or all of the story that's on it, which goes by itself until somebody turns the knob."""
        self.din.step("page", n, "Page")
        if not opened or not self.has_more(n):
            return self.pages[n].copy()
        if n not in self.read:
            self.read[n] = self._story(n)
        from scenes import reader
        return reader.show(self, self.read[n], age)
