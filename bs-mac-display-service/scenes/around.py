"""What's on around New York, on posters pasted to a construction site's fence, over the last ones.

It's all from the city's list of permits, which has everything on it: lawns being closed, weddings, a hundred jogs. Only what anybody can go and see
gets a poster, picked by the words in its name, the odder the better. A click reads the permit: the exact place, and which streets close."""
import datetime as dt
import re

import numpy as np

import art
import feeds
import icons
from paint import black, large, lines, pattern, pen, plain, shape, words, wrapped
from scenes.slides import Slides
from screen import H, W, font

FPS, EACH, MOST = 15, 6, 8                                  # seconds a poster stays, and how many of them there are
SLAP = .2                                                   # seconds to paste one up
SHEETS = ((58, 12, 396, 318), (46, 18, 410, 306), (66, 8, 384, 322), (52, 14, 404, 312))              # where the posters go: never quite over the last one

# (how good, what's in its name, its picture from Cairo). The first that's right is the one. Under all of them: no poster
SORTS = [(int(good), re.compile(rf"\b(?:{what})", re.I), char) for good, what, char in (
    (9, "good riddance", "|"), (9, "polar bear|plunge", "I"), (8, "confetti", "8"), (8, "fireworks", "u"), (8, "three kings", "8"), (7, "parade", "&"), (7, "marathon", "<"),
    (7, "carnival|street fair|festival|feast", "!"), (7, "meteor|astronomy|stargaz|eclipse", "8"), (7, "mushroom", "mushroom"), (7, "owl", "U"), (6, "procession", "{"), (6, "seal|whale", '"'),
    (6, "puppet", "z"), (6, "mulchfest", "L"), (6, "chess", "f"), (6, "kite|model (?:plane|aircraft|helicopter)", "+"), (6, "tree lighting|treelighting", "L"), (5, "bird", "~"), (5, "dog|canine|howl", "z"),
    (5, "concert|jazz|orchestra|philharmonic|symphony|opera|choir|carol|sing", "&"), (5, "dance|salsa|tango", "A"), (5, "campfire|fire making", "|"), (5, "movie|film|cinema", "D"), (5, "market|bazaar|fair\\b", ">"),
    (4, "trivia|mystery|detective", "?"), (4, "5k|10k|race|run\\b|jog", "<"), (4, "art\\b|paint|mural|craft", "i"), (4, "hike|walk|tour", "N"), (4, "flower|garden|plant", "Y"), (4, "fish|angl", '"'), (3, "holiday|christmas|menorah|santa", "L"))]
# What the list has that isn't for a poster: work, private things, and what's only paper
NEVER = re.compile(r"clos(?:ed|ure)|construct|renovat|mainten|repair|install|load.?(?:in|out)|de-?install|permit|test event|amplified|lawn|greenmarket|grownyc|farm ?stand|celebration$|party$|birthday|wedding|vows|ceremony"
                   r"|engagement|proposal|picnic|shower$|baby shower|anniversary|memorial|vigil|funeral|protest|rally|demonstration|outreach|medical|sexual|health|after.?(?:school|care)|learning|school\b|camp\b|class\b|training|clinic|practice"
                   r"|volunteer|stewardship|helpers|restoration|tree care|tabling|activation|promotion|sampling|gala|photo|shoot|production|miscellaneous|open run|giveaway|displays|creche", re.I)


def _mushroom(s, l):
    s([(12, 13), (19, 13), (21, 27), (10, 27)]); s([(1, 14), (2, 8), (7, 3), (15, 1), (23, 3), (28, 8), (30, 14), (24, 16), (7, 16)], 0)
    for x, y in ((8, 7), (18, 4), (23, 10), (14, 10)):
        s((x - 2, y - 2, x + 2, y + 2), 1, "ellipse")


OURS = {"mushroom": art._draw(32, 28, _mushroom)}           # Cairo hasn't one


def picture(char, w, h, night):
    if char not in OURS:
        return art.fitted(char, w, h, night)
    ink, mask = OURS[char]
    return art.bigger((ink if not night else mask & ~ink, mask), max(min(w // mask.shape[1], h // mask.shape[0]), 1))


SMALL = {"of", "the", "at", "in", "on", "and", "for", "de", "la", "del", "a", "to", "by", "with"}
AS_IS = {"NYC", "NYE", "NYRR", "5K", "10K", "II", "III", "FDR", "LGBTQ", "USA"}
BOROUGHS = {"Bronx": "the Bronx"}


def capitals(text):
    """A title in ordinary capitals, however it was typed."""
    out = []
    for n, w in enumerate(text.split()):
        bare = w.strip("(),.:;").upper()
        out.append(w.upper() if bare in AS_IS else w.lower() if n and w.lower() in SMALL else "-".join(p[:1].upper() + (p[1:].lower() if p.isupper() else p[1:]) for p in w.split("-")))
    return " ".join(out)


def worth(name):
    """(how good, its picture)"""
    return next(((good, char) for good, what, char in SORTS if what.search(name)), (0, ""))


def named(name):
    """What to call it. People type anything into a form: years, dates, numbers to find it by, two things at once."""
    name = plain(name)
    name = max(re.split(r"\s*;\s*", name), key=lambda part: worth(part)[0])
    name = re.sub(r"^\s*(?:\d+\s*-\s*|\d{4}[./]\d+[./]\d+\s*|\d+[./]\d+\s+)", "", name)
    name = re.sub(r"\bNew Years\b", "New Year\u2019s", name, flags=re.I)
    name = re.sub(r"\bNY[DE]\b\s*(?=\w)", "", re.sub(r"\s*\b20[23]\d\b", "", name))
    name = re.sub(r"^Kids\W? Week:\s*|^Astronomy:\s*|\s*\([^)]*\)?$|,\s*\d+k.*$|^the\s+(?=.*marathon)", "", name, flags=re.I)
    return capitals(re.sub(r"\s+", " ", name).strip(" -,.:"))


def located(e):
    """A park's name, or a street's."""
    place = plain(e["place"]).split(",")[0]
    if ":" in place:
        place = place.split(":")[0]
    else:
        place = place.split(" between ")[0]
        place = re.sub(r"\b(\d+)(?= (?:street|avenue|road|place|drive)\b)", lambda m: m[1] + ("th" if m[1][-2:] in ("11", "12", "13") else {"1": "st", "2": "nd", "3": "rd"}.get(m[1][-1], "th")), place, flags=re.I)
    return capitals(re.sub(r"\s*&\s*Boardwalk| and Orchard Beach| Corona Park|\s*\(.*", "", place, flags=re.I).strip())


def clock(t):
    return "noon" if (t.hour, t.minute) == (12, 0) else f"{t:%-I %p}" if not t.minute else f"{t:%-I:%M %p}"


def dated(t, now):
    days = (t.date() - now.date()).days
    return "Today" if days < 1 else "Tomorrow" if days == 1 else f"{t:%A}" if days < 7 else f"{t:%a, %b %-d}"


def choose(events, now):
    """The ones to put up, soonest first. No name twice, no more than two of a kind, and one race."""
    found, names, sorts = [], set(), {}
    for e in events:
        if e["ends"] < now.timestamp() or NEVER.search(plain(e["name"]).split(";")[-1]) and not re.search("good riddance|confetti|meteor", e["name"], re.I):
            continue
        name = named(e["name"])
        good, char = worth(name)
        if not good:
            continue
        starts = dt.datetime.fromtimestamp(e["starts"])
        good += (e["days"] == 1) * 2 - (e["days"] > 5) * 3 - (starts - now).days / 7
        found.append((good, e, name, char))
    out = []
    for good, e, name, char in sorted(found, key=lambda x: -x[0]):
        key = re.sub(r"\W", "", name.lower())
        if key in names or sorts.get(char, 0) == (1 if char == "<" else 2):
            continue
        names.add(key)
        sorts[char] = sorts.get(char, 0) + 1
        out.append((e, name, char))
    return sorted(out[:MOST], key=lambda x: max(x[0]["starts"], now.timestamp()))


class Around(Slides):
    name, fps = "around", FPS
    extra_for = 7
    uses = needs = "events",
    box, enter, title = None, "barn door", "Around Town"
    loading = "Post no bills\u2026", art.bigger(icons.POSTER)

    def __init__(self, sample=False, when=None):
        d, _, _ = feeds.facts("events", sample, when)
        self.now = dt.datetime.now()
        self.events = choose(d["events"], self.now)
        if not self.events:
            raise feeds.Nothing("no posters")
        self.walls = [self._fence()]
        for n in range(2 * len(self.events)):               # twice around, so the first has the last one under it
            f = self.walls[-1].copy()
            self._paste(f, n % len(self.events))
            self.walls.append(f)
        self.lay_out([lambda t, n=n: self._look(n, t) for n in range(len(self.events))], EACH)

    @staticmethod
    def _fence():
        """Plywood, painted, with a stencil."""
        f = pattern(.16).copy()
        rng = np.random.default_rng(42)
        with pen(f) as d:
            for x in range(0, W + 1, 128):
                d.line((x, 0, x, H), 0, 4); d.line((x + 3, 0, x + 3, H), 1)
                for y in range(16, H, 62):
                    for nx in (x + 11, x + 120):
                        d.ellipse((nx, y, nx + 3, y + 3), 1)
            for _ in range(26):                             # grain
                x, y = rng.integers(0, W), rng.integers(0, H)
                d.arc((x - 9, y - 40, x + 9, y + 40), 100, 260, 0)
        return f

    def _look(self, n, t):
        at = n + len(self.events)
        if t >= SLAP:
            return self.walls[at + 1].copy()
        f = self.walls[at].copy()                           # coming up from below, with its shadow
        x, y, w, h = SHEETS[n % len(SHEETS)]
        up = round((1 - t / SLAP) * 220)
        whole = self.walls[at + 1][y:y + h, x:x + w]
        show = max(min(H - y - up, h), 0)
        f[max(y + up - 6, 0):H, x + 8:x + w + 8] = False
        f[y + up:y + up + show, x:x + w] = whole[:show]
        return f

    def _paste(self, f, n):
        """One poster. There are four sorts of them, as if by four printers."""
        e, name, char = self.events[n]
        x, y, w, h = SHEETS[n % len(SHEETS)]
        starts, style = dt.datetime.fromtimestamp(e["starts"]), n % 4
        on = starts < self.now
        day = "Now" if on else dated(starts, self.now)
        when = f"until {dated(dt.datetime.fromtimestamp(e['ends']), self.now)}" if on and e["days"] > 1 else clock(starts) if (starts.hour, starts.minute) > (0, 1) else "all day"
        where = located(e)
        if plain(e["borough"]) and "manhattan" not in e["borough"].lower() and e["borough"].lower() not in where.lower():
            where += ", " + BOROUGHS.get(e["borough"], e["borough"])
        dark = style == 1
        ink, paper = int(dark), int(not dark)
        with pen(f) as d:
            d.rectangle((x + 5, y + 6, x + w + 4, y + h + 5), 0)
            d.rectangle((x, y, x + w - 1, y + h - 1), paper, 0)
            if dark:
                d.rectangle((x, y, x + w - 1, y + h - 1), None, 1); d.rectangle((x + 6, y + 6, x + w - 7, y + h - 7), None, 1, 2)
            mid, face = x + w // 2, ("New York", "Chicago", "New York", "Athens")[style]
            top = y + 10
            sizes = dict(Chicago=(48, 36, 24), Athens=(54, 36)).get(face, (60, 48, 36, 24))
            line = day if not on and e["ends"] - e["starts"] > 8 * 3600 else f"{day}, {when}"            # a permit that long starts with setting up
            if style in (0, 3):                             # a bar across the top
                d.rectangle((x, y, x + w - 1, y + 54), 0)
                large(d, mid, y + 5, line, w - 16, (36, 24), 1, .5, style="bold")
                top = y + 62
            else:
                top += large(d, mid, top, line, w - 28, (36, 24), ink, .5, style="bold") + 4
                d.rectangle((x + 14, top, x + w - 15, top + 3), ink)
                top += 10
            foot = font(24, "New York", "bold")
            rows = [where] if foot.getlength(where) <= w - 24 else where.split(", ")[:2]
            rows = [r if foot.getlength(r) <= w - 24 else wrapped(r, foot, w - 24)[0] for r in rows]
            low = y + h - 8 - foot.line * len(rows)
            for k, r in enumerate(rows):
                words(d, mid, low + k * foot.line, r, foot, ink, .5)
            if style == 2:
                d.rectangle((x + 14, low - 6, x + w - 15, low - 3), ink)
                low -= 8
            # the name, as large as leaves room for a picture
            small = picture(char, 1, 1, dark)
            for s in sizes:
                big = font(s, face, "bold" if face == "New York" else "")
                rows = wrapped(name, big, w - 24)
                left = low - top - big.line * len(rows)
                if left > max(2 * small[0].shape[0] + 14, 66) and all(big.getlength(r) <= w - 24 for r in rows):
                    break
        tall = low - top - big.line * len(rows)
        pic = picture(char, w - 60, max(tall - 12, 18), night=dark)
        ph, pw = pic[0].shape
        first = style % 2 == 0                              # the picture above the name, or below
        at = top + (tall - ph) // 2 + (0 if first else big.line * len(rows))
        art.stamp(f, pic, mid - pw // 2, at)
        side = (w - pw) // 2 - 34
        if side > 40 and style != 2:                        # rays, either side of it
            with pen(f) as d:
                for way in (-1, 1):
                    for k in range(-2, 3):
                        a, b = mid + way * (pw // 2 + 18), mid + way * (pw // 2 + 18 + side * (1 - abs(k) * .1))
                        d.line((a, at + ph / 2 + k * min(ph, 90) / 10, b, at + ph / 2 + k * min(tall / 2 - 6, 60) / 2), ink, 3)
        with pen(f) as d:
            y0 = top + (tall if first else 0)
            for k, r in enumerate(rows):
                words(d, mid, y0 + k * big.line, r, big, ink, .5)

    def more(self, n, age):
        """The permit, stuck on top."""
        e, name, _ = self.events[n]
        f = self.walls[n + len(self.events) + 1].copy()
        a, b = dt.datetime.fromtimestamp(e["starts"]), dt.datetime.fromtimestamp(e["ends"])
        x, y, w, h = 26, 26, 460, 290
        where = plain(e["place"])
        first, _, spot = where.split(" ,")[0].partition(": ")
        exact = capitals(spot or first)
        body, big = font(24, "New York"), font(24, "New York", "bold")
        with pen(f) as d:
            d.rectangle((x + 5, y + 6, x + w + 5, y + h + 6), 0); d.rectangle((x, y, x + w, y + h), 1, 0, 2)
            d.rectangle((x + 5, y + 5, x + w - 5, y + h - 5), None, 0)
            d.ellipse((x + w // 2 - 5, y + 9, x + w // 2 + 5, y + 19), 0)                                # its staple
            words(d, x + w // 2, y + 20, "Permit", font(36, "New York", "bold"), 0, .5)
            d.line((x + 16, y + 68, x + w - 16, y + 68), 0, 2)
            top = y + 76
            hours = f"{clock(a)} to {clock(b)}" if a.date() == b.date() or e["days"] > 1 else f"from {clock(a)}"
            if (a.hour, a.minute) <= (0, 1):
                hours = "all day"
            top = lines(d, x + 18, top, w - 36, f"{a:%A, %B %-d}, {hours}", big, 0, 2)
            left = f"For {e['days']} days. " if e["days"] > 1 else ""
            closes = e["closes"].lower()
            left += {"full street closure": "The street closes to cars. ", "pedestrian plaza": "", "": ""}.get(closes, f"{closes.capitalize()}. " if closes else "")
            rows = (y + h - 12 - top) // body.line
            exact = re.sub(r"\bBetween\b", "between", exact)
            text = left + exact
            got = wrapped(text, body, w - 36)
            for k, r in enumerate(got[:rows]):
                words(d, x + 18, top + 4 + k * body.line, r + ("\u2026" if k == rows - 1 and len(got) > rows else ""), body, 0)
        return f
