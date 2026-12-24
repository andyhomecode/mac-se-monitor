"""Air quality and sunburn strength, now and for the rest of the day, from Open-Meteo."""
import net
from feeds import Feed
from places import HOME, ZONE, unix

URL = ("https://air-quality-api.open-meteo.com/v1/air-quality?latitude={}&longitude={}&current=us_aqi,uv_index"
       "&hourly=us_aqi,uv_index&forecast_days=1&timezone=America/New_York")


class Air(Feed):
    name, title, source = "air", "Air quality and UV", "Open-Meteo"
    every, keep = 1800, 3 * 3600

    def fetch(self, store, when=None):
        r = net.get_json(URL.format(*HOME))
        now, day = r["current"], r["hourly"]
        return dict(as_of=unix(now["time"], ZONE), aqi=round(now["us_aqi"]), uv=round(now["uv_index"] or 0, 1),
                    hours=[dict(time=unix(t, ZONE), aqi=a, uv=u) for t, a, u in zip(day["time"], day["us_aqi"], day["uv_index"])])


FEEDS = [Air()]
