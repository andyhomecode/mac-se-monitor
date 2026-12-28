"""What's playing on the stereo: the album's cover, and a cassette deck with real reels. The tape moves over as the song goes on, and stops when it does.

Everything here is real. The knob skips songs, a press pauses the music or lets it go on, and holding it opens the catalog:
the household's playlists, as tapes, and its favorite albums, with a record on them. It looks for new ones each time. There the knob goes through them, a press puts one on, and holding it goes back to the deck.
The other knob, which goes through the apps everywhere else, is the volume here. Pressed or held, it's the same as ever."""
import functools
import threading
import time

import numpy as np
from PIL import Image, ImageDraw, ImageOps

import art
import dymo
import feeds
import kanji
import osd
from paint import black, large, pen, plain, words
from screen import atkinson, bayer, font

FPS, SECONDS = 15, 24
COVER, SIDE = (16, 32), 178                                 # its corner, and how big it is
LEFT, RIGHT, REEL_Y = 284, 416, 148
LOOK, REST, IDLE = 3, .45, 30                              # seconds between looks at the feed; until a skip is sent, for more clicks; and until the catalog closes
DIALED, LOUDEST = 2.5, 60                                  # seconds the volume stays up, and how far it goes
ROWS, ROW = 6, 49                                           # tapes on the screen at once, and how far apart
LABELS = ("VOLUME", 86, 288, 20, 2.2), ("PRESS: PLAY/PAUSE", 396, 268, 15, -1.2), ("HOLD: CATALOG", 402, 307, 15, 1.4)               # what they say, where, how tall and how crooked
COUNTER, WHEEL, TALL = (238, 288), 9, 20                    # the middle of the tape counter, and how wide and tall each of its wheels is
STEP = 15                                                   # dots from one number to the next, so at 15 pictures a second the last wheel turns by one dot each time
NEAR = 1.25                                                 # Sonos counts in whole seconds. If it's no further off than this, our own clock is right


@functools.lru_cache(None)
def _wheel():
    """What's painted on a wheel, unrolled: black on white, from 0 at the top to 9. And for each row of the window, how far round the wheel it is, and how bright."""
    big = 12
    im = Image.new("L", (WHEEL * big, STEP * 10 * big), 255)
    d = ImageDraw.Draw(im)
    for n in range(10):
        for run in dymo.DIGITS[str(n)]:
            pts = [((1.5 + x * 1.25) * big, (n * STEP + 1.75 + y * 1.75) * big) for x, y in dymo.rounded(run)]
            d.line(pts, 0, round(1.5 * big))
            for x, y in pts:
                d.ellipse((x - .75 * big, y - .75 * big, x + .75 * big, y + .75 * big), 0)
    at = np.arange(TALL) - TALL / 2 + .5
    round_ = TALL * .8
    return np.asarray(im.resize((WHEEL, STEP * 10), Image.BOX), float) / 255, np.round(np.arcsin(at / round_) * round_ - .5).astype(int) + STEP // 2, np.clip(np.cos(np.arcsin(at / (TALL * .55))) / .75, 0, 1) ** 1.8


def odometer(f, seconds, many):
    """A tape counter's wheels. It counts seconds, not minutes: 059 and then 060. The last one never stops turning, and when it goes from 9 to 0 it takes the next one along with it, and so on."""
    x0, y0 = COUNTER[0] - many * WHEEL // 2, COUNTER[1] - TALL // 2
    whole = int(seconds)
    with pen(f) as d:
        d.rounded_rectangle((x0 - 4, y0 - 4, x0 + many * WHEEL + 2, y0 + TALL + 3), 4, 0, 1, 2)
    paint, arc, light = _wheel()
    for k in range(many):
        each = 10 ** k
        at = whole // each % 10 + (seconds - whole if (whole + 1) % each == 0 else 0)
        rows = (round(at * STEP) + arc) % (10 * STEP)
        x = x0 + (many - 1 - k) * WHEEL
        f[y0:y0 + TALL, x:x + WHEEL - 1] = (bayer(np.repeat(light[:, None], WHEEL, 1)) & (paint[rows] > .5))[:, :WHEEL - 1]


class Stereo:
    name, fps, seconds, frames = "stereo", FPS, SECONDS, FPS * SECONDS
    short_for, long_for = 15, 60
    uses = needs = "sonos",
    nothing = "the stereo is off."
    box, enter, title = None, "barn door", "Stereo"
    straight = True                                         # someone wants music: no desktop, no loading box

    both = True                                             # both knobs are ours, but for the left one's button (show.py)
    level = usual = None                                    # how loud it is, as far as we know, and how loud it is when we put something on

    by_hand = "sonos_playlists",                            # with the music off, it only comes on when someone asks

    def __init__(self, sample=False, when=None):
        self.sample = sample
        self.tapes = self._shelf()
        self.fresh = self.looking = None                    # what's on the shelf now, if somebody's just looked, and the thread that does
        d, at, _ = feeds.facts("sonos", sample)
        if not d["playing"] and not d.get("paused") and not self.tapes:
            raise feeds.Nothing
        self.rack, self.touched, self.sign = None, 0, None  # rack: which tape is pulled out, in the catalog. sign: (lines, until when)
        self.job, self.skips, self.clicked = None, 0, 0     # the thread that's talking to the stereo; clicks of the knob it hasn't heard about, and the last one
        self.looked = time.time()
        self.dialed = self.clicks = self.sent = 0           # when the volume was last touched, clicks of it that aren't sent yet, and those that are on their way
        self.dial = None                                    # the thread that sends them
        self.count, self.last, self.behind = None, None, 0  # what the tape counter says; where the tape was in the last picture, and when; and how far the wheels still have to spin
        self.tape = self._read(d, at)

    def _shelf(self):
        return [p for p in (feeds.maybe("sonos_playlists", self.sample) or {}).get("playlists", ()) if p["kind"] in ("playlist", "album")]

    def _restock(self):
        """Look for new ones, away from the show. frame() puts them on the shelf."""
        def look():
            if feeds.again("sonos_playlists"):
                self.fresh = self._shelf()
        if not self.sample and not (self.looking and self.looking.is_alive()):
            self.looking = threading.Thread(target=look, daemon=True)
            self.looking.start()

    def _read(self, d, at, old=None):
        """What's in the deck: dict(still, on, at, since, of, song). at: how far into the song, at the time since."""
        p = d["playing"] or d.get("paused")
        song = p and (p["room"], p["artist"], p["title"], p["album"], p.get("cover"))
        same = old and old["song"] == song
        still = old["still"] if same else self._deck(p or dict(room="", artist="", title="No tape", album=""))
        tape = dict(still=still, on=bool(d["playing"]), at=(p["at_s"] or 0) if p else 0, since=at, of=(p["of_s"] or 0) if p else 0, song=song)
        if same and abs(self._at(old) - self._at(tape)) <= NEAR:                # so the wheels turn evenly
            tape.update(at=self._at(old), since=time.time())
        return tape

    @staticmethod
    def _at(tape):
        """How many seconds into the song we are."""
        return min(tape["at"] + (max(time.time() - tape["since"], 0) if tape["on"] else 0), tape["of"] or 1e9)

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
            for y in (77, 106):
                d.line((232, y, 470, y), 0)
            d.rectangle((226, 109, 476, 188), 0)             # its dark label, with a window
            d.rounded_rectangle((234, 112, 468, 184), 30, 1); d.rounded_rectangle((237, 115, 465, 181), 27, 0)
            d.polygon([(256, 224), (264, 197), (438, 197), (446, 224)], 1, 0)
            for x in (284, 330, 372, 418):
                d.ellipse((x - 5, 206, x + 5, 216), 0)
            d.rectangle((232, 54, 248, 71), 0); words(d, 241, 57, "A", font(12), 1, .5)
            large(d, 16, 220, p["room"], 184, (24, 18))
            x, y = COVER
            d.rectangle((x - 1, y - 1, x + SIDE, y + SIDE), 0, 1)
        self._label(f, 256, 48, p["title"] or p["room"], 214)
        self._label(f, 234, 77, p["artist"] or p["album"] or "", 236)
        f[y:y + SIDE, x:x + SIDE] = self._cover(p.get("cover"))
        for text, x, y, tall, tilt in LABELS:
            dymo.stick(f, x, y, text, tall, tilt)
        return f

    @staticmethod
    def _label(f, x, y, text, width):
        """A line on the cassette's label, as large as it goes."""
        if kanji.needed(text):
            lit = kanji.picture(text, times=2)
            lit = lit if lit.shape[1] <= width else kanji.picture(text, width=width)
        else:
            type = next((t for t in (font(24, "New York"), font(18, "New York")) if t.getlength(plain(text)) <= width), font(24, "New York"))
            lit = kanji.picture(text, type, width)
        top = y + (29 - len(lit)) // 2
        f[top:top + len(lit), x:x + lit.shape[1]][lit] = False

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
        now = time.time()
        if self.fresh:                                      # the one that's pulled out stays out, if it's still there
            mine = self.tapes[self.rack]["id"] if self.rack is not None else None
            self.tapes, self.fresh = self.fresh, None
            if mine:
                self.rack = next((k for k, t in enumerate(self.tapes) if t["id"] == mine), min(self.rack, len(self.tapes) - 1))
        busy = self.job and self.job.is_alive()
        if self.skips and not busy and now - self.clicked > REST:
            songs, self.skips = self.skips, 0
            self._send(self._skip, songs)
        elif not self.sample and not busy and not self.skips and now - self.looked > LOOK:
            self.looked = now                               # someone may have used a phone, or the song's over
            self._send(self._look)
        if self.rack is not None and now - self.touched > IDLE:
            self.rack = None
        f = self._rack(self.rack) if self.rack is not None else self._run()
        sign = self.sign
        if sign and now < sign[1]:
            self._sign(f, *sign[0])
        if self.clicks and not (self.dial and self.dial.is_alive()):
            clicks = self.sent = self.clicks                # all since the last time, so a quick turn doesn't lag behind
            self.clicks = 0
            self.dial = threading.Thread(target=self._louder, args=(clicks,), daemon=True)
            self.dial.start()
        if now - self.dialed < DIALED:
            level = self.level
            if level is not None:
                level = min(max(level + self.sent + self.clicks, 0), max(level, LOUDEST))
            if self.rack is not None:
                f[4 + 4 * ROW:] = False                     # not half a tape
            osd.volume(f, level, Stereo.usual, LOUDEST)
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

    def _run(self):
        """The deck, as it is by now."""
        tape = self.tape
        at, of = self._at(tape), tape["of"]
        done = at / of if of else .3
        f = tape["still"].copy()
        with pen(f) as d:
            for x, much in ((LEFT, 1 - done), (RIGHT, done)):       # full on the left, moving to the right
                r = (15 ** 2 + much * (31 ** 2 - 15 ** 2)) ** .5
                d.ellipse((x - r, REEL_Y - r, x + r, REEL_Y + r), 0, 1)
                for q in np.arange(16, r, 3):
                    d.ellipse((x - q, REEL_Y - q, x + q, REEL_Y + q), None, 1)
                d.ellipse((x - 13, REEL_Y - 13, x + 13, REEL_Y + 13), 1)
                turn = -at * 40 / r * 2
                for k in range(6):
                    a = turn + k * np.pi / 3
                    d.line((x + 6 * np.cos(a), REEL_Y + 6 * np.sin(a), x + 10 * np.cos(a), REEL_Y + 10 * np.sin(a)), 0, 3)
                d.ellipse((x - 5, REEL_Y - 5, x + 5, REEL_Y + 5), 0)
            d.line((328, REEL_Y, 362, REEL_Y), 1, 5); d.polygon([(358, REEL_Y - 12), (374, REEL_Y), (358, REEL_Y + 12)], 1)      # which way the tape goes, for anyone who never had one
        now = time.time()
        if self.last:
            was, then = self.last
            jump = at - was - (now - then) * tape["on"]
            if abs(jump) > .3:                              # another song, or another place in it, and the wheels spin there
                self.behind += jump
        self.last, self.behind = (at, now), self.behind * .8 if abs(self.behind) > .03 else 0
        self.count = at - self.behind
        odometer(f, max(self.count, 0), 4 if max(at, of) >= 1000 else 3)
        return f

    # -- by hand ----------------------------------------------------------------

    def turned(self, way):
        self.touched = time.time()
        if self.rack is not None:
            self.rack = (self.rack + way) % len(self.tapes)
        else:                                               # a few clicks together are one long skip
            self.skips, self.clicked = min(max(self.skips + way, -20), 20), self.touched
            n = abs(self.skips)
            self._say(("Next song" if self.skips > 0 else "The one before") if n == 1 else f"{n} songs {'on' if self.skips > 0 else 'back'}" if n else "Never mind", long=20 if n else 1)

    def turned_left(self, way):
        self.touched = self.dialed = time.time()
        self.clicks = min(max(self.clicks + way, -20), 20)

    def _louder(self, clicks):
        level, usual = ((17 if self.level is None else self.level) + clicks, 17) if self.sample else feeds.volume(clicks) or (None, None)
        if level is None:
            self.clicks = self.sent = self.dialed = 0
            self._say("The stereo", "isn\u2019t answering", long=4)
        else:
            Stereo.usual, self.level, self.sent = usual, min(max(level, 0), 100), 0

    def pressed(self):
        self.touched = time.time()
        if self.job and self.job.is_alive() and self.job.name != "look":
            return                                          # one thing at a time
        if self.rack is not None:
            tape, self.rack = self.tapes[self.rack], None
            self.sign = None                                # back to the deck, with the new tape in it. It turns once there's music
            p = dict(room=(self.tape["song"] or [""])[0], artist="", title=tape["name"], album="", at_s=0, of_s=0)
            self.tape = self._read(dict(playing=None, paused=p), time.time())
            self._send(self._play, tape)
        else:                                               # the reels stop, or start, right away
            tape = self.tape
            self.tape = dict(tape, on=not tape["on"], at=self._at(tape), since=time.time())
            self._send(self._toggle)

    def held(self):
        self.touched = time.time()
        if self.rack is not None:
            self.rack = None
            return
        self._restock()
        if self.tapes:
            names, self.sign = [t["name"] for t in self.tapes], None
            self.rack = names.index(Stereo.last) if Stereo.last in names else 0
        else:
            self._say("The catalog", "is empty", long=3)

    last = None                                             # the tape we put on last

    def _say(self, *said, long):
        self.sign = said, time.time() + long

    def _send(self, what, *args):
        """Do something that takes a while, away from the show, which can't wait."""
        self.job = threading.Thread(target=what, args=args, daemon=True, name="look" if what == self._look else "do")
        self.job.start()

    def _look(self):
        """See what's really in the deck now."""
        found = None if self.sample else feeds.load("sonos")
        if found and threading.current_thread() is self.job:                         # nobody's pressed anything since
            tape = self._read(found["data"], found["as_of"], self.tape)
            if threading.current_thread() is self.job:
                self.tape = tape

    def _toggle(self):
        if (True if self.sample else feeds.toggle()) is None:
            self._say("The stereo", "isn\u2019t answering", long=4)
        self._look()

    def _skip(self, songs):
        if self.sample or feeds.skip(songs):
            self._look()
            if not self.skips:                              # or the knob's turning again
                self.sign = None
        else:
            self._say("Can\u2019t skip this one", long=3)

    def _play(self, tape):
        room = "3 rooms" if self.sample else feeds.play(tape["id"])
        if room:
            Stereo.last = tape["name"]
            self._look()
        else:
            self._look()                                    # what was in there before
            self._say("The stereo", "isn\u2019t answering", long=4)

    def _rack(self, n):
        """The tapes, seen from the side, with this one pulled out."""
        f, many = black(), len(self.tapes)
        top = min(max(n - ROWS // 2 + 1, 0), max(many - ROWS, 0))
        with pen(f) as d:
            for k, tape in enumerate(self.tapes[top:top + ROWS]):
                y, mine = 6 + k * ROW, top + k == n
                x = 8 if mine else 40
                d.rounded_rectangle((x, y, x + 440, y + ROW - 5), 5, int(mine), 1)
                record = tape["kind"] == "album"
                if record:
                    d.ellipse((x + 5, y + 5, x + 38, y + 38), int(not mine)); d.ellipse((x + 10, y + 10, x + 33, y + 33), None, int(mine))
                    d.ellipse((x + 16, y + 16, x + 27, y + 27), int(mine)); d.ellipse((x + 20, y + 20, x + 23, y + 23), int(not mine))
                else:
                    d.rectangle((x + 6, y + 5, x + 12, y + ROW - 10), int(not mine))      # the stripe on its label
                large(d, x + 24 + 22 * record, y + 7, tape["name"], 406 - 22 * record, (24, 18), int(not mine), style="bold")
            d.rectangle((494, 6, 503, 6 + ROWS * ROW - 5), 0, 1)                       # how far along the rack
            if many > 1:
                y = 8 + (ROWS * ROW - 45) * n // (many - 1)
                d.rectangle((496, y, 501, y + 36), 1)
            words(d, 8, 308, "Press to play", font(24, "New York")); words(d, 503, 308, f"{n + 1} of {many}", font(24, "New York"), 1, 1)
        return f
