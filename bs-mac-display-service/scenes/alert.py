"""The Alarm Center: a stack of alert boxes as large as the screen, each with a moving picture of the trouble and what to know about it.
For bad weather, the city's emergencies, airplanes in trouble nearby, and storms on the sun big enough to see from here.
If there's nothing of the kind, it stays away. The boxes pop up one after another, with a beep each, and the arrow clicks through them.

An alert is Info, Notice or Emergency. Those that somebody wants to hear about pop up over whatever's on, right away, even if that's locked: see Popup,
and show.py. Holding the right knob here is how to say which, and for how long. A serious one also makes this scene the next one, and the rest wait
for its turn. Which is which, and what counts at all, is in alarms.py.

With no alerts it isn't there. Somebody who opens it anyway gets a box that says so, with a button for those settings."""
import functools
import re
import time

import numpy as np

import alarms
import art
import clip
import feeds
import macui
import qr
import transitions
import wx
from paint import ago, black, clause, fill, large, lines, pen, plain, sentences, shape, words
from scenes import reader
from screen import H, W, bayer, font
from world import around

FPS, EACH, MENU = 15, 13, macui.MENU_H
POP, BYE = 8, 2                                             # frames between boxes popping up, and seconds at the end

BOX_W, BOX_H, STEP = 486, 300, 4                            # an alert box, and how far each one is from the last
SCAN, CODE_H = 8, 312                                       # a box has to be up for this many seconds to show a link's code, and be this tall
ACKNOWLEDGE, CLOSE, WIDE, THINK = "Acknowledge", "Close", 122, 12                     # the buttons of one that pops up, how wide they are, and how many more seconds it stays once somebody's at the knob
SHOW_H = 72                                                 # how tall the moving picture is
ROWS, LINE = 4, 28                                          # of words under it. If there's more, the rest comes halfway through
KINDS = (("quake", "quake|tsunami"), ("flood", "flood|coastal|surge|water main|high surf"), ("storm", "thunder|tornado|lightning|hurricane|tropical"), ("snow", "snow|blizzard|ice|winter|sleet|squall"),
         ("heat", "heat|hot|air quality|red flag"), ("cold", "cold|chill|freez|frost"), ("wind", "wind|gale|breez"), ("fog", "fog|smoke"),
         ("fire", "fire|explosion|gas leak"), ("plane", "code|radio|in the air"), ("sun", "magnetic"))
BUTTONS = dict(flood="Build Ark", storm="Unplug Mac", snow="Make Cocoa", heat="Find Shade", cold="Find Mittens", wind="Hold Hat", fog="Squint", sun="Look North", station="Wave", jets="Pack a Bag", flight="Tea First", money="Buy a Mac", trouble="Red Phone")


def trouble(headline):
    """Which moving picture goes with it."""
    return next((kind for kind, keys in KINDS if re.search(keys, headline, re.I)), "city")


def face(more):
    """The talking Mac, or the icon that somebody asked for."""
    return clip.icon(more.get("icon"), 64, 64) or art.bigger(art.original("note"))


def largest(text, wide, deep):
    """The biggest type a message fits in: (font, from line to line, how many lines of it there are)."""
    for f, step in ((font(48), 58), (font(36), 44), (font(24), 30), (font(18, "New York", "bold"), 23), (font(14, "New York", "bold"), 18), (font(12), 16)):
        many = len(Alert._rows(text, f, wide))
        if many * step <= deep and max(map(f.getlength, plain(text).split()), default=0) <= wide:
            break
    return f, step, many


@functools.lru_cache(4)
def _near(lat, lon, w, h):
    """A map of what's around a place, and where on it the place is."""
    m = around((0, 0, w, h), [(lon, lat)], 16)
    return m.land & bayer(np.full((H, W), .22)) | m.coast, m.at(lon, lat)


def show_trouble(kind, w, h, t, flying=None):
    """A moving picture of it, white on black. flying: the counts of planes, for a graph of the jets. For trouble, it's where: (latitude, longitude). For money, how many percent."""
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
    elif kind == "money":                                   # up or down the stairs, as Wall Street does
        up, wide = (flying or 0) > 0, w - 70
        steps = np.cumsum([0, .9, -.35, .8, .5, -.4, .7, -.2, .9, .4])
        steps = steps / steps.max() if up else 1 - steps / steps.max()
        xs, ys = np.linspace(14, wide, len(steps)), h - 14 - steps * (h - 30)
        at = min(t / 2.2, 1) * wide
        with pen(f) as d:
            for y in range(12, h, 18):
                d.line([(x, y) for x in (0, w)], 1) if y % 36 == 12 else [d.point((x, y), 1) for x in range(0, w, 6)]
            line = [(x, y) for x, y in zip(np.arange(14, max(at, 16)), np.interp(np.arange(14, max(at, 16)), xs, ys))]
            d.line(line, 0, 11); d.line(line, 1, 5)
            x, y = line[-1]
            y += 2 * np.sin(t * 5) * (t > 2.2)
            d.polygon([(x + 26, y + (-14 if up else 14)), (x - 4, y + (-10 if up else 10)), (x + 14, y + (12 if up else -12))], 1, 0)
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
    elif kind == "trouble":                                 # where in the world it is
        m, (x, y) = _near(*flying, w, h)
        f |= m
        with pen(f) as d:
            for k in range(2):
                r = 6 + (t * 16 + k * 17) % 34
                d.ellipse((x - r, y - r, x + r, y + r), None, 1, 2)
            d.line((x, 0, x, y - 12), 1); d.line((x, y + 12, x, h), 1); d.line((0, y, x - 12, y), 1); d.line((x + 12, y, w, y), 1)
            d.ellipse((x - 7, y - 7, x + 7, y + 7), 0); d.ellipse((x - 5, y - 5, x + 5, y + 5), 1)
    elif kind == "flight":                                  # from one place to the other, as far as it's gone
        from scenes.tracker import plane
        a, b, k, state = flying
        big = font(36, "New York", "bold")
        with pen(f) as d:
            x0, x1 = words(d, 12, 14, a, big) + 36, w - 12 - big.getlength(b) - 36
            words(d, w - 12, 14, b, big, 1, 1)
            far = x0 + (x1 - x0) * k * min(t / 2.5, 1)
            for x in range(int(x0) - 22, int(x1) + 22, 8):
                if abs(x - far) > 24:
                    d.rectangle((x, 37, x + (8 if x < far else 1), 38), 1)
        f |= plane(far, 38 + (2 * np.sin(t * 3) if state == "air" else 0), 90, 1.3)
    elif kind == "station":                                 # going over, from one side to the other
        with pen(f) as d:
            for a, b in np.random.default_rng(16).random((60, 2)):
                d.point((a * w, b * (h - 20)), 1)
            track = lambda q: (w * q, h - 14 - (h - 26) * np.sin(np.pi * q))
            go = t / 9 % 1.15
            for k in range(0, 60, 2):
                if k / 60 < go:
                    d.line((*track(k / 60), *track((k + 1) / 60)), 1)
            x, y = track(min(go, 1))
            d.ellipse((x - 4, y - 4, x + 4, y + 4), 1)
            for a in range(4):
                b = a * np.pi / 2
                far = 9 + 3 * np.sin(t * 7)
                d.line((x + 6 * np.cos(b), y + 6 * np.sin(b), x + far * np.cos(b), y + far * np.sin(b)), 1)
            for x, y, wide in ((0, 12, 40), (44, 20, 22), (70, 9, 50), (124, 26, 14), (142, 13, 44), (190, 18, 30), (224, 32, 16), (244, 14, 52), (300, 21, 26), (330, 10, 60), (394, 24, 20), (418, 15, 60)):
                d.rectangle((x, h - y, x + wide, h), 0, 1)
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
    uses = "squawks", "weather_alerts", "city_alerts", "aurora", "message", "tokyo_quakes", "quakes", "early_warning", "iss_passes", "flying", "flashpoints", "tracker"
    any_of = uses[:-1]                                          # it can do with just one of them
    bare = staticmethod(lambda: ("Nothing here", art.bigger(art.original("note")), "Settings"))
    each, ok, wide_ok = EACH, "OK", 62                      # each: seconds a box is up. What its button says, and how wide that is
    box, title = (20, macui.MENU_H + 3, BOX_W, BOX_H), "Alarm Center"

    def __init__(self, sample=False, when=None):
        found = self.found = alarms.standing(sample)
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
        self.noises = {9 + n * POP: "emergency" if b[5]["rank"] >= alarms.EMERGENCY else "alert" for n, b in enumerate(reversed(found))}          # each beeps as it pops up
        self.frames = self.opening + FPS * (EACH * len(found) + BYE)
        self.seconds = self.frames / FPS

    @staticmethod
    def settings():
        return alarms.settings()

    def chosen(self):
        """It's about what pops up from now on, so nothing here is any different."""

    # -- the still parts --------------------------------------------------------

    def _place(self, k):
        """Where a box goes. The worst is on top, up and to the left of the rest."""
        x, y = W - BOX_W - 6 - (len(self.found) - 1) * STEP, MENU + 3
        return x + k * STEP, y + k * STEP, BOX_W, BOX_H

    def _box(self, bulletin, k, of):
        """An alert box without its moving picture: (looks, the same with OK pressed, its OK button). There's a look for each few lines of words."""
        _, head, text, who, serious, more = bulletin
        x, y, w, h = self._place(k)
        ok, joke, body = (x + w - 20 - self.wide_ok, y + h - 34, self.wide_ok), BUTTONS.get(self.kinds[k]), font(24, "New York")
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
                    macui.button(d, *ok, self.ok, pressed=pressed)
        code = qr.picture(more["click"], h - 16) if letter and more.get("click") else None
        if code is not None:                                # the words, and then that
            for looks in (up, down):
                looks.append(self._code(looks[0], code, more, (x, y, w, h), ok[0]))
        return up, down, ok

    @staticmethod
    def _code(f, code, more, box, button):
        """The same box, with a link's code and what to do with it instead of the words. button: where that starts. It stays as it is."""
        x, y, w, h = box
        f, (ch, cw) = f.copy(), code.shape
        f[y + 8:y + h - 48, x + 8:x + w - 8] = True
        f[y + h - 48:y + h - 8, x + 8:button - 8] = True
        f[y + (h - ch) // 2:y + (h - ch) // 2 + ch, x + 10:x + 10 + cw] = code
        middle, pic = (x + 10 + cw + x + w - 12) // 2, face(more)
        art.stamp(f, pic, middle - pic[0].shape[1] // 2, y + 24)
        with pen(f) as d:
            for k, row in enumerate(("Point a", "telephone", "at this.")):
                d.text((middle - int(font(24).getlength(row)) // 2, y + 124 + 32 * k), row, 0, font(24))
        return f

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
        n = int(t / (self.each / len(looks))) % len(looks)
        f[y:y + h, x:x + w] = looks[n][y:y + h, x:x + w]
        if not top or n and self.kinds[k] == "message":     # a code has its face already
            return
        jump = -3 if t < 2.2 and int(t * 10) % 3 == 0 and self.kinds[k] != "message" else 0                  # it really wants to tell you
        art.stamp(f, face(self.found[k][5]), x + 14, y + 10 + jump)
        if self.kinds[k] != "message":
            f[y + 79:y + 79 + SHOW_H, x + 12:x + w - 12] = show_trouble(self.kinds[k], w - 24, SHOW_H, t, self.found[k][5].get("at") or self.flying)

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

    paged, settle, opens_alone = True, None, True

    def stops(self):
        return len(self.found)

    def first_stop(self, i):
        return min(max(i - self.opening, 0) // (EACH * FPS), len(self.found) - 1)

    def pick(self, n, opened, t, age):
        """One of the alerts on top. Opened: what it's about again, how bad it is and how long it has to go, then everything it says, going by, or as the knob turns."""
        f = self.desk.copy()
        for m in range(len(self.found) - 1, n - 1, -1):
            self._draw(f, m, age if not opened else 3, False, m == n)
        if not opened:
            return f
        if age < .3:
            macui.opening(f, self._place(n), reader.PAPER, age / .3)
            return f
        if n not in self.details:
            self.details[n] = self._details(self.found[n], self.kinds[n])
        return reader.show(self, self.details[n], age - .3)

    def _details(self, bulletin, kind):
        """Everything about it, on one long page that goes up by itself. If there's an address in it, its code is at the bottom."""
        _, head, text, who, _, more = bulletin
        facts = []
        if kind not in ("message", "station"):
            facts.append(f"How bad: {('barely', 'a little', 'bad', 'very bad', 'the worst')[min(max(more.get('level', 3), 1), 5) - 1]}, {more.get('level', 3)} out of 5")
        if more.get("until") and more["until"] > self.now:
            hours = (more["until"] - self.now) / 3600
            facts.append(f"Still to go: {f'{hours:.0f} hours' if hours >= 1.5 else f'{hours * 60:.0f} minutes'}")
        under = f"From {who}" + (f", {ago(more['sent'], self.now)}" if more.get("sent") else "")
        said = [p.strip() for p in (more.get("whole") or text).split("\n")]
        link = more.get("link") or more.get("click") or alarms.address(more.get("whole") or text)
        return reader.Page("Alarm Center", head, under, [*facts, *[""] * bool(facts), *said], link=link)


class Popup(Alert):
    """One alert, over whatever's on: the same box as in the Alarm Center, with its moving picture. A message from somebody is plain on purpose: the face, a title, and the words as big as they fit. If it came with a link, the box goes back and forth between those and
    its code, when it's up for long enough to get a telephone out.

    It has two buttons: Close, and Acknowledge, for one that needn't come back. turned() goes from one to the other, and the one that's picked has the ring and the arrow. never: is it Acknowledge?"""
    never, touched, hand = False, False, False              # hand: has somebody used the knob?

    def turned(self, way):
        """The knob, while it's up: to the other button, whichever way it goes. The box stays for a while, since somebody's there."""
        self.never, self.touched, self.hand = not self.never, True, True

    def _buttons(self, f, pressed, code):
        """Both of them, over what the picture has there. code: is that up? There's no room beside it, so then one's above the other. Returns where the arrow goes for the picked one."""
        bx, by, wide = self.ok_at
        ox, oy = (bx, by - 34) if code else (bx - wide - 20, by)
        with pen(f) as d:
            d.rectangle((ox - 4, oy - 4, bx + wide + 3, by + 23), 1)
            macui.button(d, ox, oy, wide, ACKNOWLEDGE, self.never, pressed and self.never)
            macui.button(d, bx, by, wide, CLOSE, not self.never, pressed and not self.never)
        return (ox if self.never else bx) + 66, (oy if self.never else by) + 12

    def __init__(self, bulletin):
        _, title, text, *rest = bulletin
        more = rest[-1] if rest else {}
        self.kind = more.get("kind") or (trouble(title) if rest else "message")
        self.loud = not rest or rest[-1].get("rank", alarms.EMERGENCY) == alarms.EMERGENCY
        self.long = alarms.stays(alarms.EMERGENCY if self.loud else alarms.INFO)
        if self.kind != "message":
            self.found, self.kinds, self.flying, self.each = [bulletin], [self.kind], feeds.maybe("flying"), self.long
            self._place = lambda k: ((W - BOX_W) // 2, (H - BOX_H) // 2, BOX_W, BOX_H)
            self.box = self._place(0)
            self.boxes = [self._box(bulletin, 0, 1)]
            x, y, w, h = self.box
            self.ok_at = x + w - 20 - WIDE, y + h - 34, WIDE
            self.button = self.ok_at[0] + 66, self.ok_at[1] + 12
            return
        w, wide = 456, 456 - 48
        rows = Alert._rows
        head = next((t for t, most in ((font(36), 1), (font(24), 2), (font(18, "New York", "bold"), 2)) if len(rows(title, t, w - 124)) <= most), font(12))
        body, step, deep = largest(text, wide, 170)
        many = min(len(rows(title, head, w - 124)), 2)
        most = 170 // step
        code = qr.picture(more["click"], 288) if more.get("click") and self.long >= SCAN else None
        h = 100 + min(deep, most) * step + 54
        spare = 0 if code is None else max(CODE_H - h, 0)   # it's the same size with the code in it
        h += spare
        x, y = (W - w) // 2, (H - h) // 2
        self.box, self.looks = (x, y, w, h), []
        self.button = x + w - 80, y + h - 28                 # where the arrow clicks
        self.ok_at = x + w - 24 - WIDE, y + h - 40, WIDE
        for pressed in (False, True):
            f = black()
            with pen(f) as d:
                macui.alert(d, w, h, x, y)
                lines(d, x + 104, y + ((30 if head.line > 40 else 38) if many == 1 else 22), w - 124, title, head, 0, 2, 27)
                lines(d, x + 24, y + 98 + spare // 2, wide, text, body, 0, most, step)
                macui.button(d, *self.ok_at, CLOSE, pressed=pressed)
            art.stamp(f, face(rest[-1] if rest else {}), x + 22, y + 20)
            self.looks.append(f)
        self.codes = [self._code(p, code, more, self.box, x + w - 146) for p in self.looks] if code is not None else []

    def over(self, was):
        """Every frame, at transitions.FPS: for an emergency the screen blinks twice, slowly, to wake a dark room up. Then the box, till the arrow comes over and clicks its button.
        Send it True when somebody clicks: its button goes black for a moment, and that's the end of it."""
        x, y, w, h = self.box
        long, turns = transitions.FPS * self.long, 2 * max(round(self.long / 10), 1)            # the words, the code, and perhaps both again

        def look(n, pressed):
            f, code = was.copy(), False
            f[y + 3:y + h + 2, x + 3:x + w + 2] = False      # a shadow, so it has an edge over white
            if self.kind == "message":
                code = bool(self.codes) and n * turns // long % 2 == 1
                f[y:y + h, x:x + w] = (self.codes if code else self.looks)[pressed][y:y + h, x:x + w]
            else:
                self._draw(f, 0, n / transitions.FPS, pressed)
            at = self._buttons(f, pressed, code)
            art.stamp(f, art.POINTER, *macui.glide(at if self.hand else (W - 40, 40), self.button, (n - end + 44) / 28))        # a second on its way, then a click
            return f
        n, end = -24 * self.loud, long
        while n < end:
            if self.touched:                                # somebody's at the knob, so there's time to think
                self.touched, end = False, max(end, n + THINK * transitions.FPS)
            if n >= end - 44:                               # nobody clicked, so the arrow does, and it always clicks Close
                self.never = False
            if (yield look(n, end - 10 <= n < end - 3) if n >= 0 else ~was if n // 6 % 2 == 0 else was):
                yield from [look(max(n, 0), True)] * transitions.FLASH
                return
            n += 1
