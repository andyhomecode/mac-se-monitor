"""Two front pages: today in history, then today's news. London for the masthead, New York for the news, Geneva for the small print.

The history is Wikipedia's hand-picked stories for the date. The news is NPR's, led by the first story that has a photo."""
import unicodedata
import numpy as np
from PIL import Image, ImageDraw, ImageOps
from screen import W, H, atkinson, font
import art
import feeds
import macui

PICTURE = 160, 176                                          # the most room it gets
EACH = 16                                                   # seconds for each page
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
    uses, needs = ("history", "news"), ("history",)
    box = 6, 24, W - 14, H - 30

    def __init__(self, sample=False, when=None):
        day, stories = feeds.on_this_day(when, sample)
        stories = [dict(s, text=plain(s["text"]), title=plain(s["title"])) for s in stories]
        self.pages = [self._page(day, "Today in History", dict(stories[0], title=f"{stories[0]['year']}: {stories[0]['title']}", caption=stories[0]["title"]),
                                 [dict(s, title=str(s["year"])) for s in sorted(stories[1:], key=lambda s: -s["year"])])]
        news = [] if when else self._news(sample)
        if news:
            self.pages.append(self._page(day, "Today\u2019s News", news[0], news[1:], "Late City Edition"))
        self.frames = self.fps * EACH * len(self.pages)
        self.seconds = EACH * len(self.pages)

    @staticmethod
    def _news(sample):
        """Today's stories, the first one with a photo first."""
        out = []
        for s in (feeds.maybe("news", sample) or {}).get("stories") or ():
            pic = None
            if s["picture"] and not any(o["picture"] for o in out):
                try:
                    pic = feeds.picture(s["picture"])
                    pic.load()
                except OSError as e:
                    print("gazette:", e, flush=True)
            out.append(dict(title=plain(s["title"]), text=plain(s["words"]), picture=pic, caption="Photo: " + plain(s["credit"]) if pic and s["credit"] else "NPR"))
        return sorted(out, key=lambda s: s["picture"] is None)

    def _page(self, day, title, lead, briefs, price="Price: 128K"):
        f = macui.desktop(("File", "Edit", "Search", "Format", "Font", "Style"), open="gazette")
        inside = macui.window(f, *self.box, title)
        im = Image.fromarray(f)
        self.d = d = ImageDraw.Draw(im)
        d.fontmode = "1"
        left, right = inside[1].start + 10, inside[1].stop - 10
        top, foot = inside[0].start, inside[0].stop - 6
        name = font(36, "London")
        d.text(((left + right - int(d.textlength("The Daily Macintosh", name))) // 2, top + 2), "The Daily Macintosh", 0, name)
        y = top + 44
        small = font(9, "Geneva")
        d.line((left, y, right, y), 0)
        d.line((left, y + 14, right, y + 14), 0)
        d.line((left, y + 16, right, y + 16), 0)
        date = f"{day:%A, %B} {day.day}, {day.year}"
        d.text((left + 2, y + 2), f"Vol. {roman(day.year - FIRST_ISSUE)}, No. {day.timetuple().tm_yday}", 0, small)
        d.text(((left + right - int(d.textlength(date, small))) // 2, y + 2), date, 0, small)
        d.text((right - 2 - int(d.textlength(price, small)), y + 2), price, 0, small)
        y += 24
        split = left + 316
        d.line((split, y, split, foot), 0)
        self._lead(im, lead, left, y, split - 10 - left, foot)
        self._briefs(briefs, split + 9, y, right - split - 9, foot)
        return np.array(im)

    def _lead(self, im, s, x, y, w, foot):
        d = self.d
        big = font(24, "New York", "bold")
        head = s["title"]
        if len(wrap(d, head, big, w, 9)) > (1 if len(head) < 45 else 2):
            big = font(18, "New York", "bold")
        for line in wrap(d, head, big, w, 3):
            d.text((x, y - 3), line, 0, big)
            y += big.line - 2
        y += 4
        pic = self._picture(s["picture"], min(PICTURE[1], foot - y - 14))
        pw, ph = pic.size
        im.paste(pic, (x + 1, y + 1))
        d.rectangle((x, y, x + pw + 1, y + ph + 1), None, 0)
        caption = wrap(d, s["caption"], font(9, "Geneva"), pw, 1)[0]
        d.text((x, y + ph + 4), caption, 0, font(9, "Geneva"))
        beside = x + pw + 12
        for size in (14, 12):                               # the bigger type if it all fits
            body = font(size, "New York")
            if len(wrap(d, s["text"], body, x + w - beside, 99)) * body.line <= ph + 16:
                break
        n = (ph + 16) // body.line                          # lines that fit next to the picture
        lines = wrap(d, s["text"], body, x + w - beside, 99)
        for k, line in enumerate(lines[:n]):
            d.text((beside, y - 2 + k * body.line), line, 0, body)
        rest, y = " ".join(lines[n:]), y + max(ph + 20, 0)
        for line in wrap(d, rest, body, w, (foot - y) // body.line):
            d.text((x, y), line, 0, body)
            y += body.line

    def _picture(self, im, tall):
        if not im:
            ink = np.pad(art.TINY_MAC[0] | ~art.TINY_MAC[1], 3, constant_values=True)
            return Image.fromarray(ink.repeat(5, 0).repeat(5, 1))
        im = im.convert("RGBA")
        paper = Image.new("RGBA", im.size, "white")
        paper.alpha_composite(im)
        g = ImageOps.autocontrast(paper.convert("L"), 1)
        k = min(PICTURE[0] / g.width, tall / g.height)
        g = g.resize((max(round(g.width * k), 1), max(round(g.height * k), 1)), Image.LANCZOS)
        a = np.asarray(g, float) / 255
        return Image.fromarray(atkinson(a ** .8))           # a little lighter: the tube is small

    def _briefs(self, stories, x, y, w, foot):
        d = self.d
        body = font(10, "New York")
        head = font(14, "New York", "bold") if all(len(s["title"]) < 9 for s in stories) else font(12, "New York", "bold")
        for s in stories:
            title, words = wrap(d, s["title"], head, w, 5), wrap(d, s["text"], body, w, 99 if len(s["title"]) < 9 else 4)
            deep = len(title) * (head.line - 3)
            if y + deep + len(words) * body.line > foot:
                if len(words) < 3 or y + deep + 2 * body.line > foot or len(s["title"]) < 9:
                    continue                                # no room: try a shorter one
                words = wrap(d, s["text"], body, w, min((foot - y - deep) // body.line, 4))
            for line in title:
                d.text((x, y - 3), line, 0, head)
                y += head.line - 3
            for line in words:
                d.text((x, y), line, 0, body)
                y += body.line
            y += 7

    def frame(self, i):
        import transitions                                  # it borrows wrap() from here
        k, n = divmod(i, self.fps * EACH)
        if k and n < 10:                                    # turn the page
            return transitions.effect("barn door", self.pages[k - 1], self.pages[k], (n + 1) / 10)
        return self.pages[k]
