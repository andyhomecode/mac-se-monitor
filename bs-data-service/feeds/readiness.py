"""Where the Navy's aircraft carriers are, from USNI News' weekly Fleet Tracker, and one website's guess at the DEFCON level.

The tracker is written for people, and only says which sea or port, so the places here are the middles of those. A carrier it doesn't
mention stays where it was last seen. The real DEFCON level is secret."""
import datetime as dt
import html
import re
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

import net
from feeds import Feed

NEWS = "https://news.usni.org/feed"
OLDER = "https://news.usni.org/category/fleet-tracker/feed"             # a few weeks behind, but it goes back months
DEFCON = "https://www.defconlevel.com/"
CARRIERS = {68: "Nimitz", 69: "Eisenhower", 70: "Vinson", 71: "Roosevelt", 72: "Lincoln", 73: "Washington", 74: "Stennis", 75: "Truman", 76: "Reagan", 77: "Bush", 78: "Ford", 79: "Kennedy"}
SEAS = {"Arabian Sea": (16, 63), "North Arabian Sea": (21, 62), "Red Sea": (20, 38.5), "Gulf of Aden": (12.5, 48), "Gulf of Oman": (24.5, 59), "Persian Gulf": (27, 51), "Strait of Hormuz": (26.5, 56.5),
        "Mediterranean Sea": (35, 18), "Eastern Mediterranean": (34, 31), "Western Mediterranean": (39, 5), "Adriatic Sea": (43, 15), "Aegean Sea": (38.5, 25), "Ionian Sea": (38, 19),
        "Indian Ocean": (-5, 78), "Andaman Sea": (10, 96), "Laccadive Sea": (8, 75), "Bay of Bengal": (14, 88), "Singapore Strait": (1.2, 104), "South China Sea": (13, 114), "East China Sea": (29, 125),
        "Philippine Sea": (19, 132), "Sea of Japan": (40, 135), "Java Sea": (-5, 111), "Coral Sea": (-18, 155), "Eastern Pacific": (29, -121), "Western Pacific": (20, 145), "Pacific Ocean": (25, -160), "Pacific": (25, -160),
        "Western Atlantic": (34, -73), "Eastern Atlantic": (40, -15), "Atlantic Ocean": (38, -45), "Atlantic": (38, -45), "North Sea": (56, 3), "Norwegian Sea": (68, 3), "Baltic Sea": (57, 19), "English Channel": (50, -1),
        "Caribbean Sea": (15, -73), "Caribbean": (15, -73), "Gulf of Mexico": (25, -90), "Gulf of America": (25, -90), "Gulf of Alaska": (57, -146), "Bering Sea": (58, -178)}
PORTS = {"Norfolk": (36.95, -76.33), "Newport News": (36.98, -76.44), "Bremerton": (47.56, -122.65), "San Diego": (32.69, -117.19), "North Island": (32.7, -117.2), "Yokosuka": (35.29, 139.67), "Sasebo": (33.16, 129.71),
         "Pearl Harbor": (21.35, -157.95), "Guam": (13.44, 144.66), "Singapore": (1.32, 104.02), "Busan": (35.1, 129.1), "Manila": (14.58, 120.95), "Bahrain": (26.2, 50.6), "Jebel Ali": (25, 55.05), "Duqm": (19.67, 57.7),
         "Souda Bay": (35.49, 24.12), "Crete": (35.49, 24.12), "Naples": (40.84, 14.26), "Marseille": (43.33, 5.35), "Split": (43.5, 16.43), "Rota": (36.62, -6.35), "Mayport": (30.39, -81.4), "Oslo": (59.9, 10.7),
         "Port Klang": (3, 101.35), "Laem Chabang": (13.08, 100.88), "Da Nang": (16.1, 108.2), "Everett": (47.98, -122.22), "St. Thomas": (18.33, -64.93), "Portsmouth": (50.8, -1.1)}
PLACES = {**SEAS, **PORTS}
_place = re.compile(r"\b(" + "|".join(sorted(map(re.escape, PLACES), key=len, reverse=True)) + r")\b")


def words(piece):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", piece))).strip()


def place_in(text):
    """The last place a sentence names, unless that's only where the ship came from."""
    found = [m for m in _place.finditer(text) if not re.search(r"\b(from|based|homeported)\b[^,.]{0,25}$", text[:m.start()])]
    return found[-1][1] if found else None


def sightings(body):
    """{carrier's number: the place} from one week's tracker, as HTML."""
    out, near = {}, None
    for tag, piece in re.findall(r"(?s)<(h[1-6]|p|figcaption)\b[^>]*>(.*?)</\1>", body):
        text = words(piece)
        if tag == "figcaption" or "US Navy photo" in text:
            continue                                        # a caption says where they were some other day
        if tag[0] == "h":
            if text.startswith("In "):
                near = place_in(text) or near
            continue
        for sentence in re.split(r"(?<=[a-z\d)]\.)\s+(?=[A-Z])", text):
            if re.search(r"homeported|is based|composed of|embarked (?:on|aboard)", sentence):
                continue
            for number, name in CARRIERS.items():
                if (f"CVN-{number})" in sentence or re.search(rf"\b{name}\b (?:Carrier Strike Group|CSG)", sentence)) and number not in out:
                    where = place_in(sentence) or near
                    if where:
                        out[number] = where
    return out


def reports(body):
    """[(when, the HTML)] of the trackers in an RSS feed."""
    return sorted((round(parsedate_to_datetime(i.findtext("pubDate")).timestamp()), i.findtext("{http://purl.org/rss/1.0/modules/content/}encoded") or "")
                  for i in ET.fromstring(body).iter("item") if "Fleet and Marine Tracker" in (i.findtext("title") or ""))


class Carriers(Feed):
    """"was" and "moved" are the place before, and when a report first had it somewhere else."""
    name, title, source = "carriers", "Aircraft carriers", "USNI News"
    every, keep = 6 * 3600, 14 * 86400

    def fetch(self, store, when=None):
        kept = store.cache("carriers") or dict(newest=0, seen={})
        found = ([] if kept["newest"] else reports(net.get(OLDER, 40))) + reports(net.get(NEWS, 40))
        for at, body in sorted(found):
            spots = sightings(body)
            if at <= kept["newest"] or not spots:
                continue
            kept["newest"] = at
            for number, where in spots.items():
                old = kept["seen"].get(str(number))
                kept["seen"][str(number)] = dict(where=where, seen=at, **(dict(was=old["where"], moved=at) if old and old["where"] != where else
                                                                          {k: old[k] for k in ("was", "moved")} if old else dict(was=None, moved=None)))
        if not kept["newest"]:
            raise ValueError("no fleet tracker in the feed")
        store.cache("carriers", kept)
        return dict(as_of=kept["newest"], carriers=[
            dict(number=int(n), name=CARRIERS[int(n)], lat=PLACES[c["where"]][0], lon=PLACES[c["where"]][1], in_port=c["where"] in PORTS, **c)
            for n, c in sorted(kept["seen"].items(), key=lambda p: (-p[1]["seen"], p[1]["where"] in PORTS, int(p[0])))])


def guess(page):
    """(the level, when they said so, what's behind it) from their front page."""
    found = re.search(r'eyebrow-level">\s*DEFCON ([1-5])\s*<', page)
    if not found:
        raise ValueError("no level on the page")
    when = re.search(r'<time datetime="([^"]+)" itemprop="dateModified"', page)
    why = re.search(r'(?s)rotator__text">(.*?)</a>', page)
    return int(found[1]), round(dt.datetime.fromisoformat(when[1]).timestamp()) if when else None, words(why[1]) if why else None


class Defcon(Feed):
    """A guess by defconlevel.com, from the news. 1 is the worst. "why" is their top story, or null, and "headlines" are what they're watching, newest first."""
    name, title, source = "defcon", "A guess at the DEFCON level", "defconlevel.com"
    every, keep = 6 * 3600, 2 * 86400

    def fetch(self, store, when=None):
        level, at, why = guess(net.get(DEFCON, 30).decode(errors="replace"))
        items = ET.fromstring(net.get(DEFCON + "feed", 30)).iter("item")
        return dict(level=level, updated=at, why=why, headlines=[dict(time=round(parsedate_to_datetime(i.findtext("pubDate")).timestamp()), title=words(i.findtext("title") or "")) for i in items][:6])


FEEDS = [Carriers(), Defcon()]
