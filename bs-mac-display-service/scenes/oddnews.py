"""The odd news, as the paper by the supermarket checkout would have had it: the whole front page, for each story.

The headlines are United Press International's own, and every one is true. The shouting around them is ours. A click opens the paper to the story."""
import datetime as dt
import re
import time

import numpy as np

import art
import feeds
import icons
from paint import ago, black, paragraph, pattern, pen, plain, shape, words, wrapped
from scenes.slides import Slides
from screen import H, W, font

FPS, EACH, MOST = 15, 8, 8                                  # seconds for one, and how many
MASTHEAD, PRICE = "Weekly Marvel", "65\u00a2"
SHOUTS = "Real!", "True!", "Honest!", "It\u2019s so!", "No joke!", "Really!", "Yes!", "Wow!"
# What's in the headline, and its picture from Cairo. The first that's right
PICTURES = [(re.compile(rf"\b(?:{what})", re.I), char) for what, char in (
    ("owl|emu|ostrich|bird|eagle|hawk|falcon|parrot|peacock|turkey|chicken|rooster", "U"), ("duck|goose|geese|swan|penguin", "~"), ("frog|toad", "c"), ("turtle|tortoise", "e"), ("crab|lobster", "K"), ("spider|bug|insect|bee|ant|cockroach", "d"),
    ("lizard|snake|python|goanna|alligator|crocodile|gator|iguana|dinosaur|reptile", "]"), ("fish|shark|whale|octopus|eel", '"'), ("dog|puppy|hound|chihuahua|cow|calf|calves|bull|steer|goat|sheep|pig|horse|donkey|llama|alpaca", "z"),
    ("toilet|potty|poo", "3"), ("ice cream", "!"), ("cake|pie|dessert", "5"), ("beer|wine|bottle", "4"), ("coffee", "\\"), ("egg", "`"), ("cactus", "*"), ("strawberr", "B"), ("mistletoe|christmas|santa", "L"), ("kitten|tree|squirrel", "^"),
    ("rubik|dice|puzzle|lego", "'"), ("tv|television|movie|film", "D"), ("train|locomotive|railroad", "J"), ("truck", "l"), ("sings?|singer|song|music|guitar|piano|loudest", "&"), ("lottery|jackpot|prize|wins?\\b", "8"),
    ("car|driver|driving|mileage", "\u00c5"), ("ball|baseball", "\u00c4"), ("moon|ufo|alien|planet|space", "g"), ("letter|mail|postcard|postal", "S"), ("suitcase|luggage|airport", "_"), ("key", "f"), ("ring|wedding|bride", ">"), ("shoes?|walk|barefoot", "N"),
    ("house|home|neighborhood", "%"), ("baby|toddler|infant", "m"), ("woman|girl|her\\b|mother|bride", "o"), ("man|boy|his\\b|father", "n"))]


def picture(title):
    return next((char for what, char in PICTURES if what.search(title)), "2")        # an eye, for anything else


def shout(title):
    """A headline in capitals, but with the quotation marks plain."""
    return plain(title).upper()


class OddNews(Slides):
    name, fps = "oddnews", FPS
    turns, extra_for = True, 8
    uses = needs = "odd_news",
    box, enter, title = None, "iris", "Odd News"
    loading = "Standing in line at the checkout\u2026", art.bigger(icons.TABLOID)

    def __init__(self, sample=False, when=None):
        d, _, _ = feeds.facts("odd_news", sample, when)
        self.stories = d["stories"][:MOST]
        if not self.stories:
            raise feeds.Nothing("a dull day")
        self.pages = {}
        self.lay_out([lambda t, n=n: self._page(n, t) for n in range(len(self.stories))], EACH)

    def _front(self, n):
        """One front page, in one of two makeups, without what moves."""
        if n in self.pages:
            return self.pages[n]
        s, f = self.stories[n], ~black()
        head = shout(s["title"])
        low = n % 2 or self._set(head, 326, 282)[0].line < 36                    # low: the picture's under the headline, not beside it
        with pen(f) as d:
            d.rectangle((0, 0, W, 49), 0)
            words(d, 10, 7, MASTHEAD, font(36, "New York", "bold")); words(d, W - 10, 12, PRICE, font(24, "Chicago"), 1, 1)
            f_, rows = self._set(head, W - 20, 178) if low else self._set(head, 326, 282)
            y = 56 if low else 52 + (290 - f_.line * len(rows)) // 2
            for k, r in enumerate(rows):
                words(d, W // 2 if low else 10, y + k * f_.line, r, f_, 0, .5 if low else 0)
        top = 56 + f_.line * len(rows) + 4 if low else 50
        x0 = 0 if low else 344
        f[top:, x0:] = pattern(.5)[top:, x0:]               # a photograph, more or less, with a screen behind it
        with pen(f) as d:
            d.line((x0, top, W, top), 0, 3)
            if not low:
                d.line((x0, top, x0, H), 0, 3)
        pic = art.fitted(picture(s["title"]), 300 if low else 150, H - top - 16)
        h, w = pic[0].shape
        cx, cy = (W * .4 if low else (344 + W) // 2), (top + H) // 2 + (0 if low else 34)
        glow = shape((cx - w * .75 - 8, cy - h * .75 - 8, cx + w * .75 + 8, cy + h * .75 + 8), "ellipse")
        glow[:top + 2], glow[:, :x0 + 2] = False, False
        f[glow] = True
        art.stamp(f, pic, round(cx - w / 2), round(cy - h / 2))
        self.pages[n] = f, ((W * .8, (top + H) / 2) if low else (430, 104))
        return self.pages[n]

    @staticmethod
    def _set(text, width, high):
        """The largest type it fits in."""
        for size, style in ((60, "bold"), (48, "bold"), (36, "bold"), (24, "bold")):
            big = font(size, "New York", style)
            rows = wrapped(text, big, width)
            if len(rows) * big.line <= high and all(big.getlength(r) <= width for r in rows):
                return big, rows
        return big, rows[:high // big.line]

    def _page(self, n, t):
        still, (x, y) = self._front(n)
        f = still.copy()
        k = min(max((t - .7) / .18, 0), 1)
        if k:                                               # the shout, stamped on
            text = SHOUTS[n % len(SHOUTS)]
            big = font(24, "New York", "bold")
            r = (max(big.getlength(text) / 2 + 20, 50)) * (1 + .5 * (1 - k)) * (1 + .03 * np.sin(t * 4))
            burst = [(x + (r if q % 2 else r * .8) * np.cos(q * np.pi / 14 + .1), y + (r if q % 2 else r * .8) * .66 * np.sin(q * np.pi / 14 + .1)) for q in range(28)]
            with pen(f) as d:
                d.polygon(burst, 0, 1)
                words(d, x, y - 13, text, big, 1, .5)
        if t < .5:                                          # it comes spinning out of the rack
            z = t / .5
            out = black()
            c, s = np.cos((1 - z) * 5) / z if z else 1, np.sin((1 - z) * 5) / z if z else 0
            if z < .05:
                return out
            gy, gx = np.mgrid[0:H, 0:W]
            u, v = gx - W / 2, gy - H / 2
            sx, sy = np.rint(c * u + s * v + W / 2).astype(int), np.rint(-s * u + c * v + H / 2).astype(int)
            on = (sx >= 0) & (sx < W) & (sy >= 0) & (sy < H)
            out[on] = f[sy[on], sx[on]]
            return out
        return f

    def more(self, n, age):
        """The story, inside."""
        s, f = self.stories[n], ~black()
        text = plain(s["words"])
        with pen(f) as d:
            d.rectangle((0, 0, W, 33), 0)
            words(d, 10, 3, "The Whole Story", font(24, "New York", "bold")); words(d, W - 10, 3, "page 2", font(24, "New York"), 1, 1)
            paragraph(d, 12, 44, text, W - 24, H - 84, (36, 24, 18), 0)
            words(d, 12, H - 32, "United Press International", font(18, "New York"), 0); words(d, W - 12, H - 32, ago(s["sent"], time.time()), font(18, "New York"), 0, 1)
        return f
