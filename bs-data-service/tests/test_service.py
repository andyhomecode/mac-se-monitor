"""The scheduling, the shared folder and the web service, with a pretend feed."""
import gzip
import http.client
import http.server
import io
import json
import os
import re
import socket
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from unittest import mock

from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import net
import pictures
import report
import runner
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

    @staticmethod
    def post_json(server, path, body):
        try:
            with urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{server.server_port}{path}", data=body, headers={"Content-Type": "application/json"}), timeout=5) as r:
                return r.status
        except urllib.error.HTTPError as e:
            with e:
                return e.code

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

    def test_the_log(self):
        now, sent, up = [1_800_000_000.], [], [True]

        def get(url, *a, body=None, **k):
            if url.endswith("/healthz"):
                if not up[0]:
                    raise OSError("refused")
                return b"{}"
            sent.append(json.loads(body))
        for p in (mock.patch.dict(os.environ, NTFY_LOG="hush-log"), mock.patch("time.time", lambda: now[0]), mock.patch("report.net.get", get), mock.patch("builtins.print")):
            p.start()
            self.addCleanup(p.stop)

        def later(s, r):
            now[0] += s
            sent.clear()
            r.look()
            return [m["title"] for m in sent]
        self.runner.run("pretend")
        r = report.Reporter(self.runner, "http://display:8343/")
        self.assertEqual(later(1, r), ["The log starts here"])
        self.assertEqual((sent[0]["topic"], later(700, r)), ("hush-log", []))
        # A feed: a minute's trouble is nothing, and a long one is told once, and when it's over
        self.feed.trouble = OSError("no route to hush-log")
        self.runner.run("pretend")
        self.assertEqual(later(3000, r), [])
        self.assertRegex(later(1000, r)[0], r"^Pretend <b>: nothing since \w+ \d+:\d\d [AP]M$")
        self.assertIn("nothing to show", sent[0]["message"])
        self.assertNotIn("hush-log", sent[0]["message"])
        self.runner.run("pretend")
        self.assertEqual(later(7200, r), [])
        r = report.Reporter(self.runner, "http://display:8343")                                # after a restart it still knows
        r.news.clear()
        self.assertEqual(later(700, r), [])
        self.feed.trouble = None
        self.runner.run("pretend")
        self.assertEqual(later(700, r), ["Pretend <b>: working again"])
        self.assertEqual(sent[0]["priority"], 2)
        # An app: the same crash is one message, and two at once are, too
        r.crashed("weather", "Local 8s", "weather.py:195", "ValueError: y1")
        self.assertEqual(later(60, r), [])                  # there was a message only just now
        r.crashed("weather", "Local 8s", "weather.py:195", "ValueError: y1")
        r.crashed("gta", "GTA VI", "gta.py:7", "KeyError: 1")
        self.assertEqual(later(700, r), ["2 things on the Macintosh"])
        self.assertIn("Local 8s: crashed. ValueError: y1 (weather.py:195)", sent[0]["message"])
        r.works("weather")
        self.assertEqual(later(700, r), ["Local 8s: working again"])
        r.crashed("weather", "Local 8s", "weather.py:195", "ValueError: y1")
        self.assertEqual(later(700, r), [])                 # we know about that one, today
        r.works("weather")
        self.assertEqual(later(700, r), [])
        r.crashed("weather", "Local 8s", "weather.py:201", "ValueError: y1")
        self.assertEqual(later(700, r), ["Local 8s: crashed"])                                 # another one
        self.assertEqual((later(2 * 86400, r), r.open), ([], {}))
        with self.assertRaises(ValueError):
            r.crashed("../x", "", "", "")
        # The display
        up[0] = False
        self.assertEqual((later(60, r), later(300, r), later(400, r)), ([], [], ["The display service: not answering"]))
        up[0] = True
        self.assertEqual(later(700, r), ["The display service: working again"])
        # What can't be sent waits
        r.crashed("gta", "GTA VI", "gta.py:7", "KeyError: 1")
        with mock.patch.object(r, "send", side_effect=OSError("down")):
            later(700, r)
        self.assertEqual(later(700, r), ["GTA VI: crashed"])
        # Ourselves
        r.stop()
        again = report.Reporter(self.runner)
        self.assertEqual(later(700, again), [])
        self.assertEqual(later(700, report.Reporter(self.runner)), ["The data service stopped by itself"])
        self.assertEqual(later(700, report.Reporter(self.runner)), [])                         # over and over isn't news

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
        self.assertIn(b"Follow a Flight", ask("/post")[1])
        self.assertEqual(ask("/v1/trouble", data=b"{}")[0], 404)                               # nobody's keeping a log
        self.runner.report = report.Reporter(self.runner)
        for said, answer in ((b'{"app": "gta", "name": "GTA VI", "where": "gta.py:7", "words": "KeyError: 1"}', 200), (b'{"app": "gta", "works": "yes"}', 200), (b'{"app": "../"}', 400), (b"[]", 400), (b"{", 400)):
            self.assertEqual(self.post_json(server, "/v1/trouble", said), answer, said)
        with mock.patch("web.post.flight", side_effect=lambda form, store: form) as follow:
            code, body = ask("/v1/flights", data=b"date=2027-02-06&flight=UA131&note=Bee+Return")
            self.assertEqual((code, json.loads(body)), (200, dict(date="2027-02-06", flight="UA131", note="Bee Return")))
            self.assertEqual(follow.call_count, 1)
        self.store.write("feeds/message.json", dict(data=dict(notices=[dict(id=n, title=n, text="", priority=3, sent=1, until=time.time() + 99) for n in ("one", "two")])))
        self.assertIn(b"two", ask("/post")[1])
        whole = ask("/post")[1].decode()
        parts = re.findall(r'<section data-part="(\w+)"', whole)
        self.assertEqual((parts, "See everything" in whole), (["notices", "flights", "lotto", "stocks"], False))
        for query, part in (("flights", "flights"), ("lotto", "lotto"), ("lottery", "lotto"), ("Flights&did=flight", "flights"), ("stocks=1", "stocks")):
            only = ask(f"/post?{query}")[1].decode()
            self.assertIn(f'not([data-part="{part}"])', only)
            self.assertIn('<a href="/post">See everything</a>', only)
        self.assertEqual(ask("/post?nonsense")[1].decode(), whole)

        def goes(form, came):                               # where a browser ends up
            asked = urllib.request.Request(f"http://127.0.0.1:{server.server_port}/v1/stocks", form, {"Accept": "text/html", "Referer": f"http://127.0.0.1:{server.server_port}{came}"})
            try:
                with urllib.request.urlopen(asked, timeout=5) as r:
                    return r.url.split("/post")[-1], r.read().decode()
            except urllib.error.HTTPError as e:
                with e:
                    return e.code, e.read().decode()
        with mock.patch("web.post.stock", return_value={}):
            self.assertEqual([goes(b"stock=x", came)[0] for came in ("/post", "/post?stocks", "/post?stocks&did=stock")], ["?did=stock", "?stocks&did=stock", "?stocks&did=stock"])
        code, wrong = goes(b"stock=", "/post?stocks")
        self.assertEqual((code, 'not([data-part="stocks"])' in wrong, '"/post?stocks")' in wrong), (400, True, True))
        self.assertEqual(ask("/post?look=notices")[0], 200)     # there's no such feed here, and that's all right
        from feeds import watched
        with mock.patch.object(watched, "find", return_value=dict(id="^DJI", name="Dow & Co")):
            self.assertEqual((ask("/v1/stocks", data=b"stock=dow")[0], ask("/v1/stocks", data=b"stock=dow")[0]), (200, 400))
        self.assertIn(b"Dow &amp; Co", ask("/post")[1])
        self.assertEqual([ask(f"/v1/stocks/delete/{n}", data=b"")[0] for n in ("%5EDJI", "%5EDJI", "../x")], [200, 404, 404])
        self.assertNotIn(b"Dow &amp;", ask("/post")[1])
        with mock.patch("web.throw_away") as away:
            self.assertEqual(json.loads(ask("/v1/notices/clear", data=b"ids=two")[1]), dict(gone=1))
            self.assertEqual(json.loads(ask("/v1/notices/clear", data=b"")[1]), dict(gone=2))
            self.assertEqual([c.args[1] for c in away.call_args_list], ["two", "one", "two"])
            away.side_effect, away.return_value = None, dict(gone="one")
            self.assertEqual(ask("/v1/message/delete/one", data=b"")[0], 200)
            away.side_effect = KeyError
            self.assertEqual(ask("/v1/message/delete/nine", data=b"")[0], 404)
        self.store.cache("routes", dict(private=1))
        for bad in ("/v1/../cache/routes.json", "/cache/routes.json", "/v1/feeds/../../cache/routes.json", "/v1/", "/v1/feeds/",
                    "/v1//etc/passwd", "/v1/feeds/%2e%2e/x.json"):
            self.assertEqual(ask(bad)[0], 404, bad)


class LookingBack(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.store = Store(folder.name)

        class Pictures(Pretend):
            gap = 60

            def fetch(self, store, when=None):
                self.looks += 1
                return dict(pictures=[store.picture(f"pictures/pretend/{n}.png", b"x") for n in ("now", str(when))])
        self.feed = Pictures()
        self.runner = Runner({"pretend": self.feed}, self.store)

    def test_one_at_a_time_and_only_the_last_is_kept(self):
        self.runner.run("pretend")
        first = self.runner.replay("pretend", 1000)
        self.assertIs(self.runner.replay("pretend", 1000), first)                      # asking the same again is free
        with self.assertRaises(runner.Busy):
            self.runner.replay("pretend", 2000)
        self.assertEqual(self.feed.looks, 2)
        self.runner.jobs["pretend"].replayed_at -= 11
        self.runner.replay("pretend", 2000)
        self.assertEqual([self.store.has_picture(f"pictures/pretend/{n}.png") for n in ("now", "1000", "2000")], [True, False, True])

    def test_a_slow_look_back_doesnt_hold_up_the_news(self):
        self.runner.jobs["pretend"].back.acquire()
        self.assertTrue(self.runner.run("pretend"))

    def test_only_a_year(self):
        server = web.serve(self.runner, "127.0.0.1", 0)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close); self.addCleanup(server.shutdown)
        for when, code in (("2001-01-01T00:00Z", 400), (time.strftime("%Y-%m-%dT%H:%MZ", time.gmtime(time.time() - 86400)), 200), (time.strftime("%Y-%m-%dT%H:%MZ", time.gmtime(time.time() - 172800)), 429)):
            try:
                got = urllib.request.urlopen(f"http://127.0.0.1:{server.server_port}/v1/feeds/pretend.json?when={when}", timeout=5).status
            except urllib.error.HTTPError as e:
                got = e.code
            self.assertEqual(got, code, when)


class Callers(unittest.TestCase):
    def test_too_many_and_too_slow(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(web.Server, "MOST", 5), mock.patch.object(web.Server, "PATIENCE", 1):
            server = web.serve(Runner({}, Store(folder)), "127.0.0.1", 0)
            threading.Thread(target=server.serve_forever, daemon=True).start()
            self.addCleanup(server.server_close); self.addCleanup(server.shutdown)
            before = threading.active_count()
            idle = [socket.create_connection(("127.0.0.1", server.server_port)) for _ in range(20)]
            time.sleep(.3)
            self.assertLessEqual(threading.active_count() - before, 5)
            for _ in range(9):                              # a letter at a time doesn't help
                time.sleep(.25)
                try:
                    idle[0].sendall(b"G")
                except OSError:
                    break
            time.sleep(.3)
            self.assertEqual(urllib.request.urlopen(f"http://127.0.0.1:{server.server_port}/v1/status.json", timeout=5).status, 200)
            self.assertFalse(server.asking)
            for s in idle:
                s.close()


class Internet(unittest.TestCase):
    """What net.get() will and won't do, with a website of our own."""

    def setUp(self):
        seen = self.seen = []

        class Site(http.server.BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def do_GET(self):
                seen.append((self.path, {k.lower(): v for k, v in self.headers.items()}))
                port = self.server.server_port
                if self.path in ("/away", "/same"):
                    self.send_response(302)
                    self.send_header("Location", f"http://{'localhost' if self.path == '/away' else '127.0.0.1'}:{port}/there")
                    self.send_header("Content-Length", "0")
                    return self.end_headers()
                body = gzip.compress(b"\0" * 3_000_000) if self.path == "/bomb" else b"x" * 3_000_000 if self.path == "/big" else b"fine"
                self.send_response(200)
                self.send_header("Content-Length", str(len(body) + 9 * (self.path == "/short")))
                if self.path == "/bomb":
                    self.send_header("Content-Encoding", "gzip")
                if self.path == "/short":
                    self.send_header("Connection", "close")
                self.end_headers()
                self.wfile.write(body)
                self.close_connection = self.path == "/short"

            def log_message(self, *a):
                pass
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Site)
        server.daemon_threads = True
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close); self.addCleanup(server.shutdown)
        self.at = f"http://127.0.0.1:{server.server_port}"

    def test_nothing_at_home_unless_we_say_so(self):
        with self.assertRaises(net.Elsewhere):
            net.get(self.at + "/")
        self.assertEqual(self.seen, [])                     # it wasn't even asked
        self.assertEqual(net.get(self.at + "/", home=True), b"fine")
        with self.assertRaises(ValueError):
            net.get(self.at + "/same", home=True)           # and a speaker can't send us anywhere
        for bad in ("file:///etc/hostname", "ftp://x/y", "data:,x", "/etc/hostname"):
            with self.assertRaises(net.Elsewhere, msg=bad):
                net.get(bad)

    def test_keys_stay_where_they_belong(self):
        with mock.patch.object(net, "_outside", socket.create_connection):
            for path, key in (("/same", "sesame"), ("/away", None)):
                self.assertEqual(net.get(self.at + path, headers={"X-API-Key": "sesame"}), b"fine")
                self.assertEqual((self.seen[-1][0], self.seen[-1][1].get("x-api-key")), ("/there", key))

    def test_nothing_enormous(self):
        for path in ("/big", "/bomb"):
            self.assertEqual(len(net.get(self.at + path, home=True)), 3_000_000)
            with mock.patch.object(net, "MOST", 1_000_000), self.assertRaises(ValueError):
                net.get(self.at + path, home=True)
        with self.assertRaises(OSError):
            net.get(self.at + "/short", home=True)

    def test_a_line_is_used_again(self):
        with mock.patch.object(net, "_Secure", http.client.HTTPConnection), mock.patch.object(net, "_open", threading.local()):
            self.assertEqual([net.get_many(self.at + "/") for _ in range(3)], [b"fine"] * 3)
            line, = net._open.lines.values()
            self.assertIsNotNone(line.sock)

    def test_pictures(self):
        def saved(kind, size=(9, 9)):
            out = io.BytesIO()
            Image.new("L", size).save(out, kind)
            return out.getvalue()
        for kind in ("JPEG", "PNG", "GIF"):
            self.assertEqual(pictures.look(saved(kind)).size, (9, 9))
        for body in (saved("TIFF"), saved("BMP"), b"<html>"):
            with self.assertRaises(OSError):
                pictures.look(body)
        with mock.patch.object(pictures, "MOST", 80), self.assertRaises(ValueError):
            pictures.look(saved("PNG"))


if __name__ == "__main__":
    unittest.main()
