"""The city's traffic cameras: where they all are, and what one of them sees.

The Department of Transportation puts them on https://webcams.nyctmc.org for people to look at. Say it's theirs wherever one's shown. There's no video, only a picture that changes every few seconds.
Where they are is a feed. The pictures aren't: one's fetched only when a display asks for it, and it's kept for a moment, so two displays don't fetch it twice."""
import collections
import re
import threading
import time
import urllib.parse

import net
from feeds import Feed

SITE = "https://webcams.nyctmc.org/api/cameras"
NAME = re.compile(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}")
AREA = 40.45, 40.95, -74.3, -73.65                          # south, north, west, east: anything outside isn't in the city
FEWEST = 100                                                # with fewer than this, something's wrong with the list
FRESH, KEPT, HEAVY = 1.5, 12, 1 << 20                       # seconds that a picture's good for, how many we keep, and most bytes in one


def listed(rows):
    """The site's list, as we hand it out: only the ones that are working."""
    out, (south, north, west, east) = [], AREA
    for c in rows:
        lat, lon, name = float(c["latitude"]), float(c["longitude"]), " ".join(str(c["name"]).split())
        if NAME.fullmatch(str(c["id"])) and name and south < lat < north and west < lon < east and str(c.get("isOnline")).lower() == "true":
            out.append(dict(id=c["id"], name=name[:120], lat=round(lat, 6), lon=round(lon, 6), borough=str(c.get("area") or "")[:20]))
    return sorted(out, key=lambda c: (c["name"], c["id"]))


class Cameras(Feed):
    name, title, source = "cameras", "Traffic cameras", "NYC Department of Transportation"
    every, keep = 12 * 3600, 14 * 86400

    def fetch(self, store, when=None):
        found = listed(net.get_json(SITE))
        if len(found) < FEWEST:
            raise ValueError(f"only {len(found)} cameras")
        return dict(cameras=found)


FEEDS = [Cameras()]


# ---- the pictures ---------------------------------------------------------------

class Lookout:
    """What the cameras see, for whoever's watching. Everyone shares it."""

    def __init__(self):
        self.lock, self.kept = threading.Lock(), collections.OrderedDict()                   # {camera: (when, its picture)}

    def picture(self, name):
        """A JPEG, 352 x 240 most of the time. None if there's no such camera, or it's being repaired."""
        if not NAME.fullmatch(name):
            return None
        with self.lock:
            at, body = self.kept.get(name, (0, None))
        if at and time.monotonic() - at < FRESH:
            return body
        try:
            body = net.get(f"{SITE}/{urllib.parse.quote(name)}/image", 8)
        except net.Refused as e:
            if e.code != 404:
                raise
            body = b""
        if len(body) > HEAVY:
            raise ValueError("a very heavy picture")
        body = body if body.startswith(b"\xff\xd8\xff") else None       # one that's being repaired sends a sign that says so, as a PNG
        with self.lock:
            self.kept[name] = time.monotonic(), body
            self.kept.move_to_end(name)
            while len(self.kept) > KEPT:
                self.kept.popitem(last=False)
        return body


lookout = Lookout()
