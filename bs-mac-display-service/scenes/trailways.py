"""The bus from New York to New Paltz and back: an application, with the timetable under a cartoon of the ride.

The timetable is Trailways' own. The little buses on the line are where it says they'd be by now. The cartoon is only for fun: a duck drives."""
import datetime as dt
import functools

import numpy as np

import art
import cryptids
import effects
import feeds
import icons
import macui
from paint import black, fill, halo, large, paragraph, pen, shape, words
from screen import H, W, font

FPS, EACH = 15, 14
TOP, ROAD, LINE = 41, 170, 176                              # the cartoon's top, where its wheels touch, and its bottom
LEFT, RIGHT = 3, 508
AHEAD = 12                                                  # how many buses each way the knob goes through
END = {"north": "New Paltz", "south": "New York"}
START = {"north": "Port Authority", "south": "New Paltz"}
SEATS = ("next to a goose", "next to a man with a tuba", "behind the tall hat", "in front of the kicker", "next to someone with egg salad", "the one that doesn\u2019t recline",
         "next to a very old turtle", "over the wheel", "next to the talker", "by the window that whistles", "next to somebody\u2019s cello", "the good one")


def quip(minutes, way):
    """Should you go?"""
    if minutes < 5:
        return "You can still wave at it."
    if minutes < (35 if way == "north" else 15):
        return "Run! Leave the sandwich."
    if minutes < 70:
        return "Time to pack. Bring a sweater."
    if minutes < 180:
        return "Time for a cup of coffee first."
    return "Time for a nap, a bath and a nap."


def soon(minutes):
    if minutes < 60:
        return f"in {minutes} min"
    return f"in {minutes // 60} h {minutes % 60:02d}" if minutes < 600 else ""


# -- the cartoon ------------------------------------------------------------------


@functools.lru_cache(None)
def pic(char, times=2):
    return art.cairo(char, times)


@functools.lru_cache(None)
def _bus(turn, look, rider=None):
    """The bus, going right: (its picture, where it isn't see-through). turn: how far the wheels are. rider: who has the seat behind the driver. look: which way the dogcow's looking."""
    w, h = 336, 122
    f, mask = np.ones((H, W), bool), np.zeros((H, W), bool)
    body = [(6, 34), (14, 26), (306, 26), (318, 32), (330, 76), (332, 106), (4, 106)]
    hole = shape(body)
    mask |= hole
    with pen(f) as d:
        d.polygon(body, 1, 0); d.line(body + body[:1], 0, 3)
    for k in range(4):                                      # the passengers
        x = 16 + k * 58
        inside = shape([(x, 34), (x + 50, 70)], "rounded_rectangle", 5)
        g = np.ones((H, W), bool)
        who = pic(("z", "o", "K", "m")[k])
        if k == 3 and rider:                                # going home for the weekend
            a, b = cryptids.look(rider)
            top = np.flatnonzero(b.any(1))[0]
            who = a[top:top + 36, 26:74], b[top:top + 36, 26:74]
        if k == 0 and look:
            who = tuple(a[:, ::-1] for a in who)
        art.stamp(g, who, x + 25 - who[0].shape[1] // 2, 71 - min(who[0].shape[0], 34) + (2 if k == 2 else 0))
        f[inside] = g[inside]
        with pen(f) as d:
            d.rounded_rectangle((x, 34, x + 50, 70), 5, None, 0, 2)
    inside = shape([(252, 34), (304, 34), (316, 70), (252, 70)])                 # the driver
    g = np.ones((H, W), bool)
    art.stamp(g, tuple(a[:, ::-1] for a in pic("~")), 258, 42)
    with pen(g) as d:
        d.rectangle((282, 34, 299, 43), 0); d.rectangle((278, 42, 305, 45), 0)   # and the driver's cap
        d.ellipse((300, 52, 306, 70), None, 0, 2)
    f[inside] = g[inside]
    with pen(f) as d:
        d.line([(252, 34), (304, 34), (316, 70), (252, 70), (252, 34)], 0, 2)
        d.line((6, 76, 328, 76), 0, 2); d.line((5, 100, 331, 100), 0)
        d.ellipse((316, 84, 328, 96), 1, 0, 2); d.rectangle((2, 82, 8, 92), 0)
    for cx in (66, 262):
        mask |= shape([(cx - 17, 90), (cx + 17, 122)], "ellipse")
        with pen(f) as d:
            d.pieslice((cx - 22, 82, cx + 22, 126), 180, 360, 1, 0); d.ellipse((cx - 16, 90, cx + 16, 121), 0); d.ellipse((cx - 8, 98, cx + 8, 113), 1)
            a = turn * np.pi / 6
            for q in (0, np.pi / 2):
                d.line((cx + 7 * np.cos(a + q), 105.5 + 7 * np.sin(a + q), cx - 7 * np.cos(a + q), 105.5 - 7 * np.sin(a + q)), 0, 2)
    bags = np.ones((H, W), bool), np.zeros((H, W), bool)
    for char, x, dy in (("_", 36, 0), ("*", 96, 0), ("_", 128, 0), ("%", 190, 2)):  # what's tied on the roof
        ink, m = pic(char, 1)
        y = 26 - ink.shape[0] + dy
        art.stamp(f, (ink, m), x, y); art.stamp(mask, (m, m), x, y)
    with pen(f) as d:
        d.line((30, 25, 224, 25), 0, 2)
    return f[:h, :w], mask[:h, :w]


STOP, GO = 6.2, 9.2                                         # it waits for somebody to cross
SCENERY = [(20, "E", 3), (95, "R", 3), (170, "Q", 3), (215, "T", 3), (320, "E", 2), (385, "W", 3), (450, "Q", 2),
           (1010, "%", 2), (1090, "^", 2), (1170, "L", 2), (1225, "L", 2), (1290, "%", 2), (1380, "^", 2), (1450, "#", 2), (1500, "L", 3), (1580, "^", 2), (1660, "%", 2), (1750, "L", 2), (1810, "L", 3), (1890, "^", 3)]
WORLD = 1960


def cartoon(f, way, t, rider=None, walker=None):
    """The bus on its way, with the scenery going by: the city, the bridge over the Hudson, and up to the mountains."""
    speed = 118
    stop, go = STOP, GO
    gone = speed * (min(t, stop) + max(t - go, 0))
    x0 = 150 + gone if way == "north" else WORLD - 480 - gone
    g = np.ones((H, W), bool)
    ridge = [(-200, 140), (300, 132), (700, 120), (820, 96), (900, 98), (960, 78), (1000, 60), (1060, 62), (1075, 80), (1150, 84), (1300, 104), (1700, 112)]
    far = [(LEFT + (x - (x0 * .5 - 30)), y) for x, y in ridge]
    fill(g, shape([(far[0][0], ROAD), *far, (far[-1][0], ROAD)]), .72, 0)
    with pen(g) as d:
        tx = far[7][0] - 20                                 # the stone tower on top
        d.rectangle((tx, 44, tx + 10, 61), 1, 0); d.rectangle((tx - 3, 41, tx + 13, 46), 0)
        sx = 440 if way == "north" else 70
        d.ellipse((sx - 13, 50, sx + 13, 76), 1, 0, 2)
        for k in range(8):
            a = k * np.pi / 4 + t * .5
            d.line((sx + 17 * np.cos(a), 63 + 17 * np.sin(a), sx + 23 * np.cos(a), 63 + 17 * np.sin(a) + 6 * np.sin(a)), 0, 2)
        b = 560 - x0                                        # the bridge
        d.rectangle((b, 150, b + 400, 156), 0)
        for tower in (b + 70, b + 320):
            d.rectangle((tower, 62, tower + 14, 160), 1, 0, 2)
            for y in range(66, 150, 14):
                d.line((tower, y, tower + 14, y + 12), 0); d.line((tower + 14, y, tower, y + 12), 0)
        for x in range(0, 401, 2):
            y = 64 + 80 * (1 - ((x - 202) / 125) ** 2) if 77 < x < 327 else 64 + (77 - x if x < 78 else x - 327) * 1.1
            d.rectangle((b + x, y, b + x + 1, y + 1), 0)
            if x % 14 == 0 and y < 150:
                d.line((b + x, y, b + x, 150), 0)
    for x, char, times in SCENERY:
        ink, m = pic(char, times)
        art.stamp(g, (ink, m), round(x - x0), 160 - ink.shape[0])
    with pen(g) as d:
        d.rectangle((0, 160, W, LINE), 0)
        for x in range(-60, W + 60, 60):
            d.rectangle((x - x0 % 60, 169, x - x0 % 60 + 30, 171), 1)
    going = not stop <= t < go
    bump = [0, 1, 0, 2][int(t * 9) % 4] if going else 0
    ink, m = _bus(int(gone / 6) % 6, 7.6 < t < 9.4, rider)
    x = 40 if way == "north" else 134
    if way == "south":
        ink, m = ink[:, ::-1], m[:, ::-1]
    y = ROAD + 2 - 122 - bump
    art.stamp(g, (ink, m), x, y)
    with pen(g) as d:
        words(d, x + (164 if way == "north" else 172), y + 78, END[way].upper(), font(18, "New York", "bold"), 0, .5)
        back, side = (x, -1) if way == "north" else (x + 336, 1)
        for k in range(3 if going else 1):                  # smoke
            q = (t * 1.6 + k / 3) % 1
            r = 3 + 7 * q
            cx, cy = back + side * (6 + 34 * q), y + 92 - 12 * q
            d.ellipse((cx - r, cy - r, cx + r, cy + r), 1, 0)
        if stop - 1.6 < t < go + .3:                        # a turtle, or a family of ducks
            q = (t - stop + 1.6) / (go - stop + 1.9)
            ahead = 1 if way == "north" else -1
        else:
            q = None
    if q is not None:
        tx = 396 if way == "north" else 62
        cast = [("e", 2, 0)] if way == "north" else [("~", 2, 0), ("~", 1, 34), ("~", 1, 54)]
        for char, times, late in cast if not walker else [(walker, 1, 0)]:
            ink, m = pic(char, times) if not walker else cryptids.walk(walker, t) if way == "south" else cryptids.flipped(cryptids.walk(walker, t))
            wx = (W + 10 - (W + 60 - tx) * min(q * 2.2, 1) if q < .5 else tx) if way == "north" else (-60 + (tx + 60) * min(q * 2.2, 1) if q < .5 else tx)
            wy = 172 - ink.shape[0] - (abs(np.sin(t * 7 + late)) * 3 if char == "~" else 0) + max(q - .55, 0) * 90
            if char == "~" and way == "south":
                ink, m = ink[:, ::-1], m[:, ::-1]
            art.stamp(g, (ink, m), round(wx - late * (1 if way == "south" else -1)), round(wy))
    for a, b, text, tip, box in ((stop + .1, stop + 1.3, "HONK!", 330, 372), (stop + 1.5, stop + 2.9, "Moof!", 40, 96)):
        if a < t < b:
            tip, box = (tip + 36, box + 20) if way == "north" else (W - tip - 20, W - box - 20)
            with pen(g) as d:
                d.rounded_rectangle((box - 48, 46, box + 48, 78), 10, 1, 0, 2)
                d.polygon([(box - 8, 77), (box + 8, 77), (tip, 92)], 1); d.line([(box - 8, 78), (tip, 92), (box + 8, 78)], 0, 2)
                words(d, box, 62 - font(24, "New York").line // 2, text, font(24, "New York"), 0, .5)
    f[TOP:LINE, LEFT:RIGHT] = g[TOP:LINE, LEFT:RIGHT]


# -- the application -----------------------------------------------------------------


class Trailways:
    name, title, fps = "trailways", "Trailways", FPS
    uses = needs = "trailways",
    seconds, frames = 2 * EACH, FPS * 2 * EACH
    box, enter = (1, 21, 510, 320), "zoom"
    loading = "Waking the driver\u2026", pic("~", 2)
    nothing = "the timetable has run out."
    story = True

    def __init__(self, sample=False, when=None):
        self.d, self.as_of, _ = feeds.facts("trailways", sample, when)
        self.when, self.din = when, effects.Din()
        self.rider, self.walker = cryptids.Somebody(6), cryptids.Somebody(6, (*cryptids.WOODS, "tsuchinoko"))
        if not any(self._next(w) for w in END):
            raise feeds.Nothing
        self.picks = [(w, b) for w in END for b in self._next(w)[:AHEAD]]

    def _now(self):
        return (self.when or dt.datetime.now()).timestamp()

    def _next(self, way):
        return [b for b in self.d[way] if b["leaves"] > self._now()]

    def _times(self, way):
        """The next ones, one for each time. When two leave together, it's the one that goes all the way to the village."""
        best = {}
        for b in self._next(way):
            if b["leaves"] not in best or b["stops"][-1 if way == "north" else 0]["name"] == "New Paltz":
                best[b["leaves"]] = b
        return list(best.values())

    @staticmethod
    def _clock(t, half=True):
        return dt.datetime.fromtimestamp(t).strftime("%-I:%M %p" if half else "%-I:%M")

    def _day(self, t):
        a, b = dt.datetime.fromtimestamp(t).date(), dt.datetime.fromtimestamp(self._now()).date()
        return "" if a == b else "tomorrow" if (a - b).days == 1 else f"{a:%A}"

    def _window(self, way):
        f = macui.desktop(("File", "Edit", "Route", "Snacks"))
        f[macui.MENU_H:] = np.indices((H - macui.MENU_H, W)).sum(0) % 2 == 0
        f[macui.window(f, *self.box, f"Trailways to {END[way]}")] = True
        return f

    def _line(self, f, way):
        """Where the buses are by now, on the line from New York to New Paltz."""
        with pen(f) as d:
            d.line((LEFT, LINE, RIGHT, LINE), 0, 2)
            a, b, y = 98, 416, 189
            words(d, 76, y - 6, "New York", font(12), 0, 1); words(d, 436, y - 6, "New Paltz", font(12), 0)
            d.line((a, y, b, y), 0, 2)
            for x in (a, b):
                d.ellipse((x - 4, y - 4, x + 4, y + 4), 1, 0, 2)
            for w in END:
                for bus in self.d[w]:
                    q = (self._now() - bus["leaves"]) / max(bus["arrives"] - bus["leaves"], 1)
                    if 0 <= q <= 1:
                        x = a + (b - a) * (q if w == "north" else 1 - q)
                        d.rectangle((x - 11, y - 8, x + 11, y + 2), 0 if w == way else 1, 0)
                        for k in (-7, -1, 5):
                            d.rectangle((x + k, y - 5, x + k + 3, y - 2), int(w == way))
                        for k in (-6, 6):
                            d.ellipse((x + k - 2, y + 1, x + k + 2, y + 5), 0)
            d.line((LEFT, 202, RIGHT, 202), 0)

    def _cartoon(self, f, way, t):
        cartoon(f, way, t, self.rider.now(t), self.walker.now(t))
        self.din.follow(way, t, [(STOP + .1, "Bus Horn")])

    def _board(self, way, t):
        f = self._window(way)
        self._cartoon(f, way, t)
        self._line(f, way)
        buses = self._times(way)
        with pen(f) as d:
            if not buses:
                words(d, 256, 240, "No more buses for now", font(24, "New York"), 0, .5)
                return f
            b = buses[0]
            left, day = int((b["leaves"] - self._now()) // 60), self._day(b["leaves"])
            words(d, 16, 204, self._clock(b["leaves"]), font(48, "New York"), 0)
            late = soon(left) or day
            large(d, 496, 212, late, 216, (36, 24, 18), 0, 1)
            words(d, 16, 258, quip(left, way), font(24, "New York"), 0)
            d.line((16, 292, 496, 292), 0)
            then = [b2 for b2 in buses[1:] if self._day(b2["leaves"]) == day][:4]
            text = "Then " + ", ".join(self._clock(b2["leaves"], False) for b2 in then) if then else f"The last one {day or 'today'}. In at {self._clock(b['arrives'])}"
            large(d, 16, 300, text, 480, (24, 18), 0)
        return f

    def frame(self, i):
        k, t = divmod(i / FPS, EACH)
        return self._board(("north", "south")[int(k) % 2], t)

    # -- by hand: through the timetable, and a ticket for each -----------------------------

    def stops(self):
        return len(self.picks)

    def first_stop(self, i):
        way = ("north", "south")[int(i / FPS / EACH) % 2]
        return next((k for k, (w, b) in enumerate(self.picks) if w == way and b["leaves"] > self._now()), 0)

    def pick(self, n, opened, t, age):
        way, bus = self.picks[n]
        if opened:
            return self._ticket(way, bus, n)
        f = self._window(way)
        self._cartoon(f, way, t % EACH)
        self._line(f, way)
        rows = [k for k, (w, _) in enumerate(self.picks) if w == way]
        at = rows.index(n)
        top = min(max(at - 1, 0), max(len(rows) - 4, 0))
        for k, m in enumerate(rows[top:top + 4]):
            b, y = self.picks[m][1], 204 + k * 33
            with pen(f) as d:
                face = font(24, "New York")
                words(d, 142, y + 3, self._clock(b["leaves"]), face, 0, 1)
                words(d, 164, y + 3, f"in at {self._clock(b['arrives'])}", face, 0)
                words(d, 484, y + 8, self._day(b["leaves"])[:3].capitalize().replace("Tom", "Tomorrow"), font(12), 0, 1)
            if m == n:
                f[y:y + 32, LEFT:491] ^= True
        macui.scroll_bar_down(f, 492, 203, 136, at / max(len(rows) - 1, 1))
        return f

    def _ticket(self, way, bus, n):
        """A ticket, with each stop on it, and who you'll be sitting next to."""
        f = np.ones((H, W), bool)
        fill(f, np.ones((H, W), bool), .5)
        cut = shape([(20, 12), (492, 330)], "rectangle")
        for y in range(18, 330, 16):                        # its edges are torn along the holes
            for x in (20, 492):
                cut &= ~shape([(x - 5, y - 5), (x + 5, y + 5)], "ellipse")
        f[np.roll(cut, (5, 5), (0, 1))] = False
        fill(f, cut, 1, 0)
        with pen(f) as d:
            d.rectangle((34, 22, 478, 56), 0)
            words(d, 44, 25, f"To {END[way]}", font(24, "New York"), 1)
            words(d, 468, 28, f"Bus {bus['bus']}", font(18, "New York"), 1, 1)
            many = bus["stops"]
            step = min(34, 168 // len(many))
            size = 24 if step >= 33 else 18
            for k, s in enumerate(many):
                y = 64 + k * step
                d.ellipse((42, y + step // 2 - 6, 52, y + step // 2 + 4), 0 if k in (0, len(many) - 1) else 1, 0, 2)
                if k:
                    d.line((47, y - step // 2 + 5, 47, y + step // 2 - 6), 0, 2)
                words(d, 170, y, self._clock(s["at"]), font(size, "New York"), 0, 1)
                words(d, 186, y, s["name"], font(size, "New York"), 0)
            d.line((34, 244, 478, 244), 0, 2)
            day = self._day(bus["leaves"]) or "today"
            left = (bus["arrives"] - bus["leaves"]) // 60
            large(d, 44, 250, f"{day.capitalize()}. {left // 60} h {left % 60:02d} min on the road", 424, (24, 18), 0)
            large(d, 44, 288, "Seat: " + SEATS[(n * 5 + len(bus["bus"])) % len(SEATS)], 424, (24, 18, 14), 0)
        return f
