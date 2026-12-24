"""Every subway train running right now, and which stations it's between."""
import time
from concurrent.futures import ThreadPoolExecutor

import gtfs
import net
from feeds import Feed

URL = "https://api-endpoint.mta.info/Dataservice/mtagtfsfeeds/nyct%2Fgtfs"
PARTS = "", "-ace", "-bdfm", "-g", "-jz", "-nqrw", "-l"             # the Staten Island Railway is off the edge of the map
LATE = 900                                                          # a train whose next stop is further off than this hasn't left yet


def trains(body, now):
    """[dict(id, line, way, to, last, left, stops)] from one of the feeds. Stations are by the MTA's numbers for them.

    last and left are the station it was at last, and when it was there. stops: [station, time] for those still to come."""
    ahead, at = {}, {}
    for e in gtfs.entities(body):
        for number, into in ((3, ahead), (4, at)):
            if number in e:
                m = gtfs.fields(e[number][0])
                trip = gtfs.fields(m[1][0])
                into[gtfs.words(trip, 1)] = trip, m
    out = []
    for name, (trip, v) in at.items():
        stops = []
        for s in ahead.get(name, (None, {}))[1].get(2, []):
            s = gtfs.fields(s)
            t = gtfs.one(gtfs.fields(gtfs.one(s, 2) or gtfs.one(s, 3, b"")), 2, 0)
            stops.append([gtfs.words(s, 4), t])
        last, left = gtfs.words(v, 7), gtfs.one(v, 5, 0)
        way = (stops[0][0] if stops else last)[-1:]
        stops = [[s[:-1], t] for s, t in stops if t > now - 90 and s != last]
        if not stops or stops[0][1] > now + LATE or not last:
            continue
        # A train on its way to a station is listed as being there: 1 means it really is
        out.append(dict(id=name, line=gtfs.words(trip, 5), way=way, to=stops[-1][0], last=last[:-1], left=left, stops=stops[:4]))
    return out


class SubwayMap(Feed):
    name, title, source = "subway_map", "Every subway train", "MTA"
    every, keep, gap = 30, 300, 15

    def fetch(self, store, when=None):
        now = time.time()
        with ThreadPoolExecutor(len(PARTS)) as pool:
            jobs = [pool.submit(net.get, URL + part) for part in PARTS]
        out, wrong = [], None
        for job in jobs:
            try:
                out += trains(job.result(), now)
            except (OSError, ValueError) as e:              # the other lines are still worth showing
                wrong = e
        if not out and wrong:
            raise wrong
        return dict(trains=sorted(out, key=lambda t: t["id"]))

    def empty(self, data):
        return not data["trains"]


FEEDS = [SubwayMap()]
