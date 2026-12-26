"""Air quality and sunburn strength, now and for the rest of the day, from Open-Meteo. And the last three months of the air in New York and New Paltz, with what's
usual at this time of year. These are worked out by a model of the whole atmosphere, Copernicus's, not read off a meter on the corner."""
import datetime as dt
import statistics

import net
from feeds import Feed
from places import HOME, ZONE, today, unix

URL = ("https://air-quality-api.open-meteo.com/v1/air-quality?latitude={}&longitude={}&current=us_aqi,uv_index"
       "&hourly=us_aqi,uv_index&forecast_days=1&timezone=America/New_York")

PLACES = [("New York", *HOME), ("New Paltz", 41.7476, -74.0868)]
QUALITY = ("https://air-quality-api.open-meteo.com/v1/air-quality?latitude={}&longitude={}&current=us_aqi,us_aqi_pm2_5,us_aqi_pm10,us_aqi_ozone,us_aqi_nitrogen_dioxide"
           "&hourly=us_aqi&past_days={}&forecast_days=4&timezone=America/New_York")
BEFORE = "https://air-quality-api.open-meteo.com/v1/air-quality?latitude={}&longitude={}&hourly=us_aqi&start_date={}&end_date={}&timezone=America/New_York"
DAYS = 90
YEARS, ROUND = 3, 15                                        # what's usual is what the last three years had, within 15 days of this date
MADE_OF = {"us_aqi_pm2_5": "smoke and soot", "us_aqi_pm10": "dust", "us_aqi_ozone": "ozone", "us_aqi_nitrogen_dioxide": "exhaust"}


def worst(hourly):
    """{date: the highest it was that day}"""
    out = {}
    for t, a in zip(hourly["time"], hourly["us_aqi"]):
        if a is not None:
            out[t[:10]] = max(out.get(t[:10], 0), round(a))
    return out


class Air(Feed):
    name, title, source = "air", "Air quality and UV", "Open-Meteo"
    every, keep = 1800, 3 * 3600

    def fetch(self, store, when=None):
        r = net.get_json(URL.format(*HOME))
        now, day = r["current"], r["hourly"]
        return dict(as_of=unix(now["time"], ZONE), aqi=round(now["us_aqi"]), uv=round(now["uv_index"] or 0, 1),
                    hours=[dict(time=unix(t, ZONE), aqi=a, uv=u) for t, a, u in zip(day["time"], day["us_aqi"], day["uv_index"])])


class Quality(Feed):
    name, title, source = "air_quality", "The air in New York and New Paltz", "Open-Meteo, Copernicus"
    every, keep = 1800, 4 * 3600

    @staticmethod
    def _usual(store, day):
        """What the worst of a day usually is at this time of year, for each place. Asked for once a day."""
        kept = store.cache("air_usual") or {}
        if kept.get("day") == str(day):
            return kept["usual"]
        found = [[] for _ in PLACES]
        for back in range(1, YEARS + 1):
            mid = day - dt.timedelta(round(365.25 * back))
            spans = net.get_json(BEFORE.format(*_both(), mid - dt.timedelta(ROUND), mid + dt.timedelta(ROUND)), 40)
            for k, r in enumerate(spans):
                found[k] += worst(r["hourly"]).values()
        usual = [dict(median=round(statistics.median(v)), worst=max(v)) if v else None for v in found]
        store.cache("air_usual", dict(day=str(day), usual=usual))
        return usual

    def fetch(self, store, when=None):
        day, out = today(when), []
        try:
            usual = self._usual(store, day)
        except (OSError, ValueError, KeyError) as e:        # nice to have
            print("air_quality: no idea what's usual,", net.clean(e), flush=True)
            usual = [None] * len(PLACES)
        for (name, lat, lon), r, u in zip(PLACES, net.get_json(QUALITY.format(*_both(), DAYS), 40), usual):
            now, days = r["current"], worst(r["hourly"])
            parts = {k: now[k] for k in MADE_OF if now.get(k) is not None}
            out.append(dict(name=name, lat=lat, lon=lon, time=unix(now["time"], ZONE), aqi=round(now["us_aqi"]), mostly=MADE_OF[max(parts, key=parts.get)] if parts else None, usual=u,
                            days=[[d, a] for d, a in sorted(days.items()) if d < str(day)], ahead=[[d, a] for d, a in sorted(days.items()) if d >= str(day)]))
        return dict(as_of=min(p["time"] for p in out), places=out)


def _both():
    return ",".join(str(p[1]) for p in PLACES), ",".join(str(p[2]) for p in PLACES)


FEEDS = [Air(), Quality()]
