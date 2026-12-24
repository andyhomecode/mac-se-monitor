"""Alert boxes, with the Mac that has something to say: for bad weather, the city's emergencies,
airplanes in trouble nearby, and storms on the sun big enough to see from here. If there's nothing of the kind, it stays away.

Weather alerts that aren't serious, such as a flood watch, only show when it's this scene's turn."""
import datetime as dt
import re

import art
import feeds
import macui
import transitions
from paint import black, lines, pen, plain, words
from places import compass
from screen import H, W, font

FPS, EACH, MOST, MENU = 15, 12, 4, macui.MENU_H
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
    box, enter, title = None, "wipe", "Alerts"

    def __init__(self, sample=False, when=None):
        found = bulletins(sample)
        if not found:
            raise feeds.Nothing
        self.urgent = {b[0] for b in found if b[4]}         # the show brings these on right away, once
        self.desk = macui.desktop(folder="Weather")
        self.boxes = [self._box(b, k, len(found)) for k, b in enumerate(found)]
        self.seconds = EACH * len(found)
        self.frames = FPS * self.seconds

    @staticmethod
    def _box(bulletin, k, of):
        """An alert box with the talking Mac, twice as big as life. (box, how it looks, how it looks with OK pressed, where OK is)"""
        _, head, text, who, serious = bulletin
        big, chicago, small = font(24), font(12), font(9, "Geneva")
        w, wide = 456, 456 - 112
        title = big if big.getlength(head) <= wide else font(18, "New York", "bold")
        blank = black()
        with pen(blank) as d:
            rows = min(lines(d, 0, 0, wide, text, chicago, 1, 99, 17) // 17, 11)
            top = lines(d, 0, 0, wide, head, title, 1, 2)
        h = max(24 + top + 8 + rows * 17 + 54, 150)
        x, y = (W - w) // 2, MENU + (H - MENU - h) // 2
        looks = []
        for pressed in (False, True):
            f = black()
            with pen(f) as d:
                macui.alert(d, w, h, x, y)
                lines(d, x + 94, y + 20, wide, head, title, 0, 2)
                lines(d, x + 94, y + 28 + top, wide, text, chicago, 0, 11, 17)
                words(d, x + 94, y + h - 32, who + (f"  \u2022  {k + 1} of {of}" if of > 1 else ""), small, 0)
                macui.button(d, x + w - 90, y + h - 38, 66, "OK", pressed=pressed)
            art.stamp(f, art.bigger(art.original("note")), x + 18, y + 20)
            looks.append(f)
        return (x, y, w, h), *looks, (x + w - 52, y + h - 26)

    def frame(self, i):
        k, n = divmod(i, EACH * FPS)
        (x, y, w, h), look, pressed, ok = self.boxes[k % len(self.boxes)]
        f = self.desk.copy()
        last = EACH * FPS - n                               # frames left for this one
        if n < 14:                                          # the Mac's silent beep: the menu bar blinks
            if n // 3 % 2:
                f[:MENU] ^= True
        if 6 <= n < 14:
            for go in ((n - 5) / 9, max((n - 7) / 9, .04)):
                transitions.outline(f, x + w * (1 - go) / 2, y + h * (1 - go) / 2, w * go, h * go, n % 2 == 0)
        elif n >= 14 and last > 4:
            f[y:y + h, x:x + w] = (pressed if last < 10 else look)[y:y + h, x:x + w]
            if last < 34:
                art.stamp(f, art.POINTER, *macui.glide((W // 2, H - 30), ok, (34 - last) / 20))
        return f
