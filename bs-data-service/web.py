"""The shared folder, over HTTP. Same names, same JSON.

  GET  /                          a page for people
  GET  /v1/status.json            how every feed is doing
  GET  /v1/feeds/moon.json        what a feed last found
  GET  /v1/feeds/moon.json?when=2026-11-27T12:00Z     at another time, for the feeds that can
  GET  /v1/pictures/...           pictures a feed's answer points to
  GET  /v1/messages/a44212.json?flight=UAL1875        what a plane has been saying, by its hex address. Asks when you do
  GET  /v1/corner/live.json       the latest pieces of video from the camera at Clinton & Grand, oldest first. Asks when you do
  GET  /v1/corner/<piece>.jpg     one of them: its pictures, one under the other
  GET  /v1/cameras/<id>.jpg       what one of the city's traffic cameras sees. Asks when you do. The ids are in the cameras feed
  GET  /v1/surplus/<id>.jpg       a picture of something the government's selling. Asks when you do. The ids are in the surplus feed
  POST /v1/feeds/moon/refresh     look again now, then say how that feed is doing
  POST /v1/sonos/play/fv76        put one of the playlists or albums in feeds/sonos_playlists.json on the stereo, in the rooms and as loud as SONOS_ROOMS says
  POST /v1/sonos/toggle           pause the music, or let it go on
  POST /v1/sonos/skip/1           the next song. -1 is the one before, and it goes up to 20
  POST /v1/sonos/volume/1         that much louder, or softer: -1. The rooms keep their balance. Up to 20 at once
  POST /v1/message/delete/<id>    throw away a message, here and at ntfy
  GET  /post                      a page to post a notice, a flight, a lottery ticket or a stock from, and to see what's up and take it down
       /post?notices              only that part of it, or ?flights, ?lotto or ?stocks, with a link to the rest
  POST /v1/notices                put a notice on the board: title, text, priority, icon, font, click, as a form or as JSON
  POST /v1/flights                follow a flight: date, time, flight, note
  POST /v1/flights/delete/<id>    stop following one
  POST /v1/tickets                keep an eye on lottery tickets: a block of JSON, or words such as powerball 12/30 4 8 15 16 23 12
  POST /v1/tickets/delete/<id>    throw one away
  POST /v1/stocks                 watch a stock, a fund or an index: stock, its name or ticker
  POST /v1/stocks/delete/<id>     stop watching one
  POST /v1/notices/clear          throw away every notice, or with ids, those. /v1/flights/clear, /v1/tickets/clear and /v1/stocks/clear do the same for those
  POST /v1/trouble                an app on the display crashed: app, name, where, words. Or it works again: app, and works. It goes to the log: see report.py
  GET  /healthz                   for Docker"""
import datetime as dt
import html
import json
import re
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlsplit

import net
import post
import stereo
from feeds.cameras import lookout
from feeds.surplus import catalog
from feeds.corner import camera
from feeds.message import throw_away
from feeds import tickets, watched
from feeds.tracker import drop
from messages import PLANE, radio
from runner import Busy
from store import VERSION, encode

TYPES = {"json": "application/json; charset=utf-8", "png": "image/png", "jpg": "image/jpeg", "gif": "image/gif"}
PAGE = """<!DOCTYPE html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<meta http-equiv="refresh" content="30"><title>Mac SE data service</title><style>
body{font:15px/1.4 Geneva,Verdana,sans-serif;margin:2em;color:#000;background:#fff}
table{border-collapse:collapse}td,th{border-bottom:1px solid #000;padding:.4em 1em .4em 0;text-align:left;vertical-align:top}
.bad{background:#000;color:#fff;padding:0 .4em}</style>
<h1>Mac SE data service</h1><p>%s</p><table><tr><th>Feed<th>State<th>Last answer<th>Next look<th>Notes</tr>%s</table>
<p><a href="/post">Post a notice, a flight, a lottery ticket or a stock</a></p><p><a href="/v1/status.json">The same, as JSON</a></p></html>"""


TOLD = dict(stock="Added. It\u2019s in Stocks in a moment.", flight="Following it.", ticket="Good luck.", notice="Posted. It\u2019s on the board within half a minute.", dropped="Dropped.", deleted="Deleted.", cleared="All gone.")
FORM = 40_000                                               # bytes in a form, at most


def ago(t, now):
    if not t:
        return "never"
    s, after = abs(int(now - t)), "ago" if t <= now else "from now"
    n, unit = next((s // size, unit) for size, unit in ((86400, "d"), (3600, "h"), (60, "min"), (1, "s")) if s >= size or size == 1)
    return f"{n} {unit} {after}"


def page(status):
    now, rows = status["now"], ""
    for name, f in status["feeds"].items():
        bad = f["state"] not in ("ok", "off", "waiting")
        notes = ", ".join(filter(None, ("nothing to report" if f["empty"] else "", "" if f["usable"] or f["state"] == "off" else "too old to show"
                                        if f["fetched"] else "no answer yet", f["error"])))
        cells = (f'<a href="/v1/{f["path"]}">{html.escape(f["title"])}</a><br>{html.escape(f["source"])}',
                 f'<span class="{"bad" if bad else ""}">{f["state"]}</span>', ago(f["fetched"], now),
                 "" if f["next"] is None else ago(f["next"], now) if f["next"] > now else "now", html.escape(notes))
        rows += "<tr>" + "".join(f"<td>{c}" for c in cells) + "</tr>"
    return (PAGE % ("Everything's fine." if status["ok"] else "Some feeds need a look.", rows)).encode()


def unix(words):
    """"2026-11-27T12:00Z" -> Unix time. UTC unless it says otherwise."""
    t = dt.datetime.fromisoformat(words)
    return (t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc)).timestamp()


def handler(runner):
    have = lambda feed, what: (runner.store.read(f"feeds/{feed}.json") or {}).get("data", {}).get(what, [])

    class Handler(BaseHTTPRequestHandler):
        timeout = 15                                        # seconds, for a caller that goes quiet
        server_version, sys_version = "MacSE", ""

        def parse_request(self):
            good = super().parse_request()
            self.server.heard(self.connection)
            return good

        def reply(self, code, body, kind="json"):
            body = body if isinstance(body, bytes) else encode(body)
            self.send_response(code)
            self.send_header("Content-Type", TYPES.get(kind, "text/html; charset=utf-8"))
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)

        def do_GET(self):
            url = urlsplit(self.path)
            if url.path == "/":
                return self.reply(200, page(runner.status()), "html")
            if url.path == "/post":
                asked = {k: v[0] for k, v in parse_qs(url.query, keep_blank_values=True).items()}
                feed = dict(notices="message", flights="tracker", tickets="tickets", stocks="watched").get(asked.get("look"))
                if feed in runner.jobs:
                    runner.refresh(feed)
                return self.reply(200, self.form(TOLD.get(asked.get("did"), ""), post.part(asked)), "html")
            if url.path == "/healthz":
                ok = runner.healthy()
                return self.reply(200 if ok else 503, dict(ok=ok))
            name = url.path.removeprefix(f"/{VERSION}/") if url.path.startswith(f"/{VERSION}/") else ""
            if name == "status.json":
                return self.reply(200, runner.status())
            if name.startswith("messages/"):
                return self.messages(name[9:].removesuffix(".json"), parse_qs(url.query).get("flight", [""])[0])
            if name.startswith("corner/"):
                return self.corner(name[7:])
            if name.startswith("cameras/"):
                return self.photo(lookout, name[8:].removesuffix(".jpg"))
            if name.startswith("surplus/"):
                return self.photo(catalog, name[8:].removesuffix(".jpg"))
            when = parse_qs(url.query).get("when")
            if when:
                return self.replay(name, when[0])
            path = runner.store.path(name)
            try:
                with open(path or "", "rb") as f:
                    body = f.read()
            except OSError:
                return self.reply(404, dict(error="nothing here (yet)"))
            self.reply(200, body, name.rsplit(".", 1)[1])

        do_HEAD = do_GET

        def messages(self, plane, flight):
            if not PLANE.fullmatch(plane):
                return self.reply(404, dict(error="that's not a plane"))
            try:
                self.reply(200, radio.about(plane, flight[:10]))
            except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
                self.reply(502, dict(error=net.clean(e)))

        def corner(self, name):
            try:
                if name == "live.json":
                    return self.reply(200, camera.live())
                body = camera.piece(name.removesuffix(".jpg")) if name.endswith(".jpg") else None
            except (OSError, ValueError) as e:
                return self.reply(502, dict(error=net.clean(e)))
            self.reply(200, body, "jpg") if body else self.reply(404, dict(error="no such piece, or not any more"))

        def photo(self, whose, name):
            try:
                body = whose.picture(name)
            except (OSError, ValueError) as e:
                return self.reply(502, dict(error=net.clean(e)))
            self.reply(200, body, "png" if body.startswith(b"\x89") else "jpg") if body else self.reply(404, dict(error="no picture of that one"))

        def replay(self, name, when):
            m = re.fullmatch(r"feeds/(\w+)\.json", name)
            job = m and runner.jobs.get(m[1])
            if not job or not job.feed.replay:
                return self.reply(404, dict(error="this feed only knows about now"))
            try:
                when = unix(when)
                back = 366 * 86400 if job.feed.gap else time.time()        # as far back as we'll ask a website, or work out ourselves
                if not max(time.time() - back, 1) <= when < time.time() + 366 * 86400:
                    raise ValueError
            except (ValueError, OverflowError):
                return self.reply(400, dict(error="when should look like 2026-11-27T12:00Z, and be within a year"))
            try:
                self.reply(200, runner.replay(m[1], when))
            except Busy:
                self.reply(429, dict(error="still looking back at something else; try again in a few seconds"))
            except (OSError, ValueError, KeyError) as e:
                self.reply(502, dict(error=net.clean(e)))

        def music(self, do, *what, new=True):
            try:
                done = do(*what)
            except KeyError:
                return self.reply(404, dict(error="that's not on the shelf"))
            except (OSError, ValueError, TypeError) as e:
                print("sonos: can't do that,", net.clean(e), flush=True)
                return self.reply(502, dict(error=net.clean(e)))
            if new and "sonos" in runner.jobs:
                runner.run("sonos")                         # so the display hears about the new song right away
            self.reply(200, done)

        @staticmethod
        def form(told="", only=""):
            return post.page(have("tracker", "flights"), told, [n for n in have("message", "notices") if time.time() < n["until"]], have("tickets", "tickets"),
                             watched.ours(runner.store), only)

        def part(self):
            """Which part of the page somebody posted from, if it was only showing one."""
            return post.part(parse_qs(urlsplit(self.headers.get("Referer") or "").query, keep_blank_values=True))

        def body(self):
            long = int(self.headers.get("Content-Length") or 0)
            if not 0 <= long <= FORM:
                raise post.Wrong("That\u2019s too long.")
            return self.rfile.read(long).decode()

        def said(self):
            """What was filled in: {name: words}."""
            body = self.body()
            if "json" in (self.headers.get("Content-Type") or ""):
                return {k: str(v) for k, v in json.loads(body).items() if v is not None}
            return {k: v[0] for k, v in parse_qs(body).items()}

        def send(self, feed, did, do):
            """Do something with a form. A browser goes back to the page, and anything else gets JSON."""
            person = "text/html" in (self.headers.get("Accept") or "")
            try:
                code, done = 200, do()
            except KeyError:                                # it isn't one of ours
                code, done = 404, dict(error="There\u2019s no such thing here.")
            except post.Wrong as e:
                code, done = 400, dict(error=str(e))
            except (OSError, ValueError, AttributeError) as e:
                print(f"{feed}: can't post,", net.clean(e), flush=True)
                code, done = 502, dict(error="That didn\u2019t work: " + net.clean(e))
            if code in (200, 502) and feed in runner.jobs:  # some may have worked
                runner.run(feed)                            # so it's on the display right away
            if not person:
                return self.reply(code, done)
            if code != 200:
                return self.reply(code, self.form(done["error"], self.part()), "html")
            self.send_response(303)                         # so that reloading the page doesn't post it twice
            only = self.part()
            self.send_header("Location", f"/post?{only}&did={did}" if only else f"/post?did={did}")
            self.send_header("Content-Length", "0")
            self.end_headers()

        def do_POST(self):
            origin = self.headers.get("Origin")             # a browser says which site is asking. Other people's can't
            if origin and urlsplit(origin).netloc != self.headers.get("Host"):
                return self.reply(403, dict(error="not from there"))
            tape = re.fullmatch(rf"/{VERSION}/sonos/play/((?:fv|sq)\d+)", self.path)
            if tape:
                return self.music(stereo.play, tape[1])
            if self.path == f"/{VERSION}/sonos/toggle":
                return self.music(stereo.toggle)
            skip = re.fullmatch(rf"/{VERSION}/sonos/skip/(-?(?:1?[1-9]|10|20))", self.path)
            if skip:
                return self.music(stereo.skip, int(skip[1]))
            loud = re.fullmatch(rf"/{VERSION}/sonos/volume/(-?(?:1?[1-9]|10|20))", self.path)
            if loud:
                return self.music(stereo.volume, int(loud[1]), new=False)
            note = re.fullmatch(rf"/{VERSION}/message/delete/([A-Za-z0-9_-]{{1,64}})", self.path)
            if note:
                return self.send("message", "deleted", lambda: throw_away(runner.store, note[1]))
            every = re.fullmatch(rf"/{VERSION}/(notices|flights|tickets|stocks)/clear", self.path)
            if every:
                feed, away = dict(notices=("message", throw_away), flights=("tracker", drop), tickets=("tickets", tickets.drop), stocks=("watched", watched.drop))[every[1]]
                return self.send(feed, "cleared", lambda: post.clear(watched.ours(runner.store) if feed == "watched" else have(feed, every[1]), lambda name: away(runner.store, name), self.said().get("ids", "")))
            if self.path == f"/{VERSION}/flights":
                return self.send("tracker", "flight", lambda: post.flight(self.said(), runner.store))
            if self.path == f"/{VERSION}/notices":
                return self.send("message", "notice", lambda: post.notice(self.said(), runner.store))
            if self.path == f"/{VERSION}/tickets":          # what the page sends is a form, with a block of JSON in it. Anything else is only the block, or words
                form = "urlencoded" in (self.headers.get("Content-Type") or "")
                return self.send("tickets", "ticket", lambda: post.ticket(self.said().get("json", "") if form else self.body(), runner.store))
            flight = re.fullmatch(rf"/{VERSION}/flights/delete/([A-Za-z0-9_-]{{1,64}})", self.path)
            if flight:
                return self.send("tracker", "dropped", lambda: drop(runner.store, flight[1]))
            ticket = re.fullmatch(rf"/{VERSION}/tickets/delete/([A-Za-z0-9_-]{{1,64}})", self.path)
            if ticket:
                return self.send("tickets", "deleted", lambda: tickets.drop(runner.store, ticket[1]))
            if self.path == f"/{VERSION}/stocks":
                return self.send("watched", "stock", lambda: post.stock(self.said(), runner.store))
            stock = re.fullmatch(rf"/{VERSION}/stocks/delete/([A-Za-z0-9.^=%-]{{1,45}})", self.path)
            if stock:
                return self.send("watched", "deleted", lambda: watched.drop(runner.store, unquote(stock[1])))
            if self.path == f"/{VERSION}/trouble" and runner.report:
                return self.trouble()
            m = re.fullmatch(rf"/{VERSION}/feeds/(\w+)/refresh", self.path)
            if not m or m[1] not in runner.jobs:
                return self.reply(404, dict(error="nothing here"))
            runner.refresh(m[1])
            self.reply(200, runner.status()["feeds"][m[1]])

        def trouble(self):
            try:
                said = self.said()
                if said.get("works"):
                    runner.report.works(said.get("app", ""))
                else:
                    runner.report.crashed(*(said.get(k, "") for k in ("app", "name", "where", "words")))
            except (ValueError, AttributeError) as e:
                return self.reply(400, dict(error=net.clean(e)))
            self.reply(200, dict(ok=True))

        def log_message(self, *args):                       # the feeds' own messages are what matters
            pass

    return Handler


class Server(ThreadingHTTPServer):
    """Doesn't take on more callers than it can handle, or wait long for one to say what it wants."""
    daemon_threads = True
    MOST, PATIENCE = 64, 15                                 # callers at once, and seconds for a whole question

    def __init__(self, *a):
        self.free, self.asking = threading.BoundedSemaphore(self.MOST), {}
        super().__init__(*a)

    def process_request(self, line, who):
        if not self.free.acquire(blocking=False):
            return self.shutdown_request(line)
        self.asking[line] = time.monotonic() + self.PATIENCE
        try:
            super().process_request(line, who)
        except BaseException:                               # no thread to be had
            self.heard(line)
            self.free.release()
            raise

    def process_request_thread(self, line, who):
        try:
            super().process_request_thread(line, who)
        finally:
            self.heard(line)
            self.free.release()

    def heard(self, line):
        self.asking.pop(line, None)

    def service_actions(self):                              # twice a second
        for line, ends in list(self.asking.items()):
            if time.monotonic() > ends:
                self.heard(line)
                try:
                    line.shutdown(socket.SHUT_RDWR)
                except OSError:                             # they left already
                    pass


def serve(runner, host, port):
    return Server((host, port), handler(runner))
