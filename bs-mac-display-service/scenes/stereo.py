"""What's playing on the stereo: the album's cover, and a cassette deck with real reels. The tape moves over as the song goes on."""
import time

import numpy as np
from PIL import Image, ImageOps

import art
import feeds
import icons
import kanji
from paint import black, pen, words
from screen import atkinson, font

FPS, SECONDS = 15, 24
COVER, SIDE = (16, 32), 178                                 # its corner, and how big it is
LEFT, RIGHT, REEL_Y = 284, 416, 148
BAR = 18, 311, 494, 319


class Stereo:
    name, fps, seconds, frames = "stereo", FPS, SECONDS, FPS * SECONDS
    uses = needs = "sonos",
    nothing = "the stereo is off."
    box, enter, title = None, "barn door", "Stereo"
    loading = "Rewinding\u2026", art.bigger(icons.TAPE)

    def __init__(self, sample=False, when=None):
        d, at, _ = feeds.facts("sonos", sample)
        p = self.playing = d["playing"]
        if not p:
            raise feeds.Nothing
        self.at, self.of = (p["at_s"] or 0) + min(max(time.time() - at, 0), 60), p["of_s"] or 0
        small = font(9, "Geneva")
        f = black()
        with pen(f) as d:
            d.rounded_rectangle((4, 4, 507, 337), 8, 0, 1); d.rounded_rectangle((7, 7, 504, 334), 6, None, 1)
            words(d, 18, 14, "STEREO CASSETTE DECK", font(9, "Geneva", "bold")); words(d, 494, 14, "SE-1988", small, 1, 1)
            d.rounded_rectangle((206, 30, 496, 232), 8, None, 1); d.rounded_rectangle((209, 33, 493, 229), 6, None, 1)
            # The cassette
            d.rounded_rectangle((214, 38, 488, 224), 8, 1); d.rectangle((226, 48, 476, 108), 1, 0)
            for x, y in ((220, 44), (482, 44), (220, 218), (482, 218)):
                d.ellipse((x - 3, y - 3, x + 3, y + 3), 0, 0); d.line((x - 2, y - 2, x + 2, y + 2), 1)
            for y in (69, 88, 106):
                d.line((232, y, 470, y), 0)
            d.rectangle((226, 109, 476, 188), 0)             # its dark label, with a window
            d.rounded_rectangle((234, 112, 468, 184), 30, 1); d.rounded_rectangle((237, 115, 465, 181), 27, 0)
            d.polygon([(256, 224), (264, 197), (438, 197), (446, 224)], 1, 0)
            for x in (284, 330, 372, 418):
                d.ellipse((x - 5, 206, x + 5, 216), 0)
            d.rectangle((230, 51, 244, 66), 0); words(d, 238, 53, "A", font(12), 1, .5)
            # Small buttons and names
            for k, name in enumerate(("REC", "PLAY", "REW", "FF", "STOP", "PAUSE")):
                x, down = 18 + k * 30, name == "PLAY"
                d.rectangle((x, 268 + 3 * down, x + 26, 282), 1, 0)
                x, y = x + 13, 275 + down
                if name == "REC": d.ellipse((x - 3, y - 3, x + 3, y + 3), 0)
                if name == "PLAY": d.polygon([(x - 3, y - 4), (x + 4, y), (x - 3, y + 4)], 0)
                if name in ("REW", "FF"):
                    s = 1 if name == "FF" else -1
                    for a in (-3, 3):
                        d.polygon([(x + s * (a - 2), y - 3), (x + s * (a + 3), y), (x + s * (a - 2), y + 3)], 0)
                if name == "STOP": d.rectangle((x - 3, y - 3, x + 3, y + 3), 0)
                if name == "PAUSE": d.rectangle((x - 4, y - 3, x - 2, y + 3), 0); d.rectangle((x + 2, y - 3, x + 4, y + 3), 0)
                words(d, x, 285, name, small, 1, .5)
            words(d, 16, 222, p["room"], font(18, "New York"))
            d.ellipse((18, 251, 24, 257), 1); words(d, 30, 249, "POWER", small)
            words(d, 236, 249, "COUNTER", small, 1, .5)
            for side, y in ((0, 262), (1, 278)):
                words(d, 288, y, "LR"[side], small)
            for x, db in ((300, "-20"), (366, "-10"), (414, "-3"), (446, "0"), (486, "+3")):
                words(d, x, 249, db, small)
            x, y = COVER
            d.rectangle((x - 1, y - 1, x + SIDE, y + SIDE), 0, 1)
        kanji.write(f, 252, 52, p["title"] or p["room"], font(12), 216, False)
        kanji.write(f, 234, 71, p["artist"] or "", font(12, "Geneva"), 234, False); kanji.write(f, 234, 90, p["album"] or "", font(12, "Geneva"), 234, False)
        f[y:y + SIDE, x:x + SIDE] = self._cover(p.get("cover"))
        self.still = f

    @staticmethod
    def _cover(name):
        try:
            im = name and feeds.picture(name).convert("L")
        except OSError as e:
            print("stereo:", e, flush=True)
            im = None
        if im:
            im = ImageOps.autocontrast(ImageOps.fit(im, (SIDE, SIDE), Image.LANCZOS), 1)
            return atkinson((np.asarray(im, float) / 255) ** .85)
        out = np.indices((SIDE, SIDE)).sum(0) % 2 == 0       # no cover: a plain sleeve with a record in it
        with pen(out) as d:
            mid = SIDE // 2
            d.ellipse((8, 8, SIDE - 9, SIDE - 9), 0)
            for r in range(36, 78, 5):
                d.ellipse((mid - r, mid - r, mid + r, mid + r), None, 1)
            d.ellipse((mid - 28, mid - 28, mid + 28, mid + 28), 1)
        art.stamp(out, art.cairo("A", 2), mid - 18, mid - 18)
        return out

    def frame(self, i):
        t = i / FPS
        at = min(self.at + t, self.of or 1e9)
        done = at / self.of if self.of else .3
        f = self.still.copy()
        with pen(f) as d:
            for x, much in ((LEFT, 1 - done), (RIGHT, done)):       # full on the left, moving to the right
                r = (15 ** 2 + much * (31 ** 2 - 15 ** 2)) ** .5
                d.ellipse((x - r, REEL_Y - r, x + r, REEL_Y + r), 0, 1)
                for q in np.arange(16, r, 3):
                    d.ellipse((x - q, REEL_Y - q, x + q, REEL_Y + q), None, 1)
                d.ellipse((x - 13, REEL_Y - 13, x + 13, REEL_Y + 13), 1)
                turn = -t * 40 / r * 2
                for k in range(6):
                    a = turn + k * np.pi / 3
                    d.line((x + 6 * np.cos(a), REEL_Y + 6 * np.sin(a), x + 10 * np.cos(a), REEL_Y + 10 * np.sin(a)), 0, 3)
                d.ellipse((x - 5, REEL_Y - 5, x + 5, REEL_Y + 5), 0)
            d.rectangle((208, 262, 264, 282), 1); words(d, 236, 265, f"{int(at) // 60:02d}:{int(at) % 60:02d}", font(12, "Monaco", "bold"), 0, .5)
            for side, y in ((0, 264), (1, 279)):             # level meters, dancing
                loud = abs(np.sin(t * 5.3 + side)) * .5 + abs(np.sin(t * 8.1 + side * 2)) * .3 + abs(np.sin(t * 2.2)) * .25
                for k in range(28):
                    x = 300 + k * 7
                    if k < loud * 28:
                        d.rectangle((x, y, x + 4, y + 9), 1)
                    else:
                        d.point((x + 2, y + 5), 1)
            x0, y0, x1, y1 = BAR                             # how far into the song
            d.rectangle((x0, y0, x1, y1), 0, 1)
            if self.of:
                x = x0 + (x1 - x0) * done
                d.rectangle((x0, y0, x, y1), 1); d.rectangle((x - 3, y0 - 3, x + 3, y1 + 3), 1, 0)
                words(d, 494, 298, f"-{int(self.of - at) // 60}:{int(self.of - at) % 60:02d}", font(9, "Geneva"), 1, 1)
        return f
