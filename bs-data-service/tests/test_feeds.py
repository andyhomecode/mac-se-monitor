"""How each feed reads its source's replies. No network."""
import datetime as dt
import json
import os
import struct
import sys
import tempfile
import unittest
from unittest import mock

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import flights
import gtfs
import net
import places
from feeds import (airport_delays, all_feeds, calendar, city, city_alerts, earth, faraway, harbor, history, inspections, message, moon, museum, old_paper, plane, quotes, radar, radar_japan,
                   reading, sea, sonos, space, sports, squawks, subway_map, sun, traffic, transit, water, weather, wisdom, zodiac)
from store import Store

UTC = dt.timezone.utc
KNOWN_SKY = {
    "2026-12-24": dict(sun=272.68, moon=98.95, mercury=268.01, venus=226.22, mars=158.72, jupiter=146.81, saturn=8.1, neptune=1.65, pluto=304.14),
    "1975-03-02": dict(sun=341.28, moon=222.53, mercury=314.36, venus=8.73, mars=299.45, jupiter=356.1, saturn=102.07, neptune=251.76, pluto=188.6)}


def pack(fields):
    """The other way around from gtfs.fields, for making up answers: {number: a value or a list of them}."""
    def number(n):
        out = b""
        while n > 127:
            out += bytes([n & 127 | 128])
            n >>= 7
        return out + bytes([n])
    out = b""
    for k, many in fields.items():
        for v in many if isinstance(many, list) else [many]:
            v = pack(v) if isinstance(v, dict) else v.encode() if isinstance(v, str) else v
            out += number(k << 3) + number(v) if isinstance(v, int) else number(k << 3 | 5) + struct.pack("<f", v) if isinstance(v, float) else number(k << 3 | 2) + number(len(v)) + v
    return out


class Transit(unittest.TestCase):
    def test_subway_trains(self):
        now = 1798140000
        trip = {1: "089450_G..S14R", 5: "G"}
        body = pack({2: [{1: "1", 3: {1: trip, 2: [{2: {2: now + 60}, 4: "F27S"}, {2: {2: now + 160}, 4: "G30S"}]}},
                         {1: "2", 4: {1: trip, 5: now - 40, 7: "F26S"}},
                         {1: "3", 3: {1: {1: "later", 5: "G"}, 2: [{2: {2: now + 5000}, 4: "F27S"}]}}, {1: "4", 4: {1: {1: "later", 5: "G"}, 5: now, 7: "F26S"}}]})
        self.assertEqual(subway_map.trains(body, now), [dict(id="089450_G..S14R", line="G", way="S", to="G30", last="F26", left=now - 40, stops=[["F27", now + 60], ["G30", now + 160]])])
        self.assertRaises(ValueError, gtfs.fields, body[:-3])

    def test_staten_island_ferry_by_the_timetable(self):
        noon = dt.datetime(2026, 12, 24, 12, 10, tzinfo=places.ZONE).timestamp()
        stops = [dict(stop_id="a", stop_name="St. George Ferry Terminal"), dict(stop_id="b", stop_name="Whitehall Ferry Terminal")]
        days = dict.fromkeys(harbor.DAYS[:5], "1") | dict.fromkeys(harbor.DAYS[5:], "0")
        table = ([], stops, [dict(days, service_id="week", start_date="20260101", end_date="20271231")], [dict(service_id="week", date="20261225", exception_type="2")],
                 [dict(trip_id="t", service_id="week", shape_id="s")],
                 [dict(trip_id="t", stop_sequence="1", stop_id="a", departure_time="12:00:00", arrival_time="12:00:00"), dict(trip_id="t", stop_sequence="2", stop_id="b", departure_time="12:25:00", arrival_time="12:25:00")],
                 [dict(shape_id="s", shape_pt_sequence="1", shape_pt_lat="40.64", shape_pt_lon="-74.07"), dict(shape_id="s", shape_pt_sequence="2", shape_pt_lat="40.70", shape_pt_lon="-74.01")])
        boat, = harbor.staten(table, noon)
        self.assertEqual((boat["to"], boat["live"]), ("Whitehall", False))
        self.assertAlmostEqual(boat["lat"], 40.664, places=2)
        self.assertTrue(8 < boat["speed_kt"] < 14 and 30 < boat["heading_deg"] < 50)
        self.assertEqual(harbor.staten(table, noon + 86400), [])                   # not on Christmas


class Sea(unittest.TestCase):
    def test_the_latest_of_each(self):
        found = sea.readings("""#YY  MM DD hh mm WDIR WSPD GST  WVHT   DPD   APD MWD   PRES  ATMP  WTMP  DEWP  VIS PTDY  TIDE
#yr  mo dy hr mn degT m/s  m/s     m   sec   sec degT   hPa  degC  degC  degC  nmi  hPa    ft
2026 12 24 19 40  MM   MM   MM    MM    MM    MM  MM     MM    MM  11.2    MM   MM   MM    MM
2026 12 24 19 10 160 11.0 16.0   5.7    12   8.2 159     MM    MM  11.0    MM   MM   MM    MM
2026 12 24 10 10 160 11.0 16.0   1.7     9   8.2 159     MM    MM  11.0    MM   MM   MM    MM
2026 12 24 09""")
        self.assertEqual((found["wave_m"], found["period_s"], found["water_c"], found["wind_mps"]), (5.7, 12, 11.2, 11))
        self.assertEqual(found["time"], dt.datetime(2026, 12, 24, 19, 10, tzinfo=UTC).timestamp())


class Inspected(unittest.TestCase):
    def test_a_visit_put_back_together(self):
        row = lambda **k: dict(dict(camis="1", dba="JOE'S  PIZZA & BAR", boro="Manhattan", building="7", street="CARMINE STREET", inspection_date="2026-12-15T00:00:00.000", score="31",
                                    action="Violations were cited in the following area(s).", inspection_type="Cycle Inspection / Initial Inspection", latitude="40.73", longitude="-74.0"), **k)
        found = inspections.cases([row(violation_code="10F", critical_flag="Not Critical"), row(violation_code="04L", critical_flag="Critical"),
                                   row(inspection_date="2026-11-01T00:00:00.000", score="5", grade="A"), row(camis="2", dba="SHUT", score="12", action="Establishment Closed by DOHMH."),
                                   row(camis="3", dba="AGAIN", score="9", grade="A", action="Establishment re-opened by DOHMH."), row(camis="4", dba="CLEAN", score="0", grade="A"),
                                   row(camis="5", dba="NOT YET", inspection_date="1900-01-01T00:00:00.000", score=None)])
        self.assertEqual([c["name"] for c in found], ["Shut", "Joe's Pizza & Bar", "Again", "Clean"])
        joe = found[1]
        self.assertEqual((joe["score"], joe["grade"], [v["code"] for v in joe["violations"]]), (31, None, ["04L", "10F"]))       # the city hasn't graded it, so neither do we
        self.assertEqual([c["closed"] for c in found], [True, False, False, False])


class Museum(unittest.TestCase):
    def test_only_whats_free_to_show(self):
        o = dict(isPublicDomain=True, primaryImageSmall="https://x/y 1.jpg", classification="Prints", title=" The Wave ", objectID=1)
        self.assertEqual(museum.label(o)["title"], "The Wave")
        self.assertIsNone(museum.label(dict(o, isPublicDomain=False)))
        self.assertIsNone(museum.label(dict(o, classification="Coins")))


class OldPaper(unittest.TestCase):
    def test_a_hundred_years_before(self):
        self.assertEqual(old_paper.then(dt.date(2026, 12, 24)), dt.date(1926, 12, 24))
        self.assertEqual(old_paper.then(dt.date(2028, 2, 29)), dt.date(1928, 2, 29))
        self.assertEqual(old_paper.then(dt.date(2000, 2, 29)), dt.date(1900, 2, 28))

    def test_headlines_by_their_size(self):
        line = lambda x, y, h, words: f'<TextLine HPOS="{x}" VPOS="{y}" WIDTH="2200" HEIGHT="{h}">' + "".join(f'<String HEIGHT="{h}" CONTENT="{w}"/>' for w in words.split()) + "</TextLine>"
        found = old_paper.headlines('<alto xmlns="http://x"><Page WIDTH="20000" HEIGHT="27000">' + line(600, 3000, 450, "HONDURAN VESSEL") + line(620, 3580, 450, "SEIZED IN BAY")
                                    + line(3000, 3010, 300, "Rainy Christmas Is Forecast") + line(3000, 6000, 90, "The text of the story itself") + line(3000, 9000, 460, "~|_ ]]&lt;&lt; x") + "</Page></alto>")
        self.assertEqual([h["text"] for h in found], ["HONDURAN VESSEL SEIZED IN BAY", "Rainy Christmas Is Forecast"])
        self.assertEqual((found[0]["x"], found[0]["y"]), (.03, .1111))
        self.assertAlmostEqual(found[0]["h"], 1030 / 27000, places=3)


class Moon(unittest.TestCase):
    def test_known_full_and_new_moons(self):                # from the almanac
        full = dt.datetime(2026, 1, 3, 10, 3, tzinfo=UTC).timestamp()
        self.assertEqual(moon.phase(moon.elongation(full)), "Full Moon")
        self.assertAlmostEqual(moon.next_time(180, full - 5 * 86400), full, delta=2 * 3600)
        new = dt.datetime(2026, 1, 18, 19, 52, tzinfo=UTC).timestamp()
        self.assertEqual(moon.phase(moon.elongation(new)), "New Moon")
        self.assertAlmostEqual(moon.next_time(0, full), new, delta=2 * 3600)


class Message(unittest.TestCase):
    def lines(self, *events):
        return "\n".join(json.dumps(dict(dict(event="message", message="hi", time=1000), **e)) for e in events)

    def test_latest_wins(self):
        got = message.pick(self.lines(dict(id="a", message="old"), dict(id="b", message=" new\nline ", time=2000)))
        self.assertEqual((got["latest"]["text"], got["latest"]["until"], got["urgent"]), ("new line", 2000 + 43200, None))

    def test_urgent_isnt_hidden_by_a_newer_one(self):
        got = message.pick(self.lines(dict(id="a", priority=5, message="fire"), dict(id="b", message="lunch")))
        self.assertEqual((got["urgent"]["text"], got["latest"]["text"], got["urgent"]["until"]), ("fire", "lunch", 4600))

    def test_deleted(self):
        got = message.pick(self.lines(dict(id="a", message="old"), dict(id="b"), dict(id="c", sequence_id="b", event="message_delete")))
        self.assertEqual(got, dict(urgent=None, latest=None))

    def test_nothing(self):
        self.assertEqual(message.pick(""), dict(urgent=None, latest=None))

    def test_off_without_a_topic(self):
        with mock.patch.dict(os.environ, NTFY_TOPIC=""):
            self.assertTrue(message.Message().off())


class Plane(unittest.TestCase):
    def a(self, **k):
        return dict(dict(category="A3", alt_baro=2000, flight="AAL1 ", lat=40.7, lon=-73.9), **k)

    def test_picks_the_northernmost_airliner(self):
        got = plane.northernmost([self.a(lat=40.65), self.a(flight="DAL2"), self.a(lat=40.73, category="A1"),
                                  self.a(lat=40.73, alt_baro="ground"), self.a(lat=40.73, alt_baro=9000), self.a(lat=40.73, flight=" ")])
        self.assertEqual(got["flight"], "DAL2")

    def test_origin(self):
        stops = lambda *codes: [dict(code=c, city=c.lower()) for c in codes]
        self.assertEqual(plane.origin(stops("LGA", "MIA", "LGA")), (True, dict(code="MIA", city="mia")))
        self.assertEqual(plane.origin(stops("LAX", "JFK")), (False, None))
        self.assertEqual(plane.origin(stops("RIC", "DTW")), (True, None))
        self.assertEqual(plane.origin(None), (True, None))


class Delays(unittest.TestCase):
    NOW = dt.datetime(2026, 12, 24, 17, tzinfo=UTC)

    def read(self, kind, body):
        return airport_delays.read(f"<A><Delay_type><Name>{kind}</Name><L>{body}</L></Delay_type></A>", self.NOW)

    def test_kinds(self):
        self.assertEqual(self.read("Ground Stop Programs", "<P><ARPT>LGA</ARPT><Reason>WX:Thunderstorms</Reason><End_Time>5:15 pm EST</End_Time></P>"),
                         [dict(code="LGA", kind="ground_stop", until="5:15 pm EST", reason="Thunderstorms")])
        self.assertEqual(self.read("Ground Delay Programs", "<P><ARPT>JFK</ARPT><Reason>low ceilings</Reason><Avg>1 hour and 19 minutes</Avg></P>"),
                         [dict(code="JFK", kind="ground_delay", average_min=79, reason="Low ceilings")])
        late = self.read("General Arrival/Departure Delay Info", '<D><ARPT>EWR</ARPT><Reason>VOL</Reason><Arrival_Departure Type="Departure">'
                         "<Min>16 minutes</Min><Max>30 minutes</Max></Arrival_Departure></D>")
        self.assertEqual((late[0]["direction"], late[0]["least_min"], late[0]["most_min"]), ("departure", 16, 30))

    def test_closures(self):
        shut = lambda notam: bool(self.read("Airport Closures", f"<P><ARPT>TEB</ARPT><Reason>{notam}</Reason></P>"))
        self.assertTrue(shut("!TEB 12/001 TEB AD AP CLSD 2612241200-2612242000"))
        self.assertFalse(shut("!TEB 12/001 TEB AD AP CLSD 2612231200-2612232000"))
        self.assertFalse(shut("!TEB 12/001 TEB AD AP CLSD TO NON SKED TRANSIENT GA ACFT 2612241200-2612242000"))
        self.assertFalse(shut("!TEB 12/001 TEB AD AP CLSD DLY 0300-1000 2612011200-2612312000"))


class Traffic(unittest.TestCase):
    def a(self, **k):
        return dict(dict(hex="abc", flight="AAL1  ", lat=40.7, lon=-74.0, alt_baro=3000, gs=200.0, track=90, seen_pos=1), **k)

    def test_leaves_out_the_parked_and_the_lost(self):
        got = traffic.planes(dict(planes=[self.a(), self.a(alt_baro="ground"), self.a(seen_pos=100), self.a(gs=2), self.a(lat=50), self.a(lat=None)]))
        self.assertEqual([(p["name"], p["altitude_ft"], p["age_s"], p["squawk"]) for p in got], [("AAL1", 3000, 1, "")])

    def look(self, tracks, t, lat, lon, name="AAL1", ft=3000):
        return traffic.remember(tracks, [dict(id="x", name=name, lat=lat, lon=lon, altitude_ft=ft, age_s=0)], t)

    def test_paths_grow_but_straight_stretches_stay_short(self):
        tracks = {}
        for n in range(5):
            self.look(tracks, 1000 + 30 * n, 40.7, -74 + .01 * n)
        self.assertEqual([p[0] for p in tracks["x"]["path"]], [1000, 1120])
        for n in range(5):                                  # a left turn
            self.look(tracks, 1150 + 30 * n, 40.71 + .01 * n, -73.96)
        self.assertEqual([p[2] for p in tracks["x"]["path"]][-2:], [-73.96, -73.96])
        self.assertIn(1120, [p[0] for p in tracks["x"]["path"]])

    def test_a_new_flight_is_a_new_path_and_old_ones_go(self):
        tracks = self.look({}, 1000, 40.7, -74)
        self.look(tracks, 1030, 40.7, -73.9, name="AAL2")
        self.assertEqual((tracks["x"]["name"], len(tracks["x"]["path"]), len(tracks)), ("AAL2", 1, 2))
        self.look(tracks, 1030 + traffic.REMEMBER + 1, 40.7, -73.9, name="AAL2")
        self.assertEqual(len(tracks), 1)

    def test_squawks(self):
        got = squawks.near("7700", [dict(flight="UAL9 ", lat=40.9, lon=-74, alt_baro=9000), dict(lat=10, lon=10), dict(flight="X")])
        self.assertEqual([(p["flight"], p["kind"], p["miles"]) for p in got], [("UAL9", "emergency", 13)])


class Outdoors(unittest.TestCase):
    def test_weather_fills_in_from_the_report_before(self):
        v = lambda x: dict(value=x)
        r = lambda t, **k: dict(properties=dict(timestamp=t, textDescription="Rain", **k))
        got = weather.now(dict(features=[r("2026-12-24T16:33:00+00:00", temperature=v(None), windSpeed=v(16.0934)),
                                         r("2026-12-24T15:51:00+00:00", temperature=v(10), barometricPressure=v(101325)),
                                         r("2026-12-24T09:51:00+00:00", temperature=v(0), relativeHumidity=v(50))]))
        self.assertEqual((got["temperature_f"], got["wind_mph"], got["pressure_in"], got["humidity_pct"], got["feels_like_f"]), (50, 10, 29.92, None, 50))

    def test_serious(self):
        for severity, urgency, yes in (("Severe", "Expected", True), ("Moderate", "Immediate", True), ("Moderate", "Expected", False),
                                       ("Unknown", "Unknown", True), ("Extreme", "Past", False), ("Minor", "Immediate", False)):
            self.assertEqual(weather.serious(severity, urgency), yes, (severity, urgency))

    def test_city_alerts(self):
        cap = lambda who="English", head="Flooding", kind="Geo": (f'<alert xmlns="urn:x"><senderName>NYCEM [{who}]</senderName><sent>2026-12-24T12:00:00-05:00</sent>'
            f"<info><category>{kind}</category><urgency>Immediate</urgency><severity>Severe</severity><headline>Notify NYC - {head} (NYC)</headline></info></alert>")
        got = city_alerts.read(cap())
        self.assertEqual((got["headline"], got["serious"], got["sent"]), ("Flooding", True, 1798131600))
        self.assertIsNone(city_alerts.read(cap("Spanish")))
        self.assertFalse(city_alerts.read(cap(kind="Health"))["serious"])
        self.assertFalse(city_alerts.read(cap(head="Missing Vulnerable Adult Alert"))["serious"])
        item = lambda who, url: f'<item><title>x</title><author>NYCEM [{who}]</author><enclosure url="{url}"/></item>'
        ours = "https://feeds.everbridge.net/a"
        rss = f"<rss><channel>{item('Urdu', ours)}{item('English', ours)}{item('English', 'http://elsewhere/')}</channel></rss>"
        self.assertEqual(city_alerts.english(rss), [(ours, None)])

    def test_sun(self):                                     # the almanac says 7:18 and 4:33
        up, down = sun.rise_and_set(dt.date(2026, 12, 24))
        eastern = lambda t: dt.datetime.fromtimestamp(t, UTC) - dt.timedelta(hours=5)
        self.assertEqual((eastern(up).hour, eastern(down).hour), (7, 16))
        self.assertAlmostEqual(eastern(up).minute, 18, delta=1)
        self.assertAlmostEqual(eastern(down).minute, 33, delta=1)
        start = dt.datetime(2026, 12, 21, 20, 50, tzinfo=UTC).timestamp()
        self.assertAlmostEqual(sun.season_start(2026, 3), start, delta=900)
        self.assertEqual(sun.next_season(start + 3600)["name"], "Spring")
        self.assertEqual([sun.ko(dt.date(2026, m, d))["number"] for m, d in ((2, 4), (2, 3), (1, 1), (12, 31))], [1, 72, 66, 65])
        self.assertEqual((len(sun.KO), faraway.sky(2), faraway.sky(95)), (72, "Partly cloudy", "Thunderstorms"))

    def test_quakes(self):
        f = lambda mag, t: dict(properties=dict(mag=mag, time=t * 1000, place="p", tsunami=0), geometry=dict(coordinates=[139.7, 35.7, 16]))
        got = earth.quakes(dict(features=[f(4.5, 1), f(None, 9), f(5.55, 2)]), earth.KITA)
        self.assertEqual([(q["time"], q["depth_mi"], q["miles"]) for q in got], [(2, 10, 4), (1, 10, 4)])
        self.assertEqual([earth.category(k) for k in (50, 64, 96, 140)], [0, 1, 3, 5])

    def test_well_sorts_their_minimum_and_maximum(self):
        self.assertEqual(water.normal(dict(arithmetic_mean=24, minimum=28, maximum=22)), dict(mean=24, least=22, most=28))
        self.assertIsNone(water.normal({}))


class Space(unittest.TestCase):
    def test_dishes(self):
        got = space.dishes("""<dsn><station name="cdscc" friendlyName="Canberra"/><dish name="DSS43" azimuthAngle="10" elevationAngle="20">
            <upSignal active="false" spacecraft="MRO"/><downSignal active="true" dataRate="160" band="X" spacecraft="VGR2"/>
            <downSignal active="true" dataRate="0" band="S" spacecraft="VGR2"/><downSignal active="true" spacecraft="DSN"/>
            <target name="VGR2" uplegRange="2.1e10" downlegRange="-1" rtlt="145000"/></dish></dsn>""")
        self.assertEqual([(d["craft"], d["site"], d["rate_bps"], d["up"], d["down"], d["km"], d["round_trip_s"]) for d in got],
                         [("Voyager 2", "Canberra", 160, False, True, 2.1e10, 145000)])


class City(unittest.TestCase):
    def test_citi_bikes(self):
        ours = sorted(transit.STATIONS)
        at = lambda k, b, on=1: dict(station_id=k, num_bikes_available=b, num_ebikes_available=1, num_docks_available=5, is_renting=on)
        place = lambda k, name, lat: dict(station_id=k, name=name, lat=lat, lon=-74)
        status = dict(data=dict(stations=[at(ours[0], 4), at(ours[1], 3), at("far", 9), at("near", 8), at("shut", 7, 0), at("nameless", 1)]))
        places = dict(data=dict(stations=[place(ours[0], "Home", 40), place(ours[1], "Home", 40), place("far", "Far", 40.02), place("near", "Near", 40.01), place("shut", "Shut", 40)]))
        got = transit.bikes(status, places)
        self.assertEqual((got["bikes"], got["electric"], got["docks"], got["name"]), (7, 2, 10, "Home"))
        self.assertEqual([(s["name"], s["bikes"], s["miles"]) for s in got["nearby"]], [("Near", 8, .69), ("Far", 9, 1.38)])
        got = transit.bikes(status, dict(data=dict(stations=[])))
        self.assertEqual((got["bikes"], got["name"], got["nearby"]), (7, None, []))
        self.assertRaises(ValueError, transit.bikes, dict(data=dict(stations=[])), places)

    def test_trains_and_buses(self):
        t = lambda route, m: dict(route=route, time=f"2026-12-24T12:{m}:00-05:00")
        got = transit.trains(dict(data=[dict(N=[t("M", 10), t("F", 20)], S=[t("F", 15)])]))
        self.assertEqual([(x["way"], x["to"]) for x in got], [("downtown", "Coney Island"), ("uptown", "Jamaica")])
        visit = lambda **call: dict(MonitoredVehicleJourney=dict(PublishedLineName=["M9"], MonitoredCall=call))
        got = transit.buses(dict(Siri=dict(ServiceDelivery=dict(StopMonitoringDelivery=[dict(MonitoredStopVisit=[
            visit(AimedArrivalTime="2026-12-24T12:00:00-05:00"), visit(), visit(AimedArrivalTime="x", ExpectedArrivalTime="2026-12-24T12:05:00-05:00")])]))), "Q")
        self.assertEqual([(b["line"], b["live"]) for b in got], [("M9", False), ("M9", True)])

    def test_power_uses_only_the_last_minutes_and_skips_a_cut_line(self):
        t, mw = city.mix("ro,5\n12/24/2026 09:50:00,EST,Hydro,9\n12/24/2026 09:55:00,EST,Dual Fuel,10.4\n12/24/2026 09:55:00,EST,Natural Gas,5\n"
                         "12/24/2026 09:55:00,EST,Hydro,3\n")
        self.assertEqual((mw["gas_oil"], mw["hydro"], mw["wind"], t), (15, 3, 0, 1798124100))

    def test_games(self):
        side = lambda code, home, score=None: dict(team=dict(abbreviation=code, shortDisplayName=code), homeAway="home" if home else "away", score=score)
        reply = dict(team=dict(abbreviation="NY", nextEvent=[dict(id="1", date="2026-12-25T17:00Z", competitions=[dict(
            status=dict(type=dict(state="in", shortDetail="Q3 5:21")), competitors=[side("SA", False, "80"), side("NY", True, dict(displayValue="92"))])])]))
        g = sports.game("Knicks", "basketball", reply)
        self.assertEqual((g["state"], g["us"]["score"], g["them"]["score"], g["them"]["code"], g["us"]["home"]), ("on", 92, 80, "SA", True))
        self.assertIsNone(sports.game("Mets", "baseball", dict(team=dict(abbreviation="NYM", nextEvent=[]))))
        self.assertTrue(sports.news(g, 0))
        self.assertFalse(sports.news(dict(g, state="soon"), g["time"] - 5 * 86400))

    def _reply(self, plays, **more):
        sides = [dict(id="1", homeAway="home", team=dict(abbreviation="NY"), linescores=[dict(displayValue="30")]),
                 dict(id="2", homeAway="away", team=dict(abbreviation="SA"), linescores=[dict(displayValue="28")])]
        return dict(header=dict(competitions=[dict(status=dict(period=2, displayClock="9:00"), competitors=sides)]), plays=plays,
                    winprobability=[dict(homeWinPercentage=.6, tiePercentage=0)], **more)

    def _play(self, **more):
        return dict(dict(id="1", type=dict(text="Jump Shot"), text="Makes it", team=dict(id="1"), period=dict(number=2), homeScore=32, awayScore=28), **more)

    def test_watching_basketball(self):
        shot = self._play(shootingPlay=True, scoringPlay=True, scoreValue=2, coordinate=dict(x=25, y=10))
        nowhere = self._play(shootingPlay=True, coordinate=dict(x=-214748340, y=-214748365), text="Misses a free throw")
        got = sports.watch(dict(sport="basketball", us=dict(code="SA", home=False)), self._reply([shot, nowhere]))
        self.assertEqual((got["shots"], got["chance"], got["lines"]["us"], got["period"]), ([[25, 10, 2, False]], .4, ["28"], 2))
        self.assertEqual((got["plays"][0]["us"], got["plays"][0]["team"], len(got["big"])), (28, "them", 1))

    def test_watching_baseball(self):
        play = self._play(resultCount=dict(balls=3, strikes=2), outs=1, onSecond=dict(athlete=dict(id="7")), period=dict(number=2, type="Bottom"),
                          participants=[dict(athlete=dict(id="7"), type="batter")], hitCoordinate=dict(x=100, y=80))
        got = sports.watch(dict(sport="baseball", us=dict(code="NY", home=True)),
                           self._reply([play], rosters=[dict(roster=[dict(athlete=dict(id="7", shortName="F. Lindor", displayName="x"))])]))["plays"][0]
        self.assertEqual((got["balls"], got["strikes"], got["outs"], got["bases"], got["batter"], got["pitcher"], got["half"], got["hit"]),
                         (3, 2, 1, [False, True, False], "F. Lindor", None, "bottom", [100, 80]))

    def test_watching_football(self):
        play = self._play(end=dict(down=2, distance=9, yardsToEndzone=64, team=dict(id="2")))
        del play["team"]
        drive = dict(team=dict(id="2"), plays=[play])
        reply = self._reply(None, drives=dict(previous=[drive], current=drive))
        got = sports.watch(dict(sport="football", us=dict(code="NY", home=True)), reply)["plays"]
        self.assertEqual([(p["down"], p["to_go"], p["to_end_zone"], p["ball"], p["team"]) for p in got], [(2, 9, 64, "them", "them")])


class Reading(unittest.TestCase):
    def test_stories(self):
        item = lambda n, alt: f"""<item><title>One &amp;amp; {n}</title><description>Words.</description><pubDate>Thu, 24 Dec 2026 05:00:00 -0500</pubDate>
            <content:encoded><![CDATA[<img src='https://npr.brightspotcdn.com/x/resize/3000x2000!/format/webp/{n}' alt='{alt}'/>(Image credit: Pat Doe)]]></content:encoded></item>"""
        rss = '<rss xmlns:content="http://purl.org/rss/1.0/modules/content/"><channel>' + item(1, "A dog") + item(2, "GRAPHIC CONTENT") + item(3, "undefined") + "</channel></rss>"
        got = reading.stories(rss)
        self.assertEqual([address for _, address in got], ["https://npr.brightspotcdn.com/x/resize/480x320!/format/jpeg/1", None,
                                                          "https://npr.brightspotcdn.com/x/resize/480x320!/format/jpeg/3"])
        self.assertEqual((got[0][0]["title"], got[0][0]["shows"], got[0][0]["credit"], got[2][0]["shows"]), ("One & 1", "A dog", "Pat Doe", ""))

    def test_word(self):
        got = reading.word("""<rss><channel><item><title>advent</title><description><![CDATA[<p><strong>Merriam-Webster's Word of the Day for December 24 is:</strong></p>
            <p><strong>advent</strong> &#149; \\AD-vent\\&nbsp; &#149; <em>noun</em><br /><p>It means <em>arrival</em>.</p><p>// The <em>advent</em> of X.</p>
            <p><strong>Did you know?</strong><br /><p>It's Latin.</p></p>]]></description></item></channel></rss>""")
        self.assertEqual(got, dict(word="advent", says="AD-vent", kind="noun", means="It means arrival.", example="The advent of X.", did_you_know="It's Latin."))

    def test_wikipedia_skips_what_isnt_an_article(self):
        for name, no in (("Main_Page", True), ("Special:Search", True), (".xxx", True), ("Deaths_in_2026", True), ("Clint_Eastwood", False)):
            self.assertEqual(bool(reading.NOT_PAGES.match(name)), no, name)

    def test_countdowns(self):
        names = lambda *d: [(c["name"], c["year"]) for c in calendar.countdowns(dt.date(*d))]
        self.assertEqual(names(2026, 12, 1), [("Christmas", 2026)])
        self.assertEqual(names(2026, 12, 25), [("Christmas", 2026)])
        self.assertEqual((names(2026, 12, 26), names(2027, 1, 1), names(2027, 1, 2)), ([("New Year", 2027)], [("New Year", 2027)], []))

    def test_sums_are_right(self):
        import random
        for seed in range(60):
            for p in wisdom.problems(random.Random(seed)):
                if p["kind"] == "prime":
                    n, d, k = map(int, p["why"].replace("=", " ").replace("\u00d7", " ").split())
                    self.assertEqual((n, True), (d * k, all(int(p["answer"]) % q for q in range(2, int(p["answer"])))))
                else:
                    ask = p["ask"].translate({0xd7: "*", 0xf7: "/", 0x2212: "-"})
                    self.assertEqual(eval(ask), int(p["answer"]), ask)


class Sonos(unittest.TestCase):
    def test_who_leads_each_room(self):
        got = sonos.leaders('<ZoneGroups><ZoneGroup Coordinator="R2" ID="x"><ZoneGroupMember UUID="R1" Location="http://10.0.0.1:1400/x" ZoneName="Dining Room"/>'
                            '<ZoneGroupMember UUID="R2" Location="http://10.0.0.2:1400/x" ZoneName="Living Room"/></ZoneGroup></ZoneGroups>')
        self.assertEqual(got, [("Living Room", "10.0.0.2"), ("Dining Room", "10.0.0.2")])

    def test_track(self):
        import html
        say = lambda **tags: "<TrackMetaData>" + html.escape("<item>" + "".join(f"<{k.replace('_', ':')}>{html.escape(v)}</{k.replace('_', ':')}>" for k, v in tags.items()) + "</item>") + "</TrackMetaData>"
        self.assertEqual(sonos.track(say(dc_title="Help! (Remastered 2009)", dc_creator="Earth & Fire")), ("Earth & Fire", "Help!"))
        self.assertEqual(sonos.track(say(dc_title="x-stream", r_streamContent="ABBA - Waterloo")), ("ABBA", "Waterloo"))
        self.assertEqual([sonos.clean(t) for t in ("So Danco Samba - 1996 Remastered", "Layla")], ["So Danco Samba", "Layla"])


class Zodiac(unittest.TestCase):
    def test_against_jpl(self):                             # Horizons' answers, in degrees, for noon UTC
        for day, right in KNOWN_SKY.items():
            got = zodiac.longitudes(dt.datetime.fromisoformat(day + "T12:00+00:00").timestamp())
            for name, degrees in right.items():
                self.assertLess(abs((got[name] - degrees + 180) % 360 - 180), .15, (day, name))

    def test_seasons(self):
        sun = {b["name"]: b for b in zodiac.bodies(dt.datetime(2026, 12, 24, 12, tzinfo=UTC).timestamp())}["sun"]
        self.assertEqual((sun["sign"], sun["backwards"]), ("capricorn", False))

    def test_births(self):
        noon, half = zodiac.births("2000-01-10, 2000-09-05 14:30")
        self.assertEqual((dt.datetime.fromtimestamp(noon, UTC).hour, dt.datetime.fromtimestamp(half, UTC).strftime("%H:%M")), (17, "18:30"))
        self.assertEqual(zodiac.births(""), [])


class Cover(unittest.TestCase):
    def test_cover_is_fetched_once_and_only_if_its_a_picture(self):
        with tempfile.TemporaryDirectory() as folder:
            meta = "<DIDL><upnp:albumArtURI>/getaa?s=1&amp;amp;u=x</upnp:albumArtURI></DIDL>"
            position = "<TrackMetaData>" + meta.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;") + "</TrackMetaData>"
            store = Store(folder)
            with mock.patch.object(net, "get", return_value=b"<html>") as get:
                self.assertIsNone(sonos.cover(store, "192.0.2.1", position))
                get.return_value = b"\xff\xd8jpeg"
                name = sonos.cover(store, "192.0.2.1", position)
                self.assertEqual(sonos.cover(store, "192.0.2.1", position), name)
                self.assertEqual((get.call_count, get.call_args[0][0]), (2, "http://192.0.2.1:1400/getaa?s=1&u=x"))
            self.assertRegex(name, r"^pictures/sonos/\w+\.jpg$")
            self.assertIsNone(sonos.cover(store, "192.0.2.1", "<TrackMetaData></TrackMetaData>"))


class Others(unittest.TestCase):
    def test_quotes_skip_gaps(self):
        r = dict(timestamp=[1, 2, 3], indicators=dict(quote=[dict(close=[5.00001, None, 7], low=[4, None, 6], high=[6, None, 8])]))
        self.assertEqual(quotes.series(r), dict(time=(1, 3), close=[5.0, 7], low=[4, 6], high=[6, 8]))

    def test_ten_years_of_prices_are_asked_once_a_day(self):
        day = dict(timestamp=[1], indicators=dict(quote=[dict(close=[5], low=[4], high=[6])]),
                   meta=dict(tradingPeriods=[[dict(start=1, end=2)]], regularMarketTime=1, regularMarketPrice=5, chartPreviousClose=4, exchangeTimezoneName="UTC"))
        q, asked = quotes.Quote("x", "X", "X"), []
        with mock.patch.object(q, "_get", lambda span, step: asked.append(span) or day):
            self.assertEqual(q.fetch(None)["decade"]["close"], [5])
            q.fetch(None)
        self.assertEqual(asked, ["1d", "1y", "10y", "1d", "1y"])

    def test_history_puts_the_pictured_one_first(self):
        page = dict(titles=dict(normalized="T"), thumbnail=dict(source="http://p"))
        got = history.stories(dict(selected=[dict(year=1, text="No picture.", pages=[{}]), dict(year=2, text="A.", pages=[page]),
                                             dict(year=3, text="B (statue pictured) fell.", pages=[page])]))
        self.assertEqual([(s["year"], s["text"]) for s in got], [(3, "B fell."), (2, "A."), (1, "No picture.")])

    def test_radar_colors(self):
        from PIL import Image
        import io
        with open(os.path.join(os.path.dirname(radar.__file__), "..", "data", "n0q_palette.json")) as f:
            pal = json.load(f)
        im = np.zeros((2, 2, 4), np.uint8)
        im[0, 0] = (*pal[150 * 3:150 * 3 + 3], 255)
        im[0, 1] = (*pal[150 * 3:150 * 3 + 3], 0)           # see-through: no echo
        out = io.BytesIO()
        Image.fromarray(im).save(out, "PNG")
        v = radar.values(out.getvalue())
        self.assertAlmostEqual(v[0, 0] * radar.SCALE + radar.OFFSET, 42.5, delta=.5)
        self.assertEqual(v[0, 1] + v[1, 0], 0)
        self.assertTrue(all((d - radar.OFFSET) / radar.SCALE % 1 == 0 for d in radar_japan.RAIN.values()))

    def test_routes_are_asked_once_and_give_up(self):
        with tempfile.TemporaryDirectory() as folder:
            store, asked = Store(folder), []

            def get(url, timeout=20):
                asked.append(url)
                if "AAL1" in url:
                    return b'{"_airports":[{"iata":"MIA","location":"Miami","lat":25.8,"lon":-80.3}]}'
                raise net.Refused(404, {})
            with mock.patch.object(net, "get", get):
                for _ in range(2):
                    self.assertEqual(flights.routes(["AAL1", "DAL2", "N123"], store), dict(AAL1=[dict(code="MIA", city="Miami", lat=25.8, lon=-80.3)], DAL2=None, N123=None))
            self.assertEqual(len(asked), 2)
            with mock.patch.object(net, "get", side_effect=OSError("down")) as get:
                flights.routes([f"UAL{n}" for n in range(50)], store)
                self.assertLess(get.call_count, 8)

    def test_every_feed_says_what_it_is(self):
        for name, f in all_feeds().items():
            self.assertRegex(name, "^[a-z0-9_]+$")
            self.assertTrue(f.title and f.source and f.keep > f.every, name) if name != "history" else None


if __name__ == "__main__":
    unittest.main()
