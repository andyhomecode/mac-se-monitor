"""The Empire State Building at night, in tonight's colors, and why. The knob goes on to the next nights.

There's no color here, so each one is a pattern, and a key says which."""
import datetime as dt

import numpy as np

import art
import feeds
import icons
from paint import black, fill, large, paragraph, pen, shape, words
from screen import H, W, font

FPS, SECONDS = 15, 20
MID = 128                                                   # the middle of the building
# The lit parts, from the top: (half its width, its top, its bottom)
LIT = (3, 22, 52), (8, 52, 74), (16, 74, 92), (26, 92, 112), (36, 112, 146)
DARK = (44, 146, 262), (60, 262, 342)
LOOKS = dict(white=1, red="stripes", orange=.75, yellow=.88, green="grass", teal="waves", blue=.3, purple="gravel", pink=.6, black=.08)
KONG = art._from_text(["    XXXXX     XX", "   XXXXXXX   XXX", "   X..X..X   XX ", "   XXXXXXX  XXX ", "   XX...XX  XX  ", "  XXXXXXXXXXXX  ", " XXXXXXXXXXXXX  ", "XXXXXXXXXXXXX   ", "XXXXXXXXXXXX    ",
                       "XXX XXXXXXX     ", "XX  XXXXXXX     ", "XX  XXXXXXX     ", "XXX XXXXXXXX    ", " XX XXXXXXXX    ", "    XXXX XXXX   ", "    XXX   XXX   ", "   XXXX   XXXX  ", "   XXX     XXX  "])


def day_name(date, today):
    away = (date - today).days
    return "Tonight" if away <= 0 else "Tomorrow" if away == 1 else f"{date:%A}" if away < 7 else f"{date:%b %-d}"


class Tower:
    name, fps, seconds, frames = "tower", FPS, SECONDS, FPS * SECONDS
    short_for, too_for = 12, 8
    uses = needs = "tower",
    nothing = "somebody forgot to turn on the lights."
    box, enter, title = None, "barn door", "Empire State"
    loading = "Changing the bulbs\u2026", art.bigger(icons.TOWER)

    def __init__(self, sample=False, when=None):
        found = feeds.facts("tower", sample)[0]["nights"]
        today = dt.date.today()
        days = [(dt.date.fromisoformat(n["date"]), n) for n in found]
        if not sample:                                      # after midnight, last night's page still says so
            days = [d for d in days if d[0] >= today] or days[-1:]
        self.nights = [(day_name(d, today if not sample else days[0][0]), n) for d, n in days]
        if not self.nights:
            raise feeds.Nothing
        self.sky = self._sky()
        self.made = {}

    @staticmethod
    def _sky():
        f, rng = black(), np.random.default_rng(1931)
        for x, y in zip(rng.integers(0, W, 70), rng.integers(0, 250, 70)):
            f[y, x] = True
        with pen(f) as d:
            for x in range(0, W, 26):                       # the neighbors, low, with a few lights on
                tall = int(rng.integers(20, 64)) if x < 240 else int(rng.integers(8, 34))
                d.rectangle((x, H - tall, x + 25, H), 0, 1)
                for wx in range(x + 5, x + 22, 6):
                    for wy in range(H - tall + 6, H - 3, 9):
                        if rng.random() < .3:
                            d.rectangle((wx, wy, wx + 1, wy + 3), 1)
            for half, top, foot in DARK:
                d.rectangle((MID - half, top, MID + half, foot), 0, 1)
                for wx in range(MID - half + 5, MID + half - 3, 7):
                    for wy in range(top + 6, foot - 4, 9):
                        if rng.random() < .42:
                            d.rectangle((wx, wy, wx + 2, wy + 4), 1)
        return f

    def _page(self, n):
        if n in self.made:
            return self.made[n]
        day, night = self.nights[n]
        f = self.sky.copy()
        colors = list(dict.fromkeys(night["colors"]))[:4]
        with pen(f) as d:
            d.rectangle((250, 0, W, 306 - 28 * ((len(colors) + 1) // 2)), 0)
            large(d, 258, 6, day, 246, (36, 24), style="bold")
            y = paragraph(d, 258, 54, night["title"], 248, 148, (36, 24, 18))
            room = 294 - 28 * ((len(colors) + 1) // 2) - y
            if night["why"] and room > 28:
                paragraph(d, 258, y + 8, night["why"], 248, room, (24, 18))
        for k, c in enumerate(colors):                      # the key
            x, y = 258 + k % 2 * 124, 304 - 28 * ((len(colors) + 1) // 2) + k // 2 * 28
            fill(f, shape((x, y, x + 24, y + 20), "rectangle"), LOOKS.get(c, 1), 1)
            with pen(f) as d:
                d.rectangle((x + 27, y - 2, x + 121, y + 22), 0)
                words(d, x + 32, y - 4, c.capitalize(), font(24, "New York"))
        self.made[n] = f
        return f

    def _draw(self, n, t, visitor=True):
        f = self._page(n).copy()
        night = self.nights[n][1]
        colors, moving = night["colors"], any(w in night["title"].lower() for w in ("sparkl", "swirl", "pulse", "chas", "danc", "moving", "stripe"))
        on = t * 1.6                                        # they come on from the bottom up
        for k, (half, top, foot) in enumerate(LIT):
            if on < len(LIT) - k:
                with pen(f) as d:
                    d.rectangle((MID - half, top, MID + half, foot), 0, 1)
                continue
            c = colors[(k + (int(t * 1.5) if moving else 0)) % len(colors)]
            fill(f, shape((MID - half, top, MID + half, foot), "rectangle"), LOOKS.get(c, 1), 1)
        with pen(f) as d:
            d.line((MID, 4, MID, 22), 1)
            if t * 2 % 2 < 1:
                d.ellipse((MID - 2, 1, MID + 2, 5), 1)
            if "sparkl" in night["title"].lower() or t % 20 > 17:                      # on the hour it sparkles
                rng = np.random.default_rng(int(t * 8))
                for x, y in zip(rng.integers(-44, 44, 16), rng.integers(60, 250, 16)):
                    x, y = int(MID + x), int(y)
                    d.line((x - 4, y, x + 4, y), 1); d.line((x, y - 4, x, y + 4), 1)
        if visitor and 6 < t % 20 < 17:                     # an old friend climbs up, and somebody comes to see
            up = min((t % 20 - 6) / 6, 1)
            pic = (~art.bigger(KONG)[0], art.bigger(KONG)[1])                     # white, at night
            y = round(230 - 124 * up)
            if up < 1 and int(t * 4) % 2:
                pic = tuple(a[:, ::-1] for a in pic)
            art.stamp(f, pic, MID + (40 if up < 1 else 34), y)
            if t % 20 > 11:
                jet = art.JET
                art.stamp(f, jet, round(-40 + (t % 20 - 11) * 45), 40)
        return f

    def frame(self, i):
        return self._draw(0, i / FPS)

    # -- by hand ----------------------------------------------------------------

    paged = flat = resets = True

    @property
    def too(self):
        """The next few times that the lights change."""
        same = lambda n: self.nights[n][1]["title"] == self.nights[n - 1][1]["title"]
        return [n for n in range(1, len(self.nights)) if not same(n)][:4]

    def stops(self):
        return len(self.nights)

    def pick(self, n, opened, t, age):
        return self._draw(n, age, False)
