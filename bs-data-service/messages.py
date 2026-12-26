"""What one plane has been telling the ground: text messages between its computers, its pilots and the airline.

People with radios around the world hear them, and Airframes.io collects and decodes them. A free key allows 10 questions a minute,
100 an hour and 500 a day, so this isn't a feed: it only asks about a plane when somebody picks it, two questions each time,
and keeps the answer for a few minutes. Crew numbers, phone numbers and who heard it are left out."""
import collections
import os
import re
import threading
import time

import net
from places import unix

API = "https://api.airframes.io/v1/"
PLANE = re.compile(r"[0-9a-f]{6}")
KEEP = 300                                                  # seconds an answer is good for
FRESH = 3 * 3600                                            # a flight nobody's heard for this long isn't the one up there
LIMITS = (60, 9), (3600, 95), (86400, 480)                  # (seconds, questions): a little under what the key allows
SKIP = "_d,Q0,SA,SQ"                                        # labels that only say "still here", most of what's sent
PRIVATE = re.compile(r"\S+@\S+|\(?\b\d{3}\)?[ .-]?\d{3}[ .-]?\d{4}\b|\d{7,}")           # email addresses, phone numbers and long ID numbers
LIGHT = re.compile(r"\d{6}/([A-Z][A-Z0-9 /-]+?) \(([WCAS])\)")
LEVELS = dict(W="warning", C="caution", A="advisory", S="status")


class Busy(Exception):
    """We've asked as much as the key allows for now."""


def number(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def fact(e):
    """An event as dict(kind, ...), or None if it's no news to anyone."""
    d, code = e.get("details") or {}, e.get("code") or ""
    if code == "POS":
        feet, wind, temp = (number(d.get(k)) for k in ("altitude", "wind_speed", "temperature"))
        return dict(kind="wind", altitude_ft=round(feet), wind_kt=round(wind), temp_c=temp and round(temp)) if feet and wind is not None else None
    if code == "CLEARANCE":
        return dict(kind="clearance", text=d["text"]) if d.get("text") and d.get("direction") == "uplink" else None
    if code in ("ETA", "PRG"):
        at = d.get("on_timestamp") or d.get("eta_at")
        return dict(kind="arrival", at=unix(at), runway=d.get("arrival_runway") or "") if at else None
    if code == "GTRQ":
        return dict(kind="gate", gate="")
    if code == "GTAS":
        return dict(kind="gate", gate=str(d["gate"])) if d.get("gate") else None
    if code == "MAINT":
        systems = [f["system"] for f in d.get("faults") or [] if f.get("system")]
        return dict(kind="faults", systems=list(dict.fromkeys(systems)), count=d.get("fault_count") or len(systems)) if systems else None
    if code == "PERF":
        weight = number(d.get("gross_weight"))
        return dict(kind="weight", lb=round(weight * (2.20462 if d.get("weight_unit") == "KG" else 1))) if weight and d.get("weight_unit") in ("LB", "KG") else None
    if d.get("message_type") == "DISP_MSG":
        return chat(d.get("message"))
    if code == "OFF":
        return dict(kind="takeoff")
    if code == "DIVERT":
        return dict(kind="divert")
    return None


def chat(words):
    """Something a pilot typed, without any phone numbers and such."""
    words = PRIVATE.sub("...", re.sub(r"\s+", " ", words or "").strip())
    return dict(kind="chat", text=words[:120]) if len(words.strip(". ")) > 2 else None


def raw(m):
    """The same, from the text of a message that Airframes doesn't decode itself."""
    label, text = m.get("label"), m.get("text") or ""
    if label == "1A" and "/CAS" in text:
        light = LIGHT.search(text)
        return light and dict(kind="light", text=light[1].strip(), level=LEVELS[light[2]])
    if label == "22" and text.startswith("OFF"):
        return dict(kind="takeoff")
    if label == "5Z" and text.startswith("/C4 DISP MSG"):
        return chat(text.partition("\n")[2])
    return None


def flight(found, callsign, now):
    """Which flight of a plane's this is, from its messages, newest first. None if nobody's heard it lately."""
    recent = [m["flight"] for m in found if (m.get("flight") or {}).get("id") and now - unix(m["timestamp"]) < FRESH]
    return next((f for f in recent if f.get("flightIcao") == callsign), recent[0] if recent else None)


def tell(found, events, which):
    """The facts, oldest first. The same thing heard twice counts once."""
    out = [(unix(e["eventAt"]), fact(e)) for e in events] + \
          [(unix(m["timestamp"]), raw(m)) for m in found if (m.get("flight") or {}).get("id") == which]
    seen, kept = set(), []
    for t, f in sorted(((t, f) for t, f in out if f), key=lambda x: x[0]):
        same = f["kind"] if f["kind"] in ("takeoff", "divert") else repr(sorted((k, v) for k, v in f.items()))
        if same not in seen:
            seen.add(same)
            kept.append(dict(time=t, **f))
    return kept


class Messages:
    def __init__(self):
        self.lock, self.asked, self.known, self.until = threading.Lock(), collections.deque(maxlen=LIMITS[-1][1]), {}, 0

    def _ask(self, path):
        now = time.time()
        if now < self.until or any(sum(t > now - span for t in self.asked) >= most for span, most in LIMITS):
            raise Busy
        self.asked.append(now)
        try:
            return net.get_json(API + path, 12, headers={"X-API-Key": os.environ["AIRFRAMES_API_KEY"]})
        except net.Refused as e:
            if e.code == 429:
                self.until = now + max(e.wait, 60)
                raise Busy from None
            raise

    def about(self, plane, callsign=""):
        """dict(state, plane, fetched, messages). state: ok, off (there's no key) or busy (asked too much; try later)."""
        answer = dict(format=1, source="Airframes.io and its community of feeders", plane=plane, state="ok", fetched=int(time.time()), messages=[])
        if not os.environ.get("AIRFRAMES_API_KEY"):
            return dict(answer, state="off")
        with self.lock:                                     # one at a time, so nobody asks the same thing twice
            now = time.time()
            self.known = {k: a for k, a in self.known.items() if now - a["fetched"] < KEEP}
            if (plane, callsign) in self.known:
                return self.known[plane, callsign]
            try:
                found = self._ask(f"messages?icao={plane}&limit=100&exclude_labels={SKIP}")
                this = flight(found, callsign, now)
                if this:
                    answer["messages"] = tell(found, self._ask(f"flights/{int(this['id'])}/events"), this["id"])
            except Busy:
                return dict(answer, state="busy")
            self.known[plane, callsign] = answer
            return answer


radio = Messages()                                          # one for everybody, so they share what the key allows
