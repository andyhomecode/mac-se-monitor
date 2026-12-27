"""Building Codes: a training course, as it came on six floppies from the head office in 1988. Inspector Ida Beam teaches it. The lessons and their drawings are in building.py, morecodes.py and citycodes.py (New York City's own).

The right knob goes from lesson to lesson, and a click gets something more out of her. There's a question every few lessons: a click begins the answer, the knob goes between the three of them,
and a click hands it in. Held down, it brings up the chapters, and a click on one its lessons, to go straight to one (Andy, December 27, 2026); held again, it goes back. By itself it gives a short course: a lesson in plumbing, one in wiring, one in building and one about New York, a question, and a certificate."""
import functools
import random
import time

import numpy as np
from PIL import Image, ImageChops, ImageDraw

import art
import building
import citycodes
import icons
import macui
import morecodes
from building import FLOOR, TOP, big, verdict
from minigames.kit import Pen, folk, head
from paint import wrapped
from screen import H, W, font

FPS, SAID, LESSON, ASK, THINK, HELLO, BYE = 15, 7, 13, 11, 5.5, 7, 7                         # seconds. SAID: until she adds something
TALK, STEP, ROOM = 34, 27, 398                              # letters a second, a line's height, and how wide they are
AWAY = 60                                                   # seconds until they've gone home
CHAPTERS = "Plumbing", "Electrical", "Building", "New York"
LESSONS = building.LESSONS + morecodes.LESSONS + citycodes.LESSONS
QUIZ = building.QUIZ + morecodes.QUIZ + citycodes.QUIZ
IDA = folk(random.Random(3), hair="hardhat", skin=.88, dye=.3, glasses=True, beard=False, shades=False)
ABOUT = (1, 1, 1, 1, 0, 1, 1, 1, 0, 0, 2, 1, 1, 1, 2, 2) + morecodes.ABOUT + (3,) * len(citycodes.QUIZ)       # which chapter each question's in
WELCOME = "I\u2019m Inspector Ida Beam. This course is mandatory. So is the hard hat."
HOW = "Turn the right knob for the next page. Hold it down to pick a lesson."
DEEP, MANY, WIDE = 38, 6, 400                               # the picker: a row's height, how many show, and how wide it is
DONE = "You\u2019re now qualified to walk into any room and frown at it."


@functools.lru_cache(512)
def rows(text):
    return tuple(wrapped(text, font(24, "New York"), ROOM))


def _course():
    """Every page: ("lesson", which) or ("quiz", which), with a question after every few lessons of a chapter."""
    out = [("title", 0)]
    for c, name in enumerate(CHAPTERS):
        some = [("lesson", k) for k, x in enumerate(LESSONS) if x[0] == name]
        asked = [("quiz", k) for k, about in enumerate(ABOUT) if about == c]
        every = len(some) / len(asked)
        for k, page in enumerate(some):
            out.append(page)
            while asked and k + 1 >= every * (sum(a == c for a in ABOUT) - len(asked) + 1) - .01:
                out.append(asked.pop(0))
    return out + [("certificate", 0)]


class Codes:
    name, fps, title = "codes", FPS, "Building Codes"
    box, enter = None, "venetian blinds"
    loading = "Insert disk 2 of 6\u2026", art.bigger(icons.HARDHAT)
    short, too_for, extras, hands = (1, 2, 3), LESSON, (), AWAY

    def __init__(self, sample=False, when=None):
        self.pages = _course()
        self.rng, self.decks = random.Random(), {}
        self.hand, self.on = None, 0
        self.begin()

    # -- by itself ---------------------------------------------------------------------------

    def _deal(self, kind, chapter=None):
        """A page of that kind that hasn't been on for the longest time."""
        if not self.decks.get((kind, chapter)):
            some = [n for n, (what, k) in enumerate(self.pages) if what == kind and (chapter is None or LESSONS[k][0] == chapter)]
            self.rng.shuffle(some)
            self.decks[kind, chapter] = some
        return self.decks[kind, chapter].pop()

    def begin(self):
        self.course = [0, *(self._deal("lesson", c) for c in CHAPTERS), self._deal("quiz"), len(self.pages) - 1]
        self.starts, n = [], 0
        for k in self.course:
            self.starts.append(n)
            n += round(dict(title=HELLO, lesson=LESSON, quiz=ASK, certificate=BYE)[self.pages[k][0]] * FPS)
        self.frames, self.seconds = n, n / FPS
        self.too = [n for n in self.rng.sample(range(len(self.pages)), len(self.pages)) if n not in self.course]
        self.hand = None

    def _at(self, i):
        i %= self.frames
        k = next(n for n in range(len(self.starts) - 1, -1, -1) if self.starts[n] <= i)
        return self.course[k], (i - self.starts[k]) / FPS

    def stops(self):
        return len(self.pages)

    def first_stop(self, i):
        return self._at(i)[0]

    def frame(self, i):
        return self._show(*self._at(i))

    def pick(self, n, opened, t, age):
        return self._show(n, age)

    def _show(self, n, t):
        now = time.time()
        if self.hand and now - self.hand["touched"] < AWAY + 5:
            h = self.hand
            f = self.draw(h["n"], now - h["since"], h)
            return self._picker(f, h["list"]) if h["list"] else f
        self.hand, self.on = None, n
        return self.draw(n, t)

    # -- by hand -----------------------------------------------------------------------------

    def _touch(self):
        now = time.time()
        if not self.hand:
            self.hand = dict(n=self.on, since=now, more=None, at=None, given=None, marks={}, been=set(), list=None)
        self.hand["touched"] = now
        return self.hand, now

    def _go(self, n):
        """To that page."""
        h, now = self._touch()
        h.update(n=n, since=now, more=None, at=None, given=None, list=None)

    def held(self):
        """The picker: the chapters, or from a chapter's lessons back to them, or from them back to the page."""
        h, _ = self._touch()
        chapter = self._chapter(h["n"])
        if not h["list"]:
            h["list"] = dict(chapter=None, at=chapter)
        elif h["list"]["chapter"] is None:
            h["list"] = None
        else:
            h["list"] = dict(chapter=None, at=h["list"]["chapter"])

    def _chapter(self, n):
        """Which row of the chapters a page is in."""
        what, k = self.pages[n]
        return CHAPTERS.index(LESSONS[k][0]) if what == "lesson" else ABOUT[k] if what == "quiz" else len(CHAPTERS) if what == "certificate" else 0

    def _rows(self, chapter):
        """What's in the picker: [(name, what's at the right, the page it goes to)]. A chapter goes to its first one."""
        lessons = [[n for n, (what, k) in enumerate(self.pages) if what == "lesson" and LESSONS[k][0] == name] for name in CHAPTERS]
        if chapter is None:
            return [(name, f"{len(some)} lessons", some[0]) for name, some in zip(CHAPTERS, lessons)] + [("Certificate", "", len(self.pages) - 1)]
        asked = [n for n, (what, k) in enumerate(self.pages) if what == "quiz" and ABOUT[k] == chapter]
        return [(LESSONS[self.pages[n][1]][1], "", n) for n in lessons[chapter]] + [("Questions", str(len(asked)), asked[0])]

    def turned(self, way):
        h, now = self._touch()
        if h["list"]:
            h["list"]["at"] = (h["list"]["at"] + way) % len(self._rows(h["list"]["chapter"]))
            return
        if h["at"] is not None and h["given"] is None:
            h["at"] = (h["at"] + way) % 3
        else:
            self._go((h["n"] + way) % len(self.pages))

    def pressed(self):
        h, now = self._touch()
        if h["list"]:
            chapter, at = h["list"]["chapter"], h["list"]["at"]
            if chapter is not None or at == len(CHAPTERS):
                self._go(self._rows(chapter)[at][2])
            else:                                           # the lesson that's on, if it's one of these
                pages = [n for _, _, n in self._rows(at)]
                h["list"] = dict(chapter=at, at=pages.index(h["n"]) if h["n"] in pages else 0)
            return
        what, k = self.pages[h["n"]]
        if what == "lesson":
            h["more"] = None if h["more"] else now
        elif what == "quiz" and h["at"] is None:
            h["at"] = 0
        elif what == "quiz" and h["given"] is None:
            h["given"] = now
            h["marks"].setdefault(k, h["at"] == QUIZ[k][2])  # only the first try counts
        else:
            self.turned(1)

    # -- the pages ---------------------------------------------------------------------------

    def draw(self, n, t, h=None):
        what, k = self.pages[n]
        p = Pen()
        said, since, mood = getattr(self, "_" + what)(p, k, t, h)
        self._frame(p, n)
        self._ida(p, said, since, mood)
        return p.dots()

    def _picker(self, f, up):
        """The page with a list over it. A check mark is for a lesson they've been to."""
        some, at = self._rows(up["chapter"]), up["at"]
        many = min(MANY, len(some))
        first = min(max(at - many // 2, 0), len(some) - many)
        high = macui.TITLE_H + 4 + many * DEEP
        x, y = (W - WIDE) // 2, (H - high) // 2
        f = f.copy()
        macui.window(f, x, y, WIDE, high, "Chapters" if up["chapter"] is None else CHAPTERS[up["chapter"]])
        im = Image.fromarray(f)
        d = ImageDraw.Draw(im)
        d.fontmode = "1"
        for k, (name, right, n) in enumerate(some[first:first + many]):
            top = y + macui.TITLE_H + 1 + k * DEEP
            d.text((x + 40, top + 3), name, 0, font(24))
            d.text((x + WIDE - 36 - font(18, "New York").getlength(right), top + 7), right, 0, font(18, "New York"))
            if up["chapter"] is not None and n in self.hand["been"]:
                d.line([(x + 14, top + 19), (x + 20, top + 26), (x + 32, top + 10)], 0, 3)
            macui._more_rows(d, x + WIDE - 18, top + DEEP // 2, k == 0 and first > 0, k == many - 1 and first + many < len(some))
        f[:] = np.asarray(im)
        top = y + macui.TITLE_H + 1 + (at - first) * DEEP
        f[top:top + DEEP, x + 2:x + WIDE - 2] ^= True
        return f

    def _frame(self, p, n):
        """What's on every page: the name of it, where it is in the course, and her desk."""
        what, k = self.pages[n]
        p.box(0, 0, W, TOP - 3, 0., None)
        p.box(0, FLOOR + 2, W, H, 1., None); p.box(0, FLOOR + 2, W, FLOOR + 5, 0., None)
        name = LESSONS[k][1] if what == "lesson" else dict(title="Employee Training", quiz="Check Your Knowledge", certificate="Congratulations")[what]
        p.say(name, 10, 0, 24, 1., 0, "New York")
        if what == "lesson":
            chapter = [m for m, x in enumerate(LESSONS) if x[0] == LESSONS[k][0]]
            p.say(f"{LESSONS[k][0]} {chapter.index(k) + 1} of {len(chapter)}", W - 10, 4, 18, 1., 1, "New York")
        else:
            p.say("Level One", W - 10, 4, 18, 1., 1, "New York")
        p.box(0, H - 6, W, H, 1., 0., 1); p.box(0, H - 6, W * (n + 1) / len(self.pages), H, 0., None)                   # how much of it is behind you

    @staticmethod
    def _ida(p, said, t, mood):
        x0, y0, y1 = 6, FLOOR + 10, H - 11
        talking = 0 < t < len(said) / TALK
        q = Pen(.75, 84, y1 - y0)
        q.poly([(8, 90), (18, 74), (66, 74), (78, 90)], .5, 0., 2); q.poly([(33, 74), (51, 74), (42, 88)], 1., 0., 2)       # a sensible collar
        q.box(35, 64, 49, 77, IDA["skin"], None)
        head(q, 42, 45 + (int(t * 5) % 2 if talking else 0), 27, IDA, "shut" if t % 4.1 > 3.95 else ("shout" if int(t * 8) % 2 else "ok") if talking else mood, .4)
        p.im.paste(q.im, (x0, y0)); p.box(x0 - 1, y0 - 1, x0 + 84, y1, None, 0., 3)
        text, left = rows(said), int(max(t, 0) * TALK)
        y = y0 + (y1 - y0 - len(text) * STEP) // 2 - 1
        for row in text:
            p.say(row[:max(left, 0)], 104, y, 24, 0., 0, "New York", "")
            left -= len(row) + 1
            y += STEP

    def _lesson(self, p, k, t, h):
        _, _, _, said, also, draw = LESSONS[k]
        draw(p, t)
        if h:
            h["been"].add(h["n"])
            return (also, time.time() - h["more"], "glad") if h["more"] else (said, t - .3, "ok")
        return (also, t - SAID, "glad") if t > SAID else (said, t - .3, "ok")

    def _title(self, p, k, t, h):
        """A house, drawn one line at a time, as an architect would."""
        p.box(0, TOP, W, FLOOR, .15, None)
        for x in range(0, W, 32):
            p.line([(x, TOP), (x, FLOOR)], .35, 1)
        for y in range(TOP + 12, FLOOR, 32):
            p.line([(0, y), (W, y)], .35, 1)
        parts = [[(24, 226), (200, 226)], [(40, 226), (40, 126)], [(184, 226), (184, 126)], [(26, 130), (112, 60)], [(112, 60), (198, 130)], [(40, 176), (184, 176)], [(40, 126), (184, 126)], [(150, 90), (150, 58)], [(150, 58), (166, 58)],
                 [(166, 58), (166, 102)], [(96, 226), (96, 188)], [(96, 188), (122, 188)], [(122, 188), (122, 226)], [(54, 140), (84, 140)], [(84, 140), (84, 164)], [(84, 164), (54, 164)], [(54, 164), (54, 140)], [(140, 140), (170, 140)],
                 [(170, 140), (170, 164)], [(170, 164), (140, 164)], [(140, 164), (140, 140)]]
        pencil = None
        for m, (a, b) in enumerate(parts):
            q = min(max((t - .2 - m * .16) / .16, 0), 1)
            if q:
                pencil = a[0] + (b[0] - a[0]) * q, a[1] + (b[1] - a[1]) * q
                p.line([a, pencil], 1., 3)
        if pencil and t < 4:
            x, y = pencil
            p.poly([(x, y), (x + 12, y - 8), (x + 44, y - 46), (x + 52, y - 38), (x + 20, y - 1)], 1., 0., 2); p.poly([(x, y), (x + 8, y - 6), (x + 5, y - 1)], 0., None)
        big(p, "Building", 352, 46, 48); big(p, "Codes", 352, 96, 48)
        p.say("Level One", 352, 158, 24, 1., .5, "New York"); p.say("Disk 1 of 6", 352, 192, 18, 1., .5, "New York")
        return HOW if h else WELCOME, t - (.2 if h else .8), "ok"

    def _quiz(self, p, k, t, h):
        asked, some, right, why = QUIZ[k]
        given = t - THINK if not h and t > THINK else time.time() - h["given"] if h and h["given"] else None
        mine = right if not h else h["at"]
        y = TOP + 6
        for row in wrapped(asked, font(24, "New York", "bold"), 480):
            p.say(row, 18, y, 24, 0., 0, "New York")
            y += 27
        y = max(y + 5, 82)
        step = min((FLOOR + 1 - y) / 3, 50)
        for n, a in enumerate(some):
            yy, on = y + n * step, mine == n and (h or t > THINK - .5)
            p.box(66, yy, 446, yy + step - 4, 1., 0., 3, r=12)
            if on:
                p.box(66, yy, 446, yy + step - 4, 0., None, r=12)
            p.say("ABC"[n], 36, yy, 36, 0., .5, "New York"); p.say(a, 256, yy - 1, 36, float(bool(on)), .5, "New York")
            if given is not None and (n == right or on):
                verdict(p, 474, yy + 21, n == right, given - (0 if on else .5), 18)
        if given is None:
            hint = "Take your time. The building isn\u2019t going anywhere. Yet." if not h else "Press the right knob when you\u2019re ready to answer." if h["at"] is None else "Turn to an answer, and press to hand it in."
            return hint, t if not h or h["at"] is None else 9., "ok"
        good = mine == right
        return why, given - .4, "glad" if good else "mad"

    def _certificate(self, p, k, t, h):
        p.box(10, TOP + 5, W - 10, FLOOR - 4, 1., 0., 2); p.box(16, TOP + 11, W - 16, FLOOR - 10, 1., 0., 5)
        p.say("This certifies that", 256, 56, 24, 0., .5, "New York", ""); p.say("You, There", 256, 82, 48, 0., .5, "New York")
        marks = h["marks"] if h else {}
        p.say(f"got {sum(marks.values())} right, out of {len(marks)}" if marks else "stayed awake", 256, 144, 24, 0., .5, "New York", "")
        p.say("Not valid in New Jersey", 40, 194, 18, 0., 0, "New York", "")
        if t > 1.6:                                         # bang
            q = Pen(1., 236, 60)
            big_ = 1 + 1.5 * max(1 - (t - 1.6) / .15, 0)
            q.box(3, 3, 232, 56, 1., 0., 5, r=6); q.say("APPROVED", 118, 9, 36, 0.)
            im = q.im.resize((int(236 * big_), int(60 * big_))).rotate(11, expand=True, fillcolor=255)
            x, y = int(372 - im.width / 2), int(180 - im.height / 2)
            under = p.im.crop((x, y, x + im.width, y + im.height))
            p.im.paste(ImageChops.darker(under, im), (x, y))
        return DONE, t - 2, "glad"
