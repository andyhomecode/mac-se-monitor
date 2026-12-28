"""Small Macintosh applications for Macro Econ (macro.py): a few windows, and under them one with a slider in it, the tool that works all the others.

By itself, the arrow drags the slider along. Somebody at the knob can take hold of it with a click, which turns it black, and then the knob moves it, until another click lets go."""
import time

import art
import macui
from paint import large, pattern, pen, words
from screen import font

TOOL, DEEP = (4, 272, 502, 64), (4, 238, 502, 98)           # the slider's window, and one with room for a line under it
FAST, LEAP, LOTS = .12, 5, 60                               # a knob that turns faster than this moves this many places at once, if there are this many
GLIDE = .5                                                  # seconds that the arrow takes from one place to the next


def ease(k):
    k = min(max(k, 0), 1)
    return k * k * (3 - 2 * k)


def slide(t, last, long, wait=1.):
    """(which place, seconds since it got there): once from the first to the last."""
    return last * ease((t - wait) / long), max(t - wait - long, 0)


def steps(t, stops, dwell, round_=True):
    """The same, from one of some places to the next, with a stay at each. round_: and then from the first again."""
    n, age = divmod(t, dwell)
    n = int(n) if round_ else min(int(n), len(stops) - 1)
    if not round_ and n == len(stops) - 1:
        return stops[n], t - n * dwell
    a, b = stops[n % len(stops)], stops[(n + 1) % len(stops)]
    go = ease((age - dwell + GLIDE) / GLIDE)
    return (a + (b - a) * go, age) if go else (a, age)


class App:
    """One of them. Its places are where the slider can be, from 0 to many - 1.

    auto(t): where it is by itself, and for how long it's been there. says(n): what the slider's at, in a word or two. under(n): what that comes to, on a second line.
    draw(f, at, t, age): what's in the windows. at: the place, which can be between two while it moves."""
    kind, menus, windows, tool = "", ("File", "Edit"), (), (TOOL, "Date")
    always, seconds, many, room = True, 10, 1, 170           # always: it's in every tour. room: how wide the slider's words are
    sizes, big = (36, 24), True                             # of those, and is the second line as large?
    at = 0                                                  # where the slider was last seen

    def ready(self):
        """Draw what never changes."""
        self.still = macui.desktop(self.menus)
        self.still[macui.MENU_H:, 5:-5] = pattern(.5)[macui.MENU_H:, 5:-5]       # applications of their own, so no icons behind them
        for box, title in (*self.windows, self.tool):
            macui.window(self.still, *box, title)

    def auto(self, t):
        return 0, t

    def where(self, at):
        """How far along the slider that place is, 0 to 1."""
        return at / max(self.many - 1, 1)

    def notches(self):
        return [self.where(n) for n in range(self.many)] if 1 < self.many <= 30 else []

    def says(self, n):
        return ""

    def under(self, n):
        return ""

    def picture(self, t, hand=None, age=0):
        """t seconds after it came up. hand: where somebody has the slider, and age, for how long."""
        at, age = self.auto(t) if hand is None else (hand, age)
        self.at, n = at, round(at)
        f = self.still.copy()
        self.draw(f, at, t, age)
        (x, y, w, h), _ = self.tool
        left, right, middle = x + self.room + 28, x + w - 28, y + (macui.TITLE_H + 64) // 2
        knob = left + round((right - left) * self.where(at))
        with pen(f) as d:
            face = next((font(s, "New York", "bold") for s in self.sizes if font(s, "New York", "bold").getlength(self.says(n)) <= self.room), font(self.sizes[-1], "New York"))
            words(d, x + 12, middle - face.line // 2, self.says(n), face, 0)
            if self.under(n):
                large(d, x + w // 2, y + (57 if self.big else 62), self.under(n), w - 24, (36, 24) if self.big else (24,), 0, .5, style="" if self.big else "bold")
            for k in self.notches():
                nx = left + round((right - left) * k)
                d.line((nx, middle - 14, nx, middle - 9), 0)
            macui.slider(d, left, right, middle - 6, knob, hand is not None or at != n)
        art.stamp(f, art.POINTER, knob, middle + 2)
        return f


class Hold:
    """Somebody has hold of an application's slider. The show gives this the knob, as it does for something long to read (Scroll in reader.py)."""
    long = 0

    def __init__(self, n, app):
        self.n, self.app = n, app
        self.at, self.since, self.last = round(app.at), time.time(), 0

    def begin(self, age=0):
        """It starts from where it was."""

    def turn(self, way):
        now, many = time.time(), self.app.many
        far = LEAP if many >= LOTS and now - self.last < FAST else 1
        to = min(max(self.at + way * far, 0), many - 1)
        self.since, self.at, self.last = now if to != self.at else self.since, to, now
        return True                                         # at either end it stops. Only a click lets go

    def picture(self, t):
        return self.app.picture(t, self.at, time.time() - self.since)
