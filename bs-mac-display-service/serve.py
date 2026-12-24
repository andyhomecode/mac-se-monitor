#!/usr/bin/env python3
"""The display service: runs the show without a screen, and hands out the picture. It never uses the internet.

  python3 bs-mac-display-service/serve.py        run it, on http://localhost:8343

  GET  /                the show, in a web page
  GET  /screen.png      the picture right now
  GET  /screen.bin      the same, 21,888 bytes: rows top down, leftmost pixel in the high bit
  GET  /stream          every picture, one after another (multipart PNG)
  GET  /status.json     which scene is on, and which could be
  POST /next /previous /pause /lock /again /show/<scene>
  POST /key/<key>       pageup, pagedown and up pick an app from a list. left and right are the wheel, down is its click

Scenes with nothing real and recent to show are skipped. The data comes from $MAC_DATA, the data service's folder
or address. When nobody's watching, it draws once a second instead of every frame."""
import argparse
import html
import io
import json
import os
import signal
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import feeds
import macui
from screen import pack
from show import KEYS, SCENES, Show, called

IDLE = 30                                                   # seconds after the last look before it slows down
STREAMS = 8                                                 # most watchers at once
PAGE = """<!DOCTYPE html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Mac SE</title><style>
body{margin:0;min-height:100vh;background:#222;display:grid;place-content:center;gap:1em;justify-items:center}
img{width:min(96vw,1024px,max(320px,(100vh - 9em)*1.497));aspect-ratio:512/342;image-rendering:pixelated;background:#000}
div{text-align:center}button,select{margin:.2em 0;font:15px Geneva,Verdana,sans-serif;background:#fff;color:#000;border:1px solid #000;border-radius:6px;padding:.4em 1.2em}
[aria-pressed=true]{background:#000;color:#fff;border-color:#fff}</style>
<img src="/stream" alt="What the Mac SE is showing"><div>
<button data-do="previous">Previous</button> <button data-do="pause">Pause</button> <button data-do="next">Next</button>
<button data-do="lock">Lock</button>
<select aria-label="Scene">OPTIONS</select></div>
<div><button data-do="key/pageup">Page Up</button> <button data-do="key/pagedown">Page Down</button> <button data-do="key/up">&uarr; Open</button>
<button data-do="key/left">&larr; Wheel</button> <button data-do="key/right">Wheel &rarr;</button> <button data-do="key/down">&darr; Click</button></div>
<script>
let line = Promise.resolve()                                // one press after another, so they arrive in order
const press = what => line = line.then(() => fetch("/" + what, {method: "POST"})).catch(() => {}), pick = document.querySelector("select")
let hold = 0                                                // until when to leave the menu alone, while it's open or a scene's coming up
for (const b of document.querySelectorAll("button")) b.onclick = () => { hold = 0; press(b.dataset.do).then(() => setTimeout(look, 150)) }
const KEYS = {PageUp: "pageup", PageDown: "pagedown", ArrowUp: "up", ArrowLeft: "left", ArrowRight: "right", ArrowDown: "down"}
addEventListener("keydown", e => {
  if (!KEYS[e.key] || e.ctrlKey || e.metaKey || e.altKey || document.activeElement === pick) return
  e.preventDefault()
  press("key/" + KEYS[e.key])
})
pick.onfocus = () => { hold = Date.now() + 10000 }
pick.onchange = () => { hold = Date.now() + 5000; press("show/" + pick.value); pick.blur() }
async function look() {
  try {
    const s = await (await fetch("/status.json")).json()
    for (const o of pick.options) {
      o.text = o.dataset.name + (s.available.includes(o.value) ? "" : " (nothing to show)")      // picking it says why
    }
    for (const [what, on] of [["pause", s.paused], ["lock", s.locked]])
      document.querySelector(`[data-do=${what}]`).setAttribute("aria-pressed", on)
    document.querySelector("[data-do=lock]").textContent = s.locked ? `Locked, ${Math.ceil(s.lock_left / 60)} min left` : "Lock"
    if (Date.now() > hold) pick.value = s.scene
  } catch {}                                                // the server's restarting, say
}
look(); setInterval(look, 1000)
</script></html>"""


class Screen:
    """The picture that's up, for everyone who's looking."""

    def __init__(self, show):
        self.show, self.changed, self.wake = show, threading.Condition(), threading.Event()
        self.frame, self.number, self.looked, self.beat, self.streams = show.shown, 0, 0, time.time(), 0
        self.keys, self.stopping = [], False                # keys: things for the show to do, between two pictures

    def run(self):
        due = time.time()
        while not self.stopping:
            while self.keys:
                self.keys.pop(0)()
            start = time.time()
            frame, delay = self.show.tick()
            with self.changed:
                self.frame, self.number, self.beat = frame, self.number + 1, time.time()
                self.changed.notify_all()
            if time.time() - self.looked > IDLE:
                delay = 1
            due = max(due + delay, start)
            if self.wake.wait(max(due - time.time(), 0)):
                self.wake.clear()
                due = time.time()

    def look(self):
        idle = time.time() - self.looked > IDLE
        self.looked = time.time()
        if idle:
            self.wake.set()

    def press(self, what):
        self.keys.append(what)
        self.look()
        self.wake.set()

    def after(self, number):
        """The first picture newer than that one, and its number."""
        self.look()
        with self.changed:
            self.changed.wait_for(lambda: self.number > number, 5)
            return self.frame, self.number


def png(frame):
    out = io.BytesIO()
    Image.fromarray(frame).save(out, "PNG", compress_level=1)
    return out.getvalue()


def title(name):
    """What the desktop calls a scene, ready for HTML."""
    return html.escape(called(name))


def handler(screen):
    show = screen.show

    def pause():
        show.paused = not show.paused
    keys = {"/next": lambda: show.go(1), "/previous": lambda: show.go(-1), "/pause": pause, "/lock": show.lock, "/again": show.again}
    keys.update({f"/key/{name}": lambda name=name: show.key(name) for name in KEYS})
    keys.update({f"/show/{name}": lambda name=name: show.go_to(name) for name in show.names})

    # The menu goes by folder, like the desktop
    option = lambda n: f'<option value="{n}" data-name="{title(n)}">{title(n)}</option>'
    groups = {}
    for n in show.names:
        groups.setdefault(macui.folder_of(n) or "Desktop", []).append(n)
    page = PAGE.replace("OPTIONS", "".join(f'<optgroup label="{g}">{"".join(map(option, groups[g]))}</optgroup>'
                                           for g in ("Desktop", *macui.FOLDERS) if g in groups))

    class Handler(BaseHTTPRequestHandler):
        timeout = 15
        server_version, sys_version = "MacSE", ""

        def reply(self, code, body, kind="application/json"):
            body = body if isinstance(body, bytes) else body.encode() if isinstance(body, str) else json.dumps(body).encode()
            self.send_response(code)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)

        def do_GET(self):
            if self.path == "/":
                self.reply(200, page, "text/html; charset=utf-8")
            elif self.path == "/healthz":
                ok = time.time() - screen.beat < 60
                self.reply(200 if ok else 503, dict(ok=ok))
            elif self.path == "/status.json":
                self.reply(200, dict(scene=show.scene.name, changing=show.change is not None, paused=show.paused, locked=bool(show.locked),
                                     lock_left=round(max(show.locked - time.time(), 0)) if show.locked else None,
                                     scenes=show.names, available=show.available()))
            elif self.path == "/screen.png":
                screen.look()
                self.reply(200, png(screen.frame), "image/png")
            elif self.path == "/screen.bin":
                screen.look()
                self.reply(200, pack(screen.frame), "application/octet-stream")
            elif self.path == "/stream" and self.command == "GET":
                self.stream()
            else:
                self.reply(404, dict(error="nothing here"))

        do_HEAD = do_GET

        def stream(self):
            if screen.streams >= STREAMS:
                return self.reply(503, dict(error="too many people watching"))
            screen.streams += 1
            try:
                self.send_response(200)
                self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=frame")
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                n = 0
                while not screen.stopping:
                    frame, n = screen.after(n)
                    body = png(frame)
                    self.wfile.write(b"--frame\r\nContent-Type: image/png\r\nContent-Length: %d\r\n\r\n%s\r\n" % (len(body), body))
            except OSError:                                 # they left
                pass
            finally:
                screen.streams -= 1

        def do_POST(self):
            if self.path not in keys:
                return self.reply(404, dict(error="nothing here"))
            screen.press(keys[self.path])
            self.reply(202, dict(ok=True))

        def log_message(self, *args):
            pass

    return Handler


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", help="the data service's address, or its folder")
    ap.add_argument("--host", default="127.0.0.1", help="0.0.0.0 to let other machines in")
    ap.add_argument("--port", type=int, default=8343)
    a = ap.parse_args()
    feeds.WHERE = a.data or feeds.WHERE
    screen = Screen(Show(list(SCENES), skip=True))
    server = ThreadingHTTPServer((a.host, a.port), handler(screen))
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, daemon=True).start()

    def stop(*_):
        screen.stopping = True
        screen.wake.set()
    for s in (signal.SIGTERM, signal.SIGINT):
        signal.signal(s, stop)
    print(f"the show, on http://{a.host}:{a.port}, with data from {feeds.WHERE}", flush=True)
    screen.run()
    server.server_close()


if __name__ == "__main__":
    main()
