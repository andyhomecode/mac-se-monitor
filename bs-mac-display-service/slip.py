"""A lottery ticket somebody's holding: the paper, its numbers, and a pencil going round the ones that came up. For scenes/lottery.py and scenes/winner.py."""
import datetime as dt
import hashlib
import random

import numpy as np

from paint import black, large, pen, words
from screen import H, W, font

ROWS, PAGES = 3, 2                                          # plays that can be read at once, and how many pages of them
X0, X1, Y0, Y1 = 22, 490, 8, 334
ROUND = .45                                                 # seconds to go round one with the pencil
LOST = ("Not this time.", "The house wins.", "It was a nice dream.", "Somebody else\u2019s day.", "Back to work.", "No yacht today.", "A bookmark, then.", "The odds were right.")
CLOSE = "So close.", "Nearly a yacht.", "One more would do.", "It felt it coming."


def day(date, today=None):
    """Tonight, Tomorrow, Wednesday, or Wed, Jan 6."""
    d, today = dt.date.fromisoformat(date), today or dt.date.today()
    away = (d - today).days
    return "Today" if not away else "Tomorrow" if away == 1 else "Yesterday" if away == -1 else f"{d:%A}" if 1 < away < 7 else f"{d:%a}, {d:%b} {d.day}"


def when(d):
    """A drawing: "Tonight", or "Sunday midday"."""
    said, time_ = day(d["date"]), d.get("time")
    if time_ == "midday":
        return f"{said}, midday"
    return {"Today": "Tonight", "Yesterday": "Last Night"}.get(said, said)


def best(result):
    """[(play's number, how it did)] of those that won, the best first."""
    return sorted(((n, p) for n, p in enumerate(result["plays"]) if p["prize"]), key=lambda n: (-n[1]["prize"]["level"], -(n[1]["prize"]["amount"] or 0), n[0]))


def total(result):
    """What it all comes to, as (dollars or None, words)."""
    won = [p["prize"] for _, p in best(result)]
    sums = [p["amount"] for p in won]
    if len(won) == 1 or None in sums:
        return (sums[0], won[0]["say"]) if len(won) == 1 else (None, won[0]["say"])
    least = "At least " if any(p["say"].startswith("At least") for p in won) else ""
    return sum(sums), least + (f"${sum(sums):,.0f}" if sum(sums) == int(sum(sums)) else f"${sum(sums):,.2f}")


def pages(t, result=None):
    """Which plays go on each page: [[number of a play]]. If something was drawn, the best come first."""
    order = list(range(len(t["plays"])))
    if result:
        order.sort(key=lambda n: (-bool(result["plays"][n]["prize"]), -sum(result["plays"][n]["hits"]) - result["plays"][n]["bonus"]))
    few = [order[k:k + ROWS] for k in range(0, len(order), ROWS)][:PAGES]
    return [sorted(p) for p in few]


def lost(t, result):
    """What to say about nothing. It's the same each time for the same ticket."""
    most = max(sum(p["hits"]) for p in result["plays"])
    some = CLOSE if len(t["plays"][0]["numbers"]) > 3 and most >= len(t["plays"][0]["numbers"]) - 2 and t["plays"][0].get("type") != "box" and most > 1 else LOST
    return some[int(hashlib.md5(f"{t['id']}{result['date']}{result['time']}".encode()).hexdigest(), 16) % len(some)]


def _pencil(d, x, y, a, b, k, seed):
    """Round something by hand, k (0 to 1) of the way."""
    r = random.Random(seed)
    tilt, start, much = r.uniform(-.12, .12), r.uniform(3.4, 4.2), r.uniform(.03, .08)
    q = np.linspace(0, 1.12 * k, max(int(40 * k), 2))
    s = 1 + much * np.sin(q * 5 + seed) + .1 * np.maximum(q - 1, 0)
    u, v = a * s * np.cos(start + q * 2 * np.pi), b * s * np.sin(start + q * 2 * np.pi)
    d.line([(x + p, y + n) for p, n in zip(u + v * tilt, v - u * tilt)], 0, 4, joint="curve")


def ticket(t, plays, result=None, age=99., say=None):
    """The whole screen, with a ticket on it. plays: which of its plays. result: a drawing, for the pencil. age: seconds since it began. say: the last line, or what comes after it's been checked."""
    f = black()
    f[::4, ::4] = True
    f[Y0 + 5:Y1 + 6, X0 + 5:X1 + 6] = False
    f[Y0:Y1, X0:X1] = True
    for x in range(X0, X1, 12):                             # torn off a roll
        for k in range(6):
            f[Y0 + k, x + k:x + 12 - k] = f[Y1 - 1 - k, x + k:x + 12 - k] = False
    many, high = len(plays), t["plays"][0]["type"] if t["plays"][0].get("type") else ""
    count = len(t["plays"][0]["numbers"]) + bool(t["called"])
    letter = 44 if len(t["plays"]) > 1 else 0
    room = X1 - X0 - 28 - letter
    step = min(room / count, 92)
    left = X0 + 14 + letter + (room - step * count) / 2 + step / 2
    top, deep = 112, 156 / many
    widest = max((str(v) for p in t["plays"] for v in p["numbers"]), key=len)
    face = next((g for g in (font(s, "New York", "bold") for s in ((60, 48) if many == 1 else (48,))) if g.getlength(widest) <= step - 6), font(36, "New York", "bold"))
    done, seed = 0, int(hashlib.md5(t["id"].encode()).hexdigest()[:6], 16)
    with pen(f) as d:
        tall = large(d, W / 2, Y0 + 10, t["name"], X1 - X0 - 40, (48, 36), 0, .5, style="bold")
        under = ". ".join(filter(None, (when(result) if result else when(t["next"]) if t["next"] else day(t["last"]), high.capitalize(), t["note"])))
        large(d, W / 2, Y0 + 10 + tall, under, X1 - X0 - 40, (24, 18, 14), 0, .5)
        for row, n in enumerate(plays):
            p, how = t["plays"][n], result["plays"][n] if result else None
            y = top + deep * (row + .5) + 4
            if letter:
                words(d, X0 + 18, y - 20, chr(65 + n), font(36, "New York"), 0)
            numbers = [(v, False) for v in p["numbers"]] + ([(p["bonus"], True)] if p.get("bonus") is not None else [])
            marks = [*how["hits"], how["bonus"]] if how else []
            for k, (v, dark) in enumerate(numbers):
                x = left + k * step
                r = min(step / 2 - 2, 38 if many == 1 else deep / 2 - 1)
                if dark:
                    d.ellipse((x - r, y - r, x + r, y + r), 0)
                words(d, x + 1, y - face.line / 2 + 1, v, face, int(dark), .5)
                if how and marks[k]:
                    at = (age - 1 - done * ROUND * 1.2) / ROUND
                    done += 1
                    if at > 0 and not dark:
                        _pencil(d, x, y, step / 2 - 1, min(deep / 2, 40), min(at, 1), seed + n * 7 + k)
                    elif at > 0:
                        for g in (4, 7):
                            d.ellipse((x - r - g, y - r - g, x + r + g, y + r + g), None, int(g == 4), 3)
        d.line((X0 + 16, 278, X1 - 16, 278), 0, 2)
        if say and (not result or age > 1.4 + done * ROUND * 1.2):
            large(d, W / 2, 283, say, X1 - X0 - 36, (36, 24, 18), 0, .5, style="bold")
    return f


def ready(result, plays):
    """Seconds until the pencil's done."""
    return 1.4 + sum(sum(result["plays"][n]["hits"]) + result["plays"][n]["bonus"] for n in plays) * ROUND * 1.2


def clock(at):
    return f"{dt.datetime.fromtimestamp(at):%-I:%M %p}"
