"""What planes say: turning it into facts, leaving phone numbers out, and not asking more than the key allows."""
import datetime as dt
import os
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import messages
import net
import web
from runner import Runner
from store import Store


def at(ago):
    return dt.datetime.fromtimestamp(time.time() - ago, dt.timezone.utc).isoformat()


def heard(ago, label="H1", text="", which=7, name="UAL1"):
    return dict(timestamp=at(ago), label=label, text=text, flight=dict(id=which, flightIcao=name))


def event(ago, code, **details):
    return dict(eventAt=at(ago), code=code, details=details)


class Messages(unittest.TestCase):
    def setUp(self):
        patch = mock.patch.dict(os.environ, AIRFRAMES_API_KEY="sesame")
        patch.start()
        self.addCleanup(patch.stop)
        self.radio = messages.Messages()

    def ask(self, *answers, name="UAL1", plane="a44212"):
        with mock.patch("net.get_json", side_effect=answers) as asked:
            return self.radio.about(plane, name), asked

    def test_facts(self):
        found = [heard(60, "1A", "25141A   EWR7\r\n/FN 5120\r\n/CAS: P1\r\n141432/ICE (C)"), heard(61, "1A", "/CAS: P1\r\n141432/ICE (C)"),
                 heard(90, "5Z", "/C4 DISP MSG       / KDJT KEWR 25 135658\r\nCOPY THX"), heard(95, "1A", "/CAS: P1\r\n141432/OLD (C)", which=6)]
        events = [event(100, "POS", altitude=27000, wind_speed=161, temperature=-28), event(200, "POS", waypoint="PALEO"), event(300, "LINK", state="lost"),
                  event(400, "MAINT", fault_count=1, faults=[dict(system="Information Systems")]), event(500, "PRG", eta_at="2026-12-25T14:16:00Z", arrival_runway="22L"),
                  event(600, "CLEARANCE", direction="uplink", text="CLIMB TO AND MAINTAIN FL230"), event(700, "ADDL", message_type="DISP_MSG", message="FL310 RIDE"),
                  event(800, "PERF", gross_weight=100, weight_unit="KG"), event(900, "GTRQ")]
        d, asked = self.ask(found, events)
        self.assertEqual([m["kind"] for m in d["messages"]], ["gate", "weight", "chat", "clearance", "arrival", "faults", "wind", "chat", "light"])
        self.assertEqual({k: d["messages"][-1][k] for k in ("text", "level")}, dict(text="ICE", level="caution"))
        self.assertEqual((d["messages"][4]["at"], d["messages"][1]["lb"]), (1798208160, 220))
        self.assertIn("flights/7/events", asked.call_args[0][0])

    def test_notes_without_phone_numbers(self):
        for words, left in (("PAX IN 12A ILL", "PAX IN 12A ILL"), ("CALL 212-555-0100 PLS", "CALL ... PLS"), ("CALL (212) 555 0100", "CALL ..."), ("ASK A@B.COM", "ASK ..."),
                            ("ETA 1420 1430", "ETA 1420 1430")):
            self.assertEqual(messages.chat(words)["text"], left)
        for words in ("", "2125550100"):
            self.assertIsNone(messages.chat(words), words)
        self.assertNotIn("620046", str(self.ask([heard(9, "4Z", "620046_CA,628644_FO")], [])[0]))

    def test_the_right_flight(self):
        self.assertEqual(self.ask([heard(9 * 3600)])[1].call_count, 1)             # yesterday's: no second question
        d, asked = self.ask([heard(9, which=8, name="UAL2"), heard(99)], [], plane="a44213")
        self.assertIn("flights/7/", asked.call_args[0][0])

    def test_thrifty(self):
        self.assertEqual(self.ask([heard(9)], [])[1].call_count, 2)
        self.assertEqual(self.ask()[1].call_count, 0)       # it remembers
        for n in range(4):
            d, _ = self.ask([], name="UAL1", plane=f"a0000{n}")
        states = [self.ask([], plane=f"b0000{n}")[0]["state"] for n in range(5)]
        self.assertEqual(states, ["ok"] * 3 + ["busy"] * 2)
        with mock.patch("messages.time.time", return_value=time.time() + 61):
            self.assertEqual(self.ask([], plane="c00000")[0]["state"], "ok")

    def test_told_to_wait(self):
        self.assertEqual(self.ask(net.Refused(429, {}))[0]["state"], "busy")
        self.assertEqual(self.ask()[1].call_count, 0)

    def test_no_key(self):
        with mock.patch.dict(os.environ, AIRFRAMES_API_KEY=""):
            d, asked = self.ask()
        self.assertEqual((d["state"], d["messages"], asked.call_count), ("off", [], 0))

    def test_over_the_web(self):
        with tempfile.TemporaryDirectory() as folder:
            server = web.serve(Runner({}, Store(folder)), "127.0.0.1", 0)
            threading.Thread(target=server.serve_forever, daemon=True).start()
            self.addCleanup(server.server_close)
            self.addCleanup(server.shutdown)
            get = lambda name: urllib.request.urlopen(f"http://127.0.0.1:{server.server_port}/v1/messages/{name}", timeout=5)
            with mock.patch("net.get_json", side_effect=[[heard(9)], [event(9, "GTRQ")], OSError("no sesame here")]):
                self.assertIn(b'"gate"', get("a44212.json?flight=UAL1").read())
                for name, code in (("a44299.json", 502), ("../x.json", 404), ("A44212%25.json", 404)):
                    with self.assertRaises(urllib.error.HTTPError) as e:
                        get(name)
                    self.assertEqual(e.exception.code, code)
                    self.assertNotIn(b"sesame", e.exception.read())


if __name__ == "__main__":
    unittest.main()
