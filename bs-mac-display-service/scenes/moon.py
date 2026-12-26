"""Tonight's moon in a window, with its Get Info box. Then it fills the screen.

The moon is from NASA's map of it, in front of the stars that are really there.

The moon is drawn about 40 times too big for the sky behind it. North is up, and
libration (its slight wobble) is ignored."""
import datetime as dt
import os
import numpy as np
from PIL import Image, ImageDraw
from screen import W, H, DATA, font, atkinson
import art
import feeds
import macui
import sky

R, CX, CY = 128, 166, 188          # radius, and centre on the screen, in the window
BIG = 160, W // 2, H // 2     # and full screen
SS = 3                      # supersampling
WAYS = "north", "northeast", "east", "southeast", "south", "southwest", "west", "northwest"


class Moon:
    name, fps, frames = "moon", 1, 1
    too, too_for = (1, 2), 10
    uses = needs = "moon",
    box = 12, 30, 309, 303              # where its window is, for zooming

    def __init__(self, sample=False, when=None):
        now = when or dt.datetime.now().astimezone()
        m = feeds.moon(when, sample)
        ra, dec = sky.moon_place(now)
        self.windowed = f = macui.desktop(open="moon")
        inside = macui.window(f, *self.box, "Moon")

        f[inside] = self._night(ra, dec, m["elongation"], R, CX, CY)[inside]
        self._info(f, m, *sky.where_is(ra, dec, now))
        self.im = self._night(ra, dec, m["elongation"], *BIG)
        alt, az = sky.where_is(ra, dec, now)
        full = (m["next_full"].astimezone().date() - now.date()).days
        self.facts = [(m["name"].capitalize(), f"{m['lit'] * 100:.0f}% lit"), ("Full", "tonight" if full < 1 else "tomorrow") if full < 2 else ("Full in", f"{full} days"),
                      ("Look", WAYS[round(az / 45) % 8]) if alt > 0 else ("Not up", "right now")]
        self.bare, self.im = self.im, self._say(self.im, 0)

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
        return len(self.facts)

    def pick(self, n, opened, t, age):
        return self._say(self.bare, n)

    def _night(self, ra, dec, elongation, r, cx, cy):
        """The moon, and the stars around it."""
        disc, gray = self._globe(np.radians(elongation), r, cx, cy)
        night = np.zeros((H, W), bool)
        sky.draw(night, *sky.around(ra, dec, cx, cy, 8, 5.2))
        y, x = np.mgrid[0:H, 0:W]
        night[np.hypot(x + .5 - cx, y + .5 - cy) < r + 4] = False   # a little air round the moon
        return night | atkinson(gray) & disc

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
        return self.im
