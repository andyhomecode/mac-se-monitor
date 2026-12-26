"""The Magic 8 Ball. Nobody asked it anything. It has an opinion anyway, and it's always somebody else in there: a diner waitress, a house cat, a telegram.

Any turn or press of the right knob shakes it again. Holding the knob brings up who's in it, and whether it's to say yes, no, or neither.
What they all say is in the data service, in data/magic8.txt."""
import random
import re

import numpy as np

import art
import feeds
import icons
import prefs
from paint import black, pen, plain, shape, words
from screen import H, W, bayer, font

FPS, SECONDS = 15, 16
SHAKE, TURN = 3 * FPS, 10                                   # frames of shaking, then of turning it over
R, CX, CY = 158, 256, 171
TALL, TOP = 226, CY - 88                                    # the triangle, from its top to its tip, and where that is
CLOSER, WAIT, ZOOM = 1.95, 34, 12                           # an answer too long to read from there comes that much closer, after so many frames, in so many
EVERYBODY = "Everybody"                                     # in turn
TONES = "positive", "uncertain", "negative"


def spoken(text):
    """[[(word, is it something they do?)]] for each line it has to be on. *Between stars* is something they do. A " / " starts a new line."""
    out, doing = [], False
    for line in plain(text).split(" / "):
        row = []
        for word in line.split():
            doing ^= word.lstrip("(\u201c").startswith("*")
            row.append((word.replace("*", ""), doing))
            doing ^= word.rstrip(".,!?)\u201d").endswith("*") and len(word) > 1
        out.append(row)
    return out


def in_triangle(lines, f, tall, top=8, foot=1e9):
    """The words broken to fit a triangle that points down: each line narrower than the last, and none below foot. None if they won't."""
    out, y = [], top
    for todo in lines:
        todo = list(todo)
        while todo:
            room = (tall - y - f.line) * 1.1547 - 4         # how wide it is at the bottom of this line
            row = []
            while todo and f.getlength(" ".join(w for w, _ in row + todo[:1])) <= room:
                row.append(todo.pop(0))
            if not row or y + f.line > foot:
                return None
            out.append(row)
            y += f.line
    return out


def say(f, row, x, y, type):
    """One line in black, centred on x. What they do leans."""
    x -= int(type.getlength(" ".join(w for w, _ in row))) // 2
    while row:
        many = next((k for k, w in enumerate(row) if w[1] != row[0][1]), len(row))
        run = " ".join(w for w, _ in row[:many])
        g = black()
        with pen(g) as d:
            words(d, x, y, run, type)
        if row[0][1]:
            for k in range(type.line):
                if 0 <= y + k < H:
                    g[y + k] = np.roll(g[y + k], (type.line * 3 // 4 - k) // 4)
        f &= ~g
        x += int(type.getlength(run + " "))
        row = row[many:]


class Magic8:
    name, fps, seconds, frames = "magic8", FPS, SECONDS, FPS * SECONDS
    short_for, long_for, stays = 13, 24, True
    resets = True                                           # the knob shakes it: begin(), and from the first frame
    uses = needs = "magic8",
    box, enter, title = None, "iris", "Magic 8"
    loading = "Consulting the ball\u2026", art.bigger(icons.EIGHT)
    lately = []                                             # what it's said, so it doesn't say it again right away

    def __init__(self, sample=False, when=None):
        d, _, _ = feeds.facts("magic8", sample)
        self.voices = {v["name"]: v for v in d.get("voices") or [dict(name="The Original", positive=[d["answer"]], uncertain=[], negative=[])]}
        gy, gx = np.mgrid[0:H, 0:W]
        away = np.hypot(gx - CX, gy - CY)
        shine = np.clip(1 - np.hypot(gx - CX + 70, gy - CY + 86) / 90, 0, 1) * .7
        rim = np.clip((away - 120) / 38, 0, 1) ** 3 * .45
        self.ball = np.where(away < R, bayer(np.clip(shine + rim, 0, .8)), False) | (abs(away - R) < 1.2)
        self.front = self.ball.copy()
        disc = away < 74
        self.front[disc] = True
        with pen(self.front) as p:
            big = font(72, "New York", "bold")
            words(p, CX, CY - 46, "8", big, 0, .5)
        self.window = away < 144
        self.begin()

    # -- who's in it, and what they say ----------------------------------------------

    def settings(self):
        return [prefs.Menu("who", "", [EVERYBODY, *self.voices], EVERYBODY), *(prefs.Check(t, t.capitalize(), group="tone") for t in TONES)]

    def begin(self):
        """Somebody else, or the same one with something else to say."""
        who, *tones = [s.now(self.name) for s in self.settings()]
        tones = [t for t, on in zip(TONES, tones) if on] or TONES
        could = [(v["name"], a) for v in (self.voices.values() if who == EVERYBODY else [self.voices[who]]) for a in [a for t in tones for a in v[t]]]
        if not could:                                       # there's nothing of the kind from them
            could = [(v["name"], a) for v in self.voices.values() for t in TONES for a in v[t]]
        fresh = [c for c in could if c not in Magic8.lately] or could
        if who == EVERYBODY:                                # everyone's as likely, however much they have to say
            name = random.choice(sorted({n for n, _ in fresh}))
            fresh = [c for c in fresh if c[0] == name]
        self.put(*random.choice(fresh))
        Magic8.lately = (Magic8.lately + [(self.who, self.said)])[-60 if who == EVERYBODY else -min(len(could) // 2, 60) or -1:]

    chosen = begin

    def put(self, who, said):
        """Get an answer ready."""
        self.who, self.said, lines = who, said, spoken(said)
        faces = [font(n, "New York") for n in (36, 24, 18)] + [font(14, "New York", "bold"), font(12), font(12, "Geneva"), font(9, "Geneva")]
        self.small = next(((f, rows) for f in faces if (rows := in_triangle(lines, f, TALL))), (faces[-1], []))
        self.near = None
        if self.small[0] is not faces[0]:                   # too small for the couch
            tall, top = TALL * CLOSER, CY + (TOP - CY) * CLOSER
            for f in [font(48, "New York"), *faces[:5]]:
                rows = in_triangle(lines, f, tall, 14, H - 6)
                if rows:
                    break
            g = black()
            with pen(g) as d:
                for r in (144, 147):
                    d.ellipse((CX - r * CLOSER, CY - r * CLOSER, CX + r * CLOSER, CY + r * CLOSER), None, 1, 2)
            half = tall * .57735
            g[shape([(CX - half, top), (CX + half, top), (CX, top + tall)])] = True
            for k, row in enumerate(rows or []):
                say(g, row, CX, round(top) + 14 + k * f.line, f)
            self.near = g
        self.label = self._name("" if who == "The Original" else who)

    @staticmethod
    def _name(who):
        """Who it is, in the corners that the ball leaves free: the left one, or some of it in the right one, as long as it's large."""
        g, todo = black(), re.sub(r"-(?=\w)", "- ", who).split()

        def corner(some, f):
            rows, left = [], list(some)
            while left:
                foot = 6 + (len(rows) + 1) * f.line
                room = CX - 14 - np.sqrt(max(R * R - (CY - min(foot, CY)) ** 2, 0))
                row = []
                while left and f.getlength(" ".join(row + left[:1])) <= room:
                    row.append(left.pop(0))
                if not row or len(rows) > 4:
                    return None
                rows.append(" ".join(row).replace("- ", "-"))
            return rows
        for size, style in ((24, "bold"), (24, ""), (18, "bold"), (14, "bold")):
            f = font(size, "New York", style)
            ways = [(corner(todo[:k], f), corner(todo[k:], f)) for k in range(len(todo), 0, -1)]
            ways = [w for w in ways if None not in w]
            if ways:
                best = ways[0] if not ways[0][1] else min(ways, key=lambda w: abs(len(w[0]) - len(w[1])))
                with pen(g) as d:
                    for rows, x, align in ((best[0], 8, 0), (best[1], W - 8, 1)):
                        for k, row in enumerate(rows):
                            words(d, x, 6 + k * f.line, row, f, 1, align)
                break
        return g

    def _answer(self, i):
        """The window, and the triangle floating up into it. Then closer, if there's a lot to read."""
        go = (i - WAIT) / ZOOM if self.near is not None else 0
        if go >= 1:
            return self.near.copy()
        f = self.ball.copy()
        f[self.window] = False
        with pen(f) as d:
            d.ellipse((CX - 144, CY - 144, CX + 144, CY + 144), None, 1); d.ellipse((CX - 147, CY - 147, CX + 147, CY + 147), None, 1)
        k = np.clip((i - 4) / 20, 0, 1)
        bob = 3 * np.sin(i / 11) * (k == 1)
        half = TALL * .57735
        top = TOP + bob
        lean = .10 * np.sin(i / 14) * (1 - k) * 4
        points = [(CX - half * 1.0, top - lean * 40), (CX + half, top + lean * 40), (CX + lean * 60, top + TALL)]
        face = shape(points) & self.window
        if k < 1:                                            # still deep in the murk
            f[face] = bayer(np.full((H, W), k * .9))[face]
        else:
            f[face] = True
            for n, row in enumerate(self.small[1]):
                say(f, row, CX, round(top) + 8 + n * self.small[0].line, self.small[0])
        if i < 90:                                           # bubbles
            with pen(f) as d:
                for n in range(7):
                    a = (i * (2 + n % 3) + n * 47) % 200
                    x, y, r = CX - 90 + n * 30 + 4 * np.sin(i / 5 + n), CY + 100 - a, 2 + n % 3
                    if np.hypot(x - CX, y - CY) < 134 and not face[int(y), int(x)]:
                        d.ellipse((x - r, y - r, x + r, y + r), 0, 1)
        if go > 0:
            k = 1 + (CLOSER - 1) * go
            f = f[np.clip(np.rint(CY + (np.arange(H) - CY) / k), 0, H - 1).astype(int)][:, np.clip(np.rint(CX + (np.arange(W) - CX) / k), 0, W - 1).astype(int)]
            return f
        return f | self.label

    def frame(self, i):
        if i < SHAKE:
            k = min(i, SHAKE - i) / SHAKE * 2
            f = np.roll(self.front, (round(14 * k * np.sin(i * 1.3)), round(46 * k * np.sin(i * 1.9))), (0, 1))
            if i > 6 and i < SHAKE - 6:
                with pen(f) as d:
                    for side in (-1, 1):
                        for n in range(3):
                            x = CX + side * (216 + n * 13)
                            d.arc((x - 40, CY - 60 + n * 8, x + 40, CY + 60 - n * 8), *((150, 210) if side < 0 else (-30, 30)), 1, 2)
            return f | self.label
        i -= SHAKE
        if i < TURN:                                         # it turns over: the 8 slides off the edge
            f = self.ball.copy()
            k = (i + 1) / TURN
            wide = 74 * np.cos(k * np.pi / 2)
            y = CY - np.sin(k * np.pi / 2) * (R - 6)
            with pen(f) as d:
                d.ellipse((CX - 74 * (1 - k * .4), y - wide, CX + 74 * (1 - k * .4), y + wide), 1)
            f[np.hypot(*np.ogrid[-CY:H - CY, -CX:W - CX]) > R + 1] = False
            return f | self.label
        return self._answer(i - TURN)
