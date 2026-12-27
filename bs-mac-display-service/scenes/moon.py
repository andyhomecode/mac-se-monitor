"""Tonight's moon. It fills the screen, or it's in a window with its Get Info box: hold the right knob to choose.

A click deals one of the surprises (lunacy.py and menagerie.py), and once in a while one comes by itself.

The moon is from NASA's map of it, in front of the stars that are really there.

The moon is drawn about 40 times too big for the sky behind it. North is up, and
libration (its slight wobble) is ignored."""
import datetime as dt
import os
import random
import numpy as np
from PIL import Image, ImageDraw
from screen import W, H, DATA, font, atkinson
import art
import feeds
import macui
import prefs
import sky
import scenes.apollo, scenes.menagerie                      # more of what can be dealt
from scenes.lunacy import EGGS, Deck, Stage

R, CX, CY = 128, 166, 188          # radius, and centre on the screen, in the window
BIG = 160, W // 2, H // 2     # and full screen
SS = 3                      # supersampling
WAYS = "north", "northeast", "east", "southeast", "south", "southwest", "west", "northwest"


class Moon:
    name, title, fps, enter = "moon", "Moon", 20, "iris"
    too_for = 10
    uses = needs = "moon",
    PLACE = 12, 30, 309, 303            # where its window is
    SECONDS, RARE = 8, 12               # RARE: one visit in so many has a surprise in it
    stirs = 1800                        # seconds from one surprise to the next, while it's locked on the screen
    AFTER = 15                          # seconds it stays after one that somebody asked for
    visit = None                        # the surprise's first frame, if there's one

    def __init__(self, sample=False, when=None):
        now = when or dt.datetime.now().astimezone()
        m = feeds.moon(when, sample)
        ra, dec = sky.moon_place(now)
        self.window = f = macui.desktop(open="moon")
        inside = macui.window(f, *self.PLACE, "Moon")

        f[inside] = self._night(ra, dec, m["elongation"], R, CX, CY)[inside]
        self._info(f, m, *sky.where_is(ra, dec, now))
        self.im = self._night(ra, dec, m["elongation"], *BIG)
        self.sky, self.elongation, self._stage = self._stars(ra, dec, *BIG), m["elongation"], None
        alt, az = sky.where_is(ra, dec, now)
        full = (m["next_full"].astimezone().date() - now.date()).days
        self.facts = [(m["name"].capitalize(), f"{m['lit'] * 100:.0f}% lit"), ("Full", "tonight" if full < 1 else "tomorrow") if full < 2 else ("Full in", f"{full} days"),
                      ("Look", WAYS[round(az / 45) % 8]) if alt > 0 else ("Not up", "right now")]
        self.bare, self.whole, self.side = self.im, self._say(self.im, 0), 1 if m["elongation"] % 360 < 180 else -1       # side: the one that's lit
        self.begin(False)                                   # it may only be new data for a moon that's on already

    def settings(self):
        return [prefs.Check("full", "Full Screen")]

    def begin(self, surprises=True):
        """In the way that somebody wants it. And is anybody coming?"""
        self.full = self.settings()[0].now(self.name)
        self.box = None if self.full else self.PLACE
        self.im = self.whole if self.full else self.window
        self.visit, self.seconds = None, self.SECONDS
        if surprises and self.full and random.randrange(self.RARE) == 0:
            self._deal(2, 1)
        self.frames = round(self.seconds * self.fps)
        self.too = (1, 2) if self.full else ()

    def _deal(self, start, after):
        """The next surprise, that many seconds from now, and how long to stay after it."""
        self.egg = Deck.deal()
        self.visit, self.seconds = round(start * self.fps), start + EGGS[self.egg][0] + after
        self.frames = round(self.seconds * self.fps)

    def clicked(self):
        """Somebody wants another one, now. From the window, it fills the screen as long as that takes."""
        self._deal(0, self.AFTER)

    chosen = begin

    def _say(self, f, n):
        """A fact in the corners, clear of the moon."""
        from paint import pen, words
        f, (left, right), big = f.copy(), self.facts[n], font(24, "New York")
        with pen(f) as d:
            for at, text, align in ((8, left, 0), (W - 8, right, 1)):
                rows = [text] if big.getlength(text) < 108 else text.split(" ", 1)
                for k, row in enumerate(rows):
                    words(d, at, H - 6 - big.line * (len(rows) - k), row, big, 1, align)
        return f

    # -- by hand: more about it ------------------------------------------------------

    paged = flat = True

    def stops(self):
        return len(self.facts) if self.full else 0          # the window says it all

    def pick(self, n, opened, t, age):
        self.visit = None                                   # back to the facts, and it doesn't start over after them
        return self._say(self.bare, n)

    def _night(self, ra, dec, elongation, r, cx, cy):
        """The moon, and the stars around it."""
        disc, gray = self._globe(np.radians(elongation), r, cx, cy)
        night = self._stars(ra, dec, r, cx, cy)
        y, x = np.mgrid[0:H, 0:W]
        night[np.hypot(x + .5 - cx, y + .5 - cy) < r + 4] = False   # a little air round the moon
        return night | atkinson(gray) & disc

    def _stars(self, ra, dec, r, cx, cy):
        night = np.zeros((H, W), bool)
        sky.draw(night, *sky.around(ra, dec, cx, cy, 8, 5.2))
        return night

    def stage(self):
        """The moon for the surprises, made the first time there is one."""
        if not self._stage:
            r, cx, cy = BIG
            now, full = (self._globe(np.radians(e), *BIG)[1][cy - r:cy + r, cx - r:cx + r] for e in (self.elongation, 180))
            self._stage = Stage(self.bare, self.sky, now, full, self.side)
        return self._stage

    def _info(self, f, m, alt, az):
        x, y, w, h = 296, 127, 204, 154
        macui.window(f, x, y, w, h, "Moon Info")
        im = Image.fromarray(f)
        d = ImageDraw.Draw(im)
        d.fontmode = "1"
        d.text((x + 56, y + 30), "Moon", 0, font(24))
        where = f"{alt:.0f}\u00b0 up, {WAYS[round(az / 45) % 8]}" if alt > 0 else "below the horizon"
        for i, (label, value) in enumerate((("Kind:", m["name"].lower()), ("Lit:", f"{m['lit'] * 100:.0f}%"),
                                            ("Where:", where),
                                            ("Full:", m["next_full"].astimezone().strftime("%a, %b %-d")))):
            ty = y + 66 + i * 20
            d.text((x + 54 - int(d.textlength(label, font(12))), ty), label, 0, font(12))
            d.text((x + 60, ty), value, 0, font(12))
        f[:] = np.asarray(im)
        art.stamp(f, self._icon(m["elongation"]), x + 14, y + 27)

    def _icon(self, elongation):
        """The phase as a 32 x 32 icon: white where lit, gray where not."""
        y, x = np.mgrid[0:32, 0:32]
        gx, gy = (x - 15.5) / 14, (15.5 - y) / 14
        r = np.hypot(gx, gy)
        e = np.radians(elongation)
        lit = gx * np.sin(e) - np.sqrt(np.clip(1 - r * r, 0, 1)) * np.cos(e) > 0
        ink = np.where(lit, True, (x + y) % 2 == 0) & (r < 1)
        return ink, r < 1.08

    def _globe(self, e, r, cx, cy):
        n = 2 * r * SS
        y, x = np.mgrid[0:n, 0:n]
        x, y = (x + .5) / (r * SS) - 1, 1 - (y + .5) / (r * SS)
        on = x * x + y * y < 1
        z = np.sqrt(np.clip(1 - x * x - y * y, 0, 1))
        tex = np.asarray(Image.open(os.path.join(DATA, "moon_1k.jpg")), float) / 255
        th, tw = tex.shape
        u = (np.degrees(np.arctan2(x, z)) + 180) / 360 * tw
        v = (90 - np.degrees(np.arcsin(np.clip(y, -1, 1)))) / 180 * th
        a = tex[np.clip(v.astype(int), 0, th - 1), np.clip(u.astype(int), 0, tw - 1)]
        lo, hi = np.percentile(a[on], (2, 97))
        a = np.clip((a - lo) / (hi - lo), 0, 1) * .8 + .2
        light = np.clip((x * np.sin(e) - z * np.cos(e)) * 3, 0, 1) ** .6
        g = np.where(on, a * light + .05 * (1 - light), 0)      # .05: earthshine
        small = lambda q: q.reshape(2 * r, SS, 2 * r, SS).mean((1, 3))
        g, cover = small(g), small(on.astype(float))
        blur = sum(np.roll(g, s, ax) for s, ax in ((1, 0), (-1, 0), (1, 1), (-1, 1))) / 4
        g = np.clip(g + .8 * (g - blur), 0, 1)                  # sharpen: dither eats detail
        gray, disc = np.zeros((H, W)), np.zeros((H, W), bool)
        at = np.s_[cy - r:cy + r, cx - r:cx + r]
        gray[at], disc[at] = g, cover > .5
        return disc, gray

    def frame(self, i):
        if self.visit is None or i < self.visit:
            return self.im
        long, draw = EGGS[self.egg]
        t = (i - self.visit) / self.fps
        if t >= long:
            self.visit = None                               # once is enough, even if we're locked on the moon
            return self.im
        f = self.sky.copy()
        draw(self.stage(), f, t)
        return f
