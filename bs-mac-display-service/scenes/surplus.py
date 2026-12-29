"""Surplus, as a Macintosh application: what the federal government's selling this week, the weirdest things first.

It opens on the catalog, a list of ways to go through it: The Weirdest, Highest Bids, Ending Soon, Nobody's Bid, Around New York, the ones somebody's watching, and Past Auctions. The knob picks one and a click opens it.
Then the knob goes from lot to lot, each with its picture, what's bid, how long there is, where it is, and how weird it is (weird.py). A click brings up what the government says about it, with buttons,
one of which watches it. Holding the knob always goes back out: to the lot, to the catalog, and from there to how it goes by itself.
By itself, and when somebody's opened it and does nothing, it deals out lots, more of the weird ones, and now and then a past auction.

What's for sale, the bids and the words are the government's, from the General Services Administration's auctions. The names are tidied (lotnames.py). The past ones were picked by hand from the 378,000 on its site
(data/surplus.json): name, highest bid, how many bid, the day it closed, and where. The highest bid isn't always a sale, since some have a price they won't go under, so it's never called one."""
import collections
import datetime as dt
import functools
import json
import os
import random
import re
import threading
import time

import numpy as np
from PIL import Image, ImageDraw

import art
import feeds
import icons
import lotnames
import macui
import prefs
import weird
from paint import large, pattern, pen, words, wrapped
from scenes.cams import develop, sharp
from scenes.corner import gray, made_up
from screen import DATA, H, W, bits, font

FPS = 12
PICTURE = 300, 225                                          # in dots
SHOT, FACTS, NAME = (4, 21, PICTURE[0] + 2, PICTURE[1] + macui.TITLE_H + 2), (311, 21, 196, PICTURE[1] + macui.TITLE_H + 2), (4, 272, 503, 65)               # the picture's window, the one beside it, and what it's called
LIST, ROW = (56, 32, 400, 290), 36                          # the catalog
MORE = 16, 26, 480, 304                                     # what they say about one
EACH, ROUND = 12, 12                                        # seconds for each by itself, and how many are in a round
PAST = 4                                                    # by itself, every so many is a past one
DRAW = .7                                                   # seconds that a picture takes to come down the screen
TOLD = 1.6                                                  # seconds that "Watching" stays up
MOST = 30                                                   # lots in one way of going through them
READ, SPEED = 3, 14                                         # what they say: seconds before it moves, and dots a second
WATCH, PICK, READY = 180, 60, 10                            # seconds after the last touch that we stay with a lot, or with the catalog, and how long the catalog waits for the first one. Then it goes by itself
QUIET, KEEP, AHEAD = 5, 40, 6                               # seconds after nobody's asked that we stop getting pictures, how many we keep, and how many we get ahead of the knob
AGAIN = 60                                                  # seconds until we ask again for one that didn't come
NEAR = "NY", "NJ", "CT", "PA"
BUTTONS = "Back", "Watch It", "Catalog"
LEVELS = ((2, "Dull"), (4, "Ordinary"), (5.5, "Useful"), (7, "Odd"), (8, "Strange"), (9.4, "Weird"), (99, "Very Weird"))                 # under that much weirdness, it's called that
WHO = (("medicine and surgery|veterans", "the VA"), ("drug enforcement", "the DEA"), ("customs", "Customs"), ("prisons", "the Bureau of Prisons"), ("land management", "the Bureau of Land Management"), ("reclamation", "the Bureau of Reclamation"),
       ("coast guard", "the Coast Guard"), ("forest service", "the Forest Service"), ("park service", "the Park Service"), ("fish and wildlife", "Fish and Wildlife"), ("department of the navy", "the Navy"), ("air force", "the Air Force"),
       ("department of the army", "the Army"), ("engineers", "the Corps of Engineers"), ("defense", "the Pentagon"), ("department of energy", "the Energy Department"), ("housing and urban", "Housing"), ("citizenship", "Immigration"), ("plant health", "Plant Health"), ("indian affairs", "Indian Affairs"), ("boundary and water", "the Border Commission"), ("equal employment", "Equal Employment"), ("jet propulsion", "the Jet Propulsion Lab"), ("aeronautics", "NASA"), ("federal aviation", "the FAA"), ("social security", "Social Security"),
       ("district courts", "the courts"), ("internal revenue", "the IRS"), ("geological", "the Geological Survey"), ("oceanic", "NOAA"), ("indian health", "the Indian Health Service"), ("highway", "Federal Highways"), ("bureau of investigation", "the FBI"),
       ("secret service", "the Secret Service"), ("marshals", "the Marshals"), ("food and drug", "the FDA"), ("natural resources", "the Conservation Service"), ("power admin", "the Power Administration"), ("presidio", "the Presidio"), ("smithsonian", "the Smithsonian"))


def whose(agency):
    """What people call it. Empty if we don't know."""
    return next((says for words_, says in WHO if re.search(words_, agency.lower())), "")


def money(n):
    return f"${n:,.0f}" if n < 1e6 or n % 1e5 else f"${n / 1e6:g} million"


def place(city, state):
    """A town, as it's written on a letter."""
    return f"{city.title() if city.isupper() or city.islower() else city}, {state}".strip(", ")


def when(lot, today):
    """How long there is."""
    day = dt.date.fromisoformat(lot["ends"] if lot["open"] else lot["starts"])
    n, verb = (day - today).days, "Ends" if lot["open"] else "Starts"
    return "It\u2019s over" if n < 0 and lot["open"] else f"{verb} today" if n <= 0 else f"{verb} tomorrow" if n == 1 else f"{verb} {day:%A}" if n < 7 else f"{verb} {day:%b} {day.day}"


def level(much):
    return next(says for under, says in LEVELS if much < under)


@functools.lru_cache(None)
def past():
    """Past auctions, each like a lot."""
    with open(os.path.join(DATA, "surplus.json"), encoding="utf-8") as f:
        rows = json.load(f)
    return [dict(id=f"past{n}", name=name, bid=bid, bidders=many, ends=day, city=city, state=state, gone=True, weird=0) for n, (name, bid, many, day, city, state) in enumerate(rows)]


class Prints:
    """The lots' pictures: the one somebody's looking at, and then the ones that may be next."""

    def __init__(self):
        self.lock, self.thread, self.asked, self.want = threading.Lock(), None, 0, ()
        self.kept, self.missed = collections.OrderedDict(), {}                                # {lot: its dots, or None if there's no picture}. missed: when one didn't come

    def _run(self):
        while time.monotonic() - self.asked < QUIET:
            who = next((n for n in self.want if n not in self.kept and time.monotonic() - self.missed.get(n, -9e9) > AGAIN), None)
            if who is None:
                time.sleep(.05)
                continue
            try:
                shot = feeds.surplus(who)
                self.keep(who, None if shot is None else gray(shot[None])[0])
            except (OSError, ValueError) as e:
                print(f"surplus: no picture: {e}", flush=True)
                self.missed[who] = time.monotonic()

    def keep(self, who, shot):
        dots = None if shot is None or sharp(shot) < .3 else fitted(shot)                     # a blank one's no picture
        with self.lock:
            self.kept[who] = dots
            while len(self.kept) > KEEP:
                self.kept.popitem(last=False)

    def ask(self, some):
        """Somebody's looking at the first of these, and may want the others."""
        self.asked, self.want = time.monotonic(), tuple(some)
        if feeds.can_ask() and not (self.thread and self.thread.is_alive()):
            self.thread = threading.Thread(target=self._run, daemon=True, name="surplus")
            self.thread.start()

    def look(self, who):
        """(its dots, or None; do we know that there aren't any?)"""
        with self.lock:
            if who in self.kept:
                self.kept.move_to_end(who)
                return self.kept[who], self.kept[who] is None
        return None, who in self.missed


prints = Prints()                                           # one for every copy of the app


def fitted(shot):
    """A picture in grays, in dots, filling its window if it's nearly that shape. A tall one stands in the middle of it."""
    (w, h), (tall, wide) = PICTURE, shot.shape
    ratio = min(max(wide / tall, .95), 1.6)                 # no more of it's cut off than that
    if wide / tall > ratio:
        cut = round((wide - tall * ratio) / 2); shot = shot[:, cut:wide - cut or None]
    elif wide / tall < ratio:
        cut = round((tall - wide / ratio) / 2); shot = shot[cut:tall - cut or None]
    k = max(w / shot.shape[1], h / shot.shape[0]) if .8 < shot.shape[1] / shot.shape[0] / (w / h) < 1.2 else min(w / shot.shape[1], h / shot.shape[0])
    dots = develop(shot, max(round(shot.shape[1] * k), 1), max(round(shot.shape[0] * k), 1))
    y, x = max((dots.shape[0] - h) // 2, 0), max((dots.shape[1] - w) // 2, 0)
    dots = dots[y:y + h, x:x + w]
    out = pattern(.5)[:h, :w].copy()
    y, x = (h - dots.shape[0]) // 2, (w - dots.shape[1]) // 2
    out[y:y + dots.shape[0], max(x - 1, 0):x + dots.shape[1] + 1] = False
    out[y:y + dots.shape[0], x:x + dots.shape[1]] = dots
    return out


@functools.lru_cache(None)
def stamp(*rows):
    """A rubber stamp, a little crooked, and not inked the same all over. (ink)"""
    big = font(72 if len(rows) == 1 else 48, "New York", "bold")
    w, h = int(max(big.getlength(r) for r in rows)) + 32, len(rows) * big.line + 16
    im = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(im)
    d.fontmode = "1"
    d.rounded_rectangle((2, 2, w - 3, h - 3), 12, 0, 255, 6)
    for k, r in enumerate(rows):
        words(d, w // 2, 10 + k * big.line, r, big, 255, .5)
    m = np.asarray(im.rotate(9, Image.Resampling.BICUBIC, True)) > 110
    worn = np.asarray(Image.fromarray((np.random.default_rng(3).random((12, 30)) * 255).astype(np.uint8)).resize(m.shape[::-1], Image.Resampling.BICUBIC))
    return m & (np.random.default_rng(4).random(m.shape) > np.clip((worn - 150.) / 160, .02, .6))


class Surplus:
    name, fps = "surplus", FPS
    uses = needs = "surplus",
    enter, title = "iris", "Surplus"
    loading = "Going once\u2026", art.bigger(icons.TAG)
    seconds, frames = 3 * EACH, EACH * ROUND * FPS
    long_for, short_for = ROUND * EACH, 2 * EACH
    adrift = 0                                              # when one that somebody opened was last going by itself. Every copy knows
    MENUS = "File", "Edit", "Catalog", "Bid"
    box = SHOT

    def __init__(self, sample=False, when=None):
        d, _, _ = feeds.facts("surplus", sample)
        self.sample, self.own, self.fresh = sample, Prints() if sample else prints, False
        self.today = dt.date.today()
        lots, seen = [], set()
        for l in d["lots"]:
            l = dict(l, name=lotnames.called(l["name"]), weird=weird.weirdness(l["name"], l["bid"]), gone=False)
            if l["ends"] >= self.today.isoformat() and (l["name"], l["state"]) not in seen:    # the same thing six times is only up once
                seen.add((l["name"], l["state"]))
                lots.append(l)
        if not lots:
            raise feeds.Nothing("nothing for sale")
        self.lots = sorted(lots, key=lambda l: (-l["weird"], -l["bid"], l["name"]))
        self.desk = macui.desktop(self.MENUS)
        self.desk[macui.MENU_H:] = np.indices((H - macui.MENU_H, W)).sum(0) % 2 == 0           # only crumbs of the icons would show
        macui.round_corners(self.desk)
        if sample:
            for k, l in enumerate(self.lots):
                self.own.keep(l["id"], made_up(k * 3) if l["picture"] else None)
        self.kept = None, None                              # a page that's been drawn: (which, the picture)
        self._start()
        self._ahead()                                       # so there's something to show when we come on

    def begin(self):
        """It's coming on."""
        Surplus.adrift = 0
        self._start()

    def _start(self):
        """By itself, with some lots to go through."""
        self.hand, self.at, self.up, self.more = False, 0, None, None                         # at: the row of the catalog. up: (the lots that the knob goes through, which one's up). more: (the button the knob's at, since when), if what they say is up
        self.since, self.touched, self.used = None, time.time(), False                        # since: when it began to go by itself, if somebody opened it. used: has anybody touched it?
        self.moved, self.told = time.time(), None                                             # told: (what we say, since when)
        self.round, self.deck, self.playing, self.came = [], self._dealt(), 0, (None, None)                      # round: what's come up. came: (the lot whose picture's up, how long it had been up when that came)

    def _dealt(self):
        """Lots in the order they'll come up by themselves: chance, but a weird one has a much better one. Dull ones never do."""
        some = [l for l in self.lots if l["weird"] >= 4.5 and l["picture"]] or self.lots
        return sorted(some, key=lambda l: random.random() ** (1 / 1.6 ** min(l["weird"], 11)), reverse=True)

    def hands_on(self, by_hand):
        """Somebody who opened it gets the catalog. If it's been going by itself since, and only has new data, it goes on."""
        if by_hand:
            self._start()
            self.hand = True
            if time.time() - Surplus.adrift < 5:
                self._drift()

    def _drift(self):
        """Nobody's using it: the same as when it comes on by itself."""
        self.hand, self.up, self.more, self.told = False, None, None, None
        self.round, self.playing, self.came, self.since = [], 0, (None, None), time.time()

    # -- the catalog ----------------------------------------------------------------

    def watched(self):
        """The ones that somebody's watching and that are still for sale, the ones that end first, first."""
        some = prefs.get(self.name, "watching", [])
        return sorted((l for l in self.lots if l["id"] in some), key=lambda l: l["ends"])

    def catalog(self):
        """[(what it's called, what's in it)], without the empty ones."""
        bids, still = [l for l in self.lots if l["bid"]], [l for l in self.lots if l["open"]]
        first = min((l["ends"] for l in still), default="")
        soon = [l for l in still if l["ends"] <= max(first, (self.today + dt.timedelta(1)).isoformat())]
        gone = past()
        rows = [("Watching", self.watched()), ("The Weirdest", self.lots), ("Highest Bids", sorted(bids, key=lambda l: -l["bid"])), ("Ending Soon", soon), ("Nobody\u2019s Bid", [l for l in still if not l["bidders"]]),
                ("Around New York", [l for l in self.lots if l["state"] in NEAR]), ("Past Auctions", random.Random(self.today.toordinal()).sample(gone, len(gone)))]
        return [(name, some[:MOST] if name != "Past Auctions" else some) for name, some in rows if some]

    def _catalog(self):
        rows = self.catalog()
        self.at = min(self.at, len(rows) - 1)
        f, (x, y, w, h) = self.desk.copy(), LIST
        macui.window(f, *LIST, "Government Surplus")
        big, small = font(24), font(18, "New York")
        with pen(f) as d:
            words(d, x + w // 2, y + 24, f"{len(self.lots)} things for sale", small, 0, .5)
            top = y + 50
            d.line((x, top - 3, x + w - 1, top - 3), 0)
            step = min(ROW, (h - 54) // len(rows))
            for k, (name, some) in enumerate(rows):
                ry, on = top + k * step, k == self.at
                if on:
                    d.rectangle((x + 1, ry, x + w - 2, ry + step - 1), 0)
                words(d, x + 20, ry + (step - big.line) // 2, name, big, int(on)); words(d, x + w - 20, ry + (step - big.line) // 2, len(some), big, int(on), 1)
        return f

    # -- a lot ----------------------------------------------------------------------

    def _meter(self, d, x, y, w, much):
        """How weird it is, in ten boxes."""
        words(d, x + w // 2, y, level(much), font(24, "New York", "bold"), 0, .5)
        wide, on = (w - 4) // 10, min(max(round(much), 0), 10)
        for k in range(10):
            left = x + 3 + k * wide
            d.rectangle((left, y + 30, left + wide - 4, y + 44), int(k >= on), 0)

    def _facts(self, lot, where):
        """Everything about one but its picture. where: where it is in the ones that the knob goes through."""
        f = self.desk.copy()
        who = whose(lot["agency"])
        macui.window(f, *SHOT, f"From {who}" if who else "For Sale")
        macui.window(f, *FACTS, where)
        x, y, w, h = FACTS
        middle, plain = x + w // 2, font(24, "New York")
        with pen(f) as d:
            top = y + macui.TITLE_H + 4
            large(d, middle, top, money(lot["bid"]) if lot["bid"] else "No bids", w - 12, (36, 24), 0, .5, style="bold")
            words(d, middle, y + macui.TITLE_H + 46, f"{lot['bidders']} bidder{'s' * (lot['bidders'] != 1)}" if lot["bidders"] else "to start" if lot["bid"] else "so far" if lot["open"] else "yet", plain, 0, .5)
            top = y + macui.TITLE_H + 88
            d.line((x + 10, top - 4, x + w - 11, top - 4), 0)
            large(d, middle, top, when(lot, self.today), w - 10, (24, 18), 0, .5)
            large(d, middle, top + 30, place(lot["city"], lot["state"]), w - 10, (24, 18, 14), 0, .5)
            d.line((x + 10, top + 63, x + w - 11, top + 63), 0)
            self._meter(d, x + 8, top + 66, w - 16, lot["weird"])
            if self.hand:
                words(d, middle, y + h - 26, "Hold to go back", font(18, "New York"), 0, .5)
            x, y, w, h = NAME
            d.line((x + 2, y + h, x + w, y + h, x + w, y + 2), 0)
            d.rectangle((x, y, x + w - 1, y + h - 1), 1, 0)
            big, rows = self._fitted(lot["name"], w - 20, h - 5)
            for k, r in enumerate(rows):
                words(d, x + w // 2, y + (h - len(rows) * big.line) // 2 + k * big.line, r, big, 0, .5)
        return f

    @staticmethod
    def _fitted(name, wide, tall, sizes=(24, 18)):
        """(a font, the lines) for its name, as large as it all fits."""
        for size in sizes:
            big = font(size, "New York", "bold")
            rows = wrapped(name, big, wide)
            if len(rows) * big.line <= tall:
                break
        most = tall // big.line
        return big, rows if len(rows) <= most else [*rows[:most - 1], rows[most - 1].rstrip(" ,") + "\u2026"]

    def _page(self, what, draw):
        """A page that stays as it is, drawn once."""
        if self.kept[0] != what:
            self.kept = what, draw()
        return self.kept[1].copy()

    def _lot(self, lot, age):
        if lot["gone"]:
            return self._past(lot, age)
        where = "Watching" if lot["id"] in prefs.get(self.name, "watching", []) else f"{self.up[1] + 1} of {len(self.up[0])}" if self.up else "Lot"
        f, (x, y, w, h) = self._page((lot["id"], where, self.hand), lambda: self._facts(lot, where)), SHOT
        inside = f[y + macui.TITLE_H:y + macui.TITLE_H + PICTURE[1], x + 1:x + 1 + PICTURE[0]]
        dots, none = self.own.look(lot["id"]) if lot["picture"] else (None, True)
        if dots is None:
            inside[:] = pattern(.5)[:PICTURE[1], :PICTURE[0]]
            with pen(f) as d:
                says = "No picture" if none else "One moment\u2026"
                long = int(font(24).getlength(says))
                mx, my = x + 1 + PICTURE[0] // 2, y + macui.TITLE_H + PICTURE[1] // 2
                d.rounded_rectangle((mx - long // 2 - 10, my - 20, mx + long // 2 + 10, my + 20), 8, 1, 0)
                words(d, mx, my - font(24).line // 2, says, font(24), 0, .5)
            self.came = lot["id"], None
        else:
            if self.came[0] != lot["id"]:
                self.came = lot["id"], age
            elif self.came[1] is None:                      # it's only here now
                self.came = lot["id"], age
            down = PICTURE[1] if age < self.came[1] else round(PICTURE[1] * min((age - self.came[1]) / DRAW, 1))
            inside[:down] = dots[:down]
            if down < PICTURE[1]:
                inside[down:] = True
                inside[down:down + 2] = False
        return f

    def _past(self, lot, age):
        """One that's over: only words, and a stamp."""
        def draw():
            f, (x, y, w, h) = self.desk.copy(), (24, 25, 464, 286)
            macui.window(f, x, y, w, h, "Past Auctions")
            day = dt.date.fromisoformat(lot["ends"])
            with pen(f) as d:
                big, rows = self._fitted(lot["name"], w - 40, 92, (36, 24))
                for k, r in enumerate(rows):
                    words(d, x + w // 2, y + 28 + (92 - len(rows) * big.line) // 2 + k * big.line, r, big, 0, .5)
                d.line((x + 40, y + 126, x + w - 41, y + 126), 0)
                if lot["bid"]:
                    large(d, x + 24, y + 134, money(lot["bid"]), w // 2, (48, 36, 24), 0, style="bold")
                    words(d, x + 24, y + 184, f"{lot['bidders']} bidder{'s' * (lot['bidders'] != 1)}", font(24, "New York"), 0)
                else:
                    words(d, x + 24, y + 148, "No takers", font(24, "New York", "bold"), 0)
                words(d, x + 24, y + h - 62, place(lot["city"], lot["state"]), font(18, "New York"), 0); words(d, x + 24, y + h - 36, f"{day:%B %Y}", font(18, "New York"), 0)
                if self.hand:
                    d.rounded_rectangle((W // 2 - 86, H - 27, W // 2 + 86, H - 4), 8, 1, 0)
                    words(d, W // 2, H - 27, "Hold to go back", font(18, "New York"), 0, .5)
            return f
        f = self._page((lot["id"], self.hand), draw)
        if age > .9 or self.hand:                           # down it comes
            ink = stamp("GONE") if lot["bid"] else stamp("NO", "BIDS")
            hh, ww = ink.shape
            y, x = 25 + 286 - hh - 8, 24 + 464 - ww - 2
            f[y:y + hh, x:x + ww][ink] = False
        return f

    # -- what they say about it -----------------------------------------------------

    def _story(self, lot):
        """What they say, all of it, as one tall picture."""
        big, wide = font(18, "New York"), MORE[2] - 36
        who = whose(lot["agency"])
        rows = [(r, k == 0) for part in ([f"From {who} in {place(lot['city'], lot['state'])}."] if who else []) + (lot["about"] or ["That\u2019s all they say about it."]) for k, r in enumerate(wrapped(part, big, wide))]
        tall = sum(big.line + 6 * first for _, first in rows)
        im = Image.new("1", (MORE[2] - 2, tall + 4), 1)
        d, y = ImageDraw.Draw(im), 0
        d.fontmode = "1"
        for r, first in rows:
            y += 6 * first
            words(d, 18, y, r, big, 0)
            y += big.line
        return bits(im) if im.mode != "1" else np.asarray(im)

    def _more(self, lot, since):
        """The window with what they say. It moves up by itself, and starts over."""
        x, y, w, h = MORE
        watching = lot["id"] in prefs.get(self.name, "watching", [])
        f = self._page(("more", lot["id"]), lambda: self._under(lot))
        long, room = self.story, h - macui.TITLE_H - 54
        past_it = max(len(long) - room, 0)
        t = since % (2 * READ + past_it / SPEED) if past_it else 0
        up = int(min(max(t - READ, 0) * SPEED, past_it))
        some = long[up:up + room]
        f[y + macui.TITLE_H:y + macui.TITLE_H + len(some), x + 1:x + w - 1] = some
        with pen(f) as d:
            top = y + h - 46
            d.line((x, top - 8, x + w - 1, top - 8), 0)
            for k, says in enumerate(BUTTONS):
                on, bw = k == self.more[0], (w - 40) // 3
                bx = x + 10 + k * (bw + 10)
                d.rounded_rectangle((bx, top, bx + bw, top + 36), 9, int(not on), 0, 2)
                words(d, bx + bw // 2, top + 4, "Let It Go" if k == 1 and watching else says, font(24), int(on), .5)
        return f

    def _under(self, lot):
        f, name = self.desk.copy(), lot["name"]
        while font(12).getlength(name) > MORE[2] - 90:
            name = name.removesuffix("\u2026")[:-1].rstrip() + "\u2026"
        macui.window(f, *MORE, name)
        self.story = self._story(lot)
        return f

    # -- by itself ------------------------------------------------------------------

    def _ahead(self):
        """Get the pictures of the next few."""
        if not self.sample:
            self.own.ask([l["id"] for l in ([self.round[-1]] if self.round else []) + self.deck[:3] if not l["gone"] and l["picture"]])

    def _next(self):
        """The next one to show by itself: the first in the deck whose picture's here, and every so often one that's over."""
        if len(self.round) % PAST == PAST - 1:
            return random.choice([l for l in past() if l not in self.round])
        self.deck = [l for l in self.deck if not self.own.look(l["id"])[1]] or self._dealt()                      # not the ones whose picture won't come
        k = next((k for k, l in enumerate(self.deck[:3]) if self.own.look(l["id"])[0] is not None), 0)
        return self.deck.pop(k)

    def frame(self, i):
        now = time.time()
        if self.hand and now - self.touched > (self.hands if self.used else READY):
            self._drift()
        if self.hand:
            return self._by_hand(now)
        if self.since:
            Surplus.adrift = now
        k, age = divmod((now - self.since) % (EACH * ROUND) if self.since else (i % self.frames) / FPS, EACH)
        if k < self.playing:                                # that's all of them: here are some others
            self.round = []
        while len(self.round) <= k:
            self.round.append(self._next())
        self.playing = int(k)
        self._ahead()
        return self._lot(self.round[int(k)], age)

    # -- by hand --------------------------------------------------------------------

    @property
    def hands(self):
        """Seconds that this stays on after the last touch."""
        return WATCH if self.up else PICK

    def _by_hand(self, now):
        if not self.up:
            rows = self.catalog()
            if not self.sample:                             # and the first ones for when it goes by itself
                self.own.ask([l["id"] for l in self.deck[:0 if self.used else 3] + rows[min(self.at, len(rows) - 1)][1][:AHEAD] if not l["gone"] and l["picture"]])
            return self._catalog()
        some, k = self.up
        if not self.sample:
            turns = sorted(range(len(some)), key=lambda j: min(j, len(some) - j))[:AHEAD]
            self.own.ask([l["id"] for j in turns if not (l := some[(k + j) % len(some)])["gone"] and l["picture"]])
        f = self._more(some[k], now - self.more[1]) if self.more else self._lot(some[k], now - self.moved)
        if self.told and now - self.told[1] < TOLD:
            return macui.notice(f, icons.BINOCULARS, self.told[0])
        return f

    def _take(self):
        """A touch. The first one, while it's going by itself, makes it theirs, at whatever's up."""
        self.touched, self.used = time.time(), True
        if self.hand:
            return
        while len(self.round) <= self.playing:
            self.round.append(self._next())
        self.hand, self.up, self.moved = True, ([*self.round, *self.deck[:MOST]], self.playing), time.time() - EACH

    def _watch(self, lot):
        """Watch it, or stop."""
        kept = list(prefs.get(self.name, "watching", []))
        kept = [n for n in kept if n != lot["id"]] if lot["id"] in kept else [*kept, lot["id"]]
        prefs.put(self.name, "watching", kept[-50:])
        self.fresh, self.told = True, ("Watching" if lot["id"] in kept else "Not watching now", time.time())

    def turned(self, way):
        self._take()
        self.told = None
        if self.more:
            self.more = (self.more[0] + way) % len(BUTTONS), self.more[1]
        elif self.up:
            some, k = self.up
            self.up, self.moved = (some, (k + way) % len(some)), time.time()
        else:
            self.at = (self.at + way) % len(self.catalog())

    def pressed(self):
        self._take()
        self.told = None
        if not self.up:
            self.up, self.moved = (self.catalog()[self.at][1], 0), time.time()
            return
        some, k = self.up
        if some[k]["gone"]:                                 # there's no more to say about those
            self.up = None
        elif not self.more:
            self.more = 0, time.time()
        else:
            which, _ = self.more
            if which == 1:
                return self._watch(some[k])
            self.more, self.moved = None, time.time() - EACH                                   # its picture's already been drawn
            if which == 2:
                self.up = None

    def held(self):
        """Back out, one step at a time."""
        there = self.hand and not self.up
        self._take()
        self.told = None
        if there:
            self._drift()
        elif self.more:
            self.more, self.moved = None, time.time() - EACH
        else:
            self.up = None
