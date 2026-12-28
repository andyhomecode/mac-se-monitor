"""MTA: the next F trains and buses, on a departures board, three at a time, with flaps that carry whole words, as Solari's did.
If something's wrong with them right now, a sign about that comes after the board.

A click takes down the board and puts up the signs: what's wrong with the F and our buses, and what will be within a week. The knob
goes from one to the next, and a click brings back the board."""
import re
import time

import numpy as np

import art
import effects
import feeds
import logos
from paint import black, large, pen, words
from scenes.gazette import plain
from scenes.reader import Scroll
from scenes.slides import Slides
from screen import H, W, font

FPS, EACH, ROWS = 15, 11, 3
TOP, STEP, TALL = 66, 92, 80
LINE, TO, MIN = (6, 104), (118, 286), (412, 94)             # where each kind of flap starts, and how wide it is
FLIP = .16                                                  # seconds for one flap to fall
SIGN, REST, SPEED = 112, 4, 20                              # where a sign's words start; seconds until they go up, and after; and how fast, in dots
SHORT = {"Battery Pk City": "Battery Park", "Union Sq": "Union Square"}


def brief(when):
    """Their dates, shorter: "Dec 29-31, Tue to Thu, 9:15am-3:30pm"."""
    return re.sub(r" to (?=\d)", "-", re.sub(r" ([AP])M\b", lambda m: m[1].lower() + "m", (when or "").replace(" - ", "-")))


def bullet(d, x, y, line, tall, ink=1):
    """A line's sign, that tall: a circle with its letter, or a box if it's a bus. Returns where it ends. d=None only measures."""
    type = next((font(n) for n in (48, 36, 24, 12) if n <= tall * .72), font(12))
    wide = tall if len(line) == 1 else type.getlength(line) + tall // 3
    if d:
        if len(line) == 1:
            d.ellipse((x, y, x + tall, y + tall), ink)
        else:
            d.rounded_rectangle((x, y + 1, x + wide, y + tall - 1), tall // 5, ink)
        words(d, x + wide // 2 + 1, y + (tall - type.line) // 2, line, type, 1 - ink, .5)
    return x + wide


def signed(texts, width):
    """Paragraphs of (words, type) set in white on black, with [F] as the F's own sign. As tall as it takes."""
    rows, y = [], 0
    for text, type in texts:
        x, gap, tall = 0, type.getlength(" "), int(type.line * .72)
        for word in re.sub(r"\b(Avenue|Av|\d+) ([A-Z]|Av|Sts?)\b(?!\w)", "\\1\xa0\\2", text).split(" "):
            bits = [b for b in re.split(r"(\[[A-Z\d-]{1,6}\])", word) if b]
            size = lambda b: bullet(None, 0, 0, b[1:-1], tall) + 3 if b[0] == "[" and b[-1] == "]" else type.getlength(plain(b.replace("\xa0", " ")))
            wide = sum(map(size, bits))
            if x and x + wide > width:
                x, y = 0, y + type.line
            for b in bits:
                rows.append((x, y, b, type, tall))
                x += size(b)
            x += gap
        y += type.line + 10
    f = np.zeros((max(y, 1), W), bool)
    with pen(f) as d:
        for x, y, b, type, tall in rows:
            if b[0] == "[" and b[-1] == "]":
                bullet(d, x, y + (type.line - tall) // 2, b[1:-1], tall)
            else:
                words(d, x, y, plain(b.replace("\xa0", " ")), type)
    return f


class Departures(Slides):
    name, fps = "departures", FPS
    uses, needs = ("subway", "bus", "service"), ("subway",)
    nothing = "there are no F trains. Take a walk."
    box, enter, title, splash = None, "venetian blinds", "MTA", staticmethod(logos.mta)

    def __init__(self, sample=False, when=None):
        self.station = feeds.facts("subway", sample)[0].get("station") or "East Broadway"
        trains = feeds.facts("subway", sample)[0]["trains"]
        buses = (feeds.maybe("bus", sample) or dict(buses=[]))["buses"]
        self.service = feeds.maybe("service", sample)
        self.now = time.time()
        rows = [("F", t["to"], t["time"]) for t in trains if t["time"] > self.now + 20][:4]
        rows += [(b["line"].replace("-SBS", ""), b["to"], b["time"]) for b in buses if b["time"] > self.now + 20][:2 * ROWS - len(rows)]
        self.rows = sorted(rows, key=lambda r: r[2])
        self.places = list(dict.fromkeys(SHORT.get(r[1], r[1]) for r in self.rows)) + ["Canarsie", "Far Rockaway", "Woodlawn"]
        self.flaps, self.din = {}, effects.Din()
        pages = 2 if len(self.rows) > ROWS + 1 else 1           # one more isn't worth a board to itself
        self.boards = pages
        wrong = (self.service or {}).get("alerts", [])
        self.signs, self.scrolls = [self._sign(a) for a in wrong], {}
        if self.service is None or not wrong or self.service["others"]:
            self.signs.append(self._others(bool(wrong)))
        self.lay_out([(lambda t, p=p: self._board(p, t), EACH) for p in range(pages)] + [(lambda t: self._up(0, t), self._long(0))] * bool(wrong and wrong[0]["now"]))
        self.hands = max(30, *(self._long(k) + 4 for k in range(len(self.signs))))
        self.too_for = 12

    # -- the signs --------------------------------------------------------------

    @staticmethod
    def _sign(a):
        """What's wrong: (the top of the sign, the words that go up under it)."""
        f = black()
        with pen(f) as d:
            d.rectangle((0, 8, W, 12), 1)                   # they all have a stripe there
            x = 12
            for line in a["lines"][:2]:
                x = bullet(d, x, 28, line, 68) + 14
            large(d, x, 20, a["kind"] or "Notice", W - x - 8, (48, 36, 24), style="bold")
            large(d, x + 2, 74, brief(a["when"]) or ("Right now" if a["now"] else "Soon"), W - x - 10, (24, 18))
        return f, signed([(a["title"], font(36, "New York"))] + [(p, font(24, "New York")) for p in a["words"].split("\n") if p.strip()], W - 28)

    def _others(self, more):
        """The rest of the subway. more: is there something wrong with ours?"""
        f = black()
        lines = self.service["others"] if self.service else []
        with pen(f) as d:
            d.rectangle((0, 8, W, 12), 1)
            if self.service is None:
                large(d, W // 2, 130, "The MTA isn\u2019t saying", W - 20, (48, 36), align=.5, style="bold")
                return f, None
            if not more:
                words(d, W // 2, 22, "Good service", font(60, "New York", "bold") if font(60, "New York", "bold").getlength("Good service") < W - 20 else font(48, "New York", "bold"), 1, .5)
                ours = "F", "M14A", "M9"
                x = (W - sum(bullet(None, 0, 0, line, 68) for line in ours) - 14 * (len(ours) - 1)) // 2
                for line in ours:
                    x = bullet(d, x, 106, line, 68) + 14
            if lines:
                y = 34 if more else 198
                words(d, W // 2, y, "Trouble elsewhere", font(36, "New York"), 1, .5)
                size, across = (60, 7) if len(lines) <= 14 and more or len(lines) <= 7 else (44, 9)
                for k, line in enumerate(lines[:across * (3 if more else 2)]):
                    row = lines[k // across * across:][:across]
                    x0 = (W - len(row) * (size + 10) + 10) // 2
                    bullet(d, x0 + k % across * (size + 10), y + 56 + k // across * (size + 8), line, size)
        return f, None

    def _long(self, k):
        """How many seconds a sign takes to read."""
        roll = self.signs[k][1]
        far = max(len(roll) - (H - SIGN - 6), 0) if roll is not None else 0
        return min(max(9, 2 * REST + far / SPEED), 40)

    def _up(self, k, t, down=None):
        """A sign, with its words going up if there's more than fits. down: how far, if the knob says."""
        top, roll = self.signs[k]
        f = top.copy()
        if roll is not None:
            room = H - SIGN - 6
            down = down if down is not None else min(max(int((t - REST) * SPEED), 0), max(len(roll) - room, 0))
            part = roll[down:down + room]
            f[SIGN:SIGN + len(part), 14:] = part[:, :W - 14]
        return f

    # -- by hand: the board's pages, or with a click, the signs -----------------------

    def stops(self):
        return self.boards + len(self.signs)

    def pick(self, n, opened, t, age):
        if n < self.boards:
            return self._board(n, age)
        k = n - self.boards
        roll = self.signs[k][1]
        if roll is None:
            return self._up(k, age)
        if k not in self.scrolls:
            self.scrolls[k] = Scroll(max(len(roll) - (H - SIGN - 6), 0), SPEED, False)              # past its end is the next sign
        self.reading = self.scrolls[k]
        return self._up(k, age, self.reading.down(age))

    def turn(self, n, way):
        """The boards go round, and so do the signs."""
        first, many = (0, self.boards) if n < self.boards else (self.boards, len(self.signs))
        return first + (n - first + way) % many

    def jump(self, n):
        return self.boards if n < self.boards else 0

    # -- the board --------------------------------------------------------------

    def _flap(self, kind, text):
        """One flap: white on black, or for a train's line, its bullet."""
        if (kind, text) not in self.flaps:
            wide = dict(line=LINE, to=TO, min=MIN)[kind][1]
            f = black()
            with pen(f) as d:
                d.rounded_rectangle((0, 0, wide - 1, TALL - 1), 5, 0, 1, 2)
                if kind == "line" and len(text) == 1:
                    d.ellipse((wide // 2 - 33, 7, wide // 2 + 33, 73), 1)
                    words(d, wide // 2 + 1, 15, text, font(48), 0, .5)
                elif kind == "line" and text:
                    d.rounded_rectangle((7, 16, wide - 8, 63), 8, 1)
                    words(d, wide // 2, 25, text, font(24), 0, .5)
                elif kind == "to":
                    large(d, 14, 17 if font(36, "New York", "bold").getlength(plain(text)) <= wide - 24 else 24, text, wide - 24, (36, 24), style="bold")
                elif text:
                    big = len(text) < 3
                    words(d, wide // 2, 6 if big else 24, text, font(60 if big else 24), 1, .5)
            self.flaps[kind, text] = f[:TALL, :wide].copy()
        return self.flaps[kind, text]

    def _turning(self, kind, old, new, go):
        """Partway from one flap to the next: the top half falls, and lands as the bottom one."""
        a, b = self._flap(kind, old), self._flap(kind, new)
        if go >= 1:
            return b
        half = TALL // 2
        out = np.vstack([b[:half], a[half:]])
        if go < .5:                                         # the old top, squashed as it tips toward us
            tall = max(round(half * (1 - go * 2)), 1)
            out[half - tall:half] = a[:half][np.arange(tall) * half // tall]
        else:                                               # and the new bottom, opening out
            tall = max(round(half * (go * 2 - 1)), 1)
            out[half:half + tall] = b[half:][np.arange(tall) * half // tall]
        out[half - 1:half + 1] = True
        return out

    def _minutes(self, at, t):
        return str(max(int((at - self.now - t) // 60), 0) or "Due") if at else ""

    def _board(self, page, t):
        f = black()
        self.din.follow(("board", page), t, [(.01, "Board")])
        with pen(f) as d:
            words(d, 14, 8, self.station, font(36, "New York", "bold"))
            words(d, W - 12, 22, "minutes", font(24, "New York"), 1, 1)
        clock = page * EACH + t
        for n in range(ROWS):
            k = page * ROWS + n
            line, to, at = self.rows[k] if k < len(self.rows) else ("", "", 0)
            to, y = SHORT.get(to, to), TOP + n * STEP
            self.din.step(("minute", k), self._minutes(at, clock), "Flap")
            for kind, (x, wide), new, through in (("line", LINE, line, ["", "M14A", "F"]), ("to", TO, to, ["", *self.places[n:], *self.places[:n]]), ("min", MIN, self._minutes(at, clock), ["", "8", "15", "4", "23"])):
                many = min(len(through), 4 + n)             # how many go by before the right one
                step = (t - .1 * n) / FLIP
                if step < many and new:
                    k0 = max(int(step), 0)
                    new_ = through[k0 + 1] if k0 + 1 < many else new
                    pic = self._turning(kind, through[k0], new_, max(step, 0) - k0)
                elif kind == "min" and at and (at - self.now - clock) % 60 > 60 - FLIP * 2 and new != "Due":       # a minute's just gone by
                    pic = self._turning(kind, self._minutes(at, clock - 1), new, (60 - (at - self.now - clock) % 60) / FLIP / 2)
                else:
                    pic = self._flap(kind, new)
                f[y:y + TALL, x:x + wide] = pic
        return f
