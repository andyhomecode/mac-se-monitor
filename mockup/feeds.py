"""Where the data comes from. Plain data only; the scenes decide how it looks."""
import datetime as dt
import json
import math
import os
import time
import urllib.request

import numpy as np
from PIL import Image

from screen import CACHE, DATA


def get(url, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible)"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


# ---- moon: computed, no network ---------------------------------------------

MOON_NAMES = ["New Moon", "Waxing Crescent", "First Quarter", "Waxing Gibbous",
              "Full Moon", "Waning Gibbous", "Last Quarter", "Waning Crescent"]


def moon_elongation(t):
    """Degrees past new moon, 0..360 (180 = full). Meeus ch. 48, short form."""
    T = (t.timestamp() / 86400 + 2440587.5 - 2451545.0) / 36525
    r = math.radians
    D, M, Mp = (297.8502 + 445267.1115 * T, 357.5291 + 35999.0503 * T,
                134.9634 + 477198.8676 * T)
    return (D + 6.289 * math.sin(r(Mp)) - 2.100 * math.sin(r(M))
            + 1.274 * math.sin(r(2 * D - Mp)) + 0.658 * math.sin(r(2 * D))
            + 0.214 * math.sin(r(2 * Mp)) + 0.110 * math.sin(r(D))) % 360


def moon_name(e):
    """The four exact phases get their names for about a day; the rest is in between."""
    k = round(e / 90)
    if abs(e - k * 90) < 6.1:
        return MOON_NAMES[k % 4 * 2]
    return MOON_NAMES[int(e // 90) * 2 + 1]


def moon(now=None):
    now = now or dt.datetime.now().astimezone()
    e = moon_elongation(now)
    # next full moon: step to where it passes 180
    t, step = now, dt.timedelta(hours=1)
    while not (moon_elongation(t) < 180 <= moon_elongation(t + step)):
        t += step
    return dict(elongation=e, lit=(1 - math.cos(math.radians(e))) / 2,
                name=moon_name(e), next_full=t + step / 2)


# ---- radar: NEXRAD composite from the Iowa Environmental Mesonet ---------------

WMS = ("https://mesonet.agron.iastate.edu/cgi-bin/wms/nexrad/n0q-t.cgi?"
       "SERVICE=WMS&REQUEST=GetMap&VERSION=1.1.1&LAYERS=nexrad-n0q-wmst"
       "&SRS=EPSG:4326&FORMAT=image/png&TRANSPARENT=true"
       "&BBOX={bbox}&WIDTH={w}&HEIGHT={h}&TIME={t}")


def _dbz_table():
    pal = json.load(open(os.path.join(DATA, "n0q_palette.json")))
    table = {}
    for i in range(1, 256):
        table.setdefault(tuple(pal[i * 3:i * 3 + 3]), -32.5 + 0.5 * i)
    keys = np.array([r * 65536 + g * 256 + b for r, g, b in table])
    vals, order = np.array(list(table.values())), np.argsort(keys)
    return keys[order], vals[order]


def radar(bbox, size, end=None, hours=3, step=10):
    """[(UTC time, dBZ array)] oldest first. No echo is -99."""
    end = end or dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=10)
    end = end.replace(minute=end.minute // step * step, second=0, microsecond=0)
    keys, vals = _dbz_table()
    folder = os.path.join(CACHE, "radar_%s_%dx%d" % ("_".join(map(str, bbox)), *size))
    os.makedirs(folder, exist_ok=True)
    out = []
    for k in range(hours * 60 // step, -1, -1):
        t = end - dt.timedelta(minutes=k * step)
        path = os.path.join(folder, t.strftime("%Y%m%dT%H%M") + ".png")
        try:
            if not os.path.exists(path):
                png = get(WMS.format(bbox=",".join(map(str, bbox)), w=size[0], h=size[1],
                                     t=t.strftime("%Y-%m-%dT%H:%M:00Z")))
                if not png.startswith(b"\x89PNG"):
                    raise ValueError("not a PNG")
                with open(path, "wb") as f:
                    f.write(png)
                time.sleep(0.2)
            im = np.asarray(Image.open(path).convert("RGBA")).astype(int)
        except (OSError, ValueError) as e:
            print(f"radar {t:%H:%M}: {e}")
            continue
        code = im[..., 0] * 65536 + im[..., 1] * 256 + im[..., 2]
        i = np.clip(np.searchsorted(keys, code), 0, len(keys) - 1)
        out.append((t, np.where((keys[i] == code) & (im[..., 3] > 0), vals[i], -99.0)))
    return out


def state_rings():
    """Rings of (lon, lat) outlining each state."""
    for f in json.load(open(os.path.join(DATA, "states.json")))["features"]:
        g = f["geometry"]
        for poly in g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]:
            yield from poly


# ---- plane: whoever is on approach to LGA over Brooklyn --------------------------
# Same rules as andysbullshitdisplay, src/feeds/plane.cpp.

ADSB = "https://opendata.adsb.fi/api/v3/lat/40.6875/lon/-73.9845/dist/6"
ROUTES = "https://vrs-standing-data.adsb.lol/routes/"
NAMES = json.load(open(os.path.join(DATA, "aircraft_names.json")))
SAMPLE_PLANE = dict(flight="AAL1389", airline="American", type="Airbus A321", alt=2400,
                    origin="MIA", city="Miami", live=False)


def plane():
    """The northern-most airliner on approach, or None."""
    best = None
    for a in json.loads(get(ADSB, 8)).get("ac") or []:
        alt = a.get("alt_baro")
        if not isinstance(alt, (int, float)) or alt <= 0:
            alt = a.get("alt_geom") or 0
        lat, lon = a.get("lat", 0), a.get("lon", 0)
        if (a.get("category") == "A3" and 800 <= alt <= 5000 and (a.get("flight") or "").strip()
                and 40.61 <= lat <= 40.74 and -73.99 <= lon <= -73.85
                and (best is None or lat > best["lat"])):
            best = dict(a, alt=alt)
    if not best:
        return None
    cs = best["flight"].strip().lstrip(".")
    p = dict(flight=cs, airline=NAMES["airlines"].get(cs[:3], ""), alt=int(best["alt"]),
             type=NAMES["aircraft"].get(best.get("t", ""), best.get("t", "")),
             origin="", city="", live=True)
    try:
        stops = json.loads(get(f"{ROUTES}{cs[:2]}/{cs}.json", 8)).get("_airports") or []
    except (OSError, ValueError):
        return p  # no route on file: still a plane
    codes = [s.get("iata") for s in stops]
    if "LGA" not in codes:
        return None if {"JFK", "EWR"} & set(codes) else p
    i = len(codes) - 1 - codes[::-1].index("LGA")
    if i > 0:
        p.update(origin=codes[i - 1] or "", city=stops[i - 1].get("location") or "")
    return p
