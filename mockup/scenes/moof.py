"""The LaserWriter Options box, where Clarus the dogcow shows what each check box does.

She's the real one: "z" in Cairo, the picture font Susan Kare drew for the first Mac."""
import numpy as np
from PIL import Image, ImageDraw
from screen import font
import art
import macui

BOXES = ("Flip Horizontal", "Flip Vertical", "Invert Image", "Precision Bitmap Alignment", "Larger Print Area")
# When (seconds) the mouse reaches something and clicks. 0-4 are the check boxes.
CLICKS = ((1.6, 0), (3.6, 1), (5.6, 2), (7.4, 3), (8.8, 2), (10.4, 1), (12.0, 0), (16.6, "OK"))
MOOF = 13.0, 16.0


class Moof:
    name, fps, frames = "moof", 15, 15 * 18
    box = 34, 60, 444, 232

    def __init__(self, sample=False, when=None):
        self.desk = macui.desktop(open="moof")
        self.cow = art.cairo("z", 4)
        x, y, w, h = self.box
        self.page = x + 22, y + 48, 142, 160
        self.spots = {k: (x + 186, y + 50 + k * 24) for k in range(len(BOXES))}
        self.spots["OK"] = x + w - 88, y + h - 38
        self.cache = {}

    def _still(self, on, pressed, moof):
        x, y, w, h = self.box
        im = Image.fromarray(self.desk)
        d = ImageDraw.Draw(im)
        d.fontmode = "1"
        d.rectangle((x, y, x + w - 1, y + h - 1), 1, 0)
        d.rectangle((x + 3, y + 3, x + w - 4, y + h - 4), 1, 0, 2)
        d.text((x + 20, y + 16), "LaserWriter Options", 0, font(12))
        d.text((x + w - 40, y + 18), "v1.1", 0, font(9, "Geneva"))
        d.line((x + 20, y + 35, x + w - 21, y + 35), 0)
        px, py, pw, ph = self.page
        d.rectangle((px + 3, py + 3, px + pw + 2, py + ph + 2), 0)
        d.rectangle((px, py, px + pw - 1, py + ph - 1), 1, 0)
        for k, label in enumerate(BOXES):
            macui.check_box(d, *self.spots[k], label, k in on)
        d.text((self.spots[3][0] + 18, self.spots[4][1] + 16), "Dogcow shown actual size.", 0, font(9, "Geneva"))
        macui.button(d, *self.spots["OK"], 62, "OK", pressed=pressed)
        margin = 3 if 4 in on else 8
        for a in range(0, pw - 2 * margin, 4):                        # dotted print area
            d.point([(px + margin + a, py + margin), (px + margin + a, py + ph - 1 - margin)], 0)
        for a in range(0, ph - 2 * margin, 4):
            d.point([(px + margin, py + margin + a), (px + pw - 1 - margin, py + margin + a)], 0)
        f = np.array(im)

        ink, mask = self.cow
        if 3 in on:                                                   # "4% reduction"; three quarters here
            ink, mask = art.cairo("z", 3)
        if 0 in on:
            ink, mask = ink[:, ::-1], mask[:, ::-1]
        if 1 in on:
            ink, mask = ink[::-1], mask[::-1]
        ch, cw = ink.shape
        cx, cy = px + (pw - cw) // 2, py + (ph - ch) // 2 + (18 if moof else 0)
        art.stamp(f, (ink, mask), cx, cy)
        if 2 in on:
            f[py + 1:py + ph - 1, px + 1:px + pw - 1] ^= True
        if moof:
            im = Image.fromarray(f)
            d = ImageDraw.Draw(im)
            d.fontmode = "1"
            bw = int(d.textlength("Moof!", font(24))) + 20
            bx, by = px + 28, py - 14
            d.rounded_rectangle((bx, by, bx + bw, by + 36), 10, 1, 0, 2)
            d.polygon([(bx + 14, by + 35), (bx + 28, by + 35), (bx + 10, by + 48)], 1)
            d.line((bx + 14, by + 35, bx + 10, by + 48, bx + 28, by + 35), 0, 2)
            d.text((bx + 11, by + 4), "Moof!", 0, font(24))
            f = np.array(im)
        return f

    def frame(self, i):
        t = i / self.fps
        on, at, start = set(), (300, 316), 0
        for when, what in CLICKS:
            sx, sy = self.spots[what]
            to = (sx + 30, sy + 10) if what == "OK" else (sx + 5, sy + 5)
            if t < when:
                k = np.clip((t - (when - .7)) / .6, 0, 1)
                k = k * k * (3 - 2 * k)
                at = tuple(round(a + (b - a) * k) for a, b in zip(at, to))
                break
            at = to
            if what != "OK":
                on ^= {what}
        state = frozenset(on), CLICKS[-1][0] <= t < CLICKS[-1][0] + .4, MOOF[0] <= t < MOOF[1]
        if state not in self.cache:
            self.cache[state] = self._still(*state)
        f = self.cache[state].copy()
        art.stamp(f, art.POINTER, *at)
        return f
