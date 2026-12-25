"""The printer in an airliner's cockpit, typing out what the plane and its pilots have been telling the ground."""
import datetime as dt
import re
import threading

import numpy as np
from PIL import Image, ImageDraw

import feeds
from paint import words
from scenes.gazette import plain, wrap
from screen import H, canvas, font

LINE, STAMP = 27, 21                                        # pixels from one line to the next, and for the time above a message
FIRST, EACH, REST, LAST = .5, .4, 2.2, 5                    # seconds: before the first line, for each one, to read a message, and to read the last
MOST = 5                                                    # messages for one plane
BEST = "divert", "chat", "faults", "light", "clearance", "arrival", "wind", "gate", "takeoff", "weight"
ORDERS = set("CLIMB TO AND MAINTAIN DESCEND PROCEED DIRECT CLEARED VIA AT REACH BY CROSS OR ABOVE BELOW SPEED TURN LEFT RIGHT HEADING CONTACT MONITOR "
             "RESUME NORMAL OWN NAVIGATION FLY ROUTE THE OF WHEN ABLE EXPECT DEVIATE UP MILES DEVIATION APPROVED REPORT LEVEL FEET SQUAWK DUE TRAFFIC UNABLE".split())
SHORT = dict(L="left", R="right", LO="low", HI="high", ENG="engine", TEMP="temperature", PRESS="pressure", HYD="hydraulic", GEN="generator",
             QTY="quantity", XFLOW="crossflow", FAIL="failed", INOP="not working", ELEC="electrical", DISC="disconnected")


def clock(t):
    return f"{dt.datetime.fromtimestamp(t):%-I:%M %p}"


def said(m):
    """A message in plain words. None if it's of a kind we don't know."""
    kind = m["kind"]
    if kind == "wind":
        f = round(m["temp_c"] * 1.8 + 32) if m.get("temp_c") is not None else None
        cold = "" if f is None else f" {-f}\u00b0 below zero." if f < 0 else f" {f}\u00b0 outside."
        return f"Wind {m['wind_kt'] * 1.151:.0f} mph at {m['altitude_ft']:,} feet.{cold}"
    if kind == "clearance":
        text = re.sub(r"\bFL ?(\d{3})\b", lambda n: f"{int(n[1]) * 100:,} feet", " ".join(m["text"].split()))
        return "Controller: " + " ".join(w.lower() if w in ORDERS else w for w in text.split()) + "."
    if kind == "arrival":
        return f"Landing at {clock(m['at'])}" + (f", runway {m['runway']}." if m.get("runway") else ".")
    if kind == "gate":
        return f"We have gate {m['gate']}." if m.get("gate") else "Which gate is ours?"
    if kind == "faults":
        return f"{'A fault' if m['count'] == 1 else str(m['count']) + ' faults'} for the mechanics: {', '.join(m['systems'][:2]).lower()}."
    if kind == "weight":
        return f"We weigh {round(m['lb'], -2):,} pounds."
    if kind == "chat":
        return f"Pilot types: \u201c{m['text']}\u201d"
    if kind == "light":
        return f"{m['level'].capitalize()} light: " + " ".join(SHORT.get(w, w.lower()) for w in m["text"].split()) + "."
    return dict(takeoff="Off the ground.", divert="We\u2019re going to another airport.").get(kind)


def pick(messages):
    """The ones worth printing, oldest first: the latest of each kind, but more of what people typed."""
    kept, many = [], {}
    for m in reversed(messages):
        n = many[m["kind"]] = many.get(m["kind"], 0) + 1
        if m["kind"] in BEST and n <= dict(chat=2, clearance=2).get(m["kind"], 1):
            kept.append(m)
    return sorted(sorted(kept, key=lambda m: BEST.index(m["kind"]))[:MOST], key=lambda m: m["time"])


class Printer:
    """Asks about one plane, without holding up the show, and prints the answer."""

    def __init__(self, plane, flight, sample=False):
        self.paper, self.stops, self.began = None, [], None
        self.job = threading.Thread(target=self._ask, args=(plane, flight, sample), daemon=True)
        self.job.start()

    def _ask(self, *plane):
        try:
            found = feeds.messages(*plane)
            if found:
                self._type([(m["time"], text) for m, text in ((m, said(m)) for m in pick(found)) if text])
        except (KeyError, TypeError, ValueError) as e:      # an answer that makes no sense is no answer
            print(f"messages: {type(e).__name__}: {e}", flush=True)

    def _type(self, messages, width=226):
        """The whole strip, black on white, and how far it's out after each line."""
        if not messages:
            return
        big, small = font(24, "Geneva", "bold"), font(12)
        _, d = canvas()
        rows, y, stops, at = [], 16, [], FIRST                # stops: (when, how far it's out by then)
        for t, text in messages:
            rows.append((y, clock(t), small))
            y += STAMP
            for line in wrap(d, plain(text), big, width - 16, 6):
                rows.append((y - 4, line, big))
                y += LINE
                stops.append((at, y + 4))
                at += EACH
            y += 12
            at += REST
        rows.append((y, "Heard by Airframes.io", font(9, "Geneva")))
        stops.append((at - REST, y + 18))
        im = Image.new("1", (width, y + 20), 1)
        d = ImageDraw.Draw(im)
        d.fontmode = "1"
        for y, text, f in rows:
            words(d, 8, y, text, f, 0)
        paper = np.array(im)
        paper[:, [0, -1]] = False
        self.edge = abs(np.arange(width) % 8 - 4)           # torn off along the top
        self.stops, self.paper = stops, paper

    @property
    def long(self):
        """Seconds it needs, once it's begun."""
        return self.stops[-1][0] + LAST if self.paper is not None else 0

    def draw(self, f, x, t):
        """The strip coming up from the bottom of the screen, t seconds on the clock."""
        if self.paper is None:
            return
        self.began = t if self.began is None else self.began
        out = 0
        for at, far in self.stops:                          # a jump for each line, as they do
            out += (far - out) * min(max((t - self.began - at) / EACH * 3, 0), 1)
        out = round(out)
        h, w = self.paper.shape
        for row in range(max(out - H, 0), out):
            y, show = H - out + row, np.ones(w, bool)
            if row < 5:
                show = self.edge <= row
            f[y, x:x + w][show] = self.paper[row][show]
            if row < 5:
                f[y, x:x + w][self.edge == row] = False
