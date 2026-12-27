"""Etch A Mac: the red toy with two knobs and a gray screen, on a Macintosh, which has two knobs and a gray screen.

By itself it draws pictures, each in a single line, as the toy has to: "hello" as the first Macintosh wrote it, Susan Kare's icons, New York.
Opened by hand, it's yours, and here both knobs belong to the app: the left one draws across and the right one up and down. The left one's
button quits, and the right one's shakes it. That's the only app where the left knob isn't for picking apps (Andy, December 26, 2026), and only
while somebody's drawing. What they drew stays on it until it's shaken, or the server restarts."""
import functools
import math
import random
import time

import numpy as np
from PIL import Image, ImageDraw

import art
import cryptids
import icons
import prefs
from paint import black, pen, shape, words
from screen import H, W, bayer, font

FPS = 30
X, Y, WIDE, HIGH = 38, 22, 436, 238                         # the gray screen
EDGE = 7                                                    # the line stays this far inside it
KNOBS, ROUND = ((50, 301), (462, 301)), 33                  # their middles, and how big they are
FAST, LOOK, SHAKE = 270, 4.5, 1.5                           # dots a second when it draws by itself, and seconds to look at the picture, and to shake
TURNS = 1                                                   # degrees that a knob on the screen turns for each dot
YOURS = "yours"
VISITS = 5                                                  # one time in so many, somebody looks in
MINE = 120                                                  # seconds after the last touch that it's still somebody's
LINES = {"Fine": 1, "Medium": 3, "Bold": 5}
CLICKS = {"A little": 2, "Some": 4, "A lot": 8}             # dots for each click of a knob


# -- pictures in one line ---------------------------------------------------------------

def smooth(points, each=10):
    """A curve through all the points."""
    p = [points[0], *points, points[-1]]
    out = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for k in range(each):
            t = k / each
            out.append(tuple(.5 * (2 * q + (r - o) * t + (2 * o - 5 * q + 4 * r - s) * t * t + (3 * q - o - 3 * r + s) * t ** 3) for o, q, r, s in zip(a, b, c, d)))
    return out + [points[-1]]


def hello():
    """As it was written on the first Macintosh, in January of 1984."""
    at = [(0, 70), (12, 62), (30, 36), (41, 8), (36, -8), (27, 2), (24, 34), (21, 78), (24, 60), (36, 42), (47, 46), (47, 64), (52, 77), (64, 72),     # h
          (80, 58), (90, 46), (82, 38), (72, 50), (73, 70), (86, 78), (102, 68),                      # e
          (118, 40), (127, 8), (121, -8), (112, 6), (109, 44), (114, 74), (126, 74),                  # l
          (143, 44), (153, 8), (147, -8), (138, 6), (135, 44), (140, 74), (152, 76),                  # l
          (164, 60), (178, 42), (170, 40), (161, 56), (166, 76), (182, 76), (191, 58), (184, 42), (176, 44), (184, 56), (202, 54), (220, 42)]        # o
    return [(20 + x * 1.8, 58 + y * 1.55) for x, y in smooth(at)]


def macintosh():
    """The one in the advertisements, with "hello" on it."""
    l, t, r, b = 118, 8, 318, 200                           # its front
    x0, y0, x1, y1 = l + 20, t + 18, r - 20, t + 122        # its screen
    word = hello()
    left, right = word[0][0], word[-1][0]
    k = (x1 - x0) / (right - left)
    word = [(x0 + (x - left) * k, (y0 + y1) / 2 + (y - 113) * k * 1.25) for x, y in word]
    c = 6
    return [(l + 10, b), (l + 10, b + 28), (r - 10, b + 28), (r - 10, b), (r - c, b), (r, b - c),
            (r, b - 38), (r - 74, b - 38), (r - 74, b - 32), (r - 18, b - 32), (r - 18, b - 38), (r, b - 38),       # the floppy drive
            (r, t + c), (r - c, t), (l + c, t), (l, t + c), (l, word[0][1]), word[0],
            (x0, y1 - c), (x0 + c, y1), (x1 - c, y1), (x1, y1 - c), (x1, y0 + c), (x1 - c, y0), (x0 + c, y0), (x0, y0 + c), *word, (x1, word[-1][1]), (r, word[-1][1]), (r, b - c), (r - c, b),
            (l + c, b), (l, b - c), (l, t + c)]


def skyline():
    """Downtown to midtown, and a bridge. It's all corners, which is what this toy does best."""
    base, out = 204, [(8, 204)]

    def tower(x, w, h, *steps):
        """steps: how far in, and how much higher, for each."""
        l, r, y = x, x + w, base - h
        left, right = [(l, base), (l, y)], [(r, y), (r, base)]
        for inward, up in steps:
            l, r = l + inward, r - inward
            left.append((l, y)); right.insert(0, (r, y))
            y -= up
            left.append((l, y)); right.insert(0, (r, y))
        out.extend(left + right)
    tower(14, 20, 46); tower(38, 26, 88, (5, 14)); tower(68, 18, 60)
    tower(90, 32, 118, (5, 16), (4, 14), (6, 26)); tower(126, 22, 70); tower(152, 18, 96, (4, 8))
    tower(174, 44, 92, (6, 34), (6, 26), (6, 12), (3, 34))  # the Empire State Building
    tower(222, 20, 74); tower(246, 28, 104, (4, 20), (4, 14), (4, 10), (2, 24))
    tower(280, 22, 62)
    out += [(312, base), (312, 190), (336, 190), (336, 126), (344, 126), (344, 190)]          # the bridge
    out += [(344, 128)] + [(344 + k, 128 + 50 * (1 - ((k - 34) / 34) ** 2)) for k in range(0, 69, 4)]
    out += [(412, 190), (412, 126), (420, 126), (420, 190), (412, 190), (344, 190)]
    for x in range(352, 412, 8):
        out += [(x, 190), (x, 128 + 50 * (1 - ((x - 378) / 34) ** 2)), (x, 190)]
    return out + [(430, 190), (430, base), (8, base)]


def spiral():
    """What everybody draws first."""
    out, l, t, r, b = [(20, 16)], 20, 16, 402, 208
    while r - l > 16 and b - t > 16:
        out += [(r, t), (r, b), (l, b), (l, t + 14)]
        l, t, r, b = l + 14, t + 14, r - 14, b - 14
        out.append((l, t))
    return out


def round_and_round(x, y, times=1, n=1400):
    """Two sines, as on an oscilloscope."""
    return [(WIDE / 2 + 195 * math.sin(x * a), HIGH / 2 + 104 * math.sin(y * a + .15)) for a in (2 * math.pi * times * k / n for k in range(n + 1))]


def flower():
    """What somebody who's very good at it draws."""
    turn = [2 * math.pi * 3 * k / 1500 for k in range(1501)]
    return [(WIDE / 2 + 1.5 * 104 * math.cos(5 * a / 3) * math.cos(a), HIGH / 2 + 104 * math.cos(5 * a / 3) * math.sin(a)) for a in turn]


def walk(ink):
    """One line over every black dot of a small picture, back over itself where it has to be. [(x, y)], in its dots.

    What isn't joined to the rest gets joined, by the shortest way."""
    dots = [tuple(p) for p in np.argwhere(ink)]
    beside, group = {p: [] for p in dots}, {}
    for p in dots:                                          # which are joined
        if p in group:
            continue
        group[p], todo = p, [p]
        while todo:
            y, x = todo.pop()
            for q in ((y, x + 1), (y + 1, x), (y, x - 1), (y - 1, x), (y + 1, x + 1), (y + 1, x - 1), (y - 1, x + 1), (y - 1, x - 1)):
                if q in beside:
                    beside[y, x].append(q)
                    if q not in group:
                        group[q] = p
                        todo.append(q)
    first = group[dots[0]]
    here, rest = [p for p in dots if group[p] == first], [p for p in dots if group[p] != first]
    while rest:
        a, b = np.array(here), np.array(rest)
        far = ((a[:, None] - b[None]) ** 2).sum(2)
        m, n = np.unravel_index(far.argmin(), far.shape)
        p, q = here[m], rest[n]
        beside[p].append(q); beside[q].append(p)
        here += [r for r in rest if group[r] == group[q]]
        rest = [r for r in rest if group[r] != group[q]]
    start = max(dots, key=lambda p: (p[0], -p[1]))          # from the bottom left
    seen, path, trail = {start}, [start], [start]
    last, new = 1, False                                    # new: it's just come here, and not back
    while trail:
        p = trail[-1]
        came = (p[0] - trail[-2][0], p[1] - trail[-2][1]) if len(trail) > 1 else (0, 1)
        on = [q for q in beside[p] if q not in seen]
        if on:                                              # straight on if it can
            q = min(on, key=lambda q: (abs(q[0] - p[0] - came[0]) + abs(q[1] - p[1] - came[1]), abs(q[0] - p[0]) + abs(q[1] - p[1])))
            seen.add(q); trail.append(q); path.append(q)
            last, new = len(path), True
        else:
            round_ = [q for q in beside[p] if q not in trail[-4:]] if new else []
            if round_:                                      # it's come round to where it's been, so close the loop
                path += [min(round_, key=lambda q: abs(q[0] - p[0]) + abs(q[1] - p[1])), p]
                last = len(path)
            new = False
            trail.pop()
            if trail:
                path.append(trail[-1])
    return [(x, y) for y, x in path[:last]]                 # it needn't go back at the end


def kare(pic, whole=True):
    """An icon, or a picture from Cairo, as large as fits. whole: every dot of it the same size."""
    ink, mask = pic
    line = mask & ~ink
    line = line[np.ix_(line.any(1), line.any(0))]
    h, w = line.shape
    k = min((HIGH - 26) / h, (WIDE - 40) / w, 11)
    k = int(k) if whole else k
    x, y = (WIDE - w * k) / 2, (HIGH - h * k) / 2
    return [(x + (a + .5) * k, y + (b + .5) * k) for a, b in walk(line)], k


PICTURES = {"hello": hello, "New York": skyline, "a spiral": spiral, "a flower": flower, "an oscilloscope": lambda: round_and_round(5, 4), "a Macintosh": macintosh,
            "the trash": lambda: kare(art.original("trash"))}
# Susan Kare's, from Cairo: the ones that a line does justice to.
CAIRO = {"z": "the dogcow", "#": "a leaf", "$": "a pear", "%": "a house", "&": "a clef", "*": "a cactus", "1": "a palm", "4": "a bottle", "6": "a glass", "7": "the moon", ":": "a pineapple",
         "<": "a watch", "?": "a bulb", "@": "the sun", "B": "a strawberry", "D": "a television", "H": "a caboose", "J": "an engine", "S": "a letter", "U": "a falcon", "O": "the eye of Horus",
         "V": "an ankh", "_": "a suitcase", "b": "glasses", "g": "Saturn", "i": "a brush", "p": "a hand", "t": "an anchor", "u": "a firecracker", "v": "a mitten", "~": "a duck"}
PORTRAITS = {who: functools.partial(lambda w: kare(cryptids.line(w), False), who) for who in cryptids.WHO}           # by themselves
PICTURES.update({name: functools.partial(lambda c: kare(art.cairo(c)), char) for char, name in CAIRO.items()})


@functools.lru_cache(4)
def drawing(name):
    """(every place the pen is, in even steps, and how wide the line is)"""
    path, wide = (PICTURES.get(name) or PORTRAITS[name])(), 3
    if isinstance(path, tuple):
        path, k = path
        wide = 3 if k < 7 else 5                            # odd, so there's a middle
    p = np.array(path, float)
    p = np.clip(p, EDGE, (WIDE - EDGE, HIGH - EDGE))
    along = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
    step = max(along[-1] / (FPS * 15), FAST / FPS)          # a long one is drawn faster: 15 seconds at most
    at = np.arange(0, along[-1] + step, step)
    keep = np.union1d(at.clip(0, along[-1]), along)         # the corners too, or they'd be cut off
    return np.stack([np.interp(keep, along, p[:, 0]), np.interp(keep, along, p[:, 1])], 1), np.searchsorted(keep, at.clip(0, along[-1])), wide


# -- the toy -----------------------------------------------------------------------------

class Sheet:
    """What's drawn, and where the pen is."""

    def __init__(self, at=(WIDE / 2, HIGH / 2)):
        self.im, self.at = Image.new("1", (WIDE, HIGH), 0), at

    def to(self, x, y, wide, mirrors=False):
        d, (a, b) = ImageDraw.Draw(self.im), self.at
        for fx, fy in ((0, 0), (1, 0), (0, 1), (1, 1)) if mirrors else ((0, 0),):
            p, q = [(WIDE - 1 - u if fx else u, HIGH - 1 - v if fy else v) for u, v in ((a, b), (x, y))]
            p, q = [(int(u + .5), int(v + .5)) for u, v in (p, q)]          # round() goes to the even one, which is ragged
            d.line((*p, *q), 1, wide)
            if wide > 2:
                r = wide // 2
                for u, v in (p, q):
                    d.ellipse((u - r, v - r, u + r, v + r), 1)
        self.at = x, y

    def dots(self):
        return np.array(self.im)


@functools.lru_cache(None)
def _toy():
    """Without its knobs, or anything on it."""
    gray = np.full((H, W), .42)
    f = bayer(gray) & shape((0, 0, W - 1, H - 1), "rounded_rectangle", 20)
    with pen(f) as d:
        d.rounded_rectangle((0, 0, W - 1, H - 1), 20, None, 0, 2)
        d.rounded_rectangle((3, 3, W - 4, H - 4), 18, None, 1, 2)                       # the light on its edge
        d.rounded_rectangle((X - 9, Y - 9, X + WIDE + 8, Y + HIGH + 8), 18, 1, 0, 2)    # the bezel
        d.rounded_rectangle((X - 1, Y - 1, X + WIDE, Y + HIGH), 11, 1, 0, 2)
    inside = shape((X + 1, Y + 1, X + WIDE - 2, Y + HIGH - 2), "rounded_rectangle", 10)
    shade = np.zeros((H, W), bool)                          # the glass is a little way down
    shade[Y:Y + 5], shade[:, X:X + 5] = True, True
    f[inside & shade & ~bayer(np.full((H, W), .5))] = False
    return f, inside


@functools.lru_cache(None)
def _logo():
    name, f = Image.new("1", (W, 60), 0), font(36, "New York", "bold")
    d = ImageDraw.Draw(name)
    d.fontmode = "1"
    words(d, W // 2, 4, "Etch A Mac", f, 1, .5)
    return np.array(name)


def _outlined(f, g, y):
    """White words with a black edge and a shadow, the way a Mac's Outline and Shadow did them."""
    part = f[y:y + len(g)]
    p = np.pad(g, 2)
    near = np.zeros_like(g)
    for dy in range(-1, 4):
        for dx in range(-1, 4):
            near |= np.roll(p, (dy, dx), (0, 1))[2:-2, 2:-2]
    part[near], part[g] = False, True


def _knob(d, x, y, angle):
    d.ellipse((x - ROUND + 3, y - ROUND + 5, x + ROUND + 3, y + ROUND + 5), 0)         # its shadow
    d.ellipse((x - ROUND, y - ROUND, x + ROUND, y + ROUND), 1, 0, 2)
    for k in range(20):                                     # a rib for each click
        a = math.radians(angle + k * 18)
        c, s = math.sin(a), -math.cos(a)
        d.line((x + c * (ROUND - 8), y + s * (ROUND - 8), x + c * (ROUND - 2), y + s * (ROUND - 2)), 0, 2)
    r = ROUND - 10
    d.ellipse((x - r, y - r, x + r, y + r), 1, 0, 2)
    a = math.radians(angle)
    c, s = math.sin(a), -math.cos(a)
    d.ellipse((x + c * 13 - 4, y + s * 13 - 4, x + c * 13 + 4, y + s * 13 + 4), 0)      # so it can be seen turning


def _button(d, x, y, label, pressed=False):
    """A Macintosh's own, for a knob that can be pressed."""
    w = font(18, "New York", "bold").getlength(label) + 24
    x = x if x < W / 2 else x - w
    d.rounded_rectangle((x, y, x + w, y + 30), 10, 0 if pressed else 1, 0, 2)
    words(d, x + w / 2, y + 3, label, font(18, "New York", "bold"), int(pressed), .5)


def toy(dots, at, turned, mine=False, cursor=False, pressed=""):
    """mine: somebody's drawing, so it says what the buttons do. pressed: which of them is."""
    f, inside = _toy()
    f = f.copy()
    f[Y:Y + HIGH, X:X + WIDE][dots & inside[Y:Y + HIGH, X:X + WIDE]] = False
    with pen(f) as d:
        for (x, y), a in zip(KNOBS, turned):
            _knob(d, x, y, a)
        if mine:
            _button(d, 96, 286, "Quit", pressed == "Quit"); _button(d, W - 96, 286, "Shake", pressed == "Shake")
        if cursor:
            x, y = X + round(at[0]), Y + round(at[1])
            d.ellipse((x - 6, y - 6, x + 6, y + 6), None, 1, 3); d.ellipse((x - 6, y - 6, x + 6, y + 6), None, 0, 1); d.ellipse((x - 1, y - 1, x + 1, y + 1), 0)
    if mine:
        with pen(f) as d:
            _small(d)
    else:
        _outlined(f, _logo(), 280)
    return f


def _small(d):
    f = font(18, "New York", "bold")
    w = f.getlength("Etch A Mac")
    x = (96 + 24 + font(18, "New York", "bold").getlength("Quit") + W - 96 - 24 - font(18, "New York", "bold").getlength("Shake")) / 2
    d.rectangle((x - w / 2 - 8, 288, x + w / 2 + 8, 314), 0)
    words(d, x, 289, "Etch A Mac", f, 1, .5)


def shaken(dots, at, turned, t, mine=False, seed=0):
    """The toy, shaken for t seconds. The line comes apart, and what it was made of falls."""
    y, x = np.nonzero(dots)
    rng = np.random.default_rng(seed)
    go, up, gone = rng.normal(0, 150, len(x)), rng.normal(-60, 130, len(x)), rng.uniform(.35, SHAKE - .25, len(x))
    late = np.maximum(t - rng.uniform(0, .25, len(x)), 0)
    nx, ny = x + go * late, y + up * late + 420 * late ** 2
    nx, ny = np.abs(nx), np.abs(ny)                         # it bounces off the sides
    nx, ny = np.where(nx > WIDE - 1, 2 * (WIDE - 1) - nx, nx), np.where(ny > HIGH - 1, HIGH - 1 - (ny - HIGH + 1) * .3, ny)
    ok = (t < gone) & (nx >= 0) & (ny >= 0)
    left = np.zeros((HIGH, WIDE), bool)
    left[ny[ok].astype(int), nx[ok].astype(int)] = True
    f = toy(left, at, turned, mine, pressed="Shake" if t < .3 else "")
    much = max(1 - t / (SHAKE - .2), 0)
    dx, dy = round(17 * much * math.sin(t * 34)), round(9 * much * math.sin(t * 27 + 1))
    out = black()
    out[max(dy, 0):H + min(dy, 0), max(dx, 0):W + min(dx, 0)] = f[max(-dy, 0):H - max(dy, 0), max(-dx, 0):W - max(dx, 0)]
    return out


# -- the app -----------------------------------------------------------------------------

class Etch:
    name, fps = "etch", FPS
    box, enter, title = None, "iris", "Etch A Mac"
    loading = "Smoothing the powder\u2026", art.bigger(icons.ETCH)
    hands, long_for = MINE, MINE
    deck = []                                               # what it hasn't drawn yet, shuffled
    sheet, touched, theirs = None, 0, False                 # what's on it when it's in somebody's hands, when they last touched it, and whether they've drawn any of it

    def __init__(self, sample=False, when=None):
        self.both = False                                   # is it somebody's? Then both knobs are for drawing (show.py)
        self.shook = self.writing = None                    # when the shaking began, with what was on it; and when "hello" did
        self.goal, self.ticked, self.cached = None, 0, (None, 0, None)
        self.on = None                                      # the sheet that's to be seen, when it draws by itself
        self.leaving = False
        self.begin()

    # -- by itself ----------------------------------------------------------------

    def begin(self):
        """Two other pictures each time. But first what somebody drew, if they did: it's up on the refrigerator."""
        names = [YOURS] if Etch.theirs else []
        self.leaving = False
        while len(names) < 2:
            if not Etch.deck:
                Etch.deck = random.sample(list(PICTURES), len(PICTURES))
            name = Etch.deck.pop()
            if name not in names:
                names.append(name)
        if not cryptids.hiding and random.randrange(VISITS) == 0:
            names[-1] = cryptids.deal()                     # it looks in, sees nobody's drawing, and draws itself
        self.show(names)

    def show(self, names):
        self.names = names
        self.lasts = [(2 * FPS * LOOK if n == YOURS else len(drawing(n)[1]) + FPS * LOOK) + FPS * SHAKE + self._looks(n) for n in names]
        self.lasts = [round(n) for n in self.lasts]
        self.frames = sum(self.lasts)
        self.seconds = self.frames / FPS

    @staticmethod
    def _looks(name):
        """How many frames somebody looks in for, before that picture."""
        return round(FPS * (cryptids.PEEK + .4)) if name in PORTRAITS else 0

    def _drawn(self, name, k):
        """The sheet after k steps of that picture."""
        path, steps, wide = drawing(name)
        was, done, sheet = self.cached
        if was != name or done > k:
            done, sheet = 0, Sheet(tuple(path[0]))
        for n in range(steps[min(done, len(steps) - 1)], steps[min(k, len(steps) - 1)]):
            sheet.to(*path[n + 1], wide)
        self.cached = name, k, sheet
        return sheet

    @staticmethod
    def _turned(at):
        return at[0] * TURNS, -at[1] * TURNS                # clockwise is to the right, and up

    def frame(self, i):
        if self.both:
            return self._mine(time.time())
        k = i % self.frames
        for name, long in zip(self.names, self.lasts):
            if k < long:
                break
            k -= long
        if name == YOURS:
            sheet, steps = Etch.sheet, 0
        else:
            wait = self._looks(name)
            sheet, steps = self._drawn(name, max(k - wait, 0)), len(drawing(name)[1]) + wait
        t = (k - long) / FPS + SHAKE
        self.on = sheet if t < 0 else Sheet(sheet.at)
        if t >= 0:
            return shaken(sheet.dots(), sheet.at, self._turned(sheet.at), t, seed=i // long)
        f = toy(sheet.dots(), sheet.at, self._turned(sheet.at), cursor=k < steps)
        if name in PORTRAITS and k < self._looks(name):
            cryptids.peek(f, name, k / FPS, times=4, foot=H + 60)
        return f

    # -- by hand --------------------------------------------------------------------

    def hands_on(self, by_hand):
        """Somebody opened it, or it's come round by itself. If it's theirs already, it stays that for a while."""
        now, self.leaving = time.time(), False
        if by_hand and not self.both:
            self.both, self.goal = True, None
            if not Etch.sheet:                              # nothing on it yet, so it says hello
                self.writing, Etch.sheet = now, Sheet(tuple(drawing("hello")[0][0]))
                self.cached = None, 0, None
            Etch.touched = now
        elif not by_hand and now - Etch.touched > MINE:
            self.both, self.shook, self.writing = False, None, None

    def _take(self):
        """A hand on a knob. What's being drawn stops where it is, and goes on from there."""
        now = time.time()
        if not self.both:                                   # what's to be seen is what they get
            Etch.sheet, self.both, self.goal = self.on or Etch.sheet or Sheet(), True, None
        self.leaving = False
        self.writing, self.cached = None, (None, 0, None)   # that sheet's theirs now
        self.goal = self.goal or Etch.sheet.at
        Etch.touched = now

    def _move(self, dx, dy):
        self._take()
        Etch.theirs = True
        step = CLICKS[self._set("click")]
        (x, y), edge = self.goal, EDGE
        self.goal = min(max(x + dx * step, edge), WIDE - 1 - edge), min(max(y + dy * step, edge), HIGH - 1 - edge)

    def turned_left(self, way):
        self._move(way, 0)

    def turned(self, way):
        self._move(0, -way)                                 # clockwise is up

    def pressed(self):
        """Shake it. The pen stays where it was, as it does in a real one."""
        self._take()
        Etch.theirs = False
        self.shook = time.time(), Etch.sheet.dots(), int(time.time())
        Etch.sheet = Sheet(Etch.sheet.at)
        self.goal = Etch.sheet.at

    def quit(self):
        """The other knob's button. The toy's nobody's again, but what they drew stays on it."""
        self.leaving, Etch.touched = True, 0

    def _mine(self, now):
        s, past, self.ticked = Etch.sheet, min(now - self.ticked, .2), now
        if self.writing:
            path, steps, wide = drawing("hello")
            k = min(int((now - self.writing) * FPS), len(steps) - 1)
            s = Etch.sheet = self._drawn("hello", k)
            if k == len(steps) - 1:
                self.writing, self.cached = None, (None, 0, None)
        if self.shook:
            began, dots, seed = self.shook
            if now - began < SHAKE:
                return shaken(dots, s.at, self._turned(s.at), now - began, True, seed)
            self.shook = None
        moving = self.writing is not None
        if self.goal and self.goal != s.at:                 # the pen's a little behind, so both knobs at once make a slope, not a staircase
            (x, y), (a, b) = s.at, self.goal
            near = 1 - math.exp(-past / .05)
            to = self.goal if math.hypot(a - x, b - y) < .8 else (x + (a - x) * near, y + (b - y) * near)
            s.to(*to, LINES[self._set("line")], self._set("mirrors"))
            moving = True
        return toy(s.dots(), s.at, self._turned(s.at), True, moving or now % 1 < .6, "Quit" if self.leaving else "")

    # -- what can be chosen (prefs.py) ------------------------------------------------

    def settings(self):
        return [prefs.Menu("line", "Line", list(LINES), "Medium"), prefs.Menu("click", "Each click", list(CLICKS), "Some"), prefs.Check("mirrors", "Brush Mirrors", False)]

    def _set(self, key):
        return next(r for r in self.settings() if r.key == key).now(self.name)

    def chosen(self):
        """They're looked up at every click, so there's nothing to do."""
