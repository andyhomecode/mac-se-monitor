"""The scheduling, the shared folder and the web service, with a pretend feed."""
import json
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
import net
import web
from feeds import Feed
from runner import Runner
from store import Store


class Pretend(Feed):
    name, title, source, every, keep, gap, replay = "pretend", "Pretend <b>", "nowhere", 100, 1000, 0, True
    trouble, looks = None, 0

    def fetch(self, store, when=None):
        self.looks += 1
        if self.trouble:
            raise self.trouble
        return dict(as_of=123, n=self.looks, when=when)


class Service(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.store, self.feed = Store(folder.name), Pretend()
        self.runner = Runner({"pretend": self.feed}, self.store)
        self.state = lambda: self.runner.status()["feeds"]["pretend"]

    def test_good_then_bad_keeps_the_last_good_answer(self):
        self.assertEqual((self.state()["state"], self.state()["usable"]), ("waiting", False))
        self.runner.run("pretend")
        saved = self.store.read("feeds/pretend.json")
        self.assertEqual((saved["format"], saved["as_of"], saved["data"]), (1, 123, dict(n=1, when=None)))
        self.assertEqual((self.state()["state"], self.state()["usable"]), ("ok", True))
        self.feed.trouble = OSError("down")
        self.runner.run("pretend")
        self.assertEqual(self.store.read("feeds/pretend.json"), saved)
        self.assertEqual((self.state()["state"], self.state()["usable"], self.state()["error"]), ("failing", True, "OSError: down"))
        self.assertEqual(self.store.read("status.json")["feeds"]["pretend"]["state"], "failing")
        with mock.patch("time.time", return_value=time.time() + 2000):
            self.assertFalse(self.state()["usable"])

    def test_waits_longer_each_time(self):
        self.feed.trouble, waits = ValueError("bad"), []
        for _ in range(5):
            self.runner.run("pretend")
            waits.append(round(self.runner.jobs["pretend"].due - time.time()))
        self.assertEqual(waits, [60, 120, 240, 300, 300])
        self.feed.trouble = net.Refused(429, {"Retry-After": "5000"})
        self.runner.run("pretend")
        self.assertEqual(round(self.runner.jobs["pretend"].due - time.time()), 5000)

    def test_a_restart_doesnt_ask_again(self):
        self.runner.run("pretend")
        again = Runner({"pretend": self.feed}, self.store)
        self.assertAlmostEqual(again.jobs["pretend"].due, time.time() + 100, delta=3)

    def test_changed_code_asks_again(self):
        self.runner.run("pretend")
        with mock.patch("runner.code", return_value="newer"):
            again = Runner({"pretend": self.feed}, self.store).jobs["pretend"]
        self.assertEqual(again.due, 0)
        self.assertTrue(again.last)                         # the old answer still stands until the new one's in

    def test_damaged_file(self):
        with open(self.store.path("feeds/pretend.json"), "w") as f:
            f.write('{"half')
        self.assertIsNone(Runner({"pretend": self.feed}, self.store).jobs["pretend"].last)

    def test_secrets_stay_out(self):
        with mock.patch.dict(os.environ, NTFY_TOPIC="hush123"):
            self.feed.trouble = OSError("no route to ntfy.sh/hush123/json")
            self.runner.run("pretend")
            self.assertNotIn("hush123", json.dumps(self.runner.status()))

    def test_old_pictures_go_unless_used(self):
        old = time.time() - 86400
        names = [self.store.picture(f"pictures/pretend/{n}.png", b"x") for n in "abc"]
        for n in names[:2]:
            os.utime(self.store.path(n), (old, old))
        self.store.tidy("pretend", dict(picture=names[0]))
        self.assertEqual([self.store.has_picture(n) for n in names], [True, False, True])

    def test_runs_on_its_own_and_stops(self):
        self.feed.every = 0.05
        t = threading.Thread(target=self.runner.start)
        t.start()
        time.sleep(.5)
        self.assertTrue(self.runner.healthy())
        self.runner.stop()
        t.join(5)
        self.assertFalse(t.is_alive())
        self.assertGreater(self.feed.looks, 3)

    def test_web(self):
        server = web.serve(self.runner, "127.0.0.1", 0)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)

        def ask(path, **k):
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{server.server_port}{path}", timeout=5, **k) as r:
                    return r.status, r.read()
            except urllib.error.HTTPError as e:
                with e:
                    return e.code, e.read()
        self.assertEqual(ask("/v1/feeds/pretend.json")[0], 404)
        code, body = ask("/v1/feeds/pretend/refresh", data=b"")
        self.assertEqual((code, json.loads(body)["state"]), (200, "ok"))
        with open(self.store.path("feeds/pretend.json"), "rb") as f:
            self.assertEqual(ask("/v1/feeds/pretend.json"), (200, f.read()))    # the very same bytes
        self.assertEqual(json.loads(ask("/v1/feeds/pretend.json?when=1970-01-02T00:00Z")[1])["data"]["when"], 86400)
        self.assertEqual(ask("/v1/feeds/pretend.json?when=tuesday")[0], 400)
        self.assertTrue(json.loads(ask("/v1/status.json")[1])["ok"])
        self.assertIn(b"Pretend &lt;b&gt;", ask("/")[1])
        self.store.cache("routes", dict(private=1))
        for bad in ("/v1/../cache/routes.json", "/cache/routes.json", "/v1/feeds/../../cache/routes.json", "/v1/", "/v1/feeds/",
                    "/v1//etc/passwd", "/v1/feeds/%2e%2e/x.json"):
            self.assertEqual(ask(bad)[0], 404, bad)


if __name__ == "__main__":
    unittest.main()
