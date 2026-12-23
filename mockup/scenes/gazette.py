"""Today in history as a front page: London for the masthead, New York for the news, Geneva for the small print.

The stories are Wikipedia's hand-picked ones for the date."""
import datetime as dt
import unicodedata
import numpy as np
from PIL import Image, ImageDraw, ImageOps
from screen import W, H, atkinson, font
import art
import feeds
import macui

PICTURE = 160, 176                                          # the most room it gets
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
    name, fps, frames = "gazette", 1, 1
    box = 6, 24, W - 14, H - 30

    def __init__(self, sample=False, when=None):
        day = (when or dt.datetime.now()).astimezone()
        stories = None
        if not sample:
            try:
                stories = feeds.on_this_day(day)
            except (OSError, ValueError, KeyError) as e:
                print("gazette:", e)
        stories = [dict(s, text=plain(s["text"]), title=plain(s["title"])) for s in stories or feeds.SAMPLE_HISTORY]

        f = macui.desktop(("File", "Edit", "Search", "Format", "Font", "Style"), open="gazette")
        inside = macui.window(f, *self.box, "Today in History")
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
        price = "Price: 128K"
        d.text((left + 2, y + 2), f"Vol. {roman(day.year - FIRST_ISSUE)}, No. {day.timetuple().tm_yday}", 0, small)
        d.text(((left + right - int(d.textlength(date, small))) // 2, y + 2), date, 0, small)
        d.text((right - 2 - int(d.textlength(price, small)), y + 2), price, 0, small)
        y += 24
        split = left + 316
        d.line((split, y, split, foot), 0)
        self._lead(im, stories[0], left, y, split - 10 - left, foot)
        self._briefs(sorted(stories[1:], key=lambda s: -s["year"]), split + 9, y, right - split - 9, foot)
        self.im = np.asarray(im)

    def _lead(self, im, s, x, y, w, foot):
        d = self.d
        big = font(24, "New York", "bold")
        head = f"{s['year']}: {s['title']}"
        if d.textlength(head, big) > w:
            big = font(18, "New York", "bold")
        for line in wrap(d, head, big, w, 2):
            d.text((x, y - 3), line, 0, big)
            y += big.line - 2
        y += 4
        pic = self._picture(s["picture"], min(PICTURE[1], foot - y - 14))
        pw, ph = pic.size
        im.paste(pic, (x + 1, y + 1))
        d.rectangle((x, y, x + pw + 1, y + ph + 1), None, 0)
        caption = wrap(d, s["title"], font(9, "Geneva"), pw, 1)[0]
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

    def _picture(self, path, tall):
        if not path:
            ink = np.pad(art.TINY_MAC[0] | ~art.TINY_MAC[1], 3, constant_values=True)
            return Image.fromarray(ink.repeat(5, 0).repeat(5, 1))
        im = Image.open(path).convert("RGBA")
        paper = Image.new("RGBA", im.size, "white")
        paper.alpha_composite(im)
        g = ImageOps.autocontrast(paper.convert("L"), 1)
        k = min(PICTURE[0] / g.width, tall / g.height)
        g = g.resize((max(round(g.width * k), 1), max(round(g.height * k), 1)), Image.LANCZOS)
        a = np.asarray(g, float) / 255
        return Image.fromarray(atkinson(a ** .8))           # a little lighter: the tube is small

    def _briefs(self, stories, x, y, w, foot):
        d = self.d
        head, body = font(14, "New York", "bold"), font(10, "New York")
        for k, s in enumerate(stories):
            lines = wrap(d, s["text"], body, w, 99)
            if y + head.line + len(lines) * body.line > foot:
                continue                                    # no room: try a shorter one
            d.text((x, y - 3), str(s["year"]), 0, head)
            y += head.line - 3
            for line in lines:
                d.text((x, y), line, 0, body)
                y += body.line
            y += 7

    def frame(self, i):
        return self.im
