"""Flights somebody's waiting for. Each is a message to an ntfy.sh topic of its own, such as "2027/02/06 18:45 UA131 Bee Return".

Nobody gives timetables away. The number says who flies it and from where to where (adsb.lol's list of routes). When it usually leaves and lands,
we find out ourselves: the same number flies most days, so we look for it now and then on the days before. A time in the message is taken as it is.
On the day, adsb.fi says where the plane is, or adsb.lol does if adsb.fi can't hear it. Once it's up, the plane's own messages (messages.py) say when
it thinks it will land, and at which gate. Over an ocean nobody hears it, so where it is then is a guess, and the display says so.

Anyone who knows the topic can post to it, so never print it, save it, or put it in this repo. It comes from $NTFY_FLIGHTS, in settings.env."""
import datetime as dt
import json
import os
import re
import threading
import time
from zoneinfo import ZoneInfo

import flights
import messages
import net
from feeds import Feed
from places import ZONE, miles

NTFY = "https://ntfy.sh/{}/json?poll=1&since=24h"
GONE = "https://ntfy.sh/{}/{}/delete"
LOL = "https://api.adsb.lol/v2/callsign/{}"
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "airports.json")) as _f:
    _known = json.load(_f)
AIRPORTS, AIRLINES = _known["airports"], _known["airlines"]                    # {"EWR": [lat, lon, city, zone]}, {"UA": ["UAL", "United"]}
CALLED = {icao: name for icao, name in AIRLINES.values()}
PARTNERS = {"UAL": "SKW RPA GJS ASH UCA", "DAL": "EDV SKW RPA", "AAL": "ENY JIA PDT RPA SKW", "ASA": "QXE SKW"}      # who flies the small ones, under their own name
MOST = 12                                                   # flights at once
DAY, HOUR = 86400, 3600
NOW, SOMETIMES, WATCH = 55, 600, 14 * DAY                   # seconds between looks at one that's under way, and at the same number on another day; and how long before it that starts
ASK = 900                                                   # seconds between questions about what the plane itself says
LINGER = 6 * HOUR                                           # how long one stays after it lands
TROUBLE = {"7500": "hijack", "7600": "radio", "7700": "emergency"}
SAID = dict(general="emergency", lifeguard="medical", minfuel="fuel", nordo="radio", unlawful="hijack", downed="emergency")       # the same, said another way
KNOT = 1.15078                                              # miles an hour
WHEN = re.compile(r"(?:(\d{4})[/.-])?(\d{1,2})[/.-](\d{1,2})(?:[/.-](\d{4}|\d\d))?$")
CLOCK = re.compile(r"(\d{1,2}):(\d\d)\s*([ap])?\.?m?\.?$", re.I)
FLIGHT = re.compile(r"([A-Z]{3}|[A-Z]\d|\d[A-Z]|[A-Z]{2})-?0*(\d{1,4}[A-Z]?)$")
ID = re.compile(r"[A-Za-z0-9_-]{1,64}")
_mine = threading.Lock()                                    # what we know changes when we look, and when somebody drops a flight


def topic():
    t = os.environ.get("NTFY_FLIGHTS", "")
    return t if re.fullmatch(r"[A-Za-z0-9_-]+", t) else None


# ---- what somebody wrote ----------------------------------------------------------

def day(word, today):
    """A date: 2027/02/06, 2027-2-6, 2/6/2027, or 2/6, which is the next one there is. Also today and tomorrow."""
    if word.lower() in ("today", "tomorrow"):
        return today + dt.timedelta(word.lower() == "tomorrow")
    m = WHEN.match(word)
    if not m or m[1] and m[4]:
        return None
    year = int(m[1] or m[4] or 0)
    try:
        if year:
            return dt.date(year + 2000 * (year < 100), int(m[2]), int(m[3]))
        this = dt.date(today.year, int(m[2]), int(m[3]))
        return this if this >= today - dt.timedelta(1) else this.replace(year=today.year + 1)
    except ValueError:
        return None


def clock(word):
    """"6:45pm" -> (18, 45), or None."""
    m = CLOCK.match(word)
    if not m:
        return None
    h, least = int(m[1]), int(m[2])
    if m[3]:
        if not 1 <= h <= 12:
            return None
        h = h % 12 + 12 * (m[3].lower() == "p")
    return (h, least) if h < 24 and least < 60 else None


def read(text, today):
    """dict(date, time, flight, callsign, airline, note) from what somebody wrote, or None if it doesn't say which flight, or on what day.

    The date comes first, then the time it leaves, if they know it, then the flight. The rest is a note."""
    words = re.sub(r"(?<=\d)\s+(?=[ap]\.?m\b)", "", " ".join((text or "").split()), flags=re.I).split()
    date = words and day(words[0], today)
    if not date:
        return None
    at = clock(words[1]) if len(words) > 1 else None
    words = words[2 if at else 1:]
    for many in (1, 2):                                     # "UA131" or "UA 131"
        m = FLIGHT.match("".join(words[:many]).upper())
        if m and len(words) >= many:
            line, number = m[1], m[2]
            icao, name = AIRLINES.get(line) or (line if len(line) == 3 else None, CALLED.get(line, ""))
            if not icao:
                return None
            return dict(date=date.isoformat(), time=f"{at[0]:02}:{at[1]:02}" if at else None, flight=f"{line} {number}", callsign=icao + number,
                        airline=name, note=" ".join(words[many:])[:60])
    return None


def wanted(reply, kept, gone, now):
    """[flight], what ntfy says and what it has forgotten since. Adds to gone, the ones that were dropped. Saying one again changes its time and note."""
    found = {f["id"]: f for f in kept}
    for e in (json.loads(line) for line in reply.splitlines() if line.strip()):
        name = str(e.get("sequence_id") or e.get("id"))
        if e.get("event") == "message_delete":
            gone[name] = e["time"]
        elif e.get("event") == "message" and ID.fullmatch(name) and gone.get(name, 0) < e["time"]:
            f = read(f"{e.get('title') or ''} {e.get('message') or ''}", dt.datetime.fromtimestamp(e["time"], ZONE).date())
            if f:
                found[name] = dict(f, id=name, sent=e["time"])
    legs = {(f["date"], f["callsign"]): f["leg"] for f in kept if f.get("leg")}
    last = {}
    for f in sorted(found.values(), key=lambda f: f["sent"]):
        key = f["date"], f["callsign"]
        if gone.get(f["id"], 0) < f["sent"]:
            last[key] = dict(f, leg=legs.get(key))
    return sorted(last.values(), key=lambda f: (f["date"], f["time"] or "", f["id"]))


# ---- one flight number, day after day ---------------------------------------------

def stop(s):
    """An airport as the display likes it."""
    lat, lon, city, zone = AIRPORTS.get(s["code"]) or (s["lat"], s["lon"], s["city"], None)
    return dict(code=s["code"], city=city or s["city"], lat=lat, lon=lon, zone=zone)


def between(stops, at):
    """The two of those that a plane there is flying between: a number can stop on the way."""
    pairs = list(zip(stops, stops[1:]))
    spot = lambda s: (s["lat"], s["lon"])
    return min(pairs, key=lambda p: miles(spot(p[0]), at) + miles(at, spot(p[1])) - miles(spot(p[0]), spot(p[1])))


def flying_time(far):
    """Seconds that it takes to go that many miles, gate to gate, give or take."""
    return far / 515 * HOUR + 40 * 60


def position(a, now):
    """A plane as adsb.fi and adsb.lol both put it, or None if it doesn't say where it is."""
    lat, lon = a.get("lat"), a.get("lon")
    if lat is None or lon is None:
        return None
    alt, squawk = a.get("alt_baro", a.get("alt_geom")), a.get("squawk") or ""
    ground = alt == "ground"
    return dict(id=a.get("hex") or "", tail=a.get("r") or "", type=flights.aircraft(a.get("t") or ""), lat=lat, lon=lon, ground=ground,
                altitude_ft=0 if ground or not isinstance(alt, (int, float)) else max(round(alt), 0), speed_kt=round(a.get("gs") or 0), track_deg=a.get("track"),
                climb_fpm=round(a.get("baro_rate") or a.get("geom_rate") or 0), squawk=squawk, seen=round(now - (a.get("seen_pos") or 0)),
                trouble=TROUBLE.get(squawk) or SAID.get(a.get("emergency") or ""))


def follow(leg, p, stops, now):
    """What we know about the flight that this number is on, after another look. p: where the plane is, or None if nobody hears it.

    leg: off and on, when it left the ground and came down, off_sure (did we see it?), over (it's done), elsewhere (it came down in the wrong place), path, last."""
    spot = lambda s: (s["lat"], s["lon"])
    if leg and not leg["over"] and p is None:
        last, to = leg["last"], leg["to"]
        quiet = now - last["seen"]
        if leg["off"]:
            left = miles((last["lat"], last["lon"]), spot(to)) if to else None
            if quiet > 300 and last["altitude_ft"] < 6000 and left is not None and left < 40:                 # below the last antenna, on its way in
                return dict(leg, on=last["seen"] + round(left / 150 * HOUR), over=True)
            if quiet > (flying_time(left) if left is not None else 14 * HOUR) + HOUR:
                return dict(leg, on=None, over=True)
        elif quiet > 6 * HOUR:
            return None
        return leg
    if p is None:
        return leg
    if leg and (leg["over"] and now - leg["last"]["seen"] > 1200 or now - leg["last"]["seen"] > 16 * HOUR or leg["over"] and not p["ground"]):
        leg = None                                          # that was yesterday's
    elif leg and leg["over"]:
        return dict(leg, last=p)                            # on its way to the gate
    a, b = between(stops, (p["lat"], p["lon"])) if stops and len(stops) > 1 else (None, None)
    if leg and leg["off"] and leg["from"]:
        a, b = leg["from"], leg["to"]
    if not leg:
        leg = dict(off=None, off_sure=False, on=None, over=False, elsewhere=False, path=[], last=p, **{"from": a, "to": b})
    leg = dict(leg, last=p, **{"from": a, "to": b})
    here = p["lat"], p["lon"]
    if p["ground"]:
        if leg["off"]:
            far = miles(here, spot(b)) if b else 0
            return dict(leg, on=p["seen"], over=True, elsewhere=far > 30)
        if b and miles(here, spot(b)) < 15 and miles(here, spot(a)) > 30:                 # first heard at the end
            return dict(leg, off=round(p["seen"] - flying_time(miles(spot(a), spot(b)))), on=p["seen"], over=True)
        return leg
    if not leg["off"]:
        far = miles(spot(a), here) if a else 0
        sure = p["altitude_ft"] < 12000 and far < 60
        leg.update(off=round(p["seen"] - (far / 280 * HOUR if sure else far / 530 * HOUR + 600)), off_sure=sure)
    if not leg["path"] or p["seen"] - leg["path"][-1][0] >= 120:
        leg["path"] = (leg["path"] + [[p["seen"], round(p["lat"], 3), round(p["lon"], 3), p["altitude_ft"]]])[-400:]
    return leg


def lands(leg):
    """When it should come down, by how far it has to go and how fast it's going."""
    p, b = leg["last"], leg["to"]
    if not b:
        return None
    far = miles((p["lat"], p["lon"]), (b["lat"], b["lon"])) * 1.03
    fast = p["speed_kt"] * KNOT
    if far > 150 and (p["altitude_ft"] < 25000 or fast < 350):
        fast = 530                                          # it isn't up to speed yet
    return round(p["seen"] + far / max(fast, 140) * HOUR + (8 * 60 if far > 60 else 3 * 60))


def usual(log, zone):
    """(when it usually leaves, in seconds after midnight there, and how long it usually takes), either of them None. From the last few days we saw."""
    offs, longs = [], []
    for off, on, sure in log[-6:]:
        if sure:
            t = dt.datetime.fromtimestamp(off, zone)
            offs.append(t.hour * HOUR + t.minute * 60 + t.second)
            if on and on > off:
                longs.append(on - off)
    if offs and max(offs) - min(offs) > DAY / 2:            # some before midnight, some after
        offs = [o + DAY * (o < DAY / 2) for o in offs]
    mid = lambda some: sorted(some)[len(some) // 2] if some else None
    return mid(offs), mid(longs)


# ---- the ones we were asked about --------------------------------------------------

def zone_of(s):
    try:
        return ZoneInfo(s["zone"]) if s and s.get("zone") else ZONE
    except (KeyError, ValueError):
        return ZONE


def times(f, known):
    """(when that day begins where it leaves, when it should leave, how we know, how long it takes)."""
    stops, zone = known.get("stops") or [], zone_of((known.get("stops") or [None])[0])
    y, m, d = map(int, f["date"].split("-"))
    start = dt.datetime(y, m, d, tzinfo=zone)
    at, long = usual(known.get("log") or [], zone)
    if not long and len(stops) > 1:
        long = flying_time(miles((stops[0]["lat"], stops[0]["lon"]), (stops[1]["lat"], stops[1]["lon"])))
    if f["time"]:
        h, least = map(int, f["time"].split(":"))
        return start.timestamp(), start.replace(hour=h, minute=least).timestamp(), "given", long
    if at is not None:                                      # by the clock on the wall, whatever day the clocks change
        wall = dt.datetime(y, m, d) + dt.timedelta(seconds=at)
        return start.timestamp(), wall.replace(tzinfo=zone).timestamp(), "usual", long
    return start.timestamp(), None, None, long


def is_ours(leg, f, start, departs):
    """Is that the flight we mean, and not the same number on another day?"""
    if not leg:
        return False
    t = leg["off"] or leg["last"]["seen"]
    if departs:
        return departs - 4 * HOUR < t < departs + 20 * HOUR
    return start - (0 if leg["off"] else 2 * HOUR) <= t < start + DAY


def tell(f, known, now):
    """All about one of them, for the display."""
    start, departs, how, long = times(f, known)
    leg, stops = known.get("leg"), known.get("stops") or []
    ours = f.get("leg") or (leg if is_ours(leg, f, start, departs) else None)
    a, b = (ours["from"], ours["to"]) if ours and ours["from"] else (stops[0], stops[-1 if stops[-1]["code"] != stops[0]["code"] else 1]) if len(stops) > 1 else (None, None)          # some go there and back
    out = dict(id=f["id"], date=f["date"], flight=f["flight"], callsign=known.get("callsign") or f["callsign"], airline=f["airline"], note=f["note"], state="waiting", starts=round(start),
               departs=departs and round(departs), departs_how=how, arrives=departs and long and round(departs + long), arrives_how="usual" if departs and long else None,
               plane=None, path=[], trouble=None, elsewhere=False, diverted=False, gate=None, runway=None)
    if ours:
        p = ours["last"]
        out.update(plane={k: v for k, v in p.items() if k not in ("ground", "trouble")}, path=ours["path"], elsewhere=ours["elsewhere"], trouble=p["trouble"] if now - p["seen"] < HOUR else None)
        if ours["off"]:
            out.update(state="air", departs=ours["off"], departs_how="seen" if ours["off_sure"] else "guess", arrives=lands(ours), arrives_how="guess")
        else:
            out["state"] = "ground"
        said = ours.get("said") or {}
        if said.get("arrives") and out["state"] == "air" and said["asked"] - p["seen"] > -2 * HOUR and said["arrives"] > now - 1800:
            out.update(arrives=said["arrives"], arrives_how="plane")
        out.update({k: said.get(k) for k in ("gate", "runway")}, diverted=bool(said.get("diverted")))
        if ours["over"]:
            out.update(state="landed", arrives=ours["on"] or out["arrives"], arrives_how="seen" if ours["on"] else "guess")
    for key, s, t in (("from", a, out["departs"] or start), ("to", b, out["arrives"] or out["departs"] or start)):
        out[key] = s and dict(code=s["code"], city=s["city"], lat=s["lat"], lon=s["lon"], utc_offset_s=round(dt.datetime.fromtimestamp(t, zone_of(s)).utcoffset().total_seconds()))
    return out


def done(f, now):
    """Can it come off the list?"""
    if f["state"] == "landed":
        return now > (f["arrives"] or f["departs"]) + LINGER
    return f["state"] in ("waiting", "ground") and now > max(f["starts"] + 30 * HOUR, (f["departs"] or 0) + 20 * HOUR)


def hold(store, reply):
    """Follow one that ntfy has only just taken, from its answer."""
    with _mine:
        ours = store.cache("tracker") or {}
        gone = dict(ours.get("gone", {}))
        store.cache("tracker", dict(ours, flights=wanted(reply, ours.get("flights", ()), gone, time.time()), gone=gone))


def drop(store, name):
    """Stop following one, and delete its message at ntfy."""
    if not topic() or not ID.fullmatch(name):
        raise KeyError(name)
    net.get(GONE.format(topic(), name), 8)
    with _mine:
        ours = store.cache("tracker") or {}
        store.cache("tracker", dict(ours, flights=[f for f in ours.get("flights", ()) if f["id"] != name], gone=dict(ours.get("gone", {}), **{name: int(time.time())})))
    return dict(gone=name)


class Tracker(Feed):
    name, title, source = "tracker", "Flights we're waiting for", "ntfy.sh, adsb.fi, adsb.lol, Airframes.io"
    every, keep, gap = 30, 3 * HOUR, 5

    def off(self):
        return "" if topic() else "no NTFY_FLIGHTS in settings.env"

    def fetch(self, store, when=None):
        reply, now = net.get(NTFY.format(topic()), 8).decode(), time.time()
        with _mine:
            ours = store.cache("tracker") or {}
            gone = {name: t for name, t in ours.get("gone", {}).items() if now - t < 2 * DAY}
            some = wanted(reply, ours.get("flights", ()), gone, now)
        numbers, out, left = dict(ours.get("numbers", {})), [], []
        for f in some[:MOST]:
            known = numbers[f["callsign"]] = self.look(store, f, dict(numbers.get(f["callsign"]) or {}), now)
            start, departs, _, _ = times(f, known)
            if is_ours(known.get("leg"), f, start, departs):
                f["leg"] = known["leg"]                     # and it stays with it, when that number goes up again tomorrow
            told = tell(f, known, now)
            if not done(told, now):
                out.append(told)
                left.append(f)
            else:
                gone[f["id"]] = now                         # ntfy may still remember it
        numbers = {n: k for n, k in numbers.items() if any(f["callsign"] == n for f in left)}
        with _mine:                                         # somebody may have dropped one meanwhile
            gone = dict(gone, **(store.cache("tracker") or {}).get("gone", {}))
            left = [f for f in left + some[MOST:] if gone.get(f["id"], 0) < f["sent"]]
            store.cache("tracker", dict(flights=left, gone=gone, numbers=numbers))
        ids = {f["id"] for f in left}
        return dict(flights=sorted((f for f in out if f["id"] in ids), key=lambda f: f["departs"] or f["starts"] + DAY / 2))

    def look(self, store, f, known, now):
        """Look for the plane, if it's time to."""
        if now - known.get("routed", 0) > (DAY if known.get("stops") else HOUR):
            known["routed"] = now
            self.route(store, f, known)
        start, departs, _, _ = times(f, known)
        leg = known.get("leg")
        soon = (departs - 3 * HOUR if departs else start) < now < (departs or start + DAY) + 20 * HOUR
        busy = leg and leg["off"] and not leg["over"]
        if start - now > WATCH or now - known.get("looked", 0) < (NOW if soon or busy and is_ours(leg, f, start, departs) else SOMETIMES):
            return known
        known["looked"] = now
        try:
            p = self.find(known.get("callsign") or f["callsign"], now, soon)
        except (OSError, ValueError) as e:
            print("tracker: nobody answered,", net.clean(e), flush=True)
            return known
        after = follow(leg, p, known.get("stops"), now)
        if after and after["off"] and after["over"] and after["on"] and not after["elsewhere"] and not (leg and leg["over"]):
            known["log"] = [*known.get("log", ()), [after["off"], after["on"], after["off_sure"]]][-8:]
        known["leg"] = after
        if after and after["off"] and not after["over"] and is_ours(after, f, start, departs):
            self.listen(known["leg"], known.get("callsign") or f["callsign"], now)
        return known

    @staticmethod
    def route(store, f, known):
        """Where it goes. A small jet with a big airline's number flies under its owner's name: if only one of those has a route, that's the one."""
        asked = flights.routes([f["callsign"]], store)[f["callsign"]]
        known["callsign"] = f["callsign"]
        if not asked:
            number = f["callsign"][3:]
            others = [p + number for p in PARTNERS.get(f["callsign"][:3], "").split()] if len(number) == 4 else []
            found = {cs: stops for cs, stops in flights.routes(others, store).items() if stops} if others else {}
            if len(found) == 1:
                known["callsign"], asked = next(iter(found.items()))
        known["stops"] = [stop(s) for s in asked or () if s.get("lat") is not None] or known.get("stops") or []

    @staticmethod
    def find(callsign, now, soon):
        """Where it is, or None. The second place is only asked about one that matters today."""
        def pick(planes):
            some = [p for p in (position(a, now) for a in planes if (a.get("flight") or "").strip() == callsign) if p and now - p["seen"] < 600]
            return max(some, key=lambda p: p["seen"], default=None)
        ways = [lambda: flights.adsb(f"v2/callsign/{callsign}")["planes"], lambda: net.get_json(LOL.format(callsign), 10).get("ac") or []]
        failed = []
        for ask in ways[:1 + bool(soon)]:
            try:
                p = pick(ask())
            except (OSError, ValueError) as e:
                failed.append(e)
                continue
            if p:
                return p
        if len(failed) > bool(soon):                        # nobody answered, which isn't the same as nobody hearing it
            raise failed[0]
        return None

    @staticmethod
    def listen(leg, callsign, now):
        """What the plane says itself: when it expects to land, and where it'll park."""
        said = leg.get("said") or {}
        if now - said.get("asked", 0) < ASK or not leg["last"]["id"]:
            return
        try:
            heard = messages.radio.about(leg["last"]["id"], callsign)
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
            print("tracker: no word from the plane,", net.clean(e), flush=True)
            heard = dict(messages=[])
        said = dict(said, asked=now)
        for m in heard["messages"]:
            if m["time"] < leg["off"] - HOUR:
                continue
            if m["kind"] == "arrival" and leg["off"] + 900 < m["at"] < leg["off"] + 20 * HOUR:
                said.update(arrives=m["at"], runway=m.get("runway") or said.get("runway"))
            elif m["kind"] == "gate" and m["gate"]:
                said["gate"] = m["gate"]
            elif m["kind"] == "divert":
                said["diverted"] = True
        leg["said"] = said

    def empty(self, data):
        return not data["flights"]


FEEDS = [Tracker()]
