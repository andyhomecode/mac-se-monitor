"""How much of an app to show, by how long it's on: its Time to Show, which somebody can set in the list of apps.

Medium is the app as it is. Short is the most important of it. Long is all of it, with what a click would show, or what it
usually hasn't time for. An app's parts are the runs of one stop, as first_stop() tells them. It can say, all optional:

  short_for   seconds that Short may take (SHORT). None: it can't be any shorter
  short       which parts are the most important, best first, as places in the usual tour. As many as fit. Otherwise the first ones
  turns       parts that take turns, in what's left of the time: some now, the next ones the next time. True: all the others
  extras      which parts are followed by what a click on them shows, in Long. Otherwise all that have something of their own
  has_more(n) is there anything behind that stop?
  extra_for   seconds each of those stays (EXTRA)
  too         more stops for Long, that the usual tour leaves out. Otherwise, for a flat app, all of them. too_for: seconds each.
              too_open: with what a click shows. look(n, t): their picture, if it isn't the one for somebody at the knob
  long_for    seconds for Long, if it's only more of the same. stays: it stops at the end, instead of starting again
  most        seconds that Long may take (MOST)
  rounds      how many of something it plays by itself, for each Time to Show. round(n): something like a Tour, with that many

An app with nothing more to say goes through it more slowly."""
from bisect import bisect
from itertools import groupby

SHORT, MEDIUM, LONG = TIMES = "Short", "Medium", "Long"
FIRST, EXTRA, MOST, SLOWER = 18, 9, 180, .6                 # seconds for Short, for something extra, and for Long. SLOWER: how much longer a part stays, if there's nothing to add


class Tour:
    """Pictures in a row, as an app has them: frame(i), frames, seconds and first_stop(i)."""

    def __init__(self, scene):
        self.scene, self.rate = scene, max(scene.fps, 10)   # the show never goes slower than that
        self.starts, self.steps, self.firsts, self.frames = [], [], [], 0

    def add(self, stop, seconds, draw, first=None):
        """draw: the picture, from the seconds since this part began. first: the app's own frame that it begins with, if it's that."""
        self.firsts.append(first)
        self.starts.append(self.frames)
        self.steps.append((stop, draw))
        self.frames += max(round(seconds * self.rate), 1)
        self.seconds = self.frames / self.rate

    def part(self, stop, first, long, start=0):
        """Part of the app as it goes by itself, from that frame."""
        self.add(stop, long / self.scene.fps, lambda t: self.scene.frame((first + int(t * self.scene.fps + .01)) % self.scene.frames), first)

    def _at(self, i):
        k = bisect(self.starts, i) - 1
        return k, (i - self.starts[k]) / self.rate

    def frame(self, i):
        k, t = self._at(i % self.frames)
        return self.steps[k][1](t)

    def frame_of(self, i):
        """Which of the app's own frames that is, or None if it's something the usual tour leaves out."""
        k, t = self._at(i % self.frames)
        return self.firsts[k] if self.firsts[k] is None else (self.firsts[k] + int(t * self.scene.fps + .01)) % self.scene.frames

    def first_stop(self, i):
        return self.steps[self._at(i % self.frames)[0]][0]


def parts(scene, seconds):
    """[(stop, its first frame, how many)] of the usual tour."""
    if hasattr(scene, "lasts"):                             # Slides
        out, at = [], 0
        for n, long in enumerate(scene.lasts):
            out.append((n, at, long))
            at += long
        return out
    many = max(round(seconds * scene.fps), 1)
    if not hasattr(scene, "first_stop") or not scene.stops():
        return [(0, 0, many)]
    out, at = [], 0
    for n, run in groupby(range(many), lambda i: scene.first_stop(i % scene.frames)):
        long = len(list(run))
        out.append((n, at, long))
        at += long
    return out


def study(scene, seconds):
    """Which parts have something of their own behind them. It has to draw them to know, so it's done once, ahead of time."""
    if not hasattr(scene, "_extras"):
        found, last = [], None
        slides = hasattr(scene, "lasts")
        for k, (n, _, _) in enumerate(parts(scene, seconds)):
            if hasattr(scene, "has_more") and not scene.has_more(n):
                last = None
                continue
            extra = scene.more(n, 5) if slides else scene.pick(n, True, 5, 5)
            looks = None if extra is None or not slides and (extra == scene.pick(n, False, 5, 5)).all() else extra.tobytes()
            if looks and looks == last:                     # the same for a few in a row: after the last of them
                found[-1] = (k, looks)
            elif looks and looks not in [was for _, was in found]:
                found.append((k, looks))
            last = looks
        scene._extras = [k for k, _ in found]
    return scene._extras


def _clicks(scene):
    """Does a click show more?"""
    return hasattr(scene, "stops") and not getattr(scene, "flat", False) and (hasattr(scene, "lasts") or hasattr(scene, "first_stop"))


def _short(scene, seconds, turn):
    room = getattr(scene, "short_for", FIRST)
    if room is None or room >= seconds:
        return None, 0
    every = parts(scene, seconds)
    lead, turns = getattr(scene, "short", None), getattr(scene, "turns", ())
    places = range(len(every))
    lead = [places[k] for k in lead if -len(every) <= k < len(every)] if lead is not None else [] if turns else list(places)
    turns = [k for k in places if k not in lead] if turns is True else [places[k] for k in turns if k < len(every)]
    chosen, after = {}, 0

    def take(k):
        nonlocal room
        long = every[k][2] / scene.fps
        if chosen and long > room + .5:
            return False
        chosen[k] = min(long, room)                         # one that's too long by itself is cut
        room -= chosen[k]
        return True
    for k in lead or ([] if turns else [0]):
        take(k)
    for j in range(turn if turn < len(turns) else 0, len(turns)):
        if not take(turns[j]):
            after = j
            break
    tour = Tour(scene)
    for k in sorted(chosen):
        stop, first, long = every[k]
        tour.part(stop, first, chosen[k] * scene.fps)
    return tour, after


def _long(scene, seconds):
    tour, more = Tour(scene), getattr(scene, "long_for", None)
    if more:
        last = scene.frames - 1
        tour.add(0, min(more, MOST), lambda t: scene.frame(min(int(t * scene.fps), last) if getattr(scene, "stays", False) else int(t * scene.fps) % scene.frames))
        if hasattr(scene, "first_stop"):
            tour.first_stop = lambda i: scene.first_stop(int(i / tour.rate * scene.fps) % scene.frames)
        return tour
    every = parts(scene, seconds)
    usual = [n for n, _, _ in every]
    room = max(getattr(scene, "most", MOST) - seconds, 0)
    extras, extra_for = getattr(scene, "extras", None), getattr(scene, "extra_for", EXTRA)
    if extras is None:
        extras = study(scene, seconds) if _clicks(scene) else ()
    extras = [k % len(every) for k in extras][:int(room // extra_for)]
    room -= len(extras) * extra_for
    too, each = getattr(scene, "too", None), getattr(scene, "too_for", every[0][2] / scene.fps)
    if too is None:
        too = [n for n in range(scene.stops()) if n not in usual] if getattr(scene, "flat", False) and hasattr(scene, "stops") and hasattr(scene, "first_stop") else ()
    too = [n for n in too if n not in usual][:int(room // each)]
    slower = 0 if extras or too else SLOWER if hasattr(scene, "stops") else 0
    opened = getattr(scene, "too_open", False)
    steps = [(n, k) for k, n in enumerate(usual)] + [(n, None) for n in too]
    if usual == sorted(usual) and hasattr(scene, "first_stop"):          # the others go in where they belong
        steps.sort(key=lambda s: s[0])
    for n, k in steps:
        if k is None:
            tour.add(n, each, (lambda t, n=n: scene.look(n, t)) if hasattr(scene, "look") else lambda t, n=n: scene.pick(n, opened, t, t))
            continue
        _, first, long = every[k]
        tour.part(n, first, long)
        long /= scene.fps
        if slower:
            tour.add(n, long * slower, lambda t, n=n, long=long, at=first / scene.fps: scene.pick(n, False, at + long + t, long + t))
        if k in extras:
            tour.add(n, extra_for, lambda t, n=n: scene.pick(n, True, t, t))
    return tour


def plan(scene, time, seconds, turn=0):
    """(the Tour for that Time to Show, or None for the app as it is; whose turn it is the next time). seconds: how long it's on, usually."""
    if hasattr(scene, "rounds"):
        return scene.round(scene.rounds[time]), 0
    if time == SHORT:
        return _short(scene, seconds, turn)
    return (_long(scene, seconds) if time == LONG else None), 0


def about(seconds):
    """That long, in words."""
    if seconds < 90:
        return f"About {max(round(seconds / 5) * 5, 5)} seconds"
    halves = round(seconds / 30)
    return f"About {halves // 2}{' 1/2' * (halves % 2)} minutes"                  # the 1984 fonts have no one-half
