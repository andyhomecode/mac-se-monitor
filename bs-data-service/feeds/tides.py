"""High and low water at the Battery, and how cold it is, from NOAA."""
import datetime as dt

import net
from feeds import Feed
from places import ZONE, today, unix

URL = "https://api.tidesandcurrents.noaa.gov/api/prod/datagetter?station=8518750&time_zone=lst_ldt&units=english&format=json&"


class Tides(Feed):
    name, title, source = "tides", "Tides at the Battery", "NOAA"
    every, keep = 3600, 12 * 3600

    def fetch(self, store, when=None):
        start = today() - dt.timedelta(days=1)              # yesterday's, to know what came before the next one
        tide = net.get_json(f"{URL}range=96&product=predictions&datum=MLLW&interval=hilo&begin_date={start:%Y%m%d}")
        try:
            water = float(net.get_json(URL + "product=water_temperature&date=latest")["data"][0]["v"])
        except (OSError, ValueError, KeyError, IndexError):  # the thermometer is often broken
            water = None
        return dict(tides=[dict(time=unix(p["t"], ZONE), feet=float(p["v"]), kind="high" if p["type"][0] == "H" else "low")
                           for p in tide["predictions"]], water_f=water)


FEEDS = [Tides()]
