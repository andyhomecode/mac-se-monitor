"""Where the data comes from. Plain data only; the scenes decide how it looks."""
import datetime as dt
import http.client
import json
import math
import os
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from zoneinfo import ZoneInfo

import numpy as np
from PIL import Image

from screen import CACHE, DATA


def get(url, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible)"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


_open = threading.local()


def get_many(url, timeout=8):
    """get(), for a run of pictures from one place. Keeps the connection open, because opening one can take seconds."""
    at = urllib.parse.urlsplit(url)
    lines = _open.__dict__.setdefault("lines", {})
    for last in (False, True):                              # the other end may have hung up since last time
        try:
            if at.netloc not in lines:
                lines[at.netloc] = http.client.HTTPSConnection(at.netloc, timeout=timeout)
            line = lines[at.netloc]
            line.request("GET", at.path + ("?" + at.query if at.query else ""), headers={"User-Agent": "Mozilla/5.0 (compatible)"})
            r = line.getresponse()
            body = r.read()
            if r.status != 200:
                raise ValueError(f"HTTP {r.status}")
            return body
        except (OSError, http.client.HTTPException) as e:
            lines.pop(at.netloc).close()
            if last:
                raise OSError(str(e) or type(e).__name__) from e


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
                png = get_many(WMS.format(bbox=",".join(map(str, bbox)), w=size[0], h=size[1],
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


# ---- Japan's radar, from the Japan Meteorological Agency ----------------------------
# Web map tiles. At zoom 4 a pixel is about 8 km and four tiles cover the country. Its colors are steps of rain,
# in mm an hour; here each is turned into the dBZ of a typical rain that heavy, to match the American pictures.

JMA = "https://www.jma.go.jp/bosai/jmatile/data/nowc/"
JMA_ZOOM, JMA_X, JMA_Y = 4, (13, 14), (5, 6)
JMA_RAIN = {(242, 242, 255): 18, (160, 210, 255): 29, (33, 140, 255): 36, (0, 65, 255): 42,
            (250, 245, 0): 45, (255, 153, 0): 49, (255, 40, 0): 52, (180, 0, 104): 55}


def japan_radar(bbox, size, step=10):
    """The last three hours, in the same form as radar()."""
    folder = os.path.join(CACHE, "jma")
    os.makedirs(folder, exist_ok=True)
    for name in os.listdir(folder):                         # it's only ever asked for the latest
        if time.time() - os.path.getmtime(os.path.join(folder, name)) > 86400:
            os.remove(os.path.join(folder, name))
    try:
        times = sorted(t["validtime"] for t in json.loads(get(JMA + "targetTimes_N1.json")) if t["basetime"] == t["validtime"])
    except (OSError, ValueError, KeyError) as e:
        print("Japan radar:", e)
        return []

    def tile(t, x, y):
        path = os.path.join(folder, f"{t}_{x}_{y}.png")
        if not os.path.exists(path):
            png = get_many(f"{JMA}{t}/none/{t}/surf/hrpns/{JMA_ZOOM}/{x}/{y}.png")
            if not png.startswith(b"\x89PNG"):
                raise ValueError("not a PNG")
            with open(path, "wb") as f:
                f.write(png)
        return np.asarray(Image.open(path).convert("RGBA"))

    # which pixel of the joined tiles is under each pixel of the screen
    west, south, east, north = bbox
    w, h = size
    world = 256 * 2 ** JMA_ZOOM
    lon = west + (np.arange(w) + .5) / w * (east - west)
    lat = np.radians(north - (np.arange(h) + .5) / h * (north - south))
    cols = ((lon + 180) / 360 * world).astype(int) - JMA_X[0] * 256
    rows = ((1 - np.arcsinh(np.tan(lat)) / np.pi) / 2 * world).astype(int) - JMA_Y[0] * 256
    out = []
    with ThreadPoolExecutor(4) as pool:
        for t in (t for t in times if int(t[10:12]) % step == 0):
            try:
                tiles = [list(pool.map(lambda x: tile(t, x, y), JMA_X)) for y in JMA_Y]
            except (OSError, ValueError) as e:
                print(f"Japan radar {t[8:12]}: {e}")
                continue
            im = np.vstack([np.hstack(row) for row in tiles])
            im = im[np.ix_(rows, cols)]
            dbz = np.full((h, w), -99.0)
            for color, level in JMA_RAIN.items():
                dbz[(im[..., :3] == color).all(-1) & (im[..., 3] > 0)] = level
            out.append((dt.datetime.strptime(t, "%Y%m%d%H%M%S").replace(tzinfo=dt.timezone.utc), dbz))
    return out


def japan_rings():
    """Coastlines and borders around Japan, as lines of (lon, lat)."""
    with open(os.path.join(DATA, "japan.json")) as f:
        return json.load(f)["lines"]


# ---- plane: whoever is on approach to LGA over Brooklyn --------------------------
# Same rules as andysbullshitdisplay, src/feeds/plane.cpp.

ADSB = "https://opendata.adsb.fi/api/v3/lat/40.6875/lon/-73.9845/dist/6"
ROUTES = "https://vrs-standing-data.adsb.lol/routes/"
NAMES = json.load(open(os.path.join(DATA, "aircraft_names.json")))
SAMPLE_PLANE = dict(flight="AAL1389", airline="American", type="Airbus A321", alt=2400,
                    origin="MIA", city="Miami", live=False)


ROUTES_KEEP = 7 * 86400                                     # seconds; airlines rarely move a flight number


def routes(callsigns):
    """{callsign: [(airport code, city), ...]} in flying order. Empty if there's no route on file or no answer."""
    path = os.path.join(CACHE, "routes.json")
    known = {}
    if os.path.exists(path):
        with open(path) as f:
            known = json.load(f)
    now, down = time.time(), 0
    for cs in callsigns:
        if (cs in known and now - known[cs][0] < ROUTES_KEEP) or down >= 2:     # two failures: stop asking
            continue
        try:
            stops = json.loads(get(f"{ROUTES}{cs[:2]}/{cs}.json", 5)).get("_airports") or []
        except urllib.error.HTTPError as e:
            if e.code != 404:
                down += 1
                continue
            stops = []
        except (OSError, ValueError):
            down += 1
            continue
        known[cs] = [now, [(s.get("iata") or "", s.get("location") or "") for s in stops]]
    os.makedirs(CACHE, exist_ok=True)
    with open(path, "w") as f:
        json.dump(known, f)
    return {cs: known[cs][1] if cs in known else [] for cs in callsigns}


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
    stops = routes([cs])[cs]
    if not stops:
        return p  # no route on file: still a plane
    codes = [code for code, _ in stops]
    if "LGA" not in codes:
        return None if {"JFK", "EWR"} & set(codes) else p
    i = len(codes) - 1 - codes[::-1].index("LGA")
    if i > 0:
        p.update(origin=codes[i - 1], city=stops[i - 1][1])
    return p


# ---- message: the latest one sent to our ntfy.sh topic ------------------------------
# The same topic and rules as andysbullshitdisplay, src/feeds/ntfy.cpp, so one message shows on both.
# Anyone who knows the topic can post to it, so never print it, save it, or put it in this repo.

NTFY = "https://ntfy.sh/{}/json?poll=1&since=12h"
NTFY_SECRETS = os.path.expanduser("~/code/andysbullshitdisplay/include/secrets.h")
NTFY_SHOW, NTFY_URGENT_SHOW = 12 * 3600, 3600               # seconds a message stays up
NTFY_URGENT = 5                                             # ntfy's top priority
NTFY_LONGEST = 160
SAMPLE_MESSAGE = dict(title="", text="Dinner\u2019s ready", urgent=False)


def _ntfy_topic():
    """$NTFY_TOPIC, or else the one in the other display's secrets.h. None if there isn't one."""
    topic = os.environ.get("NTFY_TOPIC", "")
    if not topic and os.path.exists(NTFY_SECRETS):
        with open(NTFY_SECRETS) as f:
            found = re.search(r'^#define\s+NTFY_TOPIC\s+"(.*)"', f.read(), re.M)
        topic = found[1] if found else ""
    return topic if re.fullmatch(r"[A-Za-z0-9_-]+", topic) and topic != "your-topic-name" else None


def pick_message(reply, now):
    """The message to show, from ntfy's reply: a line of JSON per event, oldest first. None if there isn't one.

    An urgent one wins for an hour. Otherwise it's the very latest, or nothing if that's been deleted."""
    events, last = [json.loads(line) for line in reply.splitlines() if line.strip()], {}
    for e in events:
        if e.get("event") in ("message", "message_delete"):
            last[e.get("sequence_id") or e.get("id")] = e   # a deletion has its message's, and takes its place in line
    newest = list(last.values())[::-1]
    urgent = [e for e in newest if e["event"] == "message" and e.get("priority", 3) >= NTFY_URGENT]
    for e, keep in [(e, NTFY_URGENT_SHOW) for e in urgent[:1]] + \
                   [(e, NTFY_SHOW) for e in newest[:1] if e["event"] == "message" and e not in urgent]:
        title, text = (" ".join((e.get(k) or "").split()) for k in ("title", "message"))
        if text and now - e.get("time", 0) <= keep:
            if len(text) > NTFY_LONGEST:
                text = text[:NTFY_LONGEST - 1] + "\u2026"
            return dict(title=title, text=text, urgent=keep == NTFY_URGENT_SHOW, sent=e["time"])
    return None


def message(sample=False):
    """dict(title, text, urgent, sent) or None. title may be empty; sent is a Unix time, missing from the sample."""
    if sample:
        return SAMPLE_MESSAGE
    topic = _ntfy_topic()
    if not topic:
        return None
    try:
        return pick_message(get(NTFY.format(topic), 5).decode(), time.time())
    except (OSError, ValueError) as e:
        print("message:", type(e).__name__)                 # not the details, which could name the topic
        return None


# ---- today in history: Wikipedia's hand-picked list ------------------------------

HISTORY = "https://api.wikimedia.org/feed/v1/wikipedia/en/onthisday/selected/%m/%d"
SAMPLE_HISTORY = [dict(year=1984, title="Macintosh", picture=None,
                       text="Apple introduced the Macintosh, a small beige computer with a mouse, on January 24.")]


def on_this_day(day):
    """[dict(year, title, text, picture)], the one Wikipedia illustrates first. picture: a file, or None."""
    folder = os.path.join(CACHE, "history")
    os.makedirs(folder, exist_ok=True)
    base = os.path.join(folder, day.strftime("%m%d"))
    if not os.path.exists(base + ".json"):
        found = get(day.strftime(HISTORY))
        json.loads(found)["selected"]                       # don't keep a bad answer
        with open(base + ".json", "wb") as f:
            f.write(found)
    out = []
    for e in json.load(open(base + ".json"))["selected"]:
        shown = re.search(r" \([^()]*\b(pictured|shown|depicted)\)", e["text"])
        pages = [p for p in e["pages"] if p.get("thumbnail")]
        first = (pages or e["pages"] or [{}])[0]
        out.append(dict(year=e["year"], text=e["text"].replace(shown[0], "") if shown else e["text"],
                        title=first.get("titles", {}).get("normalized", ""), shown=bool(shown),
                        picture=first.get("thumbnail", {}).get("source")))
    out.sort(key=lambda e: (not e["shown"], not e["picture"]))      # stable: newest first after that
    if out and out[0]["picture"]:
        try:
            if not os.path.exists(base + ".img"):
                data = get(out[0]["picture"])
                with open(base + ".img", "wb") as f:
                    f.write(data)
            out[0]["picture"] = base + ".img"
        except OSError as e:
            print("picture:", e)
            out[0]["picture"] = None
    return out


# ---- traffic: everything in the air nearby, from the OpenSky Network ---------------
# Without an account: 400 looks a day, 10 seconds apart at best. One look costs one credit
# for any box under 25 square degrees. With an account, get a token (OAuth2 client
# credentials) and send it as "Authorization: Bearer ..." from here.

OPENSKY = "https://opensky-network.org/api/states/all?lamin={}&lomin={}&lamax={}&lomax={}"
OPENSKY_WAIT = 30                                           # seconds before asking again
_SKY = ("DAL2140 -73.936 40.706 1225 205 32 -960|SWA2570 -73.977 40.887 9975 265 262 2945|UAL1673 -74.183 40.64 1650 185 206 1800|"
        "EDV5044 -73.884 40.560 1650 207 5 0|JBU1044 -74.164 40.938 2600 237 120 0|THY6013 -73.705 40.479 1625 210 267 0|"
        "N5382F -73.605 40.693 5650 133 220 0|RPA4565 -73.776 40.762 3775 253 20 2560|FDX3622 -74.497 40.505 5625 254 314 0|"
        "N207MH -74.018 40.719 900 90 10 0")


def _sample_traffic():
    out = []
    for row in _SKY.split("|"):
        name, *n = row.split()
        lon, lat, alt, knots, track, climb = map(float, n)
        out.append(dict(name=name, lon=lon, lat=lat, alt=alt, knots=knots, track=track, climb=climb,
                        squawk="1200" if name[1].isdigit() else "", age=0))
    return dict(time=dt.datetime.now(dt.timezone.utc), planes=out, live=False)


def traffic(box, sample=False):
    """dict(time, planes, live). box: (south, west, north, east). Feet, knots, feet a minute, degrees true.

    age is how many seconds before `time` the plane was where it says."""
    if sample:
        return _sample_traffic()
    path = os.path.join(CACHE, "opensky_%s.json" % "_".join(map(str, box)))
    try:
        if not os.path.exists(path) or time.time() - os.path.getmtime(path) > OPENSKY_WAIT:
            found = get(OPENSKY.format(*box))
            json.loads(found)["states"]                     # don't keep a bad answer
            os.makedirs(CACHE, exist_ok=True)
            with open(path, "wb") as f:
                f.write(found)
    except (OSError, ValueError, KeyError) as e:            # 429 here means today's credits are gone
        print("traffic:", e, "- using the last picture" if os.path.exists(path) else "- using made-up planes")
        if not os.path.exists(path):
            return _sample_traffic()
    with open(path) as f:
        d = json.load(f)
    out = []
    for s in d["states"] or []:
        _, name, _, seen, _, lon, lat, alt, ground, speed, track, climb, _, high, squawk = s[:15]
        if ground or None in (seen, lon, lat, speed, track) or speed < 15 or d["time"] - seen > 60:
            continue
        alt = alt if alt is not None else high or 0
        out.append(dict(name=(name or "").strip(), lon=lon, lat=lat, alt=max(alt, 0) * 3.28084, knots=speed * 1.94384,
                        track=track, climb=(climb or 0) * 196.85, squawk=squawk or "", age=d["time"] - seen))
    return dict(time=dt.datetime.fromtimestamp(d["time"], dt.timezone.utc), planes=out, live=True)


# ---- airport delays: the FAA's national airport status -------------------------------
# As in andysbullshitdisplay, src/feeds/airports.cpp: the first, most serious entry for each airport wins.

FAA = "https://nasstatus.faa.gov/api/airport-status-information"
FAA_WAIT = 300
SAMPLE_DELAYS = [dict(code="LGA", what="Ground stop until 5:15 pm", why="Thunderstorms"),
                 dict(code="EWR", what="Departures 16 to 30 min late", why="Low ceilings")]


def _minutes(words):
    """"1 hour and 19 minutes" -> 79, or None."""
    n = [int(k) * (60 if unit == "h" else 1) for k, unit in re.findall(r"(\d+)\s*([hm])", words or "", re.I)]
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


def read_delays(xml, codes, now):
    """[dict(code, what, why)] for the airports in codes that have trouble, in that order. now is UTC."""
    found = {}
    for group in ET.fromstring(xml).iter("Delay_type"):
        kind = group.findtext("Name") or ""
        for e in group.iter():
            code, why = e.findtext("ARPT"), e.findtext("Reason") or ""
            if code not in codes or code in found:
                continue
            if "Ground Stop" in kind:
                end = e.findtext("End_Time")
                what = "Ground stop" + (f" until {re.sub(r' E[SD]?T$', '', end.strip())}" if end else "")
            elif "Ground Delay" in kind:
                n = _minutes(e.findtext("Avg"))
                what = "Delays" + (f" average {n // 60} h {n % 60:02d} min" if n and n >= 60 else f" average {n} min" if n else "")
            elif "Closure" in kind:
                if not _closed(why, now):
                    continue
                what, why = "Closed", ""                    # the reason's in NOTAM code
            else:
                late = e.find("Arrival_Departure")
                if late is None:
                    continue
                a, b = _minutes(late.findtext("Min")), _minutes(late.findtext("Max"))
                what = f"{late.get('Type', 'Flight')}s " + (f"{a} to {b} min late" if a and b else "late")
            why = why.split(":", 1)[-1].strip()             # "WX:Low Ceilings"
            found[code] = dict(code=code, what=what, why=why[:1].upper() + why[1:].lower())
    return [found[c] for c in codes if c in found]


def airport_delays(codes, sample=False):
    if sample:
        return SAMPLE_DELAYS
    path = os.path.join(CACHE, "faa.xml")
    try:
        if not os.path.exists(path) or time.time() - os.path.getmtime(path) > FAA_WAIT:
            found = get(FAA, 10)
            ET.fromstring(found)                            # don't keep a bad answer
            os.makedirs(CACHE, exist_ok=True)
            with open(path, "wb") as f:
                f.write(found)
        with open(path, "rb") as f:
            return read_delays(f.read(), codes, dt.datetime.now(dt.timezone.utc))
    except (OSError, ValueError, ET.ParseError) as e:       # better to say nothing than something stale
        print("airport delays:", e)
        return []


# ---- stocks: the S&P 500, from the endpoint behind Yahoo Finance's own site ----------
# Free and keyless but undocumented, so it may break. Same source and rules as
# andysbullshitdisplay, src/feeds/quotes.cpp: the change is worked out from the previous close.

QUOTES = "https://query1.finance.yahoo.com/v8/finance/chart/%5EGSPC?range={}&interval={}"
QUOTES_WAIT = 300


def _sample_stocks():
    rng = np.random.default_rng(500)
    now = dt.datetime.now().astimezone().replace(hour=9, minute=30, second=0, microsecond=0)
    walk = lambda n, size, end: (lambda w: end + w - w[-1])(np.cumsum(rng.normal(.04, 1, n)) * size)
    year = [(now - dt.timedelta(days=364 - k), *[float(v)] * 3) for k, v in enumerate(walk(365, 45, 5000))]
    day = [(now + dt.timedelta(minutes=5 * k), *[float(v)] * 3) for k, v in enumerate(walk(60, 5, 5000))]
    return dict(price=5000., before=4980., time=day[-1][0], opens=now, closes=now + dt.timedelta(hours=6.5),
                day=day, year=year, live=False)


def stocks(sample=False):
    """dict(price, before, time, opens, closes, day, year, live). day and year are [(time, price, low, high)].

    before is the previous day's close. opens and closes are that trading day's hours."""
    if sample:
        return _sample_stocks()
    got = []
    for span, step in (("1d", "5m"), ("1y", "1d")):
        path = os.path.join(CACHE, f"sp500_{span}.json")
        try:
            if not os.path.exists(path) or time.time() - os.path.getmtime(path) > QUOTES_WAIT:
                found = get(QUOTES.format(span, step))
                json.loads(found)["chart"]["result"][0]["timestamp"]        # don't keep a bad answer
                os.makedirs(CACHE, exist_ok=True)
                with open(path, "wb") as f:
                    f.write(found)
        except (OSError, ValueError, KeyError, TypeError, IndexError) as e:
            print("stocks:", e, "- using the last ones" if os.path.exists(path) else "- using made-up ones")
            if not os.path.exists(path):
                return _sample_stocks()
        with open(path) as f:
            r = json.load(f)["chart"]["result"][0]
        zone = ZoneInfo(r["meta"]["exchangeTimezoneName"])
        when = lambda t: dt.datetime.fromtimestamp(t, zone)
        q = r["indicators"]["quote"][0]
        got.append((r["meta"], [(when(t), *p) for t, *p in zip(r["timestamp"], q["close"], q["low"], q["high"]) if all(p)]))
    (meta, day), (_, year) = got
    hours = meta["tradingPeriods"][0][0]                    # the day shown; short before some holidays
    return dict(price=meta["regularMarketPrice"], before=meta["chartPreviousClose"], time=when(meta["regularMarketTime"]),
                opens=when(hours["start"]), closes=when(hours["end"]), day=day, year=year, live=True)
