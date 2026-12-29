"""How each feed reads its source's replies. No network."""
import contextlib
import datetime as dt
import email.utils
import gzip
import io
import json
import os
import random
import struct
import sys
import tempfile
import time
import unittest
import zlib
from unittest import mock

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import flights
import gtfs
import net
import stereo
import places
import post
import ticketform
from feeds import (air, airport_delays, all_feeds, calendar, cats, city, city_alerts, earth, faraway, flying, harbor, history, inspections, message, moon, museum, old_paper, plane, quotes, radar, radar_japan, readiness,
                   reading, sea, sonos, space, sports, squawks, streets, sun, tickets, tracker, traffic, transit, water, weather, wisdom, zodiac)
from places import ZONE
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


class Flying(unittest.TestCase):
    def file(self):
        """A file with one jet in the first snapshot, and it, a soldier, one parked and one without an address in the rest."""
        rows = lambda *r: np.array(list(r), flying.RECORD)
        mark = (243235997, 0, 0, 0, 0)
        first = rows(mark, (0xA00001, 40_700_000, -74_000_000, 300, 4000))
        rest = [rows(mark, (0xA00001 | 8 << 24, 41_100_000, -73_000_000, 300, 4000), (0xAE0001, 10_000_000, 10_000_000, 300, 4000),
                     (0xA00002, 40_000_000, -74_000_000, -123, 0), (0x1A00002, 40_000_000, -74_000_000, 300, 0), (0xA00001, 1 << 30, 0, 0, 0))] * 59
        starts = 60 + np.cumsum([0, len(first)] + [len(r) for r in rest[:-1]])
        return gzip.compress(np.concatenate([rows(*[(s, 0, 0, 0, 0) for s in starts]), first, *rest]).tobytes())

    def test_counts(self):
        kinds = {k: np.array(v, np.uint32) for k, v in flying.kinds_of_aircraft(gzip.compress(
            b"A00001;N1;GLF6;0001;;;\nA00002;N2;GLF6;00;;;\nAE0001;;C17;10;;;\nnonsense\n")).items() if k != "names"}
        r, starts = flying.snapshots(self.file())
        self.assertEqual(flying.count(r[starts[0]:starts[1]], kinds), [1, 1, 0, 1, 0, 0, 0])
        self.assertEqual(flying.count(r[starts[0]:], kinds), [2, 1, 1, 1, 0, 0, 0])
        self.assertEqual(flying.whereabouts(r[starts[0]:], kinds["business"]), [[42.5, -72.5, 1]])
        self.assertRaises(ValueError, flying.snapshots, b"x" * 5000)

    def test_a_surge_stands_out_and_a_holiday_doesnt(self):
        end = places.unix("2026-12-18T18:00") // 3600
        hours = list(range(end - 60 * 168, end + 1))
        rng = np.random.default_rng(1)
        local = [dt.datetime.fromtimestamp(h * 3600, places.ZONE) for h in hours]
        v = np.array([800 + 500 * np.sin((t.hour - 8) / 24 * 6.283) - 150 * (t.weekday() > 4) for t in local]) * rng.normal(1, .03, len(hours))
        v *= [1.4 if flying.holiday(t.date()) else 1 for t in local]
        want, unsure = flying.usual(hours, v)
        over = flying.smooth(v - want)
        self.assertLess(abs(over[-1]), 200)                  # the week before Christmas, as busy as last year's
        self.assertLess(flying.level(over, unsure)[0], 5)
        v[-3:] += 900
        want, unsure = flying.usual(hours, v)
        self.assertEqual(flying.level(flying.smooth(v - want), unsure)[0], 5)
        self.assertEqual(flying.level(over[-500:], unsure[-500:]), (None, None))

    def test_the_few(self):
        k = flying.kinds_of_aircraft(gzip.compress(b"AE040D;1;E6;10;Boeing E-6B Mercury;;\nADFDF8;2;B742;10;Boeing VC-25A;;\nADFEB3;3;B742;10;Boeing E-4B;;\nAE0001;4;K35R;10;;;\nA00003;5;DC10;00;FedEx;;\n"))
        self.assertEqual((k["command"], k["tankers"], k["watchers"]), ([0xAE040D, 0xADFEB3], [0xAE0001], []))
        v = np.tile([0., 0, 3, 3, 3, 0], 400)
        want = flying.usual_few(v)
        self.assertEqual((want[-3], np.isnan(want[100])), (3, True))

    def test_dates(self):
        self.assertEqual([flying.easter(y) for y in (2024, 2026, 2027)], [dt.date(2024, 3, 31), dt.date(2026, 4, 5), dt.date(2027, 3, 28)])
        self.assertEqual((flying.thanksgiving(2026), flying.third(2026, 2)), (dt.date(2026, 11, 26), dt.date(2026, 2, 16)))
        self.assertEqual((flying.holiday(dt.date(2027, 1, 2)), flying.holiday(dt.date(2026, 10, 20))), (("christmas", 8), None))

    def test_history_a_few_at_a_time_and_then_hourly(self):
        with tempfile.TemporaryDirectory() as folder:
            store, feed, body = Store(folder), flying.Flying(), self.file()
            store.cache("aircraft_kinds", dict(asked=2e9, business=[0xA00001], military=[0xAE0001], unlisted=[], command=[0xAE0001], tankers=[], watchers=[], names={str(0xAE0001): "E-6B"}))
            with mock.patch("net.get", return_value=body) as get, mock.patch("time.sleep"), mock.patch.object(flying, "WEEKS", 1):
                d = feed.fetch(store)
                self.assertEqual((get.call_count, d["business"]["now"], d["everyone"]), (168, 1, 2))
                self.assertEqual((d["command"]["now"], d["few"]), (1, [dict(kind="command", type="E-6B", lat=10., lon=10.)]))
                self.assertIn("Range", get.call_args[0][2])
                self.assertFalse(feed.more)
                feed.fetch(store)
                self.assertEqual(get.call_count, 168)        # nothing new yet
            self.assertEqual(feed.next(1798201800) % 3600, flying.READY)
            json.dumps(d, allow_nan=False)

    def test_his_warning(self):
        item = "<item><title>emergency level 5!</title><link>https://e.x/</link><description>emergency level 5!\n1,924 airborne (+335 above expected)\nhttps://e.x/</description><pubDate>Fri, 18 Dec 2026 18:29:30 GMT</pubDate></item>"
        self.assertEqual(flying.warning(f"<rss><channel>{item}</channel></rss>".encode()),
                         dict(time=1797618570, title="emergency level 5!", words="1,924 airborne (+335 above expected)", link="https://e.x/"))
        self.assertIsNone(flying.warning(b"<rss><channel/></rss>"))


class Readiness(unittest.TestCase):
    def test_where_the_carriers_are(self):
        body = """<h2>In Japan</h2><figcaption>USS George Washington (CVN-73) in the Indian Ocean, Nov. 27. US Navy photo</figcaption>
            <p>USS Tripoli (LHA-7) is in port in Sasebo, Japan. Aircraft carrier USS George Washington (CVN-73) is in port in Yokosuka, Japan.</p>
            <h2>In the Arabian Sea</h2><p>The George H.W. Bush Carrier Strike Group is operating in support of U.S. operations in the Middle East.</p>
            <h3>Carrier Strike Group 10</h3><p>Carrier USS George H.W. Bush (CVN-77), homeported at Naval Station Norfolk, Va.</p>
            <h2>In the Eastern Pacific</h2><p>Aircraft carrier USS Abraham Lincoln (CVN-72) departed Tuesday from San Diego, Calif., and arrived Saturday in her new homeport of Bremerton, Wash.</p>
            <p>Aircraft carrier USS Carl Vinson (CVN-70) departed Monday from San Diego, Calif.</p>"""
        self.assertEqual(readiness.sightings(body), {73: "Yokosuka", 77: "Arabian Sea", 72: "Bremerton", 70: "Eastern Pacific"})

    def test_carriers_move(self):
        def rss(*weeks):
            return ('<rss xmlns:content="http://purl.org/rss/1.0/modules/content/"><channel>' + "".join(
                f"<item><title>USNI News Fleet and Marine Tracker: {d}</title><pubDate>{d} 2026 17:00:00 +0000</pubDate><content:encoded><![CDATA[<h2>In the {sea}</h2><p>USS Theodore Roosevelt (CVN-71) is underway.</p>]]></content:encoded></item>"
                for d, sea in weeks) + "</channel></rss>").encode()
        with tempfile.TemporaryDirectory() as folder, mock.patch("net.get", side_effect=[rss(("Mon, 02 Nov", "Philippine Sea")), rss(("Mon, 09 Nov", "Red Sea")), rss(("Mon, 16 Nov", "Red Sea"))]):
            store = Store(folder)
            for _ in range(2):
                ship, = readiness.Carriers().fetch(store)["carriers"]
        self.assertEqual((ship["where"], ship["was"], ship["seen"] - ship["moved"], ship["in_port"]), ("Red Sea", "Philippine Sea", 7 * 86400, False))

    def test_a_guess_at_defcon(self):
        page = '<span class="home-hero-eyebrow-level">DEFCON 3</span><time datetime="2026-12-25T13:29:00+00:00" itemprop="dateModified">x</time><a class="home-hero-rotator__text">HORMUZ &mdash; Mines.</a>'
        self.assertEqual(readiness.guess(page), (3, 1798205340, "HORMUZ \u2014 Mines."))
        self.assertRaises(ValueError, readiness.guess, "DEFCON 3")


class Transit(unittest.TestCase):
    def test_messages_cut_short(self):
        body = pack({2: [{1: "1", 3: {5: "G"}}]})
        self.assertEqual(gtfs.words(gtfs.fields(gtfs.fields(gtfs.fields(body)[2][0])[3][0]), 5), "G")
        self.assertRaises(ValueError, gtfs.fields, body[:-3])

    def test_no_enormous_timetables(self):
        import zipfile
        out = io.BytesIO()
        with zipfile.ZipFile(out, "w") as z:
            z.writestr("stops.txt", "stop_id,stop_name\n" + "1,Here\n" * 200)
        self.assertEqual(len(gtfs.tables(out.getvalue(), "stops")[0]), 200)
        with mock.patch.object(gtfs, "LONGEST", 1000), self.assertRaises(ValueError):
            gtfs.tables(out.getvalue(), "stops")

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


    def test_the_last_five_days(self):
        rows = "\n".join(f"2026 12 24 {h:02} {m} 1 1 {w}" for h, m, w in ((3, 10, "MM"), (2, 40, 3.0), (2, 10, 2.5), (1, 40, 2.0), (0, 10, 1.0)))
        found = sea.past("#YY MM DD hh mm WDIR WSPD WVHT\n#yr mo dy hr mn degT m/s m\n" + rows)
        self.assertEqual([w for _, w in found], [1.0, 2.0, 3.0])                       # oldest first, and none closer than an hour


class AirQuality(unittest.TestCase):
    def test_days_and_whats_usual(self):
        asked = []

        def reply(url, *a, **k):
            asked.append(url)
            if "start_date" in url:
                return [dict(hourly=dict(time=["2025-12-24T01:00", "2025-12-24T02:00", "2025-12-25T01:00"], us_aqi=[10, 40, 60])) for _ in range(2)]
            return [dict(current=dict(time="2026-12-26T13:00", us_aqi=45, us_aqi_pm2_5=45, us_aqi_ozone=11), hourly=dict(time=["2026-12-25T23:00", "2026-12-26T00:00", "2026-12-26T01:00", "2026-12-27T00:00"], us_aqi=[None, 40, 50, 102])) for _ in range(2)]
        with tempfile.TemporaryDirectory() as folder, mock.patch("net.get_json", reply):
            s, now = Store(folder), dt.datetime(2026, 12, 26, 18, tzinfo=UTC).timestamp()
            d = air.Quality().fetch(s, now)
            again = len(asked)
            air.Quality().fetch(s, now)
            self.assertEqual(len(asked), again + 1)         # what's usual is only asked for once a day
        p = d["places"][1]
        self.assertEqual((p["name"], p["aqi"], p["mostly"], p["usual"]), ("New Paltz", 45, "smoke and soot", dict(median=50, worst=60)))
        self.assertEqual((p["days"], p["ahead"]), ([], [["2026-12-26", 50], ["2026-12-27", 102]]))


class Fires(unittest.TestCase):
    def test_whats_burning(self):
        from feeds import wildfires as w
        now = 1_800_000_000
        fire = lambda name, acres, contained, days, k: dict(geometry=dict(x=-105.07, y=38.02), attributes=dict(IncidentName=name, IncidentSize=acres, PercentContained=contained, FireDiscoveryDateTime=(now - days * 86400) * 1000,
                                                                                                          POOState="US-CO", POOCounty="Custer", FireCause="Human", TotalIncidentPersonnel=9, ResidencesDestroyed=None, IrwinID="{%08X-0}" % k))
        ring = [[0, 0], [0, 2], [2, 2], [2, 0], [0, 0]]

        def reply(url, *a):
            if "weather.gov" in url:
                raise OSError("down")
            if "groupBy" in url:
                return dict(features=[dict(attributes=dict(FireCause=c, acres=a, n=n)) for c, a, n in (("Human", 100, 3), ("Natural", 300, 1), (None, None, 6))])
            if "Perimeters" in url:
                return dict(features=[dict(attributes=dict(attr_IrwinID="{00000001-0}"), geometry=dict(rings=[[[5, 5], [5, 5.1], [5.1, 5]], ring]))])
            if "YearToDate" in url:
                return dict(features=[fire("0445 CROSSWHITE", 342923, 100, 100, 9)])
            return dict(features=[fire("ASPEN ACRES (2)", 102004, 96, 180, 1), fire("5-4", 1318, None, 154, 2), fire("Chestnut", 25, None, 4, 3)])
        with mock.patch("net.get_json", reply):
            d = w.Wildfires().fetch(None, now)
        self.assertEqual([(f["name"], f["contained"], f["cause"]) for f in d["burning"]], [("Aspen Acres", 96, "people"), ("Chestnut", None, "people")])          # nobody's heard of the 5-4 since the summer
        self.assertEqual((d["how_many"], d["red_flags"], d["biggest"][0]["name"]), (2, None, "Crosswhite"))
        self.assertEqual(d["burning"][0]["outline"], ring)
        self.assertEqual(d["year"], dict(fires=10, acres=400, by_people=.75))
        with mock.patch("net.get_json", return_value=dict(error=dict(message="busy"))), self.assertRaises(ValueError):
            w.Wildfires().fetch(None, now)


class Court(unittest.TestCase):
    def test_calendar(self):
        from feeds import scotus
        line = lambda x, y, words: b"BT /F1 12 Tf %d %d Td (%s) Tj ET\n" % (x, y, words)
        page = line(80, 700, b"Monday, January 11") + line(80, 680, b"25-1223 Montoya Palacios v. Liggins") + line(320, 700, b"Tuesday, January 19") + line(320, 680, b"25-1349 Marschner v. Marschner") + line(80, 660, b"25-1311 Apple v. Epic")
        pdf = b"%PDF\nstream\n" + zlib.compress(page) + b"\nendstream\nstream\nnot squeezed\nendstream"
        self.assertEqual([(str(d), n) for d, n in scotus.hearings(pdf, 2027)], [("2027-01-11", "25-1223"), ("2027-01-11", "25-1311"), ("2027-01-19", "25-1349")])

    def test_decisions(self):
        from feeds import scotus
        row = """<tr><td>1</td><td>12/09/26</td><td>25-459</td><td><a href='x.pdf' title="He&#39;s a consumer if he rents anything from it.">Salazar v. Paramount</a></td><td>%s</td></tr>"""
        a, b = scotus.decisions("<table><tr><th>R-</th></tr>" + row % "NG" + row % "PC" + "</table>")
        self.assertEqual((a["date"], a["docket"], a["name"], a["by"], a["all"], a["held"]), ("2026-12-09", "25-459", "Salazar v. Paramount", "Gorsuch", False, "He's a consumer if he rents anything from it."))
        self.assertEqual((b["by"], b["all"]), (None, True))

    def test_words(self):
        from feeds import scotus
        self.assertEqual(scotus.question("A case in which the Court will decide whether it may"), "Whether it may.")
        for title, there in (("Court adds major cases to oral argument docket", True), ("Supreme Court blocks a law", True), ("SCOTUS and the pyrrhic creche", False), ("Why the court rejected it", False)):
            self.assertEqual(bool(scotus.DID.search(title) and not scotus.WAFFLE.search(title)), there, title)
        self.assertEqual(scotus.bench({}), [])

    def test_a_month_that_is_not_out_yet(self):
        from feeds import scotus
        case = dict(docket_number="25-1", name="A v. B", term="2026", description="", timeline=[])
        def get(url, *a, **k):
            if "MonthlyArgument" in url:
                raise net.Refused(404, {})
            return b"<table></table>" if "slipopinion" in url else b"<rss/>"
        with mock.patch("net.get_json", return_value=[case]), mock.patch("net.get", get), mock.patch("time.sleep"):
            d = scotus.Scotus().fetch(mock.Mock(cache=lambda *a: {}), 1798300000)
        self.assertEqual((d["coming"], d["decided"], d["term"]), ([], [], 2026))


class Icebergs(unittest.TestCase):
    def test_biggest_first(self):
        berg = lambda name, *sizes: dict(title="Iceberg " + name, geometry=[dict(type="Point", date=f"2026-12-0{n + 1}T00:00:00Z", coordinates=[-50, -60], magnitudeValue=s, magnitudeUnit="NM^2" if s else None) for n, s in enumerate(sizes)])
        found = earth.bergs(dict(events=[berg("A1", 900, 100), berg("B2", 700, None), berg("C3", None)]))
        self.assertEqual([(b["name"], b["square_miles"]) for b in found], [("B2", 927), ("A1", 132)])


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
        many = [row(camis=str(n), dba=f"P{n}", zipcode=z, score=str(n % 60 + 14), grade=g, violation_code="04L", inspection_date=f"2026-11-{n % 28 + 1:02d}T00:00:00.000") for n, (z, g) in enumerate((z, g) for z in ("10002", "10003") for g in ("A", "C") for _ in range(80))]
        some = inspections.cases(many)
        for z in ("10002", "10003"):                        # the worst and the newest from each, whatever the others have
            self.assertEqual([sum(c["zip"] == z and (c["grade"] == "A") == a for c in some) for a in (False, True)], [30, 10])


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

    def test_the_station_overhead(self):
        from feeds import passes
        o = passes.elements("1 25544U 98067A   26359.70258256  .00006352  00000+0  11918-3 0  9998", "2 25544  51.6324  72.1812 0006646 167.1757 192.9402 15.49996160601442")
        self.assertAlmostEqual(o["epoch"], 1798217503, delta=2)
        self.assertAlmostEqual(o["a"], 6796, delta=6)
        found = passes.passes(o, passes.PLACES["New York"], 1798365000)
        self.assertEqual([p["degrees"] for p in found], [36, 88][:len(found)])
        self.assertAlmostEqual(found[0]["starts"], 1798369586, delta=30)              # 6:06 AM on December 27, as wheretheiss.at has it within a second or so
        for p in found:
            self.assertTrue(p["starts"] <= p["peaks"] <= p["ends"] and p["ends"] - p["starts"] < 480)

    def test_who_is_in_space(self):
        from feeds import space
        person = lambda name, program, net="2026-10-01T15:10:06Z", **more: dict(dict(name=name, agency=dict(abbrev="NASA"), nationality=[dict(alpha_2_code="US", nationality_name="American")], time_in_space="P256DT12H", age=38, bio="Hi.\n\nThere.",
                                                                                 flights=[dict(net="2022-04-27T07:52:55Z", name="Falcon 9 | Crew-4"), dict(net=net, name="Falcon 9 Block 5 | Crew-13", program=[dict(name=program)])], image=None), **more)
        found = [p for p, _ in space.crew([person("Starman", ""), person("Laika", ""), person("Wu", "Tiangong space station"), person("Late", "International Space Station", "2026-11-01T00:00:00Z"), person("Early", "International Space Station"),
                                           person("Nobody", "", flights=[])])]
        self.assertEqual([(p["name"], p["craft"]) for p in found], [("Early", "ISS"), ("Late", "ISS"), ("Wu", "Tiangong"), ("Starman", "Tesla")])
        self.assertEqual((found[0]["came_on"], found[0]["days_ever"], found[0]["about"]), ("Crew-13", 256, "Hi. There."))

    def test_the_board(self):
        now, png = time.time(), io.BytesIO()
        Image.new("RGBA", (900, 700), (255, 0, 0, 0)).save(png, "PNG")
        event = lambda name, ago, **k: dict(dict(event="message", id=name, time=int(now - ago), message=name), **k)
        file = dict(name="cat.png", url="https://example.com/cat.png", size=99)
        lines = [event("old", 90000), event("first", 40000, title=" The  Title", tags=["tada", "icon=Moof", "font= San Francisco"], priority=4), event("bad", 300, click="javascript:alert(1)"),
                 event("cat", 200, message="You received a file: cat.png", attachment=file, click="https://example.com/?q=1"), event("../x", 50), event("x", 40), dict(event="message_delete", id="y", sequence_id="x", time=int(now) - 30)]
        with tempfile.TemporaryDirectory() as folder, mock.patch.dict(os.environ, NTFY_TOPIC="hush"):
            store, feed = Store(folder), message.Message()

            def look(some, picture):
                with mock.patch("net.get", side_effect=lambda url, *a: "\n".join(map(json.dumps, some)).encode() if "ntfy.sh/hush/json" in url else picture()) as asked:
                    return feed.fetch(store)["notices"], asked.call_count
            got, _ = look(lines, png.getvalue)
            self.assertEqual([n["id"] for n in got], ["cat", "bad", "first"])
            self.assertEqual((got[2]["title"], got[2]["icon"], got[2]["font"], got[1]["click"], got[0]["text"], got[0]["click"]), ("The Title", "Moof", "San Francisco", None, "", "https://example.com/?q=1"))
            self.assertNotIn("file", got[0])
            with Image.open(store.path(got[0]["picture"])) as im:
                self.assertEqual((im.mode, im.size, im.getpixel((5, 5))), ("L", (411, 320), 255))                # small, gray, and what was clear is white
            self.assertEqual(look(lines, png.getvalue), (got, 1))              # it's only asked for once
            self.assertEqual([n["id"] for n in look(lines[2:4], png.getvalue)[0]], ["cat", "bad", "first"])         # ntfy has forgotten the first, but we haven't
            with mock.patch("net.get", return_value=b"{}") as asked:
                message.throw_away(store, "cat")
            self.assertEqual(asked.call_args[0][0], "https://ntfy.sh/hush/cat/delete")
            again, _ = look(lines, png.getvalue)
            self.assertEqual([n["id"] for n in again], ["bad", "first"])
            self.assertEqual(os.listdir(os.path.join(folder, "v1", "pictures", "message")), [])
            for name in ("../../etc", "a/b", ""):
                self.assertRaises(KeyError, message.throw_away, store, name)
            for wrong, times in ((lambda: b"<svg/>", 1), (lambda: (_ for _ in ()).throw(OSError("no")), message.TRIES)):
                new = [event("dog", 10 + times, attachment=dict(file, url=f"https://example.com/{times}"))]
                counts = [look(new, wrong) for _ in range(5)]
                self.assertIsNone(counts[0][0][0]["picture"])
                self.assertEqual(sum(n for _, n in counts), 5 + times)
                self.assertEqual(os.listdir(os.path.join(folder, "v1", "pictures", "message")), [])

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

    def test_city_alerts(self):
        cap = lambda who="English", head="Flooding", kind="Geo": (f'<alert xmlns="urn:x"><senderName>NYCEM [{who}]</senderName><sent>2026-12-24T12:00:00-05:00</sent>'
            f"<info><category>{kind}</category><urgency>Immediate</urgency><severity>Severe</severity><headline>Notify NYC - {head} (NYC)</headline><description>Look  out.\n\n- Stay in.</description></info></alert>")
        got = city_alerts.read(cap())
        self.assertEqual((got["headline"], got["severity"], got["urgency"], got["category"], got["sent"]), ("Flooding", "Severe", "Immediate", "Geo", 1798131600))
        self.assertEqual((got["words"], got["text"]), ("Look out. - Stay in.", "Look out.\n\n- Stay in."))
        self.assertIsNone(city_alerts.read(cap("Spanish")))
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

    def test_all_of_a_story(self):
        page = '<p>By Pat</p><div class="paragraphs-container"> <p>One <a href="x">link</a> &amp; more.</p><p> </p><p>Two.</p></div><p>Topics</p>'
        self.assertEqual(reading.article(page), ["One link & more.", "Two."])
        self.assertEqual(reading.article("<p>Moved</p>"), [])
        n, asked = reading.News(), []

        def get(url, **_):
            asked.append(url)
            if len(asked) == 3:
                raise OSError("no")
            return page.encode()
        with mock.patch.object(reading.net, "get", get), mock.patch.object(reading.time, "time", side_effect=lambda: now):
            now = 1e9
            story = dict(link="https://www.npr.org/2026/12/28/nx-s1-6093984/world-react")
            self.assertEqual([len(n._whole(story)) for _ in range(2)], [2, 2])
            self.assertEqual(asked, ["https://text.npr.org/nx-s1-6093984"])             # once
            self.assertEqual(n._whole(dict(link="https://www.npr.org/2026/12/28/g-s1-161274/up-first")), ["One link & more.", "Two."])
            now += 2 * reading.AGAIN
            self.assertEqual(len(n._whole(story)), 2)       # it didn't answer, so what we had
            self.assertEqual(n._whole(dict(link="https://www.npr.org/sections/news/")), [])

    def test_word(self):
        got = reading.word("""<rss><channel><item><title>advent</title><description><![CDATA[<p><strong>Merriam-Webster's Word of the Day for December 24 is:</strong></p>
            <p><strong>advent</strong> &#149; \\AD-vent\\&nbsp; &#149; <em>noun</em><br /><p>It means <em>arrival</em>.</p><p>// The <em>advent</em> of X.</p>
            <p><strong>Did you know?</strong><br /><p>It's Latin.</p></p>]]></description></item></channel></rss>""")
        self.assertEqual(got, dict(word="advent", says="AD-vent", kind="noun", means="It means arrival.", example="The advent of X.", did_you_know="It's Latin."))

    def test_wikipedia_skips_what_isnt_an_article(self):
        for name, no in (("Main_Page", True), ("Special:Search", True), (".xxx", True), ("Deaths_in_2026", True), ("Clint_Eastwood", False)):
            self.assertEqual(bool(reading.NOT_PAGES.match(name)), no, name)

    def test_pictures_from_space(self):
        from feeds import spaceview
        at = dt.datetime(2026, 12, 27, 13, tzinfo=dt.timezone.utc)
        where = {key: find(at) for key, _, _, _, find, _ in spaceview.SATELLITES}
        self.assertTrue(where["americas"].endswith("GOES19/ABI/FD/GEOCOLOR/20263611300_GOES19-ABI-FD-GEOCOLOR-678x678.jpg"), where)
        self.assertTrue(where["home"].endswith("SECTOR/ne/GEOCOLOR/20263611301_GOES19-ABI-ne-GEOCOLOR-600x600.jpg"), where)
        self.assertTrue(where["asia"].endswith("1d/550/2026/12/27/130000_0_0.png"), where)
        self.assertEqual(len({b[0] for b in spaceview.BEST}), len(spaceview.BEST))
        self.assertTrue(set(spaceview.MARKS) < {b[0] for b in spaceview.BEST} and all(len(b[4]) < 125 for b in spaceview.BEST))
        out = io.BytesIO()
        Image.effect_noise((678, 678), 60).convert("RGB").save(out, "JPEG")
        epic = [dict(image="epic_1b_1", date="2026-12-23 00:13:03", dscovr_j2000_position=dict(x=130061., y=-1200992., z=-675401.))]
        asked = []

        def get(url, *a, **k):
            asked.append(url)
            if "GOES18" in url:
                raise OSError("down")
            return b"No Image" if "himawari" in url else out.getvalue()
        with tempfile.TemporaryDirectory() as folder, mock.patch("net.get", get), mock.patch("net.get_json", return_value=epic):
            keep = Store(folder)
            got = {v["key"]: v for v in spaceview.EarthView().fetch(keep)["views"]}
            self.assertEqual((set(got), len(got["home"]["frames"]), got["epic"]["miles_up"]), ({"americas", "home", "epic"}, 24, 860000))      # what's down is left out
            self.assertTrue(keep.has_all(got))
            asked.clear()
            spaceview.EarthView().fetch(keep)
            self.assertFalse([u for u in asked if "GOES19" in u])                  # it has those

    def test_countdowns(self):
        def names(*d, country="US"):
            at = dt.datetime(*d, tzinfo=calendar.TOKYO if country == "JP" else calendar.ZONE).timestamp()
            return [(c["name"], c["date"]) for c in calendar.countdowns(at) if c["country"] == country]
        self.assertEqual(names(2026, 12, 25, 23)[:2], [("Christmas", "2026-12-25"), ("New Year", "2027-01-01")])        # it isn't over until it's over
        self.assertEqual(names(2026, 12, 26)[0], ("New Year", "2027-01-01"))
        self.assertEqual(names(2027, 1, 2)[0], ("Martin Luther King Day", "2027-01-18"))
        us, japan = dict(names(2027, 1, 1)), dict(names(2027, 1, 1, country="JP"))
        self.assertEqual([us[k] for k in ("Easter", "Mother\u2019s Day", "Memorial Day", "Labor Day", "Thanksgiving")], ["2027-03-28", "2027-05-09", "2027-05-31", "2027-09-06", "2027-11-25"])
        self.assertEqual([japan[k] for k in ("Coming of Age Day", "Setsubun", "Spring Equinox", "Marine Day", "Autumn Equinox")], ["2027-01-11", "2027-02-03", "2027-03-21", "2027-07-19", "2027-09-23"])
        self.assertEqual([calendar.bean_day(y, 2).day for y in (2021, 2024, 2025, 2026, 2029)], [2, 3, 2, 3, 2])
        self.assertEqual([calendar.easter(y, 0).isoformat() for y in (2024, 2025, 2026, 2038)], ["2024-03-31", "2025-04-20", "2026-04-05", "2038-04-25"])
        every = calendar.countdowns(dt.datetime(2026, 12, 27, tzinfo=calendar.ZONE).timestamp())
        self.assertEqual((len(every), every[0]["name"], every[1]["name"]), (len(calendar.BIG_DAYS), "Oshogatsu", "New Year"))       # Tokyo gets there first
        self.assertEqual(every[1]["time"] - every[0]["time"], 14 * 3600)

    def test_birthdays(self):
        with contextlib.redirect_stdout(io.StringIO()) as said:
            people = calendar.birthdays("# ours\nSusan: February 5\nClarus 10/30\n\nMary Ann, Feb. 29th  # leapling\nNobody: Smarch 13\nBill: 2/31\n")
        self.assertEqual(people, [("Susan", 2, 5), ("Clarus", 10, 30), ("Mary Ann", 2, 29)])
        self.assertEqual((said.getvalue().count("\n"), "Nobody" in said.getvalue()), (2, False))
        at = dt.datetime(2027, 2, 5, 23, tzinfo=calendar.ZONE).timestamp()
        got = {c["who"]: (c["name"], c["date"]) for c in calendar.countdowns(at, people) if c["country"] == "HOME"}
        self.assertEqual(got, {"Susan": ("Susan\u2019s Birthday", "2027-02-05"), "Clarus": ("Clarus\u2019s Birthday", "2027-10-30"), "Mary Ann": ("Mary Ann\u2019s Birthday", "2027-02-28")})
        self.assertEqual(calendar.born(2, 29)(2028, 2), dt.date(2028, 2, 29))
        with tempfile.TemporaryDirectory() as folder, mock.patch.dict(os.environ, CONFIG_FOLDER=folder):
            self.assertEqual(calendar.ours(), [])           # there needn't be any
            with open(os.path.join(folder, "birthdays.txt"), "w") as f:
                f.write("Susan: 2/5\n")
            self.assertEqual([c["who"] for c in calendar.Countdowns().fetch(None, at)["countdowns"] if "who" in c], ["Susan"])

    def test_everyone_in_the_ball(self):
        got = wisdom.answer(random.Random(3))
        names = [v["name"] for v in got["voices"]]
        self.assertEqual((names[0], len(names), len(set(names))), ("The Original", len(names), len(names)))
        self.assertGreater(len(names), 90)
        self.assertIn(got["answer"], sum((got["voices"][0][t] for t in ("positive", "uncertain", "negative")), []))
        for v in got["voices"]:
            said = v["positive"] + v["uncertain"] + v["negative"]
            self.assertTrue(v["positive"] and v["uncertain"] and v["negative"], v["name"])
            self.assertEqual(len(said), len(set(said)), v["name"])
            self.assertLess(max(map(len, said)), 100, v["name"])

    def test_cat_facts(self):
        kept = {}
        store = mock.Mock(has_picture=lambda p: p in kept, picture=kept.__setitem__)
        got = cats.FEEDS[0].fetch(store)
        said = [f["words"] for f in got["facts"]]
        self.assertGreater(len(said), 200)
        self.assertEqual(len(said), len({w.lower() for w in said}))
        self.assertLessEqual(max(map(len, said)), cats.LONGEST)
        self.assertFalse([w for w in said if w.startswith("[") or w != w.strip()])
        self.assertEqual({f["picture"] for f in got["facts"]} - {None, "running"}, set(got["pictures"]))
        self.assertEqual(set(kept), {p["picture"] for p in got["pictures"].values()})
        self.assertTrue(all(b[:2] == b"\xff\xd8" for b in kept.values()))
        self.assertEqual(cats.facts("# no\n\n[pair] Two of them.\nJust one.\n"), [dict(words="Two of them.", picture="pair"), dict(words="Just one.", picture=None)])

    def test_sums_are_right(self):
        for seed in range(60):
            for p in wisdom.problems(random.Random(seed)):
                if p["kind"] == "prime":
                    n, d, k = map(int, p["why"].replace("=", " ").replace("\u00d7", " ").split())
                    self.assertEqual((n, True), (d * k, all(int(p["answer"]) % q for q in range(2, int(p["answer"])))))
                else:
                    ask = p["ask"].translate({0xd7: "*", 0xf7: "/", 0x2212: "-"})
                    self.assertEqual(eval(ask), int(p["answer"]), ask)


class Sonos(unittest.TestCase):
    @mock.patch.dict(os.environ, SONOS_ROOMS="Living Room=17, Dining Room=8")
    def test_who_leads_each_room(self):
        got = stereo.leaders('<ZoneGroups><ZoneGroup Coordinator="R2" ID="x"><ZoneGroupMember UUID="R1" Location="http://10.0.0.1:1400/x" ZoneName="Dining Room"/>'
                            '<ZoneGroupMember UUID="R2" Location="http://10.0.0.2:1400/x" ZoneName="Living Room"/></ZoneGroup></ZoneGroups>')
        self.assertEqual(got, [("Living Room", "10.0.0.2"), ("Dining Room", "10.0.0.2")])

    def test_track(self):
        import html
        say = lambda **tags: "<TrackMetaData>" + html.escape("<item>" + "".join(f"<{k.replace('_', ':')}>{html.escape(v)}</{k.replace('_', ':')}>" for k, v in tags.items()) + "</item>") + "</TrackMetaData>"
        self.assertEqual(sonos.track(say(dc_title="Help! (Remastered 2009)", dc_creator="Earth & Fire")), ("Earth & Fire", "Help!"))
        self.assertEqual(sonos.track(say(dc_title="x-stream", r_streamContent="ABBA - Waterloo")), ("ABBA", "Waterloo"))
        self.assertEqual([sonos.clean(t) for t in ("So Danco Samba - 1996 Remastered", "Layla")], ["So Danco Samba", "Layla"])


ROOMS = "Living Room=17, Dining Room=8,Desk=8"


class Playlists(unittest.TestCase):
    """A made-up speaker that remembers what it was told."""
    LAYOUT = ('<ZoneGroup Coordinator="R1" ID="x"><ZoneGroupMember UUID="R1" Location="http://10.0.0.1:1400/x" ZoneName="Living Room"/></ZoneGroup>'
              '<ZoneGroup Coordinator="R2" ID="y"><ZoneGroupMember UUID="R2" Location="http://10.0.0.2:1400/x" ZoneName="Dining Room"/></ZoneGroup>')

    @staticmethod
    def layout(*groups):
        """Groups of rooms, such as "Desk Kitchen": the first one leads. Their addresses go by the order of the names here."""
        order = "Living Dining Desk Kitchen Bedroom".split()
        name = lambda r: r + " Room" if r in ("Living", "Dining") else r
        return "".join(f'<ZoneGroup Coordinator="R{order.index(g.split()[0]) + 1}" ID="x">' + "".join(
            f'<ZoneGroupMember UUID="R{order.index(r) + 1}" Location="http://10.0.0.{order.index(r) + 1}:1400/x" ZoneName="{name(r)}"/>' for r in g.split()) + "</ZoneGroup>" for g in groups)

    def moves(self):
        """What was done to the groups: (speaker, action, whom it joined)."""
        import re
        return [(ip[-1], a, "".join(re.findall(r"x-rincon:(\w+)", b))) for ip, a, b in self.told if a.startswith("Become") or "x-rincon:" in b]

    def test_the_rooms_play_together(self):
        """Whatever the groups were, it ends with the three rooms in one, nobody else, and each as loud as it should be."""
        away, join = "BecomeCoordinatorOfStandaloneGroup", "SetAVTransportURI"
        for groups, moves, leader in ((("Dining Desk Living", "Kitchen", "Bedroom"), [], "2"),                              # it's right already
                                      (("Living", "Dining", "Desk"), [("2", join, "R1"), ("3", join, "R1")], "1"),
                                      (("Dining Kitchen", "Living"), [("2", away, ""), ("2", join, "R1")], "1"),            # and no desk
                                      (("Kitchen Living Desk", "Dining Bedroom"), [("5", away, ""), ("1", join, "R2"), ("3", join, "R2")], "2"),
                                      (("Kitchen Living Dining Desk",), [("1", away, ""), ("2", join, "R1"), ("3", join, "R1")], "1")):
            with self.subTest(groups):
                self.LAYOUT, self.told, self.busy, self.first = self.layout(*groups), [], None, 1
                done = stereo.play("fv1")
                self.assertEqual(sorted(self.moves()), sorted(moves))
                self.assertEqual([ip[-1] for ip, a, _ in self.told if a == "Play"], [leader])
                self.assertIn(f"x-rincon-queue:R{leader}#0", str(self.told))
                volume = {ip[-1]: stereo.tag(b, "DesiredVolume") for ip, a, b in self.told if a == "SetVolume"}
                self.assertEqual(volume, {str(list(stereo.setup()).index(r) + 1): str(stereo.setup()[r]) for r in done["rooms"]})
                self.assertEqual(len(done["rooms"]), 2 if "Desk" not in str(groups) else 3)

    def test_a_song_thats_stopped_halfway(self):
        self.busy = "10.0.0.2"
        d = sonos.Sonos().fetch(None)
        self.assertEqual((d["playing"]["title"], d["playing"]["at_s"], d["paused"]), ("Song 1", 65, None))
        self.busy, self.halfway = None, "10.0.0.2"
        d = sonos.Sonos().fetch(None)
        self.assertEqual((d["playing"], d["paused"]["title"], d["paused"]["room"], d["paused"]["of_s"]), (None, "Song 1", "Dining Room", 200))
        self.assertTrue(sonos.Sonos().empty(d))              # nothing's on, so the display needn't bring it up
        self.assertEqual(stereo.toggle(), dict(playing=True, room="Dining Room"))       # and that's what goes on again

    def test_skipping(self):
        self.busy = "10.0.0.2"
        did = lambda: [(ip[-1], a) for ip, a, _ in self.told]
        self.assertEqual(stereo.skip(2), dict(room="Dining Room"))
        self.assertEqual(did(), [("2", "Next")] * 2)
        self.told = []
        stereo.skip(-1)
        self.assertEqual(did(), [("2", "Previous")])
        self.told, self.broken = [], "Previous"              # it's the first song
        stereo.skip(-3)
        self.assertEqual((did(), stereo.tag(self.told[-1][2], "Target")), ([("2", "Previous"), ("2", "Seek")], "0:00:00"))
        self.broken = "Next"                                 # the radio
        with self.assertRaises(ValueError):
            stereo.skip(1)

    def test_volume_keeps_the_balance(self):
        self.LAYOUT, self.busy, self.loud = self.layout("Dining Desk Living", "Kitchen"), "10.0.0.2", {"1": 17, "2": 8, "3": 8, "4": 30}
        self.assertEqual(stereo.volume(1), dict(volume=18, usual=17, rooms={"Living Room": 18, "Dining Room": 8, "Desk": 8}))
        for _ in range(16):
            stereo.volume(1)
        self.assertEqual(self.loud, {"1": 34, "2": 16, "3": 16, "4": 30})               # twice as loud, and nobody else's business
        for _ in range(33):
            stereo.volume(-1)
        self.assertEqual(self.loud, {"1": 1, "2": 1, "3": 1, "4": 30})
        self.assertFalse([a for _, a, b in self.told[-6:] if a == "SetMute"])          # softer never makes a silent one speak up
        stereo.volume(-5)
        self.assertEqual(self.loud, {"1": 0, "2": 0, "3": 0, "4": 30})
        stereo.volume(17)
        self.assertEqual(self.loud, {"1": 17, "2": 8, "3": 8, "4": 30})                 # and back, just as it was
        for _ in range(9):
            stereo.volume(20)
        self.assertEqual(self.loud["1"], stereo.LOUDEST)
        self.loud["1"] = 80                                  # with a phone
        self.assertEqual((stereo.volume(1)["volume"], stereo.volume(-1)["volume"]), (80, 79))

    def test_pause_and_go_on(self):
        self.LAYOUT = self.layout("Dining Desk Living", "Kitchen")
        self.busy = "10.0.0.2"
        self.assertEqual(stereo.toggle(), dict(playing=False, room="Living Room"))
        self.assertEqual([(ip[-1], a) for ip, a, _ in self.told], [("2", "Pause")])
        self.busy, self.told = None, []
        self.assertEqual(stereo.toggle(), dict(playing=True, room="Living Room"))
        self.assertEqual([(ip[-1], a) for ip, a, _ in self.told], [("2", "Play")])
        self.busy, self.told, self.broken = "10.0.0.2", [], "Pause"                    # radio
        self.assertFalse(stereo.toggle()["playing"])
        self.assertEqual([a for _, a, _ in self.told], ["Pause", "Stop"])

    def setUp(self):
        self.told, self.busy, self.first = [], None, 8
        for p in (mock.patch.object(net, "get", self.speaker), mock.patch.dict(os.environ, SONOS_IP="10.0.0.1", SONOS_ROOMS=ROOMS), mock.patch("time.sleep")):
            p.start()
            self.addCleanup(p.stop)

    def speaker(self, url, timeout, headers, body, home):
        import html
        self.assertTrue(home)
        e, ip, body = html.escape, url.split("/")[2].split(":")[0], body.decode()
        action = headers["SOAPACTION"].split("#")[1].strip('"')
        fav = lambda n, title, kind: (f'<item id="FV:2/{n}" parentID="FV:2"><dc:title>{e(title)}</dc:title><upnp:class>object.itemobject.item.sonos-favorite</upnp:class>'
                                      f'<res protocolInfo="x">x-thing:{n}?sid=1&amp;sn=2</res><r:resMD>{e(f"<DIDL><upnp:class>object.{kind}</upnp:class><desc>SECRET</desc></DIDL>")}</r:resMD></item>')
        if action == "Browse":
            some = [fav(1, "Zither & Co", "container.playlistContainer"), fav(2, "One Song", "item.audioItem.musicTrack"), fav(3, "* Aloha", "container.playlistContainer"),
                    fav(4, "WNYC", "item.audioItem.audioBroadcast")] if "FV:2" in body else [
                    '<container id="SQ:7" parentID="SQ:"><dc:title>Mod</dc:title><res protocolInfo="f">file:///q#7</res><upnp:class>object.container.playlistContainer</upnp:class></container>']
            at = int(stereo.tag(body, "StartingIndex"))
            return f"<Result>{e(''.join(some[at:at + 3]))}</Result><NumberReturned>{len(some[at:at + 3])}</NumberReturned><TotalMatches>{len(some)}</TotalMatches>".encode()
        if action == "GetVolume":
            return f"<CurrentVolume>{self.loud[ip[-1]]}</CurrentVolume>".encode()
        if action == "GetZoneGroupState":
            return f"<ZoneGroupState>{e(self.LAYOUT)}</ZoneGroupState>".encode()
        if action == "GetTransportInfo":
            state = "PLAYING" if ip == self.busy else "PAUSED_PLAYBACK" if ip == self.__dict__.get("halfway") else "STOPPED"
            return f"<CurrentTransportState>{state}</CurrentTransportState>".encode()
        if action == "GetPositionInfo":
            song = e(e("<item><dc:title>Song %d</dc:title><dc:creator>Us</dc:creator></item>" % self.__dict__.get("song", 1), quote=False))
            return f"<Track>{self.__dict__.get('song', 1)}</Track><TrackURI>x</TrackURI><TrackDuration>0:03:20</TrackDuration><RelTime>0:01:05</RelTime><TrackMetaData>{e(html.unescape(html.unescape(song)))}</TrackMetaData>".encode()
        self.told.append((ip, action, body))
        if action == self.__dict__.get("broken"):
            raise net.Refused(500, {})
        if action == "SetVolume":
            self.__dict__.setdefault("loud", {})[ip[-1]] = int(stereo.tag(body, "DesiredVolume"))
        if action in ("Next", "Previous"):
            self.song = self.__dict__.get("song", 1) + (1 if action == "Next" else -1)
        if action == "Play":
            self.busy = ip
        return f"<FirstTrackNumberEnqueued>{self.first}</FirstTrackNumberEnqueued>".encode()

    def test_shelf(self):
        d = sonos.Playlists().fetch(None)
        self.assertEqual([(p["id"], p["name"], p["kind"]) for p in d["playlists"]],
                         [("fv3", "* Aloha", "playlist"), ("sq7", "Mod", "playlist"), ("fv4", "WNYC", "station"), ("fv1", "Zither & Co", "playlist")])
        self.assertNotIn("SECRET", str(d))

    def test_play(self):
        self.assertEqual(stereo.play("fv1"), dict(room="Living Room", rooms=["Living Room", "Dining Room"], name="Zither & Co"))
        self.told = [t for t in self.told if t[1] not in ("SetVolume", "SetMute") and "x-rincon:" not in t[2]]
        self.assertEqual([a for _, a, _ in self.told], ["AddURIToQueue", "SetAVTransportURI", "Seek", "Play", "RemoveTrackRangeFromQueue"])
        self.assertIn("<EnqueuedURI>x-thing:1?sid=1&amp;sn=2</EnqueuedURI>", self.told[0][2])
        self.assertIn("SECRET", self.told[0][2])
        self.assertIn("x-rincon-queue:R1#0", self.told[1][2])
        self.assertIn("<Target>8</Target>", self.told[2][2])
        self.assertIn("<NumberOfTracks>7</NumberOfTracks>", self.told[4][2])

    def test_station_leaves_the_queue_alone(self):
        stereo.play("fv4")
        self.assertEqual([a for ip, a, b in self.told if "x-rincon:" not in b and a not in ("SetVolume", "SetMute")], ["SetAVTransportURI", "Play"])

    def test_trouble(self):
        with self.assertRaises(KeyError):
            stereo.play("fv2")                                # a song isn't on the shelf
        self.assertEqual(self.told, [])                     # so nobody moved
        self.broken = "AddURIToQueue"
        with self.assertRaises(ValueError):
            stereo.play("fv1")
        self.assertEqual(self.told[-1][1], "AddURIToQueue") # and the old queue's still there

    def test_over_the_web(self):
        import threading, urllib.error, urllib.request, web
        from runner import Runner
        with tempfile.TemporaryDirectory() as folder:
            server = web.serve(Runner({}, Store(folder)), "127.0.0.1", 0)
            threading.Thread(target=server.serve_forever, daemon=True).start()
            self.addCleanup(server.server_close); self.addCleanup(server.shutdown)
            post = lambda which: urllib.request.urlopen(f"http://127.0.0.1:{server.server_port}/v1/sonos/play/{which}", b"", timeout=5)
            self.assertIn(b"Living Room", post("fv1").read())
            stop = urllib.request.urlopen(f"http://127.0.0.1:{server.server_port}/v1/sonos/toggle", b"", timeout=5)
            self.assertFalse(json.loads(stop.read())["playing"])
            for songs, code in (("1", 200), ("-2", 200), ("20", 200), ("0", 404), ("21", 404), ("99", 404), ("--1", 404)):
                try:
                    got = urllib.request.urlopen(f"http://127.0.0.1:{server.server_port}/v1/sonos/skip/{songs}", b"", timeout=5).status
                except urllib.error.HTTPError as e:
                    got = e.code
                self.assertEqual(got, code, songs)
            for which in ("fv2", "x", "fv1/../2"):
                with self.assertRaises(urllib.error.HTTPError) as e:
                    post(which)
                self.assertEqual(e.exception.code, 404)
            self.broken = "Play"
            with self.assertRaises(urllib.error.HTTPError) as e:
                post("fv1")
            self.assertEqual(e.exception.code, 502)


class AroundTown(unittest.TestCase):
    def test_what_kind_of_day_it_is(self):
        from feeds import city_day
        row = lambda name, special="": dict(CalendarName=name, WeekDayRecordName="IN EFFECT", WeekDayContentFormat="On  weekdays.", SaturdayRecordName="SAT", SaturdayContentFormat="s", SundayRecordName="NOT IN EFFECT",
                                            SundayContentFormat="Not today.", CalendarDetailStatus=special, CalendarDetailName="A Holiday" if special else "", CalendarDetailMessage="It is suspended." if special else "")
        page = json.dumps(dict(results=[row("Alternate Side Parking", "SUSPENDED"), row("Collections"), row("Schools"), row("Something new")]))
        got = city_day.read(page, dt.date(2026, 12, 25))
        self.assertEqual(got["parking"], dict(status="SUSPENDED", words="It is suspended.", why="A Holiday"))
        self.assertEqual(got["trash"], dict(status="IN EFFECT", words="On weekdays.", why=""))
        self.assertEqual(city_day.read(page, dt.date(2026, 12, 27))["schools"]["status"], "NOT IN EFFECT")
        with self.assertRaises(ValueError):
            city_day.read(json.dumps(dict(results=[row("Schools")])), dt.date(2026, 12, 25))

    def test_events(self):
        from feeds import events
        row = dict(event_name="Polar  Bear Plunge", event_type="Special Event", event_borough="Brooklyn", event_location="Coney Island: Boardwalk", street_closure_type="N/A", a="2027-01-01T10:00:00.000", b="2027-01-01T14:00:00.000", n="1")
        got = events.events([row, dict(row, event_name="A Parade", street_closure_type="Full Street Closure", a="2026-12-31T10:00:00.000", n="3"), dict(event_type="no name")])
        self.assertEqual([(e["name"], e["closes"], e["days"]) for e in got], [("A Parade", "Full Street Closure", 3), ("Polar Bear Plunge", "", 1)])
        self.assertEqual(got[1]["ends"] - got[1]["starts"], 4 * 3600)

    def test_gasoline(self):
        from feeds import gasoline
        page = ("<tr><td class='B6'>&nbsp;&nbsp;2026-Nov</td><td class='B5'>11/30&nbsp;</td><td class='B3'>3.678&nbsp;</td><td class='B5'>&nbsp;</td><td class='B3'>&nbsp;</td></tr>\n"
                "<tr><td class='B6'>&nbsp;&nbsp;2026-Dec</td><td class='B5'>12/07&nbsp;</td>\n<td class='B3'>3.573&nbsp;</td><td class='B5'>12/14&nbsp;</td><td class='B3'></td></tr>")
        self.assertEqual(gasoline.weeks(page), [("2026-11-30", 3.678), ("2026-12-07", 3.573)])
        with self.assertRaises(ValueError):
            gasoline.weeks("<html>Sorry</html>")

    def test_rats(self):
        from feeds import rats
        row = lambda house, day, result, kind="Initial": dict(house_number=house, street_name="CHERRY STREET", inspection_date=f"2026-12-{day}T10:00:00.000", result=result, inspection_type=kind)
        got = rats.reports([row("1", "20", "Passed", "Compliance"), row("1", "02", "Failed for Rat Activity"), row("2", "10", "Failed for Rat Activity and Other Reason", "Compliance"),
                            row("3", "11", "Failed for Rat Activity"), row("4", "11", "Failed for Other Reason"), row("3", "12", "Bait applied", "Treatments"), dict(inspection_date="2026-12-01")])
        self.assertEqual({k: got[k] for k in ("looked", "passed", "found", "baited")}, dict(looked=4, passed=1, found=2, baited=1))
        self.assertEqual(got["rats"], [dict(address="3 Cherry Street", date="2026-12-11", again=False), dict(address="2 Cherry Street", date="2026-12-10", again=True)])

    def test_lottery(self):
        from feeds import lottery
        self.assertEqual(lottery.drawing("powerball", dict(winning_numbers="31 41 46 55 64 19")), dict(numbers=[31, 41, 46, 55, 64], bonus=19))
        self.assertEqual(lottery.drawing("mega_millions", dict(winning_numbers="13 17 20 32 50", mega_ball="20")), dict(numbers=[13, 17, 20, 32, 50], bonus=20))
        self.assertEqual(lottery.drawing("take_5", dict(midday_winning_numbers="03 04 05 33 39")), dict(numbers=[3, 4, 5, 33, 39], bonus=None))
        self.assertEqual(lottery.drawing("numbers", dict(evening_daily="45", midday_daily="462")), dict(numbers=[0, 4, 5], bonus=None))
        with self.assertRaises(ValueError):
            lottery.drawing("take_5", {})

    def test_odd_news(self):
        rss = """<rss><channel><item><title>Watch: &#039;Yogurt&#039; the pig</title><description>&lt;img src="x"&gt; A pig &amp;amp; a deputy.</description><pubDate>Thu, 24 Dec 2026 11:41:08 -0500</pubDate></item></channel></rss>"""
        self.assertEqual(reading.odd(rss), [dict(title="'Yogurt' the pig", words="A pig & a deputy.", sent=1798130468)])

    def test_the_citys_website(self):
        page = """<p id="pubDate">12/25/2026 13:36:16</p><h3 id="title">Notify NYC - Planned Flyover - 12/26 (MN)</h3><p id="message">
            Seven F-16&#39;s. &#xA;&#xA;Look  up.</p>"""
        got, = city_alerts.posted(page)
        self.assertEqual((got["headline"], got["text"], got["words"], got["sent"]), ("Planned Flyover - 12/26 (MN)", "Seven F-16's.\n\nLook up.", "Seven F-16's. Look up.", 1798223776))

    def test_the_weather_map(self):
        from feeds import weather_map
        f = lambda feat, kind, at, day="Sun Morning Dec 27 2026": dict(properties=dict(feat=feat, popupconte=f"{feat}: {day}<br>"), geometry=dict(type=kind, coordinates=at))
        here, far = [[-74, 41], [-73, 42]], [[-120, 41], [-121, 42]]
        got = weather_map.day({1: [f("High Valid", "Point", [-75, 42]), f("Low Valid", "Point", [-122, 42])], 2: [f("Cold Front Valid", "MultiLineString", [here, far]), f("Trough Valid", "LineString", here), f("Dryline Valid", "LineString", here)],
                               3: [], 5: [f("Day 2 Rain/Snow Area Issued by WPC", "Polygon", [here])]})
        self.assertEqual((got["date"], got["centers"], [(x["kind"], x["path"]) for x in got["fronts"]], [(a["kind"], a["rings"]) for a in got["areas"]]),
                         ("2026-12-27", [dict(kind="high", lon=-75, lat=42)], [("cold", here), ("trough", here)], [("mixed", [here])]))
        self.assertIsNone(weather_map.day({1: [], 2: []})["date"])

    def test_the_weekly_list_of_closures(self):
        page = """Citywide Events Calendar <h2>Weekly Traffic Advisory</h2><ul><li><a>Bronx</a></li></ul><h2>Bronx</h2><strong>A Bridge</strong><p>As of May 1st, 2026, through <strong>May 9, 2026</strong>, one lane.</p>
            <!-- <strong>Old</strong><p>x</p> --><h3>Festivals, Parades and Events</h3><h4>Fair</h4><p>Closed.</p><strong>Where</strong><ul><li>All over</li></ul><h2>Queens</h2><strong>B</strong><p>Shut.</p>"""
        got = streets.closures(page)
        self.assertEqual([(c["area"], c["place"], c["words"], c["event"]) for c in got], [("Bronx", "A Bridge", "As of May 1st, 2026, through May 9, 2026, one lane.", False),
                                                                                       ("Bronx", "Fair", "Closed.\nWhere\n- All over", True), ("Queens", "B", "Shut.", False)])
        with self.assertRaises(ValueError):
            streets.closures("<h1>Not here</h1>")
        day = dt.date(2026, 5, 10)
        self.assertEqual([streets.over(w, day) for w in (got[0]["words"], "Starting May 1, 2026, and is expected to continue through the end of 2027.", "On May 9, 2026, at noon.", "Until May 10, 2026.", "Closed.")], [True, False, True, False, False])

    def test_a_parades_route(self):
        self.assertEqual([streets.street(s) for s in ("EAST  106 STREET", "THIRD AVENUE", "5th Avenue", "BROADWAY", "PARK AVENUE SOUTH", "BAY RIDGE PARKWAY", "80 ST")], ["E 106 ST", "3 AVE", "5 AVE", "BROADWAY", "PARK AVE S", "BAY RIDGE PKWY", "80 ST"])
        self.assertEqual(streets.legs("8401 RIDGE BOULEVARD, 1 AVENUE between EAST 1 STREET and EAST 2 STREET, 1 AVENUE between EAST 1 STREET and EAST 2 STREET"), [("1 AVE", "E 1 ST", "E 2 ST")])
        block = lambda name, *points: dict(full_street_name=name, the_geom=dict(coordinates=[[(-73.9 + x * .002, 40.7 + y * .002) for x, y in points]]))
        roads = streets.Roads([block("1 AVE", (0, 0), (0, 1)), block("1 AVE", (0, 2), (0, 1)), block("E  1 ST", (-1, 0), (0, 0)), block("E  1 ST", (0, 0), (1, 0)), block("E  2 ST", (0, 2), (1, 2)), block("FAR ST", (9, 9), (9, 8))])
        got = streets.route([("1 AVE", "E 1 ST", "E 2 ST"), ("E 1 ST", "1 AVE", "2 AVE")], roads)
        self.assertEqual([(a, len(way)) for a, way in got], [("1 AVE", 3)])                    # there's no 2nd Avenue on this map
        roads.lines["2 AVE"] = [[(-73.898, 40.7), (-73.898, 40.71)]]
        got = streets.route([("1 AVE", "E 1 ST", "E 2 ST"), ("E 1 ST", "2 AVE", "1 AVE")], roads)
        self.assertEqual([way[0] for _, way in got], [(-73.9, 40.704), (-73.9, 40.7)])         # it starts at the far end, and goes on from there
        self.assertEqual(streets.route([("FAR ST", "1 AVE", "E 1 ST")], roads), [])

    def test_the_citys_messages_are_kept_for_looking_back(self):
        import tempfile
        with tempfile.TemporaryDirectory() as folder:
            store, now = Store(folder), time.time()
            said = lambda n, ago: dict(headline=f"No. {n}", sent=round(now - ago))
            feed, some = city_alerts.CityAlerts(), [said(1, 3600), said(2, 40 * 86400)]
            with mock.patch.object(city_alerts, "english", lambda rss: [("u1", now - 3600)]), mock.patch.object(city_alerts, "read", lambda cap: some[0]), mock.patch.object(city_alerts.net, "get", lambda *a, **k: b""):
                self.assertEqual([len(feed.fetch(store)[k]) for k in ("alerts", "recent")], [1, 1])
            store.cache("city_alerts_log", some)
            with mock.patch.object(city_alerts, "english", lambda rss: []), mock.patch.object(city_alerts.net, "get", lambda *a, **k: b""):
                got = feed.fetch(store)                     # they've taken it down, but we remember. Not for ever
            self.assertEqual((got["alerts"], [a["headline"] for a in got["recent"]]), ([], ["No. 1"]))


class TowerLights(unittest.TestCase):
    def test_nights(self):
        from feeds import tower
        page = json.dumps(json.dumps(dict(x=[
            {"date": "2026-12-24", "title": "Red and \"Green\"", "description": "In Celebration of  Christmas", "colorBar": "linear-gradient(90deg, #ff0000 0%, #00aa33 100%)"},
            {"date": "2026-12-23", "title": "Signature White", "description": "The usual lights", "colorBar": "var(--grayscale-700, #404040)"},
            {"date": "2026-12-31", "title": "Multi-Colored Sparkle", "description": "New Year", "colorBar": "var(--grayscale-700, #404040)"}]), separators=(",", ":")))
        got = tower.nights("<script>" + page + "</script>")
        self.assertEqual([(n["date"][-2:], n["title"], n["why"], n["colors"]) for n in got],
                         [("23", "Signature White", "", ["white"]), ("24", 'Red and "Green"', "In Celebration of Christmas", ["red", "green"]), ("31", "Multi-Colored Sparkle", "New Year", ["red", "yellow", "green", "blue"])])
        self.assertEqual([tower.color(*c) for c in ((255, 0, 0), (0, 40, 255), (255, 255, 0), (240, 240, 240), (128, 0, 200), (0, 0, 0))], ["red", "blue", "yellow", "white", "purple", "black"])


class Trailways(unittest.TestCase):
    TABLES = {
        "stops": "stop_id,stop_name\nNYNYCPABT,New York (Port Authority Bus Terminal)\nX,Ridgewood\nNYNPZPKRD,New Paltz (Park & Ride)\nNYNPZNPLT,New Paltz\nK,Kingston\n",
        "trips": "route_id,service_id,trip_id\nADT_P1,daily,up\nADT_P2,daily,down\nADT_P3,extra,extra\nADT_P4,daily,past\n",
        "stop_times": "trip_id,arrival_time,departure_time,stop_id,stop_sequence,pickup_type,drop_off_type\n"
                      "up,22:30:00,22:30:00,NYNYCPABT,1,0,1\nup,24:10:00,24:10:00,NYNPZNPLT,10,0,0\nup,24:00:00,24:05:00,NYNPZPKRD,9,0,0\nup,24:40:00,24:40:00,K,11,1,0\n"
                      "down,07:00:00,07:00:00,NYNPZNPLT,1,0,0\ndown,07:10:00,07:10:00,NYNPZPKRD,2,0,0\ndown,08:40:00,08:40:00,NYNYCPABT,3,1,0\n"
                      "extra,12:00:00,12:00:00,NYNYCPABT,1,0,1\nextra,13:30:00,13:30:00,NYNPZPKRD,2,0,0\npast,12:00:00,12:00:00,NYNYCPABT,1,0,1\npast,13:30:00,13:30:00,NYNPZNPLT,2,0,1\n",
        "calendar": "service_id,monday,tuesday,wednesday,thursday,friday,saturday,sunday,start_date,end_date\ndaily,1,1,1,1,1,1,1,20261201,20261225\n",
        "calendar_dates": "service_id,date,exception_type\ndaily,20261225,2\nextra,20261225,1\n"}

    def test_the_timetable(self):
        import csv
        import io
        from feeds import trailways
        got = trailways.timetable({k: list(csv.DictReader(io.StringIO(v))) for k, v in self.TABLES.items()}, dt.date(2026, 12, 24), 3)
        self.assertEqual([b["bus"] for b in got["north"]], ["P1", "P3"])               # P4 doesn't let anyone off, and the 26th has none
        self.assertEqual([b["bus"] for b in got["south"]], ["P2"])
        late = got["north"][0]
        self.assertEqual([s["name"] for s in late["stops"]], ["Port Authority", "Park & Ride", "New Paltz"])
        self.assertEqual(dt.datetime.fromtimestamp(late["arrives"], places.ZONE).strftime("%d %H:%M"), "25 00:10")

    def test_only_parts_of_the_file(self):
        """A large zip is read without getting all of it."""
        import io
        import zipfile
        from feeds import trailways
        whole = io.BytesIO()
        with zipfile.ZipFile(whole, "w") as z:
            for name, text in self.TABLES.items():
                z.writestr(name + ".txt", text)
                z.writestr("shapes_%s.txt" % name, os.urandom(300000))
        body, asked = whole.getvalue(), []

        def get(url, timeout=20, headers=None):
            a, b = headers["Range"][6:].split("-")
            part = body[-int(b):] if not a else body[int(a):int(b) + 1]
            asked.append(len(part))
            return part
        with mock.patch.object(net, "get", get), mock.patch.object(trailways, "today", lambda: dt.date(2026, 12, 24)):
            got = trailways.Trailways().fetch(None)
        self.assertEqual(len(got["north"]), 3)
        self.assertLess(sum(asked), len(body) / 4)
        with mock.patch.object(net, "get", lambda *a, **k: b"<html>Sorry</html>"):
            self.assertRaises(ValueError, trailways.Trailways().fetch, None)


class Cameras(unittest.TestCase):
    ID = "42799ffa-1718-43ff-947f-9b678cbf41c5"

    def test_the_list(self):
        from feeds import cameras
        one = dict(id=self.ID, name="Grand St.  @ Clinton St", latitude=40.7159, longitude=-73.98716, area="Manhattan", isOnline="true", imageUrl="https://elsewhere.example/")
        self.assertEqual(cameras.listed([one]), [dict(id=self.ID, name="Grand St. @ Clinton St", lat=40.7159, lon=-73.98716, borough="Manhattan")])
        for bad in dict(isOnline="false"), dict(id="../../secret"), dict(latitude=0, longitude=0), dict(name=" "):
            self.assertEqual(cameras.listed([dict(one, **bad)]), [], bad)
        with mock.patch.object(net, "get_json", lambda url: [one]), self.assertRaises(ValueError):
            cameras.Cameras().fetch(None)                   # one camera in all of New York: the last list is better

    def test_a_picture_only_from_a_camera(self):
        from feeds import cameras
        asked, body, c = [], [b"\xff\xd8\xff..."], cameras.Lookout()

        def get(url, *a):
            asked.append(url)
            if isinstance(body[0], Exception):
                raise body[0]
            return body[0]
        with mock.patch.object(net, "get", get):
            for bad in "", "x", "../../etc/passwd", self.ID + "/../..", self.ID.upper():
                self.assertIsNone(c.picture(bad))
            self.assertEqual(asked, [])
            self.assertEqual((c.picture(self.ID), c.picture(self.ID)), (body[0],) * 2)
            self.assertEqual(asked, [f"{cameras.SITE}/{self.ID}/image"])                        # the second one's still fresh
            with mock.patch.object(cameras, "FRESH", 0):
                body[0] = b"\x89PNG..."
                self.assertIsNone(c.picture(self.ID))       # the sign that says it's being repaired
                body[0] = net.Refused(404, {})
                self.assertIsNone(c.picture(self.ID))
                body[0] = net.Refused(503, {})
                self.assertRaises(ValueError, c.picture, self.ID)
                body[0] = b"\xff\xd8\xff" + bytes(cameras.HEAVY)
                self.assertRaises(ValueError, c.picture, self.ID)
                body[0] = b"\xff\xd8\xff"
                for n in range(30):
                    c.picture(f"{n:08x}{self.ID[8:]}")
            self.assertEqual(len(c.kept), cameras.KEPT)


class Surplus(unittest.TestCase):
    ROW = dict(saleNo="41-QSC-I-27-123", lotNo="001", itemName="LASER  ENERGY SENSOR", highBidAmount=25, biddersCount=2, auctionStatus="Active", aucStartDt="2026-12-20T00:00:00", aucEndDt="2027-01-04T00:00:00",
               propertyCity="Danville", propertyState="IL", bureauName="Bureau of Prisons", imageURL="https://elsewhere.example/a.jpg",
               lotInfo="<p>Overview</p><p>One sensor &amp; its case.</p><ul><li>It hums.</li></ul><p>Contact Pat Doe at 555-555-0100.</p><p>Write to pat@prison.example</p><p>Removal: bring a truck.</p><p>Terms</p>")

    def test_the_list(self):
        from feeds import surplus
        with mock.patch("builtins.print"):
            got = surplus.listed([self.ROW, dict(self.ROW, lotNo="002", aucEndDt=None), dict(self.ROW, lotNo="\u00e9"), dict(self.ROW, lotNo="004", itemName=" "), {}, dict(self.ROW, lotNo="005", auctionStatus="Preview", highBidAmount=None, biddersCount=None, lotInfo=None, imageURL="")])
        self.assertEqual(got[0], dict(id="41QSCI27123001", name="LASER ENERGY SENSOR", bid=25.0, bidders=2, open=True, starts="2026-12-20", ends="2027-01-04", city="Danville", state="IL", agency="Bureau of Prisons",
                                      about=["One sensor & its case.", "It hums."], picture=True))
        self.assertEqual([(l["id"], l["bid"], l["open"], l["about"], l["picture"]) for l in got[1:]], [("41QSCI27123005", 0, False, [], False)])

    def test_the_key_stays_ours(self):
        from feeds import surplus
        asked = []

        def get(url, *a, headers=None):
            asked.append((url, headers))
            return dict(Results=[dict(self.ROW, lotNo=f"{n:03d}") for n in range(self.many)])
        with mock.patch.dict(os.environ, DATA_GOV_KEY="sesame"), mock.patch.object(net, "get_json", get):
            self.many = 30
            self.assertEqual(surplus.Surplus().off(), "")
            self.assertEqual(len(surplus.Surplus().fetch(None)["lots"]), 30)
            self.assertNotIn("sesame", asked[0][0])
            self.assertEqual(asked[0][1], {"X-Api-Key": "sesame"})
            self.assertNotIn("sesame", net.clean(ValueError("sesame")))
            self.many = 3
            self.assertRaises(ValueError, surplus.Surplus().fetch, None)                        # the last list is better
        with mock.patch.dict(os.environ, DATA_GOV_KEY=""):
            self.assertIn("DATA_GOV_KEY", surplus.Surplus().off())

    def test_a_picture_only_of_a_lot(self):
        from feeds import surplus
        asked, body, c = [], [b"\xff\xd8\xff..."], surplus.Catalog()

        def get(url, *a):
            asked.append(url)
            if isinstance(body[0], Exception):
                raise body[0]
            return body[0]
        with mock.patch.object(net, "get", get):
            for bad in "", "x", "../../etc/passwd", "41QSCI27123001/..", "41qsci27123001":
                self.assertIsNone(c.picture(bad))
            self.assertEqual(asked, [])
            self.assertEqual((c.picture("41QSCI27123001"), c.picture("41QSCI27123001")), (body[0],) * 2)
            self.assertEqual(asked, [surplus.PICTURES + "41QSCI27123001.jpg"])
            body[0] = b"\x89PNG..."
            self.assertEqual(c.picture("41QSCI27123002"), body[0])
            for n, no in enumerate((net.Refused(404, {}), net.Refused(403, {}), b"<html>")):
                body[0] = no
                self.assertIsNone(c.picture(f"41QSCI2712301{n}"))
            body[0] = net.Refused(500, {})
            self.assertRaises(ValueError, c.picture, "41QSCI27123020")
            body[0] = b"\xff\xd8\xff" + bytes(surplus.HEAVY)
            self.assertRaises(ValueError, c.picture, "41QSCI27123020")
            body[0] = b"\xff\xd8\xff"
            for n in range(60):
                c.picture(f"41QSCI27200{n:03d}")
            self.assertEqual(len(c.kept), surplus.KEPT)


class Corner(unittest.TestCase):
    def test_the_counts(self):
        from feeds import corner
        way = lambda a, b, bad: dict(code=f"{a[0].upper()}>{b[0].upper()}", illegal=bad, **{"from": a, "to": b})
        hour = dict(t="2026-12-26T01:00:00Z", total=590, illegal=12)
        d = dict(generated_at="2026-12-26T23:05:12Z", movements=[way("east", "north", True), way("west", "north", True), way("east", "west", False), way("north", "north", True)],
                 ranges={"24h": dict(total=10908, illegal=291, buckets=[hour, dict(hour, total=None, illegal=None)]),
                         "30d": dict(total=280748, illegal=9625, movements={"E>N": 8724, "W>N": 901, "E>W": 119622, "N>N": 2, "W>W": 1})},
                 illegal_by_hour=dict(window_days=28, cells=[[1] * 24] * 7))
        got = corner.counts(d)
        self.assertEqual((got["vehicles"], got["illegal"], got["as_of"]), (10908, 291, 1798326312))
        self.assertEqual(got["month"]["turns"], dict(right=8724, left=901, u=3))
        self.assertEqual(got["hours"], [dict(time=1798246800, vehicles=590, illegal=12), dict(time=1798246800, vehicles=0, illegal=0)])
        with self.assertRaises(ValueError):
            corner.counts(dict(d, illegal_by_hour=dict(window_days=28, cells=[[1] * 24] * 6)))

    def test_only_its_own_video(self):
        from feeds import corner
        got = corner.pieces("""#EXTM3U
#EXTINF:3.04,
https://traffi.skcfi.dev/hls/segment1a_1.ts
/hls/segment1a_2.ts
segment1a_3.ts
https://elsewhere.example/hls/segment1a_4.ts
https://traffi.skcfi.dev.example/hls/segment1a_5.ts
https://traffi.skcfi.dev/hls/../secret_6.ts
file:///etc/passwd
""")
        self.assertEqual([n for n, _ in got], ["segment1a_1", "segment1a_2", "segment1a_3"])
        self.assertTrue(all(url == f"{corner.SITE}/hls/{n}.ts" for n, url in got))

    def test_the_camera_fetches_each_piece_once(self):
        from feeds import corner
        asked, c = [], corner.Camera()

        def get(url, *a):
            asked.append(url)
            return "\n".join(f"/hls/s_{n}.ts" for n in range(20)).encode() if url == corner.LIST else b"film"
        with mock.patch.object(net, "get", get), mock.patch.object(corner, "strip", lambda body: b"jpeg"):
            self.assertIsNone(c.piece("s_19"))              # nobody's looked at the list yet
            self.assertEqual(asked, [])
            self.assertEqual(c.live()["pieces"], [f"s_{n}" for n in range(12, 20)])
            c.live()
            self.assertEqual(len(asked), 1)                 # the list's good for a moment
            self.assertEqual((c.piece("s_19"), c.piece("s_19"), c.piece("s_1")), (b"jpeg", b"jpeg", None))
            self.assertEqual(len(asked), 2)
            for n in range(12, 20):
                c.piece(f"s_{n}")
            self.assertEqual(len(c.kept), corner.KEPT)
            with mock.patch.object(corner, "strip", side_effect=RuntimeError("bad film")), self.assertRaises(ValueError):
                c.piece("s_12")

    def test_video_becomes_a_strip(self):
        try:
            import av
        except ImportError:
            self.skipTest("the video library's only in the container")
        from feeds import corner

        def film(codec):
            to = io.BytesIO()
            with av.open(to, "w", format="mpegts") as f:
                s = f.add_stream(codec, rate=24)
                s.codec_context.width, s.codec_context.height, s.codec_context.pix_fmt = 432, 240, "yuv420p"
                for k in range(48):
                    f.mux(s.encode(av.VideoFrame.from_ndarray(np.full((240, 432, 3), k * 5, np.uint8), format="rgb24")))
                f.mux(s.encode())
            return to.getvalue()
        im = Image.open(io.BytesIO(corner.strip(film("libx264"))))
        self.assertEqual(im.size, (432, 240 * 24))          # 2 seconds, at half the speed
        self.assertLess(im.getpixel((200, 100))[0], im.getpixel((200, 240 * 23))[0])
        for bad in film("mpeg2video"), b"not a film", b"":
            with self.assertRaises(Exception):
                corner.strip(bad)


class Lifts(unittest.TestCase):
    def test_only_whats_broken_now(self):
        from feeds import lifts
        o = dict(station="Court Sq", trainno="E/G/LIRR", equipmenttype="ES", serving="up", outagedate="12/25/2026 10:19:00 AM", estimatedreturntoservice="", reason="Repair", isupcomingoutage="N")
        got = lifts.broken([o, dict(o, isupcomingoutage="Y"), dict(o, equipmenttype="EL", outagedate="12/25/2026 11:00:00 AM")])
        self.assertEqual([(g["kind"], g["lines"], g["until"]) for g in got], [("elevator", ["E", "G", "LIRR"], None), ("escalator", ["E", "G", "LIRR"], None)])
        self.assertEqual(dt.datetime.fromtimestamp(got[1]["since"], UTC).hour, 15)
        self.assertEqual(lifts.street("60 EAST   93 STREET"), "60 East 93 Street")


class Bets(unittest.TestCase):
    def test_kalshis_prices_are_odds(self):
        from feeds import bets
        market = lambda name, bid, ask, last=0, before=0: dict(yes_subtitle=name, yes_bid=bid, yes_ask=ask, last_price=last, previous_price=before)
        event = lambda title, *markets: dict(event_title=title, category="Sports", total_volume=5, markets=list(markets))
        game, steps, over, wide = bets.kalshi(dict(current_page=[
            event("A vs B", market("A", 38, 39, 39, 35), market("B", 62, 63, 63)), event("Price?", market("$1 or above", 60, 62), market("$2 or above", 40, 42), market("$3 or above", 5, 6)),
            event("Settled", market("A", 99, 100, 100), market("B", 0, 1, 1)), event("Quiet", market("Mars", 5, 60, 12)), event("Nobody")]) )[:4] + [None] * 1
        self.assertEqual([(o["name"], o["pct"], o["change"]) for o in game["outcomes"]], [("B", 62.5, None), ("A", 38.5, 4)])
        self.assertTrue(game["one"])
        self.assertFalse(steps["one"])                      # it can be above both
        self.assertEqual(steps["outcomes"][0]["name"], "$2 or above")                  # the closest call
        self.assertEqual((over["title"], over["outcomes"][0]["name"], over["outcomes"][0]["pct"]), ("Quiet", "Yes", 12))      # nobody's between 5 and 60, so the last price
        self.assertIsNone(wide)

    def test_polymarkets(self):
        from feeds import bets
        m = dict(groupItemTitle="Up", outcomePrices='["0.355", "0.645"]', oneDayPriceChange=-.09, active=True)
        got = bets.polymarket([dict(title="Which?", negRisk=True, volume=9.6, tags=[dict(label="Crypto")], markets=[m, dict(m, groupItemTitle="Down", outcomePrices='["0.6", "0.4"]'), dict(m, outcomePrices=None), dict(m, closed=True)]),
                               dict(title="Done?", volume=1, markets=[dict(m, outcomePrices='["0.0005", "0.9995"]')])])
        self.assertEqual(len(got), 1)
        self.assertEqual(([o["name"] for o in got[0]["outcomes"]], got[0]["one"], got[0]["kind"], got[0]["volume"], got[0]["outcomes"][1]["change"]), (["Down", "Up"], True, "crypto", 10, -9))

    def test_one_house_will_do(self):
        from feeds import bets
        page = dict(current_page=[dict(event_title=f"{w} vs C", category=w, markets=[dict(yes_subtitle="x", last_price=40)]) for w in "AAB"])
        with mock.patch("net.get_json", side_effect=lambda url, *_: page if "kalshi" in url else (_ for _ in ()).throw(OSError("no"))):
            self.assertEqual([b["title"] for b in bets.Bets().fetch(None)["bets"]], ["A vs C", "A vs C", "B vs C"])
        with mock.patch("net.get_json", side_effect=OSError("no")), self.assertRaises(OSError):
            bets.Bets().fetch(None)


class Inflation(unittest.TestCase):
    def test_sums(self):
        from feeds import inflation
        with open(os.path.join(os.path.dirname(inflation.__file__), "..", "data", "prices.json")) as f:
            old = json.load(f)
        reply = dict(status="REQUEST_SUCCEEDED", Results=dict(series=[
            dict(seriesID=inflation.EVERYTHING, data=[dict(year="2026", period="M12", value="340.0"), dict(year="2026", period="M13", value="1"), dict(year="2025", period="M10", value="-")]),
            dict(seriesID="APU0000708111", data=[dict(year="2026", period="M12", value="2.3478")])]))
        d = inflation.work_out(old, inflation.read(reply))
        eggs, tv, house = (next(t for t in d["things"] if t["id"] == n) for n in ("eggs", "tv", "house"))
        self.assertEqual((d["year"], d["month"], d["rates"][-1][0], round(d["times"], 2)), (2026, 12, 2026, 2.99))
        self.assertAlmostEqual(eggs["times"], 3, 1)
        self.assertLess(tv["against"], .01)
        self.assertEqual(house["year"], 2023)                # against the prices of that year
        self.assertAlmostEqual(house["against"], 1.5, 1)
        with self.assertRaises(ValueError):
            inflation.read(dict(status="REQUEST_NOT_PROCESSED", message=["daily threshold"]))


class Comfort(unittest.TestCase):
    def test_the_last_day(self):
        at = lambda h, t=10, dew=5: dict(properties=dict(timestamp=(dt.datetime(2026, 12, 24, 12, tzinfo=UTC) - dt.timedelta(hours=h)).isoformat(), temperature=dict(value=t), dewpoint=dict(value=dew)))
        got = weather.recent(dict(features=[at(0), at(.2), at(1, None), at(2, 0, -10), at(24), at(25)]))
        self.assertEqual([(r["temperature_f"], r["dew_point_f"]) for r in got], [(50, 41), (32, 14), (50, 41)])
        self.assertEqual(weather.recent(dict(features=[])), [])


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

    def test_a_holiday_shows_the_last_day_with_prices(self):
        times = [*range(100, 110), *range(200, 210), 300]   # the third day has only one, and it's empty
        close = [*range(10), *range(20, 30), None]
        week = dict(timestamp=times, indicators=dict(quote=[dict(close=close, low=close, high=close)]),
                    meta=dict(chartPreviousClose=7, tradingPeriods=[[dict(start=a, end=a + 50)] for a in (100, 200, 300)], regularMarketTime=209, regularMarketPrice=29, exchangeTimezoneName="UTC"))
        prices, opens, closes, before = quotes.last_day(week)
        self.assertEqual((prices["close"], opens, closes, before), (list(range(20, 30)), 200, 250, 9))
        q = quotes.Quote("x", "X", "X")
        empty = dict(meta=dict(week["meta"], tradingPeriods=None), indicators=dict(quote=[{}]))
        with mock.patch.object(q, "_get", lambda span, step: empty if span == "1d" else week):
            self.assertEqual((q.fetch(None)["previous_close"], q.fetch(None)["opens"]), (9, 200))

    def test_ten_years_of_prices_are_asked_once_a_day(self):
        day = dict(timestamp=[1], indicators=dict(quote=[dict(close=[5], low=[4], high=[6])]),
                   meta=dict(tradingPeriods=[[dict(start=1, end=2)]], regularMarketTime=1, regularMarketPrice=5, chartPreviousClose=4, exchangeTimezoneName="UTC"))
        q, asked = quotes.Quote("x", "X", "X"), []
        with mock.patch.object(q, "_get", lambda span, step: asked.append(span) or day):
            self.assertEqual(q.fetch(None)["decade"]["close"], [5])
            q.fetch(None)
        self.assertEqual(asked, ["1d", "1y", "10y", "1d"])

    def test_adding_a_stock(self):
        from feeds import watched
        said = dict(quotes=[dict(symbol="AAPL-USD", quoteType="CRYPTOCURRENCY", shortname="x"), dict(symbol="AAPL", quoteType="EQUITY", longname="Apple Inc.")])
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(watched.net, "get_json", return_value=said) as asked:
            store = Store(folder)
            self.assertEqual(watched.add(store, " aapl "), dict(id="AAPL", name="Apple"))
            for words, wrong in (("AAPL", "on the list"), ("", "needs a name")):
                with self.assertRaisesRegex(watched.Unknown, wrong):
                    watched.add(store, words)
            asked.return_value = dict(quotes=[dict(symbol="^GSPC", quoteType="INDEX", shortname="S&P 500")])
            with self.assertRaisesRegex(watched.Unknown, "there already"):
                watched.add(store, "sp")
            asked.return_value = {}
            with self.assertRaisesRegex(watched.Unknown, "heard of"):
                watched.add(store, "zzzz")
            asked.return_value = dict(quotes=[dict(symbol="^DJI", quoteType="INDEX", shortname="Dow", longname="Longer")])
            self.assertEqual(watched.add(store, "dow"), dict(id="^DJI", name="Dow Jones"))
            f, facts = watched.Watched(), dict(price=1)
            with mock.patch.object(quotes.Quote, "fetch", lambda self, store: facts if self.symbol == "AAPL" else [][0]):
                self.assertEqual(f.fetch(store), dict(stocks=[dict(id="AAPL", name="Apple", price=1)]))          # the other one didn't answer
            with mock.patch.object(quotes.Quote, "fetch", side_effect=OSError("no")):
                self.assertEqual(len(f.fetch(store)["stocks"]), 1)                      # what it was, for a day
                f.last.clear()
                self.assertRaises(OSError, f.fetch, store)
            self.assertEqual(f.quotes["^DJI"].symbol, "%5EDJI")
            watched.drop(store, "AAPL"); watched.drop(store, "^DJI")
            self.assertRaises(KeyError, watched.drop, store, "AAPL")
            self.assertTrue(f.empty(f.fetch(store)))
        for name, short in (("Berkshire Hathaway Inc.", "Berkshire Hathaway"), ("The Coca-Cola Company", "The Coca-Cola"), ("Group", "Group"), ("Alphabet Inc. Holdings", "Alphabet"), ("Costco", "Costco"), ("Shell plc", "Shell")):
            self.assertEqual(watched.tidy(name), short)

    def test_yields(self):
        from feeds import yields
        head = "Date," + ",".join(f'"{n}"' for n in [*list(yields.LOANS)[:1], "1.5 Month", *list(yields.LOANS)[1:]])
        row = lambda day, first="1": f"{day},{first}," + ",".join(map(str, range(12)))
        got = yields.read("\n".join([head, row("12/24/2026"), row("12/18/2026"), row("12/17/2026"), row("12/16/2026", ""), row("01/02/2026")]))
        self.assertEqual(got["2026-12-24"], [1, *range(1, 12)])                         # not the one for a month and a half
        self.assertEqual([d for d, _ in yields.weekly(got)], ["2026-01-02", "2026-12-17", "2026-12-24"])

        def get(url, *a):
            if "2027" in url:
                raise net.Refused(404, {})
            return "\n".join([head, row("12/31/2026")]).encode()
        with mock.patch.object(yields.net, "get", get), mock.patch.object(yields, "today", return_value=dt.date(2027, 1, 1)):
            self.assertEqual(len(yields.Yields().fetch(None)["days"]), 1)                # a new year has none yet

    def test_economy(self):
        from feeds import economy
        months = {(y, m): 100 + 12 * (y - 2024) + m for y in (2024, 2025) for m in range(1, 13) if (y, m) != (2025, 10)}
        self.assertEqual(economy.yearly(months)[-2:], [[2025, 11, 10.8], [2025, 12, 10.7]])
        self.assertEqual([m for _, m, _ in economy.added(months)][-3:], [8, 9, 12])     # nobody counted in October
        self.assertEqual(economy.fred("observation_date,X\n2026-10-01,1.5\n2026-11-01,.\n"), [("2026-10-01", 1.5)])
        now = dt.datetime(2027, 1, 7, 9, tzinfo=economy.ZONE).timestamp()               # a Thursday, half an hour after
        soon = economy.coming(["2027-01-28T13:30:00+00:00", "2026-12-23T13:30:00+00:00"], now)
        self.assertEqual([(r["what"], dt.datetime.fromtimestamp(r["at"], economy.ZONE).strftime("%m-%d %H:%M"), r["month"]) for r in soon[:5]],
                         [("jobs", "01-08 08:30", 12), ("cpi", "01-13 08:30", 12), ("claims", "01-14 08:30", 12), ("ppi", "01-14 08:30", 12), ("pce", "01-28 08:30", 12)])
        f = economy.Economy()
        f.times = [soon[0]["at"]]
        at = soon[0]["at"]
        self.assertEqual([f.next(t) - at for t in (at - 60, at + 120, at + 1200, at + 1201)], [120, 1200, 3600, 3600])
        self.assertEqual(f.next(at + 10800), at + 10800 + f.every)
        self.assertTrue(all(len(days) == 12 and days == sorted(days) and all(dt.date.fromisoformat(d).weekday() < 5 for d in days) for days in economy.BUREAU.values()))

    def test_history_puts_the_pictured_one_first(self):
        page = dict(titles=dict(normalized="T"), thumbnail=dict(source="http://p"))
        got = history.stories(dict(selected=[dict(year=1, text="No picture.", pages=[{}]), dict(year=2, text="A.", pages=[page]),
                                             dict(year=3, text="B (statue pictured) fell.", pages=[page])]))
        self.assertEqual([(s["year"], s["text"]) for s in got], [(3, "B fell."), (2, "A."), (1, "No picture.")])

    def test_history_has_the_page_about_it(self):
        page = lambda name, said: dict(titles=dict(normalized=name), extract=said, content_urls=dict(desktop=dict(page="https://" + name)))
        got, = history.stories(dict(selected=[dict(year=2018, text="Netflix released it.", pages=[page("Netflix", "It streams."), page("Bandersnatch", "A film from 2018.")])]))
        self.assertEqual((got["about"], got["words"], got["link"]), ("Bandersnatch", "A film from 2018.", "https://Bandersnatch"))
        got, = history.stories(dict(selected=[dict(year=1943, text="World War II: They took Ortona.", pages=[page("World War II", "It ended in 1945, not 1943."), page("Ortona", "A town.")])]))
        self.assertEqual(got["about"], "Ortona")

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


class Following(unittest.TestCase):
    """Flights we're waiting for."""
    TODAY = dt.date(2026, 12, 26)
    EWR, HND = (dict(code=c, city=city, lat=lat, lon=lon) for c, city, lat, lon in (("EWR", "Newark", 40.693, -74.169), ("HND", "Tokyo", 35.552, 139.78)))

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.store, self.now, self.sky, self.said = Store(folder.name), 1801915200, None, []            # noon UTC, Feb 6, 2027
        for what, how in (("feeds.tracker.net.get", lambda *a, **k: "\n".join(map(json.dumps, self.said)).encode()), ("feeds.tracker.time.time", lambda: self.now),
                          ("feeds.tracker.flights.routes", lambda cs, store: {c: [self.EWR, self.HND] if c == "UAL131" else None for c in cs}),
                          ("feeds.tracker.flights.adsb", lambda path: dict(planes=[dict(self.sky, flight="UAL131 ")] if self.sky else [])),
                          ("feeds.tracker.net.get_json", lambda *a, **k: dict(ac=[])), ("feeds.tracker.messages.radio.about", lambda *a: dict(messages=self.heard))):
            p = mock.patch(what, side_effect=how)
            p.start()
            self.addCleanup(p.stop)
        self.heard = []
        env = mock.patch.dict(os.environ, NTFY_FLIGHTS="not-really")
        env.start()
        self.addCleanup(env.stop)

    def say(self, text, name="a", **k):
        self.said.append(dict(dict(event="message", id=name, time=int(self.now), message=text), **k))

    def look(self, **sky):
        """What the feed says two minutes later, with the plane there."""
        self.now += 120
        self.sky = dict(dict(hex="a1", r="N1", t="B77W", seen_pos=0, gs=0), **sky) if sky else None
        return tracker.Tracker().fetch(self.store)["flights"]

    def test_what_somebody_wrote(self):
        for text, want in (("2027/02/06 UA131 Bee Return", ("2027-02-06", None, "UA 131", "UAL131", "Bee Return")), ("2027-2-6 18:45 ua 131", ("2027-02-06", "18:45", "UA 131", "UAL131", "")),
                           ("1/3 6:45 pm B61234 Home", ("2027-01-03", "18:45", "B6 1234", "JBU1234", "Home")), ("12/25 AA100", ("2026-12-25", None, "AA 100", "AAL100", "")),
                           ("tomorrow DAL2 Hi 5", ("2026-12-27", None, "DAL 2", "DAL2", "Hi 5"))):
            f = tracker.read(text, self.TODAY)
            self.assertEqual(tuple(f[k] for k in ("date", "time", "flight", "callsign", "note")), want)
        for text in ("", "UA131", "2027/02/30 UA131", "2/6 dinner", "2027/02/06", "2/6 25:00 UA131 x"):
            self.assertIsNone(tracker.read(text, self.TODAY), text)

    def test_from_the_ticket_to_the_gate(self):
        self.say("2027/02/06 9:00 UA131 Bee Return")
        f, = self.look()
        self.assertEqual((f["state"], f["departs_how"], f["from"]["code"], f["to"]["city"], f["note"]), ("waiting", "given", "EWR", "Tokyo", "Bee Return"))
        self.assertEqual((f["departs"], f["from"]["utc_offset_s"], f["to"]["utc_offset_s"]), (1801915200 + 2 * 3600, -5 * 3600, 9 * 3600))
        self.assertTrue(12 < (f["arrives"] - f["departs"]) / 3600 < 15)
        self.now = f["departs"]
        f, = self.look(lat=40.69, lon=-74.17, alt_baro="ground")
        self.assertEqual(f["state"], "ground")
        f, = self.look(lat=40.9, lon=-74.3, alt_baro=7000, gs=280)
        self.assertEqual((f["state"], f["departs_how"], len(f["path"])), ("air", "seen", 1))
        self.assertLess(abs(self.now - f["departs"]), 600)
        self.heard = [dict(time=self.now + 900, kind="arrival", at=self.now + 47000, runway="34L"), dict(time=self.now + 900, kind="gate", gate="107")]
        self.now += 1800
        f, = self.look(lat=44., lon=-78., alt_baro=36000, gs=480)
        self.assertEqual((f["arrives_how"], f["gate"], f["runway"], f["trouble"]), ("plane", "107", "34L", None))
        self.said.clear()                                    # ntfy forgets after half a day. We don't
        self.now += 5 * 3600
        self.assertEqual(self.look()[0]["state"], "air")     # over the Arctic, where nobody hears it
        f, = self.look(lat=60., lon=170., alt_baro=36000, gs=480, squawk="7700")
        self.assertEqual(f["trouble"], "emergency")
        self.now += 5 * 3600
        f, = self.look(lat=35.6, lon=139.9, alt_baro=1500, gs=150, squawk="2000")
        self.assertEqual((f["state"], f["trouble"]), ("air", None))
        self.now += 600
        f, = self.look()
        self.assertEqual((f["state"], f["elsewhere"]), ("landed", False))
        self.now += 7 * 3600
        self.assertEqual(self.look(), [])

    def test_we_learn_when_it_usually_leaves(self):
        self.say("2027/02/09 UA131")
        self.assertIsNone(self.look()[0]["departs"])
        for day in range(2):
            self.now = 1801915200 + day * 86400 + 4 * 3600   # 11 in the morning in Newark
            self.look(lat=40.8, lon=-74.2, alt_baro=4000, gs=250)
            self.now += 13 * 3600
            f, = self.look(lat=35.55, lon=139.78, alt_baro="ground")
            self.assertEqual(f["state"], "waiting")          # that isn't the one we want
        self.assertEqual(f["departs_how"], "usual")
        self.assertEqual(time.strftime("%Y-%m-%d %H", time.gmtime(f["departs"])), "2027-02-09 16")
        self.assertLess(abs(f["arrives"] - f["departs"] - 13 * 3600), 1200)

    def test_changing_and_dropping_one(self):
        self.say("2027/02/09 UA131 Going")
        self.now += 5
        self.say("2027/02/09 11:00 UA131 Coming", "b")
        f, = self.look()
        self.assertEqual((f["id"], f["note"], f["departs_how"]), ("b", "Coming", "given"))
        self.said.append(dict(event="message_delete", id="x", sequence_id="b", time=int(self.now)))
        self.said.append(dict(event="message_delete", id="y", sequence_id="a", time=int(self.now)))
        self.assertEqual(self.look(), [])

    def test_a_dead_line_isnt_an_empty_sky(self):
        self.say("2027/02/06 7:00 UA131")
        self.assertEqual(self.look(lat=41., lon=-75., alt_baro=9000, gs=300)[0]["state"], "air")
        with mock.patch("feeds.tracker.flights.adsb", side_effect=OSError("down")), mock.patch("feeds.tracker.net.get_json", side_effect=OSError("down")), mock.patch("builtins.print"):
            self.assertEqual(self.look()[0]["state"], "air")

    def test_posting(self):
        sent = []
        with mock.patch("post.net.get", side_effect=lambda url, *a, **k: sent.append((url, json.loads(k["body"])))), mock.patch("post.today", return_value=self.TODAY):
            post.flight(dict(date="2027-02-06", time="18:45", flight="ua 131", note="Bee Return"))
            os.environ["NTFY_TOPIC"] = "nor-this"
            post.notice(dict(title="Dinner", text="It\u2019s ready", icon="moof", priority="4", click=""))
            post.notice(dict(text="Look", icon="https://example.com/a.jpg", click="https://example.com/"))
            for bad in (dict(date="2027-02-06", flight="nope"), dict(date="2026-02-06", flight="UA131"), dict(date="", flight="UA131")):
                with self.assertRaises(post.Wrong):
                    post.flight(bad)
            with self.assertRaises(post.Wrong):
                post.notice(dict(text="Look", click="javascript:alert(1)"))
        self.assertEqual(sent[0], ("https://ntfy.sh/", dict(topic="not-really", message="2027/02/06 18:45 ua131 Bee Return")))
        self.assertEqual({k: sent[1][1].get(k) for k in ("title", "message", "priority", "tags", "click")}, dict(title="Dinner", message="It\u2019s ready", priority=4, tags=["icon=moof"], click=None))
        self.assertEqual({k: sent[2][1].get(k) for k in ("attach", "tags", "click")}, dict(attach="https://example.com/a.jpg", tags=None, click="https://example.com/"))
        page = post.page([dict(id="a", note="<b>", flight="UA 131", date="2027-02-06")]).decode()
        self.assertIn("&lt;b&gt;", page)
        self.assertNotIn("not-really", page)

    def test_a_new_one_is_up_at_once(self):
        """ntfy may leave it off its list for a moment, so we go by its answer."""
        os.environ["NTFY_TOPIC"] = "nor-this"
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        store, now = Store(folder.name), int(time.time())
        said = lambda n, text: json.dumps(dict(id=n, time=now, event="message", topic="nor-this", message=text)).encode()
        with mock.patch("post.net.get", return_value=said("x", "Dinner")):
            post.notice(dict(text="Dinner"), store)
        with mock.patch("feeds.message.net.get", return_value=b""):
            self.assertEqual([n["text"] for n in message.Message().fetch(store)["notices"]], ["Dinner"])
        day = post.today() + dt.timedelta(3)
        with mock.patch("post.net.get", return_value=said("y", f"{day:%Y/%m/%d} UA131")):
            post.flight(dict(date=day.isoformat(), flight="UA131"), store)
        self.assertEqual([f["id"] for f in store.cache("tracker")["flights"]], ["y"])
        with mock.patch("post.net.get", return_value=b"<html>"), mock.patch("builtins.print"):
            self.assertEqual(post.notice(dict(text="Lunch"), store), dict(posted=True))         # it's gone out, whatever that was

    def test_taking_them_down(self):
        up = [dict(id=n, title="", text="<i>" + n, priority=4, sent=1801915200, click=None, picture=None, icon=None) for n in ("a", "b", "c")]
        page = post.page([], posted=up).decode()
        self.assertEqual((page.count('action="/v1/message/delete/'), page.count("Delete All"), page.count("<i>")), (3, 1, 0))
        self.assertIn('name="ids" value="a,b,c"', page)
        self.assertNotIn("Delete All", post.page([], posted=up[:1]).decode())
        self.assertIn("nothing on the board", post.page([]).decode())
        gone = []
        self.assertEqual((post.clear(up, gone.append), gone), (dict(gone=3), ["a", "b", "c"]))
        gone.clear()
        self.assertEqual((post.clear(up, gone.append, "a,c,not-ours"), gone), (dict(gone=2), ["a", "c"]))                  # not one that came since
        with self.assertRaisesRegex(OSError, "1 gone"):
            post.clear(up, mock.Mock(side_effect=[None, OSError("down")]))


class Tickets(unittest.TestCase):
    """Lottery tickets."""
    TODAY = dt.date(2026, 12, 27)

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.store, self.now, self.said, self.rows, self.asked = Store(folder.name), dt.datetime(2026, 12, 27, 12, tzinfo=ZONE).timestamp(), [], {}, []

        def table(url, *a, **k):
            self.asked.append(url)
            return next((rows for name, rows in self.rows.items() if name in url), [])
        for what, how in (("feeds.tickets.net.get", self.ntfy), ("feeds.tickets.time.time", lambda: self.now), ("feeds.tickets.net.get_json", table), ("post.today", lambda: self.TODAY)):
            p = mock.patch(what, side_effect=how)
            p.start()
            self.addCleanup(p.stop)
        env = mock.patch.dict(os.environ, NTFY_LOTTERY="not-really")
        env.start()
        self.addCleanup(env.stop)

    def ntfy(self, url, *a, body=None, **k):
        if body:
            self.said.append(dict(event="message", id=f"m{len(self.said)}", time=int(self.now), message=json.loads(body)["message"]))
            return json.dumps(self.said[-1]).encode()
        if url.endswith("/delete"):
            self.deleted = url.split("/")[-2]
            return b"{}"
        return "\n".join(map(json.dumps, self.said)).encode()

    def look(self):
        return tickets.Tickets().fetch(self.store)["tickets"]

    def one(self, text):
        t, = tickets.read(text, self.TODAY)
        return t

    def test_what_somebody_wrote(self):
        for text, want in (("Powerball 12/30 4 8 15 16 23 12", ("powerball", "2026-12-30", "2026-12-30", [([4, 8, 15, 16, 23], 12)])),
                           ("pb 23 16 15 8 4 12", ("powerball", "2026-12-28", "2026-12-28", [([4, 8, 15, 16, 23], 12)])),
                           ("mega millions x3 1 2 3 4 5 6", ("mega_millions", "2026-12-29", "2027-01-05", [([1, 2, 3, 4, 5], 6)])),
                           ("take 5 both 1 2 3 4 5; 6 7 8 9 10", ("take_5", "2026-12-27", "2026-12-27", [([1, 2, 3, 4, 5], None), ([6, 7, 8, 9, 10], None)])),
                           ("win 4 12/28/2026 box 0427", ("win_4", "2026-12-28", "2026-12-28", [([0, 4, 2, 7], None)]))):
            t = self.one(text)
            self.assertEqual((t["game"], t["first"], t["last"], [(p["numbers"], p.get("bonus")) for p in t["plays"]]), want)
        self.assertEqual((self.one("win 4 box 0427")["plays"][0]["type"], self.one("take 5 both 1 2 3 4 5")["time"]), ("box", "both"))
        for text in ("", "keno 1 2 3", "powerball", "powerball 1 2 3", "powerball 1 2 3 4 5 27", "powerball 1 1 3 4 5 6", "powerball 1 2 3 4 70 6", "powerball 12/29 1 2 3 4 5 6", "dinner at 7", "{", "[]x{",
                     '{"game": "powerball", "plays": [{"numbers": [1, 2, null, 4, 5], "bonus": 6}]}', '{"game": "lotto", "plays": 3}', '{"tickets": [3]}', '{"game": "numbers", "plays": [{"numbers": [1, 2, 3], "bet": "NaN"}]}',
                     '{"game": "lotto", "first_draw": "soon", "plays": [[1, 2, 3, 4, 5, 6]]}', '{"game": "lotto", "last_draw": "2036-01-02", "plays": [[1, 2, 3, 4, 5, 6]]}'):
            with self.assertRaises(tickets.Unread, msg=text):
                if not tickets.read(text, self.TODAY):
                    raise tickets.Unread("nothing")

    def test_json_from_a_phone(self):
        said = 'Here you go!\n```json\n{\u201ctickets\u201d: [{"game": "Mega Millions", "first_draw": "2026-12-29", "last_draw": null, "time": null, "plays": [{"numbers": ["1", 2, 3, 4, 5], "bonus": 6, "multiplier": "3x"}]}]}\n```\nI couldn\'t read [one] line.'
        t = self.one(said)
        self.assertEqual((t["last"], t["plays"][0]["multiplier"]), ("2026-12-29", 3))
        self.assertIn('"win_4" (Win 4): 4 digits', ticketform.prompt(self.TODAY))
        shape = next(line for line in ticketform.prompt(self.TODAY).splitlines() if line.startswith('{"tickets"'))
        self.assertEqual(self.one(shape)["game"], "powerball")                              # its own example can be read

    def test_what_it_wins(self):
        def win(text, numbers, bonus=None, **k):
            t = self.one(text)
            t.update({key: k.pop(key) for key in ("power_play",) if key in k})
            t["plays"][0].update({key: k.pop(key) for key in ("bet", "multiplier") if key in k and "power_play" not in t})
            p = tickets.score(t, t["plays"][0], dict(numbers=numbers, bonus=bonus, **k))["prize"]
            return p and (p["say"], p["level"])
        self.assertEqual(win("pb 1 2 3 4 5 6", [1, 2, 3, 4, 5], 6), ("The jackpot", 3))
        self.assertEqual(win("pb 1 2 3 4 5 6", [1, 2, 3, 4, 5], 7), ("$1,000,000", 3))
        self.assertEqual(win("pb 1 2 3 4 5 6", [1, 2, 3, 4, 5], 7, power_play=True, multiplier=10), ("$2,000,000", 3))
        self.assertEqual(win("pb 1 2 3 4 5 6", [1, 2, 3, 40, 50], 6, power_play=True, multiplier=3), ("$300", 2))
        self.assertEqual(win("pb 1 2 3 4 5 6", [10, 20, 30, 40, 50], 6), ("$4", 1))
        self.assertIsNone(win("pb 1 2 3 4 5 6", [1, 2, 30, 40, 50], 9))
        self.assertEqual(win("mega 1 2 3 4 5 6", [1, 2, 3, 40, 50], 9), ("At least $20", 1))
        self.assertEqual(win("mega 1 2 3 4 5 6", [1, 2, 3, 40, 50], 9, multiplier=5), ("$50", 1))
        self.assertEqual(win("millionaireforlife 1 2 3 4 5 1", [1, 2, 3, 4, 5], 1), ("$1,000,000 a year for life", 3))
        self.assertEqual(win("lotto 1 2 3 4 5 6", [1, 2, 3, 40, 50, 51]), ("$1", 1))
        self.assertEqual(win("take 5 1 2 3 4 5", [1, 2, 30, 31, 32]), ("A free play", 1))
        self.assertEqual(win("win 4 box 1123", [3, 2, 1, 1], bet=.5), ("$200", 2))
        self.assertEqual(win("win 4 straight/box 1234", [1, 2, 3, 4], bet=1), ("$2,600", 2))
        self.assertEqual(win("win 4 1234", [1, 2, 3, 4]), ("A winner", 1))
        self.assertIsNone(win("win 4 1234", [4, 3, 2, 1]))
        self.assertIsNone(win("numbers box 777", [7, 7, 8]))

    def test_from_the_store_to_the_drawing(self):
        self.rows["d6yy"] = [dict(draw_date="2026-12-26T00:00:00.000", winning_numbers="01 02 03 04 05 06", multiplier="2")]
        self.said = [dict(event="message", id="a", time=int(self.now), message="powerball 12/28 4 8 15 16 23 12"), dict(event="message", id="b", time=int(self.now), message="who wants pizza?")]
        t, = self.look()
        self.assertEqual((t["left"], t["results"], self.asked, t["next"]["date"]), (1, [], [], "2026-12-28"))
        self.now += 86400 + 11 * 3600                        # it's been drawn, but nobody has published it
        self.look(), self.look()
        self.assertEqual(len(self.asked), 1)                 # and we don't keep asking
        self.assertIn("2026-12-28", self.asked[0])
        self.rows["d6yy"] = [dict(draw_date="2026-12-28T00:00:00.000", winning_numbers="04 08 15 40 50 12", multiplier="2"), dict(draw_date="2026-12-27", winning_numbers="?")]
        self.now += 1000
        t, = self.look()
        self.assertEqual((t["won"], t["left"], t["results"][0]["plays"][0]), (True, 0, dict(hits=[True, True, True, False, False], bonus=True, prize=dict(words="3 of 5 and the Powerball", amount=100, say="$100", level=2))))
        self.said.clear()                                    # ntfy forgets. We don't
        self.now += 10 * 86400
        self.look()
        self.assertEqual((len(self.look()), len(self.asked)), (1, 2))
        self.now += 30 * 86400
        self.look()
        self.assertEqual(self.look(), [])
        self.assertEqual(self.store.cache("tickets")["results"], {})

    def test_waiting_for_a_game_drawn_twice_a_day(self):
        for game, table, column, numbers in (("take 5", "dg63", "midday_winning_numbers", "3 13 20 22 27"), ("numbers", "hsys", "midday_daily", "1 2 3"), ("win 4", "hsys", "midday_win_4", "1 2 3 4")):
            with self.subTest(game):
                self.now, self.said, self.asked[:] = dt.datetime(2026, 12, 27, 12, tzinfo=ZONE).timestamp(), [], []
                self.store.cache("tickets", {})
                self.said = [dict(event="message", id="a", time=int(self.now), message=f"{game} 12/27 midday {numbers}")]
                self.assertEqual((self.look()[0]["left"], self.asked), (1, []))
                self.now += 3 * 3600                         # drawn, but not published
                self.look(), self.look()
                self.assertEqual((self.look()[0]["left"], len(self.asked)), (1, 1))
                self.rows[table] = [{"draw_date": "2026-12-27T00:00:00.000", column: numbers if game == "take 5" else numbers.replace(" ", "")}]
                self.now += 1000
                t, = self.look()
                self.assertEqual((t["won"], t["left"]), (True, 0))

    def test_winning_twice_a_day(self):
        self.rows["hsys"] = [dict(draw_date="2026-12-27T00:00:00.000", evening_daily="7", midday_daily="123", evening_win_4="42")]
        self.said = [dict(event="message", id="a", time=int(self.now), message="numbers today both 007")]
        self.now += 12 * 3600
        t, = self.look()
        self.assertEqual([(r["time"], r["numbers"], r["won"]) for r in t["results"]], [("midday", [1, 2, 3], False), ("evening", [0, 0, 7], True)])

    def test_posting_and_throwing_away(self):
        block = json.dumps(dict(tickets=[dict(game="lotto", plays=[[1, 2, 3, 4, 5, 6]]), dict(game="take_5", plays=[[1, 2, 3, 4, 5]], note="Office <b>")]))
        self.assertEqual(post.ticket(block, self.store)["posted"], 2)
        with self.assertRaises(post.Wrong):                  # those again
            post.ticket(block, self.store)
        with self.assertRaises(post.Wrong):
            post.ticket("lotto 1 2 3", self.store)
        some = self.look()
        self.assertEqual(len(some), 2)
        page = post.page([], held=some).decode()
        self.assertIn("Office &lt;b&gt;", page)
        self.assertNotIn("not-really", page)
        tickets.drop(self.store, some[0]["id"])
        self.assertEqual((self.deleted, len(self.look())), (some[0]["id"], 1))
        self.said.append(dict(event="message", id="z", time=int(self.now), message=block))                                      # both in one, straight from a phone
        self.assertEqual(sorted(t["id"] for t in self.look()), [some[1]["id"], "z__1", "z__2"])
        self.deleted = None
        tickets.drop(self.store, "z__1")
        self.assertEqual((self.deleted, sorted(t["id"] for t in self.look())), (None, [some[1]["id"], "z__2"]))
        self.now += 5
        tickets.drop(self.store, "z__2")
        self.assertEqual((self.deleted, len(self.look())), ("z", 1))
        with self.assertRaises(KeyError):
            tickets.drop(self.store, "../x")


class Trouble(unittest.TestCase):
    def test_a_headline_needs_a_place_and_something_military(self):
        from feeds import flashpoints as f
        for title, where in (("Finland accuses Russia of new airspace violation", "Finland"), ("US warship seen near Cuba after latest threat", "Cuba"), ("Russia resumes strikes across Ukraine", "Ukraine"),
                             ("North Korea fires ballistic missile into the sea", "North Korea"), ("Chinese carrier Liaoning wraps patrol off Japan", "East China Sea"), ("Chinese warships circle Taiwan", "Taiwan Strait"),
                             ("India strikes targets in Pakistan", "Kashmir"), ("Iran seizes tanker, navy says", "Iran"), ("Boko Haram kills 56 Chad soldiers near Niger border, army says", "Lake Chad"),
                             ("Sudan: Rival armies clash near Ethiopian border, both claim victory", "Sudan-Ethiopia"), ("At least 30 civilians killed by armed men in eastern Burkina Faso, local sources say", "Burkina Faso"),
                             ("Armed group raids Peru border post with Brazil", "Peru"), ("Soldiers storm parliament in Bolivia as coup unfolds", "Bolivia"), ("Regime Claims Recapture of Chin State's Mindat", "Myanmar"),
                             ("Venezuelan troops invade Guyana's Essequibo region", "Guyana"), ("Philippine boat hit by Chinese water cannon, coast guard warns", "South China Sea"),
                             # and what isn't
                             ("Kim Jong Un opens new ski resort in North Korea", None), ("Al Jazeera responds to Pakistan's closure of its bureau", None), ("As the US threatens Cuba, what are the possible scenarios?", None),
                             ("5 of Ukraine's biggest military innovations", None), ("Missile hits a barn in Ohio", None), ("China and US extend trade truce by six months", None), ("Singapore bus driver shot dead by police", None),
                             ("At least 115 people killed in DR Congo after days of flooding", None), ("Guinea-Bissau's leader pardons 9 jailed over failed 2022 coup", None), ("Bangladesh signs fighter jet deal with China", None),
                             ("Ebola deaths top 7,000 in DR Congo as violence hinders response", None), ("Why the Houthis are attacking ships", None), ("Lightning strikes kill six at South Africa football tournament", None)):
            got = f.place(title)
            with self.subTest(title):
                self.assertEqual(got and got[0], where)

    def test_what_makes_us_more_nervous(self):
        from feeds import flashpoints as f
        order = ["North Korea conducts nuclear test", "Russian jet shot down over Poland", "Israel strikes Iran, killing dozens", "US warship spotted off Cuba", "Boko Haram kills 9 soldiers in Chad", "Trump weighs military action against Cuba",
                 "Navy exercise near Cuba", "Trump has no immediate plans for new strikes on Iran"]
        self.assertEqual(sorted(order, key=lambda t: -f.worth(t)), order)
        self.assertEqual([f.killed(t) for t in ("Attack kills 56 in Chad", "At least 1,200 people killed", "Dozens of soldiers killed", "Killed in 2024", "Death toll rises to 73")], [56, 1200, 30, 0, 73])

    def test_each_place_once_with_its_best_story(self):
        from feeds import flashpoints as f
        now = 1_800_000_000
        story = lambda title, hours, paper="BBC": dict(title=title, words="", paper=paper, time=now - hours * 3600)
        got = f.pick([story("Troops patrol in Finland", 1), story("Missile shot down over Finland", 3), story("Navy exercise sparks clash near Cuba", 2), story("Drone attack in Ukraine", 24 * 9)], now)
        self.assertEqual([(s["place"], s["title"], s["papers"]) for s in got], [("Finland", "Missile shot down over Finland", 1), ("Cuba", "Navy exercise sparks clash near Cuba", 1)])
        two = f.pick([story("Missile shot down over Finland", 3), story("Finland: missile shot down", 4, "Dawn")], now)[0]                   # another paper has it
        self.assertEqual(two["papers"], 2)
        self.assertGreater(two["worth"], got[0]["worth"])

    def test_not_all_from_one_part_of_the_world(self):
        from feeds import flashpoints as f
        now = 1_800_000_000
        got = f.pick([dict(title=t, words="", paper="BBC", time=now - 60) for t in ("Israeli strikes in Gaza kill 70", "Israeli strikes in Syria kill 60", "Israeli strikes in Lebanon kill 50", "Rebels in Mali kill 45 soldiers")], now)
        self.assertEqual([s["place"] for s in got], ["Gaza", "Syria", "Mali", "Lebanon"])

    def test_whats_unusual_for_a_place(self):
        from feeds import flashpoints as f
        day = dt.date(2026, 12, 26)
        counts = {str(day - dt.timedelta(k)): dict(Ukraine=20) for k in range(12)}
        counts[str(day)] = dict(Ukraine=20, Bolivia=4)
        self.assertGreater(f.unusual("Bolivia", counts, day), 1.5)
        self.assertAlmostEqual(f.unusual("Ukraine", counts, day), 0)
        self.assertEqual(f.unusual("Bolivia", {str(day): dict(Bolivia=4)}, day), 0)                    # we haven't been reading for long enough to know
        now = dt.datetime(2026, 12, 26, 12, tzinfo=UTC).timestamp()
        kept = f.remember(dict(counts, **{"2026-11-01": dict(Cuba=1)}), [dict(title=t, time=now - 60) for t in ("Clash in Mali kills 9", "Clash in Mali kills 9", "Troops attacked in Mali")], now)
        self.assertEqual(kept["2026-12-26"], dict(Ukraine=20, Bolivia=4, Mali=2))
        self.assertNotIn("2026-11-01", kept)

    def test_one_paper_down_leaves_the_rest(self):
        from feeds import flashpoints as f
        stamp = email.utils.formatdate(time.time() - 600)
        rss = f"<rss><channel><item><title>US warship seen near Cuba: What we know so far</title><description>A &lt;b&gt;ship&lt;/b&gt;.</description><pubDate>{stamp}</pubDate></item></channel></rss>".encode()
        with mock.patch.object(f.net, "get", side_effect=lambda url, *a: {"kyivindependent.com": lambda: rss, "www.twz.com": lambda: b"not xml"}.get(url.split("/")[2], lambda: (_ for _ in ()).throw(OSError("down")))()):
            got = f.Flashpoints().fetch(None)["spots"]
        self.assertEqual([(s["place"], s["title"], s["words"], s["paper"]) for s in got], [("Cuba", "US warship seen near Cuba", "A ship.", "Kyiv Independent")])
        with mock.patch.object(f.net, "get", side_effect=OSError("down")), self.assertRaises(OSError):
            f.Flashpoints().fetch(None)

    def test_what_is_wrong_with_our_lines(self):
        from feeds import transit
        now, say = 1_800_000_000, lambda s: dict(translation=[dict(language="en-html", text="<p>"), dict(language="en", text=s)])
        alert = lambda lines, title, start, end, kind, **more: dict(alert=dict({"transit_realtime.mercury_alert": dict(alert_type=kind)}, active_period=[dict(start=now + start, **({"end": now + end} if end else {}))],
                                                                     informed_entity=[dict(route_id=n) for n in lines] + more.pop("stops", []), header_text=say(title), **more))
        ours, others = transit.service(dict(entity=[
            alert(["F"], "No [F] later", 3600, 7200, "Planned - Reroute"),
            alert(["F", "G"], "[F] skips [shuttle bus icon] here", -60, None, "Stops Skipped", stops=[dict(stop_id="F16N")], description_text=say("Take a [shuttle bus icon] shuttle bus.\n\n\n\nSorry.")),
            alert(["A"], "[A] is slow", -60, 60, "Delays"), alert(["F"], "It's over", -600, -60, "Delays"), alert(["F"], "Next month", 30 * 86400, 31 * 86400, "Planned - Reroute"),
            alert(["F", "Q"], "Holiday", -60, 60, "Sunday Schedule")]), now)
        self.assertEqual([(s["title"], s["now"], s["here"], s["planned"], s["kind"]) for s in ours], [("[F] skips here", True, True, False, "Stops Skipped"), ("No [F] later", False, False, True, "Reroute")])
        self.assertEqual(ours[0]["words"], "Take a shuttle bus.\n\nSorry.")
        self.assertEqual(others, {"A", "F", "G"})


if __name__ == "__main__":
    unittest.main()
