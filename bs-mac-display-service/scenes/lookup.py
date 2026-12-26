"""What to look up for: flyovers, fireworks and drone shows over New York, one to a page, each with a sky to match.

The flyovers are on an empty sky, with no city under them.

They're from Notify NYC, which warns people so nobody's frightened, and from the city's permits. When there's nothing, a duck. A click reads all of it."""
import datetime as dt
import re
import time

import numpy as np

import art
import feeds
import icons
from paint import ago, black, halo, large, lines, pattern, pen, plain, words, wrapped
from scenes import oem, reader
from scenes.around import capitals, clock, located
from scenes.savers2 import GrandFinale
from scenes.slides import Slides
from screen import H, W, font

FPS, EACH, MOST = 15, 10, 5
KINDS = (("jets", r"fly-?\s?over|fly-?\s?by|air ?show"), ("drones", r"drone (?:light )?show"), ("fireworks", r"fireworks?|pyrotechnic"), ("balloons", r"hot.air balloon|balloon (?:festival|glow)"))
MANY = {w: n + 1 for n, w in enumerate("a two three four five six seven eight nine ten".split())}
MONTH_DAY = r"\b(\d{1,2})/(\d{1,2})\b"


def kind_of(text):
    return next((k for k, what in KINDS if re.search(rf"\b(?:{what})", text, re.I)), None)


def noticed(a, now):
    """A Notify NYC message as something to look up for, or None. now is a datetime."""
    head, text = plain(a["headline"]), " ".join(oem.body(a))
    kind = kind_of(head)
    if not kind or re.search(r"\bcancel|\bpostponed", head + text, re.I):
        return None
    sent = dt.datetime.fromtimestamp(a["sent"])
    m = re.search(MONTH_DAY, head) or re.search(MONTH_DAY, text)
    day = sent
    if m:
        try:
            day = dt.datetime(sent.year, int(m[1]), int(m[2]))
        except ValueError:
            pass
        if (day - sent).days < -180:
            day = day.replace(year=sent.year + 1)
    at = re.search(r"\b(\d{1,2})(?::(\d\d))? ?([AP])M\b", text, re.I)
    when = day.replace(hour=int(at[1]) % 12 + 12 * (at[3].upper() == "P"), minute=int(at[2] or 0), second=0, microsecond=0) if at else day.replace(hour=23, minute=59, second=0, microsecond=0)
    if when + dt.timedelta(hours=1) < now or when - now > dt.timedelta(20):
        return None
    many = next((MANY[w] for w in re.findall(r"[a-z]+", text.lower()) if w in MANY), 1)
    many = int(m[1]) if (m := re.search(r"\b(\d) (?:military|air|navy|marine|f-)", text, re.I)) else many
    where = oem.called(a["headline"]).partition(": ")[2] or "New York"
    big = bool(re.search(r"\bC-?\d|E-?3|KC-?|galaxy|tanker|hercules|helicopter|osprey", text, re.I))
    return dict(kind=kind, when=when, clock=clock(when) if at else "", where=re.sub(r"(, Manhattan)$", "", where), many=min(many, 7), big=big, name="",
                page=("Notify NYC", oem.called(a["headline"]), f"Sent {ago(a['sent'], now.timestamp())}", oem.body(a)))


def permitted(e, now):
    """One of the city's permits, the same way."""
    kind = kind_of(e["name"])
    a, b = dt.datetime.fromtimestamp(e["starts"]), dt.datetime.fromtimestamp(e["ends"])
    if not kind or b < now or re.search(r"\bcancel|practice|training", e["name"], re.I):
        return None
    if re.search(r"new year", e["name"], re.I) and b.hour < 3 and b.date() > a.date():
        when, at = b.replace(hour=0, minute=0), "midnight"
    elif b - a > dt.timedelta(hours=5):                     # they've got all day to set it up
        when, at = b, "after dark"
    else:
        when, at = a, clock(a)
    where = located(e)
    if e["borough"] not in ("Manhattan", "") and e["borough"].lower() not in where.lower():
        where += ", " + ("the Bronx" if e["borough"] == "Bronx" else e["borough"])
    day = when - dt.timedelta(minutes=1) if at == "midnight" else when
    return dict(kind=kind, when=day, clock=at, where=where, many=1, big=False, name=plain(e["name"]),
                page=("Permit", capitals(plain(e["name"]).replace(";", ":")), f"{a:%A, %B %-d}", [f"{clock(a)} to {clock(b)}, with setting up.", "", *(f"- {capitals(p.strip())}" for p in plain(e["place"]).split(",") if p.strip())]))


def sights(alerts, events, now):
    """Everything there is to see, soonest first. The city sends some twice, and some have a permit, too."""
    out = []
    for s in sorted(filter(None, [*(noticed(a, now) for a in alerts), *(permitted(e, now) for e in events)]), key=lambda s: s["when"]):
        first = s["where"].split(",")[0].lower()
        if not any(s["kind"] == o["kind"] and s["when"].date() == o["when"].date() and (first in o["where"].lower() or o["where"].split(",")[0].lower() in s["where"].lower()) for o in out):
            out.append(s)
    return out[:MOST]


def day_of(when, now):
    days = (when.date() - now.date()).days
    return ("Tonight" if when.hour >= 18 else "Today") if days < 1 else "Tomorrow" if days == 1 else f"{when:%A}" if days < 7 else f"{when:%B %-d}"


def skyline():
    """The city along the bottom of the screen, at night: (its shape, its windows). It hasn't got the two towers, and mustn't: this is about things in the air."""
    rng = np.random.default_rng(1987)
    solid, lit = black(), black()
    with pen(solid) as d, pen(lit) as l:
        def block(x, wide, tall):
            d.rectangle((x, H - tall, x + wide, H), 1)
            for wy in range(H - tall + 5, H - 3, 7):
                for wx in range(x + 4, x + wide - 3, 6):
                    if rng.random() < .42:
                        l.rectangle((wx, wy, wx + 1, wy + 2), 1)
        x = -6
        while x < W:
            wide = int(rng.integers(20, 44))
            block(x, wide, int(rng.integers(20, 54)))
            x += wide + int(rng.integers(0, 4))
        block(296, 40, 70); block(303, 26, 98); block(309, 14, 112); d.polygon([(311, H - 112), (321, H - 112), (316, H - 146)], 1)          # Empire
        block(392, 20, 84); d.polygon([(393, H - 84), (411, H - 84), (402, H - 126)], 1)                # and Chrysler
    return solid, lit


def _jet(d, x, y, size, ink):
    """A fighter, climbing to the right."""
    at = lambda *p: [(x + size * (a * .94 + b * .34), y - size * (a * .34 - b * .94)) for a, b in p]
    d.polygon(at((1, 0), (.45, -.1), (.1, -.14), (-.45, -.66), (-.62, -.66), (-.42, -.14), (-.72, -.12), (-.95, -.36), (-1.05, -.36), (-.95, 0), (-1.05, .36), (-.95, .36), (-.72, .12), (-.42, .14), (-.62, .66), (-.45, .66), (.1, .14), (.45, .1)), ink)


def _plane(d, x, y, size, ink):
    """A big one with four engines, from the side it's usually seen from: underneath."""
    d.polygon([(x + size, y), (x + size * .8, y - size * .1), (x - size * .8, y - size * .07), (x - size, y), (x - size * .8, y + size * .07), (x + size * .8, y + size * .1)], ink)
    for way in (-1, 1):
        d.polygon([(x + size * .3, y + way * size * .08), (x + size * .02, y + way * size * .95), (x - size * .12, y + way * size * .95), (x - size * .06, y + way * size * .08)], ink)
        d.polygon([(x - size * .72, y), (x - size * .9, y + way * size * .36), (x - size, y + way * size * .36), (x - size * .92, y)], ink)
        for out in (.36, .62):
            d.rectangle((x + size * (.24 - out * .3), y + way * size * out - size * .035, x + size * (.42 - out * .3), y + way * size * out + size * .035), ink)


class LookUp(Slides):
    name, fps = "lookup", FPS
    extra_for = 12
    uses, needs, any_of = ("city_alerts", "events"), (), ("city_alerts", "events")
    box, enter, title = None, "iris", "Look Up"
    loading = "Craning our necks\u2026", art.bigger(icons.BINOCULARS)

    def __init__(self, sample=False, when=None):
        self.now = dt.datetime.now()
        said, permits = feeds.maybe("city_alerts", sample), feeds.maybe("events", sample)
        if said is None and permits is None:
            raise feeds.Nothing("nobody knows")
        self.sights = sights((said or {}).get("recent") or (said or {}).get("alerts") or (), (permits or {}).get("events", ()), self.now)
        self.city = {}
        self.show, self.pages, self.flat = GrandFinale(), {}, not self.sights
        draw = dict(jets=self._jets, fireworks=self._fireworks, drones=self._drones, balloons=self._balloons)
        self.lay_out([lambda t, s=s: draw[s["kind"]](s, t) for s in self.sights] or [self._duck], EACH)
        self.flat = not self.sights

    def _night(self):
        """Stars, and the city with its lights on."""
        if "night" not in self.city:
            rng, f = np.random.default_rng(8), black()
            f[rng.integers(0, H - 60, 90), rng.integers(0, W, 90)] = True
            solid, lit = skyline()
            self.city["night"] = f & ~solid | lit, solid, lit
        return self.city["night"]

    def _say(self, f, s, what):
        """The three things to know, white on black."""
        g = black()
        day = day_of(s["when"], self.now)
        with pen(g) as d:
            y = 10 + large(d, 16, 8, what, W - 32, (48, 36), 1, 0, "New York", "bold")
            y += large(d, 16, y, f"{day}, {s['clock']}" if s["clock"] else day, W - 32, (36, 24), 1, 0, style="bold")
            for r in wrapped(s["where"], font(24, "New York"), W - 32)[:2]:
                words(d, 16, y + 2, r, font(24, "New York"))
                y += font(24, "New York").line
        halo(f, g)
        return f

    def _jets(self, s, t):
        """By day, and straight up: black on white, in formation, with their smoke."""
        if "day" not in self.city:
            f = ~black()
            with pen(f) as d:
                for x, y, w in ((52, 296, 110), (330, 186, 130), (404, 318, 90)):                        # clouds
                    puffs = [(x + w * k, r) for k, r in ((0, 14), (.24, 22), (.52, 28), (.78, 19), (1, 12))]
                    for grow, ink in ((2, 0), (0, 1)):
                        for px, r in puffs:
                            d.pieslice((px - r - grow, y - r - grow, px + r + grow, y + r + grow), 180, 360, ink)
                    d.line((x - 15, y, x + w + 13, y), 0, 2)
            self.city["day"] = f
        f = self.city["day"].copy()
        size = 62 if s["big"] else 24
        go = t % 5 / 4.6
        up = 0 if s["big"] else .34                         # how steeply they climb
        lead = np.array([-60 + go * (W + 60 + size * 8), 250 - (go * 170 if up else 0)])
        ahead = np.array([1, -up]) / np.hypot(1, up)
        side = np.array([-ahead[1], ahead[0]])
        with pen(f) as d:
            for a, b in [(0, 0), (-1.7, -1.5), (-1.7, 1.5), (-3.4, -3), (-3.4, 3), (-3.4, 0), (-5.1, 0)][:s["many"]]:
                x, y = lead + size * (ahead * a + side * b * .9)
                if s["big"]:
                    _plane(d, x, y, size, 0)
                    continue
                for k in range(4, 22):                      # smoke, wider and thinner the longer it's been there
                    px, py = np.array([x, y]) - ahead * k * 7
                    r = 1 + k * .1
                    if k % 2 or k < 11:
                        d.ellipse((px - r, py - r, px + r, py + r), None if k > 10 else 0, 0)
                _jet(d, x, y, size, 0)
        return ~self._say(~f, s, "Flyover")

    def _fireworks(self, s, t):
        sky, solid, lit = self._night()
        f = self.show.frame(int(t * self.show.fps) + 60)
        f[270:] = False
        f = f & ~solid | lit
        return self._say(f, s, "Fireworks")

    def _drones(self, s, t):
        """Lights that make a star, then a dogcow, then a heart."""
        if "shapes" not in self.city:
            rng, out = np.random.default_rng(3), []
            for char in "8z{":
                ink, mask = art.cairo(char, 1)
                ys, xs = np.nonzero(~ink & mask)
                pick = rng.permutation(np.resize(rng.permutation(len(xs)), 190))
                scale = 150 / max(ink.shape)
                out.append(np.column_stack([(xs[pick] - ink.shape[1] / 2) * scale + 372, (ys[pick] - ink.shape[0] / 2) * scale + 190]))
            self.city["shapes"] = out
        f, solid, lit = self._night()
        f, shapes = f.copy(), self.city["shapes"]
        k, part = int(t / 3.3), t / 3.3 % 1
        go = np.clip((part - .65) / .35, 0, 1)
        go = go * go * (3 - 2 * go)
        at = shapes[k % 3] * (1 - go) + shapes[(k + 1) % 3] * go
        with pen(f) as d:
            for x, y in at:
                d.rectangle((x - 1, y - 1, x + 1, y + 1), 1)
        return self._say(f, s, "Drone Show")

    def _balloons(self, s, t):
        f = self._night()[0].copy()
        with pen(f) as d:
            for k, (x, r) in enumerate(((330, 46), (430, 30), (250, 24))):
                y = 210 - k * 24 + 8 * np.sin(t * .8 + k * 2)
                d.ellipse((x - r, y - r, x + r, y + r), 1); d.polygon([(x - r * .8, y + r * .6), (x + r * .8, y + r * .6), (x + r * .2, y + r * 1.4), (x - r * .2, y + r * 1.4)], 1)
                for a in (-.5, 0, .5):
                    d.arc((x - r * abs(a) * 1.1, y - r, x + r * abs(a) * 1.1, y + r), *((90, 270) if a < 0 else (270, 90)), 0, 2)
                d.rectangle((x - r * .2, y + r * 1.6, x + r * .2, y + r * 1.9), 1)
        return self._say(f, s, "Balloons")

    def _duck(self, t):
        """An ordinary sky, with one thing in it."""
        f = self._night()[0].copy()
        bird = art.cairo("~", 2, night=True)
        x = int(W + 20 - t * 70)
        if x > -80:
            art.stamp(f, bird, x, int(206 + 7 * np.sin(t * 5)))
        with pen(f) as d:
            large(d, W / 2, 34, "Nothing up there", W - 32, (48, 36), 1, .5, "New York", "bold")
            words(d, W / 2, 98, "but a duck.", font(36, "New York"), 1, .5)
        return f

    def more(self, n, age):
        if not self.sights:
            return None
        if n not in self.pages:
            self.pages[n] = reader.Page(*self.sights[n]["page"])
        self.open_for = self.pages[n].long
        return self.pages[n].at(age)
