#!/usr/bin/env python3
"""The display service: runs the show without a screen, and hands out the picture. It never uses the internet.

  python3 bs-mac-display-service/serve.py        run it, on http://localhost:8343

  GET  /                the show, in a web page
  GET  /screen.png      the picture right now
  GET  /screen.bin      the same, 21,888 bytes: rows top down, leftmost pixel in the high bit
  GET  /stream          every picture, one after another (multipart PNG). One that hasn't changed is sent once more, then
                        only every 5 seconds, to say it's still here: after 15 with nothing, take it for lost and connect again
  GET  /stream.bin      the same as only what's changed, for the web page and the ESP32s. See Changes, and DESIGN.md
                        With ?sounds on the end, it says what to play, too. With ?sounds=all, that has what goes on inside the apps
  GET  /sounds.json     what a device should have ready to play: [{name, url}], and each url is a WAV
  GET  /sounds          every sound there is, on a web page, to listen to
  GET  /noticeboard/    only the Notice Board, in a web page: whatever else the show is doing, and without waking it
  GET  /pictures        every picture a notice can have by name
  GET  /status.json     which scene is on, and which could be
  POST /key/<key>       pageup, pagedown and up are the knob for apps, turned back, turned on and pressed: it goes from folder to folder, and left and right then go through the apps. left, right and down
                        are the one for what's inside an app. up-hold is the first one held down, for what's pinned, or for an app's options in the list of apps. down-hold is the other, to go back (but it opens the catalog in the Stereo app, and calls the saucer in the Planetarium). In Etch A Mac both knobs draw, and up quits it. The buttons are power, lock, play (the stereo, or pause; held down, play-hold, it brings up the Stereo app), quiet (once for emergencies only until 4 in the morning, twice for no alerts at all), mute (held down, mute-hold, it brings up the Sounds app) and saver
  POST /next /previous /pause /again /show/<scene>      for programs

Scenes with nothing real and recent to show are skipped. The data comes from $MAC_DATA, the data service's folder
or address.

A viewer is whoever has /stream or /stream.bin open, or keeps asking for /screen.png or /screen.bin. The web page counts while it can be
seen: hidden, it hangs up. Half a minute after the last viewer the show stops where it is, and nothing is drawn. The next one
wakes it, and if that's after more than a minute it begins with something new, not an old picture. Asking for /status.json
or /healthz isn't watching."""
import argparse
import io
import json
import os
import signal
import socket
import sys
import threading
import time
import urllib.parse
import zlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import feeds
import gallery
import sounds
from scenes.notice import Notice
from screen import pack
from show import BUTTONS, HOLDS, KEYS, SCENES, Show

IDLE = 30                                                   # seconds after the last look before it goes to sleep
SNORE = 20                                                  # seconds between signs of life while it's asleep, for /healthz
GONE = 20                                                   # seconds until a viewer who's stopped answering, such as one whose plug was pulled, has left
WAITING = 50                                                # most key presses the show hasn't got to yet
TWICE = .1                                                  # seconds until a picture that hasn't changed is sent once more: Chrome only shows one when the next begins
STILL = 5                                                   # seconds until a picture that hasn't changed is sent again, to say we're still here
WHOLE = 30                                                  # seconds until /stream.bin sends a whole picture again, in case a viewer has got a dot wrong
LATE = 1                                                    # seconds after which a sound isn't worth sending any more
STREAMS = 8                                                 # most watchers at once
PAGE = """<!DOCTYPE html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Mac SE</title><style>
body{margin:0;min-height:100vh;background:#222;display:grid;place-content:center;gap:1em;justify-items:center;font:15px Geneva,Verdana,sans-serif}
canvas{width:min(96vw,1024px,max(320px,(100vh - 21em)*1.497));aspect-ratio:512/342;image-rendering:pixelated;background:#000}
#pad{display:flex;flex-wrap:wrap;gap:1em 2em;align-items:center;justify-content:center;background:#e2ddc8;color:#222;border-radius:14px;padding:1em 1.6em;max-width:92vw;box-sizing:border-box}
#pad label{display:grid;justify-items:center;gap:.4em}
.dial{width:104px;height:104px;border-radius:50%;border:2px solid #222;background:#cfc9b2;padding:0;cursor:grab;touch-action:none;user-select:none;-webkit-user-select:none;-webkit-touch-callout:none;position:relative;transform:rotate(var(--turn,0deg))}
.dial::after{content:"";position:absolute;left:47px;top:7px;width:7px;height:26px;border-radius:4px;background:#222}
.dial:active{background:#b9b297}
#keys{display:grid;grid-template-columns:repeat(3,minmax(0,8.6em));gap:.6em}
@media(max-width:760px){#pad{gap:1em 3em;padding:1em}#keys{order:3;width:100%;justify-content:center}}
#keys button{font:inherit;touch-action:manipulation;user-select:none;-webkit-user-select:none;-webkit-touch-callout:none;height:3.1em;padding:0 .3em;background:#f4f1e4;color:#222;border:2px solid #222;border-radius:8px;cursor:pointer}
#keys [aria-pressed=true]{background:#222;color:#fff}
button:focus-visible{outline:3px solid #06c;outline-offset:3px}
#wide{font:inherit;color:#bbb;background:none;border:0;padding:.5em;cursor:pointer;text-align:center;touch-action:manipulation}#wide span{display:inline-block;color:#fff;border:1px solid #999;border-radius:8px;padding:.5em 1.2em;margin-bottom:.5em}#wide:hover span{background:#444}
.full,.full body{background:#000;overflow:hidden}.full #pad,.full #wide{display:none}.full canvas{position:fixed;inset:0;width:100%;height:100%;aspect-ratio:auto;object-fit:contain;cursor:pointer}</style>
<canvas width="512" height="342" role="img" aria-label="What the Mac SE is showing"></canvas>
<div id="pad">
<label><button class="dial" data-back="pageup" data-on="pagedown" data-press="up" aria-label="Apps knob: turn to go through the folders, and the other knob for the apps in them, press to open one, hold for what's pinned, or in the list of apps, for the options of one"></button>Apps</label>
<div id="keys">
<button data-do="power" aria-pressed="false">Power</button><button data-do="lock" aria-pressed="false">Lock</button><button data-do="play" data-hold="play-hold" title="Hold for the Stereo">Play/Pause</button>
<button data-do="quiet" aria-pressed="false">Quiet</button><button data-do="mute" data-hold="mute-hold" title="Hold for Sounds" aria-pressed="false">Mute</button><button data-do="saver" aria-pressed="false">Screen Saver</button></div>
<label><button class="dial" data-back="left" data-on="right" data-press="down" aria-label="Inside knob: press to open or close the details, hold to go back"></button>Inside</label>
</div>
<button id="wide"><span>Full Screen</span><br>Only in this browser. The Mac doesn\u2019t change. Tap the picture to come back</button>
<script>
// Full screen is this page's own business, and the show never hears of it. A telephone that can't do it still fills its window
const page = document.documentElement, isFull = () => page.classList.contains("full")
const leave = () => { page.classList.remove("full"); if (document.fullscreenElement) document.exitFullscreen().catch(() => {}) }
document.getElementById("wide").onclick = async () => {
  page.classList.add("full")
  try { await page.requestFullscreen({navigationUI: "hide"}) } catch {}
  if (!isFull()) leave()                                    // a tap came before it was done
}
document.querySelector("canvas").onclick = () => { if (isFull()) leave() }
document.addEventListener("fullscreenchange", () => { if (!document.fullscreenElement) leave() })           // Escape, or a swipe
addEventListener("keydown", e => { if (e.key == "Escape" && isFull()) leave() })
let line = Promise.resolve()                                // one press after another, so they arrive in order
const press = what => line = line.then(() => fetch("/key/" + what, {method: "POST"})).catch(() => {})
const HOLD = 500                                            // milliseconds until a press is a hold
for (const b of document.querySelectorAll("#keys button")) {
  let timer = 0, held = false
  b.onclick = () => { if (!held) press(b.dataset.do).then(() => setTimeout(look, 150)); held = false }
  if (!b.dataset.hold) continue
  b.onpointerdown = e => { held = false; if (!e.button) timer = setTimeout(() => { held = true; press(b.dataset.hold) }, HOLD) }
  b.onpointerup = b.onpointerleave = b.onpointercancel = () => clearTimeout(timer)
  b.oncontextmenu = e => e.preventDefault()                 // a long touch isn't a right click
}
const CLICK = 18                                            // degrees from one click of a knob to the next: 20 in a turn
for (const dial of document.querySelectorAll(".dial")) {
  let at = 0, rolled = 0, last = 0, held = null, dragged = false, timer = 0
  const turn = n => {                                       // that many clicks, backward if it's negative
    at += n * CLICK
    dial.style.setProperty("--turn", at + "deg")
    for (let k = 0; k < Math.abs(n); k++) press(n < 0 ? dial.dataset.back : dial.dataset.on)
  }
  dial.onclick = () => { if (!dragged) press(dial.dataset.press); dragged = false }              // dragged: or held, and that's been sent
  dial.oncontextmenu = e => e.preventDefault()              // a long touch isn't a right click
  dial.parentElement.addEventListener("wheel", e => {
    if (e.ctrlKey) return                                   // that's zooming the page
    e.preventDefault()
    const by = (e.deltaY || e.deltaX) * [1, 33, 400][e.deltaMode], now = Date.now()
    if (now - last > 200 || by * rolled < 0) rolled = 0
    last = now
    if (Math.abs(by) >= 90) { rolled = 0; return turn(Math.sign(by) * Math.min(Math.round(Math.abs(by) / 110) || 1, 3)) }        // a mouse: a notch is a click
    rolled += by                                            // a trackpad: every so far
    const n = Math.trunc(rolled / 40)
    if (n) { rolled -= n * 40; turn(Math.sign(n)) }
  }, {passive: false})
  const angle = e => { const r = dial.parentElement.getBoundingClientRect(); return Math.atan2(e.clientY - r.top - 54, e.clientX - r.left - r.width / 2) * 180 / Math.PI }
  dial.onpointerdown = e => {
    if (e.button) return
    held = angle(e); dragged = false; dial.setPointerCapture(e.pointerId)
    clearTimeout(timer)
    timer = setTimeout(() => { if (held !== null && !dragged) { dragged = true; press(dial.dataset.press + "-hold") } }, HOLD)
  }
  dial.onpointermove = e => {
    if (held === null) return
    const far = ((angle(e) - held + 540) % 360) - 180, n = Math.trunc(far / CLICK)
    if (n) { held += n * CLICK; dragged = true; clearTimeout(timer); turn(n) }
  }
  dial.onpointerup = dial.onpointercancel = () => { held = null; clearTimeout(timer) }
}

const KEYS = {PageUp: "pageup", PageDown: "pagedown", ArrowUp: "up", ArrowLeft: "left", ArrowRight: "right", ArrowDown: "down"}, down = {}
addEventListener("keydown", e => {
  if (!KEYS[e.key] || e.ctrlKey || e.metaKey || e.altKey) return
  e.preventDefault()
  const what = KEYS[e.key]
  if (what != "up" && what != "down") return press(what)
  if (e.repeat || down[what]) return                        // a press goes out when it's let go, or as a hold
  down[what] = setTimeout(() => { down[what] = "held"; press(what + "-hold") }, HOLD)
})
addEventListener("keyup", e => {
  const what = KEYS[e.key]
  if (!down[what]) return
  if (down[what] != "held") { clearTimeout(down[what]); press(what) }
  down[what] = 0
})
addEventListener("blur", () => { for (const what in down) { if (down[what] != "held") clearTimeout(down[what]); down[what] = 0 } })
let lost = false                                            // was the server gone, the last time we looked?
async function look() {
  try {
    const s = await (await fetch("/status.json")).json()
    if (lost) { lost = false; watch() }
    const say = (what, on, words) => { const b = document.querySelector(`[data-do=${what}]`); b.setAttribute("aria-pressed", on); if (words) b.textContent = words }
    say("power", s.off, s.off ? "Power: off" : "Power")
    say("lock", s.locked, s.locked ? `Locked, ${Math.ceil(s.lock_left / 60)} min` : "Lock")
    say("quiet", s.quiet, s.silent ? "No alerts till 4" : s.quiet ? "Emergencies only till 4" : "Quiet")
    say("mute", s.muted, s.muted ? "Sound off" : "Mute")
    say("saver", s.saver)
  } catch { lost = true }                                   // the server's restarting, say
}
// The picture comes just as it does for the ESP32s, so this shows whether that works. DESIGN.md has the format
const picture = document.querySelector("canvas"), pen = picture.getContext("2d"), image = pen.createImageData(512, 342), dots = new Uint32Array(image.data.buffer)
const unpack = async packed => new Uint8Array(await new Response(new Blob([packed]).stream().pipeThrough(new DecompressionStream("deflate"))).arrayBuffer())
function paint(bits) {
  for (let i = 0; i < dots.length; i++) dots[i] = bits[i >> 3] & 128 >> (i & 7) ? 0xffffffff : 0xff000000
  pen.putImageData(image, 0, 0)
  picture.style.opacity = 1
}
// Sounds. The show says when, and this page plays them. A browser won't let it until somebody has touched the page once
const tapes = {}, speaker = window.AudioContext && new AudioContext(), volume = speaker && speaker.createGain()
if (speaker) { volume.gain.value = .35; volume.connect(speaker.destination) }
const tape = async url => speaker.decodeAudioData(await (await fetch(url, {cache: "no-cache"})).arrayBuffer())
async function load() {                                     // the ones it uses, so they're here in time. Any other comes when it's needed
  if (!speaker || Object.keys(tapes).length) return
  try {
    for (const s of await (await fetch("/sounds.json")).json()) tapes[s.name] = await tape(s.url)
  } catch { }                                               // the next time the picture comes back, then
}
for (const touch of ["pointerdown", "pointerup", "keydown"]) addEventListener(touch, () => { if (speaker && speaker.state != "running") speaker.resume().catch(() => {}) }, {capture: true, passive: true})
async function wound(name) {                                // the tape, ready to play
  if (!tapes[name]) tapes[name] = await tape("/sounds/" + encodeURIComponent(name) + ".wav")
  if (speaker.state != "running") await speaker.resume()    // the first touch has only just turned it on
}
function start(name, loop) {
  const s = speaker.createBufferSource()
  s.buffer = tapes[name]; s.loop = loop; s.connect(volume); s.start()
  return s
}
let voice = null, last = 0                                 // an SE has one voice: a new sound cuts off the last
async function play(name) {
  if (!speaker) return
  const asked = Date.now(), mine = ++last
  try { await wound(name) } catch { return }
  if (mine != last || Date.now() - asked > 400) return      // there's a newer one, or it's too late
  if (voice) voice.stop()
  voice = start(name)
}
let voices = []                                            // but a game wants more: three at once, and a fourth cuts off the first
async function effect(name) {
  if (!speaker) return
  if (!name) { for (const v of voices) v.stop(); return }  // they've gone, or it's quiet
  const asked = Date.now()
  try { await wound(name) } catch { return }
  if (Date.now() - asked > 400) return
  const s = start(name)
  s.onended = () => voices = voices.filter(v => v != s)
  voices.push(s)
  if (voices.length > 3) voices.shift().stop()
}
let under = null, wanted = ""                              // and what goes round and round under those, until it's told to stop
async function hum(name) {
  if (!speaker || name == wanted) return
  wanted = name
  if (under) under.stop()
  under = null
  if (!name) return
  try { await wound(name) } catch { return }
  if (name == wanted && !under) under = start(name, true)
}
let caller = null                                          // the connection we have, to hang up
async function watch() {                                    // only while the page can be seen, so the server can sleep
  if (caller) caller.abort()
  caller = null; hum(""); effect("")
  if (document.hidden) return
  look(); load()
  const mine = caller = new AbortController()
  let timer, have = new Uint8Array(0), bits = null
  const alive = () => { clearTimeout(timer); timer = setTimeout(() => mine.abort(), 15000) }     // it says something every 5 seconds
  try {
    alive()
    const reader = (await fetch("/stream.bin?sounds=all", {signal: mine.signal, cache: "no-store"})).body.getReader()
    for (;;) {
      const {done, value} = await reader.read()
      if (done) break
      alive()
      const more = new Uint8Array(have.length + value.length)
      more.set(have); more.set(value, have.length); have = more
      let news = false
      while (have.length >= 3 && have.length >= 3 + (have[1] << 8 | have[2])) {
        const kind = String.fromCharCode(have[0]), end = 3 + (have[1] << 8 | have[2])
        const does = {S: play, E: effect, M: hum}[kind]
        if (does) does(new TextDecoder().decode(have.subarray(3, end)))
        else if (end > 3) {
          const got = await unpack(have.subarray(3, end))
          if (got.length != 21888 || !(kind == "K" || kind == "C" && bits)) throw "not a picture"
          if (kind == "C") for (let i = 0; i < got.length; i++) got[i] ^= bits[i]
          bits = got; news = true
        }
        have = have.subarray(end)
      }
      if (news && caller == mine) paint(bits)              // only the latest, if there were several
    }
  } catch { }                                               // the server's gone, or it's nonsense: begin again
  clearTimeout(timer); mine.abort()
  if (caller != mine) return                               // we hung up, or there's a newer one
  picture.style.opacity = .4; hum(""); effect("")
  setTimeout(() => { if (caller == mine) watch() }, 3000)
}
document.addEventListener("visibilitychange", watch)
addEventListener("pageshow", e => { if (e.persisted) watch() })
watch(); setInterval(() => { if (!document.hidden) look() }, 1000)
</script></html>"""


BOARD = """<!DOCTYPE html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Notice Board</title><style>
body{margin:0;min-height:100vh;background:#222;display:grid;place-content:center}
img{width:min(100vw,calc(100vh*1.497));aspect-ratio:512/342;image-rendering:pixelated;background:#000}</style>
<img alt="The Notice Board"><script>
const picture = document.querySelector("img")
const next = wait => setTimeout(() => { if (document.hidden) next(1000); else picture.src = "/noticeboard/screen.png?" + Date.now() }, wait)
picture.onload = () => next(120); picture.onerror = () => next(3000)
next(0)
</script></html>"""


class Board:
    """The Notice Board by itself, for its own page. It's made again when there's something new, or the time on it is old."""

    def __init__(self, sample=False):
        self.sample, self.lock, self.scene, self.key = sample, threading.Lock(), None, None

    def picture(self):
        with self.lock:
            key = json.dumps([{k: v for k, v in n.items() if k not in ("sent", "until")} for n in feeds.notices(self.sample)]), int(time.time() // 600)
            if key != self.key:
                self.scene, self.key = Notice(self.sample, always=True), key
            return self.scene.frame(int(time.time() * self.scene.fps) % self.scene.frames)


class Screen:
    """The picture that's up, for everyone who's looking."""

    def __init__(self, show):
        self.show, self.changed, self.wake = show, threading.Condition(), threading.Event()
        self.frame, self.number, self.looked, self.beat, self.streams = show.shown, 0, 0, time.time(), 0
        self.sounds, self.humming = [], ""                  # [(the number of the picture it came with, when, its letter in the stream, its name)], the last few. And what goes on under them
        self.keys, self.stopping = [], False                # keys: things for the show to do, between two pictures
        self.asleep = False

    def run(self):
        due = time.time()
        while not self.stopping:
            if time.time() - self.looked > IDLE:
                self.sleep()
                due = time.time()
                continue                                    # it may have been told to stop
            while self.keys:
                self.keys.pop(0)()
            start = time.time()
            frame, delay = self.show.tick()
            with self.changed:
                self.sounds = [s for s in self.sounds if start - s[1] < LATE] + [
                    (self.number + 1, start, letter, name) for letter, some in (("S", self.show.heard()), ("E", self.show.overheard())) for name in some if letter == "E" and not name or sounds.data(name)]
                self.humming = self.show.humming
                self.frame, self.number, self.beat, self.asleep = frame, self.number + 1, time.time(), False
                self.changed.notify_all()
            due = max(due + delay, start)
            if self.wake.wait(max(due - time.time(), 0)):
                self.wake.clear()
                due = time.time()

    def sleep(self):
        """Nothing at all, until somebody looks."""
        began = time.time()
        self.asleep = True
        while time.time() - self.looked > IDLE and not self.stopping:
            self.beat = time.time()
            self.wake.wait(SNORE)
            self.wake.clear()
        if not self.stopping:
            self.show.slept(time.time() - began)

    def look(self):
        self.looked = time.time()
        if self.asleep:
            self.wake.set()

    def press(self, what):
        if len(self.keys) < WAITING:                        # nobody's fingers are that fast
            self.keys.append(what)
        self.look()
        self.wake.set()

    def heard(self, first, last):
        """The sounds that came after that picture, up to that one: [(letter, name)]."""
        now = time.time()
        return [(letter, name) for n, when, letter, name in list(self.sounds) if first < n <= last and now - when < LATE]

    def after(self, number):
        """The first picture newer than that one, and its number. If the show's asleep, the first one after it wakes."""
        with self.changed:
            if self.asleep:
                number = self.number
            self.look()
            self.changed.wait_for(lambda: self.number > number, 5)
            return self.frame, self.number


def png(frame):
    out = io.BytesIO()
    Image.fromarray(frame).save(out, "PNG", compress_level=1)
    return out.getvalue()


class Pngs:
    """What one viewer of /stream gets: a whole PNG for each picture that's new."""
    kind = "multipart/x-mixed-replace; boundary=frame"

    def __init__(self):
        self.last, self.sent, self.wait = None, 0, 0

    def next(self, frame, now):
        dots = pack(frame)
        if dots == self.last and now - self.sent < self.wait:
            return b""
        self.wait = STILL if dots == self.last else TWICE
        self.last, self.sent, body = dots, now, png(frame)
        return b"--frame\r\nContent-Type: image/png\r\nContent-Length: %d\r\n\r\n%s\r\n" % (len(body), body)


class Changes:
    """What one viewer of /stream.bin gets. Each message is a letter, a length in two bytes, high one first, and that many bytes, packed with zlib.
    K is a whole picture, as in /screen.bin. C is the dots to flip in the last one, laid out the same way. With a length of 0, nothing's changed.

    With ?sounds there's S, too: the name of a sound to play right now, as it is and not packed. Only for those who ask, since others hang up on a letter they don't know.
    With ?sounds=all there's also E, a sound from inside an app, or with no name, no more of those; and M, what goes round and round under those from now on, or nothing at all with no name.

    It's always against the last picture this viewer was sent, so one that's too slow for them all can miss some."""
    kind = "application/octet-stream"

    def __init__(self):
        self.last, self.sent, self.whole = None, 0, 0

    def next(self, frame, now):
        dots = pack(frame)
        same, due = dots == self.last, now - self.whole >= WHOLE
        if same and now - self.sent < STILL:
            return b""
        letter, body = b"K", b""
        if same and not due:
            letter = b"C"
        else:
            body = zlib.compress(dots)
            if self.last and not due:
                flips = zlib.compress((np.frombuffer(dots, np.uint8) ^ np.frombuffer(self.last, np.uint8)).tobytes())
                if len(flips) < len(body):                  # a new scene can be shorter whole
                    letter, body = b"C", flips
        self.last, self.sent = dots, now
        if letter == b"K":
            self.whole = now
        return letter + len(body).to_bytes(2, "big") + body


def handler(screen):
    show, board = screen.show, Board(screen.show.sample)

    def pause():
        show.paused = not show.paused
    keys = {"/next": lambda: show.go(1), "/previous": lambda: show.go(-1), "/pause": pause, "/lock": show.lock, "/again": show.again}
    keys.update({f"/key/{name}": lambda name=name: show.press(name) for name in KEYS + HOLDS + BUTTONS})
    keys.update({f"/show/{name}": lambda name=name: show.go_to(name) for name in show.names})

    class Handler(BaseHTTPRequestHandler):
        timeout = 15
        server_version, sys_version = "MacSE", ""

        def parse_request(self):
            good = super().parse_request()
            self.server.heard(self.connection)
            return good

        def reply(self, code, body, kind="application/json", keep="no-store"):
            body = body if isinstance(body, bytes) else body.encode() if isinstance(body, str) else json.dumps(body).encode()
            self.send_response(code)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", keep)
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)

        def do_GET(self):
            if self.path == "/":
                self.reply(200, PAGE, "text/html; charset=utf-8")
            elif self.path in ("/noticeboard", "/noticeboard/"):
                self.reply(200, BOARD, "text/html; charset=utf-8")
            elif self.path.split("?")[0] == "/noticeboard/screen.png":
                self.reply(200, png(board.picture()), "image/png")
            elif self.path in ("/pictures", "/pictures/"):
                self.reply(200, gallery.page(), "text/html; charset=utf-8", "no-cache")
            elif self.path.startswith("/pictures/") and self.path.endswith(".png"):
                body = gallery.picture(urllib.parse.unquote(self.path[10:-4]))
                self.reply(200, body, "image/png", "max-age=86400") if body else self.reply(404, dict(error="no such picture"))
            elif self.path == "/healthz":
                ok = time.time() - screen.beat < 60
                self.reply(200 if ok else 503, dict(ok=ok))
            elif self.path == "/status.json":
                self.reply(200, dict(scene=show.scene.name, changing=show.change is not None, paused=show.paused, locked=bool(show.locked),
                                     lock_left=round(max(show.locked - time.time(), 0)) if show.locked else None,
                                     off=show.off, quiet=bool(show.quiet), silent=show.silent, muted=show.muted, saver=show.saver is not None, asleep=screen.asleep, watching=screen.streams,
                                     scenes=show.names, available=show.available()))
            elif self.path == "/screen.png":
                self.reply(200, png(screen.after(-1)[0]), "image/png")
            elif self.path == "/screen.bin":
                self.reply(200, pack(screen.after(-1)[0]), "application/octet-stream")
            elif self.path.split("?")[0] == "/stream" and self.command == "GET":
                self.stream(Pngs())
            elif self.path.split("?")[0] == "/stream.bin" and self.command == "GET":
                self.stream(Changes(), dict(sounds="S", all="SEM").get(self.path.split("?")[-1].split("=")[-1], ""))
            elif self.path == "/sounds.json":
                self.reply(200, sounds.ready())
            elif self.path in ("/sounds", "/sounds/"):
                self.reply(200, sounds.page(), "text/html; charset=utf-8", "no-cache")
            elif self.path.startswith("/sounds/") and self.path.endswith(".wav"):
                body = sounds.data(urllib.parse.unquote(self.path[8:-4]))
                self.reply(200, body, "audio/wav", "max-age=3600") if body else self.reply(404, dict(error="no such sound"))
            else:
                self.reply(404, dict(error="nothing here"))

        do_HEAD = do_GET

        def stream(self, pictures, loud=""):
            if screen.streams >= STREAMS:
                return self.reply(503, dict(error="too many people watching"))
            screen.streams += 1
            try:
                if hasattr(socket, "TCP_USER_TIMEOUT"):
                    self.connection.setsockopt(socket.IPPROTO_TCP, socket.TCP_USER_TIMEOUT, GONE * 1000)
                self.connection.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)       # small ones go at once, too
                self.send_response(200)
                self.send_header("Content-Type", pictures.kind)
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                n, hums = 0, ""
                def say(letter, name):
                    self.wfile.write(letter.encode() + len(name.encode()).to_bytes(2, "big") + name.encode())
                while not screen.stopping:
                    was = n
                    frame, n = screen.after(n)
                    for letter, name in screen.heard(was, n) if loud and was else ():       # first, since a picture can take longer
                        if letter in loud:
                            say(letter, name)
                    if "M" in loud and hums != screen.humming:
                        hums = screen.humming
                        say("M", hums)
                    if news := pictures.next(frame, time.monotonic()):
                        self.wfile.write(news)
            except OSError:                                 # they left
                pass
            finally:
                screen.streams -= 1

        def do_POST(self):
            origin = self.headers.get("Origin")             # a browser says which site is asking. Other people's can't press our keys
            if origin and urllib.parse.urlsplit(origin).netloc != self.headers.get("Host"):
                return self.reply(403, dict(error="not from there"))
            if self.path not in keys:
                return self.reply(404, dict(error="nothing here"))
            screen.press(keys[self.path])
            self.reply(202, dict(ok=True))

        def log_message(self, *args):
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


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", help="the data service's address, or its folder")
    ap.add_argument("--host", default="127.0.0.1", help="0.0.0.0 to let other machines in")
    ap.add_argument("--port", type=int, default=8343)
    a = ap.parse_args()
    feeds.WHERE = a.data or feeds.WHERE
    screen = Screen(Show(list(SCENES), skip=True, mixed=True))
    server = Server((a.host, a.port), handler(screen))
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
