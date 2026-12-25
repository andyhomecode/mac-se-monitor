"""The shared folder, over HTTP. Same names, same JSON.

  GET  /                          a page for people
  GET  /v1/status.json            how every feed is doing
  GET  /v1/feeds/moon.json        what a feed last found
  GET  /v1/feeds/moon.json?when=2026-11-27T12:00Z     at another time, for the feeds that can
  GET  /v1/pictures/...           pictures a feed's answer points to
  GET  /v1/messages/a44212.json?flight=UAL1875        what a plane has been saying, by its hex address. Asks when you do
  POST /v1/feeds/moon/refresh     look again now, then say how that feed is doing
  POST /v1/sonos/play/fv76        put one of the playlists in feeds/sonos_playlists.json on the stereo, in the rooms and as loud as feeds/sonos.py says
  POST /v1/sonos/toggle           pause the music, or let it go on
  POST /v1/sonos/skip/1           the next song. -1 is the one before, and it goes up to 20
  POST /v1/home/do/hue-off-0      do one of the actions in feeds/home.json. Setting up waits up to a minute for the button on the bridge
  GET  /healthz                   for Docker"""
import datetime as dt
import html
import re
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

import house
import net
from feeds import sonos
from messages import PLANE, Messages
from store import VERSION, encode

TYPES = {"json": "application/json; charset=utf-8", "png": "image/png", "jpg": "image/jpeg", "gif": "image/gif"}
PAGE = """<!DOCTYPE html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<meta http-equiv="refresh" content="30"><title>Mac SE data service</title><style>
body{font:15px/1.4 Geneva,Verdana,sans-serif;margin:2em;color:#000;background:#fff}
table{border-collapse:collapse}td,th{border-bottom:1px solid #000;padding:.4em 1em .4em 0;text-align:left;vertical-align:top}
.bad{background:#000;color:#fff;padding:0 .4em}</style>
<h1>Mac SE data service</h1><p>%s</p><table><tr><th>Feed<th>State<th>Last answer<th>Next look<th>Notes</tr>%s</table>
<p><a href="/v1/status.json">The same, as JSON</a></p></html>"""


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
    radio = Messages()

    class Handler(BaseHTTPRequestHandler):
        timeout = 15                                        # seconds, for a caller that goes quiet
        server_version, sys_version = "MacSE", ""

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
            if url.path == "/healthz":
                ok = runner.healthy()
                return self.reply(200 if ok else 503, dict(ok=ok))
            name = url.path.removeprefix(f"/{VERSION}/") if url.path.startswith(f"/{VERSION}/") else ""
            if name == "status.json":
                return self.reply(200, runner.status())
            if name.startswith("messages/"):
                return self.messages(name[9:].removesuffix(".json"), parse_qs(url.query).get("flight", [""])[0])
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

        def replay(self, name, when):
            m = re.fullmatch(r"feeds/(\w+)\.json", name)
            job = m and runner.jobs.get(m[1])
            if not job or not job.feed.replay:
                return self.reply(404, dict(error="this feed only knows about now"))
            try:
                when = unix(when)
                if not 0 < when < time.time() + 366 * 86400:
                    raise ValueError
            except (ValueError, OverflowError):
                return self.reply(400, dict(error="when should look like 2026-11-27T12:00Z"))
            try:
                self.reply(200, runner.replay(m[1], when))
            except (OSError, ValueError, KeyError) as e:
                self.reply(502, dict(error=net.clean(e)))

        def stereo(self, do, *what):
            try:
                done = do(*what)
            except KeyError:
                return self.reply(404, dict(error="that's not on the shelf"))
            except (OSError, ValueError, TypeError) as e:
                print("sonos: can't do that,", net.clean(e), flush=True)
                return self.reply(502, dict(error=net.clean(e)))
            if "sonos" in runner.jobs:
                runner.run("sonos")                         # so the display hears about the new song right away
            self.reply(200, done)

        def do_at_home(self, what):
            home = runner.jobs["home"].feed
            try:
                home.at(runner.store).do(what)
            except KeyError:
                return self.reply(404, dict(error="that can't be done"))
            except house.Busy:
                return self.reply(409, dict(error="still doing the last thing"))
            except TimeoutError as e:
                return self.reply(504, dict(error=str(e) or "no answer"))
            except Exception as e:                          # whatever the bridges come up with
                print(f"home: {type(e).__name__}: {net.clean(e)}", flush=True)
                return self.reply(502, dict(error="that didn't work"))
            runner.run("home")
            self.reply(200, dict(ok=True))

        def do_POST(self):
            origin = self.headers.get("Origin")             # a browser says which site is asking. Other people's can't
            if origin and urlsplit(origin).netloc != self.headers.get("Host"):
                return self.reply(403, dict(error="not from there"))
            job = re.fullmatch(rf"/{VERSION}/home/do/([A-Za-z0-9-]{{1,80}})", self.path)
            if job and "home" in runner.jobs:
                return self.do_at_home(job[1])
            tape = re.fullmatch(rf"/{VERSION}/sonos/play/((?:fv|sq)\d+)", self.path)
            if tape:
                return self.stereo(sonos.play, tape[1])
            if self.path == f"/{VERSION}/sonos/toggle":
                return self.stereo(sonos.toggle)
            skip = re.fullmatch(rf"/{VERSION}/sonos/skip/(-?(?:1?[1-9]|10|20))", self.path)
            if skip:
                return self.stereo(sonos.skip, int(skip[1]))
            m = re.fullmatch(rf"/{VERSION}/feeds/(\w+)/refresh", self.path)
            if not m or m[1] not in runner.jobs:
                return self.reply(404, dict(error="nothing here"))
            runner.refresh(m[1])
            self.reply(200, runner.status()["feeds"][m[1]])

        def log_message(self, *args):                       # the feeds' own messages are what matters
            pass

    return Handler


def serve(runner, host, port):
    server = ThreadingHTTPServer((host, port), handler(runner))
    server.daemon_threads = True
    return server
