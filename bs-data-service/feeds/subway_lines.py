"""The subway's stations and the lines between them, from the MTA's timetable. feeds/subway_map.py has the trains. How to draw it is up to the display."""
import collections
import io
import zipfile

import gtfs
import net
from feeds import Feed

URL = "https://rrgtfsfeeds.s3.amazonaws.com/gtfs_subway.zip"
LINES = {**{c: c for c in "1234567ACEBDFMGJZLNQRW"}, "GS": "S", "FS": "S", "H": "S"}               # without the Staten Island Railway


def lines(z):
    """dict(stations, links, passages) from the open timetable."""
    stops = {s["stop_id"]: s for s in gtfs.table(z, "stops.txt")}
    station = {k: s.get("parent_station") or k for k, s in stops.items()}
    line = {t["trip_id"]: t["route_id"].removesuffix("X") for t in gtfs.table(z, "trips.txt")}
    runs = collections.defaultdict(list)
    for s in gtfs.table(z, "stop_times.txt"):
        if line[s["trip_id"]] in LINES:
            runs[s["trip_id"]].append((int(s["stop_sequence"]), station[s["stop_id"]]))
    links = collections.defaultdict(set)                    # (station, next one): the lines that go there without stopping in between
    for trip, run in runs.items():
        run = [s for _, s in sorted(run)]
        for a, b in zip(run, run[1:]):
            links[tuple(sorted((a, b)))].add(LINES[line[trip]])
    used = sorted({s for pair in links for s in pair})
    if len(used) < 300:
        raise ValueError("most of the subway is missing")
    passages = {tuple(sorted((t["from_stop_id"], t["to_stop_id"]))) for t in gtfs.table(z, "transfers.txt")}
    return dict(stations={s: dict(name=stops[s]["stop_name"], lat=float(stops[s]["stop_lat"]), lon=float(stops[s]["stop_lon"])) for s in used},
                links=[[a, b, "".join(sorted(some))] for (a, b), some in sorted(links.items())],
                passages=[[a, b] for a, b in sorted(passages) if a != b and a in used and b in used])


class SubwayLines(Feed):
    name, title, source = "subway_lines", "The subway's stations and lines", "MTA"
    every, keep, gap = 7 * 86400, 90 * 86400, 3600

    def fetch(self, store, when=None):
        with zipfile.ZipFile(io.BytesIO(net.get(URL, 60))) as z:
            return lines(z)


FEEDS = [SubwayLines()]
