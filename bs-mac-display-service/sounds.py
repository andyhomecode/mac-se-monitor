"""What the Macintosh can play: the WAVs in data/sounds (getsounds.py). The show only says which one, and when. Whoever's watching plays it: see /stream.bin?sounds in serve.py.

They're Apple's, so they aren't in git. One that isn't there is never asked for."""
import functools
import html
import io
import os
import urllib.parse
import wave

from screen import DATA

FOLDER = os.path.join(DATA, "sounds")
BEEP, PRESS, TURN = "Simple Beep", "Single Click", "Knob"   # an alert; a knob pressed, down and up; and turned, which is only the first half of that
USED = BEEP, PRESS, TURN                                    # what a device should have ready
HALF = .1                                                   # seconds
PAGE = """<!DOCTYPE html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Sounds</title><style>
body{margin:2em auto;max-width:40em;padding:0 1em;background:#e2ddc8;color:#222;font:16px Geneva,Verdana,sans-serif}
div{display:flex;flex-wrap:wrap;gap:.6em}button{font:inherit;padding:.7em 1.1em;background:#f4f1e4;color:#222;border:2px solid #222;border-radius:8px;cursor:pointer}
button:active{background:#222;color:#fff}button:focus-visible{outline:3px solid #06c;outline-offset:3px}</style>
<h1>Sounds</h1><p>Everything the Macintosh can play. These play here, and nowhere else.</p><div>%s</div>
<script>for (const b of document.querySelectorAll("button")) b.onclick = () => new Audio("/sounds/" + encodeURIComponent(b.textContent) + ".wav").play()</script></html>"""


def names():
    """All there are, in order."""
    try:
        some = [n[:-4] for n in os.listdir(FOLDER) if n.endswith(".wav")]
    except FileNotFoundError:
        some = []
    return sorted(some + [TURN] * (PRESS in some), key=str.lower)


@functools.lru_cache(64)
def data(name):
    """One, as a WAV, or None."""
    if name not in names():
        return None
    with open(os.path.join(FOLDER, (PRESS if name == TURN else name) + ".wav"), "rb") as f:
        body = f.read()
    if name != TURN:
        return body
    keep = io.BytesIO()
    with wave.open(io.BytesIO(body)) as r, wave.open(keep, "wb") as w:
        w.setparams(r.getparams())
        w.writeframes(r.readframes(int(HALF * r.getframerate())))
    return keep.getvalue()


def ready():
    """[dict(name, url)] of what the show uses."""
    return [dict(name=n, url=f"/sounds/{urllib.parse.quote(n)}.wav") for n in USED if data(n)]


def page():
    return PAGE % "".join(f"<button>{html.escape(n)}</button>" for n in names())
