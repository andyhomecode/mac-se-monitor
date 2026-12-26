"""What's going on around town: everything the city has given a permit for in the next two weeks, parades and street fairs to lawns being closed. Not the ball games, which are most of it."""
import datetime as dt
import urllib.parse

import net
from feeds import Feed
from places import ZONE, today, unix

URL = "https://data.cityofnewyork.us/resource/tvpp-9vvx.json?"
DAYS, MOST = 14, 500
FIELDS = "event_name,event_type,event_borough,event_location,street_closure_type"


def events(rows):
    """The same event on several days comes as one, with how many days."""
    out = []
    for r in rows:
        clean = lambda k: " ".join((r.get(k) or "").split())
        if clean("event_name") and r.get("a") and r.get("b"):
            out.append(dict(name=clean("event_name"), kind=clean("event_type"), borough=clean("event_borough"), place=clean("event_location"),
                            closes="" if clean("street_closure_type") in ("", "N/A") else clean("street_closure_type"), starts=unix(r["a"], ZONE), ends=unix(r["b"], ZONE), days=int(r["n"])))
    return sorted(out, key=lambda e: e["starts"])


class Events(Feed):
    name, title, source = "events", "Around town", "NYC Open Data"
    every, keep = 6 * 3600, 2 * 86400

    def fetch(self, store, when=None):
        first, last = today(), today() + dt.timedelta(DAYS)
        return dict(events=events(net.get_json(URL + urllib.parse.urlencode({
            "$select": f"{FIELDS},min(start_date_time) as a,max(end_date_time) as b,count(*) as n", "$group": FIELDS, "$order": "a", "$limit": MOST,
            "$where": f"start_date_time between '{first}T00:00:00' and '{last}T00:00:00' AND event_type not like 'Sport%' AND event_type not like 'Theater%'"}), 40)))

    def empty(self, data):
        return not data["events"]


FEEDS = [Events()]
