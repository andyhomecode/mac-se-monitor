"""Named storms in the Atlantic, on the kind of paper chart people used to track them with a pencil.

Each has two pictures: what it is, and how far it is from here."""
import numpy as np

import art
import feeds
import icons
from paint import black, large, pattern, pen, words
from places import home, miles
from scenes.slides import Slides
from screen import H, W, font
from world import Map

FPS, MOST = 15, 3
WAYS = "north", "northeast", "east", "southeast", "south", "southwest", "west", "northwest"


class Hurricanes(Slides):
    name, fps, EACH = "hurricanes", FPS, 9
    short_for = 10
    uses = needs = "hurricanes",
    nothing = "there are no storms in the Atlantic."
    box, enter, title = None, "wipe", "Hurricanes"
    loading = "Boarding up the windows\u2026", art.bigger(icons.HURRICANE)

    def __init__(self, sample=False, when=None):
        d, _, _ = feeds.facts("hurricanes", sample)
        self.storms = d["storms"][:MOST]
        if not self.storms:
            raise feeds.Nothing
        m = self.map = Map((0, 0, W, 256), -100, -14, 5, 48)
        f = black()
        f[m.land] = pattern(.4)[m.land]; f[m.coast] = True
        with pen(f) as p:
            for lon in range(-90, -10, 10):
                x = m.at(lon, 0)[0]
                p.point([(x, y) for y in range(0, 256, 5)], 1)
            for lat in range(10, 50, 10):
                y = m.at(-100, lat)[1]
                p.point([(x, y) for x in range(0, W, 5)], 1)
            p.rectangle((0, 254, W, H), 0); p.line((0, 254, W, 254), 1, 2)
        self.still = f
        self.lay_out([lambda age, k=k, far=far: self._draw(k, far, age) for k in range(len(self.storms)) for far in (False, True)])

    def _swirl(self, f, x, y, r, t, hurricane):
        """The chart symbol, turning. A plain storm's middle is open."""
        gy, gx = np.mgrid[0:H, 0:W]
        far, a = np.hypot(gx - x, gy - y), np.arctan2(gy - y, gx - x)
        arms = np.cos(2 * (a + t * 2.4) + 3.2 * np.log(np.maximum(far, 1) / r + .2)) > .1 + far / r * .35
        on = ((far < r * .62) | (arms & (far < r * 1.7))) & (gy < 254)
        f[(far < r * 1.9) & (gy < 254)] &= pattern(.2)[(far < r * 1.9) & (gy < 254)]
        f[on] = True
        f[far < (r * .2 if hurricane else r * .45)] = False

    def _draw(self, k, far, t):
        """Storm k: its track and how strong it is. far: the way from here, and where it's going."""
        s, f = self.storms[k], self.still.copy()
        here = self.map.at(s["lon"], s["lat"])
        with pen(f) as d:
            pts = [self.map.at(lon, lat) for _, lat, lon in s["path"]]
            show = pts if far else pts[:max(int(len(pts) * min(t / 2, 1)), 1)]
            if len(show) > 1:
                d.line(show, 0, 7); d.line(show, 1, 3)
            if not far:
                kind = "Hurricane" if s["kind"] == "hurricane" else "Tropical Storm"
                wide = W - 28 - 90 * bool(s["category"])
                large(d, 14, 258, f"{kind} {s['name']}", wide, (36, 24), style="bold")
                words(d, 14, 302, f"{s['wind_mph']} mph winds", font(24, "New York"))
                if s["category"]:
                    d.ellipse((424, 260, 500, 336), 1); words(d, 463, 268, s["category"], font(48, "New York", "bold"), 0, .5)
            else:
                lat, lon = home()
                x, y = self.map.at(lon, lat)
                go = min(t / 1.5, 1)
                n = int(np.hypot(here[0] - x, here[1] - y) // 12)
                for q in range(1, int(n * go) + 1):         # dots, all the way from here
                    a, b = x + (here[0] - x) * q / n, y + (here[1] - y) * q / n
                    d.ellipse((a - 3, b - 3, a + 3, b + 3), 1, 0)
                d.rectangle((x - 6, y - 6, x + 6, y + 6), 0, 1); d.rectangle((x - 3, y - 3, x + 3, y + 3), 1)
                large(d, 14, 258, f"{round(miles((lat, lon), (s['lat'], s['lon'])), -1):,.0f} miles from here", W - 28, (36, 24), style="bold")
                going = f"Moving {WAYS[round(s['moving_deg'] / 45) % 8]} at {s['moving_mph']} mph" if s["moving_mph"] else "Not going anywhere"
                words(d, 14, 302, going, font(24, "New York"))
        for other in self.storms:
            x, y = self.map.at(other["lon"], other["lat"])
            self._swirl(f, x, y, 13 + 3.4 * other["category"], t, other["kind"] == "hurricane")
        return f
