"""Leaving from around the corner: F trains at East Broadway, two buses, and Citi Bikes."""
import os
import time

import net
from feeds import Feed
from places import unix

TRAINS = "https://api.wheresthefuckingtrain.com/by-id/F16"
BUSES = "https://bustime.mta.info/api/siri/stop-monitoring-v2.json?key={}&MonitoringRef={}"
STOPS = {"401150": "Abingdon Sq", "404287": "Battery Pk City"}                 # the stop's number, and where its buses go
BIKES = "https://gbfs.citibikenyc.com/gbfs/en/station_status.json"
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


class CitiBike(Feed):
    name, title, source = "citibike", "Citi Bikes around the corner", "Citi Bike"
    every, keep, gap = 300, 1200, 60

    def fetch(self, store, when=None):
        found = [s for s in net.get_json(BIKES)["data"]["stations"] if s["station_id"] in STATIONS]
        if not found:
            raise ValueError("the station's gone")
        add = lambda k: sum(s.get(k) or 0 for s in found)
        return dict(bikes=add("num_bikes_available"), electric=add("num_ebikes_available"), docks=add("num_docks_available"))


FEEDS = [Subway(), Bus(), CitiBike()]
