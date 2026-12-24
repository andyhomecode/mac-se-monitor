"""Trouble at any American airport: the FAA's national airport status.

As in andysbullshitdisplay, src/feeds/airports.cpp: the first, most serious entry for each airport wins."""
import datetime as dt
import re
import xml.etree.ElementTree as ET

import net
from feeds import Feed

FAA = "https://nasstatus.faa.gov/api/airport-status-information"


def _minutes(words):
    """"1 hour and 19 minutes" -> 79, or None."""
    n = [int(k) * (60 if unit.lower() == "h" else 1) for k, unit in re.findall(r"(\d+)\s*([hm])", words or "", re.I)]
    return sum(n) if n else None


def _closed(notam, now):
    """Is it really shut, now? Many of these only shut it to private jets, or only at night."""
    m = re.search(r"AD AP CLSD\b(.*?)(?:(\d{10})-(\d{10}))?\s*$", notam or "")
    if not m or re.match(r"\s*(TO|EXC)\b", m[1]):
        return False
    if m[2] and not m[2] <= now.strftime("%y%m%d%H%M") <= m[3]:
        return False
    hours = re.search(r"\b(\d{4})-(\d{4})\b", m[1])
    if not hours:
        return True
    a, b, t = hours[1], hours[2], now.strftime("%H%M")
    return a <= t <= b if a <= b else t >= a or t <= b      # some run past midnight


def read(xml, now):
    """[dict(code, kind, reason, ...)], one for each airport with trouble. now is UTC.

    kind is ground_stop (maybe with until), ground_delay (average_min), closed, or late (direction, least_min, most_min)."""
    found = {}
    for group in ET.fromstring(xml).iter("Delay_type"):
        kind = group.findtext("Name") or ""
        for e in group.iter():
            code, why = e.findtext("ARPT"), e.findtext("Reason") or ""
            if not code or code in found:
                continue
            if "Ground Stop" in kind:
                facts = dict(kind="ground_stop", until=(e.findtext("End_Time") or "").strip() or None)
            elif "Ground Delay" in kind:
                facts = dict(kind="ground_delay", average_min=_minutes(e.findtext("Avg")))
            elif "Closure" in kind:
                if not _closed(why, now):
                    continue
                facts, why = dict(kind="closed"), ""        # the reason's in NOTAM code
            else:
                late = e.find("Arrival_Departure")
                if late is None:
                    continue
                facts = dict(kind="late", direction=late.get("Type", "").lower() or None,
                             least_min=_minutes(late.findtext("Min")), most_min=_minutes(late.findtext("Max")))
            why = why.split(":", 1)[-1].strip()             # "WX:Low Ceilings"
            found[code] = dict(code=code, reason=why[:1].upper() + why[1:].lower(), **facts)
    return list(found.values())


class Delays(Feed):
    name, title, source = "airport_delays", "Airport delays", "FAA"
    every, keep = 300, 900

    def fetch(self, store, when=None):
        return dict(airports=read(net.get(FAA, 10), dt.datetime.now(dt.timezone.utc)))

    def empty(self, data):
        return not data["airports"]


FEEDS = [Delays()]
