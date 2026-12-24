"""We interrupt this program: the Emergency Broadcast System, for bad weather, the city's emergencies,
airplanes in trouble nearby, and storms on the sun big enough to see from here. If there's nothing of the kind, it stays away.

Weather alerts that aren't serious, such as a flood watch, only show when it's this scene's turn."""
import datetime as dt
import re

import numpy as np

import feeds
from paint import black, lines, pen, plain, words
from places import compass
from screen import H, W, font

FPS, INTRO, EACH, MOST = 15, 4, 11, 4
NOT_NEWS = re.compile(r"restor|resum|reopen|delays|closure|parking|update|test\b|ended|cancel", re.I)       # sent as emergencies all the same
SQUAWK = {"7500": "Hijack Code", "7600": "Lost Radio", "7700": "Emergency in the Air"}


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
    """[(id, headline, words, from whom, is it serious?)], the worst first."""
    out = []
    for p in (feeds.maybe("squawks", sample) or {}).get("planes", ()):
        what = " ".join(p[k] for k in ("flight", "type") if p.get(k))
        out.append((f"{p['flight']}{p['squawk']}", SQUAWK.get(p["squawk"], "Emergency in the Air"),
                    f"{what or 'An airplane'} is squawking {p['squawk']}, {p['miles']:.0f} miles {compass(p['bearing_deg'])} of here"
                    + (f", at {p['altitude_ft']:,} feet." if p.get("altitude_ft") else "."), "Air Traffic", True))
    for a in (feeds.maybe("weather_alerts", sample) or {}).get("alerts", ()):
        until = f"Until {dt.datetime.fromtimestamp(a['until']):%A %-I:%M %p}. " if a.get("until") else ""
        out.append((f"{a['event']}{a['until']}", a["event"], until + tidy(a["words"]), "National Weather Service", a["serious"]))
    for a in (feeds.maybe("city_alerts", sample) or {}).get("alerts", ()):
        if a["serious"] and not NOT_NEWS.search(a["headline"]):
            out.append((f"{a['headline']}{a['sent']}", a["headline"], tidy(a["words"]), "Notify NYC", True))
    sun = feeds.maybe("aurora", sample)
    if sun and sun["kp"] >= 7:
        out.append((f"kp{int(sun['kp'])}{dt.date.today()}", "Magnetic Storm", f"The storm on the sun has reached {sun['kp']:.0f} out of 9. Look north tonight: New York may see the aurora.", "Space Weather", True))
    return sorted(out, key=lambda b: not b[4])[:MOST]


class Alert:
    name, fps, seconds = "alert", FPS, 26
    uses = "squawks", "weather_alerts", "city_alerts", "aurora"
    any_of = uses                                           # it can do with just one of them
    nothing = "there is no emergency. Everything is fine."
    box, enter, title = None, "iris", "Alerts"

    def __init__(self, sample=False, when=None):
        found = bulletins(sample)
        if not found:
            raise feeds.Nothing
        self.urgent = {b[0] for b in found if b[4]}         # the show brings these on right away, once
        self.slides = [self._slide(b, k, len(found)) for k, b in enumerate(found)]
        self.seconds = INTRO + EACH * len(found)
        self.frames = FPS * self.seconds
        f = black()
        with pen(f) as d:
            words(d, 256, 226, "Emergency", font(36, "New York"), 1, .5); words(d, 256, 268, "Broadcast System", font(36, "New York"), 1, .5)
            words(d, 256, 316, "This is not a test." if self.urgent else "Nothing serious. Remain calm.", font(12), 1, .5)
        self.first = f

    @staticmethod
    def _slide(bulletin, k, of):
        _, head, text, who, _ = bulletin
        f = black()
        gy, gx = np.mgrid[0:H, 0:W]
        edge = (gx < 14) | (gx >= W - 14) | (gy < 14) | (gy >= H - 14)
        f[edge] = ((gx + gy) // 12 % 2 == 0)[edge]
        with pen(f) as d:
            d.rectangle((14, 14, W - 15, H - 15), None, 1); d.rectangle((17, 17, W - 18, H - 18), None, 1)
            d.polygon([(66, 34), (106, 104), (26, 104)], 1); d.polygon([(66, 44), (97, 99), (35, 99)], 0); words(d, 67, 60, "!", font(36, "New York", "bold"), 1, .5)
            size = next((s for s in (36, 24, 18) if font(s, "New York").getlength(head) < 370), 0)
            big = font(size or 18, "New York")
            if size:
                words(d, 118, 70 - big.line // 2, head, big)
            else:
                lines(d, 118, 48, 370, head, big, 1, 2)
            d.line((30, 114, W - 30, 114), 1)
            for s in (24, 18, 14, 12):
                body = font(s, "New York")
                blank = black()
                with pen(blank) as p:
                    rows = lines(p, 0, 0, 440, text, body, 1, 99) // body.line
                if rows * body.line <= 176:
                    break
            lines(d, 34, 124, 440, text, body, 1, 176 // body.line)
            words(d, 34, 304, who, font(12)); words(d, W - 34, 304, f"{k + 1} of {of}" if of > 1 else "", font(12), 1, 1)
        return f

    def frame(self, i):
        if i < INTRO * FPS:
            f = self.first.copy()
            with pen(f) as d:                                # rings going out from a tower
                for k in range(5):
                    r = (i * 2.2 + k * 27) % 135
                    if r > 8:
                        d.arc((256 - r, 92 - r, 256 + r, 92 + r), -62, 62, 1, 2); d.arc((256 - r, 92 - r, 256 + r, 92 + r), 118, 242, 1, 2)
                d.polygon([(256, 92), (290, 214), (222, 214)], 0)
                d.line([(222, 214), (256, 92), (290, 214)], 1, 3)
                for k in range(5):
                    a = 6.5 * (k + 1)
                    y = 92 + (k + 1) * 23.4
                    d.line((256 - a, y, 256 + a, y), 1); d.line((256 - a, y, 256 + a * .8, y - 23), 1); d.line((256 + a, y, 256 - a * .8, y - 23), 1)
                d.ellipse((250, 86, 262, 98), 1)
            return f
        k, into = divmod(i - INTRO * FPS, EACH * FPS)
        f = self.slides[k % len(self.slides)].copy()
        gy, gx = np.ogrid[0:H, 0:W]                          # the stripes creep around the edge
        move = i // 2
        f[:14] = (gx + gy[:14] - move) // 12 % 2 == 0
        f[-14:] = (gx + gy[-14:] + move) // 12 % 2 == 0
        return f
