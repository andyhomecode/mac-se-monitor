"""The show: every scene in turn, and the way from one to the next. The PC preview and the display service both use it.

Scenes are made in the background, a little before they're needed, and made again only when their data has changed.
A scene says which feeds it uses, and which it needs to have anything to say (uses and needs)."""
import datetime as dt
import time
import traceback
from concurrent.futures import ThreadPoolExecutor

import numpy as np

import feeds
import macui
import transitions
from screen import W, H
from scenes.adventure import Adventure
from scenes.atc import ATC
from scenes.gazette import Gazette
from scenes.moof import Moof
from scenes.moon import Moon
from scenes.notice import Notice
from scenes.plane import Plane
from scenes.radar import Radar
from scenes.ransom import Ransom
from scenes.stocks import Stocks
from scenes.toasters import Toasters
from scenes.train import Train

SCENES = {"moon": Moon, "gazette": Gazette, "radar": Radar, "moof": Moof, "plane": Plane, "train": Train,
          "notice": Notice, "ransom": Ransom, "toasters": Toasters, "adventure": Adventure,
          "atc": ATC, "stocks": Stocks}
SECONDS = {"moon": 8, "gazette": 15, "radar": 29, "moof": 18, "plane": 11, "train": 20,
           "notice": 10, "ransom": 14, "toasters": 21, "adventure": 26, "atc": 56, "stocks": 18}
NOTE = 1.5                                                  # seconds a note, such as "Locked", stays up
LOCK = 3600                                                 # seconds a lock lasts
AHEAD = 6                                                   # seconds before a change to get the next scene ready


class Show:
    def __init__(self, names, sample=False, when=None, skip=False):
        """skip: leave out scenes with nothing real and recent to show. Otherwise they make something up."""
        self.names, self.sample, self.when, self.skip = names, sample, when, skip
        self.pool, self.made = ThreadPoolExecutor(1), {}    # made: {name: (scene, when each of its feeds was fetched)}
        self.back = None                                    # (when a box went up, when the scene under it started)
        self.job, self.steps = None, 0                      # finding the next scene. steps: how far a key press wants to go
        self.k, self.scene = self._find(-1, 1) or (0, None)
        if not self.scene:
            raise SystemExit("There's nothing to show.")
        self.locked, self.note = None, None                 # locked: when the lock runs out. note: (words, when it goes away)
        self.i, self.paused, self.shown = 0, False, np.zeros((H, W), bool)
        self.change, self.start = transitions.opening(self.scene, self.scene.frame(0)), time.time()

    # -- in the background ------------------------------------------------------

    def _has_something(self, name, state):
        return not self.skip or all(feeds.worth_showing(state.get(n)) for n in getattr(SCENES[name], "needs", ()))

    def available(self):
        """The scenes that could be shown right now."""
        state = feeds.status()
        return [name for name in self.names if self._has_something(name, state)]

    def _ready(self, name):
        """The scene, made from the latest data. None if it has nothing to show, or it won't work."""
        kind = SCENES[name]
        uses = getattr(kind, "uses", ())
        state = feeds.status() if uses and not self.sample else {}
        if not self._has_something(name, state):
            return None
        stamps = [(state.get(n) or {}).get("fetched") for n in uses]
        if name not in self.made or self.made[name][1] != stamps:
            try:
                self.made[name] = SCENES[name](sample=self.sample, when=self.when), stamps
            except Exception:                               # one bad scene mustn't stop the show
                print(f"{name}: can't make this scene", flush=True)
                traceback.print_exc()
                return None
        return self.made[name][0]

    def _find(self, k, steps):
        """(place in the list, scene), that many scenes on from k, or back if it's negative. Skips those with nothing to show."""
        way, found = 1 if steps > 0 else -1, None
        for _ in range(abs(steps)):
            for n in range(1, len(self.names) + 1):
                at = (k + n * way) % len(self.names)
                scene = self._ready(self.names[at])
                if scene:
                    found, k = (at, scene), at
                    break
        return found

    def _only(self, k):
        """Like _find(), but this scene, or else (None, why not)."""
        scene = self._ready(self.names[k])
        return (k, scene) if scene else (None, self._excuse(self.names[k]))

    def _excuse(self, name):
        """Why a scene can't be shown, from the data service's status."""
        state, kind = feeds.status(), SCENES[name]
        for n in getattr(kind, "needs", ()):
            s = state.get(n)
            if feeds.worth_showing(s):
                continue
            if s and s["expires"] and time.time() < s["expires"]:               # it works, but it's empty
                return "Sorry, " + getattr(kind, "nothing", "there is nothing to show right now.")
            who = s["source"].split(",")[0] if s and s["source"] != "computed here" else "the data service"
            when = f" since {dt.datetime.fromtimestamp(s['fetched']):%a %-I:%M %p}." if s and s["fetched"] else " yet."
            return f"Sorry, no word from {who}{when}"
        return "Sorry, a system error occurred."                                # the scene itself is broken

    def _stay(self, k):
        """This scene, with new data if there is any. If its data is gone, as it was."""
        return k, self._ready(self.names[k]) or self.scene

    def _again(self, k):
        """Fetch a scene's data again, then make it again."""
        name = self.names[k]
        for feed in getattr(SCENES[name], "uses", ()) if not self.sample else ():
            feeds.refresh(feed)
        self.made.pop(name, None)
        return self._find(k - 1, 1)

    # -- keys -------------------------------------------------------------------

    def _ask(self, what, *args):
        if self.job:
            self.job.cancel()                               # fine if it's too late: nobody looks at the answer
        self.job = self.pool.submit(what, *args)

    def go(self, steps):
        """Change scene as soon as the new one's ready. Pressing again before then goes further."""
        self.steps += steps
        if self.steps:
            self._ask(self._find, self.k, self.steps)
        else:
            self.job = None

    def go_to(self, name):
        """Straight to one scene. If it has nothing to show, a box says why, and we stay here."""
        self.steps = 1
        self._ask(self._only, self.names.index(name))

    def lock(self):
        """Stay on one scene, or stop staying. It keeps moving and gets new data. Changing scene by hand locks on the new one.

        It runs out after an hour, to spare the tube."""
        self.locked = None if self.locked else time.time() + LOCK
        self.note = "Locked" if self.locked else "Unlocked", time.time() + NOTE
        if self.job and not self.steps:                     # it was getting ready to move on, or to stay
            self.job.cancel()
            self.job = None

    def again(self):
        self.steps = 1
        self._ask(self._again, self.k)

    # -- the picture --------------------------------------------------------------

    def _switch(self, k, scene):
        old, was = self.scene, self.scene.frame(0) if self.change else self.shown       # already changing: skip ahead
        self.job, self.steps, self.i = None, 0, 0
        if k == self.k and scene is not old:                # the same scene with new data
            self.scene, self.change, self.start = scene, None, time.time()
        elif scene is not old:
            self.k, self.scene, self.change = k, scene, transitions.change(old, was, scene, scene.frame(0))
        else:
            self.start = time.time()

    def tick(self):
        """The next picture, and how many seconds to show it."""
        try:
            return self._tick()
        except Exception:
            print(f"{self.scene.name}: stopped working", flush=True)
            traceback.print_exc()
            self.made.pop(self.scene.name, None)
            self.change, self.start = None, time.time()
            if not self.steps:                              # or we're on our way out already
                self.go(1)
            return self.shown, 1

    def _tick(self):
        if self.locked and time.time() > self.locked:
            self.lock()
        left = SECONDS[self.scene.name] - (time.time() - self.start)
        if not self.change and not self.paused and not self.job and (self.locked or len(self.names) > 1) and left < AHEAD:
            self._ask(*(self._stay, self.k) if self.locked else (self._find, self.k, 1))
        over = left <= 0 and not self.change and not self.paused and (not self.locked or self.i % self.scene.frames == 0)
        if self.job and self.job.done() and (self.steps or over):
            found = self.job.result()
            if found and found[0] is None:
                self.job, self.steps = None, 0
                self.back = None if self.change else (time.time(), self.start)
                self.change = transitions.sorry(self.shown, found[1])
            elif found:
                self.back = None
                self._switch(*found)
            else:
                self.job, self.steps, self.start = None, 0, time.time()
        f, delay = next(self.change, None) if self.change else None, 1 / transitions.FPS
        if f is None:
            if self.change:
                now = time.time()                           # after a box, the scene still gets its full time
                self.start = self.back[1] + now - self.back[0] if self.back else now
                self.change = self.back = None
            f, delay = self.scene.frame(self.i % self.scene.frames), 1 / max(self.scene.fps, 10)
            if not self.paused:
                self.i += 1
        self.shown = f
        if self.locked:
            f = macui.menu_lock(f)
        if self.note:
            words, until = self.note
            if time.time() < until:
                f = macui.note(f, words)
            else:
                self.note = None
        return f, delay
