"""What's playing on the stereo, on a cassette deck with real reels: the tape moves over as the song goes on."""
import time

import numpy as np

import art
import feeds
import icons
from paint import black, pen, words
from screen import font

FPS, SECONDS = 15, 24
LEFT, RIGHT, REEL_Y = 186, 326, 152


def shorten(text, f, width):
    while text and f.getlength(text) > width:
        text = text[:-2].rstrip() + "\u2026"
    return text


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
        f = black()
        with pen(f) as d:
            d.rounded_rectangle((4, 4, 507, 337), 8, 0, 1); d.rounded_rectangle((7, 7, 504, 334), 6, None, 1)
            words(d, 20, 14, "STEREO CASSETTE DECK", font(9, "Geneva", "bold")); words(d, 492, 14, "SE-1988", font(9, "Geneva"), 1, 1)
            d.rounded_rectangle((90, 30, 422, 240), 8, None, 1); d.rounded_rectangle((94, 34, 418, 236), 6, None, 1)
            # The cassette
            d.rounded_rectangle((104, 44, 408, 228), 8, 1); d.rectangle((118, 54, 394, 112), 1, 0)
            for x, y in ((112, 52), (400, 52), (112, 220), (400, 220)):
                d.ellipse((x - 3, y - 3, x + 3, y + 3), 0, 0); d.line((x - 2, y - 2, x + 2, y + 2), 1)
            for y in (76, 94, 110):
                d.line((124, y, 388, y), 0)
            d.rectangle((118, 113, 394, 192), 0)             # its dark label, with a window
            d.rounded_rectangle((132, 116, 380, 188), 30, 1); d.rounded_rectangle((135, 119, 377, 185), 27, 0)
            d.polygon([(146, 228), (156, 200), (356, 200), (366, 228)], 1, 0)
            for x in (180, 232, 280, 332):
                d.ellipse((x - 5, 210, x + 5, 220), 0)
            title, small = font(12), font(12, "Geneva")
            d.rectangle((122, 57, 138, 73), 0); words(d, 131, 59, "A", font(12), 1, .5)
            words(d, 146, 61, shorten(p["title"] or p["room"], title, 240), title, 0)
            words(d, 146, 79, shorten(p["artist"] or "", small, 240), small, 0); words(d, 146, 96, shorten(p["album"] or "", small, 240), small, 0)
            # Knobs, buttons and the counter
            for k, name in enumerate(("REC", "PLAY", "REW", "FF", "STOP", "PAUSE")):
                x, down = 96 + k * 54, name == "PLAY"
                d.rectangle((x, 252 + 5 * down, x + 48, 276), 1, 0)
                y = 264 + 2 * down
                if name == "REC": d.ellipse((x + 19, y - 5, x + 29, y + 5), 0)
                if name == "PLAY": d.polygon([(x + 19, y - 6), (x + 31, y), (x + 19, y + 6)], 0)
                if name in ("REW", "FF"):
                    s = 1 if name == "FF" else -1
                    for a in (-5, 4):
                        d.polygon([(x + 24 + s * (a - 4), y - 5), (x + 24 + s * (a + 5), y), (x + 24 + s * (a - 4), y + 5)], 0)
                if name == "STOP": d.rectangle((x + 19, y - 5, x + 29, y + 5), 0)
                if name == "PAUSE": d.rectangle((x + 18, y - 5, x + 21, y + 5), 0); d.rectangle((x + 27, y - 5, x + 30, y + 5), 0)
                words(d, x + 24, 279, name, font(9, "Geneva"), 1, .5)
            for y, name in ((60, "BASS"), (124, "TREBLE")):
                d.ellipse((24, y, 68, y + 44), 1); d.line((46, y + 22, 58, y + 6), 0, 3); words(d, 46, y + 46, name, font(9, "Geneva"), 1, .5)
            words(d, 466, 62, "COUNTER", font(9, "Geneva"), 1, .5)
            words(d, 256, 300, shorten(p["room"], font(18, "New York"), 300), font(18, "New York"), 1, .5)
            d.ellipse((24, 252, 34, 262), 1); words(d, 40, 250, "POWER", font(9, "Geneva"))
        self.still = f

    def frame(self, i):
        t = i / FPS
        at = min(self.at + t, self.of or 1e9)
        done = at / self.of if self.of else .3
        f = self.still.copy()
        with pen(f) as d:
            for x, much in ((LEFT, 1 - done), (RIGHT, done)):       # full on the left, moving to the right
                r = (15 ** 2 + much * (32 ** 2 - 15 ** 2)) ** .5
                d.ellipse((x - r, REEL_Y - r, x + r, REEL_Y + r), 0, 1)
                for q in np.arange(16, r, 3):
                    d.ellipse((x - q, REEL_Y - q, x + q, REEL_Y + q), None, 1)
                d.ellipse((x - 13, REEL_Y - 13, x + 13, REEL_Y + 13), 1)
                turn = -t * 40 / r * 2
                for k in range(6):
                    a = turn + k * np.pi / 3
                    d.line((x + 6 * np.cos(a), REEL_Y + 6 * np.sin(a), x + 10 * np.cos(a), REEL_Y + 10 * np.sin(a)), 0, 3)
                d.ellipse((x - 5, REEL_Y - 5, x + 5, REEL_Y + 5), 0)
            count = f"{int(at) // 60:02d}:{int(at) % 60:02d}"
            d.rectangle((438, 76, 494, 96), 1); words(d, 466, 78, count, font(12, "Monaco", "bold"), 0, .5)
            if self.of:
                words(d, 466, 100, f"of {self.of // 60}:{self.of % 60:02d}", font(9, "Geneva"), 1, .5)
            for side, x in enumerate((438, 468)):            # level meters, dancing
                loud = abs(np.sin(t * 5.3 + side)) * .5 + abs(np.sin(t * 8.1 + side * 2)) * .3 + abs(np.sin(t * 2.2)) * .25
                for k in range(16):
                    y = 226 - k * 6
                    d.rectangle((x, y, x + 22, y + 3), 1 if k < loud * 16 else 0, 1 if k < loud * 16 or k in (0, 15) else 0)
                words(d, x + 11, 232, "LR"[side], font(9, "Geneva"), 1, .5)
        return f
