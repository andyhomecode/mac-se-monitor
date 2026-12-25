"""The house computer, as 1987 thought we'd have by now: a wire house that turns, a gauge for every room, and the lights and shades on a knob.

Turning only looks. A press does it, for real."""
import datetime as dt
import threading
import time

import numpy as np

import art
import feeds
import icons
from paint import black, fill, pen, shape
from screen import H, W
from vector import width, write

FPS, SECONDS = 15, 20
CHAT = "All systems normal", "Moon base: no reply", "Robot butler: on order", "Jet pack: charging", "Oxygen: plenty", "Dogcow: outside"
ROWS = 5
# The house: corners (x, y up, z), and the lines between them
WALLS = [(x, y, z) for y in (0, 1) for x, z in ((-1.3, -1), (1.3, -1), (1.3, 1), (-1.3, 1))] + [(-1.5, 1.75, 0), (1.5, 1.75, 0)]
EDGES = ((0, 1), (1, 2), (2, 3), (3, 0), (4, 5), (5, 6), (6, 7), (7, 4), (0, 4), (1, 5), (2, 6), (3, 7), (4, 8), (7, 8), (5, 9), (6, 9), (8, 9))
WINDOWS = [[(x + dx, y, z) for dx, y in ((-.28, .3), (.28, .3), (.28, .75), (-.28, .75))] for z in (1, -1) for x in (-.85, 0, .85)]


def fit(text, room, most=22):
    """How tall that can be."""
    return next((t for t in range(most, 9, -1) if width(text, t) <= room), 9)


class Home:
    name, fps, seconds, frames = "home", FPS, SECONDS, FPS * SECONDS
    uses = needs = by_hand = "home",
    nothing = "the house isn't answering."
    box, enter, title = None, "wipe", "House"
    loading = "Warming up the tubes\u2026", art.bigger(icons.HOUSE)

    def __init__(self, sample=False, when=None):
        self.sample, self.job = sample, None
        self._load(feeds.facts("home", sample)[0])

    def _load(self, d):
        self.d, self.actions = d, d["actions"]
        self.gauges = [(r["name"], r["bright"]) for r in d["rooms"]]
        if d["blinds"]:
            self.gauges.insert(1 if self.gauges else 0, ("Shades", round(sum(b["level"] for b in d["blinds"]) / len(d["blinds"]))))

    # -- the picture ------------------------------------------------------------

    def _top(self, d, t):
        write(d, 8, 8, "House computer", 20)
        now = dt.datetime.now()
        write(d, 502, 8, f"{now:%-I}{':' if t % 1 < .5 else ' '}{now:%M}", 20, align=1)
        d.line((0, 38, W, 38), 1); d.line((0, 42, W, 42), 1)

    def _house(self, f, t, cx=122, cy=190, size=62):
        turn = t * .45
        cos, sin = np.cos(turn), np.sin(turn)

        def at(p):
            x, y, z = p
            x, z = x * cos - z * sin, x * sin + z * cos
            far = 5 / (5 - z)
            return cx + x * size * far, cy + 40 - (y - .1) * size * far + z * 12
        lit = [r["on"] for r in self.d["rooms"]]
        share = sum(lit) / len(lit) if lit else 0
        for k, w in enumerate(WINDOWS):
            front = (cos if w[0][2] > 0 else -cos) > .15
            if front:
                fill(f, shape([at(p) for p in w]), 1 if k % 3 < round(share * 3) else .12, 1)
        with pen(f) as d:
            for q in range(-3, 4):                          # the ground, as a grid
                d.line([at((q * .7, 0, -2.1)), at((q * .7, 0, 2.1))], 1); d.line([at((-2.1, 0, q * .7)), at((2.1, 0, q * .7))], 1)
            for a, b in EDGES:
                d.line([at(WALLS[a]), at(WALLS[b])], 1, 2)
            y = 56 + (t * 40) % 230                         # it's being scanned
            d.line([(x, y) for x in (8, 236)], 1)
        f[:, 244:] = False                                  # that side's for words

    def _foot(self, d, words, t, typed=True):
        d.line((0, 304, W, 304), 1)
        write(d, 8, 314, words, fit(words, 480, 18), most=int(t * 16) if typed else None)
        if t % .8 < .4:
            x = 8 + width(words[:int(t * 16)] if typed else words, fit(words, 480, 18)) + 6
            d.rectangle((x, 314, x + 9, 332), 1)

    def _status(self, t):
        f = black()
        self._house(f, t)
        d = self.d
        with pen(f) as p:
            self._top(p, t)
            for k, (name, much) in enumerate(self.gauges[:ROWS]):
                y = 54 + k * 50
                write(p, 254, y, name, fit(name, 190, 16))
                write(p, 502, y, f"{much}" if much else "Off" if name != "Shades" else "Shut", 16, align=1)
                shown = much * min(t / 1.5, 1)
                for n in range(20):
                    x = 254 + n * 12.4
                    if n * 5 < shown:
                        p.rectangle((x, y + 23, x + 9, y + 36), 1)
                    else:
                        p.rectangle((x + 4, y + 29, x + 5, y + 30), 1)
            if not self.gauges:
                for k, line in enumerate(("Turn the knob", "to connect", "the house")):
                    write(p, 254, 110 + k * 34, line, 18)
            down = [n for n in ("lights", "shades") if d[n] == "down"]
            self._foot(p, f"No answer from the {down[0]}" if down else CHAT[int(t / 5) % len(CHAT)] if self.gauges else "Not connected yet", t % 5)
        return f

    def _menu(self, n, t):
        """The things to do in one place, with this one picked."""
        f, now = black(), self.actions[n]
        self._house(f, t)
        same = [k for k, a in enumerate(self.actions) if a["place"] == now["place"]]
        at = same.index(n)
        top = min(max(at - ROWS // 2, 0), max(len(same) - ROWS, 0))
        with pen(f) as d:
            self._top(d, t)
            write(d, 250, 54, now["place"], fit(now["place"], 252, 20))
            for row, k in enumerate(same[top:top + ROWS]):
                y, mine = 86 + row * 42, k == n
                d.rectangle((250, y, 503, y + 36), int(mine), 1)
                tall = fit(self.actions[k]["name"], 236, 20)
                write(d, 259, y + 18 - tall / 2, self.actions[k]["name"], tall, int(not mine))
            self._foot(d, "Press to do it", 9, False)
            words = f"{n + 1}/{len(self.actions)}"
            write(d, 502, 314, words, 18, align=1)
        return f

    def _big(self, t, *said, count=None):
        f = black()
        with pen(f) as d:
            self._top(d, t)
            for k in range(3):                              # rings going out
                r = (t * 50 + k * 60) % 180
                d.ellipse((256 - r * 1.4, 170 - r * .7, 256 + r * 1.4, 170 + r * .7), None, 1)
            tall = [fit(line, 470, 26) for line in said]
            y = 172 - sum(h + 16 for h in tall) / 2
            for line, h in zip(said, tall):
                w = width(line, h)
                d.rectangle((256 - w / 2 - 8, y - 7, 256 + w / 2 + 8, y + h + 7), 0)
                write(d, 256, y, line, h, align=.5, wide=3)
                y += h + 16
            self._foot(d, "Stand by" if count is None else f"{count} seconds left", 9, False)
        return f

    def frame(self, i):
        return self._status(i / FPS)

    # -- by hand ----------------------------------------------------------------

    careful = story = True                                  # things in the house only move with a click
    settle, open_for = None, 90

    def stops(self):
        return len(self.actions)

    @property
    def finished(self):
        """Has it said how it went for long enough? Then back to the menu."""
        return bool(self.job and self.job["done"] and time.monotonic() - self.job["done"] > 3)

    def pick(self, n, opened, t, age):
        n = min(n, len(self.actions) - 1)                   # there may be fewer than before
        if not opened:
            self.job = None
            return self._menu(n, t)
        if not self.job:
            self.job = dict(what=self.actions[n], done=None, how=None, new=None)
            threading.Thread(target=self._do, args=(self.job,), daemon=True).start()
        job = self.job
        name, setup = job["what"]["name"], job["what"]["id"].startswith("pair-")
        if not job["done"]:
            if setup:
                kind = "Hue" if job["what"]["id"].endswith("lights") else "Lutron"
                return self._big(age, "Press the button", f"on the {kind} bridge", count=max(60 - int(age), 0))
            return self._big(age, job["what"]["place"], name)
        if job["new"]:                                      # changed here, between two pictures
            self._load(job.pop("new"))
            job["new"] = None
        return self._big(age, *dict(ok=("Connected",) if setup else (name, "Done"), nobody=("Nobody pressed", "the button")).get(job["how"], ("That didn\u2019t work",)))

    def _do(self, job):
        """Away from the show, which can't wait."""
        try:
            if self.sample:
                time.sleep(1)
                job["how"] = "ok"
            else:
                job["how"] = feeds.at_home(job["what"]["id"])
                found = feeds.load("home")
                if found and found["data"]["actions"]:
                    job["new"] = found["data"]
        finally:
            job["done"] = time.monotonic()
