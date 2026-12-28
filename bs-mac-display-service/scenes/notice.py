"""The Notice Board: what's been sent to our ntfy topic in the last day, on a card in an engraved hand from an 1880s type foundry's catalog.

The words get there one way or another: a hand writes them, or stamps them, or somebody comes to point at them. Between notices a handkerchief may wipe the card.
The picture beside it arrives by any of a dozen odd ways, or it's stamped there, a bit crooked. If the words are small, a magnifying glass comes to help. Nobody
knows which it'll be: it's dealt anew each time (engraved.py has the hands and the ways).

The ones with priority come first and blink. Beside the card is what came with it: a picture, a QR code for its link, or its icon. Otherwise it's one of the
foundry's engravings, the kind of thing everybody pasted into MacPaint around 1990. With no notices it stays away, and a box says so to somebody who opens it.
Only its own web page is always there: then the cards are about the moon.

The right knob goes from one to the next. A click brings the picture, the code or all of the words closer. Holding it brings up two buttons: where to add more, and one to throw the notice away.
docs/noticeboard.md is about sending them."""
import datetime as dt
import functools
import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import art
import clip
import emoji
import engraved
import feeds
import macui
import prefs
import qr
from paint import black, large, pen, shape, wrapped
from scenes import reader
from scenes.gazette import plain, wrap
from scenes.slides import Slides
from screen import DATA, H, W, atkinson, font

TILT, SCALE = 28.2, .55                                     # the card's slope in the engraving, in degrees, and how large it's drawn
CARD_CORNER = 41, 363                                       # its left-hand corner in the engraving, pixels
CORNER = 172, 86                                            # where that corner goes on the screen
CARD, CARD_W, CARD_H, FINGER = (178, 71), 292, 166, 27      # so the card's there, this large. FINGER: how much of its right edge is under one
CLOSE, CLOSE_AT, CLEAR = .9, (12, 50), (26, 30, 452, 292)  # the card held up close, for its code: how large, where its corner goes, and what's clear of its edge and the thumb
BESIDE = 11, 52, 162, 276                                   # where what came with it goes
HAND_W = 190
WIPE, POINT, VISIT, THUMP, HIT, COME = 1.7, 3.4, 4.6, 1.3, .45, 2.1                             # seconds to wipe the card, for the pointing hand, for somebody who points, for the stamp, until it lands, and for a picture to get there
PEOPLE = dict(gentleman=1, miss=-1, cupid=1, old_woman=1, grin=-1)                                  # who comes to point at it. Two of them have a hand for a head. -1: they point the other way, so they're turned round
READ, GLASS, GROW, AWAY = 2.5, 3.2, .8, 1.                  # seconds with the card before the glass comes, that it looks around for, that it takes to grow, or shrink again, and to go away
GROWN = 22, 94, 464, 324                                    # and where it is then: the top of the card is still there behind it, and the thumb
SCROLL, PATIENCE = 17, 26                                   # dots a second that long words go by in it, and the most seconds it's there if nobody's at the knob
FIRST = 6                                                   # how many come round by themselves
PRIORITY = 4                                                # ntfy's: 4 is high and 5 is urgent
BARE = ("armchair", "barrel", "big_head", "eye", "fireplace", "frog_in_reeds", "grand_bed", "hat_stand", "little_man", "old_gent", "open_trunk", "owl", "safe", "sofa", "spectacles", "stout_man",
        "tortoise", "two_books", "wooden_chair")            # for when there's nothing: empty things, and people who shrug or are still looking


def _cut(name):
    return Image.open(os.path.join(DATA, "cuts", name + ".png")).convert("L")


def engravings():
    """Those that go beside a notice."""
    return sorted(n[4:-4] for n in os.listdir(os.path.join(DATA, "cuts")) if n.startswith("cut_"))


def asked(name):
    """The engraving that icon=locomotive or icon=engraved duck means, if any."""
    name = "".join(c for c in (name or "").lower() if c.isalnum()).removeprefix("engraved")
    return next((e for e in engravings() if e.replace("_", "") == name), None)


@functools.lru_cache(40)
def engraving(name, wide, tall):
    """One of them, True where white."""
    im = _cut("cut_" + name)
    k = min(wide / im.width, tall / im.height)
    im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    return atkinson(np.clip(np.asarray(im) / 255. * 1.1 - .02, 0, 1))


@functools.lru_cache(2)
def in_hand(scale, corner):
    """The hand with its card, a whole screen of it, True where white. The card's level: that turns the whole engraving."""
    t = np.radians(TILT)
    c, s = np.cos(t) / scale, np.sin(t) / scale
    (sx, sy), (x, y) = CARD_CORNER, corner
    big = _cut("hand_with_card").filter(ImageFilter.GaussianBlur(.5 / scale))
    cut = big.transform((W, H), Image.AFFINE, (c, s, sx - c * x - s * y, -s, c, sy + s * x - c * y), Image.BICUBIC, fillcolor=255)
    return atkinson(np.asarray(cut) / 255.)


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


@functools.lru_cache(5)
def visitor(who):
    """One of the people who come to point, pointing to the right: (ink, mask)."""
    ink = engraving(who, 190, 250)[:, ::PEOPLE[who]]
    return ink, engraved.solid(ink)


def sent(t):
    """When, as somebody would say it."""
    at, today = dt.datetime.fromtimestamp(t), dt.date.today()
    return f"{at:%-I:%M %p}" if at.date() == today else f"Yesterday, {at:%-I:%M %p}" if at.date() == today - dt.timedelta(1) else f"{at:%A, %-I:%M %p}"


class Notice(Slides):
    name, title, fps, adds = "notice", "Notice Board", 20, "notices"
    uses = needs = "message",
    spent = False                                           # was the last one thrown away?
    box = 8, 28, W - 17, H - 36
    extra_for, too_for, open_for = 12, 9, 60
    short_for = property(lambda self: max(18, self.lasts[0] / self.fps))        # the glass has to have time to go away again

    def __init__(self, sample=False, when=None, always=False):
        """always: with no notices, make some about the moon."""
        found = feeds.notices(sample)
        if not found and not always:
            raise feeds.Nothing
        self.notices = [n for n in found if n["priority"] >= PRIORITY] + [n for n in found if n["priority"] < PRIORITY]
        self.page = macui.desktop(("File", "Edit", "Goodies", "Font", "Style"), open="notice")
        self.inside = macui.window(self.page, *self.box, "Notice Board")
        self.page[self.inside] = in_hand(SCALE, CORNER)[self.inside]
        if not found:
            m = feeds.moon(when, sample)
            self.notices = [dict(id=None, priority=3, sent=None, click=None, picture=None, icon="moon", font=None, title=a, text=b) for a, b in
                            (("To-Night!", f"The Moon, {m['lit'] * 100:.0f}% lit."), ("Take Notice", f"Full moon {m['next_full'].astimezone():%A, %B %-d.}"))]
        for thing, sway in [("pen", 0), ("stamp", 0), ("lens", 0)] + [("cloth", 3 * k) for k in range(-3, 4)]:
            engraved.held(thing, sway)                      # these take a moment, the first time
        self._arrange()

    def _arrange(self):
        self.cards, self.fresh = {}, False
        self.begin()
        for n in range(min(len(self.notices), FIRST)):      # now, and not when it's on its way
            self._card(n), self._beside(n)
        self.fresh = True
        self.lay_out([(lambda t, n=n: self._show(n, t), self._long(n)) for n in range(min(len(self.notices), FIRST))])
        self.flat = not any(m["id"] for m in self.notices)
        self.too = range(FIRST, len(self.notices))
        self.__dict__.pop("_extras", None)

    deck = []                                               # engravings that haven't been seen lately, for all the boards to come
    shrugs = []                                             # and those for an empty one

    @staticmethod
    def bare():
        """What to say when there's nothing, and an engraving to say it with."""
        if not Notice.shrugs:
            Notice.shrugs = random.sample(BARE, len(BARE))
        ink = engraving(Notice.shrugs.pop(), 170, 170)
        return "Nothing here", (ink, np.ones_like(ink)), "Add More"

    def _deal(self):
        if not Notice.deck:
            Notice.deck = random.sample(engravings(), len(engravings()))
        return Notice.deck.pop()

    def begin(self):
        """Somebody's about to see it: how will everything get there this time?"""
        if self.fresh:                                      # it's been dealt, and not seen
            self.fresh = False
            return
        ways, words = [], []
        self.plans = []
        for n, m in enumerate(self.notices):
            ways = ways or random.sample(sorted(engraved.WAYS), len(engraved.WAYS))
            words = words or random.sample(("pen", "stamp", "point", "visit", "pen"), 5)
            fixed = bool(m["click"] or m["picture"])
            self.plans.append(dict(words=words.pop(), way="stamp" if not fixed and random.random() < .25 else ways.pop(), turn=random.choice((-1, 1)) * random.uniform(7, 19),
                                   wipe=n > 0 and random.random() < .6, who=random.choice(sorted(PEOPLE)), cut=asked(m["icon"]) or ("" if fixed or m["icon"] else self._deal())))
        self.cards = {k: v for k, v in self.cards.items() if k[0] != "beside"}

    @staticmethod
    def _write(m):
        """Seconds to write it."""
        return min(max((len(m["text"]) + len(m["title"])) / 15, 1.6), 5.5)

    def _hold(self, n):
        """Seconds that the glass is needed for, once it's grown. None if the card can be read without."""
        m, (_, _, tall, whole) = self.notices[n], self._card(n)
        if whole and (tall >= 32 or len(m["text"]) <= 40 or m["click"]):
            return None
        return max(6 + (len(self._large(n)) - GROWN[3] + GROWN[1]) / SCROLL, len(m["text"]) / 13 + 2)

    def _long(self, n):
        """Seconds for it all to arrive, to read it, and to see what came with it."""
        m, hold = self.notices[n], self._hold(n)
        many = len(m["text"]) + len(m["title"])
        if hold:
            return WIPE + max(self._write(m) + .7, VISIT) + COME + READ + GLASS + 2 * GROW + min(hold, PATIENCE) + AWAY + 1
        return min(WIPE + max(self._write(m), 2.5) + COME + 5 + many / 13 + 4 * bool(m["click"] or m["picture"]), 42 if many > 60 else 24)

    # -- a notice ---------------------------------------------------------------

    def _card(self, n):
        """(the hand with its card, the same with a frame round it, how tall its type is, and are all its words there?)"""
        if ("card", n) not in self.cards:
            m, f = self.notices[n], self.page.copy()
            whole, tall = self._letter(f, m)
            framed = f.copy()
            with pen(framed) as d:
                x, y = CARD
                d.rectangle((x + 4, y + 4, x + CARD_W - 5, y + CARD_H - 5), None, 0, 4)
            finger = np.s_[y + 84:y + 126, x + CARD_W - 32:x + CARD_W]
            framed[finger] = f[finger]                      # it's in front
            self.cards["card", n] = f, framed, tall, whole
        return self.cards["card", n]

    def _letter(self, f, m):
        """The words on the card, as large as they fit. (Is that all of them? How tall is a line?)"""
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
        return whole, min(map(len, rows), default=99)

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
        """What came with it: ((white, where it covers what's behind it), where its middle goes)."""
        if ("beside", n) not in self.cards:
            m, (x, y, w, h), parts = self.notices[n], BESIDE, []
            code = qr.picture(m["click"], w) if m["click"] else None
            if m["picture"]:
                parts.append(self._photo(m["picture"], w - 4, (h if code is None else h - len(code) - 8) - 4))
            elif code is not None and m["icon"]:            # it's over the code
                some = clip.icon(m["icon"], 96, min(h - len(code) - 8, 96)) or (asked(m["icon"]) and (engraving(asked(m["icon"]), w - 20, h - len(code) - 8), None))
                if some:
                    parts.append(some[0] if some[1] is None else some[0] | ~some[1])
            parts = [p for p in (*parts, code) if p is not None]
            pic = None
            if parts:                                       # one over the other
                tall, wide = sum(map(len, parts)) + 8 * (len(parts) - 1), max(p.shape[1] for p in parts)
                ink, top = np.ones((tall, wide), bool), 0
                for p in parts:
                    ink[top:top + len(p), (wide - p.shape[1]) // 2:(wide - p.shape[1]) // 2 + p.shape[1]] = p
                    top += len(p) + 8
                pic = ink, np.ones(ink.shape, bool)
            elif m["icon"]:
                pic = clip.icon(m["icon"], w - 20, w - 20)
            if pic is None:
                ink = engraving(self.plans[n]["cut"] or self._deal(), w, h)
                pic = ink, engraved.solid(ink)
            self.cards["beside", n] = pic, (x + w // 2, y + h // 2)
        return self.cards["beside", n]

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

    def look(self, n, t):
        """One there isn't much time for."""
        return self._show(n, t, False, False)

    def _show(self, n, t, hand=True, glass=True):
        """hand: all of it, from a blank card. Without, for somebody at the knob, the words are there already. glass: is there time for it?"""
        m, plan = self.notices[n], self.plans[n]
        plain_, framed, _, _ = self._card(n)
        here = min(n, len(self.plans) - 1)
        wipe = WIPE * plan["wipe"] if hand else 0
        words = {"pen": self._write(m) + .7, "stamp": THUMP, "point": POINT, "visit": VISIT}[plan["words"]] if hand else 0
        there = wipe + words                                # the words are, and now the picture comes
        if t < wipe:
            f = self._wiping(n, t / wipe)
        elif t < there:
            f = getattr(self, "_" + plan["words"])(n, t - wipe, words)
        else:
            f = (framed if m["priority"] >= PRIORITY and t * 1.6 % 1 < .6 else plain_).copy()
            self._arriving(f, here, t - there)
            hold, since = self._hold(n) if glass else None, t - there - COME - READ
            if hold and since > 0:
                self._magnified(f, n, since, min(hold, PATIENCE) if hand else hold)
        g = self.page.copy()
        g[self.inside] = f[self.inside]
        return g

    def _arriving(self, f, n, t):
        pic, (x, y) = self._beside(n)
        plan = self.plans[n]
        if plan["way"] != "stamp":
            engraved.arrive(f, pic, x, y, plan["way"], t / COME)
            return
        if t >= HIT:
            p, w, h = engraved.turned(pic, plan["turn"])
            engraved.art.stamp(f, p, round(x - w), round(y - h))
        self._thump(f, x, y + 40, t)

    @staticmethod
    def _thump(f, x, y, t):
        """The stamp comes down hard, rests, and goes back up."""
        if t < THUMP:
            up = (1 - min(t / HIT, 1) ** 3) * 330 + max(t - HIT - .3, 0) ** 2 * 1100
            engraved.put(f, "stamp", x + up * .35, y - up)
        if HIT <= t < HIT + .12:                            # everything jumps
            f[3:] = f[:-3].copy()

    def _stamp(self, n, t, long):
        f = (self._card(n)[0] if t >= HIT else self.page).copy()
        self._thump(f, CARD[0] + CARD_W // 2 - 10, CARD[1] + CARD_H - 26, t)
        return f

    def _pen(self, n, t, long):
        """Line by line, as a clerk would."""
        done, f = self._card(n)[0], self.page.copy()
        new = done != f
        busy = np.flatnonzero(np.diff(np.concatenate(([0], new.any(1).astype(int), [0]))))
        rows = [(a, b, *np.flatnonzero(new[a:b].any(0))[[0, -1]]) for a, b in zip(busy[::2], busy[1::2])]
        rows = [r for r in rows if r[1] - r[0] > 3] or [(CARD[1] + 60, CARD[1] + 80, CARD[0] + 40, CARD[0] + 60)]
        come, go = .35, .35
        left = np.clip((t - come) / (long - come - go), 0, 1) * sum(r[3] - r[2] + 1 for r in rows)
        x, y = rows[0][2], sum(rows[0][:2]) / 2
        for a, b, x0, x1 in rows:
            wide = x1 - x0 + 1
            if left <= 0:
                break
            x, y = x0 + min(left, wide), (a + b) / 2
            f[a - 4:b + 4, :int(x)] = done[a - 4:b + 4, :int(x)]
            left -= wide
        y += (9 * np.sin(t * 31)) * (come < t < long - go)
        away = max(1 - t / come, (t - long + go) / go, 0) ** 1.5
        engraved.put(f, "pen", x + 260 * away, y + 230 * away)
        return f

    def _point(self, n, t, long):
        """A hand that's insistent about it."""
        f = self._card(n)[0].copy()
        away, near = -HAND_W - 4, CARD[0] - HAND_W + 4
        go = np.clip(min((t - .2) / .5, (long - t) / .4), 0, 1)
        x = away + (near - away) * (1 - (1 - go) ** 2)
        if 1. < t < 2.6:                                    # two little jabs
            x -= 12 * abs(np.sin((t - 1.) * np.pi / .8))
        art.stamp(f, pointer(), int(x), CARD[1] + 46)
        return f

    def _visit(self, n, t, long):
        """Somebody walks on, and there's no doubt what they mean."""
        f, who = self._card(n)[0].copy(), self.plans[n]["who"]
        pic = visitor(who)
        h, w = pic[0].shape
        near = CARD[0] - w + 8
        if t < 1.2:
            x, step = -w + (near + w) * t / 1.2, t * 14
        elif t > long - 1:                                  # and off again, walking backwards, as one does before royalty
            x, step = near - (near + w) * (t - long + 1), t * 14
        else:
            x, step = near - 7 * abs(np.sin((t - 1.2) * 5)) * (t < 2.6), 0
        p, pw, ph = engraved.turned(pic, 5 * np.sin(step))
        art.stamp(f, p, round(x + w / 2 - pw), round((CARD[1] + 100 + 8 * np.sin(t * 3) if who == "cupid" else H - 12 - h / 2 - 5 * abs(np.sin(step))) - ph))
        return f

    def _wiping(self, n, k):
        """A handkerchief takes off the last notice, in three strokes, and its picture drops away."""
        f, was = self.page.copy(), self._card(n - 1)[0]
        x0, x1 = CARD[0] + 14, CARD[0] + CARD_W - FINGER
        q = np.clip((k - .12) / .74, 0, .9999) * 3
        stroke, along = int(q), q % 1
        way = 1 if stroke % 2 else -1                       # the first is from the right, where the hand is
        x = x0 + (x1 - x0) * (along if way > 0 else 1 - along)
        high = CARD_H / 3
        for j in range(stroke, 3):                          # what it hasn't got to yet
            band = np.s_[round(CARD[1] + j * high):round(CARD[1] + (j + 1) * high)]
            side = np.s_[:] if j > stroke else np.s_[:int(x)] if way < 0 else np.s_[int(x):]
            f[band, side] = was[band, side]
        pic, (px, py) = self._beside(n - 1)
        engraved.art.stamp(f, engraved.turned(pic, -50 * k * k)[0], round(px - pic[0].shape[1] / 2 - 60 * k * k), round(py - pic[0].shape[0] / 2 + 420 * k * k))
        away = max(1 - k / .12, (k - .86) / .14, 0)
        engraved.put(f, "cloth", x + 240 * away, CARD[1] + (stroke + .5) * high + 20 + 200 * away, round(-way * 3 * np.sin(np.pi * along)) * 3)
        return f

    # -- the magnifying glass ---------------------------------------------------

    def _large(self, n):
        """All of it, in the largest type that fits the glass, or 24 point on a paper that's longer than that."""
        if ("large", n) not in self.cards:
            m = self.notices[n]
            w, left = GROWN[2] - GROWN[0], 18
            wide, tall, face = w - 2 * left, GROWN[3] - GROWN[1] - 24, clip.typeface(m["font"])
            said = emoji.swap(m["text"], plain)
            blank = black()
            with pen(blank) as d:
                for size in (48, 36, 24):
                    f = emoji.Illustrated(font(size, face if size in clip.FONTS[face] else "New York"), 1)
                    head = font(min(size, 36), "New York", "bold")
                    rows = [f.picture(r) for r in wrap(d, said, f, wide, 99)]
                    top = [r for r in wrapped(m["title"], head, wide)] if m["title"] else []
                    long = sum(map(len, rows)) + len(top) * head.line + 10 * bool(top)
                    if long <= tall and all(p.shape[1] <= wide for p in rows):
                        break
            paper = np.ones((max(long, tall) + 24, w), bool)
            at = 12 + max(tall - long, 0) // 2
            for r in top:
                im = Image.new("1", (w, head.line), 1)
                d = ImageDraw.Draw(im); d.fontmode = "1"
                d.text(((w - int(head.getlength(r))) // 2, 0), r, 0, head)
                paper[at:at + head.line] = np.asarray(im)
                at += head.line
            at += 10 * bool(top)
            for p in rows:
                p = p[:, :wide]
                paper[at:at + len(p), left:left + p.shape[1]] = ~p[:len(paper) - at]
                at += len(p)
            self.cards["large", n] = paper
        return self.cards["large", n]

    def _magnified(self, f, n, t, hold):
        """A glass goes over the words, grows until they can be read from across the room, and when they have been, it shrinks and goes away again."""
        r = round(engraved.RING * engraved.SIZE["lens"])
        shut = GLASS + GROW + hold                          # when it starts to shrink
        gone = max((t - shut - GROW) / AWAY, 0)
        if gone >= 1:
            return
        q = np.clip((t - .7) / (GLASS - .7), 0, 1)
        off = max(1 - t / .7, 0) ** 2 + max(gone * 1.25 - .25, 0) ** 2                  # it stops for a moment first
        x, y = CARD[0] + 60 + 75 * (1 - np.cos(q * 3 * np.pi)) + 330 * off, CARD[1] + 44 + 74 * q + 120 * off
        if t < GLASS or gone:                               # twice the size
            gy, gx = np.mgrid[0:H, 0:W]
            under = np.hypot(gx - x, gy - y) <= r
            f[under] = f[np.clip((y + (gy[under] - y) / 2).astype(int), 0, H - 1), np.clip((x + (gx[under] - x) / 2).astype(int), 0, W - 1)]
            engraved.put(f, "lens", x, y)
            return
        go = min((t - GLASS) / GROW, (shut + GROW - t) / GROW, 1)
        go = go * go * (3 - 2 * go)
        x0, y0, x1, y1 = GROWN
        mix = lambda small, large: small + (large - small) * go
        x, y, a, b, bend = mix(x, (x0 + x1) / 2), mix(y, (y0 + y1) / 2), mix(r, (x1 - x0) / 2), mix(r, (y1 - y0) / 2), mix(r, 46)      # from a round one to one like those for reading the telephone book
        glass = lambda more: shape((x - a - more, y - b - more, x + a + more, y + b + more), "rounded_rectangle", bend + more)
        paper, page = self._large(n), np.ones((H, W), bool)
        down = int(np.clip((t - GLASS - GROW - 3) * SCROLL, 0, len(paper) - (y1 - y0)))
        page[y0:y1, x0:x1] = paper[down:down + y1 - y0]
        for more, ink in ((8, False), (6, True), (1, False)):
            f[glass(more)] = ink
        see = glass(-1)
        f[see] = page[see]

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
        return reader.show(self, extra, age) if isinstance(extra, reader.Page) else extra

    def _closer(self, m, whole):
        photo = self._photo(m["picture"], W, H, 0) if m["picture"] else None
        x0, y0, x1, y1 = CLEAR
        code = qr.picture(m["click"], y1 - y0 if photo is None else 150) if m["click"] else None
        if code is not None:                                # on the card still, held up close
            f = in_hand(CLOSE, CLOSE_AT).copy()
            h, w = code.shape
            left = x0 if photo is None else x1 - w
            photo = photo if photo is None else self._photo(m["picture"], left - x0 - 12, y1 - y0)
            f[(y0 + y1 - h) // 2:(y0 + y1 - h) // 2 + h, left:left + w] = code
            if photo is not None:
                h, w = photo.shape
                x, y = (x0 + 12 + left - w) // 2, (y0 + y1 - h) // 2
                f[y:y + h, x:x + w] = photo
                return f
            x, rows = x0 + w + 2, []
            for size, words, most in ((36, plain(m["title"] or m["text"]), 3), (24, "Point a telephone at this.", 4)):
                for s in (36, 24, 18)[(36, 24).index(size):]:
                    face = font(s, "New York", "bold" if size > 24 else "")
                    if all(face.getlength(word) <= x1 - x for word in words.split()):
                        break
                rows += [(row, face) for row in wrapped(words, face, x1 - x)[:most]] + [("", font(18, "New York"))]
            y = (y0 + y1 - sum(face.line for _, face in rows[:-1])) // 2
            with pen(f) as d:
                for row, face in rows:
                    d.text((x, y), row, 0, face)
                    y += face.line
            return f
        if photo is not None:
            f = black()
            h, w = photo.shape
            f[(H - h) // 2:(H - h) // 2 + h, (W - w) // 2:(W - w) // 2 + w] = photo
            return f
        return None if whole else reader.Page("Notice Board", m["title"] or "Notice", sent(m["sent"]) if m["sent"] else "", [m["text"]])

    # -- what holding the knob brings up -----------------------------------------

    settings = staticmethod(lambda: [prefs.Button("Add More\u2026")])
    asks = "Throw This Away\u2026"

    def question(self, n):
        """(what to ask, how to do it, and what to do here if that worked), for that second button."""
        m = self.notices[min(n, len(self.notices) - 1)]
        if not m["id"]:
            return None
        return "Throw this notice away?", lambda: feeds.throw_away(m["id"]), lambda: self._gone(m)

    def _gone(self, m):
        """It's been thrown away. The last one stays on the card until the next app comes."""
        left = [o for o in self.notices if o is not m]
        self.spent = not left
        if left:
            self.notices = left
            self._arrange()
