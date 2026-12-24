"""The ferries on the water. NYC Ferry's boats say where they are. The Staten Island Ferry's go by the timetable, and it keeps to it.

Ships would need AIS. The free service for that, aisstream.io, closes at the end of 2026; see PLAN.md for doing it with an antenna."""
import datetime as dt
import time

import gtfs
import net
from feeds import Feed
from places import ZONE, bearing, miles, today

LIVE = "http://nycferry.connexionz.net/rtt/public/utility/gtfsrealtime.aspx/vehicleposition"
TIMES = "http://nycferry.connexionz.net/rtt/public/utility/gtfs.aspx"
STATEN = "http://www.nyc.gov/html/dot/downloads/misc/siferry-gtfs.zip"
KNOTS = 1.943844
DAYS = "monday tuesday wednesday thursday friday saturday sunday".split()


def seconds(clock):
    """Seconds since midnight. It goes past 24:00:00 for a trip after midnight."""
    h, m, s = map(int, clock.split(":"))
    return h * 3600 + m * 60 + s


def running(day, calendar, dates):
    """Which kinds of service run on a day."""
    d = day.strftime("%Y%m%d")
    on = {c["service_id"] for c in calendar if c[DAYS[day.weekday()]] == "1" and c["start_date"] <= d <= c["end_date"]}
    for x in dates:
        if x["date"] == d:
            (on.add if x["exception_type"] == "1" else on.discard)(x["service_id"])
    return on


def along(path, k):
    """(lat, lon, bearing) k of the way along a path."""
    long = [miles(a, b) for a, b in zip(path, path[1:])]
    left = k * sum(long)
    for (a, b), n in zip(zip(path, path[1:]), long):
        if left <= n and n:
            return a[0] + (b[0] - a[0]) * left / n, a[1] + (b[1] - a[1]) * left / n, bearing(a, b)
        left -= n
    return *path[-1], bearing(path[-2], path[-1])


def staten(timetable, now):
    """Where the Staten Island ferries should be."""
    routes, stops, calendar, dates, trips, times, shapes = timetable
    names = {s["stop_id"]: s["stop_name"].replace(" Ferry Terminal", "") for s in stops}
    paths, legs = {}, {}
    for p in sorted(shapes, key=lambda p: int(p["shape_pt_sequence"])):
        paths.setdefault(p["shape_id"], []).append((float(p["shape_pt_lat"]), float(p["shape_pt_lon"])))
    for s in sorted(times, key=lambda s: int(s["stop_sequence"])):
        legs.setdefault(s["trip_id"], []).append(s)
    out = []
    for back in (0, 1):                                     # yesterday's, for the ones that run past midnight
        day = today(now) - dt.timedelta(back)
        midnight = dt.datetime(day.year, day.month, day.day, tzinfo=ZONE).timestamp()
        on = running(day, calendar, dates)
        for t in trips:
            leg = legs.get(t["trip_id"], [])
            if t["service_id"] not in on or len(leg) < 2:
                continue
            start, end = midnight + seconds(leg[0]["departure_time"]), midnight + seconds(leg[-1]["arrival_time"])
            if start <= now < end:
                path = paths[t["shape_id"]]
                lat, lon, way = along(path, (now - start) / (end - start))
                far = sum(miles(a, b) for a, b in zip(path, path[1:]))
                out.append(dict(name="Staten Island Ferry", kind="staten", lat=round(lat, 5), lon=round(lon, 5), heading_deg=round(way),
                                speed_kt=round(far / 1.15078 / (end - start) * 3600, 1), to=names[leg[-1]["stop_id"]], arrives=int(end), live=False))
    return out


class Harbor(Feed):
    name, title, source = "harbor", "Ferries in the harbor", "NYC Ferry and NYC DOT"
    every, keep, gap = 30, 300, 15

    def __init__(self):
        self.asked, self.tables, self.staten, self.before = 0, None, None, {}

    def _timetables(self):
        if time.time() - self.asked > 86400 or not self.tables:
            routes, stops, trips, times = gtfs.tables(net.get(TIMES), "routes", "stops", "trips", "stop_times")
            stops = {s["stop_id"]: s for s in stops}
            calls = {}
            for s in times:
                calls.setdefault(s["trip_id"], {})[int(s["stop_sequence"])] = stops[s["stop_id"]]
            self.tables = {r["route_id"]: r["route_long_name"] for r in routes}, {t["trip_id"]: t for t in trips}, calls
            self.staten = gtfs.tables(net.get(STATEN), "routes", "stops", "calendar", "calendar_dates", "trips", "stop_times", "shapes")
            self.asked = time.time()

    def boats(self, body, now):
        routes, trips, calls = self.tables
        out, seen = [], {}
        for e in gtfs.entities(body):
            if 4 not in e:
                continue
            v = gtfs.fields(e[4][0])
            place, trip = gtfs.fields(v[2][0]), trips.get(gtfs.words(gtfs.fields(v[1][0]), 1)) if 1 in v else None
            if not trip or now - gtfs.one(v, 5, now) > 600:
                continue
            at, boat = (gtfs.one(place, 1), gtfs.one(place, 2)), gtfs.words(gtfs.fields(v[8][0]), 2)
            to = calls.get(trip["trip_id"], {}).get(gtfs.one(v, 3, 0))
            docked, last = gtfs.one(v, 4, 2) == 1, self.before.get(boat)
            way = bearing(last, at) if last and miles(last, at) > .02 else bearing(at, (float(to["stop_lat"]), float(to["stop_lon"]))) if to else None
            seen[boat] = at
            out.append(dict(name=boat, kind="ferry", lat=round(at[0], 5), lon=round(at[1], 5), heading_deg=way and round(way), speed_kt=round(gtfs.one(place, 5, 0) * KNOTS, 1),
                            to=trip["trip_headsign"].split(" (")[0], next=to and to["stop_name"], docked=docked, route=routes.get(trip["route_id"]), live=True))
        self.before = seen
        return out

    def fetch(self, store, when=None):
        self._timetables()
        now = time.time()
        return dict(boats=staten(self.staten, now) + self.boats(net.get(LIVE), now))

    def empty(self, data):
        return not data["boats"]


FEEDS = [Harbor()]
