"""Tonight's moon in a window, with its Get Info box.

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

R, CX, CY = 128, 166, 188          # radius, and centre on the screen
SS = 3                      # supersampling


class Moon:
    name, fps, frames = "moon", 1, 1
    box = 12, 30, 309, 303              # where its window is, for zooming

    def __init__(self, sample=False, when=None):
        now = when or dt.datetime.now().astimezone()
        m = feeds.moon(now)
        disc, gray = self._globe(np.radians(m["elongation"]))
        self.im = f = macui.desktop(open="moon")
        inside = macui.window(f, *self.box, "Moon")

        night = np.zeros((H, W), bool)
        ra, dec = sky.moon_place(now)
        sky.draw(night, *sky.around(ra, dec, CX, CY, 8, 5.2))
        y, x = np.mgrid[0:H, 0:W]
        night[np.hypot(x + .5 - CX, y + .5 - CY) < R + 4] = False   # a little air round the moon
        night |= atkinson(gray) & disc
        f[inside] = night[inside]
        self._info(f, m, *sky.where_is(ra, dec, now))

    def _info(self, f, m, alt, az):
        x, y, w, h = 296, 127, 204, 154
        macui.window(f, x, y, w, h, "Moon Info")
        im = Image.fromarray(f)
        d = ImageDraw.Draw(im)
        d.fontmode = "1"
        d.text((x + 56, y + 30), "Moon", 0, font(24))
        points = ("north", "northeast", "east", "southeast", "south", "southwest", "west", "northwest")
        where = f"{alt:.0f}\u00b0 up, {points[round(az / 45) % 8]}" if alt > 0 else "below the horizon"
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

    def _globe(self, e):
        n = 2 * R * SS
        y, x = np.mgrid[0:n, 0:n]
        x, y = (x + .5) / (R * SS) - 1, 1 - (y + .5) / (R * SS)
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
        small = lambda q: q.reshape(2 * R, SS, 2 * R, SS).mean((1, 3))
        g, cover = small(g), small(on.astype(float))
        blur = sum(np.roll(g, s, ax) for s, ax in ((1, 0), (-1, 0), (1, 1), (-1, 1))) / 4
        g = np.clip(g + .8 * (g - blur), 0, 1)                  # sharpen: dither eats detail
        gray, disc = np.zeros((H, W)), np.zeros((H, W), bool)
        at = np.s_[CY - R:CY + R, CX - R:CX + R]
        gray[at], disc[at] = g, cover > .5
        return disc, gray

    def frame(self, i):
        return self.im
