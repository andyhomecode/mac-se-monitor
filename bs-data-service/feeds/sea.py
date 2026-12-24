"""How the sea is, from NOAA's buoys: how high the waves are, how far apart in time, and where they come from."""
import datetime as dt
from concurrent.futures import ThreadPoolExecutor

import net
from feeds import Feed

URL = "https://www.ndbc.noaa.gov/data/realtime2/{}.txt"
BUOYS = [("44025", "Long Island", "33 miles south of Islip"), ("44065", "New York Harbor", "Off the entrance"), ("41025", "Cape Hatteras", "Diamond Shoals"),
         ("44013", "Boston", "16 miles east"), ("51201", "Waimea Bay", "Oahu, Hawaii"), ("46026", "San Francisco", "18 miles west"),
         ("46089", "Tillamook", "Off Oregon"), ("46035", "Bering Sea", "Halfway to Russia")]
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


class Sea(Feed):
    name, title, source = "sea", "The waves at a few buoys", "NOAA's National Data Buoy Center"
    every, keep = 900, 3 * 3600

    @staticmethod
    def _buoy(number, name, where):
        try:
            found = readings(net.get(URL.format(number), headers={"Range": "bytes=0-6000"}).decode("latin-1"))
        except (OSError, ValueError, IndexError) as e:
            print(f"sea: nothing from {name}:", net.clean(e), flush=True)
            return None
        return dict(number=number, name=name, where=where, **found) if {"wave_m", "period_s"} <= found.keys() else None

    def fetch(self, store, when=None):
        with ThreadPoolExecutor(3) as pool:
            found = [b for b in pool.map(lambda b: self._buoy(*b), BUOYS) if b]
        if not found:
            raise ValueError("no buoys answered")
        return dict(buoys=found, as_of=max(b["time"] for b in found))


FEEDS = [Sea()]
