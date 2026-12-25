"""The Alarm Center: a stack of alert boxes, with the Mac that has something to say and a moving picture of the trouble.
For bad weather, the city's emergencies, airplanes in trouble nearby, and storms on the sun big enough to see from here.
If there's nothing of the kind, it stays away. The boxes all pop up at once, and the arrow clicks through them.

There are three sorts. A critical one pops up over whatever's on, right away, even if that's locked: see Popup, and show.py.
A serious one, such as a flood advisory, makes this scene the next one. The rest, such as a flood watch, wait for its turn.
The rules come from andysbullshitdisplay, where these same things interrupt."""
import datetime as dt
import re
import time

import numpy as np

import art
import feeds
import icons
import macui
import transitions
import wx
from paint import ago, black, fill, lines, pattern, pen, plain, shape, words
from places import compass
from screen import H, W, font

FPS, EACH, MOST, MENU = 15, 13, 4, macui.MENU_H
POP, BYE = 8, 2                                             # frames between boxes popping up, and seconds at the end
NOT_NEWS = re.compile(r"restor|resum|reopen|delays|closure|parking|update|test\b|drill|exercise|ended|cancel", re.I)       # sent as emergencies all the same
SQUAWK = {"7500": "Hijack Code", "7600": "Lost Radio", "7700": "Emergency in the Air"}

JETS_FOR = 2 * 3600                                         # seconds that a warning about the jets is news
POPUP = 4                                                   # seconds a critical alert stays up
CENTER = 4, 24, 118, 312
BOX_W, BOX_H, STEP = 358, 288, 7                            # an alert box, and how far each one is from the last
SHOW_H = 86                                                 # how tall the moving picture is
JAPAN = 24, 46, 122, 149                                    # south, north, west, east
# Magnitudes: worth a mention, and critical, within 300 km of Tokyo and then anywhere in Japan
QUAKES = (("tokyo_quakes", 4.5, 5.5), ("quakes", 6.5, 6.5))
KINDS = (("quake", "quake|tsunami"), ("flood", "flood|coastal|surge|water main|high surf"), ("storm", "thunder|tornado|lightning|hurricane|tropical"), ("snow", "snow|blizzard|ice|winter|sleet|squall"),
         ("heat", "heat|hot|air quality|red flag"), ("cold", "cold|chill|freez|frost"), ("wind", "wind|gale|breez"), ("fog", "fog|smoke"),
         ("fire", "fire|explosion|gas leak"), ("plane", "code|radio|in the air"), ("sun", "magnetic"))
BUTTONS = dict(flood="Build Ark", storm="Unplug Mac", snow="Make Cocoa", heat="Find Shade", cold="Find Mittens", wind="Hold Hat", fog="Squint", sun="Look North", jets="Pack a Bag")
LEVELS = dict(Minor=1, Moderate=2, Severe=4, Extreme=5)
SOURCES = (("ntfy", "Messages", art.as_icon(art.cairo("S"))), ("National Weather Service", "Weather", icons.WEATHER), ("Notify NYC", "City Hall", art.as_icon(art.cairo("E"))),
           ("USGS", "Japan", icons.QUAKE), ("Air Traffic", "Airplanes", art.JET), ("Space Weather", "The Sun", icons.AURORA))


def whole(text):
    """All of a message, for its details: only without the links, and with its headings as words."""
    text = re.sub(r"\*\s*([A-Z ]+)\.\.\.", lambda m: m[1].capitalize() + ": ", plain(text).split(" To view this message")[0])
    text = re.sub(r"\s+", " ", re.sub(r"https?://\S+", " ", text)).strip()
    return text if text[-1:] in ".!?)" or " " not in text else text.rsplit(" ", 1)[0].rstrip(",;:") + "..."      # it came cut short


def tidy(text):
    """A message without the parts for machines, translators and lawyers."""
    text = plain(text)
    text = re.sub(r"Notification issued [\d/-]+ at [\d:]+ [AP]M\.\s*", "", text).split(" To view this message")[0]
    text = re.sub(r"\*\s*(?:WHERE|WHEN)\.\.\..*?(?=\* [A-Z]+\.\.\.|$)", "", text)
    text = re.sub(r"\*\s*[A-Z ]+\.\.\.", "", text)
    text = re.sub(r"\s+", " ", re.sub(r"https?://\S+| - ", " ", text)).strip()
    short = text[:300]                                       # whole sentences, few enough for big type
    return short[:short.rfind(". ") + 1] or text if len(text) > 300 else text


def bulletins(sample=False):
    """[(id, headline, words, from whom, is it serious?, more)], the worst first.

    more: level, 1 to 5; critical, if it can't wait; and perhaps sent, until and kind, which picks the picture."""
    out, now = [], time.time()
    m = (feeds.maybe("message", sample) or {}).get("urgent")
    if m and now < m["until"]:
        out.append((f"message{m['sent']}", plain(m["title"]) or "Urgent", plain(m["text"])[:300] or "(Something a 1984 Mac can\u2019t say.)", "ntfy", True,
                    dict(level=5, critical=True, kind="message", sent=m.get("sent"), whole=plain(m["text"]))))
    seen = set()
    for feed, enough, major in QUAKES:
        for q in (feeds.maybe(feed, sample) or {}).get("quakes", ()):
            south, north, west, east = JAPAN
            name = f"quake{round(q['time'] / 900)}{q['lat']:.0f}"                         # its magnitude gets revised, and so does its time, a little
            here = south < q["lat"] < north and west < q["lon"] < east
            if now - q["time"] > 86400 or name in seen or not here or q["magnitude"] < enough and not q["tsunami"]:
                continue
            seen.add(name)
            big = bool(q["magnitude"] >= major or q["tsunami"])
            miles_ = f", {q['miles']} miles from Tokyo" if q.get("miles") else ""
            out.append((name, "Tsunami, Japan" if q["tsunami"] else "Earthquake in Japan", f"Magnitude {q['magnitude']:.1f}, {q['place']}{miles_}. {ago(q['time'], now).capitalize()}, {q['depth_mi']} miles down."
                        + (" There may be a tsunami." if q["tsunami"] else ""), "USGS", big, dict(level=min(max(round(q["magnitude"]) - 3, 2), 5), critical=big and now - q["time"] < 6 * 3600)))
    w = (feeds.maybe("early_warning", sample) or {}).get("latest")
    if w and now - w["time"] < JETS_FOR:                    # what the jets are doing, and not that it's the end: it's been wrong before
        jets = f"Business jets worldwide: {w['words']}." if w["words"] else "Far more business jets than usual are in the air."
        out.append((f"jets{w['time']}", "The Jets Are Up", f"{jets} Kyle McDonald\u2019s early warning says 5 out of 5. It may only be a holiday.", "Air Traffic", True,
                    dict(level=5, critical=True, kind="jets", sent=w["time"])))
    for p in (feeds.maybe("squawks", sample) or {}).get("planes", ()):
        what = " ".join(p[k] for k in ("flight", "type") if p.get(k))
        out.append((f"{p['flight']}{p['squawk']}", SQUAWK.get(p["squawk"], "Emergency in the Air"),
                    f"{what or 'An airplane'} is squawking {p['squawk']}, {p['miles']:.0f} miles {compass(p['bearing_deg'])} of here"
                    + (f", at {p['altitude_ft']:,} feet." if p.get("altitude_ft") else "."), "Air Traffic", True, dict(level=5 if p["squawk"] == "7500" else 4, critical=True)))
    for a in (feeds.maybe("weather_alerts", sample) or {}).get("alerts", ()):
        out.append((f"{a['event']}{a['until']}", a["event"], tidy(a["words"]), "National Weather Service", a["serious"],
                    dict(level=LEVELS.get(a.get("severity"), 3), sent=a.get("sent"), until=a.get("until"), whole=whole(a["words"]), critical=a["serious"] and a.get("severity") != "Moderate")))
    for a in (feeds.maybe("city_alerts", sample) or {}).get("alerts", ()):
        if a["serious"] and not NOT_NEWS.search(a["headline"]):
            out.append((f"{a['headline']}{a['sent']}", a["headline"], tidy(a["words"]), "Notify NYC", True, dict(level=LEVELS.get(a.get("severity"), 4), sent=a["sent"], whole=whole(a["words"]),
                                                                                                critical=a.get("severity") != "Moderate" and a.get("category") != "Transport")))
    sun = feeds.maybe("aurora", sample)
    if sun and sun["kp"] >= 7:
        out.append((f"kp{int(sun['kp'])}{dt.date.today()}", "Magnetic Storm", f"The storm on the sun has reached {sun['kp']:.0f} out of 9. Look north tonight: New York may see the aurora.", "Space Weather", True, dict(level=min(int(sun["kp"]) - 4, 5), critical=True)))
    return sorted(out, key=lambda b: (not b[5].get("critical"), not b[4]))[:MOST]


def trouble(headline):
    """Which moving picture goes with it."""
    return next((kind for kind, keys in KINDS if re.search(keys, headline, re.I)), "city")


def largest(text, wide, deep):
    """The biggest type a message fits in: (font, from line to line, how many lines of it there are)."""
    for f, step in ((font(24), 30), (font(18, "New York", "bold"), 23), (font(14, "New York", "bold"), 18), (font(12), 16)):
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
    uses = "squawks", "weather_alerts", "city_alerts", "aurora", "message", "tokyo_quakes", "quakes", "early_warning", "flying"
    any_of = uses[:-1]                                          # it can do with just one of them
    nothing = "there is no emergency. Everything is fine."
    box, title = CENTER, "Alarm Center"

    def __init__(self, sample=False, when=None):
        found = self.found = bulletins(sample)
        if not found:
            raise feeds.Nothing
        self.urgent = {b[0] for b in found if b[4]}         # the show brings these on right away, once
        self.now = time.time()
        self.flying = feeds.maybe("flying", sample)
        self.kinds = [b[5].get("kind") or trouble(b[1]) for b in found]
        self.desks = [self._center(k) for k in range(len(found) + 1)]
        self.boxes = [self._box(b, k, len(found)) for k, b in enumerate(found)]
        self.opening = POP * len(found) + 6
        self.frames = self.opening + FPS * (EACH * len(found) + BYE)
        self.seconds = self.frames / FPS

    # -- the still parts --------------------------------------------------------

    def _center(self, read):
        """The desktop, with who's been calling. read: how many of the boxes have been clicked away."""
        f = macui.desktop(("File", "Edit", "Alarm", "Panic"), open="alert", folder=None)
        inside = macui.window(f, *CENTER, "Alarm Center")
        f[inside] = pattern(1.)[inside]
        x, y, w, h = CENTER
        waiting = [b[3] for b in self.found[read:]]
        for k, (who, name, pic) in enumerate(SOURCES):
            yy, n = y + 22 + k * 48, waiting.count(who)
            art.stamp(f, pic, x + 10, yy)
            with pen(f) as d:
                if n:                                       # a flag with how many
                    d.rounded_rectangle((x + 54, yy + 6, x + 106, yy + 26), 6, 0); words(d, x + 80, yy + 9, f"{n} new", font(12), 1, .5)
                else:
                    d.line((x + 66, yy + 16, x + 72, yy + 23, x + 86, yy + 7), 0, 3)
                words(d, x + 10, yy + 32, name, font(9, "Geneva", "bold"), 0)
        return f

    def _place(self, k):
        """Where a box goes. The worst is on top, up and to the left of the rest."""
        x, y = W - BOX_W - 6 - (len(self.found) - 1) * STEP, MENU + 5
        return x + k * STEP, y + k * STEP, BOX_W, BOX_H

    def _box(self, bulletin, k, of):
        """An alert box without its moving picture: (how it looks, with OK pressed, its OK button)"""
        _, head, text, who, serious, more = bulletin
        x, y, w, h = self._place(k)
        chicago, small = font(12), font(9, "Geneva")
        title = next((t for t in (font(24), font(18, "New York", "bold"), chicago) if len(self._rows(head, t, w - 104)) <= (1 if t.line > 25 else 2)), chicago)
        ok, joke = (x + w - 82, y + h - 34, 62), BUTTONS.get(self.kinds[k])
        looks, letter = [], self.kinds[k] == "message"      # one from a person is only the words, as large as they fit
        for pressed in (False, True):
            f = black()
            looks.append(f)
            with pen(f) as d:
                macui.alert(d, w, h, x, y)
                rows = self._rows(head, title, w - 104)
                yy = lines(d, x + 90, y + (24 if len(rows) == 1 else 14), w - 104, head, title, 0, 2, 22)
                words(d, x + 90, max(yy + 2, y + 54), who + (f"  \u2022  {k + 1} of {of}" if of > 1 else ""), small, 0)
                if letter:
                    body, step, _ = largest(text, w - 48, 150)
                    lines(d, x + 24, y + 92, w - 48, text, body, 0, 150 // step, step)
                    macui.button(d, *ok, "OK", pressed=pressed)
                    continue
                d.rectangle((x + 11, y + 82, x + w - 12, y + 83 + SHOW_H + 1), None, 0)
                kind = font(12, "Geneva") if len(self._rows(text, font(12, "Geneva"), w - 28)) <= 4 else small
                step = 15 if kind.line > 13 else 12
                lines(d, x + 14, y + 90 + SHOW_H, w - 28, text, kind, 0, 60 // step + (step == 12), step)
                y0 = y + h - 34
                words(d, x + 14, y0 - 5, "How bad", small, 0)      # five little boxes
                for n in range(5):
                    d.rectangle((x + 14 + n * 13, y0 + 8, x + 24 + n * 13, y0 + 18), int(n >= more.get("level", 3)), 0)
                if more.get("until") and more["until"] > self.now:
                    left, sent = more["until"] - self.now, more.get("sent") or self.now
                    hours = left / 3600
                    words(d, x + 90, y0 - 5, f"{hours:.0f} hours to go" if hours >= 1.5 else f"{left / 60:.0f} minutes to go", small, 0)
                    d.rectangle((x + 90, y0 + 8, x + 170, y0 + 18), 1, 0)
                    self.bar = getattr(self, "bar", {}); self.bar[k] = x + 91, y0 + 9, min(max((self.now - sent) / max(more["until"] - sent, 1), 0), 1)
                if joke:
                    macui.button(d, ok[0] - 100, ok[1], 88, joke, False)
                macui.button(d, *ok, "OK", pressed=pressed)
        return *looks, ok

    @staticmethod
    def _rows(text, f, width):
        from paint import wrap
        blank = black()
        with pen(blank) as d:
            return wrap(d, plain(text), f, width, 99)

    # -- the moving parts -------------------------------------------------------

    def _draw(self, f, k, t, pressed=False, top=True):
        x, y, w, h = self._place(k)
        look = self.boxes[k][pressed]
        f[y:y + h, x:x + w] = look[y:y + h, x:x + w]
        if not top:
            return
        if self.kinds[k] == "message":
            art.stamp(f, art.bigger(art.original("note")), x + 14, y + 12)
            return
        jump = -3 if t < 2.2 and int(t * 10) % 3 == 0 else 0 # it really wants to tell you
        art.stamp(f, art.bigger(art.original("note")), x + 14, y + 12 + jump)
        f[y + 83:y + 83 + SHOW_H, x + 12:x + w - 12] = show_trouble(self.kinds[k], w - 24, SHOW_H, t, self.flying)
        if k in getattr(self, "bar", {}):                    # the barber's pole
            bx, by, done = self.bar[k]
            gy, gx = np.mgrid[0:9, 0:max(round(79 * done), 4)]
            f[by:by + 9, bx:bx + gx.shape[1]] = (gx + gy - int(t * 12)) % 8 < 4

    def frame(self, i):
        i, many = i % self.frames, len(self.boxes)
        if i < self.opening:                                 # they pop up one after another, the worst last, and the menu bar blinks
            f = self.desks[0].copy()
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
        f = self.desks[min(k, many)].copy()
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

    def stops(self):
        return len(self.found)

    def pick(self, n, opened, t, age):
        """One of the alerts on top, and its details if it's open."""
        f = self.desks[n].copy()
        for m in range(len(self.found) - 1, n - 1, -1):
            self._draw(f, m, age if not opened else t, False, m == n)
        if not opened:
            return f
        _, head, text, who, _, more = self.found[n]
        box = 34, 34, 444, 296
        if age < .3:
            macui.opening(f, self._place(n), box, age / .3)
            return f
        clock = lambda s: f"{dt.datetime.fromtimestamp(s):%a %b %-d, %-I:%M %p}"
        rows = [("From", who)] + [(what, clock(more[key])) for what, key in (("Sent", "sent"), ("Until", "until")) if more.get(key)]
        if self.kinds[n] != "message":
            rows.append(("How bad", f"{more.get('level', 3)} out of 5"))
        macui.info(f, box, "Details", [("What", head)] + rows, art.original("note"))
        x, y, w, h = box
        top = y + 34 + (len(rows) + 1) * 17
        with pen(f) as d:
            d.line((x + 12, top, x + w - 14, top), 0)
            text = more.get("whole") or text
            for type, step in ((font(12), 16), (font(12, "Geneva"), 15), (font(9, "Geneva"), 11)):
                if len(self._rows(text, type, w - 32)) * step <= y + h - top - 14:
                    break
            lines(d, x + 16, top + 8, w - 32, text, type, 0, (y + h - top - 14) // step, step)
        return f


class Popup:
    """One critical alert, over whatever's on. Plain on purpose: the face, a title, and the message as big as it fits."""

    def __init__(self, bulletin):
        _, title, text, *_ = bulletin
        w, wide = 456, 456 - 48
        rows = Alert._rows
        head = next((t for t in (font(24), font(18, "New York", "bold")) if len(rows(title, t, w - 124)) <= 2), font(12))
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
                lines(d, x + 104, y + (38 if many == 1 else 22), w - 124, title, head, 0, 2, 27)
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


def critical():
    """The critical ones, the worst first."""
    return [b for b in bulletins() if b[5].get("critical")]
