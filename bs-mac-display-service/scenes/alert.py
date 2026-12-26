"""The Alarm Center: a stack of alert boxes as large as the screen, each with a moving picture of the trouble and what to know about it.
For bad weather, the city's emergencies, airplanes in trouble nearby, and storms on the sun big enough to see from here.
If there's nothing of the kind, it stays away. The boxes all pop up at once, and the arrow clicks through them.

There are three sorts. A critical one pops up over whatever's on, right away, even if that's locked: see Popup, and show.py.
A serious one, such as a flood advisory, makes this scene the next one. The rest, such as a flood watch, wait for its turn.
Which is which, and what counts at all, is in alarms.py."""
import re
import time

import numpy as np

import art
import feeds
import macui
import transitions
import wx
from paint import ago, black, clause, fill, large, lines, pen, plain, sentences, shape, words
from alarms import bulletins
from screen import H, W, font

FPS, EACH, MENU = 15, 13, macui.MENU_H
POP, BYE = 8, 2                                             # frames between boxes popping up, and seconds at the end

POPUP = 4                                                   # seconds a critical alert stays up
BOX_W, BOX_H, STEP = 470, 286, 7                            # an alert box, and how far each one is from the last
SHOW_H = 72                                                 # how tall the moving picture is
ROWS, LINE = 3, 29                                          # of words under it. If there's more, the rest comes halfway through
KINDS = (("quake", "quake|tsunami"), ("flood", "flood|coastal|surge|water main|high surf"), ("storm", "thunder|tornado|lightning|hurricane|tropical"), ("snow", "snow|blizzard|ice|winter|sleet|squall"),
         ("heat", "heat|hot|air quality|red flag"), ("cold", "cold|chill|freez|frost"), ("wind", "wind|gale|breez"), ("fog", "fog|smoke"),
         ("fire", "fire|explosion|gas leak"), ("plane", "code|radio|in the air"), ("sun", "magnetic"))
BUTTONS = dict(flood="Build Ark", storm="Unplug Mac", snow="Make Cocoa", heat="Find Shade", cold="Find Mittens", wind="Hold Hat", fog="Squint", sun="Look North", jets="Pack a Bag")


def trouble(headline):
    """Which moving picture goes with it."""
    return next((kind for kind, keys in KINDS if re.search(keys, headline, re.I)), "city")


def largest(text, wide, deep):
    """The biggest type a message fits in: (font, from line to line, how many lines of it there are)."""
    for f, step in ((font(48), 58), (font(36), 44), (font(24), 30), (font(18, "New York", "bold"), 23), (font(14, "New York", "bold"), 18), (font(12), 16)):
        many = len(Alert._rows(text, f, wide))
        if many * step <= deep and max(map(f.getlength, plain(text).split()), default=0) <= wide:
            break
    return f, step, many


def show_trouble(kind, w, h, t, flying=None):
    """A moving picture of it, white on black. flying: the counts of planes, for a graph of the jets."""
    f = black()
    if kind == "jets" and not flying:
        kind = "plane"
    if kind == "jets":                                      # the last three days of them, against the usual
        from scenes.apocalypse import curve, top_of
        now, want = (flying["hours"][k][-72:] for k in ("business", "business_usual"))
        most = top_of(max([v for v in now + want if v is not None], default=1) or 1)[0]
        tip = curve(f, (6, 8, w - 60, h - 6), now, want, most, min(t / 3, 1))
        if tip:
            ink, mask = art.JET
            art.stamp(f, (mask & ~ink, mask), int(tip[0]) + 6, int(np.clip(tip[1] - 16 + 2 * np.sin(t * 4), 0, h - 32)))
    elif kind == "quake":                                 # Tokyo sways, and the needle goes mad
        x = 10
        for n, c in enumerate("RTQWRTQ"):
            ink, mask = art.cairo(c, 2)
            for y in range(ink.shape[0]):                   # each floor a bit further than the one under it
                off = round(4 * (1 - y / ink.shape[0]) * np.sin(t * 13 + n * 1.3))
                row = f[56 - ink.shape[0] + y, max(x + off, 0):x + off + ink.shape[1]]
                row[mask[y][:len(row)]] = ink[y][:len(row)][mask[y][:len(row)]]
            x += ink.shape[1] + 9
        with pen(f) as d:
            d.line((0, 57, w, 57), 1, 2)
            q = np.arange(0, w - 30)
            age = (w - 30 - q) / 60
            loud = 11 * np.exp(-((t - age) % 6) * .55) * (t - age > 0)
            d.line([(int(a), 73 + b) for a, b in zip(q, loud * np.sin((t - age) * 41) * np.sin((t - age) * 17))], 1, 1)
            y = 73 + 11 * np.exp(-(t % 6) * .55) * np.sin(t * 41) * np.sin(t * 17)
            d.polygon([(w - 31, y), (w - 12, y - 5), (w - 12, y + 5)], 1)
    elif kind == "flood":
        level = h - 26 - 9 * min(t / 6, 1) + 1.5 * np.sin(t * 2)
        wx._falling(f, 60, 0, 2, t, False); wx._falling(f, 180, 4, 2, t + .3, False); wx._falling(f, 300, 0, 2, t + .6, False)
        with pen(f) as d:
            d.rectangle((70, h - 56, 124, h), 1); d.polygon([(62, h - 56), (97, h - 82), (132, h - 56)], 1)
            d.rectangle((78, h - 48, 92, h - 36), 0); d.rectangle((102, h - 48, 116, h - 36), 0); d.line((85, h - 48, 85, h - 36), 1); d.line((109, h - 48, 109, h - 36), 1)
        for x, c in ((206, "~"), (270, "~")):
            pic = art.cairo(c, 2)
            art.stamp(f, pic, int(x + 14 * np.sin(t * .8 + x)), int(level - pic[0].shape[0] + 6 + 2 * np.sin(t * 3 + x)))
        with pen(f) as d:
            for k in range(6):
                y = level + k * 7
                d.rectangle((0, y, w, y + 7), 0)
                d.line([(x, y + 3 * np.sin(x * .09 + t * (3 - k * .3) + k)) for x in range(0, w + 4, 4)], 1, 2)
    elif kind == "wind":
        with pen(f) as d:
            d.line((0, h - 8, w, h - 8), 1, 2)
            for n, x0 in enumerate((70, 150)):               # palms, leaning
                lean = 18 + 7 * np.sin(t * 3 + n) + 3 * np.sin(t * 7.3)
                top = [(x0 + lean * (q ** 2) * 1.5, h - 8 - 52 * q) for q in np.linspace(0, 1, 9)]
                d.line(top, 1, 5)
                x, y = top[-1]
                for a in range(6):
                    q = .15 + a * .16 + .1 * np.sin(t * 9 + a)
                    d.line([(x, y), (x + 17, y - 14 + a * 6), (x + 38 + 4 * np.sin(t * 9 + a), y - 14 + a * 9 + 8 * q)], 1, 3)
            for n in range(9):                               # and the wind itself
                x, y = (t * (190 + n * 17) + n * 97) % (w + 120) - 100, 6 + n * 8 % (h - 20)
                d.line([(x + a, y + 2 * np.sin(a * .12 + n)) for a in range(0, 64, 4)], 1, 1)
        x = int(t * 120 % (w + 160)) - 60                    # somebody's hat, somebody's bow
        art.stamp(f, art.cairo(">", 1), x, int(30 + 12 * np.sin(t * 5))); art.stamp(f, art.cairo("#", 1), (x + 170) % (w + 80) - 40, int(48 + 10 * np.sin(t * 6)))
    elif kind in ("storm", "snow", "fog", "cold"):
        for n, x in enumerate((60, 176, 292)):
            wx.draw(f, x, 24, dict(storm="storm", snow="snow", cold="snow", fog="fog")[kind], t + n * .7, 1.15, False)
        if kind == "storm" and int(t * 15) % 40 < 2:
            f[:h, :w] ^= True
    elif kind == "heat":
        wx.draw(f, w // 2, h // 2, "clear", t * 2, 1.4, True)
        with pen(f) as d:
            for x0 in (24, 60, w - 100, w - 64):
                d.line([(x0 + 14 * k + 4 * np.sin(t * 4 + k + x0), h - 10 - (t * 22 + k * 13) % 60) for k in range(1)] * 2, 1)
                d.line([(x0 + 5 * np.sin(y * .16 + t * 5), y) for y in range(12, h - 8, 3)], 1, 3)
    elif kind == "plane":
        x, y = int(t * 34 % (w + 150)) - 60, 20
        with pen(f) as d:
            for a, b in np.random.default_rng(7).random((40, 2)):
                d.point((a * w, b * (h - 18)), 1)
            d.polygon([(0, h), (0, h - 9), (60, h - 16), (130, h - 7), (210, h - 14), (w, h - 6), (w, h)], 1)
            for k in range(3):                               # calling for help
                r = (t * 30 + k * 16) % 48
                d.arc((x + 32 - r, y + 26 - r, x + 32 + r, y + 26 + r), 210, 330, 1, 2)
        ink, mask = art.JET
        art.stamp(f, art.bigger((mask & ~ink, mask)), x, y - 8)
    elif kind == "sun":
        fill(f, shape((-60, 10, 80, 150), "ellipse"), 1.)
        with pen(f) as d:
            for k in range(7):
                a = -1.2 + k * .33
                far = 88 + 22 * abs(np.sin(t * 2 + k))
                d.line((10 + 74 * np.cos(a), 80 + 74 * np.sin(a), 10 + far * np.cos(a), 80 + far * np.sin(a)), 1, 4)
            for n in range(24):                              # the wind from it, on its way here
                q = (t * .4 + n * .137) % 1
                d.rectangle((110 + q * 160, 12 + (n * 29) % 60, 113 + q * 160, 13 + (n * 29) % 60), 1)
            x, y = w - 48, 42
            d.ellipse((x - 20, y - 20, x + 20, y + 20), 1)
            for k in range(3):
                r = 28 + k * 5 + 2 * np.sin(t * 5 + k)
                d.arc((x - r, y - r, x + r, y + r), 120, 240, 1, 2)
        art.stamp(f, art.cairo("g", 1, True), w - 57, 33)
    elif kind == "fire":
        with pen(f) as d:
            d.rectangle((120, 24, 224, h), 1)
            for a in range(4):
                for b in range(3):
                    d.rectangle((130 + a * 24, 32 + b * 18, 142 + a * 24, 42 + b * 18), 0)
            for k in range(9):
                x, tall = 118 + k * 13, 15 + 11 * abs(np.sin(t * 8 + k * 1.7))
                d.polygon([(x - 8, 26), (x + 3 * np.sin(t * 9 + k), 26 - tall), (x + 8, 26)], 1, 0)
        truck = art.cairo("l", 2, True)
        art.stamp(f, truck, int(min(t * 40, 66)), h - truck[0].shape[0])
    else:                                                   # the city, with a siren
        x, buildings = 0, black()
        for c in "RQTEWRTQWERTQ":
            ink, mask = art.cairo(c, 3)
            art.stamp(buildings, (ink, mask), x, h - ink.shape[0]); x += ink.shape[1] + 2
        with pen(f) as d:
            for x, off in ((70, 0), (w - 70, 1.6)):          # searchlights
                a = -np.pi / 2 + .7 * np.sin(t * 2 + off)
                d.polygon([(x, h - 40), (x + 120 * np.cos(a - .09), h - 40 + 120 * np.sin(a - .09)), (x + 120 * np.cos(a + .09), h - 40 + 120 * np.sin(a + .09))], 1)
    if kind == "city":                                      # in front of the lights
        f |= buildings
    return f[:h, :w]


class Alert:
    name, fps, seconds = "alert", FPS, 26
    short_for = 30
    uses = "squawks", "weather_alerts", "city_alerts", "aurora", "message", "tokyo_quakes", "quakes", "early_warning", "flying"
    any_of = uses[:-1]                                          # it can do with just one of them
    nothing = "there is no emergency. Everything is fine."
    box, title = (14, macui.MENU_H + 5, BOX_W, BOX_H), "Alarm Center"

    def __init__(self, sample=False, when=None):
        found = self.found = bulletins(sample)
        if not found:
            raise feeds.Nothing
        self.urgent = {b[0] for b in found if b[4]}         # the show brings these on right away, once
        self.now = time.time()
        self.flying = feeds.maybe("flying", sample)
        self.kinds = [b[5].get("kind") or trouble(b[1]) for b in found]
        self.desk = macui.desktop(("File", "Edit", "Alarm", "Panic"), open="alert", folder=None)
        self.boxes = [self._box(b, k, len(found)) for k, b in enumerate(found)]
        self.details = {}
        self.opening = POP * len(found) + 6
        self.frames = self.opening + FPS * (EACH * len(found) + BYE)
        self.seconds = self.frames / FPS

    # -- the still parts --------------------------------------------------------

    def _place(self, k):
        """Where a box goes. The worst is on top, up and to the left of the rest."""
        x, y = W - BOX_W - 6 - (len(self.found) - 1) * STEP, MENU + 5
        return x + k * STEP, y + k * STEP, BOX_W, BOX_H

    def _box(self, bulletin, k, of):
        """An alert box without its moving picture: (looks, the same with OK pressed, its OK button). There's a look for each few lines of words."""
        _, head, text, who, serious, more = bulletin
        x, y, w, h = self._place(k)
        ok, joke, body = (x + w - 82, y + h - 34, 62), BUTTONS.get(self.kinds[k]), font(24, "New York")
        letter = self.kinds[k] == "message"                 # one from a person is only the words, as large as they fit
        title = next((t for t, most in ((font(36), 1), (font(24), 2), (font(18, "New York", "bold"), 2)) if len(self._rows(head, t, w - 104)) <= most), font(12))
        parts, rest = [], plain(text)                       # a few lines at a time, from one sentence to the next if they're short enough
        while rest and len(parts) < 2:
            part = sentences(rest, 4, body, w - 36, ROWS)
            rows = self._rows(part, body, w - 36)
            if len(rows) > ROWS and not parts:               # one long sentence takes both turns
                rows = self._rows(clause(part, body, w - 36, 2 * ROWS), body, w - 36)
                parts = [rows[:ROWS], rows[ROWS:2 * ROWS]]
            elif len(rows) <= ROWS:
                parts.append(rows)
            else:
                break
            rest = rest[len(part):].strip()
        up, down = [], []
        for part in [None] if letter else parts or [[]]:
            for looks, pressed in ((up, False), (down, True)):
                f = black()
                looks.append(f)
                with pen(f) as d:
                    macui.alert(d, w, h, x, y)
                    rows = self._rows(head, title, w - 104)[:2]
                    for m, row in enumerate(rows):
                        words(d, x + 90, y + (22 if title.line > 40 else 30 if len(rows) == 1 else 12) + m * min(title.line, 30), row, title, 0)
                    if letter:
                        size, step, _ = largest(text, w - 48, 150)
                        lines(d, x + 24, y + 92, w - 48, text, size, 0, 150 // step, step)
                    else:
                        d.rectangle((x + 11, y + 78, x + w - 12, y + 79 + SHOW_H + 1), None, 0)
                        for m, row in enumerate(part):
                            words(d, x + 18, y + 82 + SHOW_H + m * LINE, row, body, 0)
                        if of > 1:
                            words(d, x + 18, y + h - 36, f"{k + 1} of {of}", body, 0)
                        if joke:
                            macui.button(d, ok[0] - 100, ok[1], 88, joke, False)
                    macui.button(d, *ok, "OK", pressed=pressed)
        return up, down, ok

    @staticmethod
    def _rows(text, f, width):
        from paint import wrap
        blank = black()
        with pen(blank) as d:
            return wrap(d, plain(text), f, width, 99)

    # -- the moving parts -------------------------------------------------------

    def _draw(self, f, k, t, pressed=False, top=True):
        x, y, w, h = self._place(k)
        looks = self.boxes[k][pressed]
        look = looks[int(t / (EACH / len(looks))) % len(looks)]
        f[y:y + h, x:x + w] = look[y:y + h, x:x + w]
        if not top:
            return
        jump = -3 if t < 2.2 and int(t * 10) % 3 == 0 and self.kinds[k] != "message" else 0                  # it really wants to tell you
        art.stamp(f, art.bigger(art.original("note")), x + 14, y + 10 + jump)
        if self.kinds[k] != "message":
            f[y + 79:y + 79 + SHOW_H, x + 12:x + w - 12] = show_trouble(self.kinds[k], w - 24, SHOW_H, t, self.flying)

    def frame(self, i):
        i, many = i % self.frames, len(self.boxes)
        if i < self.opening:                                 # they pop up one after another, the worst last, and the menu bar blinks
            f = self.desk.copy()
            for n in range(many):
                k, age = many - 1 - n, i - 4 - n * POP
                if age >= 5:
                    self._draw(f, k, 0, top=n == many - 1)
                elif age >= 0:
                    x, y, w, h = self._place(k)
                    go = (age + 1) / 6
                    transitions.outline(f, x + w * (1 - go) / 2, y + h * (1 - go) / 2, w * go, h * go, age % 2 == 0)
            if i // 3 % 2:
                f[:MENU] ^= True
            return f
        k, n = divmod(i - self.opening, EACH * FPS)
        f = self.desk.copy()
        if k >= many:                                        # all quiet
            return f
        for m in range(many - 1, k - 1, -1):
            self._draw(f, m, n / FPS, m == k and EACH * FPS - n < 6, m == k)
        last = EACH * FPS - n
        if last < 34:
            ok = self.boxes[k][2]
            art.stamp(f, art.POINTER, *macui.glide((W // 2, H - 22), (ok[0] + 34, ok[1] + 8), (34 - last) / 20))
        return f

    # -- by hand ----------------------------------------------------------------

    paged, settle = True, None

    def stops(self):
        return len(self.found)

    def first_stop(self, i):
        return min(max(i - self.opening, 0) // (EACH * FPS), len(self.found) - 1)

    def pick(self, n, opened, t, age):
        """One of the alerts on top. Opened: how bad it is and how long it has to go, then everything it says."""
        f = self.desk.copy()
        for m in range(len(self.found) - 1, n - 1, -1):
            self._draw(f, m, age if not opened else 3, False, m == n)
        if not opened:
            return f
        box = 6, 24, W - 14, H - 32
        if age < .3:
            macui.opening(f, self._place(n), box, age / .3)
            return f
        if n not in self.details:
            self.details[n] = self._details(self.found[n], self.kinds[n], box)
        pages, long = self.details[n], 9
        return pages[int((age - .3) // long) % len(pages)].copy()

    def _details(self, bulletin, kind, box):
        """Windows full of the facts, one after another."""
        _, head, text, who, _, more = bulletin
        pages, body, (x, y, w, h) = [], font(24, "New York"), box
        rows = []
        if kind != "message":
            rows.append(("How bad", more.get("level", 3)))
        if more.get("until") and more["until"] > self.now:
            hours = (more["until"] - self.now) / 3600
            rows.append(("Still to go", f"{hours:.0f} hours" if hours >= 1.5 else f"{hours * 60:.0f} minutes"))
        if more.get("sent"):
            rows.append(("Sent", ago(more["sent"], self.now)))
        rows.append(("From", who))
        f = macui.desktop(("File", "Edit", "Alarm", "Panic"), open="alert", folder=None)
        macui.window(f, *box, head)
        blank = f.copy()
        with pen(f) as d:
            for k, (what, answer) in enumerate(rows):
                yy = y + 30 + k * 64
                words(d, x + 16, yy, what, body, 0)
                if what == "How bad":                       # five boxes, checked off
                    for m in range(5):
                        d.rectangle((x + 180 + m * 46, yy - 2, x + 214 + m * 46, yy + 32), int(m >= answer), 0, 3)
                else:
                    large(d, x + 180, yy - 8, answer, w - 196, (36, 24, 18), 0, style="bold")
        pages.append(f)
        every, most = self._rows(more.get("whole") or text, body, w - 36), (h - 34) // LINE
        yy = y + 34 + len(rows) * 64
        if len(every) * LINE <= y + h - yy - 8:             # there's room for it all on the first one
            with pen(f) as d:
                for m, row in enumerate(every):
                    words(d, x + 18, yy + m * LINE, row, body, 0)
            return pages
        for k in range(0, len(every), most):
            f = blank.copy()
            with pen(f) as d:
                for m, row in enumerate(every[k:k + most]):
                    words(d, x + 18, y + 26 + m * LINE, row, body, 0)
            pages.append(f)
        return pages


class Popup:
    """One critical alert, over whatever's on. Plain on purpose: the face, a title, and the message as big as it fits."""

    def __init__(self, bulletin):
        _, title, text, *_ = bulletin
        w, wide = 456, 456 - 48
        rows = Alert._rows
        head = next((t for t, most in ((font(36), 1), (font(24), 2), (font(18, "New York", "bold"), 2)) if len(rows(title, t, w - 124)) <= most), font(12))
        body, step, deep = largest(text, wide, 170)
        many = min(len(rows(title, head, w - 124)), 2)
        most = 170 // step
        h = 100 + min(deep, most) * step + 54
        x, y = (W - w) // 2, (H - h) // 2
        self.box, self.looks = (x, y, w, h), []
        self.button = x + w - 80, y + h - 28                 # where the arrow clicks
        for pressed in (False, True):
            f = black()
            with pen(f) as d:
                macui.alert(d, w, h, x, y)
                lines(d, x + 104, y + ((30 if head.line > 40 else 38) if many == 1 else 22), w - 124, title, head, 0, 2, 27)
                lines(d, x + 24, y + 98, wide, text, body, 0, most, step)
                macui.button(d, x + w - 146, y + h - 40, 122, "Don\u2019t Panic", pressed=pressed)
            art.stamp(f, art.bigger(art.original("note")), x + 22, y + 20)
            self.looks.append(f)

    def over(self, was):
        """Every frame, at transitions.FPS: the screen blinks twice, slowly, to wake a dark room up. Then the box, till the arrow comes over and clicks its button."""
        x, y, w, h = self.box
        for n in range(24):
            yield ~was if n // 6 % 2 == 0 else was
        long = transitions.FPS * POPUP
        for n in range(long):
            f = was.copy()
            f[y + 3:y + h + 2, x + 3:x + w + 2] = False      # a shadow, so it has an edge over white
            f[y:y + h, x:x + w] = self.looks[long - 10 <= n < long - 3][y:y + h, x:x + w]
            art.stamp(f, art.POINTER, *macui.glide((W - 40, 40), self.button, (n - long + 44) / 28))       # a second on its way, then a click
            yield f
