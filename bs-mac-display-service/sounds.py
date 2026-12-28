"""What the Macintosh can play: the WAVs in data/sounds (getsounds.py), and which of them is for what, as somebody chose in the Sounds app (scenes/sound.py).

The show only says which one, and when. Whoever's watching plays it: see /stream.bin?sounds in serve.py. There's a time of night when nothing plays at all.
They're Apple's, so they aren't in git. One that isn't there is never asked for. What's heard inside the apps is ours, and in effects.py."""
import functools
import html
import io
import os
import time
import urllib.parse
import wave

import numpy as np

import effects
import prefs
from screen import DATA

FOLDER = os.path.join(DATA, "sounds")
APP, NONE, NEVER = "sounds", "None", "Never"
# What makes a sound: (what the show calls it, what the app does, the usual one)
EVENTS = (("alert", "Alert", "Simple Beep"), ("emergency", "Emergency", "Simple Beep"), ("box", "Message box", "Simple Beep"), ("knob", "Knobs", "Click"), ("open", "Opening an app", NONE))
HOURS = [f"{h % 12 or 12} {'AM' if h < 12 else 'PM'}" for h in range(24)]
FROM, UNTIL = "10 PM", "8 AM"                               # when it's quiet, unless somebody says otherwise
PAGE = """<!DOCTYPE html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Sounds</title><style>
body{margin:2em auto;max-width:40em;padding:0 1em;background:#e2ddc8;color:#222;font:16px Geneva,Verdana,sans-serif}
div{display:flex;flex-wrap:wrap;gap:.6em}button{font:inherit;padding:.7em 1.1em;background:#f4f1e4;color:#222;border:2px solid #222;border-radius:8px;cursor:pointer}
button:active{background:#222;color:#fff}button:focus-visible{outline:3px solid #06c;outline-offset:3px}</style>
<h1>Sounds</h1><p>Everything the Macintosh can play. These play here, and nowhere else. Which one is for what is in its Sounds app: hold the Mute button.</p><div>%s</div>
<h2>Inside the apps</h2><p>Only when somebody has opened one.</p><div>%s</div>
<script>for (const b of document.querySelectorAll("button")) b.onclick = () => {
  if (window.on) on.pause()
  window.on = new Audio("/sounds/" + encodeURIComponent(b.textContent) + ".wav"); on.play()
}</script></html>"""


def names():
    """All there are, in order."""
    try:
        return sorted((n[:-4] for n in os.listdir(FOLDER) if n.endswith(".wav")), key=str.lower)
    except FileNotFoundError:
        return []


@functools.lru_cache(64)
def data(name):
    """One, as a WAV, or None. A Macintosh SE has one speaker, so left and right are put together."""
    if name in effects.ALL:
        return effects.data(name)
    if name not in names():
        return None
    with open(os.path.join(FOLDER, name + ".wav"), "rb") as f:
        body = f.read()
    with wave.open(io.BytesIO(body)) as r:
        if r.getnchannels() == 1:
            return body
        kind, middle = (np.uint8, 128) if r.getsampwidth() == 1 else ("<i2", 0)
        both = np.frombuffer(r.readframes(r.getnframes()), kind).reshape(-1, r.getnchannels()).astype(float) - middle
        keep = io.BytesIO()
        with wave.open(keep, "wb") as w:
            w.setparams((1, r.getsampwidth(), r.getframerate(), 0, "NONE", ""))
            w.writeframes(np.round(both.mean(1) + middle).astype(kind).tobytes())
    return keep.getvalue()


# -- what somebody chose ---------------------------------------------------------

def chosen(event):
    """The sound for that, or NONE. If it's gone, the usual one."""
    usual = next(u for key, _, u in EVENTS if key == event)
    kept = prefs.get(APP, event, usual)
    return kept if kept == NONE or kept in names() else usual


def hours():
    """(from, until), as in HOURS, when it's quiet. From can be NEVER."""
    a, b = prefs.get(APP, "from", FROM), prefs.get(APP, "until", UNTIL)
    return a if a in (NEVER, *HOURS) else FROM, b if b in HOURS else UNTIL


def quiet(now=None):
    """Is it that time of night?"""
    start, end = hours()
    if start == NEVER:
        return False
    a, b, h = HOURS.index(start), HOURS.index(end), time.localtime(now).tm_hour
    return a <= h < b if a <= b else h >= a or h < b


def inside():
    """Do the apps make any of their own?"""
    return prefs.get(APP, "inside", True) is True


def ready():
    """[dict(name, url)] of what the show uses now, so a device can get them first."""
    return [dict(name=n, url=f"/sounds/{urllib.parse.quote(n)}.wav") for n in [*(n for n in dict.fromkeys(chosen(key) for key, _, _ in EVENTS) if data(n)), *(effects.ALL if inside() else ())]]


def page():
    return PAGE % tuple("".join(f"<button>{html.escape(n)}</button>" for n in some) for some in (names(), effects.ALL))
