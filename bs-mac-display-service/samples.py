"""Made-up answers, in the data service's own format, for --sample and for when there's nothing real.

Most are real answers from December 24, 2026, in data/samples.json, with their times moved to now."""
import copy
import datetime as dt
import functools
import json
import os
import time

import numpy as np

from screen import DATA

_SKY = ("DAL2140 -73.936 40.706 1225 205 32 -960|SWA2570 -73.977 40.887 9975 265 262 2945|UAL1673 -74.183 40.64 1650 185 206 1800|"
        "EDV5044 -73.884 40.560 1650 207 5 0|JBU1044 -74.164 40.938 2600 237 120 0|THY6013 -73.705 40.479 1625 210 267 0|"
        "N5382F -73.605 40.693 5650 133 220 0|RPA4565 -73.776 40.762 3775 253 20 2560|FDX3622 -74.497 40.505 5625 254 314 0|"
        "N207MH -74.018 40.719 900 90 10 0")


def moon():
    return dict(phase="Waxing Gibbous", lit=.854, elongation_deg=135, next_full=int(time.time()) + 4 * 86400)


def plane():
    return dict(plane=dict(flight="AAL1389", airline="American", type="Airbus A321", altitude_ft=2400,
                           origin=dict(code="MIA", city="Miami")))


def message():
    now = int(time.time())
    one = lambda n, ago, text, **k: dict(dict(id=f"sample{n}", title="", text=text, priority=3, sent=now - ago, until=now - ago + 86400, icon=None, font=None, click=None, picture=None), **k)
    return dict(urgent=None, latest=dict(title="", text="Dinner\u2019s ready", priority=3, sent=None, until=time.time() + 3600), notices=[
        one(1, 600, "Dinner\u2019s ready"), one(2, 5400, "The Computer History Museum has the source code of MacPaint.", title="Worth reading", click="https://computerhistory.org/blog/macpaint/"),
        one(3, 20000, "The cat is on the roof again", title="Clarus", icon="moof", priority=4, font="San Francisco")])


def iss_passes():
    now = int(time.time())
    one = lambda **k: dict(dict(starts=now + 7200, peaks=now + 7320, ends=now + 7500, degrees=62, from_deg=306, to_deg=128, top_deg=218), **k)
    return dict(places=[dict(name="New York", lat=40.7168, lon=-73.9861, passes=[one()]), dict(name="New Paltz", lat=41.7476, lon=-74.0868, passes=[one(degrees=70)])])


def countdowns():
    """All of them, one every nine days, and a birthday."""
    from printshop import CAKES, PICTURES
    pictures = [n for n in PICTURES if n not in CAKES]
    midnight, japan = dt.datetime.combine(dt.date.today(), dt.time()), pictures.index("Oshogatsu")
    out = []
    for n, name in enumerate(pictures):
        day = midnight + dt.timedelta(4 + 9 * n)
        out.append(dict(name=name, country="US" if n < japan else "JP", year=day.year, date=f"{day:%Y-%m-%d}", time=round(day.timestamp())))
    day += dt.timedelta(5)
    return dict(countdowns=out + [dict(name="Susan\u2019s Birthday", who="Susan", country="HOME", year=day.year, date=f"{day:%Y-%m-%d}", time=round(day.timestamp()))])


def history():
    return dict(date=f"{dt.date.today():%Y-%m-%d}", stories=[dict(
        year=1984, title="Macintosh", picture=None,
        text="Apple introduced the Macintosh, a small beige computer with a mouse, on January 24.")])


def traffic():
    out = []
    for row in _SKY.split("|"):
        name, *n = row.split()
        lon, lat, alt, knots, track, climb = map(float, n)
        private = name[1].isdigit()
        out.append(dict(id=f"{len(out):06x}", name=name, lon=lon, lat=lat, altitude_ft=alt, speed_kt=knots, track_deg=track, climb_fpm=climb,
                        squawk="1200" if private else "", age_s=0, airline="" if private else "An airline", type_code="",
                        route=[dict(code="LGA", city="New York", lat=40.777, lon=-73.873), dict(code="ATL", city="Atlanta", lat=33.637, lon=-84.428)] if name == "DAL2140" else None))
    return dict(planes=out)


def tracker():
    now = int(time.time())
    jfk = dict(code="JFK", city="New York", lat=40.64, lon=-73.779, utc_offset_s=-18000)
    ewr, hnd, lhr = dict(code="EWR", city="Newark", lat=40.693, lon=-74.169, utc_offset_s=-18000), dict(code="HND", city="Tokyo", lat=35.552, lon=139.78, utc_offset_s=32400), \
        dict(code="LHR", city="London", lat=51.471, lon=-.462, utc_offset_s=0)
    one = lambda **k: dict(dict(airline="United", state="waiting", starts=now, departs=None, departs_how=None, arrives=None, arrives_how=None, plane=None, path=[], trouble=None, elsewhere=False,
                                diverted=False, gate=None, runway=None), **k)
    return dict(flights=[
        one(id="sample1", date=f"{dt.date.today()}", flight="BA 178", callsign="BAW178", airline="British Airways", note="Tea Time", state="air", departs=now - 10800, departs_how="seen", arrives=now + 12300, arrives_how="plane",
            plane=dict(id="4005c0", tail="G-VIIH", type="Boeing 777-200", lat=49.1, lon=-48.2, altitude_ft=37000, speed_kt=512, track_deg=78, climb_fpm=0, squawk="5170", seen=now - 20),
            path=[[now - 10500, 41.1, -72.9, 9000], [now - 8000, 43.4, -66.1, 33000], [now - 4800, 46.9, -57.2, 37000]], gate="B44", runway="27L", **{"from": jfk, "to": lhr}),
        one(id="sample2", date=f"{dt.date.today() + dt.timedelta(12)}", flight="UA 131", callsign="UAL131", note="Bee Return", departs=now + 12 * 86400 + 5025, departs_how="usual", arrives=now + 12 * 86400 + 5025 + 49500,
            arrives_how="usual", **{"from": ewr, "to": hnd})])


def tickets():
    """One that won a little, one that didn't, and one that still might."""
    now, today = int(time.time()), dt.date.today()
    date = lambda n: f"{today + dt.timedelta(n)}"
    one = lambda **k: dict(dict(last=k["first"], time=None, note="", power_play=False, sent=now, called="", results=[], left=0, next=None, won=False), **k)
    lose = lambda *hits, bonus=False: dict(hits=[bool(h) for h in hits], bonus=bonus, prize=None)
    return dict(tickets=[
        one(id="sample1", game="powerball", name="Powerball", called="Powerball", first=date(-1), won=True, plays=[dict(numbers=[4, 8, 15, 16, 23], bonus=12), dict(numbers=[7, 19, 28, 41, 66], bonus=3)],
            results=[dict(date=date(-1), time="", numbers=[8, 15, 23, 40, 61], bonus=12, won=True, found=now, plays=[
                dict(hits=[False, True, True, False, True], bonus=True, prize=dict(words="3 of 5 and the Powerball", amount=100, say="$100", level=2)), lose(0, 0, 0, 0, 0)])]),
        one(id="sample2", game="mega_millions", name="Mega Millions", called="Mega Ball", first=date(2), note="Office pool", left=1, next=dict(date=date(2), time="", at=now + 2 * 86400),
            plays=[dict(numbers=[3, 11, 29, 45, 68], bonus=9), dict(numbers=[12, 24, 36, 48, 60], bonus=1), dict(numbers=[1, 2, 3, 5, 8], bonus=13), dict(numbers=[17, 22, 31, 54, 70], bonus=24)]),
        one(id="sample3", game="win_4", name="Win 4", first=date(0), time="both", left=1, plays=[dict(numbers=[0, 4, 2, 7], type="box", bet=.5)], next=dict(date=date(0), time="evening", at=now + 3600),
            results=[dict(date=date(0), time="midday", numbers=[9, 9, 1, 3], bonus=None, won=False, found=now, plays=[lose(0, 0, 0, 0)])])])


def messages():
    """What a plane might say. Not a feed: it's only asked for when somebody picks one."""
    now = int(time.time())
    return [dict(time=now - 5400, kind="takeoff"), dict(time=now - 4800, kind="clearance", text="CLIMB TO AND MAINTAIN FL310"),
            dict(time=now - 2400, kind="chat", text="HOW IS THE RIDE AT FL310"), dict(time=now - 1500, kind="wind", altitude_ft=31000, wind_kt=161, temp_c=-46),
            dict(time=now - 900, kind="gate", gate=""), dict(time=now - 300, kind="arrival", at=now + 600, runway="22")]


def flying():
    """Two weeks of ordinary days, and then the jets start to leave."""
    now = int(time.time()) // 3600
    t = np.arange(now - 335, now + 1)
    wave, noise = 1 + .62 * np.sin(((t - 5) % 24 - 9) / 24 * 2 * np.pi), np.random.default_rng(5).normal(1, .04, len(t))
    surge = 1 + .32 * np.clip((t - t[-1] + 30) / 24, 0, 1)
    out, hours = dict(everyone=11800, history_days=420, history_wanted=420), dict(start=int(t[0]) * 3600, step=3600)
    for kind, size, up in (("business", 900, surge), ("military", 290, 1), ("unlisted", 600, surge ** .7), ("command", 2, 1), ("tankers", 9, 1), ("watchers", 14, 1)):
        want = size * wave
        got = want * noise * up
        hours[kind], hours[kind + "_usual"] = [round(v) for v in got.tolist()], [round(v) for v in want.tolist()]
        over = hours[kind][-1] - hours[kind + "_usual"][-1]
        out[kind] = dict(now=hours[kind][-1], usual=hours[kind + "_usual"][-1], over=over, level=1 + min(max(int(over / 80), 0), 3), quiet=1, record=340)
    few = [dict(kind=k, type=n, lat=a, lon=b) for k, n, a, b in (
        ("command", "E-6B", 36.1, -99.2), ("command", "E-6B", 31.4, -70.8), ("command", "E-4B", 41.3, -96.1), ("tankers", "KC-135", 38.2, -95.4), ("tankers", "KC-135", 35.9, -84.1), ("tankers", "KC-46", 43.1, -58.2),
        ("tankers", "KC-135", 51.8, -1.2), ("tankers", "KC-135", 26.2, 52.4), ("watchers", "RC-135", 54.6, 19.2), ("watchers", "P-8", 38.1, 14.2), ("watchers", "P-8", 21.4, 121.3), ("watchers", "RQ-4", 43.4, 31.0))]
    for kind in ("command", "tankers", "watchers"):
        many = sum(p["kind"] == kind for p in few)
        out[kind].update(now=many, usual=1.4 if kind == "command" else many + 2, over=round(many - 1.4, 1) if kind == "command" else -2)
    places = [[42.5, -72.5, 38], [37.5, -77.5, 24], [32.5, -82.5, 21], [27.5, -82.5, 33], [32.5, -97.5, 22], [37.5, -87.5, 14], [42.5, -87.5, 16], [37.5, -107.5, 12], [37.5, -122.5, 15],
              [32.5, -117.5, 19], [47.5, -122.5, 4], [47.5, 2.5, 13], [52.5, -2.5, 11], [47.5, 7.5, 14], [42.5, 12.5, 5], [27.5, 52.5, 6], [-22.5, -47.5, 7], [22.5, 112.5, 3], [32.5, 137.5, 2], [-32.5, 147.5, 3], [52.5, -32.5, 2], [47.5, -47.5, 1]]
    return dict(out, as_of=now * 3600 + 1800, places=places, few=few, hours=hours, days=dict(start=int(t[0]) * 3600, step=86400))


def carriers():
    now = int(time.time())
    rows = ((71, "Roosevelt", 16, 63, "Arabian Sea", "Andaman Sea"), (77, "Bush", 35, 18, "Mediterranean Sea", "Western Atlantic"), (73, "Washington", 35.29, 139.67, "Yokosuka", "South China Sea"), (68, "Nimitz", 36.95, -76.33, "Norfolk", None))
    return dict(as_of=now - 3 * 86400, carriers=[dict(number=n, name=name, lat=a, lon=b, where=at, in_port=n in (73, 68), seen=now - 3 * 86400, was=was, moved=was and now - 10 * 86400) for n, name, a, b, at, was in rows])


def defcon():
    now = int(time.time())
    return dict(level=4, updated=now - 3600, why=None, headlines=[dict(time=now - 7200, title="Ministry of Defense: seven aircraft and eight ships seen near the strait")])


def flashpoints():
    now = int(time.time())
    return dict(spots=[dict(place=place, lat=lat, lon=lon, title=title, words="", paper=paper, papers=papers, worth=8 - k, time=now - hours * 3600) for k, (place, lat, lon, title, paper, papers, hours) in enumerate((
        ("Finland", 61.5, 27.5, "Finland investigates suspected airspace violation on Christmas evening", "BBC", 4, 2),
        ("Cuba", 21.8, -79, "US warship seen near Cuba", "Al Jazeera", 5, 7),
        ("East China Sea", 28, 125, "Chinese carrier Liaoning wraps record-breaking patrol", "USNI News", 1, 60)))])


def service():
    now = int(time.time())
    return dict(others=["A", "C", "Q"], alerts=[
        dict(lines=["F"], kind="Delays", planned=False, now=True, here=True, begins=now - 900, ends=None, when=None, title="[F] trains are running with delays in both directions",
             words="We're moving a train that has a problem with its brakes at 34 St-Herald Sq.\n\nFor service between Brooklyn and Manhattan, take the [A] or [C] instead."),
        dict(lines=["F"], kind="Stops Skipped", planned=True, now=False, here=False, begins=now + 3 * 86400, ends=now + 5 * 86400, when="Dec 29 - 31, Tue to Thu, 9:15 AM to 3:30 PM",
             title="In Brooklyn, Manhattan-bound [F] skips Avenue P, Avenue N, Bay Pkwy and Avenue I", words="For service to these stations, take the [F] to 18 Av and transfer to a Coney Island-bound [F].")])


def early_warning():
    return dict(latest=None)


def airport_delays():
    return dict(airports=[dict(code="LGA", kind="ground_stop", until="5:15 pm EST", reason="Thunderstorms"),
                          dict(code="EWR", kind="late", direction="departure", least_min=16, most_min=30, reason="Low ceilings")])


def city_day():
    """A week with a holiday in it, two days from now."""
    say = lambda status, words, why="": dict(status=status, words=words, why=why)
    out = []
    for n in range(7):
        day, off = dt.date.today() + dt.timedelta(n), n == 2
        sunday, weekend = day.weekday() == 6, day.weekday() > 4
        out.append(dict(date=day.isoformat(),
                        parking=say("SUSPENDED", "Alternate side parking is suspended. Meters are in effect.", "Founders\u2019 Day") if off else
                        say("NOT IN EFFECT", "Alternate side parking and meters are not in effect on Sundays.") if sunday else say("IN EFFECT", "Alternate side parking and meters are in effect."),
                        trash=say("SUSPENDED", "Trash, recycling, and compost collections are suspended.", "Founders\u2019 Day") if off else
                        say("NOT IN EFFECT", "There are no collections on Sundays.") if sunday else say("ON SCHEDULE", "Trash, recycling, and compost collections are on schedule."),
                        schools=say("CLOSED", "Public schools are closed.", "Founders\u2019 Day") if off else say("NOT IN SESSION", "Public schools are not in session on weekends.") if weekend else say("OPEN", "Public schools are open.")))
    return dict(days=out)


def corner():
    """Who turns where they mustn't at Clinton & Grand. As it was on December 26, 2026, more or less."""
    now = int(time.time()) // 3600 * 3600
    illegal = [22, 12, 21, 16, 31, 10, 10, 6, 12, 4, 5, 14, 30, 16, 9, 8, 11, 7, 12, 10, 9, 8, 6, 2]
    cars = [587, 590, 531, 533, 484, 327, 275, 180, 123, 128, 136, 205, 360, 379, 420, 560, 610, 640, 690, 760, 812, 700, 640, 238]
    week = [[max(round(18 + 14 * np.sin((h - 9) / 24 * 2 * np.pi) + 9 * ((h * 7 + d * 5) % 11) / 11 + 20 * (d == 4 and 14 < h < 19)), 0) for h in range(24)] for d in range(7)]
    return dict(vehicles=sum(cars), illegal=sum(illegal), hours=[dict(time=now - (23 - k) * 3600, vehicles=c, illegal=n) for k, (c, n) in enumerate(zip(cars, illegal))],
                month=dict(vehicles=280748, illegal=9626, turns=dict(right=8724, left=901, u=1)), week=week, week_days=28)


def cameras():
    """Traffic cameras along the avenues and the highways, more of them in Manhattan, as there really are. The corners are made up."""
    with np.load(os.path.join(DATA, "city.npz")) as z:
        west, north, east_m, south_m = z["corner"]
        spots = z["streets"][z["streets_at"][:-1][z["rank"] > 1]].astype(float)
    rng = np.random.default_rng(970)
    lon, lat = west + spots[:, 0] / east_m, north - spots[:, 1] / south_m
    odds = np.where((abs(lat - 40.755) < .05) & (abs(lon + 73.98) < .03), 6, 1.)
    some = np.sort(rng.choice(len(spots), 900, False, odds / odds.sum()))
    streets, avenues = ("Canal St", "14 St", "23 ST", "42 St", "Delancey St", "125 St", "Fulton St", "Atlantic Ave"), ("1 Ave", "Broadway", "3 Ave", "Queens Blvd", "FDR Dr", "Flatbush Ave", "Hylan Blvd")
    return dict(cameras=[dict(id=f"{n:08x}-0000-4000-8000-000000000000", name=f"{avenues[n % 7]} @ {streets[n * 5 % 8]}", lat=round(float(lat[k]), 6), lon=round(float(lon[k]), 6), borough="") for n, k in enumerate(some)])


def surplus():
    """What the government might be selling this week."""
    today = dt.date.today()
    day = lambda n: (today + dt.timedelta(n)).isoformat()
    rows = [("C-146A (Dornier 328-100) Aircraft, Serial number: 3104", 500100, 2, "Crestview", "FL", "Department of Defense", 1, ("Twin engine turboprop, white with blue stripes.", "The engines run.")),
            ("(5) IBM Wheelwriter 6 Series II typewriters", 0, 0, "San Francisco", "CA", "District Courts of the United States", 3, ("Five typewriters, used. Ribbons are not included.",)),
            ("SUZUKI DIGITAL PIANO", 25, 1, "WILMINGTON", "DE", "Department of Medicine and Surgery", 0, ("One digital piano with its bench. Two of the keys stick.",)),
            ("Lot of multiple religious Items", 0, 0, "Brooklyn", "NY", "Bureau of Prisons", 5, ("Four boxes.",)), ("1984 GMC Semi Truck", 0, 0, "Tulelake", "CA", "Fish and Wildlife Service", 20, ("Working condition unknown. The driver seat is missing. Rodent infestation is present.", *["It sat for twenty years."] * 12)),
            ("Old Town Discovery 158 canoe", 110, 4, "Newark", "NJ", "National Park Service", 6, ("Green. It floats.",)), ("URINE ANALYSER UNITS", 0, 0, "Dallas", "TX", "Department of Medicine and Surgery", 2, ()),
            ("24 Foot Rigid Inflatable boat, Hull no: 24RX9629", 13100, 7, "San Diego", "CA", "Department of the Navy", 1, ("Gray.",)), ("2016 DODGE CHARGER - HAIL DAMAGE", 900, 3, "ROCKMART", "GA", "Drug Enforcement Administration", 4, ("Hail damage on hood, roof and trunk.",)),
            ("53 HP ProDesk 600 Mini Computers", 7503, 9, "Sioux Falls", "SD", "Social Security Administration", 1, ("They were working when removed.",)), ("Office Hutch", 5, 1, "VANCOUVER", "WA", "Western Area Power Administration", 2, ("Oak.",)),
            ("DENTAL CHAIR", 56005, 12, "Albany", "NY", "Department of Medicine and Surgery", 0, ("Reclines.",))]
    return dict(lots=[dict(id=f"99QSCI270{n:02d}001", name=name, bid=float(bid), bidders=many, open=n % 5 != 3, starts=day(-7 if n % 5 != 3 else 2), ends=day(ends + 7 * (n % 5 == 3)), city=city, state=state, agency=agency, about=list(about), picture=n != 6)
                      for n, (name, bid, many, city, state, agency, ends, about) in enumerate(rows)])


def street_closures():
    """A week of them, with dates that keep up."""
    say = lambda n: f"{dt.date.today() + dt.timedelta(n):%A %B %-d, %Y}"
    rows = (("Manhattan", "The Founders\u2019 Day Parade", f"The following streets will be closed {say(3)}.\nLocation(s):\n- Area bounded by West 34th Street, West 59th Street, 6th Avenue and 8th Avenue", True, 3, 3),
            ("Manhattan", "Southbound Henry Hudson Parkway (HHP) to West 79th Street and Riverside Drive", f"The exit will be closed Monday nights to Friday mornings from 10pm to 5am until {say(60)}.", False, 60, 60),
            ("Bronx/Manhattan", "Broadway Bridge over the Harlem River", f"As of {say(-12)}, through {say(13)}, the Bronx-bund right travel lane will be closed from 7am to 3pm.", False, -12, 13),
            ("Bronx", "Hutchinson River Parkway Bridge over the Hutchinson River", f"As of {say(-12)}, through {say(4)}, a full bridge closure will take place in either direction (not at the same time) weeknights from 12:01am to 5am.", False, -12, 4),
            ("Brooklyn", "Brooklyn Queens Expressway", f"One lane of the Staten Island-bound BQE will be closed from 1am to 5am until {say(5)}.", False, 5, 5))
    return dict(closures=[dict(area=a, place=p, words=w, event=e, starts=str(dt.date.today() + dt.timedelta(m)), ends=str(dt.date.today() + dt.timedelta(n))) for a, p, w, e, m, n in rows])


def sp500():
    rng = np.random.default_rng(500)
    opens = dt.datetime.now().astimezone().replace(hour=9, minute=30, second=0, microsecond=0)
    at = int(opens.timestamp())

    def walk(n, size, step, first):
        w = np.cumsum(rng.normal(.04, 1, n)) * size
        prices = [float(v) for v in 5000 + w - w[-1]]
        return dict(time=[first + step * k for k in range(n)], close=prices, low=prices, high=prices)
    year, day = walk(365, 45, 86400, at - 364 * 86400), walk(60, 5, 300, at)
    decade = walk(522, 60, 7 * 86400, at - 521 * 7 * 86400)
    return dict(as_of=day["time"][-1], price=5000., previous_close=4980., timezone=None, opens=at, closes=at + 23400, day=day, year=year, decade=decade)


def _money(name, price, size):
    def make():
        d = sp500()
        at = price / d["price"]
        for k in ("day", "year", "decade"):
            d[k] = dict(d[k], **{n: [v * at for v in d[k][n]] for n in ("close", "low", "high")})
        return dict(d, price=price, previous_close=price * (1 - size))
    make.__name__ = name
    return make


@functools.lru_cache(None)
def _captured():
    with open(os.path.join(DATA, "samples.json")) as f:
        return json.load(f)


def _again(name):
    def make():
        late = int(time.time()) - _captured()["captured"]
        if name in ("events", "parade_routes"):
            late = late // 86400 * 86400                    # noon stays noon

        def move(v):
            if isinstance(v, dict):
                return {k: move(x) for k, x in v.items()}
            if isinstance(v, list):
                return [move(x) for x in v]
            return v + late if isinstance(v, (int, float)) and 1.6e9 < v < 2e9 else v
        found = move(copy.deepcopy(_captured()["feeds"][name]))
        if name == "weather_map":                           # always today's
            for n, day in enumerate(found["days"]):
                day["date"] = str(dt.date.today() + dt.timedelta(n))
        return found
    make.__name__ = name
    return make


def cat_facts():
    facts = ("A group of cats is a clowder. A group of kittens is a kindle.", None), ("A slow blink from a cat is a kind of smile. Blink back.", None), \
        ("The black-footed cat of Africa catches more than half of what it hunts. A tiger gets about one in ten.", None), \
        ("In 1887 Eadweard Muybridge took 24 pictures of a cat running. This is that cat.", "running"), ("Dogs have owners. Cats have staff.", None), \
        ("A cat that sits with its back to you trusts you. It isn\u2019t rude. It\u2019s a little rude.", "pair")
    pictures = dict(pair=("Two Cats", 1923), wedding=("The Wedding", 1914), acrobats=("The Acrobats", 1914))
    return dict(facts=[dict(words=w, picture=p) for w, p in facts], pictures={n: dict(title=t, year=y, who="", width=400, height=300, picture=f"sample/cat_{n}.jpg") for n, (t, y) in pictures.items()})


def watched():
    d = _money("apple", 343.76, .006)()
    return dict(stocks=[dict(d, id="AAPL", name="Apple", dollars=True)])


def yields():
    now, months = dt.date.today(), [1, 2, 3, 6, 12, 24, 36, 60, 84, 120, 240, 360]
    was = [5.4, 5.4, 5.4, 5.2, 4.9, 4.4, 4.2, 4., 4., 4., 4.3, 4.1]
    then = [4.3, 4.3, 4.2, 4.1, 4., 4., 4., 4.2, 4.4, 4.7, 5.1, 5.]
    return dict(months=months, days=[[f"{now - dt.timedelta(7 * (52 - k))}", [round(a + (b - a) * k / 52, 2) for a, b in zip(was, then)]] for k in range(53)])


def economy():
    now, day = dt.date.today(), 86400
    months = [((now.year * 12 + now.month - 2 - k) // 12, (now.year * 12 + now.month - 2 - k) % 12 + 1) for k in range(24, -1, -1)]
    some = lambda first, last: [[y, m, round(first + (last - first) * k / 24 + .2 * (k % 5 == 2), 1)] for k, (y, m) in enumerate(months)]
    at = lambda days: int((dt.datetime.combine(now, dt.time(8, 30)) + dt.timedelta(days)).timestamp())
    return dict(unemployment=some(4.6, 4.1), jobs=[[y, m, 150 - k * 3] for k, (y, m) in enumerate(months)], cpi=some(3.4, 2.7), core=some(3.8, 3.), ppi=some(1.2, 3.1), pce=some(2.7, 2.6),
                claims=[[f"{now - dt.timedelta(7 * (26 - k))}", 215000 + k * 500] for k in range(26)],
                coming=[dict(what=what, at=at(days), year=months[-1][0], month=months[-1][1]) for what, days in (("claims", 1), ("jobs", 6), ("cpi", 11), ("ppi", 12), ("claims", 8), ("pce", 30))])


ALL = {f.__name__: f for f in (cat_facts, cameras, surplus, corner, countdowns, moon, plane, message, iss_passes, history, traffic, tracker, tickets, flying, early_warning, carriers, defcon, flashpoints, service, airport_delays, city_day, street_closures, sp500, watched, yields, economy, _money("nasdaq", 25187.15, .006), _money("gold", 3646.7, -.008), _money("yen", 161.9, .001), _money("vix", 14.82, -.055), _money("bitcoin", 49534., .05),
                               *(_again(name) for name in _captured()["feeds"] if name != "countdowns"))}
