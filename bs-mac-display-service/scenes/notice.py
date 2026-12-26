"""The Notice Board: what's been sent to our ntfy topic in the last day, on a card in an engraved hand from an 1880s type foundry's catalog. Another hand
makes sure you read it.

The ones with priority come first and blink. Beside the card is what came with it: a picture, a QR code for its link, or its icon. Otherwise it's one of the
foundry's engravings, the kind of thing everybody pasted into MacPaint around 1990. With no notices, the cards are about the moon.

The right knob goes from one to the next. A click brings the picture, the code or all of the words closer. Holding it asks whether to throw the notice away.
docs/noticeboard.md is about sending them."""
import datetime as dt
import functools
import os
import zlib

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import art
import clip
import emoji
import feeds
import macui
import qr
from paint import black, large, pen, wrapped
from scenes import reader
from scenes.gazette import plain, wrap
from scenes.slides import Slides
from screen import DATA, H, W, atkinson, font

TILT, SCALE = 28.2, .55                                     # the card's slope in the engraving, in degrees, and how large it's drawn
CARD_CORNER = 41, 363                                       # its left-hand corner in the engraving, pixels
CORNER = 172, 86                                            # where that corner goes on the screen
CARD, CARD_W, CARD_H, FINGER = (178, 71), 292, 166, 27      # so the card's there, this large. FINGER: how much of its right edge is under one
BESIDE = 11, 52, 162, 276                                   # where what came with it goes
HAND_W, HANDS_OFF = 190, 3.4                                # HANDS_OFF: seconds until the pointing hand has gone, and there's room for the rest
FIRST = 6                                                   # how many come round by themselves
PRIORITY = 4                                                # ntfy's: 4 is high and 5 is urgent


def _cut(name):
    return Image.open(os.path.join(DATA, "cuts", name + ".png")).convert("L")


def engravings():
    """Those that go beside a notice."""
    return sorted(n[4:-4] for n in os.listdir(os.path.join(DATA, "cuts")) if n.startswith("cut_"))


def asked(name):
    """The engraving that icon=locomotive or icon=engraved duck means, if any."""
    name = "".join(c for c in (name or "").lower() if c.isalnum()).removeprefix("engraved")
    return next((e for e in engravings() if e.replace("_", "") == name), None)


@functools.lru_cache(8)
def engraving(name, wide, tall):
    """One of them, True where white."""
    im = _cut("cut_" + name)
    k = min(wide / im.width, tall / im.height)
    im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    return atkinson(np.clip(np.asarray(im) / 255. * 1.1 - .02, 0, 1))


@functools.lru_cache(1)
def pointer():
    """The pointing hand, (ink, mask)."""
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


def sent(t):
    """When, as somebody would say it."""
    at, today = dt.datetime.fromtimestamp(t), dt.date.today()
    return f"{at:%-I:%M %p}" if at.date() == today else f"Yesterday, {at:%-I:%M %p}" if at.date() == today - dt.timedelta(1) else f"{at:%A, %-I:%M %p}"


class Notice(Slides):
    name, title, fps = "notice", "Notice Board", 20
    uses, needs = ("message", "moon"), ("moon",)
    box = 8, 28, W - 17, H - 36
    extra_for, too_for, open_for = 12, 9, 60

    def __init__(self, sample=False, when=None):
        found = feeds.notices(sample)
        self.notices = [n for n in found if n["priority"] >= PRIORITY] + [n for n in found if n["priority"] < PRIORITY]
        self.page = macui.desktop(("File", "Edit", "Goodies", "Font", "Style"), open="notice")
        self.inside = macui.window(self.page, *self.box, "Notice Board")
        # Level the card by turning the whole engraving, then dither it once.
        t = np.radians(TILT)
        c, s = np.cos(t) / SCALE, np.sin(t) / SCALE
        (sx, sy), (x, y) = CARD_CORNER, CORNER
        big = _cut("hand_with_card").filter(ImageFilter.GaussianBlur(.5 / SCALE))
        cut = big.transform((W, H), Image.AFFINE, (c, s, sx - c * x - s * y, -s, c, sy + s * x - c * y), Image.BICUBIC, fillcolor=255)
        self.page[self.inside] = atkinson(np.asarray(cut) / 255.)[self.inside]
        m = feeds.moon(when, sample)
        self.spare = [dict(id=None, priority=3, sent=None, click=None, picture=None, icon="moon", font=None, title=a, text=b) for a, b in
                        (("To-Night!", f"The Moon, {m['lit'] * 100:.0f}% lit."), ("Take Notice", f"Full moon {m['next_full'].astimezone():%A, %B %-d.}"))]
        self._arrange()

    def _arrange(self):
        self.notices = self.notices or self.spare
        self.cards = {}
        self.lay_out([(lambda t, n=n: self._show(n, t), self._long(m)) for n, m in enumerate(self.notices[:FIRST])])
        self.flat = not any(m["id"] for m in self.notices)
        self.too = range(FIRST, len(self.notices))
        self.__dict__.pop("_extras", None)

    @staticmethod
    def _long(m):
        """Seconds to read it, and to see what came with it."""
        return min(7 + len(m["text"]) / 14 + 4 * bool(m["click"] or m["picture"]), 22)

    # -- a notice ---------------------------------------------------------------

    def _card(self, n):
        """(the hand with its card, the same with a frame round it, what goes beside it, and are all its words there?)"""
        if n not in self.cards:
            m, f = self.notices[n], self.page.copy()
            whole = self._letter(f, m)
            framed = f.copy()
            with pen(framed) as d:
                x, y = CARD
                d.rectangle((x + 4, y + 4, x + CARD_W - 5, y + CARD_H - 5), None, 0, 4)
            finger = np.s_[y + 84:y + 126, x + CARD_W - 32:x + CARD_W]
            framed[finger] = f[finger]                      # it's in front
            self.cards[n] = f, framed, self._beside(n), whole
        return self.cards[n]

    def _letter(self, f, m):
        """The words on the card, as large as they fit. Is that all of them?"""
        face, width, mid = clip.typeface(m["font"]), CARD_W - FINGER - 18, CARD[0] + (CARD_W - FINGER) // 2 + 4
        edge = 18 if m["priority"] >= PRIORITY else 12      # room for its frame
        top, foot, whole = CARD[1] + edge, CARD[1] + CARD_H - edge, True
        with pen(f) as d:
            if m["title"]:
                sizes = [s for s in clip.FONTS[face] if 20 < s <= 28] or [18]
                bold = "bold" if face in ("New York", "Geneva", "Toronto") else ""
                top += large(d, mid, top - 4, plain(m["title"]) or " ", width, sizes, 0, .5, face, bold)
            if m["sent"]:
                small = font(18, "New York")
                foot -= small.line - 6
                words = sent(m["sent"])
                d.text((mid - int(small.getlength(words)) // 2, foot), words, 0, small)
            said = emoji.swap(m["text"], plain) or ("" if m["title"] or m["picture"] else "(Something a 1984 Mac can\u2019t say.)")
            rows, whole = self._fit(d, said, width, foot - top, face)
        y = top + max(foot - top - sum(map(len, rows)), 0) // 2
        for p in rows:
            art.stamp(f, (~p, p), mid - p.shape[1] // 2, y)
            y += len(p)
        return whole

    @staticmethod
    def _fit(d, words, width, tall, face):
        """(its lines, as pictures, in the largest type that fits; is it all there?)"""
        sizes = [(s, 1) for s in clip.FONTS[face] if s >= 18]
        if words and all(emoji.is_picture(c) for c in words if c != " "):
            sizes = [(24, 3), (24, 2)] + sizes
        for size, times in sizes + [(18, 1)]:
            f = emoji.Illustrated(font(size, face if size in clip.FONTS[face] else "New York"), times)
            rows = [f.picture(r) for r in wrap(d, words, f, width, 99)]
            if sum(map(len, rows)) <= tall and all(p.shape[1] <= width + 2 for p in rows):
                return rows, True
        words = " ".join(w[k:k + 20] for w in words.split() for k in range(0, len(w), 20))            # anything too long for a line is broken up
        rows, room = [], 0
        for p in map(f.picture, wrap(d, words, f, width, max(tall // f.words.line, 1))):
            room += len(p)
            if room > tall:
                break
            rows.append(p)
        return rows, False

    def _beside(self, n):
        """What came with it, as a frame of its own: (white, where it covers what's behind it)."""
        m, (x, y, w, h) = self.notices[n], BESIDE
        f, mask, parts = np.ones((H, W), bool), np.zeros((H, W), bool), []
        code = qr.picture(m["click"], w) if m["click"] else None
        if m["picture"]:
            parts.append(self._photo(m["picture"], w - 4, (h if code is None else h - len(code) - 8) - 4))
        parts = [p for p in (*parts, code) if p is not None]
        if not parts:
            pic = clip.icon(m["icon"], w - 20, w - 20) if m["icon"] else None
            if pic:
                ink, cover = pic
                parts.append(ink | ~cover)
            else:
                names = engravings()
                parts.append(engraving(asked(m["icon"]) or names[zlib.crc32((m["id"] or m["title"]).encode()) % len(names)], w, h))
        top = y + (h - sum(map(len, parts)) - 8 * (len(parts) - 1)) // 2
        for p in parts:
            at = np.s_[top:top + p.shape[0], x + (w - p.shape[1]) // 2:x + (w - p.shape[1]) // 2 + p.shape[1]]
            f[at], mask[at] = p, True
            top += len(p) + 8
        return f, mask

    @staticmethod
    def _photo(name, wide, tall, edge=2):
        """A picture that came with a notice, dithered, in a thin frame. None if it's gone."""
        try:
            im = feeds.picture(name).convert("L")
        except (OSError, ValueError, SyntaxError) as e:
            print("notice:", e, flush=True)
            return None
        k = min((wide - 2 * edge) / im.width, (tall - 2 * edge) / im.height)
        im = im.resize((max(round(im.width * k), 1), max(round(im.height * k), 1)), Image.LANCZOS)
        g = np.asarray(im) / 255.
        low, high = np.percentile(g, (1, 99))
        return np.pad(atkinson(np.clip((g - low) / max(high - low, .2), 0, 1)), edge)

    def _show(self, n, t, hand=True):
        """hand: the pointing one comes first, and what came with the notice takes its place."""
        m = self.notices[n]
        plain_, framed, (pic, mask), _ = self._card(n)
        f = (framed if m["priority"] >= PRIORITY and t * 1.6 % 1 < .6 else plain_).copy()
        if hand and t < HANDS_OFF:
            away, near = -HAND_W - 4, CARD[0] - HAND_W + 4
            go = np.clip(min((t - .2) / .5, (HANDS_OFF - t) / .4), 0, 1)
            x = away + (near - away) * (1 - (1 - go) ** 2)
            if 1. < t < 2.6:                                # two insistent little jabs
                x -= 12 * abs(np.sin((t - 1.) * np.pi / .8))
            layer = f.copy()
            art.stamp(layer, pointer(), int(x), CARD[1] + 46)
            f[self.inside] = layer[self.inside]
        else:
            f[mask] = pic[mask]
        return f

    # -- by hand ----------------------------------------------------------------

    def stops(self):
        return len(self.notices) if not self.flat or len(self.notices) > 1 else 0

    def pick(self, n, opened, t, age):
        n = min(n, len(self.notices) - 1)                   # one may just have gone
        extra = self.more(n, age) if opened else None
        return self._show(n, age, False) if extra is None else extra

    def more(self, n, age):
        """The picture, the code, or all of the words."""
        m = self.notices[n]
        if not m["id"]:
            return None
        if ("more", n) not in self.cards:
            self.cards["more", n] = self._closer(m, self._card(n)[3])
        extra = self.cards["more", n]
        return extra.at(age) if isinstance(extra, reader.Page) else extra

    def _closer(self, m, whole):
        photo = self._photo(m["picture"], W, H, 0) if m["picture"] else None
        code = qr.picture(m["click"], 300 if photo is None else 150) if m["click"] else None
        if photo is not None:
            f = black()
            h, w = photo.shape
            f[(H - h) // 2:(H - h) // 2 + h, (W - w) // 2:(W - w) // 2 + w] = photo
            if code is not None:
                f[-len(code):, -code.shape[1]:] = code
            return f
        if code is not None:
            f = np.ones((H, W), bool)
            h, w = code.shape
            f[(H - h) // 2:(H - h) // 2 + h, 4:4 + w] = code
            with pen(f) as d:
                x, y = w + 12, 24
                for size, words in ((36, m["title"] or m["text"]), (24, "Point a telephone at this.")):
                    face = font(size, "New York", "bold" if size > 24 else "")
                    for row in wrapped(words, face, W - x - 10)[:5 if size > 24 else 4]:
                        d.text((x, y), row, 0, face)
                        y += face.line
                    y += 16
            return f
        return None if whole else reader.Page("Notice Board", m["title"] or "Notice", sent(m["sent"]) if m["sent"] else "", [m["text"]])

    # -- throwing one away ------------------------------------------------------

    def question(self, n):
        """(what to ask, how to do it, and what to do here if that worked), when the knob's held."""
        m = self.notices[min(n, len(self.notices) - 1)]
        if not m["id"]:
            return None
        return "Throw this notice away?", lambda: feeds.throw_away(m["id"]), lambda: self._gone(m)

    def _gone(self, m):
        """It's been thrown away."""
        self.notices = [o for o in self.notices if o is not m]
        self._arrange()
