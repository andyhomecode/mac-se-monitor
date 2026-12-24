"""Weather a long way off, from Open-Meteo: the South Pole, and Kita City in Tokyo."""
import datetime as dt

import net
from feeds import Feed
from places import unix

URL = "https://api.open-meteo.com/v1/forecast?"
POLE = "latitude=-90&longitude=0&current=temperature_2m,apparent_temperature,wind_speed_10m&temperature_unit=fahrenheit&wind_speed_unit=mph"
TOKYO = ("latitude=35.7528&longitude=139.7336&current=temperature_2m,weather_code,is_day"
         "&daily=temperature_2m_max,temperature_2m_min,weather_code&timezone=Asia/Tokyo&forecast_days=3")
JST = dt.timezone(dt.timedelta(hours=9))
# The World Meteorological Organization's numbers
SKY = [(0, "Clear"), (2, "Partly cloudy"), (3, "Cloudy"), (48, "Fog"), (57, "Drizzle"), (67, "Rain"), (77, "Snow"),
       (82, "Showers"), (86, "Snow showers"), (99, "Thunderstorms")]


def sky(code):
    return next(words for most, words in SKY if code <= most)


class Pole(Feed):
    name, title, source = "south_pole", "Weather at the South Pole", "Open-Meteo"
    every, keep = 1800, 3 * 3600

    def fetch(self, store, when=None):
        now = net.get_json(URL + POLE)["current"]
        return dict(as_of=unix(now["time"]), temperature_f=round(now["temperature_2m"]), feels_like_f=round(now["apparent_temperature"]),
                    wind_mph=round(now["wind_speed_10m"]))


class Tokyo(Feed):
    name, title, source = "tokyo", "Weather in Tokyo", "Open-Meteo"
    every, keep = 1800, 3 * 3600

    def fetch(self, store, when=None):
        r = net.get_json(URL + TOKYO)
        now, day = r["current"], r["daily"]
        return dict(as_of=unix(now["time"], JST), temperature_c=round(now["temperature_2m"]), sky=sky(now["weather_code"]), day=bool(now["is_day"]),
                    days=[dict(date=d, high_c=round(a), low_c=round(b), sky=sky(c)) for d, a, b, c in
                          zip(day["time"], day["temperature_2m_max"], day["temperature_2m_min"], day["weather_code"])])


FEEDS = [Pole(), Tokyo()]
