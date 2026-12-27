"""Pictures from space. The last day of the Earth, from the satellites that are watching it now: night goes round, and the lights come on. Then the best of
everything else out there, which come in a line at a time, as they did at the Jet Propulsion Laboratory when the Voyagers got somewhere.

A click says more about the one that's up. Holding the inside knob picks one kind or both."""
import datetime as dt
import functools
import random
import threading
from zoneinfo import ZoneInfo

import numpy as np
from PIL import Image, ImageOps

import feeds
import logos
import prefs
from paint import black, halo, large, paragraph, pen, words
from scenes.slides import Slides
from screen import H, W, atkinson, bayer, font

FPS, EACH = 15, 12
FILMS, STILLS = 2, 3                                        # how many of each kind come by themselves in one visit
DARK = .07                                                  # how bright a picture has to be, on the whole
RATE, IN = 4, 2.4                                           # pictures a second in a film, and seconds for a still to come in
TOKYO, ZONE = ZoneInfo("Asia/Tokyo"), ZoneInfo("America/New_York")
HOME, TOP = (293, 249), 75                                   # New York in the picture of the Northeast, and how much of that is above the screen
ABOUT = {
    "americas": "It goes around exactly as fast as we do, so it\u2019s always over the same spot. The last 24 hours, an hour at a time. At night, those are city lights.",
    "pacific": "The one that sees the weather before California does. It hangs over the equator, south of Alaska, and never moves.",
    "asia": "Japan\u2019s. Its name means Sunflower, because it\u2019s always turned the same way. The nights are left out: it can\u2019t see in the dark.",
    "home": "The Northeast, for the last 24 hours. New York is in the ring.",
    "epic": "NASA\u2019s camera, four times as far away as the moon, where the sun and the Earth pull equally. It sees only the sunny side, and a few days late."}


def _load(name):
    im = feeds.picture(name).convert("L")
    im.load()
    return im


@functools.lru_cache(8)
def _still(name, x, y, zoom, mark):
    """One of NASA's, a little larger than the screen, in dots: (dots, where the mark goes)"""
    im = _load(name)
    k = max((W + 40) / im.width, (H + 26) / im.height) / zoom
    w, h = round(im.width * k), round(im.height * k)
    left, top = (min(max(round(q * full - half), 0), full - 2 * half) for q, full, half in ((x, w, (W + 40) // 2), (y, h, (H + 26) // 2)))
    im = ImageOps.autocontrast(im.resize((w, h), Image.LANCZOS).crop((left, top, left + W + 40, top + H + 26)), .3)
    a = np.asarray(im, float) / 255
    return atkinson(np.clip((a - .5) * 1.12 + .52, 0, 1) ** .92), mark and (mark[0] * w - left, mark[1] * h - top)


@functools.lru_cache(4)
def _film(names):
    """A day of the Earth, in dots that hold still: ([picture], and the last one done properly; which of the names those are). Not the ones that are nearly all dark."""
    grays = [np.asarray(_load(n), float) / 255 for n in names]
    light = [k for k, g in enumerate(grays) if g.mean() > DARK] or [len(grays) - 1]
    grays = [grays[k] for k in light]
    top = max(np.percentile(grays[-1], 99.5), .3)
    grays = [np.clip((g / top - .07) * 1.2, 0, 1) ** .9 for g in grays]
    if grays[0].shape[1] == H:                              # around the Earth there's only space, and the satellite's own label
        y, x = np.mgrid[:H, :H]
        space = np.hypot(x - H / 2, y - 167.5) > 168
        grays = [np.where(space, 0, g) for g in grays]
    return [bayer(g, 8) for g in grays] + [atkinson(grays[-1])], light


def clock(t, zone):
    at = dt.datetime.fromtimestamp(t, zone)
    return f"{at:%-I %p}", f"{at:%A}"


class SpaceView(Slides):
    name, fps, title = "spaceview", FPS, "Space View"
    uses, needs = ("earthview", "deepspace"), ()
    nothing = "the satellites aren\u2019t answering."
    box, enter, splash = None, "barn door", staticmethod(logos.nasa)
    extra_for, too_for = 8, EACH
    deck, films = [], []                                    # what hasn't had a turn yet, shuffled

    def __init__(self, sample=False, when=None):
        earth, deep = feeds.maybe("earthview", sample), feeds.maybe("deepspace", sample)
        self.earth, self.deep = (earth or {}).get("views", []), (deep or {}).get("pictures", [])
        if not self.earth and not self.deep:
            raise feeds.Nothing
        self.lock, self.begun = threading.Lock(), False
        self._choose()

    def settings(self):
        return [prefs.Check("earth", "The Earth, right now", group="what"), prefs.Check("deep", "Planets and stars", group="what")]

    @staticmethod
    def _deal(deck, some, key, many):
        """The next few from a shuffled deck: everything has its turn before anything comes again."""
        left, out = {s[key]: s for s in some}, []
        while len(out) < min(many, len(some)):
            deck[:] = [k for k in deck if k in left] or random.sample(sorted(left), len(left))
            out.append(left.pop(deck.pop()))
        return out

    def _choose(self):
        kinds = {s.key: s.now(self.name) for s in self.settings()}
        earth, deep = self.earth if kinds["earth"] else [], self.deep if kinds["deep"] else []
        if not earth and not deep:
            earth, deep = self.earth, self.deep             # better the other kind than nothing
        both = earth and deep
        a = self._deal(SpaceView.films, earth, "key", FILMS if both else FILMS + STILLS)
        b = self._deal(SpaceView.deck, deep, "id", STILLS if both else FILMS + STILLS)
        first = [x for pair in zip(b, a) for x in pair] + b[len(a):] + a[len(b):] if both else a or b
        rest = [x for x in (*earth, *deep) if x not in first]
        self.every = first + rest
        self.lay_out([functools.partial(self._earth if "frames" in x else self._deep, x) for x in self.every], EACH)
        self.lasts = self.lasts[:len(first)]                # the others are for whoever turns the knob
        self.frames = sum(self.lasts)
        self.seconds = self.frames / FPS
        self.too = range(len(first), min(len(first) + 6, len(self.every)))
        self.extras = tuple(range(len(first)))
        for x in first:                                     # the dots take a moment, and this isn't the show's own thread
            self._ready(x)

    chosen = _choose

    def begin(self):
        """It's about to be shown. The first time it's all been dealt already; after that, others have their turn."""
        if self.begun:
            self._choose()
        self.begun = True

    def _ready(self, x):
        with self.lock:
            if "frames" in x:
                return _film(tuple(f["picture"] for f in x["frames"]))
            return _still(x["picture"], x["x"], x["y"], x["zoom"], tuple(x["mark"]) if x.get("mark") else None)

    def _dots(self, x):
        try:
            return self._ready(x)
        except (OSError, ValueError) as e:
            print("spaceview:", e, flush=True)

    @staticmethod
    def _lost():
        f = black()
        with pen(f) as d:
            words(d, W // 2, 150, "No signal.", font(36, "New York"), 1, .5)
        return f

    def _earth(self, v, t):
        got = self._dots(v)
        if not got:
            return self._lost()
        film, which = got
        many = len(which)
        n = int(t * RATE)
        n = n if n < many else many - 1 if n < many * 2 or t < EACH else n % many               # around once, and then it's now
        pic = film[-1] if n == many - 1 else film[n]
        f, at = black(), v["frames"][which[n]]["time"]
        zone = TOKYO if v["key"] == "asia" else ZONE
        hour, day = clock(at, zone)
        if pic.shape[1] == W:                               # home fills the screen
            top = TOP
            f[:] = pic[top:top + H]
            g = black()
            with pen(g) as d:
                words(d, 14, 288, f"{day}, {hour}", font(36, "New York", "bold"))
            halo(f, g, 4)
            ring = black()
            with pen(ring) as d:
                x, y = HOME
                d.ellipse((x - 13, y - top - 13, x + 13, y - top + 13), None, 1, 2)
            if int(t * 2) % 4:
                halo(f, ring, 2)
            return f
        f[:, :H] = pic
        with pen(f) as d:
            y = paragraph(d, 352, 20, v["what"], 158, 130, (36, 24))
            y = 12 + y + large(d, 352, y + 8, v["craft"], 158, (24, 18))
            large(d, 352, y, f"{v['miles_up']:,}", 158, (36, 24)); words(d, 352, y + 38, "miles up", font(24, "New York"))
            large(d, 352, 256, hour, 158, (48, 36), style="bold")
            large(d, 352, 304, "in Tokyo" if zone is TOKYO else day, 158, (24, 18))
        return f

    def _deep(self, p, t):
        got = self._dots(p)
        if not got:
            return self._lost()
        dots, mark = got
        k = min(max((t - IN) / (EACH - IN), 0), 1)
        k = k * k * (3 - 2 * k)
        x, y = round(40 * k), round(26 * (1 - k))
        f = dots[y:y + H, x:x + W].copy()
        if t < IN:                                          # a line at a time, and whoever's waiting for it leans closer
            row = int(H * t / IN)
            f[row:] = False
            f[row:row + 2] = True
            with pen(f) as d:
                if row < H - 40:
                    words(d, 14, H - 34, f"{p['craft']}   line {row * 800 // H}", font(24, "Monaco"))
            return f
        if mark and int(t * 2) % 4:
            mx, my = mark[0] - x, mark[1] - y
            with pen(f) as d:
                d.ellipse((mx - 17, my - 17, mx + 17, my + 17), 0); d.ellipse((mx - 14, my - 14, mx + 14, my + 14), 0, 1, 2); d.rectangle((mx - 1, my - 1, mx + 1, my + 1), 1)
        if t > IN + .5:
            g = black()
            with pen(g) as d:
                line = large(d, 14, 262, p["what"], W - 28, (36, 24), style="bold")
                words(d, 14, 262 + line, f"{p['craft']}, {p['year']}", font(24, "New York"))
            halo(f, g, 4)
        return f

    def more(self, n, age):
        x = self.every[n]
        f = black()
        with pen(f) as d:
            earth = "frames" in x
            y = 14 + large(d, 24, 14, x["what"], W - 48, (48, 36, 24), style="bold")
            words(d, 24, y, f"{x['craft']}, {x['miles_up']:,} miles up" if earth else f"{x['craft']}, {x['year']}", font(24, "New York"))
            d.line((24, y + 36, W - 24, y + 36), 1, 2)
            paragraph(d, 24, y + 46, ABOUT[x["key"]] if earth else x["about"], W - 44, H - y - 52, (36, 24))
        return f


