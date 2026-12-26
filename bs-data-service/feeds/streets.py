"""Which streets are closed: the big ones, from the Department of Transportation's weekly list, and the ones a parade or a procession is going down,
with its route, worked out from the permit's words and the city's own map of every street."""
import datetime as dt
import heapq
import html.parser
import math
import re
import urllib.parse

import net
from feeds import Feed
from places import ZONE, today, unix

WEEKLY = "https://www.nyc.gov/html/dot/html/motorist/weektraf.shtml"
PERMITS = "https://data.cityofnewyork.us/resource/tvpp-9vvx.json?"
STREETS = "https://data.cityofnewyork.us/resource/inkn-q76z.json?"
DAYS, MOST = 16, 6                                          # how far ahead to look for parades, and how many to keep
BOROUGHS = {"Manhattan": 1, "Bronx": 2, "Brooklyn": 3, "Queens": 4, "Staten Island": 5}
GAP = 220                                                   # meters that a route may jump, where the map or the permit has a hole
MARGIN, SHAPE = .002, 2.                                    # how much of the map to have around a route: degrees more than it needs, and how much wider than tall
KINDS = {"STREET": "ST", "AVENUE": "AVE", "AV": "AVE", "BOULEVARD": "BLVD", "PARKWAY": "PKWY", "PLACE": "PL", "ROAD": "RD", "DRIVE": "DR", "EXPRESSWAY": "EXPY", "TERRACE": "TER", "LANE": "LN", "COURT": "CT",
         "HIGHWAY": "HWY", "SQUARE": "SQ", "PLAZA": "PLZ", "TURNPIKE": "TPKE"}
SIDES = {"EAST": "E", "WEST": "W", "NORTH": "N", "SOUTH": "S"}
NUMBERS = {w: str(n + 1) for n, w in enumerate("FIRST SECOND THIRD FOURTH FIFTH SIXTH SEVENTH EIGHTH NINTH TENTH ELEVENTH TWELFTH".split())}
MONTHS = "January February March April May June July August September October November December".split()
A_DATE = re.compile(rf"({'|'.join(MONTHS)})\s+(\d{{1,2}})(?:st|nd|rd|th)?,?\s+(\d{{4}})")


# -- the weekly list ------------------------------------------------------------

class _Page(html.parser.HTMLParser):
    """The list as [(kind of tag, its words)]: h2 h3 h4, p, li, and strong for the headings that aren't in a paragraph."""
    KEEP = {"h2", "h3", "h4", "p", "li", "strong"}

    def __init__(self, page):
        super().__init__()
        self.out, self.open = [], None
        self.feed(page)

    def handle_starttag(self, tag, attrs):
        if tag in self.KEEP and not (tag == "strong" and self.open):
            self.open = tag
            self.out.append([tag, ""])

    def handle_endtag(self, tag):
        if tag == self.open:
            self.open = None

    def handle_data(self, words):
        if self.open:
            self.out[-1][1] += words


def closures(page):
    """[(borough, place, words, event)]"""
    page = re.sub(r"(?s)<!--.*?-->", "", page)
    start = page.find("Weekly Traffic Advisory", page.find("Citywide Events Calendar"))
    if start < 0:
        raise ValueError("the weekly list has changed")
    out, area, place, event = [], "", None, False
    for tag, words in _Page(page[start:]).out:
        words = " ".join(words.split())
        if not words:
            continue
        if tag == "h2":
            if words.startswith(("About", "NYC", "More on")):
                break                                       # the foot of the page
            area, place, event = words, None, False
        elif tag == "h3":
            place, event = None, "Events" in words
        elif tag == "h4" or (tag == "strong" and not event):
            place = dict(area=area, place=words, words="", event=event)
            out.append(place)
        elif area and place:
            place["words"] += ("\n" if place["words"] else "") + ("- " if tag == "li" else "") + words
    return [c for c in out if c["area"] and c["words"]]


def dates(words):
    """The days it names: (the first, the last), or None twice."""
    found = [dt.date(int(y), MONTHS.index(m) + 1, int(d)) for m, d, y in A_DATE.findall(words)]
    return (min(found), max(found)) if found else (None, None)


def over(words, day):
    """Is it done? Only if its last date is past, and it isn't going on from there."""
    _, last = dates(words)
    ends = re.search(rf"\b(?:until|through|to)\b[^.]{{0,14}}{A_DATE.pattern}", words)
    return bool(last and last < day and (ends or not re.search(r"starting|continue|approximately|expected|the end of", words, re.I)))


class Closures(Feed):
    name, title, source = "street_closures", "Streets closed this week", "NYC Department of Transportation"
    every, keep = 6 * 3600, 3 * 86400

    def fetch(self, store, when=None):
        found = closures(net.get(WEEKLY).decode("utf8", "replace"))
        if not found:
            raise ValueError("nothing on the weekly list")
        out = []
        for c in found:
            if not over(c["words"], today()):
                first, last = dates(c["words"])
                out.append(dict(c, starts=str(first) if first else None, ends=str(last) if last else None))
        return dict(closures=out)

    def empty(self, data):
        return not data["closures"]


# -- parades --------------------------------------------------------------------

def street(name):
    """A street as the city's map writes it: "EAST  106 STREET" is "E 106 ST"."""
    words = re.sub(r"[^\w\s-]", "", name.upper()).split()
    if words and words[0] in SIDES and len(words) > 2:
        words[0] = SIDES[words[0]]
    if len(words) > 1 and words[-1] in KINDS:
        words[-1] = KINDS[words[-1]]
    if len(words) > 2 and words[-1] in SIDES:
        words[-1], words[-2] = SIDES[words[-1]], KINDS.get(words[-2], words[-2])
    return " ".join(re.sub(r"^(\d+)(?:ST|ND|RD|TH)$", r"\1", NUMBERS.get(w, w)) for w in words)


def legs(place):
    """[(street, from, to)], from a permit's "3 AVENUE between EAST 106 STREET and EAST 116 STREET, ..." """
    out = []
    for part in re.split(r",\s*", place):
        m = re.fullmatch(r"\s*(?:.*:\s*)?(.+?)\s+between\s+(.+?)\s+and\s+(.+?)\s*", part, re.I)
        if m:
            leg = tuple(street(s) for s in m.groups())
            if leg not in out:
                out.append(leg)
    return out


def meters(a, b):
    return math.hypot((a[0] - b[0]) * 111320 * math.cos(math.radians(a[1])), (a[1] - b[1]) * 110540)


class Roads:
    """The streets a route's on, joined up where they meet."""

    def __init__(self, rows):
        self.lines = {}                                     # street: [its pieces, each a list of points]
        for r in rows:
            for line in r["the_geom"]["coordinates"]:
                self.lines.setdefault(" ".join(r["full_street_name"].split()), []).append([(round(x, 5), round(y, 5)) for x, y in line])

    def corner(self, a, b):
        """Where street a meets b, as places on a: the ends of its pieces that are nearest. None if they don't."""
        ends = lambda s: {p for line in self.lines.get(s, ()) for p in (line[0], line[-1])}
        ours, theirs = ends(a), ends(b)
        found = sorted((min(meters(p, q) for q in theirs), p) for p in ours) if theirs else []
        return [p for far, p in found if far < max(found[0][0] + 1, 25)] if found and found[0][0] < 90 else []

    def along(self, a, starts, ends):
        """The shortest way down one street, from any of some places to any of some others."""
        to = {}
        for line in self.lines.get(a, ()):
            to.setdefault(line[0], []).append((line[-1], line))
            to.setdefault(line[-1], []).append((line[0], line[::-1]))
        for p in list(to):                                  # a gap in the map, or the other side of a wide avenue
            for q in to:
                if p != q and meters(p, q) < 45:
                    to[p].append((q, [p, q]))
        heap, seen = [(0, p, [p]) for p in starts if p in to], set()
        heapq.heapify(heap)
        while heap:
            far, p, way = heapq.heappop(heap)
            if p in ends:
                return way
            if p in seen:
                continue
            seen.add(p)
            for q, line in to[p]:
                if q not in seen:
                    heapq.heappush(heap, (far + sum(meters(m, n) for m, n in zip(line, line[1:])), q, way + line[1:]))
        return None


def route(wanted, roads):
    """[(street, its points)], end to end. The permit's legs aren't always in order, or the right way round."""
    found = []
    for a, b, c in wanted:
        starts, ends = roads.corner(a, b), roads.corner(a, c)
        way = roads.along(a, starts, set(ends)) if starts and ends else None
        if way and len(way) > 1:
            found.append((a, way))
    for k in range(len(found) - 1, 0, -1):                  # a leg that's part of the one next to it, on the same street, was said twice
        (a, one), (b, two) = found[k - 1], found[k]
        if a == b and (set(one) <= set(two) or set(two) <= set(one)):
            found[k - 1:k + 1] = [(a, max(one, two, key=len))]
    if not found:
        return []
    if len(found) > 1:                                      # the first starts at whichever end is farther from the second
        first, second = found[0][1], found[1][1]
        near = lambda p: min(meters(p, second[0]), meters(p, second[-1]))
        if near(first[0]) < near(first[-1]):
            found[0] = found[0][0], first[::-1]
    out = [found[0]]
    for a, way in found[1:]:
        last = out[-1][1][-1]
        way = way if meters(last, way[0]) <= meters(last, way[-1]) else way[::-1]
        if meters(last, way[0]) > GAP:
            return []                                       # two places at once isn't a parade
        if a == out[-1][0]:
            out[-1] = a, out[-1][1] + way[way[0] == last:]
        else:
            out.append((a, way))
    return out


def closed(rows):
    """The permits that go down more than one street, or are a parade's. The parades first, then by when."""
    out = {}
    for r in rows:
        name = " ".join(r["event_name"].split())
        got = legs(r.get("event_location") or "")
        if len(got) > (0 if r["event_type"] == "Parade" else 2) and r.get("event_borough") in BOROUGHS:
            out.setdefault((name, r["start_date_time"]), dict(name=name, kind=r["event_type"], borough=r["event_borough"], starts=unix(r["start_date_time"], ZONE), ends=unix(r["end_date_time"], ZONE), legs=got))
    return sorted(out.values(), key=lambda p: (p["kind"] != "Parade", p["starts"]))


class Parades(Feed):
    name, title, source = "parade_routes", "Parades, and the streets they go down", "NYC Open Data"
    every, keep = 12 * 3600, 3 * 86400

    def fetch(self, store, when=None):
        first, last = today(), today() + dt.timedelta(DAYS)
        rows = net.get_json(PERMITS + urllib.parse.urlencode({
            "$select": "event_name,event_type,event_borough,event_location,start_date_time,end_date_time", "$order": "start_date_time", "$limit": 60,
            "$where": f"start_date_time between '{first}T00:00:00' and '{last}T00:00:00' AND (event_type='Parade' OR upper(event_name) like '%PARADE%' OR upper(event_name) like '%PROCESSION%' OR upper(event_name) like '%MARATHON%' OR event_type='Religious Event')"}), 40)
        known, kept, out = store.cache("parade_routes") or {}, {}, []
        for p in closed(rows)[:MOST + 4]:
            key = f"{p['borough']} {p['legs']}"
            if key not in known:
                known[key] = self._draw(p)                  # a street doesn't move
            kept[key] = known[key]
            if known[key] and len(out) < MOST:
                out.append(dict({k: v for k, v in p.items() if k != "legs"}, **known[key]))
        store.cache("parade_routes", kept)
        return dict(parades=sorted(out, key=lambda p: p["starts"]))

    @staticmethod
    def _draw(p):
        """Its route, and the streets around it. None if the map hasn't got them."""
        names = sorted({s for leg in p["legs"] for s in leg})
        both = {n for s in names for n in (s, re.sub(r"^([EWNS]) ", r"\1  ", s))}               # the map has two spaces after an E or a W
        code = BOROUGHS[p["borough"]]
        listed = ",".join("'" + n.replace("'", "''") + "'" for n in sorted(both))
        ask = lambda where, most: net.get_json(STREETS + urllib.parse.urlencode({"$select": "full_street_name,the_geom", "$where": where, "$limit": most}), 40)
        found = route(p["legs"], Roads(ask(f"boroughcode='{code}' AND full_street_name in ({listed})", 3000)))
        if not found:
            return None
        points = [q for _, way in found for q in way]
        x, y = [q[0] for q in points], [q[1] for q in points]
        lean = math.cos(math.radians(y[0]))                 # a degree across is this much of a degree up
        wide, tall = (max(x) - min(x)) * lean * 1.4 + MARGIN, (max(y) - min(y)) * 1.4 + MARGIN
        wide, tall = max(wide, tall * SHAPE) / 2 / lean, max(tall, wide / SHAPE) / 2
        mx, my = (min(x) + max(x)) / 2, (min(y) + max(y)) / 2
        box = mx - wide, my - tall, mx + wide, my + tall
        near = ask(f"rw_type='1' AND within_box(the_geom, {box[3]:.5f}, {box[0]:.5f}, {box[1]:.5f}, {box[2]:.5f})", 6000)
        streets = [[(round(a, 5), round(b, 5)) for a, b in line] for r in near for line in r["the_geom"]["coordinates"]]
        return dict(route=[dict(street=a, path=way) for a, way in found], streets=streets, miles=round(sum(meters(a, b) for _, way in found for a, b in zip(way, way[1:])) / 1609.34, 2))

    def empty(self, data):
        return not data["parades"]


FEEDS = [Closures(), Parades()]
