"""What kind of day it is in New York: whether to move the car, whether the trash goes out, and whether there's school. From 311's own calendar, the one on its front page."""
import datetime as dt
import json
import time

import net
from feeds import Feed
from places import today

PAGE = "https://portal.311.nyc.gov/home-cal/?today={0.month}/{0.day}/{0.year}"
KINDS = {"Alternate Side Parking": "parking", "Collections": "trash", "Schools": "schools"}
DAYS = 7


def read(page, day):
    """One day: for each kind, its status in the city's words, a sentence, and which holiday it is, if one changes it."""
    out = dict(date=str(day))
    for r in json.loads(page)["results"]:
        kind = KINDS.get(r.get("CalendarName"))
        if not kind:
            continue
        usual = "Saturday" if day.weekday() == 5 else "Sunday" if day.weekday() == 6 else "WeekDay"
        special = (r.get("CalendarDetailStatus") or "").strip()
        out[kind] = dict(status=special or r[f"{usual}RecordName"], words=" ".join((r.get("CalendarDetailMessage") if special else r[f"{usual}ContentFormat"] or "").split()),
                         why=" ".join((r.get("CalendarDetailName") or "").split()) if special else "")
    if len(out) != 1 + len(KINDS):
        raise ValueError("the calendar has changed")
    return out


class CityDay(Feed):
    name, title, source = "city_day", "Parking, trash and schools", "NYC 311"
    every, keep = 3 * 3600, 36 * 3600

    def fetch(self, store, when=None):
        out = []
        for n in range(DAYS):
            day = today() + dt.timedelta(n)
            out.append(read(net.get(PAGE.format(day)), day))
            time.sleep(.3)
        return dict(days=out)


FEEDS = [CityDay()]
