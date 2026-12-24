"""How high the water is near New Paltz, from the USGS: in a well at the college, and in the Wallkill River.

A well's number is feet down to the water, so a smaller one is more water. 50 questions an hour is their limit."""
import datetime as dt

import net
from feeds import Feed
from places import today, unix

API = "https://api.waterdata.usgs.gov/"
LATEST = API + "ogcapi/v1/collections/latest-continuous/items?f=json&properties=time,value,parameter_code&skipGeometry=true&monitoring_location_id="
DAILY = API + "ogcapi/v1/collections/daily/items?f=json&properties=time,value,statistic_id,parameter_code&skipGeometry=true&limit=400&statistic_id=00003&monitoring_location_id={}&parameter_code={}&time={}/.."
USUAL = API + ("statistics/v0/observationNormals?computation_type=arithmetic_mean&computation_type=minimum&computation_type=maximum"
               "&monitoring_location_id={}&parameter_code={}&start_date={:%m-%d}&end_date={:%m-%d}")
WELL, RIVER = "USGS-414429074052001", "USGS-01371500"
DEPTH, HEIGHT, FLOW = "72019", "00065", "00060"


def latest(site):
    """{what: (value, time)}"""
    found = {}
    for f in net.get_json(LATEST + site)["features"]:
        p = f["properties"]
        if p.get("value"):
            found[p["parameter_code"]] = float(p["value"]), unix(p["time"])
    return found


def slow(store, site, code):
    """The last three months, and what's usual for today. Changes once a day, so it's only asked for then."""
    day, name = today(), f"water_{site}"
    kept = store.cache(name)
    if kept and kept["day"] == str(day):
        return kept
    got = net.get_json(DAILY.format(site, code, day - dt.timedelta(days=90)))["features"]
    days = sorted([p["time"], float(p["value"])] for p in (f["properties"] for f in got) if p.get("value"))
    usual = {}
    try:
        for f in net.get_json(USUAL.format(site, code, day, day))["features"]:
            for v in f["properties"]["data"][0]["values"]:
                if v.get("value"):
                    usual[v["computation"]] = float(v["value"])
    except (KeyError, IndexError):
        pass
    kept = dict(day=str(day), days=days, usual=usual)
    store.cache(name, kept)
    return kept


def normal(usual):
    """What they call the minimum depth is sometimes the maximum, so sort them."""
    if len(usual) < 3 or min(usual.values()) <= 0:
        return None
    a, b = sorted((usual["minimum"], usual["maximum"]))
    return dict(mean=usual["arithmetic_mean"], least=a, most=b)


class Well(Feed):
    name, title, source = "well", "The well in New Paltz", "USGS"
    every, keep = 1800, 24 * 3600

    def fetch(self, store, when=None):
        depth, t = latest(WELL)[DEPTH]
        s = slow(store, WELL, DEPTH)
        return dict(as_of=t, depth_ft=depth, usual_ft=normal(s["usual"]), days=s["days"])


class River(Feed):
    name, title, source = "river", "The Wallkill River at Gardiner", "USGS"
    every, keep = 1800, 24 * 3600

    def fetch(self, store, when=None):
        got = latest(RIVER)
        height, t = got[HEIGHT]
        s = slow(store, RIVER, FLOW)
        return dict(as_of=t, height_ft=height, flow_cfs=got[FLOW][0] if FLOW in got else None, usual_cfs=normal(s["usual"]), days_cfs=s["days"])


FEEDS = [Well(), River()]
