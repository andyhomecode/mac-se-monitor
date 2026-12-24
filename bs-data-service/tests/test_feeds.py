"""How each feed reads its source's replies. No network."""
import datetime as dt
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import flights
import net
from feeds import airport_delays, all_feeds, history, message, moon, plane, quotes, radar, radar_japan, traffic
from store import Store

UTC = dt.timezone.utc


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


class Others(unittest.TestCase):
    def test_traffic_leaves_out_the_parked_and_the_lost(self):
        s = lambda name, seen=100, ground=False, speed=100: ["x", name, "US", seen, seen, -74, 40.7, 1000, ground, speed, 90, 0, None, 1100, None, False, 0]
        got = traffic.planes(dict(time=110, states=[s("AAL1  "), s("P", ground=True), s("OLD", seen=10), s("SLOW", speed=2)]))
        self.assertEqual([(p["name"], p["altitude_ft"], p["age_s"], p["squawk"]) for p in got], [("AAL1", 3281, 10, "")])
        self.assertEqual(traffic.planes(dict(time=1, states=None)), [])

    def test_quotes_skip_gaps(self):
        r = dict(timestamp=[1, 2, 3], indicators=dict(quote=[dict(close=[5.00001, None, 7], low=[4, None, 6], high=[6, None, 8])]))
        self.assertEqual(quotes.series(r), dict(time=(1, 3), close=[5.0, 7], low=[4, 6], high=[6, 8]))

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

            def get(url, timeout):
                asked.append(url)
                if "AAL1" in url:
                    return b'{"_airports":[{"iata":"MIA","location":"Miami"}]}'
                raise net.Refused(404, {})
            with mock.patch.object(net, "get", get):
                for _ in range(2):
                    self.assertEqual(flights.routes(["AAL1", "DAL2", "N123"], store), dict(AAL1=[dict(code="MIA", city="Miami")], DAL2=None, N123=None))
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
