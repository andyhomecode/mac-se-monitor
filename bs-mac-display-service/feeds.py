"""What the data service found, as the scenes like it. Nothing here uses the internet.

It comes from the data service's folder or its web address, whichever $MAC_DATA says: they hold the same thing.
The format is described in bs-data-service/README.md. Fields we don't know are ignored, so the service can add some."""
import datetime as dt
import io
import json
import os
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from zoneinfo import ZoneInfo

import numpy as np
from PIL import Image, ImageOps

import samples
from screen import DATA

WHERE = os.environ.get("MAC_DATA", "http://localhost:8342")
ASK = os.environ.get("MAC_ASK", "")                         # its web address, if $MAC_DATA is a folder
VERSION, FORMAT = "v1", 1
PIXELS = 40_000_000                                         # in the biggest picture we'll open


def on_the_web():
    return WHERE.startswith(("http://", "https://"))


def _get(name, timeout=5, **options):
    if on_the_web():
        with urllib.request.urlopen(f"{WHERE.rstrip('/')}/{VERSION}/{name}", timeout=timeout, **options) as r:
            return r.read()
    with open(os.path.join(WHERE, VERSION, name), "rb") as f:
        return f.read()


def load(feed, when=None):
    """A feed's envelope: when it was fetched, and the facts under "data". None if there isn't one."""
    name = f"feeds/{feed}.json"
    try:
        if when:
            if not on_the_web():
                raise OSError("other times need the data service's web address in $MAC_DATA")
            found = json.loads(_get(f"{name}?when={urllib.parse.quote(when.isoformat())}", 90))
        else:
            found = json.loads(_get(name))
        if found["format"] != FORMAT:
            raise ValueError(f"format {found['format']}, but this only knows {FORMAT}")
        return found
    except (OSError, ValueError, KeyError) as e:
        if isinstance(e, FileNotFoundError) or getattr(e, "code", 0) == 404:
            return None                                     # it hasn't found anything yet, or it's switched off
        print(f"{feed}: nothing from {WHERE}: {e}", flush=True)
        return None


class Nothing(Exception):
    """What a scene raises when the data's fine, but there's nothing in it for that scene. It's left out, quietly."""


def data(feed, when=None, sample=False):
    """(envelope, is it real?). Made up only if asked for: with nothing real, it's Nothing."""
    if not sample:
        found = load(feed, when)
        if not found:
            raise Nothing(feed)
        return found, True
    made_up = samples.ALL[feed]()
    return dict(as_of=made_up.pop("as_of", time.time()), expires=time.time() + 3600, data=made_up), False


def facts(feed, sample=False, when=None):
    """(what a feed found, when that was, is it real?). For a feed the scene can't do without."""
    found, live = data(feed, when, sample)
    return found["data"], found["as_of"], live


def maybe(feed, sample=False, when=None):
    """What a feed found, or None if there's nothing recent. For a feed that's nice to have."""
    found = data(feed, when, True)[0] if sample else load(feed, when)
    return found["data"] if found and (when or time.time() < found["expires"]) else None


def picture(name):
    """One the data service saved, or one of the few that come with the made-up data."""
    if name.startswith("sample/"):
        return Image.open(os.path.join(DATA, name))
    im = Image.open(io.BytesIO(_get(name)), formats=("JPEG", "PNG", "GIF"))                # they're other people's, so nothing exotic or enormous
    if im.width * im.height > PIXELS:
        raise OSError(f"{name} is {im.width} x {im.height}")
    return im


def status():
    """{feed: how it's doing}. Empty if we can't tell."""
    try:
        return json.loads(_get("status.json"))["feeds"]
    except (OSError, ValueError, KeyError):
        return {}


def worth_showing(state):
    """Is it recent, and does it have anything to say? The time is checked here, in case the data service has died."""
    return bool(state) and bool(state["expires"]) and time.time() < state["expires"] and not state["empty"]


def refresh(feed):
    """Ask the data service to look again right now, and wait for it. Only over the web."""
    if on_the_web():
        try:
            _get(f"feeds/{feed}/refresh", 60, data=b"")
        except OSError as e:
            print(f"{feed}: {e}", flush=True)


def can_ask():
    """Do we know where to ask the data service for things that aren't in its folder?"""
    return on_the_web() or bool(ASK)


def corner_pieces():
    """The names of the latest pieces of video from Clinton & Grand, oldest first."""
    return _ask("corner/live.json", 15, dict(pieces=[]))["pieces"]


def corner_piece(name):
    """One piece, about 3 seconds at 12 a second: an array of pictures, 240 x 432, in color."""
    base = WHERE if on_the_web() else ASK
    with urllib.request.urlopen(f"{base.rstrip('/')}/{VERSION}/corner/{urllib.parse.quote(name, safe='')}.jpg", timeout=20) as r:
        im = Image.open(io.BytesIO(r.read()), formats=("JPEG",))
    if im.width != 432 or im.height % 240 or im.width * im.height > PIXELS:
        raise ValueError(f"a strip of {im.width} x {im.height}")
    return np.asarray(im.convert("RGB")).reshape(-1, 240, 432, 3)


def _photo(path, timeout, least=1):
    """A picture the data service gets when it's asked, in color: rows x dots x 3. None if there isn't one."""
    base = WHERE if on_the_web() else ASK
    try:
        with urllib.request.urlopen(f"{base.rstrip('/')}/{VERSION}/{path}.jpg", timeout=timeout) as r:
            im = Image.open(io.BytesIO(r.read()), formats=("JPEG", "PNG"))
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise
    if im.width * im.height > PIXELS or min(im.size) < least:
        raise ValueError(f"a picture of {im.width} x {im.height}")
    return np.asarray(ImageOps.exif_transpose(im).convert("RGB"))


def traffic_camera(name):
    """What one of the city's traffic cameras sees now. None if it's being repaired."""
    return _photo(f"cameras/{urllib.parse.quote(name, safe='')}", 12, 60)


def surplus(name):
    """Something the government's selling. None if nobody took a picture."""
    return _photo(f"surplus/{urllib.parse.quote(name, safe='')}", 30)


def _ask(name, timeout, otherwise, **options):
    """Something the data service only does when it's asked. otherwise: what to say if we don't know its web address."""
    base = WHERE if on_the_web() else ASK
    if not base:
        return otherwise
    with urllib.request.urlopen(f"{base.rstrip('/')}/{VERSION}/{name}", timeout=timeout, **options) as r:
        return json.loads(r.read())


def again(feed):
    """Have a feed look again now, and wait for it. The answer's then in the usual place. Did it work?"""
    try:
        return bool(_ask(f"feeds/{feed}/refresh", 30, {}, data=b""))
    except (OSError, ValueError) as e:
        print(f"{feed}: {e}", flush=True)
        return False


def tell(**what):
    """Have the data service put something in the log: that an app crashed (app, name, where, words), or that it works again (app, works). Doesn't wait."""
    def work():
        try:
            _ask("trouble", 10, None, data=urllib.parse.urlencode(what).encode())
        except (OSError, ValueError) as e:                  # nobody's there to hear it
            print(f"trouble: {e}", flush=True)
    threading.Thread(target=work, daemon=True, name="tell").start()


def play(tape):
    """Put a playlist or an album on the real stereo. Where that is, such as "3 rooms", or None if it didn't work. It can take a while."""
    try:
        d = _ask(f"sonos/play/{urllib.parse.quote(tape, safe='')}", 90, dict(room=None), data=b"")
        return f"{len(d['rooms'])} rooms" if len(d.get("rooms") or ()) > 1 else d["room"] and f"the {d['room']}"
    except (OSError, ValueError, KeyError) as e:
        print(f"sonos: {e}", flush=True)
        return None


def toggle():
    """Pause the real stereo, or let it go on. True if there's music now, False if not, None if that didn't work."""
    try:
        return _ask("sonos/toggle", 60, dict(playing=None), data=b"")["playing"]
    except (OSError, ValueError, KeyError) as e:
        print(f"sonos: {e}", flush=True)
        return None


def skip(songs):
    """Skip songs on the real stereo, or go back if it's negative. Did it work?"""
    try:
        return bool(_ask(f"sonos/skip/{min(max(songs, -20), 20)}", 60, {}, data=b""))
    except (OSError, ValueError) as e:
        print(f"sonos: {e}", flush=True)
        return False


def volume(steps):
    """Turn the real stereo up, or down if it's negative, with the balance between the rooms as it is. (how loud it is now, how loud it usually is), or None if that didn't work."""
    try:
        d = _ask(f"sonos/volume/{min(max(steps, -20), 20)}", 30, {}, data=b"")
        return d["volume"], d["usual"]
    except (OSError, ValueError, KeyError) as e:
        print(f"sonos: {e}", flush=True)
        return None


def messages(plane, flight, sample=False):
    """What a plane has told the ground, oldest first: [dict(time, kind, ...)]. Looked up when you ask, so it can take a few seconds.

    Empty if nobody's heard it, there's no key, or we've asked too much lately."""
    if sample:
        return samples.messages()
    try:
        return _ask(f"messages/{urllib.parse.quote(plane, safe='')}.json?flight={urllib.parse.quote(flight)}", 30, dict(messages=[]))["messages"]
    except (OSError, ValueError, KeyError) as e:
        print(f"messages: {e}", flush=True)
        return []


# ---- one for each feed ----------------------------------------------------------

def _local(t):
    return dt.datetime.fromtimestamp(t).astimezone()


def moon(when=None, sample=False):
    d = data("moon", when, sample)[0]["data"]
    return dict(elongation=d["elongation_deg"], lit=d["lit"], name=d["phase"], next_full=_local(d["next_full"]))


def radar(region, when=None):
    """dict(bbox, shots) or None. bbox: (west, south, east, north). shots: [(UTC time, dBZ array)] oldest first. No echo is -99."""
    found = load("radar_" + region, when)
    if not found:
        return None
    d, shots = found["data"], []
    scale = d["dbz"]
    for f in d["frames"]:
        try:
            v = np.asarray(picture(f["picture"]))
        except OSError as e:                                # cleaned up a moment ago
            print(f"radar_{region}: {e}", flush=True)
            continue
        shots.append((dt.datetime.fromtimestamp(f["time"], dt.timezone.utc),
                      np.where(v == scale["nothing"], -99.0, v * scale["scale"] + scale["offset"])))
    return dict(bbox=tuple(d["bbox"][k] for k in ("west", "south", "east", "north")), shots=shots) if shots else None


def state_rings():
    """Rings of (lon, lat) outlining each state."""
    with open(os.path.join(DATA, "states.json")) as f:
        shapes = json.load(f)["features"]
    for s in shapes:
        g = s["geometry"]
        for poly in g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]:
            yield from poly


def japan_rings():
    """Coastlines and borders around Japan, as lines of (lon, lat)."""
    with open(os.path.join(DATA, "japan.json")) as f:
        return json.load(f)["lines"]


def japan_land():
    """Just the coastlines that close up, to fill in."""
    return [line for line in japan_rings() if line[0] == line[-1]]


def plane(sample=False):
    """The airliner on approach to LaGuardia."""
    found, _ = data("plane", sample=sample)
    p = found["data"]["plane"]
    if not p:
        raise Nothing("nobody on approach")
    return dict(flight=p["flight"], airline=p["airline"], type=p["type"], alt=p["altitude_ft"],
                origin=(p["origin"] or {}).get("code", ""), city=(p["origin"] or {}).get("city", ""))


def notices(sample=False):
    """[dict(id, title, text, priority, sent, click, icon, font, picture)] for what's been sent to us in the last day, the newest first. picture is a name, for picture()."""
    found = maybe("message", sample) or {}
    return [n for n in found.get("notices", ()) if time.time() < n["until"]]


def throw_away(name):
    """Delete a notice, at ntfy too. Did it work?"""
    try:
        return bool(_ask(f"message/delete/{urllib.parse.quote(name, safe='')}", 30, {}, data=b""))
    except (OSError, ValueError) as e:
        print(f"message: {e}", flush=True)
        return False


def on_this_day(when=None, sample=False):
    """(date, [dict(year, title, text, picture)]), the best one first. picture is an image, or None."""
    d = data("history", when, sample)[0]["data"]
    stories = [dict(s) for s in d["stories"]]
    for s in stories:
        try:
            s["picture"] = s["picture"] and picture(s["picture"])
        except OSError as e:
            print("history:", e, flush=True)
            s["picture"] = None
    return dt.date.fromisoformat(d["date"]), stories


def traffic(sample=False):
    """dict(time, planes, past, live). Feet, knots, feet a minute, degrees true. stops: [(airport code, city)], empty if unknown.

    age is how many seconds before `time` the plane was where it says.
    path is where it's been: [(time, longitude, latitude, feet)]. past has the paths of planes that have left."""
    def path(p):
        return [(t, lon, lat, feet or 0) for t, lat, lon, feet in p.get("path") or []]
    found, live = data("traffic", sample=sample)
    planes = [dict(id=p.get("id") or "", name=p["name"], lon=p["lon"], lat=p["lat"], alt=p["altitude_ft"], knots=p["speed_kt"], track=p["track_deg"],
                   climb=p["climb_fpm"], path=path(p), squawk=p["squawk"], age=p["age_s"], airline=p["airline"], type=p.get("type_code") or "",
                   stops=[(s["code"], s["city"]) for s in p["route"] or []],
                   spots=[(s["code"], s["lon"], s["lat"]) for s in p["route"] or [] if s.get("lat") is not None]) for p in found["data"]["planes"]]
    return dict(time=dt.datetime.fromtimestamp(found["as_of"], dt.timezone.utc), planes=planes, past=[path(p) for p in found["data"].get("past", ())], live=live)


def _trouble(e):
    """An airport's trouble in a few words."""
    if e["kind"] == "ground_stop":
        return "Ground stop" + (f" until {re.sub(r' E[SD]?T$', '', e['until'])}" if e["until"] else "")
    if e["kind"] == "ground_delay":
        n = e["average_min"]
        return "Delays" + (f" average {n // 60} h {n % 60:02d} min" if n and n >= 60 else f" average {n} min" if n else "")
    if e["kind"] == "closed":
        return "Closed"
    a, b = e.get("least_min"), e.get("most_min")
    return f"{(e.get('direction') or 'flight').capitalize()}s " + (f"{a} to {b} min late" if a and b else "late")


def airport_delays(codes, sample=False):
    """[dict(code, what, why)] for the airports in codes that have trouble, in that order. Better nothing than something stale."""
    found = data("airport_delays", sample=True)[0] if sample else load("airport_delays")
    if not found or time.time() > found["expires"]:
        return []
    by_code = {e["code"]: e for e in found["data"]["airports"]}
    return [dict(code=c, what=_trouble(by_code[c]), why=by_code[c]["reason"]) for c in codes if c in by_code]


def stocks(sample=False, name="sp500"):
    """dict(price, before, time, opens, closes, day, year, live). day, year and decade are [(time, price, low, high)]; decade can be empty.

    before is the previous day's close. opens and closes are that trading day's hours."""
    found, live = data(name, sample=sample)
    return quote(found["data"], found["as_of"], live)


def quote(d, as_of, live):
    """The same, from the facts about any of them."""
    zone = ZoneInfo(d["timezone"]) if d["timezone"] and d["closes"] - d["opens"] < 43200 else None          # some trade around the clock
    when = lambda t: dt.datetime.fromtimestamp(t, zone) if zone else _local(t)
    series = lambda s: [(when(t), *p) for t, *p in zip(s["time"], s["close"], s["low"], s["high"])]
    return dict(price=d["price"], before=d["previous_close"], time=when(as_of), opens=when(d["opens"]),
                closes=when(d["closes"]), day=series(d["day"]), year=series(d["year"]), decade=series(d["decade"]) if d.get("decade") else [], live=live)
