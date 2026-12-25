"""What's playing on the stereo: the album's cover, and a cassette deck with real reels. The tape moves over as the song goes on.

The knob goes through a rack of tapes: the household's playlists. A press puts one on, on the real stereo.
Held down, it pauses the music, or lets it go on."""
import threading
import time

import numpy as np
from PIL import Image, ImageOps

import art
import feeds
import icons
import kanji
from paint import black, large, pen, words
from screen import atkinson, font

FPS, SECONDS = 15, 24
COVER, SIDE = (16, 32), 178                                 # its corner, and how big it is
LEFT, RIGHT, REEL_Y = 284, 416, 148
BAR = 18, 311, 494, 319
ROWS, ROW = 6, 49                                           # tapes on the screen at once, and how far apart


class Stereo:
    name, fps, seconds, frames = "stereo", FPS, SECONDS, FPS * SECONDS
    uses = needs = "sonos",
    nothing = "the stereo is off."
    box, enter, title = None, "barn door", "Stereo"
    loading = "Rewinding\u2026", art.bigger(icons.TAPE)

    by_hand = "sonos_playlists",                            # with the music off, it only comes on when someone asks

    def __init__(self, sample=False, when=None):
        self.sample, self.job, self.on, self.at, self.of = sample, None, 0, 0, 0
        self.tapes = [p for p in (feeds.maybe("sonos_playlists", sample) or {}).get("playlists", ()) if p["kind"] == "playlist"]
        d, at, _ = feeds.facts("sonos", sample)
        if not d["playing"] and not self.tapes:
            raise feeds.Nothing
        self._load(d["playing"], at)

    def _load(self, p, at):
        """Put a tape in the deck. None: it's empty."""
        still = self._deck(p or dict(room="", artist="", title="", album=""))
        self.playing = p
        self.at, self.of = ((p["at_s"] or 0) + min(max(time.time() - at, 0), 60), p["of_s"] or 0) if p else (0, 0)
        self.still = still

    def _deck(self, p):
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
        return f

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
        f = self._run(i / FPS)
        if not self.playing:
            self._sign(f, "Turn to pick a tape,", "or hold to go on")
        return f

    @staticmethod
    def _sign(f, *said):
        """A few large words over the picture."""
        tall = 34 * len(said) + 20
        y = 171 - tall // 2
        with pen(f) as d:
            d.rectangle((56, y, 455, y + tall), 0, 1); d.rectangle((59, y + 3, 452, y + tall - 3), None, 1, 2)
            for k, line in enumerate(said):
                large(d, 256, y + 9 + k * 34, line, 376, (24, 18), 1, .5, style="bold")

    def _run(self, t):
        """The deck, t seconds after we looked."""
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
                turn = -t * 40 / r * 2 if self.playing else 0
                for k in range(6):
                    a = turn + k * np.pi / 3
                    d.line((x + 6 * np.cos(a), REEL_Y + 6 * np.sin(a), x + 10 * np.cos(a), REEL_Y + 10 * np.sin(a)), 0, 3)
                d.ellipse((x - 5, REEL_Y - 5, x + 5, REEL_Y + 5), 0)
            d.rectangle((208, 262, 264, 282), 1); words(d, 236, 265, f"{int(at) // 60:02d}:{int(at) % 60:02d}", font(12, "Monaco", "bold"), 0, .5)
            for side, y in ((0, 264), (1, 279)):             # level meters, dancing
                loud = abs(np.sin(t * 5.3 + side)) * .5 + abs(np.sin(t * 8.1 + side * 2)) * .3 + abs(np.sin(t * 2.2)) * .25
                for k in range(28):
                    x = 300 + k * 7
                    if self.playing and k < loud * 28:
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

    # -- by hand ----------------------------------------------------------------

    careful = story = True                                  # music in the house only starts with a click
    settle, open_for = None, 15
    holds = "music"

    def stops(self):
        return len(self.tapes)

    def first_stop(self, i):
        return self.on % max(len(self.tapes), 1)

    def pick(self, n, opened, t, age):
        if not opened:
            self.job = None
            return self._rack(n)
        if not self.job:
            self.on, self.job = n, dict(room=None, done=None)
            threading.Thread(target=self._play, args=(self.tapes[n], self.job), daemon=True).start()
        if self.job["done"] is None:
            f = self._rack(n)
            self._sign(f, "Putting on", self.tapes[n]["name"] + "." * (int(age * 2) % 4))
        elif self.job["room"]:
            since = time.monotonic() - self.job["done"]
            f = self._run(since)
            if since < 4 or not self.playing:
                self._sign(f, self.tapes[n]["name"], f"in {self.job['room']}")
        else:
            f = self._rack(n)
            self._sign(f, "The stereo", "isn\u2019t answering")
        return f

    def _play(self, tape, job):
        """Ask for a tape, away from the show, which can't wait."""
        try:
            room = "3 rooms" if self.sample else feeds.play(tape["id"])
            if room and not self.sample:
                found = feeds.load("sonos")
                if found and self.job is job:
                    self._load(found["data"]["playing"], found["as_of"])
            job["room"] = room
        finally:
            job["done"] = time.monotonic()

    def _rack(self, n):
        """The tapes, seen from the side, with this one pulled out."""
        f, many = black(), len(self.tapes)
        top = min(max(n - ROWS // 2 + 1, 0), max(many - ROWS, 0))
        with pen(f) as d:
            for k, tape in enumerate(self.tapes[top:top + ROWS]):
                y, mine = 6 + k * ROW, top + k == n
                x = 8 if mine else 40
                d.rounded_rectangle((x, y, x + 440, y + ROW - 5), 5, int(mine), 1)
                d.rectangle((x + 6, y + 5, x + 12, y + ROW - 10), int(not mine))      # the stripe on its label
                large(d, x + 24, y + 7, tape["name"], 406, (24, 18), int(not mine), style="bold")
            d.rectangle((494, 6, 503, 6 + ROWS * ROW - 5), 0, 1)                       # how far along the rack
            if many > 1:
                y = 8 + (ROWS * ROW - 45) * n // (many - 1)
                d.rectangle((496, y, 501, y + 36), 1)
            words(d, 8, 308, "Press to play", font(24, "New York")); words(d, 503, 308, f"{n + 1} of {many}", font(24, "New York"), 1, 1)
        return f
