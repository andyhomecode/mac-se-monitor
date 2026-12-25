"""Elevators and escalators that don't: the subway's, from the MTA, and everyone else's, from calls to 311."""
import collections
import datetime as dt
import urllib.parse

import net
from feeds import Feed
from places import ZONE, today

SUBWAY = "https://api-endpoint.mta.info/Dataservice/mtagtfsfeeds/nyct%2Fnyct_ene{}.json"
CALLS = "https://data.cityofnewyork.us/resource/erm2-nwe9.json?"
ABOUT = "upper(complaint_type)='ELEVATOR'"
HERE = "03 MANHATTAN"                                       # the community board


def when(words):
    """The MTA's "12/25/2026 10:19:00 AM", or None."""
    try:
        return round(dt.datetime.strptime(words, "%m/%d/%Y %I:%M:%S %p").replace(tzinfo=ZONE).timestamp())
    except (TypeError, ValueError):
        return None


def broken(outages):
    """What's out of order in the subway now, latest first."""
    out = [dict(station=o["station"], lines=[x for x in o["trainno"].split("/") if x], kind="escalator" if o["equipmenttype"] == "ES" else "elevator", where=o["serving"],
                since=when(o["outagedate"]), until=when(o["estimatedreturntoservice"]), why=o["reason"]) for o in outages if o["isupcomingoutage"] == "N"]
    return sorted(out, key=lambda o: -(o["since"] or 0))


def street(words):
    """"60 EAST   93 STREET" -> "60 East 93 Street"."""
    return " ".join(w.capitalize() for w in (words or "").split())


class Lifts(Feed):
    name, title, source = "lifts", "Elevators out of order", "the MTA, and NYC Open Data"
    every, keep = 900, 6 * 3600

    def _calls(self, **ask):
        return net.get_json(CALLS + urllib.parse.urlencode({"$" + k: v for k, v in ask.items()}), 40)

    def fetch(self, store, when=None):
        out = broken(net.get_json(SUBWAY.format("")))
        try:
            have = collections.Counter("escalator" if e["equipmenttype"] == "ES" else "elevator" for e in net.get_json(SUBWAY.format("_equipments"), 40) if e.get("isactive") == "Y")
        except (OSError, ValueError, KeyError) as e:        # nice to know, no more
            print("lifts:", net.clean(e), flush=True)
            have = {}
        year, month = today() - dt.timedelta(days=365), today() - dt.timedelta(days=30)
        worst = self._calls(select="incident_address,borough,count(*) as n", where=f"{ABOUT} and created_date>'{year}' and incident_address is not null",
                            group="incident_address,borough", order="n desc", limit=5)
        boroughs = self._calls(select="borough,count(*) as n", where=f"{ABOUT} and created_date>'{month}'", group="borough", order="n desc")
        near = self._calls(select="count(*) as n", where=f"{ABOUT} and created_date>'{month}' and community_board='{HERE}'")
        return dict(subway=out, have=dict(have), worst=[dict(address=street(w["incident_address"]), borough=street(w["borough"]), calls=int(w["n"])) for w in worst],
                    days=30, boroughs={street(b["borough"]): int(b["n"]) for b in boroughs if b.get("borough") and b["borough"] != "Unspecified"},
                    near=int(near[0]["n"]) if near else 0)


FEEDS = [Lifts()]
