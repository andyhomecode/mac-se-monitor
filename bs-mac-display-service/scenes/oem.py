"""New York City Emergency Management, whose whole job is that you never have to think about them.

What they're telling the city now, in Notify NYC's words, on the slide a television station would have put up. When there's nothing, the telephone
on their desk, not ringing. Then the three things everyone wants to know: whether to move the car, whether the trash goes out, and whether there's school;
and the next day that's different. A click reads the whole notice, or the week ahead."""
import datetime as dt
import time

import numpy as np

import art
import feeds
import icons
from alarms import tidy, whole
from paint import ago, black, clause, large, lines, paragraph, pattern, pen, plain, sentences, shape, words, wrapped
from scenes.slides import Slides
from screen import H, W, font

FPS, EACH, MOST = 15, 9, 3                                  # notices shown, at most
KINDS = ("parking", "Alternate side parking", "\u00c5"), ("trash", "Trash", "l"), ("schools", "Schools", "a")
# The city's word for it, and ours
SAYS = {"IN EFFECT": "On", "NOT IN EFFECT": "Off", "SUSPENDED": "Off", "ON SCHEDULE": "On time", "DELAYED": "Late", "COLLECTION": "On time", "NO COLLECTION": "None", "OPEN": "Open", "CLOSED": "Closed", "NOT IN SESSION": "Closed",
        "IN SESSION": "Open", "PARTLY IN SESSION": "Some open", "STAFF ONLY": "Closed", "REMOTE ONLY": "At home"}


def says(kind, day):
    status = day[kind]["status"].upper().strip()
    return SAYS.get(status, status.capitalize())


def holiday(day):
    """Why this day's different, as the city has it: "New Year's Day 2027"."""
    why = plain(day["parking"]["why"])
    return " ".join(w for w in why.split() if not (w.isdigit() and len(w) == 4) and w.lower() not in ("suspended", "delayed"))


class OEM(Slides):
    name, fps = "oem", FPS
    uses, needs, any_of = ("city_alerts", "city_day"), (), ("city_alerts", "city_day")
    box, enter, title = None, "wipe", "Emergency Management"
    loading = "Checking the batteries\u2026", art.bigger(icons.SIREN)

    def __init__(self, sample=False, when=None):
        self.now = time.time()
        said = feeds.maybe("city_alerts", sample)
        days = (feeds.maybe("city_day", sample) or {}).get("days", ())
        self.days = [d for d in days if d["date"] >= str(dt.date.today())]
        self.notices = (said or {}).get("alerts", [])[:MOST]
        past = (said or {}).get("recent") or []
        self.last = past[0] if past else None
        slides = [lambda t, n=n: self._notice(n, t) for n in range(len(self.notices))]
        if said and not slides:
            slides = [self._quiet]
        self.first_day = len(slides)
        if self.days:
            slides.append(self._board)
            self.off = next((d for d in self.days[1:] if d["parking"]["status"].upper() == "SUSPENDED"), None)
            if self.off:
                slides.append(self._stay)
        if not slides:
            raise feeds.Nothing("nothing from the city")
        self.still = {}
        self.lay_out(slides, EACH)

    # -- notices ----------------------------------------------------------------

    def _slide(self, f, top="Emergency Management"):
        """The bars at the top and bottom of every one."""
        with pen(f) as d:
            d.rectangle((0, 0, W, 47), 1)
            words(d, W / 2, 5, top, font(36, "New York", "bold"), 0, .5)

    def _notice(self, n, t):
        a = self.notices[n]
        f = black()
        head, text = plain(a["headline"]), tidy(a["words"])
        blink = t < 2.4 and int(t * 5) % 2                  # to make you look up
        self._slide(f, "Notify NYC")
        with pen(f) as d:
            if blink:
                d.rectangle((0, 0, W, 47), 0, 1)
                words(d, W / 2, 5, "Notify NYC", font(36, "New York", "bold"), 1, .5)
            rows = lines(d, 16, 60, W - 32, head, font(36, "New York", "bold"), 1, 3)
            small = font(24, "New York")
            room = (H - 40 - rows) // small.line
            first = clause(sentences(text, 2, small, W - 32, room), small, W - 32, room)
            shown = "\n".join(wrapped(first, small, W - 32))[:max(int(t * 40), 0)]                    # it comes in over the teletype
            for k, r in enumerate(shown.split("\n")[:room]):
                words(d, 16, rows + 8 + k * small.line, r, small)
            words(d, 16, H - 32, ago(a["sent"], self.now).capitalize(), font(24, "New York", "bold"))
            if len(self.notices) > 1:
                words(d, W - 16, H - 32, f"{n + 1} of {len(self.notices)}", font(24, "New York"), 1, 1)
        return f

    def _quiet(self, t):
        """A desk, a lamp, and a telephone that isn't ringing."""
        if "quiet" not in self.still:
            f = black()
            cone = shape([(110, 74), (170, 74), (262, 286), (18, 286)])
            f[cone] = pattern(.22)[cone]
            pool = shape((20, 270, 260, 300), "ellipse")
            f[pool] = pattern(.6)[pool]
            with pen(f) as d:
                d.polygon([(96, 74), (184, 74), (160, 44), (120, 44)], 1); d.line((140, 0, 140, 44), 1, 3)
                d.rectangle((0, 286, W, 290), 1)
            with pen(f) as d:
                d.polygon([(74, 286), (84, 236), (110, 206), (170, 206), (196, 236), (206, 286)], 1, 0)
                d.rounded_rectangle((62, 176, 218, 204), 14, 1, 0, 2)                                    # the receiver, on its hook
                d.polygon([(62, 192), (98, 192), (94, 222), (58, 222)], 1, 0); d.polygon([(182, 192), (218, 192), (222, 222), (186, 222)], 1, 0)
                d.rectangle((70, 190, 90, 196), 1); d.rectangle((190, 190, 210, 196), 1)
                d.ellipse((112, 216, 168, 272), 0); d.ellipse((130, 234, 150, 254), 1)
                for k in range(10):
                    a = -.6 + k * .5
                    x, y = 140 + 20 * np.cos(a), 244 + 20 * np.sin(a)
                    d.ellipse((x - 4, y - 4, x + 4, y + 4), 1)
                d.ellipse((190, 260, 201, 271), 0); d.ellipse((192, 262, 199, 269), 1)
                words(d, 278, 40, "All", font(72, "New York", "bold")); words(d, 278, 112, "quiet.", font(60, "New York", "bold"))
                y = 196
                if self.last:
                    words(d, 278, y, "The last call,", font(24, "New York")); words(d, 278, y + 28, ago(self.last["sent"], self.now), font(24, "New York", "bold"))
                else:
                    words(d, 278, y, "Not a word from", font(24, "New York")); words(d, 278, y + 28, "Notify NYC", font(24, "New York"))
                self.still["quiet"] = f
                if self.last:
                    large(d, W / 2, 302, self.last["headline"], W - 20, (24, 18), 1, .5)
        f = self.still["quiet"].copy()
        if t % 2 > 1.2:                                     # its message light, off and on
            f[262:270, 192:200] = False
        return f

    # -- the day ----------------------------------------------------------------

    def _board(self, t):
        """Three rows, that turn over one at a time."""
        day, f = self.days[0], black()
        self._slide(f, f"Today, {dt.date.fromisoformat(day['date']):%A}")
        for k, (kind, name, char) in enumerate(KINDS):
            y = 60 + k * 94
            turned = min(max((t - .25 * k) / .35, 0), 1)
            part = black()
            pic = art.fitted(char, 84, 66, night=True)
            ph, pw = pic[0].shape
            art.stamp(part, pic, 52 - pw // 2, y + 40 - ph // 2)
            with pen(part) as d:
                words(d, 108, y + 2, name, font(24, "New York"))
                large(d, 108, y + 28, self._put(kind, day), W - 116, (48, 36), 1, 0, "New York", "bold")
                if k < 2:
                    d.line((16, y + 87, W - 16, y + 87), 1)
            high = round(88 * turned)
            if high > 1:                                    # it flips down
                f[y + 44 - high // 2 + np.arange(high), :] = part[y + np.arange(high) * 88 // high, :]
        return f

    @staticmethod
    def _put(kind, day):
        got = says(kind, day)
        if kind == "parking":
            return {"On": "Move the car", "Off": "Leave the car"}.get(got, got)
        if kind == "trash":
            return {"On time": "Going out", "Late": "Running late", "Off": "Not today", "None": "Not today"}.get(got, got)
        return got

    def _stay(self, t):
        """The next holiday from moving the car."""
        day = dt.date.fromisoformat(self.off["date"])
        f = black()
        self._slide(f, "Don\u2019t Move the Car")
        car = art.cairo("\u00c5", 5, night=True)
        with pen(f) as d:
            words(d, W / 2, 62, "tomorrow" if (day - dt.date.today()).days == 1 else f"{day:%A}", font(60, "New York", "bold"), 1, .5)
            large(d, W / 2, 138, holiday(self.off) or "Parking rules are off", W - 24, (36, 24), 1, .5)
            d.rectangle((0, 304, W, 307), 1)                # the curb
            for x in range(-40, W, 60):
                d.line((x, 324, x + 30, 324), 1, 3)
            d.line((468, 198, 468, 304), 1, 4); d.rectangle((444, 186, 492, 236), 1)                    # the sign, for once ignored
            words(d, 468, 192, "NO", font(12), 0, .5); words(d, 468, 208, "PARK", font(12), 0, .5)
        h, w = car[0].shape
        art.stamp(f, car, 200 - w // 2, 304 - h)
        for k in range(3):                                  # it's asleep
            up = (t * .5 + k / 3) % 1
            with pen(f) as d:
                words(d, 300 + up * 60 + 6 * np.sin(up * 9), 236 - up * 60, "z", font((24, 24, 36)[int(up * 3)], "New York", "bold"))
        return f

    # -- by hand ----------------------------------------------------------------

    def more(self, n, age):
        if n < self.first_day:
            a = self.notices[n] if self.notices else self.last
            return a and self._whole(a)
        return self._week()

    def _whole(self, a):
        f = ~black()
        with pen(f) as d:
            y = lines(d, 14, 8, W - 28, plain(a["headline"]), font(24, "New York", "bold"), 0, 2)
            d.line((14, y + 3, W - 14, y + 3), 0, 2)
            paragraph(d, 14, y + 10, whole(a["words"]), W - 28, H - y - 14, (24, 18, 14), 0)
        return f

    def _week(self):
        """The next days: which ones are ordinary, and which aren't."""
        f = ~black()
        x = 176, 290, 400
        with pen(f) as d:
            for (_, name, _), at in zip((("", "Parking", ""), ("", "Trash", ""), ("", "Schools", "")), x):
                words(d, at, 8, name, font(24, "New York", "bold"), 0)
            d.line((12, 40, W - 12, 40), 0, 2)
            for k, day in enumerate(self.days[:7]):
                y = 48 + k * 41
                date = dt.date.fromisoformat(day["date"])
                odd = bool(day["parking"]["why"])
                if odd:
                    d.rectangle((8, y - 3, W - 8, y + 34), 0)
                words(d, 14, y, "Today" if not k else f"{date:%A}", font(24, "New York"), int(odd))
                for (kind, _, _), at in zip(KINDS, x):
                    words(d, at, y, says(kind, day), font(24, "New York", "bold" if day[kind]["why"] else ""), int(odd))
        return f
