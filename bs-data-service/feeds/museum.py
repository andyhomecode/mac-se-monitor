"""A few pictures a day from the Metropolitan Museum: public domain, and the kinds that look good in black and white."""
import hashlib
import io
import random
import time
import urllib.parse

from PIL import Image

import net
from feeds import Feed
from places import today

API = "https://collectionapi.metmuseum.org/public/collection/"
LOOK_FOR = ["Hokusai", "Hiroshige", "Albrecht D\u00fcrer", "Rembrandt etching", "Goya etching", "Kuniyoshi", "Utamaro", "Piranesi", "Winslow Homer", "Toulouse-Lautrec poster",
            "William Blake", "Pieter Bruegel print", "Edo cat", "ship woodcut", "Jacques Callot", "Honor\u00e9 Daumier lithograph", "Mary Cassatt print", "Van Gogh", "Japanese crane",
            "woodcut animal", "Ohara Koson", "engraving comet moon", "armor helmet", "Audubon bird"]
EACH_DAY, SIZE = 8, 1000                                    # SIZE: the longest side we keep, in pixels
KINDS = "print", "drawing", "paint", "wood", "illustrated", "album", "scroll", "screen", "helmet", "armor", "netsuke", "poster", "photograph"


def label(o):
    """What goes on the card next to it. None if we shouldn't, or can't, show it."""
    kind = f"{o.get('classification', '')} {o.get('objectName', '')}".lower()
    if not o.get("isPublicDomain") or not o.get("primaryImageSmall") or not any(k in kind for k in KINDS):
        return None
    return dict(title=o["title"].strip(), artist=o.get("artistDisplayName", ""), about=o.get("artistDisplayBio", ""), date=o.get("objectDate", ""), medium=o.get("medium", ""),
                culture=o.get("culture", ""), department=o.get("department", ""), number=o["objectID"], image=o["primaryImageSmall"])


class Museum(Feed):
    name, title, source = "museum", "Today at the museum", "The Metropolitan Museum of Art, Open Access"
    every, keep = 6 * 3600, 5 * 86400

    def fetch(self, store, when=None):
        day = str(today())
        old = store.cache("museum") or {}
        if old.get("day") == day and all(store.has_picture(p["picture"]) for p in old["pictures"]):
            return dict(pictures=old["pictures"])
        pick, found = random.Random(day), []
        for artist in pick.sample(LOOK_FOR, len(LOOK_FOR)):
            if len(found) == EACH_DAY:
                break
            try:
                ids = net.get_json(f"{API}v1.1/search?" + urllib.parse.urlencode(dict(q=artist, hasImages="true", isPublicDomain="true", limit=100)), 30)["objectIDs"] or []
                for number in pick.sample(ids[:40], min(4, len(ids[:40]))):
                    time.sleep(.2)
                    o = label(net.get_json(f"{API}v1/objects/{number}"))
                    if o:
                        found.append(self._picture(store, o))
                        break
            except (OSError, ValueError, KeyError) as e:
                print(f"museum: no {artist}:", net.clean(e), flush=True)
        if len(found) < 3:
            raise ValueError("hardly any pictures")
        store.cache("museum", dict(day=day, pictures=found))
        return dict(pictures=found)

    @staticmethod
    def _picture(store, o):
        address = urllib.parse.quote(o.pop("image"), safe=":/")
        im = Image.open(io.BytesIO(net.get(address, 40)))
        im.thumbnail((SIZE, SIZE))
        if min(im.size) < 200:
            raise ValueError("too small")
        body = io.BytesIO()
        im.convert("L").save(body, "JPEG", quality=88)      # only ever shown in black and white
        name = store.picture(f"pictures/museum/{hashlib.sha1(address.encode()).hexdigest()[:12]}.jpg", body.getvalue())
        return dict(o, picture=name, width=im.width, height=im.height)

    def next(self, fetched):
        return fetched + self.every


FEEDS = [Museum()]
