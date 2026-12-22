"""Tonight's moon, from NASA's map of it, in front of the stars that are really there.

The moon is drawn about 40 times too big for the sky behind it. North is up, and
libration (its slight wobble) is ignored."""
import datetime as dt
import os
import numpy as np
from PIL import Image
from screen import W, H, DATA, canvas, bits, font, atkinson
import feeds
import sky

R, CX, CY = 132, 172, H / 2
SS = 3                      # supersampling


class Moon:
    name, fps, frames = "moon", 1, 1

    def __init__(self, sample=False, when=None):
        now = when or dt.datetime.now().astimezone()
        m = feeds.moon(now)
        disc, gray = self._globe(np.radians(m["elongation"]))

        self.im = np.zeros((H, W), bool)
        ra, dec = sky.moon_place(now)
        sky.draw(self.im, *sky.around(ra, dec, CX, CY, 8, 5.2))
        y, x = np.mgrid[0:H, 0:W]
        near = np.hypot(x + .5 - CX, y + .5 - CY) < R + 4       # a little air round the moon
        self.im[near] = False

        im, d = canvas()
        for i, word in enumerate(m["name"].split()):
            d.text((330, 112 + i * 30), word, 1, font(24))
        d.text((330, 186), f"{m['lit'] * 100:.0f}% lit", 1, font(12))
        d.text((330, 206), "Full " + m["next_full"].astimezone().strftime("%a %b %-d"), 1, font(12))
        self.im[106:228, 322:500] = False
        self.im |= bits(im) | (atkinson(gray) & disc)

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
        at = np.s_[int(CY) - R:int(CY) + R, CX - R:CX + R]
        gray[at], disc[at] = g, cover > .5
        return disc, gray

    def frame(self, i):
        return self.im
