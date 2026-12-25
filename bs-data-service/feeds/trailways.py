"""The Trailways bus between New York and New Paltz: the company's own timetable, for the next few days.

The timetable is a zip file (GTFS) of over 200 MB, nearly all of it the shapes of the roads. We only ask for the parts of it we need,
which is about 250 KB."""
import csv
import datetime as dt
import io
import zipfile

import net
from feeds import Feed
from places import ZONE, today

URL = "https://cmscdn.trailways.com/gtfs/trailways_gtfs.zip"
NEW_YORK, NEW_PALTZ = {"NYNYCPABT"}, {"NYNPZNPLT", "NYNPZPKRD", "NYNPZSUNY"}            # Port Authority; the village, the Park & Ride and SUNY
VILLAGE = "NYNPZNPLT"
NAMES = {"NYNYCPABT": "Port Authority", "NYNPZNPLT": "New Paltz", "NYNPZPKRD": "Park & Ride", "NYNPZSUNY": "SUNY New Paltz"}
DAYS = 5


class Far(io.RawIOBase):
    """A file on a web server, for zipfile to read parts of."""

    def __init__(self, url):
        self.url, self.at = url, 0
        tail = net.get(url, 60, {"Range": "bytes=-65536"})  # the list of what's in it is at the end
        self.tail, self.size = tail, self._length(tail)

    @staticmethod
    def _length(tail):
        """How long the whole file is, from the end of the zip: where its list starts, how long that is, and the end record."""
        k = tail.rfind(b"PK\x05\x06")
        if k < 0:
            raise ValueError("not a zip file")
        n = lambda a: int.from_bytes(tail[k + a:k + a + 4], "little")
        return n(16) + n(12) + len(tail) - k

    def readable(self):
        return True

    seekable = readable

    def seek(self, to, whence=0):
        self.at = to + (0, self.at, self.size)[whence]
        return self.at

    def tell(self):
        return self.at

    def readinto(self, b):
        end = min(self.at + len(b), self.size)
        if end <= self.at:
            return 0
        start = self.size - len(self.tail)
        got = self.tail[self.at - start:end - start] if self.at >= start else net.get(self.url, 60, {"Range": f"bytes={self.at}-{end - 1}"})
        if len(got) != end - self.at:                       # it sent the whole file, for one
            raise ValueError("not the part we asked for")
        b[:len(got)] = got
        self.at = end
        return len(got)


def running(day, weekly, changes):
    """The services that run on a day."""
    s = f"{day:%Y%m%d}"
    on = {c["service_id"] for c in weekly if c["start_date"] <= s <= c["end_date"] and c[f"{day:%A}".lower()] == "1"}
    for c in changes:
        if c["date"] == s:
            (on.add if c["exception_type"] == "1" else on.discard)(c["service_id"])
    return on


def moment(day, words):
    """Unix time of "24:10:00" on a day: ten past midnight, the day after."""
    h, m, s = map(int, words.split(":"))
    return round((dt.datetime.combine(day, dt.time()) + dt.timedelta(hours=h, minutes=m, seconds=s)).replace(tzinfo=ZONE).timestamp())


def ride(rows, names, starts, ends):
    """The part of a trip that's between two places: [(stop, name, arrives, leaves)]. None if it doesn't go that way."""
    on = [k for k, r in enumerate(rows) if r["stop_id"] in starts and r.get("pickup_type") != "1"]
    off = [k for k, r in enumerate(rows) if r["stop_id"] in ends and r.get("drop_off_type") != "1"]
    village = lambda some, k: next((j for j in some if rows[j]["stop_id"] == VILLAGE), some[k] if some else None)
    a, b = village(on, 0), village(off, -1)
    if a is None or b is None or a >= b:
        return None
    return [(r["stop_id"], names.get(r["stop_id"], r["stop_id"]), r["arrival_time"] or r["departure_time"], r["departure_time"] or r["arrival_time"]) for r in rows[a:b + 1]
            if r["arrival_time"] or r["departure_time"]]


def timetable(tables, first, days=DAYS):
    """{"north": [bus...], "south": [...]}, each with when it leaves and arrives, and its stops."""
    names = {s["stop_id"]: NAMES.get(s["stop_id"], s["stop_name"].split(" (")[0]) for s in tables["stops"]}
    trips, out = {}, {"north": [], "south": []}
    for r in tables["stop_times"]:
        trips.setdefault(r["trip_id"], []).append(r)
    rides = []
    for t in tables["trips"]:
        rows = sorted(trips.get(t["trip_id"], []), key=lambda r: int(r["stop_sequence"]))
        for way, a, b in (("north", NEW_YORK, NEW_PALTZ), ("south", NEW_PALTZ, NEW_YORK)):
            part = ride(rows, names, a, b)
            if part:
                rides.append((way, t["service_id"], t["route_id"].split("_")[1] if "_" in t["route_id"] else t["route_id"], part))
    for n in range(days):
        day = first + dt.timedelta(days=n)
        on = running(day, tables["calendar"], tables["calendar_dates"])
        for way, service, number, part in rides:
            if service in on:
                stops = [dict(name=name, at=moment(day, a if k else l)) for k, (_, name, a, l) in enumerate(part)]
                out[way].append(dict(leaves=stops[0]["at"], arrives=stops[-1]["at"], bus=number, stops=stops))
    for way in out:
        out[way].sort(key=lambda b: (b["leaves"], b["arrives"]))
    return out


class Trailways(Feed):
    name, title, source = "trailways", "The bus to New Paltz", "Trailways"
    every, keep, gap = 8 * 3600, 3 * 86400, 1800

    def fetch(self, store, when=None):
        z = zipfile.ZipFile(io.BufferedReader(Far(URL), 1 << 14))
        have, tables = z.namelist(), {}
        for t in ("stops", "trips", "stop_times", "calendar", "calendar_dates"):
            tables[t] = list(csv.DictReader(io.StringIO(z.read(t + ".txt").decode("utf-8-sig")))) if t + ".txt" in have else []
        found = timetable(tables, today() - dt.timedelta(days=1), DAYS + 1)             # yesterday's last one gets in after midnight
        if not found["north"] or not found["south"]:
            raise ValueError("no buses between New York and New Paltz")
        return found


FEEDS = [Trailways()]
