"""Things in space: the space station, launches, asteroids, fireballs, the northern lights, the Voyagers,
and who NASA's Deep Space Network is talking to."""
import datetime as dt
import hashlib
import re
import time
import xml.etree.ElementTree as ET

import net
from feeds import Feed
from places import unix

STATION = "https://api.wheretheiss.at/v1/satellites/25544/positions?timestamps="
PEOPLE = "https://ll.thespacedevs.com/2.3.0/astronauts/?in_space=true&limit=40&mode=detailed"
LAUNCHES = "https://ll.thespacedevs.com/2.3.0/launches/upcoming/?limit=5&mode=normal"
DISHES = "https://eyes.nasa.gov/dsn/data/dsn.xml"
ROCKS = "https://ssd-api.jpl.nasa.gov/cad.api?dist-max=0.05&date-min=now&date-max=%2B7&sort=dist&limit=6"
FIREBALLS = "https://ssd-api.jpl.nasa.gov/fireball.api?limit=30&req-loc=true"
KP = "https://services.swpc.noaa.gov/products/noaa-planetary-k-index.json"
FAR = ("https://ssd.jpl.nasa.gov/api/horizons.api?format=text&COMMAND=%27{}%27&OBJ_DATA=%27NO%27&MAKE_EPHEM=%27YES%27&EPHEM_TYPE=%27OBSERVER%27"
       "&CENTER=%27500@399%27&STEP_SIZE=%271d%27&QUANTITIES=%2720,21%27&CSV_FORMAT=%27YES%27&START_TIME=%27{}%27&STOP_TIME=%27{}%27")
AU_KM, MOON_KM, MILE_KM = 149597870.7, 384400, 1.609344
# What the network calls each one. Anything else goes by its code
CRAFT = {k: v for k, v in (p.split("=") for p in """ACE=ACE,BEPI=BepiColombo,CAPS=CAPSTONE,CGO=Carruthers Observatory,CH2O=Chandrayaan-2,
CHDR=Chandra,DSCO=DSCOVR,EM2=Artemis II,EM3=Artemis III,EMM=Hope Mars probe,ESCB=ESCAPADE Blue,ESCG=ESCAPADE Gold,EURC=Europa Clipper,
GSSR=Goldstone Radar,GTL=Geotail,HYB2=Hayabusa2,IMAP=IMAP,JNO=Juno,JWST=Webb Telescope,KPLO=Korean Moon orbiter,LRO=Lunar Reconnaissance Orbiter,
LUCY=Lucy,M01O=Mars Odyssey,M20=Perseverance,MEX=Mars Express,MMS1=MMS 1,MMS2=MMS 2,MMS3=MMS 3,MMS4=MMS 4,MRO=Mars Reconnaissance Orbiter,
MSL=Curiosity,MVN=MAVEN,NHPC=New Horizons,ORX=OSIRIS-APEX,PSYC=Psyche,RST=Roman Telescope,SOHO=SOHO,SPP=Parker Solar Probe,STA=STEREO A,
SWFO=SWFO-L1,TESS=TESS,TGO=Trace Gas Orbiter,THB=THEMIS B,THC=THEMIS C,VGR1=Voyager 1,VGR2=Voyager 2,WIND=Wind,XMM=XMM-Newton""".replace("\n", "").split(","))}
SITES = {"gdscc": "Goldstone", "cdscc": "Canberra", "mdscc": "Madrid"}


class ISS(Feed):
    """An hour and a half either way, so a display can work out where it is at any moment in between."""
    name, title, source = "iss", "The space station", "wheretheiss.at"
    every, keep = 1200, 4800

    def fetch(self, store, when=None):
        now = int(time.time())
        times, path = [now + 300 * n for n in range(-10, 30)], []
        for n in range(0, len(times), 10):                  # ten at a time is all it takes
            if n:
                time.sleep(1.5)                             # and one question a second
            path += [dict(time=p["timestamp"], lat=round(p["latitude"], 3), lon=round(p["longitude"], 3), altitude_mi=round(p["altitude"] / MILE_KM, 1),
                          speed_mph=round(p["velocity"] / MILE_KM), sunlit=p["visibility"] != "eclipsed")
                     for p in net.get_json(STATION + ",".join(map(str, times[n:n + 10])))]
        return dict(path=path)


class Launches(Feed):
    name, title, source = "launches", "Rocket launches", "The Space Devs"
    every, keep = 3600, 6 * 3600

    def fetch(self, store, when=None):
        out = []
        for r in net.get_json(LAUNCHES)["results"]:
            rocket, _, mission = r["name"].partition(" | ")
            pad = r.get("pad") or {}
            place = pad.get("location") or {}
            out.append(dict(rocket=rocket.strip(), mission=mission.strip(), time=unix(r["net"]), precision=(r.get("net_precision") or {}).get("name", ""),
                            status=r["status"]["abbrev"], company=(r.get("launch_service_provider") or {}).get("name", ""),
                            pad=pad.get("name", ""), place=place.get("name", ""),
                            lat=float(pad["latitude"]) if pad.get("latitude") else None, lon=float(pad["longitude"]) if pad.get("longitude") else None))
        return dict(launches=out)

    def empty(self, data):
        return all(r["time"] < time.time() - 3600 for r in data["launches"])


def crew(people):
    """[(somebody who's up there, their picture's web address or None)], by craft, and then who's been up the longest. It also lists a dummy in a car, and a dog."""
    out = []
    for a in people:
        trip = max(a["flights"], key=lambda f: f["net"], default=None)
        if not trip:
            continue
        programs = " ".join(p["name"] for p in trip.get("program") or [])
        craft = "ISS" if "International Space Station" in programs else "Tiangong" if "Tiangong" in programs or "Shenzhou" in programs else ""
        came = trip["name"].partition(" | ")[2] or trip["name"]
        if a["name"] == "Starman":
            craft = "Tesla"
        if a["name"] == "Laika":                            # she isn't, any more
            continue
        country = (a.get("nationality") or [{}])[0]
        days = re.match(r"P(?:(\d+)D)?", a.get("time_in_space") or "P")
        out.append((dict(name=a["name"], craft=craft, came_on=re.sub(r"\s*\(.*?\)", "", came), since=unix(trip["net"]), country=country.get("alpha_2_code") or "", nationality=country.get("nationality_name") or "",
                         agency=(a["agency"] or {}).get("abbrev") or "", age=a.get("age"), flights=a.get("flights_count") or 1, spacewalks=a.get("spacewalks_count") or 0, days_ever=int(days[1] or 0),
                         about=re.sub(r"\s+", " ", a.get("bio") or "").strip()[:1500], picture=None), (a.get("image") or {}).get("thumbnail_url")))
    order = {"ISS": 0, "Tiangong": 1, "": 2, "Tesla": 3}
    return sorted(out, key=lambda x: (order[x[0]["craft"]], x[0]["since"], x[0]["name"]))


class Astronauts(Feed):
    """Everybody in space. open-notify.org has a list, too, but it stopped in 2024."""
    name, title, source = "astronauts", "People in space", "The Space Devs"
    every, keep = 12 * 3600, 4 * 86400

    def fetch(self, store, when=None):
        found = crew(net.get_json(PEOPLE, 60)["results"])
        for person, address in found:
            if not address:
                continue
            name = f"pictures/astronauts/{hashlib.sha1(address.encode()).hexdigest()[:12]}"
            kept = next((name + end for end in (".jpg", ".png") if store.has_picture(name + end)), None)
            try:
                if not kept:
                    body = net.get(address)
                    end = ".jpg" if body[:2] == b"\xff\xd8" else ".png" if body.startswith(b"\x89PNG") else None
                    kept = end and store.picture(name + end, body)
            except OSError as e:                            # nice to have
                print("astronauts: no picture,", net.clean(e), flush=True)
            person["picture"] = kept
        return dict(people=[p for p, _ in found])

    def empty(self, data):
        return not data["people"]


def dishes(xml):
    """[dict(dish, site, craft, code, up, down, band, rate_bps, round_trip_s, km)] for each spacecraft a dish has a live signal with."""
    out, site = [], ""
    for e in ET.fromstring(xml):
        if e.tag == "station":
            site = SITES.get(e.get("name"), e.get("friendlyName", ""))
        if e.tag != "dish":
            continue
        far = {t.get("name"): t for t in e.iter("target")}
        found = {}
        for s in [*e.iter("upSignal"), *e.iter("downSignal")]:
            code = s.get("spacecraft")
            if s.get("active") != "true" or code in (None, "", "DSN", "DSS"):
                continue
            t = far.get(code)
            number = lambda name: float(t.get(name)) if t is not None and float(t.get(name) or -1) > 0 else None
            c = found.setdefault(code, dict(dish=e.get("name"), site=site, craft=CRAFT.get(code, code), code=code, up=False, down=False, band="",
                                            rate_bps=0, round_trip_s=number("rtlt"), km=number("downlegRange") or number("uplegRange"),
                                            azimuth_deg=float(e.get("azimuthAngle") or 0), elevation_deg=float(e.get("elevationAngle") or 0)))
            c["up" if s.tag == "upSignal" else "down"] = True
            c["band"] = s.get("band") or c["band"]
            if s.tag == "downSignal":
                c["rate_bps"] = max(c["rate_bps"], round(float(s.get("dataRate") or 0)))
        out += found.values()
    return out


class DSN(Feed):
    name, title, source = "deep_space_network", "Deep Space Network", "NASA"
    every, keep = 120, 1200

    def fetch(self, store, when=None):
        return dict(contacts=dishes(net.get(DISHES)))

    def empty(self, data):
        return not data["contacts"]


class Asteroids(Feed):
    name, title, source = "asteroids", "Asteroids coming close this week", "NASA JPL"
    every, keep = 6 * 3600, 24 * 3600

    def fetch(self, store, when=None):
        r, out = net.get_json(ROCKS), []
        for row in r.get("data") or []:
            a = dict(zip(r["fields"], row))
            km = float(a["dist"]) * AU_KM
            out.append(dict(name=a["des"], time=round((float(a["jd"]) - 2440587.5) * 86400), miles=round(km / MILE_KM), moon_distances=round(km / MOON_KM, 2),
                            feet_across=round(3551930 * 10 ** (-float(a["h"]) / 5) * 3.28084) if a.get("h") else None, mph=round(float(a["v_rel"]) * 3600 / MILE_KM)))
        return dict(asteroids=out)

    def empty(self, data):
        return not data["asteroids"]


class Fireballs(Feed):
    """Big meteors blowing up in the air, seen by spy satellites."""
    name, title, source = "fireballs", "Fireballs", "NASA JPL"
    every, keep = 6 * 3600, 48 * 3600

    def fetch(self, store, when=None):
        r, out = net.get_json(FIREBALLS), []
        for row in r.get("data") or []:
            a = dict(zip(r["fields"], row))
            out.append(dict(time=unix(a["date"]), kilotons=float(a["impact-e"]), lat=float(a["lat"]) * (-1 if a["lat-dir"] == "S" else 1),
                            lon=float(a["lon"]) * (-1 if a["lon-dir"] == "W" else 1), altitude_mi=round(float(a["alt"]) / MILE_KM) if a.get("alt") else None))
        return dict(fireballs=out)


class Aurora(Feed):
    """Kp, how stirred up the Earth's magnetic field is, 0 to 9. New York might see northern lights from about 7."""
    name, title, source = "aurora", "Northern lights", "NOAA Space Weather Prediction Center"
    every, keep = 1800, 6 * 3600

    def fetch(self, store, when=None):
        rows = net.get_json(KP)
        if isinstance(rows[0], list):                       # it used to be a table with a header row
            rows = [dict(zip(rows[0], r)) for r in rows[1:]]
        past = [dict(time=unix(r["time_tag"]), kp=float(r["Kp"])) for r in rows]
        return dict(as_of=past[-1]["time"], kp=past[-1]["kp"], past=past, new_york_from=7)


class Voyagers(Feed):
    name, title, source = "voyagers", "The Voyagers", "NASA JPL Horizons"
    every, keep = 12 * 3600, 4 * 86400

    def fetch(self, store, when=None):
        day = dt.datetime.now(dt.timezone.utc).date()
        out = []
        for name, code, left in (("Voyager 1", -31, "1977-09-05"), ("Voyager 2", -32, "1977-08-20")):
            text = net.get(FAR.format(code, day, day + dt.timedelta(days=1)), 40).decode()
            rows = [[float(v) for v in line.split(",")[3:6]] for line in re.search(r"\$\$SOE\n(.*?)\$\$EOE", text, re.S)[1].strip().splitlines()]
            (au, speed, light), (later, *_) = rows[:2]
            out.append(dict(name=name, launched=left, au=au, light_s=round(light * 60), miles=round(au * AU_KM / MILE_KM),
                            miles_a_second=round((later - au) * AU_KM / MILE_KM / 86400, 3)))          # away from Earth, which moves too
        return dict(as_of=dt.datetime.combine(day, dt.time(), dt.timezone.utc).timestamp(), craft=out)


FEEDS = [ISS(), Astronauts(), Launches(), DSN(), Asteroids(), Fireballs(), Aurora(), Voyagers()]
