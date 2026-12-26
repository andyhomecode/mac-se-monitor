"""Streets that are closed, for people who don't drive but like to know.

The parades and processions come with their routes, in marching ants, on a map of the blocks around. The rest is the Department of Transportation's weekly
list, a bridge or a highway at a time, on the sign behind a barricade. A click reads the permit, or all that the city says about it."""
import datetime as dt
import re

import numpy as np
from PIL import Image, ImageDraw

import art
import feeds
import icons
from paint import black, large, lines, pattern, pen, plain, words, wrapped
from scenes import reader
from scenes.around import capitals, clock, dated, named
from scenes.slides import Slides
from screen import H, W, bits, font

FPS, EACH, PARADES, SIGNS = 15, 8, 4, 4                     # seconds each, and at most how many of both
MAP = 0, 84, W, H - 84
STEPS = 2112                                                # a marching band's, to the mile: 30 inches each
SHORT = {"AVE": "Ave", "ST": "St", "BLVD": "Blvd", "PKWY": "Pkwy", "PL": "Pl", "RD": "Rd", "DR": "Dr", "EXPY": "Expwy", "TER": "Ter", "LN": "Ln", "CT": "Ct", "HWY": "Hwy", "SQ": "Sq", "PLZ": "Plaza", "TPKE": "Tpke"}
LONG = dict(SHORT, AVE="Avenue", ST="Street", BLVD="Boulevard", PKWY="Parkway", PL="Place", RD="Road", DR="Drive", EXPY="Expressway", TER="Terrace", LN="Lane", CT="Court", HWY="Highway", SQ="Square", TPKE="Turnpike")
SIDES = dict(E="East", W="West", N="North", S="South")


def ordinal(n):
    return f"{n}{'th' if n % 100 in (11, 12, 13) else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def said(street, long=False):
    """The city map's "E 106 ST" as "E 106th St", or "East 106th Street"."""
    got = street.split()
    out = [ordinal(int(w)) if w.isdigit() else (SIDES[w] if long else w) if w in SIDES else (LONG if long else SHORT).get(w, w.capitalize()) if n else w.capitalize() for n, w in enumerate(got)]
    return " ".join(out)


def what(c):
    """(how much it matters, least first; what's happened to the street)"""
    text = c["words"].lower()
    one_way = "not at the same time" in text
    lane = re.search(r"\b(one|two|three|single|double)[ -]lanes?\b(?! (?:of traffic|in each|will remain))", text)
    if c["event"]:
        return 0, "Streets closed"
    if re.search(r"\bfull(?:y)? (?:\w+ )?clos", text):
        return 1, "Closed one way" if one_way else "Closed"
    if re.search(r"\bexit\b[^.]{0,60}\bclosed", text):
        return 2, "Exit closed"
    if "sidewalk" in text and not lane and not re.search(r"lanes?\b[^.]{0,30}\bclosed", text):
        return 9, "Sidewalk closed"
    if lane:
        return 3, {"two": "Two lanes closed", "double": "Two lanes closed", "three": "Three lanes closed"}.get(lane[1], "One lane closed")
    return 4, "Lane closed" if re.search(r"lanes?[^.]{0,60}closed", text) else "Road work"


def hours(text):
    """ "1 AM to 5 AM", the first it says."""
    m = re.search(r"(\d{1,2}(?::\d\d)?)\s*([ap]m)\s*(?:to|-|until)\s*(\d{1,2}(?::\d\d)?)\s*([ap]m)", text, re.I)
    return f"{m[1]} {m[2].upper()} to {m[3]} {m[4].upper()}".replace("12:01 AM", "midnight").replace("12 AM", "midnight") if m else ""


def called(place):
    """A place without its small print: "Southbound Henry Hudson Parkway (HHP) to West 79th Street" is "Henry Hudson Parkway"."""
    text = re.sub(r"\s*\([^)]*\)|^(?:North|South|East|West)bound\s+|\s+20\d\d$", "", plain(place))
    return re.split(r"\s+(?:over|between|to|from|at)\s+", text)[0].strip(" -,")


def until(c, today):
    last = c["ends"] and dt.date.fromisoformat(c["ends"])
    if not last or last < today:
        return ""
    return "today only" if last == today and c["starts"] == c["ends"] else "until today" if last == today else f"until {last:%A}" if (last - today).days < 7 else f"until {last:%B %-d}" + (f", {last.year}" if (last - today).days > 330 else "")


class Streets(Slides):
    name, fps = "streets", FPS
    extra_for = 10
    uses, needs, any_of = ("street_closures", "parade_routes"), (), ("street_closures", "parade_routes")
    box, enter, title = None, "barn door", "Streets"
    loading = "Putting out the cones\u2026", art.bigger(icons.BARRICADE)

    def __init__(self, sample=False, when=None):
        self.now = dt.datetime.now()
        parades = [p for p in (feeds.maybe("parade_routes", sample) or {}).get("parades", ()) if p["ends"] > self.now.timestamp()]
        names, self.parades = [], []
        for p in sorted(parades, key=lambda p: (p["kind"] != "Parade", p["starts"])):
            name = re.sub(r"^\d+(?:st|nd|rd|th) Annual\s+", "", named(p["name"]))
            key = name.lower().replace(" procession", "").replace(" parade", "")
            if len(names) < PARADES and not any(key == k and p["borough"] == b for k, b in names) and not (p["kind"] != "Parade" and any(key in k or k in key for k, _ in names)):
                names.append((key, p["borough"]))
                self.parades.append(dict(p, called=name))
        self.parades.sort(key=lambda p: p["starts"])
        signs = sorted(((what(c), c) for c in (feeds.maybe("street_closures", sample) or {}).get("closures", ())), key=lambda x: x[0][0])
        signs = [(w[1], c) for w, c in signs if w[0] < 9][:SIGNS]
        first = [s for s in signs if s[1]["event"]]
        self.order = [("sign", s) for s in first] + [("parade", p) for p in self.parades] + [("sign", s) for s in signs if not s[1]["event"]]
        if not self.order:
            raise feeds.Nothing("every street's open")
        self.maps, self.pages = {}, {}
        self.lay_out([lambda t, n=n: self._sign(n, t) if self.order[n][0] == "sign" else self._parade(n, t) for n in range(len(self.order))], EACH)

    # -- barricades ---------------------------------------------------------------

    def _sign(self, n, t):
        happened, c = self.order[n][1]
        if n not in self.maps:
            f = black()
            y, x = np.mgrid[0:H, 0:W]
            with pen(f) as d:
                for left in (76, 424):                      # its legs
                    d.rectangle((left, 214, left + 12, 334), 1); d.rectangle((left - 26, 330, left + 38, 335), 1)
                d.rounded_rectangle((12, 8, W - 13, 222), 14, 1); d.rounded_rectangle((18, 14, W - 19, 216), 10, None, 0, 3)
            for top, tall in ((246, 34), (292, 28)):
                f[top - 4:top + tall + 4, 16:W - 16] = False
                f[top:top + tall, 20:W - 20] = ((x + y) // 22 % 2 == 0)[top:top + tall, 20:W - 20]
            with pen(f) as d:
                name = called(c["place"])
                big = next((font(s, "New York", "bold") for s in (48, 36, 24) if len(wrapped(name, font(s, "New York", "bold"), W - 60)) < 2 + (s < 48)), font(24, "New York", "bold"))
                first = dt.date.fromisoformat(c["starts"]) if c["starts"] else None
                if c["event"]:                              # the day it's about, not the days without any digging around it
                    m = re.search(r"(January|February|March|April|May|June|July|August|September|October|November|December) (\d+)\w*,? (\d{4})", c["words"])
                    day = dt.datetime.strptime(" ".join(m.groups()), "%B %d %Y") if m else None
                    small = dated(day, self.now) if day else ""
                else:
                    small = ", ".join(s for s in (hours(c["words"]), f"from {first:%A}" if first and 0 < (first - self.now.date()).days < 7 else until(c, self.now.date())) if s)
                rows = wrapped(name, big, W - 60)[:2]
                body = font(36, "New York")
                high = big.line * len(rows) + 10 + body.line + (34 if small else 0)
                top = 115 - high // 2
                for r in rows:
                    words(d, W / 2, top, r, big, 0, .5)
                    top += big.line
                d.line((60, top + 4, W - 60, top + 4), 0, 2)
                large(d, W / 2, top + 10, happened, W - 60, (36, 24), 0, .5)
                if small:
                    large(d, W / 2, top + 12 + body.line, small[0].upper() + small[1:], W - 60, (24, 18), 0, .5, style="bold")
            self.maps[n] = f
        f = self.maps[n].copy()
        with pen(f) as d:                                   # its lamps, by turns
            for k, x in enumerate((40, W - 41)):
                on = int(t * 1.6) % 2 == k
                d.ellipse((x - 14, 220, x + 14, 248), 0); d.ellipse((x - 11, 223, x + 11, 245), int(on), 1, 2)
                if on:
                    for a in np.arange(0, 6.3, np.pi / 4):
                        if np.sin(a) > -.8:
                            continue
                        d.line((x + 15 * np.cos(a), 234 + 15 * np.sin(a), x + 21 * np.cos(a), 234 + 21 * np.sin(a)), 1, 2)
        return f

    # -- parades --------------------------------------------------------------------

    def _map(self, n):
        """(the streets, the route's points on the screen, the labels)"""
        p = self.order[n][1]
        path = np.array([q for leg in p["route"] for q in leg["path"]], float)
        flat = np.array([np.cos(np.radians(path[:, 1].mean())), -1])
        x, y, w, h = MAP
        low, high = (path * flat).min(0), (path * flat).max(0)
        scale = min((w - 130) / max(high[0] - low[0], 1e-4), (h - 60) / max(high[1] - low[1], 1e-4))
        at = lambda q: (np.asarray(q, float) * flat - (low + high) / 2) * scale + (x + w / 2, y + h / 2)
        im = Image.new("1", (W, H))
        d = ImageDraw.Draw(im)
        for line in p["streets"]:
            d.line([tuple(q) for q in at(line)], 1, 2)
        f = bits(im) & pattern(.5)                         # quiet, so the route isn't
        way = at(path)
        with pen(f) as d:
            d.line([tuple(q) for q in way], 0, 17, joint="curve")
            taken, small = [], font(24, "New York", "bold")
            for leg in sorted(p["route"], key=lambda leg: -len(leg["path"])):                         # its streets' names, where there's room
                q = at(leg["path"])
                mid = (q[0] + q[-1]) / 2
                text = re.sub(r"^[EWNS] (?=\d)", "", said(leg["street"]))
                wide = small.getlength(text)
                go = q[-1] - q[0]
                if np.hypot(*go) < 34:
                    continue
                steep = abs(go[1]) > abs(go[0])
                for sx, sy in ((1, 0), (-1, 0), (0, -1), (0, 1)) if steep else ((0, -1), (0, 1), (1, 0), (-1, 0)):
                    lean = abs(go[0] / go[1]) * 14 if steep and go[1] else abs(go[1] / go[0]) * wide / 2 if go[0] else 0
                    cx, cy = mid[0] + sx * (wide / 2 + 16 + lean), mid[1] + sy * (26 + min(lean, 30))
                    box = cx - wide / 2 - 4, cy - 14, cx + wide / 2 + 4, cy + 14
                    over = any(box[0] < b[2] and b[0] < box[2] and box[1] < b[3] and b[1] < box[3] for b in taken)
                    inside = ((way[:, 0] > box[0] - 8) & (way[:, 0] < box[2] + 8) & (way[:, 1] > box[1] - 8) & (way[:, 1] < box[3] + 8)).any()
                    if not over and not inside and box[0] > 2 and box[2] < W - 2 and box[1] > y + 2 and box[3] < H - 2:
                        d.rectangle(box, 0)
                        words(d, cx, cy - 14, text, small, 1, .5)
                        taken.append(box)
                        break
        f[:y] = False
        long = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(way, axis=0).T))])
        s = np.arange(0, long[-1], 1.)
        return f, np.column_stack([np.interp(s, long, way[:, 0]), np.interp(s, long, way[:, 1])])

    def _parade(self, n, t):
        p = self.order[n][1]
        if n not in self.maps:
            f, dots = self._map(n)
            starts = dt.datetime.fromtimestamp(p["starts"])
            where = "the Bronx" if p["borough"] == "Bronx" else p["borough"]
            with pen(f) as d:
                d.rectangle((0, 0, W, 47), 1)
                large(d, W / 2, 5 if font(36, "New York", "bold").getlength(p["called"]) < W - 16 else 10, p["called"], W - 16, (36, 24, 18), 0, .5, style="bold")
                large(d, W / 2, 50, f"{'Now' if starts < self.now else dated(starts, self.now) + ', ' + clock(starts)}, {where}", W - 16, (24, 18), 1, .5)
                d.line((0, 82, W, 82), 1)
            self.maps[n] = f, dots
        still, dots = self.maps[n]
        f = still.copy()
        far = int(len(dots) * min(t / 1.8, 1))
        k = np.arange(far)
        some = dots[:far][(k - int(t * 26)) % 16 < 10]      # marching ants, going the way the parade does
        with pen(f) as d:
            for x, y in some:
                d.rectangle((x - 3, y - 3, x + 3, y + 3), 1)
            x, y = dots[0]                                  # where it starts, and where it stops
            d.ellipse((x - 10, y - 10, x + 10, y + 10), 0, 1, 3)
            if t > 1.8:
                x, y = dots[-1]
                d.rectangle((x - 11, y - 11, x + 11, y + 11), 0)
                for a in range(4):
                    for b in range(4):
                        if (a + b) % 2 == 0:
                            d.rectangle((x - 10 + a * 5, y - 10 + b * 5, x - 6 + a * 5, y - 6 + b * 5), 1)
                d.rectangle((x - 11, y - 11, x + 10, y + 10), None, 1)
        return f

    # -- by hand --------------------------------------------------------------------

    def more(self, n, age):
        if n not in self.pages:
            kind, it = self.order[n]
            if kind == "sign":
                c = it[1]
                rows = [r for line in plain(c["words"].replace("\n", "|")).split("|") for r in (line, "")][:-1]
                self.pages[n] = reader.Page("Department of Transportation", called(c["place"]), plain(c["area"]).replace("/", " and "), rows)
            else:
                a, b = (dt.datetime.fromtimestamp(it[k]) for k in ("starts", "ends"))
                on = [said(leg["street"], True) for leg in it["route"]]
                way = on[0] if len(on) == 1 else ", then ".join(on[:-1]) + f", and ends on {on[-1]}"
                self.pages[n] = reader.Page("Permit", it["called"], f"{a:%A, %B %-d}, {clock(a)} to {clock(b)}",
                                            [f"It goes along {way}.", "", f"That's {it['miles']:.1f} miles, or {int(round(it['miles'] * STEPS, -2)):,} steps for a marching band."])
        self.open_for = self.pages[n].long
        return self.pages[n].at(age)
