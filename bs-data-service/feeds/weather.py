"""The weather in Central Park and the week ahead, from the National Weather Service. Also its warnings for home."""
import re

import net
from feeds import Feed
from places import HOME, unix

NOW = "https://api.weather.gov/stations/KNYC/observations?limit=30"
AHEAD = "https://api.weather.gov/gridpoints/OKX/34,42/forecast"
ALERTS = "https://api.weather.gov/alerts/active?point={},{}"
OLDEST = 3 * 3600                                           # seconds; how far back to look for something the last report left out


def now(reply):
    """The latest report. The station often leaves things out, so those come from the one before."""
    reports = [f["properties"] for f in reply["features"]]
    first = unix(reports[0]["timestamp"])

    def get(*names, times=1, plus=0, digits=0):
        for r in reports:
            for n in names:
                v = (r.get(n) or {}).get("value")
                if v is not None and first - unix(r["timestamp"]) < OLDEST:
                    v = round(v * times + plus, digits)
                    return v if digits else int(v)
    f = dict(times=1.8, plus=32)
    temp = get("temperature", **f)
    if temp is None:
        raise ValueError("no temperature")
    latest = {n: (reports[0].get(n) or {}).get("value") for n in ("heatIndex", "windChill")}
    feels = latest["heatIndex"] if latest["heatIndex"] is not None else latest["windChill"]
    words = next((r["textDescription"] for r in reports if r.get("textDescription")), "")
    return dict(as_of=first, sky=words, temperature_f=temp, feels_like_f=temp if feels is None else round(feels * 1.8 + 32),
                dew_point_f=get("dewpoint", **f), humidity_pct=get("relativeHumidity"), wind_mph=get("windSpeed", times=.621371) or 0,
                gust_mph=get("windGust", times=.621371), wind_from_deg=get("windDirection"),
                pressure_in=get("barometricPressure", "seaLevelPressure", times=1 / 3386.39, digits=2),
                visibility_mi=get("visibility", times=1 / 1609.34, digits=1))


def recent(reply):
    """[dict(time, temperature_f, dew_point_f)] for about the last day, oldest first, an hour or so apart."""
    out = []
    for r in (f["properties"] for f in reply["features"]):
        t, dew = ((r.get(n) or {}).get("value") for n in ("temperature", "dewpoint"))
        at = unix(r["timestamp"])
        if t is not None and dew is not None and (not out or out[-1]["time"] - at >= 3000):
            out.append(dict(time=at, temperature_f=round(t * 1.8 + 32), dew_point_f=round(dew * 1.8 + 32)))
    return [r for r in out[::-1] if out[0]["time"] - r["time"] <= 86400]


def ahead(reply):
    return [dict(name=p["name"], day=p["isDaytime"], starts=unix(p["startTime"]), temperature_f=p["temperature"], sky=p["shortForecast"],
                 words=p["detailedForecast"], rain_pct=(p.get("probabilityOfPrecipitation") or {}).get("value") or 0,
                 wind=p["windSpeed"], wind_from=p["windDirection"]) for p in reply["properties"]["periods"]]


class Weather(Feed):
    name, title, source = "weather", "Weather in New York", "National Weather Service"
    every, keep = 600, 3 * 3600

    def fetch(self, store, when=None):
        reports = net.get_json(NOW)
        found = now(reports)
        return dict(as_of=found.pop("as_of"), place="Central Park", now=found, forecast=ahead(net.get_json(AHEAD)), recent=recent(reports))


def serious(severity, urgency):
    """Leaves out only what's known to be minor, so one with a blank still gets through."""
    low = severity == "Minor" or (severity == "Moderate" and urgency != "Immediate")
    return not low and urgency not in ("Future", "Past")


def alerts(reply):
    out = []
    for f in reply["features"]:
        p = f["properties"]
        if p.get("status", "Actual") != "Actual":
            continue
        out.append(dict(event=p["event"], severity=p["severity"], urgency=p["urgency"], serious=serious(p["severity"], p["urgency"]),
                        headline=p.get("headline") or p["event"], words=re.sub(r"\s+", " ", p.get("description") or "").strip(),
                        sent=unix(p["sent"]), until=unix(p.get("ends") or p["expires"])))
    return sorted(out, key=lambda a: not a["serious"])


class Alerts(Feed):
    name, title, source = "weather_alerts", "Weather warnings", "National Weather Service"
    every, keep = 120, 900

    def fetch(self, store, when=None):
        return dict(alerts=alerts(net.get_json(ALERTS.format(*HOME))))

    def empty(self, data):
        return not data["alerts"]


FEEDS = [Weather(), Alerts()]
