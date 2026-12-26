"""Leaving from around the corner: F trains at East Broadway, two buses, and Citi Bikes. And what's wrong with them."""
import os
import re
import time

import net
from feeds import Feed
from places import miles, unix

TRAINS = "https://api.wheresthefuckingtrain.com/by-id/F16"
BUSES = "https://bustime.mta.info/api/siri/stop-monitoring-v2.json?key={}&MonitoringRef={}"
STOPS = {"401150": "Abingdon Sq", "404287": "Battery Pk City"}                 # the stop's number, and where its buses go
BIKES = "https://gbfs.citibikenyc.com/gbfs/en/station_status.json"
PLACES = "https://gbfs.citibikenyc.com/gbfs/en/station_information.json"        # their names and where they are
STATIONS = {"66dbc420-0aca-11e7-82f6-3863bb44ef7c", "2098714441479661752"}     # on the same corner


def trains(reply):
    """The next few F trains each way. The odd other line turns up in the list."""
    out = []
    for key, way, to in (("N", "uptown", "Jamaica"), ("S", "downtown", "Coney Island")):
        out += [dict(line="F", way=way, to=to, time=unix(t["time"])) for t in [t for t in reply["data"][0][key] if t["route"] == "F"][:4]]
    return sorted(out, key=lambda t: t["time"])


class Subway(Feed):
    name, title, source = "subway", "F trains at East Broadway", "MTA, by way of wheresthefuckingtrain.com"
    every, keep, gap = 45, 300, 15

    def fetch(self, store, when=None):
        return dict(station="East Broadway", trains=trains(net.get_json(TRAINS)))

    def empty(self, data):
        return not any(t["time"] > time.time() for t in data["trains"])


def buses(reply, to):
    out = []
    for visit in reply["Siri"]["ServiceDelivery"]["StopMonitoringDelivery"][0].get("MonitoredStopVisit") or []:
        j = visit["MonitoredVehicleJourney"]
        call, line = j["MonitoredCall"], j["PublishedLineName"]
        t = call.get("ExpectedArrivalTime") or call.get("AimedArrivalTime")
        if t:
            out.append(dict(line=line[0] if isinstance(line, list) else line, to=to, time=unix(t), live="ExpectedArrivalTime" in call))
    return out


class Bus(Feed):
    name, title, source = "bus", "Buses around the corner", "MTA BusTime"
    every, keep, gap = 60, 300, 30

    def off(self):
        return "" if os.environ.get("BUSTIME_API_KEY") else "BUSTIME_API_KEY isn't set"

    def fetch(self, store, when=None):
        out = []
        for stop, to in STOPS.items():
            out += buses(net.get_json(BUSES.format(os.environ["BUSTIME_API_KEY"], stop)), to)
        return dict(buses=sorted(out, key=lambda b: b["time"]))

    def empty(self, data):
        return not data["buses"]


def bikes(status, places, near=5):
    """What's at our corner, and at the nearest few other stations. A station that isn't renting counts as nothing."""
    at = {s["station_id"]: s for s in status["data"]["stations"]}
    where = {s["station_id"]: s for s in places["data"]["stations"]}
    ours = [at[k] for k in sorted(STATIONS) if k in at]
    if not ours:
        raise ValueError("the station's gone")
    count = lambda some: {name: sum(s.get(f"num_{k}_available") or 0 for s in some) for name, k in (("bikes", "bikes"), ("electric", "ebikes"), ("docks", "docks"))}
    out, home = dict(count(ours), name=None, nearby=[]), [where[k] for k in sorted(STATIONS) if k in where]
    if home:
        here = lambda s: (s["lat"], s["lon"])
        out["name"] = home[0]["name"]
        others = [(miles(here(home[0]), here(p)), p["name"], at[k]) for k, p in where.items() if k not in STATIONS and at.get(k, {}).get("is_renting")]
        out["nearby"] = [dict(count([s]), name=name, miles=round(far, 2)) for far, name, s in sorted(others, key=lambda o: o[0])[:near]]
    return out


class CitiBike(Feed):
    name, title, source = "citibike", "Citi Bikes around the corner", "Citi Bike"
    every, keep, gap = 300, 1200, 60
    places, asked = dict(data=dict(stations=[])), 0

    def fetch(self, store, when=None):
        if time.time() - self.asked > 86400:                # stations don't move much
            try:
                self.places, self.asked = net.get_json(PLACES), time.time()
            except (OSError, ValueError):                   # we can do without the names
                pass
        return bikes(net.get_json(BIKES), self.places)


ALERTS = "https://api-endpoint.mta.info/Dataservice/mtagtfsfeeds/camsys%2F{}-alerts.json"
LINES, HERE = {"F": "F", "M14A+": "M14A", "M14A": "M14A", "M9": "M9"}, "F16"   # what they call ours, and what the board does; and East Broadway
SOON, WIDE = 7 * 86400, 12                                  # seconds ahead that planned work is worth knowing about. One for more lines than this is about a holiday, not a train


def english(part):
    """The plain words of something they say in several languages. Lines stay in brackets, as [F]; little pictures go."""
    said = {t.get("language"): t["text"] for t in (part or {}).get("translation", ())}
    out = re.sub(r"\[[^\]]* (?:icon|symbol)\] ?", "", said.get("en") or "").replace("\u00a0", " ")
    return re.sub(r"\n{3,}", "\n\n", re.sub(r"[ \t]+", " ", out)).strip()


def service(reply, now):
    """(what's wrong with our lines, now or within days, what's on now first; the subway lines in trouble right now)"""
    ours, others = [], set()
    for e in reply["entity"]:
        a = e.get("alert") or {}
        extra = a.get("transit_realtime.mercury_alert") or {}
        lines = {i["route_id"] for i in a.get("informed_entity", ()) if i.get("route_id")}
        times = [(p.get("start") or 0, p.get("end")) for p in a.get("active_period", ())]
        times = [(b, c) for b, c in times if not c or c > now]
        title, kind = english(a.get("header_text")), extra.get("alert_type") or ""
        if not lines or not times or not title or len(lines) > WIDE or "Schedule" in kind:
            continue
        begins, ends = min(times, key=lambda p: p[0])
        on = begins <= now
        if on:
            others |= {n for n in lines if re.fullmatch(r"[A-Z\d]", n)}
        mine = sorted({LINES[n] for n in lines & set(LINES)})
        if mine and begins < now + SOON:
            ours.append(dict(lines=mine, kind=kind.replace("Planned - ", ""), planned=kind.startswith("Planned"), title=title, words=english(a.get("description_text")), now=on,
                             begins=begins or None, ends=ends, when=english(extra.get("human_readable_active_period")) or None,
                             here=any(i.get("stop_id", "").startswith(HERE) for i in a["informed_entity"])))
    return sorted(ours, key=lambda s: (not s["now"], not s["here"], s["begins"] or 0)), others


class Service(Feed):
    name, title, source = "service", "What's wrong with the F and our buses", "MTA"
    every, keep, gap = 180, 1800, 60

    def fetch(self, store, when=None):
        now = time.time()
        ours, others = service(net.get_json(ALERTS.format("subway"), 40), now)
        try:
            ours += service(net.get_json(ALERTS.format("bus"), 40), now)[0]
        except (OSError, ValueError):                       # the trains matter more
            pass
        return dict(alerts=sorted(ours, key=lambda s: not s["now"])[:12], others=sorted(others - {"F"}))


FEEDS = [Subway(), Bus(), CitiBike(), Service()]
