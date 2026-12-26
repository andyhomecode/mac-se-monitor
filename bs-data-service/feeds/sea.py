"""How the sea is, from NOAA's buoys: how high the waves are, how far apart in time, and where they come from."""
import datetime as dt
from concurrent.futures import ThreadPoolExecutor

import net
from feeds import Feed

URL = "https://www.ndbc.noaa.gov/data/5day2/{}_5day.txt"
# Number, name, where, latitude, longitude, and how many degrees north to south make a good map of it
BUOYS = [("44025", "Long Island", "33 miles south of Islip", 40.258, -73.175, 3),
         ("44065", "New York Harbor", "Off the entrance", 40.368, -73.701, 2),
         ("41025", "Cape Hatteras", "Diamond Shoals", 35.026, -75.38, 7),
         ("44013", "Boston", "16 miles east", 42.346, -70.651, 4),
         ("51201", "Waimea Bay", "Oahu, Hawaii", 21.671, -158.118, 4),
         ("46026", "San Francisco", "18 miles west", 37.75, -122.838, 5),
         ("46089", "Tillamook", "Off Oregon", 45.928, -125.815, 9),
         ("46035", "Bering Sea", "Halfway to Russia", 57.034, -177.468, 28)]
OLD = 4 * 3600
WANTED = {"WVHT": "wave_m", "DPD": "period_s", "APD": "average_period_s", "MWD": "from_deg", "WTMP": "water_c", "WSPD": "wind_mps", "WDIR": "wind_from_deg"}


def readings(text):
    """The latest of each, since a buoy measures waves less often than wind. Newest first, and MM is missing."""
    rows = [r.split() for r in text.splitlines()]
    heads, out = [h.lstrip("#") for h in rows[0]], {}
    first = None
    for r in rows[2:]:
        if len(r) != len(heads):                            # the last one, cut short
            continue
        t = dt.datetime(*map(int, r[:5]), tzinfo=dt.timezone.utc).timestamp()
        first = first or t
        if first - t > OLD:
            break
        row = dict(zip(heads, r))
        for theirs, ours in WANTED.items():
            if ours not in out and row.get(theirs, "MM") != "MM":
                out[ours] = float(row[theirs])
                if ours == "wave_m":
                    out["time"] = int(t)
    return out


def past(text):
    """[[time, wave_m]], oldest first, for the five days the buoy's file has. An hour apart, at least."""
    rows = [r.split() for r in text.splitlines()]
    heads, out = [h.lstrip("#") for h in rows[0]], []
    for r in reversed(rows[2:]):
        row = dict(zip(heads, r))
        if len(r) != len(heads) or row["WVHT"] == "MM":
            continue
        t = int(dt.datetime(*map(int, r[:5]), tzinfo=dt.timezone.utc).timestamp())
        if not out or t - out[-1][0] >= 3000:
            out.append([t, float(row["WVHT"])])
    return out


class Sea(Feed):
    name, title, source = "sea", "The waves at a few buoys", "NOAA's National Data Buoy Center"
    every, keep = 900, 3 * 3600

    @staticmethod
    def _buoy(number, name, where, lat, lon, across):
        try:
            text = net.get(URL.format(number)).decode("latin-1")
            found = dict(readings(text), past=past(text))
        except (OSError, ValueError, IndexError) as e:
            print(f"sea: nothing from {name}:", net.clean(e), flush=True)
            return None
        return dict(number=number, name=name, where=where, lat=lat, lon=lon, across=across, **found) if {"wave_m", "period_s"} <= found.keys() else None

    def fetch(self, store, when=None):
        with ThreadPoolExecutor(3) as pool:
            found = [b for b in pool.map(lambda b: self._buoy(*b), BUOYS) if b]
        if not found:
            raise ValueError("no buoys answered")
        return dict(buoys=found, as_of=max(b["time"] for b in found))


FEEDS = [Sea()]
