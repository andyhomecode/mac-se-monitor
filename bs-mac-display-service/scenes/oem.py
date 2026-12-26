"""New York City Emergency Management, whose whole job is that you never have to think about them.

What they're telling the city now, in Notify NYC's words, on the slide a television station would have put up. When there's nothing, the telephone
on their desk, not ringing. Then the three things everyone wants to know: whether to move the car, whether the trash goes out, and whether there's school;
and the next day that's different. A click reads the whole notice, in a window that scrolls down by itself, or the week ahead."""
import datetime as dt
import re
import time

import numpy as np
from PIL import Image, ImageDraw

import art
import feeds
import logos
import macui
from alarms import tidy
from paint import ago, black, large, lines, pattern, pen, plain, sentences, shape, words, wrapped
from scenes.slides import Slides
from screen import H, W, bits, font

FPS, EACH, MOST = 15, 9, 3                                  # notices shown, at most
NEWS = 24 * 3600                                            # seconds a notice stays up. The city takes them down after two hours
PAPER = 5, 5, W - 12, H - 12                                # the window with the whole of one
REST, OPEN = 4, 30                                          # seconds it waits before it scrolls, and after; and that anything opened stays open, at least
BOROUGHS = dict(BK="Brooklyn", BX="the Bronx", MN="Manhattan", QN="Queens", SI="Staten Island")
LABELS = r"What|Where|When|Hazards|Description|(?:Protective|Preparedness) Actions"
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


DATE = r"(\d{1,2})([/-])(\d{1,2})(?:\3(\d{4}))?(?![\d/-])"


def days(text, now, bare=False):
    """The city's dates as people say them: "7:00 AM on 12/29" is "7 AM Tuesday". bare: the text is only a time, so every date in it is one of those."""
    today = dt.date.fromtimestamp(now)

    def said(m):
        try:
            day = dt.date(int(m[5] or today.year), int(m[2]), int(m[4]))
        except ValueError:
            return m[0]                                     # 24/7
        if not m[5] and (day - today).days < -180:
            day = day.replace(year=today.year + 1)
        away = (day - today).days
        if not -2 < away < 7 or (m[3] == "-" and not m[5]):
            return m[0]
        near = {-1: "yesterday", 0: "today", 1: "tomorrow"}
        if m[1][:2].lower() == "to":                        # "tomorrow, 7/4", which it won't be by then
            return near.get(away, f"on {day:%A}")
        return near[away] if away < 1 else m[1] + f"{day:%A}"
    text = re.sub(r"\b(\d{1,2}):00 ([AP]M)\b", r"\1 \2", text)
    text = re.sub(rf"\b(on |(?:today|tonight|tomorrow),? ){'?' if bare else ''}{DATE}", lambda m: said(m) if m[1] else said([m[0], "", *m.groups()[1:]]), text)
    return re.sub(r"([AP]M) on (?=[A-Z])", r"\1 ", text)


def called(headline):
    """A headline without its codes: "Con Edison Power Outage - (QN)" is "Con Edison Power Outage, Queens"."""
    text = re.sub(r"[\x00-\x1f]", "-", headline)
    where = re.search(r"\s*-?\s*\(([A-Z./ ,]+)\)\s*$", text)
    names = [BOROUGHS.get(c[:2]) for c in re.split(r"[/,] ?", where[1])] if where else []
    if where and (all(names) or where[1] == "NYC"):
        text = text[:where.start()]
    parts = [p for p in re.split(r"\s+-+\s*|\s*-+\s+", text) if p and not re.fullmatch(r"[\d/ &,-]+", p)]
    return ": ".join(parts[:2] or [headline]) + "".join(f", {p}" for p in [*parts[2:], *(names if all(names) else ())])


def body(a):
    """All of a notice, a line at a time, but for when it was sent and how to have it in Yiddish."""
    text = a.get("text") or re.sub(rf"\s+(?=(?:{LABELS}):)|\s+(?=- [A-Z])", "\n", a["words"])
    text = re.sub(r"(?:Notification|Silver Alert|Amber Alert) issued [\d/-]+ at [\d:]+ [AP]M\.?\s*", "", re.split(r"\s*To view this message", text)[0])
    return re.sub(r"\n{3,}", "\n\n", text).strip().split("\n")


def brief(a, now):
    """(when, what to expect), for reading from the couch. The first is empty if the city didn't say it by itself."""
    said = dict(m.groups() for m in (re.match(rf"({LABELS}):\s*(.+)", line) for line in body(a)) if m)
    text = said.get("Hazards") if said.get("When") else " ".join(body(a))
    text = re.sub(r"\bvisit (?:https?://|www\.)\S+ or ", "", text or " ".join(body(a)))
    return days(said.get("When", ""), now, True), tidy(days(text, now))


class OEM(Slides):
    name, fps = "oem", FPS
    uses, needs, any_of = ("city_alerts", "city_day"), (), ("city_alerts", "city_day")
    box, enter, title = None, "wipe", "Emergency Management"
    splash, splash_for = staticmethod(logos.big_apple), 1

    def __init__(self, sample=False, when=None):
        self.now = time.time()
        said = feeds.maybe("city_alerts", sample)
        days = (feeds.maybe("city_day", sample) or {}).get("days", ())
        self.days = [d for d in days if d["date"] >= str(dt.date.today())]
        past = (said or {}).get("recent") or (said or {}).get("alerts") or []
        self.notices = [a for a in past if self.now - a["sent"] < NEWS][:MOST]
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
        when, text = brief(a, self.now)
        blink = t < 2.4 and int(t * 5) % 2                  # to make you look up
        self._slide(f, "Notify NYC")
        with pen(f) as d:
            if blink:
                d.rectangle((0, 0, W, 47), 0, 1)
                words(d, W / 2, 5, "Notify NYC", font(36, "New York", "bold"), 1, .5)
            head, small = called(a["headline"]), font(24, "New York")
            for size in 36, 24:                             # the headline makes way for the first sentence, whose end can be "has been canceled"
                big = font(size, "New York", "bold")
                room = (H - 48 - 58 - big.line * len(wrapped(head, big, W - 32)[:3])) // small.line - bool(when)
                fits = wrapped(sentences(text, 2, small, W - 32, room), small, W - 32)
                if len(fits) <= room:
                    break
            rows = lines(d, 16, 58, W - 32, head, big, 1, 3)
            if when:
                rows = lines(d, 16, rows + 4, W - 32, when[0].upper() + when[1:], font(24, "New York", "bold"), 1, 1)
            if len(fits) > room:
                fits = fits[:room - 1] + [fits[room - 1].rstrip(",;:") + "\u2026"]
            shown = "\n".join(fits)[:max(int(t * 40), 0)]    # it comes in over the teletype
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
                    large(d, W / 2, 302, called(self.last["headline"]), W - 20, (24, 18), 1, .5)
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
        self.open_for = OPEN
        if n < self.first_day:
            a = self.notices[n] if self.notices else self.last
            return a and self._whole(a, age)
        return self._week()

    def _paper(self, a, width):
        """The whole notice, as long as it takes."""
        rows, y = [], 10
        for text, style, size in ((called(a["headline"]), "bold", 36), (f"Sent {ago(a['sent'], self.now)}", "", 18), ("", "", 0), *((line, "", 24) for line in body(a))):
            if not text:
                y += 12
                continue
            f, dot = font(size, "New York", style), text.startswith("- ")
            for k, row in enumerate(wrapped(text[2:] if dot else text, f, width - 20 * dot)):
                rows.append((20 * dot, y, row, f, dot and not k))
                y += f.line
            y += 4
        im = Image.new("1", (width + 4, y + 10), 1)
        d = ImageDraw.Draw(im)
        d.fontmode = "1"
        for x, top, row, f, dot in rows:
            words(d, x, top, row, f, 0)
            if dot:
                d.ellipse((4, top + f.line // 2 - 3, 10, top + f.line // 2 + 3), 0)
        return bits(im)

    def _whole(self, a, age):
        """It goes down by itself, a dot at a time, about as fast as it's read, and stops at the end."""
        x, y, w, h = PAPER
        left, top, high = x + 14, y + macui.TITLE_H, h - macui.TITLE_H - 1
        key = a["headline"], a["sent"]
        if key not in self.still:
            self.still[key] = self._paper(a, w - macui.SCROLL_H - 28)
        paper = self.still[key]
        far = max(len(paper) - high, 0)
        down = min(max(int((age - REST) * FPS), 0), far)
        self.open_for = max(OPEN, far / FPS + 2 * REST + 2)
        f = pattern(.5).copy()
        macui.window(f, *PAPER, "Notify NYC")
        if far:
            macui.scroll_bar_down(f, x + w - macui.SCROLL_H, top - 1, high + 2, down / far)
        part = paper[down:down + high]
        f[top:top + len(part), left:left + part.shape[1]] = part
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
