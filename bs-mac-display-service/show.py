"""The show: every scene in turn, and the way from one to the next. The PC preview and the display service both use it.

Scenes are made in the background, a little before they're needed, and made again only when their data has changed.
A scene says which feeds it uses, and which it needs to have anything to say: all of `needs`, and at least one of `any_of`.
It can also look at the data and raise feeds.Nothing, to be left out."""
import datetime as dt
import json
import os
import random
import threading
import time
import traceback
from concurrent.futures import ThreadPoolExecutor

import numpy as np

import alarms
from alarms import EMERGENCY, popping
import art
import cryptids
import feeds
import macui
from mix import Mix
import prefs
import sounds
import tour
import transitions
from screen import W, H
from scenes.air import Air
from scenes.alert import Alert, Popup
from scenes.apocalypse import Apocalypse
from scenes.arithmetic import Arithmetic
from scenes.around import Around
from scenes.astronauts import Astronauts
from scenes.asteroids import Asteroids
from scenes.atc import ATC
from scenes.aurora import Aurora
from scenes.calendar import Calendar
from scenes.cams import Cams
from scenes.chart import Chart
from scenes.citibike import CitiBike
from scenes.complaints import Complaints
from scenes.corner import Corner
from scenes.countdown import Countdown
from scenes.departures import Departures
from scenes.dsn import DSN
from scenes.gas import Gas
from scenes.etch import Etch
from scenes.gazette import Gazette
from scenes.gta import Gta
from scenes.genki import Hiragana, Numbers, Phrases, SayIt, Vocabulary
from scenes.horoscope import Horoscope
from scenes.harbor import Harbor
from scenes.hurricanes import Hurricanes
from scenes.iceberg import Iceberg
from scenes.inspections import Inspections
from scenes.iss import ISS
from scenes.japan import Japan
from scenes.launch import Launch
from scenes.lifts import Lifts
from scenes.catfacts import CatFacts
from scenes.casino import Casino
from scenes.lottery import Lottery
from scenes.lookup import LookUp
from scenes.macro import Macro
from scenes.magic8 import Magic8
from scenes.moon import Moon
from scenes.museum import Museum
from scenes.news import News
from scenes.notice import Notice
from scenes.nycparty import NYCParty
from scenes.codes import Codes
from scenes.oddnews import OddNews
from scenes.oem import OEM
from scenes.oldpaper import OldPaper
from scenes.oldgames import MissileCommand, OregonTrail, TetrisApp
from scenes.planetarium import Planetarium
from scenes.philosophy import Philosophy
from scenes.plane import Plane
from scenes.power import Power
from scenes.geology import Geology
from scenes.quakes import Quakes
from scenes.quest import Quest
from scenes.radar import Radar
from scenes.rats import Rats
from scenes.scotus import Scotus
from scenes.sea import Sea
from scenes.spaceview import SpaceView
from scenes.sports import Sports
from scenes.search import Search
from scenes.sound import Sounds
from scenes.stereo import Stereo
from scenes.surplus import Surplus
from scenes.stocks import Bitcoin, Stocks, Yen
from scenes.streets import Streets
from scenes.thoughts import Thoughts
from scenes.toasters import Toasters
from scenes.savers import HappyMac, MirrorLines, NightLights, WireMaze
from scenes.savers2 import Fractals, GrandFinale, Life, LightSpeed
from scenes.tower import Tower
from scenes.tracker import Tracker
from scenes.trailways import Trailways
from scenes.volcanoes import Volcanoes
from scenes.warroom import WarRoom
from scenes.weather import Comfort, Weather
from scenes.well import Well
from scenes.wikipedia import Wikipedia
from scenes.wildfires import Wildfires
from scenes.winner import Winner
from scenes.word import Word

# In the order they come round. Ones from the same folder come in twos and threes, so the folder isn't always opening and closing.
# One that's `asked` never comes round: it's there to be picked.
# The first few's lengths are here; the others say their own.
SCENES = {"gazette": Gazette, "notice": Notice, "weather": Weather, "comfort": Comfort, "departures": Departures, "citibike": CitiBike,
          "tower": Tower, "complaints": Complaints, "stocks": Stocks, "macro": Macro, "news": News, "oldpaper": OldPaper,
          "moon": Moon, "planetarium": Planetarium, "quakes": Quakes, "geology": Geology, "volcanoes": Volcanoes, "warroom": WarRoom, "atc": ATC, "tracker": Tracker,
          "horoscope": Horoscope, "chart": Chart, "casino": Casino, "etch": Etch, "arithmetic": Arithmetic, "japan": Japan, "numbers": Numbers,
          "stereo": Stereo, "countdown": Countdown, "radar": Radar, "alert": Alert, "streets": Streets, "corner": Corner, "cams": Cams, "oem": OEM, "inspections": Inspections, "lifts": Lifts,
          "yen": Yen, "oddnews": OddNews, "wikipedia": Wikipedia, "iss": ISS, "astronauts": Astronauts, "air": Air, "wildfires": Wildfires, "sea": Sea, "iceberg": Iceberg, "well": Well,
          "plane": Plane, "apocalypse": Apocalypse, "sounds": Sounds, "search": Search, "magic8": Magic8, "lookup": LookUp, "thoughts": Thoughts, "catfacts": CatFacts, "codes": Codes, "quest": Quest, "gta": Gta, "nycparty": NYCParty, "tetris": TetrisApp, "missiles": MissileCommand, "oregon": OregonTrail, "lottery": Lottery, "hiragana": Hiragana, "vocabulary": Vocabulary,
          "hurricanes": Hurricanes, "aurora": Aurora, "around": Around, "trailways": Trailways, "rats": Rats, "harbor": Harbor, "power": Power,
          "gas": Gas, "bitcoin": Bitcoin, "surplus": Surplus, "word": Word, "scotus": Scotus, "philosophy": Philosophy, "launch": Launch, "dsn": DSN, "spaceview": SpaceView, "sayit": SayIt, "phrases": Phrases,
          "sports": Sports, "museum": Museum, "calendar": Calendar, "asteroids": Asteroids,
          "toasters": Toasters, "nightlights": NightLights, "mirrorlines": MirrorLines, "happymac": HappyMac, "wiremaze": WireMaze, "life": Life, "fractals": Fractals, "lightspeed": LightSpeed, "grandfinale": GrandFinale}
PEEKS = 70                                                  # one scene in so many, somebody who's never been caught leans in (cryptids.py)
ALONE = {"alert", "notice", "gta", "nycparty", "tetris", "missiles", "oregon", "catfacts", "etch", "moon", "well", "wiremaze", "countdown", "quakes", "oem"}              # but not in these: they matter, or have their own
SECONDS = {"radar": 29, "plane": 11,
           "notice": 10, "toasters": 21, "stocks": 18}
SECONDS.update({name: getattr(kind, "seconds", 30) for name, kind in SCENES.items() if name not in SECONDS})
NOTE = 1.5                                                  # seconds a note, such as "Locked", stays up
MORNING = 4                                                 # the hour that alerts come back on, if they were off
HERE = os.path.dirname(os.path.abspath(__file__))
KEEP = os.environ.get("MAC_KEEP", "")                       # a file for what must outlive a restart. Empty: nothing does
LOCK = 3600                                                 # seconds a lock lasts
LOOK = 4                                                    # seconds between looks for something to pop up
NAG, NAG_FOR = 120, 3600                                    # an emergency pops up this often, for this long, while it lasts
AHEAD = 6                                                   # seconds before a change to get the next scene ready

STILL = 0, 0, 1                                             # a wheel in the list of apps that isn't turning: (how far it had to go, since when, for how many seconds)
KEYS = "pageup", "pagedown", "up", "left", "right", "down"  # the knob for apps, turned and pressed, then the same for the knob inside one
HOLDS = "up-hold", "down-hold", "play-hold", "mute-hold"                              # and each of them held down: what's pinned, or in the list of apps, options for one; and back out one level. And the Play button's: the Stereo. And Mute's: Sounds
BUTTONS = "power", "lock", "play", "quiet", "mute", "saver"
SAVERS = [n for n, *_ in macui.FOLDERS["Screen Savers"]]     # they never come round by themselves
NAP = 60                                                    # seconds of not being watched after which the show doesn't go on from where it was
SAVE_FOR = 300                                              # seconds until another screen saver takes over
WAKE = 3                                                    # most seconds to wait for a new scene when somebody comes back
EARSHOT = 180                                               # seconds after the last touch that an app somebody opened may still be heard
HANDS, LIST = 30, 10                                        # seconds after the last key that a scene goes back to running itself, and that the list goes away
SPIN, WHIRL, AROUND = .3, .8, 26                            # seconds a wheel in the list of apps takes to turn, and the one with the apps for another folder's, and how many apps go by then
FAVORITES = 7                                               # how many of the last ones opened are kept
PINS = 12                                                   # how many can be pinned: as many as fit in a folder
BARE, SCAN = 6, 120                                         # seconds that a box says an app is empty, if nobody touches it, and that the card for adding more is up
ADD = "http://thinkcentre.local:8342/post"                  # where that is: the data service's page. An app's own part of it is its `adds`
SETTLE = 2.5                                                # seconds the wheel rests on something before it opens by itself


def morning(now):
    """The next time it's MORNING, after now."""
    at = dt.datetime.fromtimestamp(now).replace(hour=MORNING, minute=0, second=0, microsecond=0)
    return (at if at.timestamp() > now else at + dt.timedelta(days=1)).timestamp()


def where_to_add(name):
    """The address of the page for putting more into that app, with only its part of it."""
    part = getattr(SCENES[name], "adds", "")
    return ADD + (f"?{part}" if part else "")


def called(name):
    """What a scene is called on the desktop."""
    return macui.label(name) or getattr(SCENES[name], "title", None) or name.capitalize()


def usually(scene):
    """How many seconds a scene is on, if nobody says otherwise."""
    return getattr(scene, "seconds", SECONDS[scene.name])


def grouped(names):
    """[(folder, the scenes in it)], as on the desktop, whose own come first."""
    place = {n: k for k, (n, *_) in enumerate(macui.ICONS)}
    folder = lambda n: macui.folder_of(n) or "Desktop"
    ordered = sorted(names, key=lambda n: place.get(n, len(place)))
    folders = {f: [n for n in ordered if folder(n) == f] for f in ("Desktop", *macui.FOLDERS)}
    return [(f, inside) for f, inside in folders.items() if inside]


class Show:
    def __init__(self, names, sample=False, when=None, skip=False, mixed=False):
        """mixed: not in order, but shuffled, with more of what's been opened by hand at about this time (mix.py).
        skip: leave out scenes with nothing real and recent to show. Otherwise they make something up."""
        self.names, self.sample, self.when, self.skip = names, sample, when, skip
        self.pool, self.made = ThreadPoolExecutor(1), {}    # made: {name: (scene, when each of its feeds was fetched)}
        self.broken = set()                                 # the ones that crashed when we last tried to make them
        self.told, self.resume = set(), None                # emergencies shown already, and which scene one interrupted
        self.popped = {}                                    # {alert: (when it first popped up, when it last did)}
        self.hushed, self.up = {}, None                     # what somebody doesn't want to see again (alarms.hush). up: (an alert that's popped up, its box, its pictures)
        self.lookout, self.looking, self.looked = ThreadPoolExecutor(1), None, 0
        self.peek = None                                    # somebody who may lean in (cryptids.py)
        self.back = None                                    # (when a box went up, when the scene under it started)
        self.came = None                                    # (the folder the last app was opened from in the list of apps, that app)
        self.list, self.wheel = None, None                  # the list of apps, and what's picked inside this one, when someone's using the keys
        self.asking = None                                  # the box for what can be chosen inside this app: dict(rows, at, held, to, new, when). Or with ask, a question; with bare, that an app is empty; with card, where to add more. name: which app it's about, if that isn't on
        self.reading = None                                 # the long text that somebody's looking at, if any (scenes/reader.py)
        self.cues = []                                      # [(when, which sound)] still to be played
        self.noises = {}                                    # the sounds that go with this app's pictures, and haven't been played yet
        self.stage, self.staged = [], []                    # who has a curtain in this change, and is there anybody to hear it: [(scene, bool)]. And what it's played
        self.touched, self.heeded = 0, False                # when somebody last did something, and was anybody listening to the app?
        self.inside, self.under = [], ""                    # what it's just had to say for itself (effects.py), and what goes on under that
        self.before = None                                  # the app that was on before this one
        self.wanted = None                                  # the last app that was asked for
        self.job, self.steps = None, 0                      # finding the next scene. steps: how far a key press wants to go
        self.off, self.quiet, self.silent, self.muted = False, None, False, False                   # quiet: only emergencies, until then. silent: and not even those. muted: no sound
        self.recent = []                                    # what was opened by hand, latest first
        self.pins, self.hidden, self.times = [], set(), {}  # what's pinned, in order; what never comes on by itself; {app: "Short" or "Long"}
        self.by_hand = self.opened = False                  # did somebody open the app that's on? And the one that's coming?
        self.tour, self.turns = None, {}                    # the tour of this scene, if it isn't the usual one (tour.py). turns: {app: whose turn it is, in its next short one}
        self.mix, self.mixed = Mix(names), mixed
        self._remember()
        self.savers = random.sample(SAVERS, len(SAVERS))    # a shuffled deck of screen savers. The one on top is the last one shown
        self.saver, self.tuning = None, None                # the screen saver: dict(scene, i, since). The thread that's talking to the stereo, or to ntfy
        self.after = None                                   # something to do in the scene once that's worked
        self.k, self.scene = (self._next if mixed else self._find)(-1, 1) or self._find(-1, 1, True) or (0, None)
        if not self.scene:
            raise SystemExit("There's nothing to show.")
        self._plan(self.scene)
        self.noises = dict(getattr(self.scene, "noises", {}))
        self.mix.shown(self.scene.name)
        self.stirred = time.time()                          # when this scene came on, or was locked, or last had a surprise
        self.locked, self.note = None, None                 # locked: when the lock runs out. note: (words, when it goes away), or with an icon and more words
        self.i, self.paused, self.shown = 0, False, np.zeros((H, W), bool)
        self.change, self.start = transitions.opening(self.scene, self._frame(0)), time.time()

    def _remember(self):
        """Quiet, Mute, the recent ones, and the options of each app, as they were before the last restart."""
        if KEEP and not self.sample:
            try:
                with open(KEEP) as f:
                    kept = json.load(f)
                self.muted = kept.get("muted") is True
                self.recent = [n for n in kept.get("recent") or [] if n in SCENES][:FAVORITES]
                folder, app = kept.get("came") or (None, None)
                self.came = (str(folder), app) if app in SCENES else None
                self.mix.picks = Mix(self.names, [(str(n), float(t)) for n, t in kept.get("picks") or []]).picks
                self.quiet = min(float(kept.get("quiet") or 0), morning(time.time())) or None
                self.silent = bool(self.quiet) and kept.get("silent") is True
                self.pins = list(dict.fromkeys(n for n in kept.get("pins") or [] if n in self.names))[:PINS]
                self.hidden = {n for n in kept.get("hidden") or [] if n in SCENES}
                prefs.load({n: some for n, some in (kept.get("prefs") or {}).items() if n in SCENES})
                self.times = {n: t for n, t in (kept.get("times") or {}).items() if n in SCENES and t in (tour.SHORT, tour.LONG)}
                self.popped = {str(n): (float(a), float(b)) for n, (a, b) in (kept.get("popped") or {}).items()}
                self.hushed = {str(n): (float(until), int(rank)) for n, (until, rank) in (kept.get("hushed") or {}).items()}
                self.told |= set(self.popped)
            except FileNotFoundError:
                pass
            except (OSError, ValueError, TypeError, AttributeError) as e:
                print(f"settings: {e}", flush=True)

    def _keep(self):
        if KEEP and not self.sample:
            try:
                with open(KEEP + ".new", "w") as f:
                    json.dump(dict(muted=self.muted, quiet=self.quiet, silent=self.silent, recent=self.recent, came=self.came, picks=self.mix.picks,
                                   pins=self.pins, hidden=sorted(self.hidden), times=self.times, prefs=prefs.KEPT, popped=self.popped, hushed=self.hushed), f)
                os.replace(KEEP + ".new", KEEP)
            except OSError as e:
                print(f"settings: {e}", flush=True)

    # -- in the background ------------------------------------------------------

    def _has_something(self, name, state, by_hand=False):
        """by_hand: did someone ask for it? Then the feeds in a scene's by_hand will do too, even empty: there's something to pick, if nothing to watch."""
        kind = SCENES[name]
        good = lambda some: all(feeds.worth_showing(state.get(n)) for n in some)
        return not self.skip or by_hand and hasattr(kind, "by_hand") and all((state.get(n) or {}).get("expires") and time.time() < state[n]["expires"] for n in kind.by_hand) or (
            good(getattr(kind, "needs", ())) and (not hasattr(kind, "any_of") or any(feeds.worth_showing(state.get(n)) for n in kind.any_of)))

    def available(self):
        """The scenes that could be shown right now."""
        state = feeds.status()
        return [name for name in self.names
                if self._has_something(name, state, True) and self.made.get(name, (True,))[0] is not None]

    def _make(self, name):
        try:
            return SCENES[name](sample=self.sample, when=self.when)
        except feeds.Nothing:
            if self.skip:                                   # the real display never makes anything up
                raise
            return SCENES[name](sample=True, when=self.when)

    def _ready(self, name, by_hand=False):
        """The scene, made from the latest data. None if it has nothing to show, or it won't work."""
        kind = SCENES[name]
        uses = getattr(kind, "uses", ())
        state = feeds.status() if uses and not self.sample else {}
        if not self._has_something(name, state, by_hand):
            return None
        stamps = [(state.get(n) or {}).get("fetched") for n in uses]
        if name not in self.made or self.made[name][1] != stamps:
            try:
                self.made[name] = self._make(name), stamps
                self._mended(name)
            except feeds.Nothing:
                self.made[name] = None, stamps
                self._mended(name)
            except Exception as e:                          # one bad scene mustn't stop the show
                self._broke(name, "can't make this scene", e)
                self.broken.add(name)
                return None
        return self.made[name][0]

    def _broke(self, name, what, e):
        """An app crashed. The show goes on, but it's in our own log, and in the one that somebody reads."""
        print(f"{name}: {what}", flush=True)
        traceback.print_exception(e)
        if self.skip and not self.sample:                   # the real display, and not somebody trying something out
            ours = [t for t in traceback.extract_tb(e.__traceback__) if t.filename.startswith(HERE)]
            where = f"{os.path.basename(ours[-1].filename)}:{ours[-1].lineno}" if ours else ""
            feeds.tell(app=name, name=macui.label(name) or name, where=where, words=f"{type(e).__name__}: {e}"[:300])

    def _mended(self, name):
        """This one can be made again."""
        if name in self.broken:
            self.broken.discard(name)
            feeds.tell(app=name, works="yes")

    def _skips(self, name):
        """Is this one never to come on by itself, or not just now?"""
        return getattr(SCENES[name], "asked", False) or name in self.hidden or self.quiet and name == "alert"

    def _find(self, k, steps, hidden=False):
        """(place in the list, scene), that many scenes on from k, or back if it's negative. Skips those with nothing to show. hidden: those too, if need be."""
        way, found = 1 if steps > 0 else -1, None
        for _ in range(abs(steps)):
            for n in range(1, len(self.names) + 1):
                at = (k + n * way) % len(self.names)
                if self._skips(self.names[at]) and not (hidden and self.names[at] in self.hidden):
                    continue
                scene = self._ready(self.names[at])
                if scene:
                    found, k = (at, scene), at
                    break
        return found

    def _next(self, k, steps=1):
        """What comes on by itself: the next scene, or the mix's choice, unless there's an emergency nobody's been told about."""
        if "alert" in self.names and not self.quiet:
            at = self.names.index("alert")
            scene = self._ready("alert") if at != k else None
            if scene and scene.urgent - self.told:
                return at, scene
            if at == k and self.resume is not None:
                k = self.resume
        for name in self.mix.turns(time.time()) if self.mixed else ():
            at = self.names.index(name)
            if at == k or self._skips(name):
                continue
            scene = self._ready(name)
            if scene:
                return at, scene
            self.mix.skip(name)                             # nothing to show: until the next deck
        return self._find(k, 1)

    def _only(self, k):
        """Like _find(), but this scene, or else (None, why not)."""
        scene = self._ready(self.names[k], True)
        return (k, scene) if scene else (None, self._excuse(self.names[k]))

    def _excuse(self, name):
        """Why a scene can't be shown, from the data service's status. If it's only empty, and it has a bare(), that: a few words, a picture to go with them, and a button beside OK."""
        state, kind = feeds.status(), SCENES[name]
        nothing = kind.bare() if hasattr(kind, "bare") else "Sorry, " + getattr(kind, "nothing", "there is nothing to show right now.")
        for n in getattr(kind, "needs", ()):
            s = state.get(n)
            if feeds.worth_showing(s):
                continue
            if s and s["expires"] and time.time() < s["expires"]:               # it works, but it's empty
                return nothing
            who = s["source"].split(",")[0] if s and s["source"] != "computed here" else "the data service"
            when = f" since {dt.datetime.fromtimestamp(s['fetched']):%a %-I:%M %p}." if s and s["fetched"] else " yet."
            return f"Sorry, no word from {who}{when}"
        if self.made.get(name, (True,))[0] is None or hasattr(kind, "any_of") and state:
            return nothing
        return "Sorry, a system error occurred."                                # the scene itself is broken

    def _stay(self, k):
        """This scene, with new data if there is any. If its data is gone, as it was."""
        return k, self._ready(self.names[k], True) or self.scene

    def _again(self, k):
        """Fetch a scene's data again, then make it again."""
        name = self.names[k]
        for feed in getattr(SCENES[name], "uses", ()) if not self.sample else ():
            feeds.refresh(feed)
        self.made.pop(name, None)
        scene = self._ready(name, True)
        return (k, scene) if scene else self._find(k, 1)

    def _due(self, alert, rank):
        """Is it time for this alert to pop up, for the first time or, if it's an emergency, again?"""
        if alert not in self.popped:
            return True
        if rank < EMERGENCY:
            return False
        first, last = self.popped[alert]
        since = time.time() - first                         # counted from the first time, so it doesn't drift
        return since < NAG_FOR and since // NAG > (last - first) // NAG

    def _interrupt(self):
        """If something has come up that pops up, put a box about it over this scene, even a locked or paused one."""
        if self.sample or self.silent or "alert" not in self.names:
            self.looking = None
            return
        if self.list or self.asking:                        # somebody's busy with a box of ours, and it's in front. It can wait until they're done, or have left
            self.looking = None
            return
        if self.looking and self.looking.done():
            try:
                found = self.looking.result()
            except Exception as e:                          # a strange answer mustn't stop the show
                self._broke("alert", "can't look for any", e)
                found = []
            self.looking = None
            hushed = {b[0] for b in found if alarms.is_hushed(b, self.hushed, time.time())}
            self.told |= hushed                             # nor does the Alarm Center hurry for it
            found = [b for b in found if b[0] not in hushed and self._due(b[0], b[5]["rank"]) and (b[5]["rank"] >= EMERGENCY or not self.quiet)]
            if found and not self.steps:
                name, now = found[0][0], time.time()        # one at a time. The next look finds the next one
                self.told.add(name)
                self.popped = {n: when for n, when in self.popped.items() if now - when[0] < 2 * 86400}
                self.popped[name] = self.popped.get(name, (now,))[0], now
                self._keep()
                self.back = now, self.start
                up = (Winner if found[0][5].get("kind") == "win" else Popup)(found[0])
                self.change = up.over(self.shown)
                self.up = found[0], up, self.change
                self.sound("emergency" if found[0][5]["rank"] >= EMERGENCY else "alert")    # once, however many times the screen blinks
                for after, name in found[0][5].get("kind") == "win" and sounds.inside() and up.noises or ():
                    self.play(name, after)
        elif not self.looking and time.time() - self.looked > LOOK:
            self.looked = time.time()
            self.looking = self.lookout.submit(popping)

    # -- sounds -----------------------------------------------------------------

    def sound(self, event, after=0):
        """Play what's for that (sounds.EVENTS), in that many seconds."""
        self.play(sounds.chosen(event), after)

    def play(self, name, after=0):
        if name != sounds.NONE and not self.muted and not sounds.quiet():
            self.cues.append((time.time() + after, name))

    def _noise(self):
        """What goes with the picture that's up now, if anything does. Only once each time the app comes on, or a locked one would be at it for an hour. The Quiet button is for alerts here, too."""
        event = self.noises.pop(self.tour.frame_of(self.i) if self.tour else self.i, None) if self.noises else None
        if event and not self.silent and (event == "emergency" or not self.quiet):
            self.sound(event)

    def _listening(self):
        """Does anybody want to hear the app that's on? Only if they've opened it, or have a hand on its knob. Then, for as long as they may still be there."""
        return (self.by_hand or self.wheel or getattr(self.scene, "live", False)) and time.time() - self.touched < EARSHOT and not (
            self.change or self.list or self.asking or self.paused or self.off or self.saver or self.muted or sounds.quiet()) and sounds.inside()

    def _listen(self):
        """Before an app draws. It tells its Din what happens in the picture."""
        if din := getattr(self.scene, "din", None):
            din.on, din.loop = bool(self._listening()), ""

    def _overhear(self):
        """And after. A sound of its own takes the place of the knob's click."""
        din = getattr(self.scene, "din", None)
        some, self.under = din.take() if din else [], din.loop if din and din.on else ""
        if some and din.on:
            self.inside += some
            self.cues = [c for c in self.cues if c[1] != sounds.chosen("knob")]
        if getattr(self.scene, "fresh", False):
            self.scene.fresh = False
            self._keep()

    def overheard(self):
        """What an app has had to say for itself since the last time somebody asked. If nobody's listening any more, it's "", and whatever's playing stops."""
        some, self.inside, was, self.heeded = self.inside, [], self.heeded, bool(self._listening())
        staged, self.staged = self.staged, []
        return ([""] if was and not self.heeded else some) + staged

    @property
    def humming(self):
        """What goes round and round under it all now, or ""."""
        return self.under if self.under and self._listening() else ""

    def _wants(self):
        """An app may have something to play, in place of the knob's click, or something to keep."""
        if getattr(self.scene, "cue", None):
            self.cues = []
            self.play(self.scene.cue)
            self.scene.cue = None
        if getattr(self.scene, "fresh", False):
            self.scene.fresh = False
            self._keep()

    def heard(self):
        """The sounds that are due, each only once. Whoever draws the pictures asks after each one, and passes them on."""
        now = time.time()
        due, self.cues = [n for when, n in self.cues if when <= now], [c for c in self.cues if c[0] > now]
        return list(dict.fromkeys(due))

    # -- keys -------------------------------------------------------------------

    def press(self, what):
        """One of the KEYS, HOLDS or BUTTONS. If the screen's off or the screen saver's on, the first one only wakes it up.

        But the knob for what's inside an app goes through the screen savers. Held down, it wakes the screen too.
        And Play is about the stereo, not the screen, so it works either way, and leaves the screen as it is."""
        now = self.touched = time.time()
        if what in KEYS or what in HOLDS[:2]:
            self.sound("knob")
        if what == "play":
            return self.music()
        if what in ("play-hold", "mute-hold"):              # and held, it brings that up. Mute has an app, too
            name = "stereo" if what == "play-hold" else sounds.APP
            self.wake()
            self._chosen()
            self.list = None
            return self._open(name) if name in self.names else None
        if self._popped_up() and (what in KEYS or what in HOLDS[:2]):                        # it's in front, even of a screen saver
            return self.key(what) if what in KEYS else self.back_out(what)
        if self.saver and what in ("left", "right", "down"):
            self._deal(-1 if what == "left" else 1)
            self.saver["note"] = now + NOTE
            return
        if self.off or self.saver and what != "power":
            return self.wake()
        if what in KEYS:
            return self.key(what)
        if what in HOLDS:
            return self.back_out(what)
        if what == "lock":
            return self.lock()
        if what == "saver":
            self._deal(1)
        elif what == "power":
            self._rest()
            self.off, self.saver = True, None
        elif what == "quiet":
            self.quiet, self.silent = (morning(now), bool(self.quiet)) if not self.silent else (None, False)                # on, emergencies, none, and on again
            self._keep()
            if self.job and not self.steps:                 # it may have been getting an alert ready
                self.job.cancel()
                self.job = None
            words, pic = ("No alerts", art.silent()) if self.silent else ("Only emergencies", art.original("note")) if self.quiet else ("Alerts are on", art.original("remark"))
            self.note = words, now + 2 * NOTE, pic, f"until {MORNING} in the morning" if self.quiet else ""
        elif what == "mute":
            self.muted, self.cues = not self.muted, []
            self.sound("alert")                             # as the Control Panel does, to say how loud it is
            self._keep()
            self.note = "Sound off" if self.muted else "Sound on", now + NOTE

    def _save(self, name):
        """A screen saver, over the show, until somebody touches something."""
        self._rest()
        k = self.savers.index(name)
        self.savers = self.savers[k:] + self.savers[:k]
        self.saver = dict(scene=SCENES[name](), i=0, since=time.time(), note=0)

    def _deal(self, way):
        """The next screen saver in the deck, or the one before."""
        self._save(self.savers[way])

    def _rest(self):
        """The show stops where it is, until wake()."""
        if not self.saver:
            self.rested = time.time()
        if self.change:                                     # no need to finish it
            self.start = self.rested
        self.change = self.back = self.wheel = self.list = self.note = self.asking = None

    def wake(self):
        """Out of the screen saver, or on again. The show goes on from where it was."""
        if self.off or self.saver:
            self.off, self.saver = False, None
            self.start += time.time() - self.rested

    def slept(self, long):
        """Nobody was watching for that many seconds, so nothing was drawn.

        After a nap it goes on as if nothing happened. After longer, what was up is old, so it starts again from the desktop with
        something new, or if it's locked or paused, with the same app and its latest data."""
        self.cues = []
        if long < NAP:
            self.start += long
            return
        self.change = self.back = self.wheel = self.list = self.note = self.looking = self.asking = None
        self.start = 0                                      # whatever's on has had its time
        if self.off or self.saver:
            return
        if self.locked and time.time() > self.locked:
            self.locked = None
        if self.job:
            self.job.cancel()
        self.job, self.steps = self.pool.submit(*(self._stay, self.k) if self.locked or self.paused else (self._next, self.k)), 0
        try:
            found = self.job.result(timeout=WAKE)
        except Exception as e:                              # too slow, or broken: the usual way then, once it's ready
            print(f"waking up: {type(e).__name__} {e}", flush=True)
            return
        self.job = None
        if found:
            self._switch(*found)
            self.change, self.start = transitions.opening(self.scene, self._frame(0)), time.time()

    def music(self):
        """Pause the real stereo, or let it go on. The speakers can take seconds to answer, and the show can't wait."""
        if self.tuning and self.tuning.is_alive():
            return

        def ask():
            on = True if self.sample else feeds.toggle()
            self.note = {True: "Music on", False: "Music paused", None: "The stereo isn\u2019t answering"}[on], time.time() + NOTE
        self.note = "One moment\u2026", time.time() + 20
        self.tuning = threading.Thread(target=ask, daemon=True)
        self.tuning.start()

    def _ask(self, what, *args):
        if self.job:
            self.job.cancel()                               # fine if it's too late: nobody looks at the answer
        self.job = self.pool.submit(what, *args)

    def go(self, steps):
        """Change scene as soon as the new one's ready. Pressing again before then goes further."""
        self.wake()
        self.opened = False
        self.steps += steps
        if self.steps:
            self._ask(self._find, self.k, self.steps)
        else:
            self.job = None

    def go_to(self, name):
        """Straight to one scene. If it has nothing to show, a box says why, and we stay here."""
        self.wake()
        self.steps, self.opened, self.wanted = 1, True, name
        self._ask(self._only, self.names.index(name))

    def _close(self):
        """Out of this app by its own button, and back to the one that was on before it. That's not opening one, so it goes on as if it had come round by itself."""
        self.steps, self.opened = 1, False
        self._ask(self._before, self.before)

    def _before(self, name):
        scene = self._ready(name, True) if name else None
        return (self.names.index(name), scene) if scene else self._next(self.k)

    def lock(self):
        """Stay on one scene, or stop staying. It keeps moving and gets new data. Changing scene by hand locks on the new one.

        It runs out after an hour, to spare the tube."""
        self.locked = None if self.locked else time.time() + LOCK
        self.stirred = time.time()
        self.note = "Locked" if self.locked else "Unlocked", time.time() + NOTE
        if self.job and not self.steps:                     # it was getting ready to move on, or to stay
            self.job.cancel()
            self.job = None

    def again(self):
        self.steps = 1
        self._ask(self._again, self.k)

    def key(self, what):
        """Page Up and Page Down bring up the list of apps, and go from folder to folder there: the recent ones, those on the desktop, then each folder's. Left and Right go through
        the apps in it, one at a time, round and round. Up or Down opens the one that's picked. Held down there, it brings up that app's options. Held down anywhere else, it brings up what's pinned, and they go up and down that list instead. Without the list, Left and Right are the wheel, for going
        through what's in an app, and Down is its click: it opens the one that's picked, and closes it again. Without a click,
        it opens by itself once the wheel has rested on it.

        A scene that can do that has stops(), how many things there are, and pick(which, is it open?, seconds since the
        wheel was first used, seconds since the last press), the picture. It can say where to begin, with first_stop(frame).
        paged: the things are pages, so the first turn goes on to the next one. flat: there's nothing more to open.
        open_for: how many seconds an open one stays open. hands: how many one that isn't stays after the last key. settle: how many the wheel rests before one opens, or None to
        wait for a click. story: an open one runs from its beginning, so a turn goes to the next one before it's opened.
        clicked(): what a click does instead, in the app's own frames from the first one on. stirs: while we're locked on it, that happens by itself every so many seconds. resets: a click goes back to the beginning. jump(which): a click goes to the one this says, or if that's None, it opens as usual.
        looking_at(frame, stop): the wheel's about to be used while that's on, so the scene can offer what's in that picture. It says which one is first. frame: None if it's that stop, from the long tour.
        reading: a reader.Scroll, set by pick() if something long is in sight. Then the knob scrolls that, and it stays for as long as it takes. opens_alone: with just one thing, a turn opens it.
        din: an effects.Din, for the sounds that are its own. It says what's happening, and the show decides if that's heard. noises: {which of its frames: what for (sounds.EVENTS)}, the sounds that go with its pictures. cue: a sound to play now, in place of the knob's. fresh: it's put something in prefs, to be kept.
        turn(which, way): the next one that way, if it isn't just the next. held(): what holding the knob does,
        instead of going back. A scene with turned(way) and pressed() does all of it itself, and frame() shows how that went. If pressed() says "options", its settings come up, and if it says "close", what was on before it does. "open": the app that's its picked, as from the list.
        While it says that both knobs are its own (both), it has turned_left(way) too, and the button of the one for apps is its quit(), if it has one: the next app comes on. Without one it brings up the list of apps, as ever. If it has pressed_left(), that comes first: True, and the press was the scene's. Held, that knob still brings up what's pinned.
        It hears who brought it on, with hands_on(did somebody open it?)."""
        now, way = time.time(), dict(pageup=-1, left=-1, pagedown=1, right=1).get(what)
        if self.change and self.back:                       # a box is up
            if not way:
                self._click()
            elif what in ("left", "right") and self._popped_up() and hasattr(self.up[1], "turned"):
                self.up[1].turned(way)                      # to its other button
            return
        if self.asking and what in ("left", "right", "down"):
            return self._choose(way)
        self._chosen()
        if not self.list and getattr(self.scene, "both", False) and (what in ("pageup", "pagedown") or what == "up" and hasattr(self.scene, "quit")):
            if not way and not self.change and getattr(self.scene, "pressed_left", bool)():
                self._linger(now, getattr(self.scene, "hands", HANDS))                    # it was for a game
            elif not way and not self.steps:
                self.scene.quit()
                self.go(1)
                self._pick_apps()                           # back where it was opened, over whatever's next
            elif way and not self.change:
                self.scene.turned_left(way)
                self._linger(now, getattr(self.scene, "hands", HANDS))
            return
        if self.list or what in ("pageup", "pagedown", "up"):
            if not self.list:                               # the first touch only brings it up
                return self._pick_apps()
            l = self.list
            if l["options"]:
                l["when"] = now
                return self._option(way)
            apps = l["groups"][l["folder"]][1]
            l["when"] = now
            if not way:
                self.list = None
                self.came = l["groups"][l["folder"]][0], apps[l["at"]][0]
                self._open(apps[l["at"]][0])
            elif what in ("pageup", "pagedown") and not l["popup"]:                           # the left knob: the next folder, at its first app
                self._spin((l["folder"] + way) % len(l["groups"]), 0, way)
            elif l["popup"]:
                l["at"] = (l["at"] + way) % len(apps)
            else:                                           # the right one: the next app, round and round in the same folder
                self._spin(l["folder"], (l["at"] + way) % len(apps), way)
        elif not self.change and hasattr(self.scene, "turned"):
            said = self.scene.turned(way) if way else self.scene.pressed()
            self._wants()
            self._linger(now, getattr(self.scene, "hands", HANDS))
            if said == "options":                           # two quick ones, in an app that does that
                self.ask()
            elif said == "close":
                self._close()
            elif said == "open" and self.scene.picked in self.names:
                name = self.scene.picked
                self.came = macui.folder_of(name) if name in SAVERS else "Recents", name
                self._open(name)
        elif not self.change:
            first = self._first_stop()
            if not self.wheel and hasattr(self.scene, "looking_at"):
                first = self.scene.looking_at(self.tour.frame_of(self.i) if self.tour else self.i % self.scene.frames, self.tour.first_stop(self.i) if self.tour else 0)
            many = self.scene.stops() if hasattr(self.scene, "stops") else 0
            paged, flat = getattr(self.scene, "paged", False), getattr(self.scene, "flat", False)
            if way and many == 1 and getattr(self.scene, "opens_alone", False) and not (self.wheel and self.wheel["open"]):
                way = None                                  # there's no next one to go to, so it's as good as a click
            if not way and hasattr(self.scene, "clicked"):
                self._surprise()
            elif getattr(self.scene, "resets", False) and not (way and many):
                getattr(self.scene, "begin", bool)()
                self.wheel, self.i, self.start = None, 0, now
            elif not way and many and (n := getattr(self.scene, "jump", lambda n: None)(self.wheel["n"] if self.wheel else first)) is not None:
                self.wheel = dict(n=n, open=False, turned=False, began=now, moved=now, when=now)
            elif flat and not way and many:
                self.note = "That\u2019s all there is", now + NOTE
            elif not many:
                self.note = "Nothing to pick here", now + NOTE
            elif not self.wheel:
                self.wheel = dict(n=self._turned(first, way if paged and way else 0, many), open=not way, turned=bool(way), began=now, moved=now, when=now)
            else:
                w = self.wheel
                w["when"] = now
                if way and self.reading and self.reading.turn(way):
                    return
                w["began_reading"] = False
                if way:
                    w["n"], w["turned"] = self._turned(w["n"], way, many), True
                    if getattr(self.scene, "story", False):
                        w["open"] = False
                    w["moved"] = now - 9 if w["open"] else now      # its window's open already
                else:
                    w["open"], w["turned"], w["moved"] = not w["open"], False, now      # closed by hand, it stays closed

    def _surprise(self):
        """What a click does in a scene with clicked(), whether or not there was one."""
        self.scene.clicked()
        self.tour, self.wheel, self.i = None, None, 0
        self.start = self.stirred = time.time()

    # -- what can be chosen inside an app (prefs.py) ----------------------------------

    def ask(self):
        """Bring up the box. The knob goes from one row to the next, and a press changes it, or opens its menu. Done, or holding the knob, puts it away."""
        rows = self.scene.settings()
        if hasattr(self.scene, "question"):                 # there's something to do about the one that's up, too
            ask = self.scene.question(self.wheel["n"] if self.wheel else self._first_stop())
            rows += [prefs.Button(self.scene.asks, ask)] if ask else []
        self._box_up(rows=rows, held=False, to=0, new=False)

    def _box_up(self, at=0, **what):
        """A box of ours. It may take the place of another one, and then the show goes on from where that one stopped it."""
        was = {k: v for k, v in (self.asking or {}).items() if k in ("name", "since", "start")}
        self.asking = dict(was, **what, at=at, when=time.time())

    def _answer(self, way):
        """A question's up: the knob goes between Cancel and OK."""
        a, now = self.asking, time.time()
        a["when"] = now
        if way:
            a["at"] = min(max(a["at"] + way, 0), 1)
            return
        self.asking = None
        if not a["at"] or self.tuning and self.tuning.is_alive():
            return
        words, do, done = a["ask"]

        def work():                                         # ntfy can take seconds, and the show can't wait
            good = self.sample or do()
            if good:
                self.after = done
            self.note = "Done" if good else "That didn\u2019t work", time.time() + NOTE
        self.note = "One moment\u2026", now + 40
        self.tuning = threading.Thread(target=work, daemon=True)
        self.tuning.start()

    def _choose(self, way):
        if "ask" in self.asking:
            return self._answer(way)
        if "card" in self.asking:
            return None if way else self._chosen()
        if "bare" in self.asking:
            a = self.asking
            a.update(when=time.time(), touched=True)
            if way:
                a["at"] = min(max(a["at"] + way, 0), 1)
            elif a["at"]:
                self._chosen()
            elif any(not isinstance(r, prefs.Button) for r in SCENES[a["name"]].settings()):
                self._box_up(rows=SCENES[a["name"]].settings(), held=False, to=0, new=False)
            else:                                           # that's all it has
                self._box_up(card=True)
            return
        a, name = self.asking, self.asking.get("name", self.scene.name)
        rows, a["when"] = a["rows"], time.time()
        row = rows[a["at"]] if a["at"] < len(rows) else None
        if way and a["held"] and isinstance(row, prefs.Slide):
            n = row.choices.index(row.now(name))
            to = min(max(n + way, 0), len(row.choices) - 1)
            prefs.put(name, row.key, row.choices[to])
            a["new"] = a["new"] or to != n
        elif way and a["held"]:
            a["to"] = min(max(a["to"] + way, 0), len(row.choices) - 1)
        elif way:
            a["at"] = (a["at"] + way) % (len(rows) + 1)
        elif row is None:
            self._chosen()
        elif isinstance(row, prefs.Button):
            self._box_up(**dict(ask=row.ask) if row.ask else dict(card=True))
        elif isinstance(row, prefs.Slide):
            a["held"] = not a["held"]
        elif isinstance(row, prefs.Menu):
            if a["held"]:
                prefs.put(name, row.key, row.choices[a["to"]])
                a["new"] = True
            else:
                a["to"] = row.choices.index(row.now(name))
            a["held"] = not a["held"]
        elif row.now(name) and row.group and sum(r.now(name) for r in rows if getattr(r, "group", None) == row.group) == 1:
            self.note = "It has to be at least one of them", time.time() + NOTE
        else:
            prefs.put(name, row.key, not row.now(name))
            a["new"] = True

    def _chosen(self):
        """The box goes away. If something's changed, it's kept, and the app starts over with it."""
        a, self.asking = self.asking, None
        if a and "start" in a:                              # it was about another app, so this one still gets its full time
            self.start = a["start"] + time.time() - a["since"]
        if a and a.get("new"):
            self._keep()
        if a and a.get("new") and a.get("name", self.scene.name) == self.scene.name:
            self.scene.chosen()
            self._plan(self.scene, self.by_hand, True)
            self.wheel, self.i, self.start = None, 0, time.time()

    def _open(self, name):
        """An app somebody picked."""
        if name in SAVERS:                                  # those aren't apps, so they're not recent ones either
            return self._save(name)
        self.touched = time.time()
        if name != Search.name:                             # it's only on the way to another one
            self.mix.picked(name, time.time())
            self.recent = [name, *(n for n in self.recent if n != name)][:FAVORITES]
        self._keep()
        if name != self.scene.name:
            self.go_to(name)
        elif self.steps:                                    # it was about to go, but it's wanted after all
            self.job.cancel()
            self.job, self.steps = None, 0
            getattr(self.scene, "hands_on", bool)(True)
        elif not self.by_hand:                              # it had come on by itself: now all of it, from the beginning
            self._plan(self.scene, True, True)
            self.noises = dict(getattr(self.scene, "noises", {}))
            self.wheel, self.i, self.start = None, 0, time.time()

    def _recent(self):
        """([(scene, what it's called)] for the last ones opened by hand, the first of those that isn't on now)"""
        recent = [(n, called(n)) for n in self.recent if n in self.names]
        return recent, next((k for k, (n, _) in enumerate(recent) if n != self.scene.name), 0)

    def _named(self, names):
        return [(n, called(n)) for n in names if n in self.names]

    def _groups(self):
        """[(tab, [(scene, what it's called)])] for the list of apps: the recent ones, what's pinned, those on the desktop, then each folder's."""
        first = [("Recents", self._recent()[0]), ("Pinned", self._named(self.pins))]
        return [g for g in first if g[1]] + [(folder, self._named(inside)) for folder, inside in grouped(self.names)]

    def _pick_apps(self):
        """Bring up the list of apps, at the folder the last one was opened from, and at that app. If nothing's been opened yet, it's at the recent ones."""
        groups, (recent, at), folder = self._groups(), self._recent(), 0
        tabs = [tab for tab, _ in groups]
        if self.came and self.came[0] in tabs:
            folder = tabs.index(self.came[0])
            at = next((k for k, (n, _) in enumerate(groups[folder][1]) if n == self.came[1]), 0)
        elif not recent:                                    # there aren't any yet, so at what's on now
            folder, at = next((k, m) for k, (group, apps) in enumerate(groups) for m, (n, _) in enumerate(apps) if n == self.scene.name and group != "Pinned")
        self.list = dict(groups=groups, folder=folder, at=at, popup=False, options=None, can=self.lookout.submit(self.available), when=time.time())

    def _spin(self, folder, at, way):
        """Turn the wheels of the list of apps to that one, on or back. For another folder, the one with the apps goes round in a blur."""
        l, (left, right, _), now = self.list, self._going(), time.time()
        if folder != l["folder"]:
            l["spins"] = (left + way, now, SPIN), (way * AROUND, now, WHIRL)
        else:
            l["spins"] = l.get("spins", (STILL, STILL))[0], (right + way, now, max(SPIN, self._still_for()))
        l["folder"], l["at"] = folder, at

    def _still_for(self):
        """Seconds until the wheel with the apps stops."""
        _, since, long = self.list.get("spins", (STILL, STILL))[1]
        return since + long - time.time()

    def pinned(self):
        """What's pinned, in its order, in a list over whatever's on. Asked for again, it goes away."""
        now, pins = time.time(), self._named(self.pins)
        if self.list:
            self.list = None
        elif not pins:
            self.note = "Nothing\u2019s pinned yet. In the list of apps, hold this knob on one.", now + 2 * NOTE
        else:
            at = next((k for k, (n, _) in enumerate(pins) if n != self.scene.name), 0)
            self.list = dict(groups=[("Pinned", pins)], folder=0, at=at, popup=True, options=None, can=self.lookout.submit(self.available), when=now)

    # -- the options of one app, over the list of them ---------------------------------

    def _picked(self):
        l = self.list
        return l["groups"][l["folder"]][1][l["at"]][0]

    def _choices(self, name):
        """What can be set for this app. A screen saver never comes round, and neither does what has to be asked for."""
        turns = name not in SAVERS and not getattr(SCENES[name], "asked", False)
        return [o for o in macui.OPTIONS if o != "place" and turns or o in ("pin", "done") or o == "place" and name in self.pins]

    def options(self):
        """Bring up the options of the app that's picked in the list. The knobs go from one to the next, and a press changes it. The place and the
        time are changed by turning, until the next press. It's all kept at once: Done, or holding a knob, only puts the box away."""
        name = self._picked()
        self.list["options"] = dict(name=name, at=0, held=None, to=0, long=self.pool.submit(self._lengths, name))
        self.list["when"] = time.time()

    def _option(self, way):
        o = self.list["options"]
        name, what, can = o["name"], macui.OPTIONS[o["at"]], self._choices(o["name"])
        place = self.pins.index(name) if name in self.pins else 0
        if way and o["held"] == "place":
            o["to"] = min(max(o["to"] + way, 0), len(self.pins) - 1)
        elif way and o["held"] == "time":
            t = min(max(tour.TIMES.index(self.times.get(name, tour.MEDIUM)) + way, 0), 2)
            self.times.pop(name, None)
            if tour.TIMES[t] != tour.MEDIUM:
                self.times[name] = tour.TIMES[t]
        elif way:
            o["at"] = macui.OPTIONS.index(can[(can.index(what) + way) % len(can)])
        elif what == "done":
            self._shut()
        elif what == "place" and o["held"]:                 # the others move along
            self.pins.insert(o["to"], self.pins.pop(place))
            o["held"] = None
        elif what in ("place", "time"):
            o["held"], o["to"] = None if o["held"] else what, place
        elif what == "hide":
            self.hidden ^= {name}
        elif name in self.pins:
            self.pins.remove(name)
        elif len(self.pins) < PINS:
            self.pins.append(name)
        else:
            self.note = f"There\u2019s only room for {PINS}. Unpin something first.", time.time() + 2 * NOTE
        self._keep()

    def _shut(self):
        """The options go away, and the list is still there, at the same app. What's pinned may have changed."""
        l, was = self.list, self._picked()
        tab = l["groups"][l["folder"]][0]
        l["groups"], l["options"] = self._groups(), None
        l.pop("spins", None)
        found = [(g != tab, k, m) for k, (g, apps) in enumerate(l["groups"]) for m, (n, _) in enumerate(apps) if n == was]
        _, l["folder"], l["at"] = min(found)                # in the same folder, or if it's not there any more, the first that has it

    def _lengths(self, name):
        """[how many seconds this app would be on, for each Time to Show]"""
        scene = self._ready(name, True)
        if not scene or name in SAVERS:
            return None
        usual = usually(scene)
        plans = [tour.plan(scene, t, usual)[0] for t in tour.TIMES]
        return [p.seconds if p else usual for p in plans]

    def _linger(self, now, long=HANDS):
        """Someone's using this scene in its own way, so don't leave in the middle of it."""
        if self.wheel:
            self.wheel["when"] = now
        self.start = max(self.start, now - self._seconds() + long)

    def _popped_up(self):
        """Is the box that's up an alert?"""
        return bool(self.change and self.back and self.up and self.up[2] is self.change)

    def _click(self):
        """The button of the box that's up: it goes black for a moment, as a Mac's do, and then the box is gone."""
        self.cues = [c for c in self.cues if c[0] <= time.time()]                           # no more beeps: they've seen it
        if self._popped_up() and getattr(self.up[1], "never", False):
            self.hushed = alarms.hush(self.up[0], self.hushed, time.time())
            self._keep()
        try:
            self.change.send(True)
        except TypeError:                                   # it hasn't begun
            if next(self.change, None) is not None:
                self._click()
        except (StopIteration, AttributeError):             # it's over, or it was flashing already, and that's enough of it
            pass

    def back_out(self, what):
        """A knob held down. The one for apps brings up what's pinned, or puts it away; in the list of apps, options for the picked one. The inside one goes back a level: from what's
        open to picking, and from that to the app running itself, from its beginning. It never opens or starts anything, but a scene
        with settings() brings those up instead (prefs.py), and one with a held() has its own idea."""
        now = time.time()
        if self.change:
            if what == "down-hold" and self._popped_up():   # to where they all are
                self.start, self.change, self.back = self.back[1] + now - self.back[0], None, None
                self.cues = [c for c in self.cues if c[0] <= now]
                self.wake()
                self._open("alert")
            elif self.back:                                 # a box is up
                self._click()
        elif self.list and self.list["options"]:
            self._shut()
            self.list["when"] = now
        elif what == "up-hold" and self.list and not self.list["popup"]:
            self.options()
        elif what == "up-hold":
            self._chosen()
            self.pinned()
        elif self.list:
            self.list = None
        elif what == "down-hold" and self.asking:
            self._chosen()
        elif what == "down-hold" and hasattr(self.scene, "settings"):
            self.ask()
        elif what == "down-hold" and hasattr(self.scene, "held"):
            self.scene.held()
            self._linger(now)
        elif self.wheel and self.wheel["open"]:
            self.wheel.update(open=False, turned=False, moved=now, when=now)
        elif self.wheel:
            self.wheel, self.i, self.start = None, 0, now

    def _going(self):
        """How far each wheel in the list of apps still has to turn, folders and apps, and how many apps go by in a thirtieth of a second, if that's too many to see. They stop gently."""
        now = time.time()
        left, right, was = (off * min(max(1 - (t - since) / long, 0), 1) ** 3 for off, since, long, t in
                            ((*spin, t) for spin, t in zip([*self.list.get("spins", (STILL, STILL)), self.list.get("spins", (STILL, STILL))[1]], (now, now, now - 1 / 30))))
        return left, right, was - right if abs(was - right) > .4 else 0

    def _picked_picture(self, w, now):
        """What the wheel's on. If that's something long, it begins at the top."""
        look = lambda: self.scene.pick(w["n"], w["open"], now - w["began"], now - w["moved"])
        self.scene.reading, was = None, self.reading
        f = look()
        self.reading = self.scene.reading
        if was and was is not self.reading:
            was.begin()
        if self.reading and not w.get("began_reading"):
            self.reading.begin(now - w["moved"])
            f = look()
        w["began_reading"] = bool(self.reading)
        return f

    def _turned(self, n, way, many):
        """The stop after this one, or before it. A scene with chapters says which, with turn()."""
        return self.scene.turn(n, way) if hasattr(self.scene, "turn") and way else (n + way) % many

    def _first_stop(self):
        if not hasattr(self.scene, "first_stop"):
            return 0
        return self.tour.first_stop(self.i) if self.tour else self.scene.first_stop(self.i % self.scene.frames)

    def _hands(self):
        """Is someone using the keys? Then the show waits."""
        now = time.time()
        if self.list and now - self.list["when"] > (HANDS if self.list["options"] else LIST):
            self.list = None
        if self.asking and now - self.asking["when"] > (SCAN if "card" in self.asking else BARE if "bare" in self.asking and not self.asking.get("touched") else HANDS):
            self._chosen()
        read = self.reading.long if self.reading else 0     # something long is left there until it's been read
        w, long = self.wheel, max(getattr(self.scene, "open_for", HANDS), read)
        if w and w["open"] and now - w["when"] > long:      # close it, and wait a little before going on
            w.update(open=False, turned=False, moved=now, when=now - HANDS + 6)
        if w and w["open"] and getattr(self.scene, "finished", False):          # it did what it was asked
            w.update(open=False, turned=False, moved=now, when=now)
        settle = None if getattr(self.scene, "flat", False) else getattr(self.scene, "settle", SETTLE)
        if w and w["turned"] and not w["open"] and not self.list and settle is not None and now - w["moved"] >= settle:
            w.update(open=True, turned=False, moved=now, when=now)
        if self.wheel and not self.wheel["open"] and now - self.wheel["when"] > max(getattr(self.scene, "hands", HANDS), 0 if w["open"] else read):
            self.wheel, self.i, self.start = None, 0, now
        return bool(self.list or self.wheel or self.asking)

    # -- the picture --------------------------------------------------------------

    def _plan(self, scene, by_hand=False, again=False):
        """Get this scene ready to come on, for as long as it's to be on. Somebody who opened it gets the long tour. again: it's on already."""
        name, time_ = scene.name, tour.LONG if by_hand else self.times.get(scene.name, tour.MEDIUM)
        turn = self.turns.get(name, 0) if time_ == tour.SHORT else 0
        if not again and not turn:                          # a short one that goes on from the last begins when that one's done
            getattr(scene, "begin", bool)()                 # for a scene that goes on from where it was last time
        getattr(scene, "hands_on", bool)(by_hand)
        if hasattr(scene, "can"):
            scene.can = self.lookout.submit(self.available)  # it has a list of apps of its own
        try:
            self.tour, turn = tour.plan(scene, time_, usually(scene), turn)
        except Exception as e:                              # then it's as it always is
            self._broke(name, f"can't make it {time_}", e)
            self.tour, turn = None, 0
        if not again and time_ == tour.SHORT:
            self.turns[name] = turn
        self.by_hand = by_hand

    def _seconds(self):
        """How long this scene is on."""
        return self.tour.seconds if self.tour else usually(self.scene)

    def _frame(self, i):
        return self.tour.frame(i) if self.tour else self.scene.frame(i % self.scene.frames)

    def _switch(self, k, scene):
        old, was, by_hand = self.scene, self._frame(0) if self.change else self.shown, bool(self.steps) and self.opened       # already changing: skip ahead
        self.resume = self.k if scene.name == "alert" and not self.steps and k != self.k else self.resume if k == self.k else None
        self.told |= getattr(scene, "urgent", set())
        self.job, self.steps, self.i, self.wheel, self.asking = None, 0, 0, None, None
        here, self.stage = time.time() - self.touched < EARSHOT, []
        if k == self.k and scene is not old:                # the same scene with new data
            self._plan(scene, self.by_hand, True)
            self.scene, self.change, self.start, self.noises = scene, None, time.time(), {}
        elif scene is not old:
            self.stage = [(s, here and heard) for s, heard in ((old, self.by_hand or by_hand), (scene, by_hand)) if hasattr(s, "curtain") and hasattr(s, "din")]
            self._plan(scene, by_hand)
            self.noises = dict(getattr(scene, "noises", {}))
            self.mix.shown(scene.name)
            if by_hand:
                self.sound("open")
            self.k, self.scene, self.stirred, self.before = k, scene, time.time(), old.name
            self.change = transitions.change(old, was, scene, self._frame(0))
            self.peek = cryptids.Peek(PEEKS)
            if not by_hand and scene.name not in ALONE:
                self.peek.begin(self._seconds())
        else:
            self.start = time.time()

    def tick(self):
        """The next picture, and how many seconds to show it."""
        try:
            return self._tick()
        except Exception as e:
            self._broke(self.scene.name, "stopped working", e)
            self.made.pop(self.scene.name, None)
            self.change, self.start, self.wheel, self.list, self.asking = None, time.time(), None, None, None
            if not self.steps:                              # or we're on our way out already
                self.go(1)
            return self.shown, 1

    def _box(self, f, o):
        """The options of an app, over the list."""
        name, t = o["name"], tour.TIMES.index(self.times.get(o["name"], tour.MEDIUM))
        long = o["long"].result() if o["long"].done() and not o["long"].cancelled() and not o["long"].exception() else None
        return macui.options(f, name, called(name), self._named(self.pins), name in self.hidden, t, o["at"], o["held"], o["to"], self._choices(name),
                             tour.about(long[t]) if long and "time" in self._choices(name) else "")

    def _tick(self):
        if self.off:
            return np.zeros((H, W), bool), 1
        if self.locked and time.time() > self.locked:
            self.lock()
        if self.quiet and time.time() > self.quiet:         # a new day
            self.quiet, self.silent = None, False
            self._keep()
        if not self.change:
            self._interrupt()
        if self.saver and not self.change:                  # an alert can still come up over it
            if time.time() - self.saver["since"] > SAVE_FOR:
                self._deal(1)
            s = self.saver
            s["i"] += 1
            self.shown = s["scene"].frame(s["i"] % s["scene"].frames)
            return macui.note(self.shown, s["scene"].title) if time.time() < s["note"] else self.shown, 1 / s["scene"].fps
        if self.after:                                      # what was asked for is done, so now it shows
            done, self.after = self.after, None
            done()
            if getattr(self.scene, "spent", False):         # that was the last of it
                self.made.pop(self.scene.name, None)
                self.go(1)
            else:
                self._plan(self.scene, self.by_hand, True)
            self.wheel, self.i, self.start = None, 0, time.time()
        hands = self._hands()
        if self.locked and not (self.change or hands or self.paused or self.steps) and time.time() - self.stirred >= getattr(self.scene, "stirs", float("inf")):
            self._surprise()
        left = self._seconds() - (time.time() - self.start)
        if not self.change and not self.paused and not hands and not self.job and (self.locked or len(self.names) > 1) and left < AHEAD:
            self._ask(*(self._stay, self.k) if self.locked else (self._next, self.k))
        over = left <= 0 and not self.change and not hands and not self.paused and (not self.locked or self.i % (self.tour or self.scene).frames == 0)
        if self.job and self.job.done() and (self.steps or over):
            found = self.job.result()
            if found and found[0] is None:
                self.sound("box")
                self.job, self.steps = None, 0
                self.back = None if self.change else (time.time(), self.start)
                if isinstance(found[1], str):
                    self.change = transitions.sorry(self.shown, found[1])
                else:                                       # it isn't broken, only empty
                    now = time.time()
                    self.change, self.back, self.list = None, None, None
                    self.asking = dict(bare=found[1], name=self.wanted, at=1, when=now, since=now, start=self.start)
            elif found:
                self.back = None
                self._switch(*found)
            else:
                self.job, self.steps, self.start = None, 0, time.time()
        for s, heard in self.stage if self.change else ():
            s.din.on = heard and not self.muted and sounds.inside() and not sounds.quiet()
        f, delay = next(self.change, None) if self.change else None, 1 / transitions.FPS
        for s, _ in self.stage:
            self.staged += s.din.take()
        if f is None:
            self.stage = []
        if f is None:
            if self.change:
                now = time.time()                           # after a box, the scene still gets its full time
                self.start = self.back[1] + now - self.back[0] if self.back else now
                self.change = self.back = None
            delay = 1 / max(self.scene.fps, 10)
            self._listen()
            if self.wheel:
                w, now = self.wheel, time.time()
                f = self._picked_picture(w, now)
            else:
                if self.reading:                            # it's from the top again when it comes round by itself
                    self.reading.begin()
                    self.reading = None
                f = self._frame(self.i)
                self._noise()
                if self.peek and self.peek.who and not (self.paused or self.by_hand):
                    f = f.copy()
                    self.peek.draw(f, time.time() - self.start)
            self._overhear()
            if self.list and any(abs(k) > .001 for k in self._going()):                       # the wheels turn smoothly, and what's behind them waits
                delay = 1 / 30
            elif not self.paused:
                self.i += 1
        self.shown = f
        if self.locked:
            f = macui.menu_lock(f)
        if self.muted:
            f = macui.menu_mute(f, bool(self.locked))
        if self.silent:
            f = macui.menu_quiet(f, self.locked, self.muted)
        if self.asking:
            a = self.asking
            name = a.get("name", self.scene.name)
            f = (macui.question(f, a["ask"][0], a["at"]) if "ask" in a else macui.empty(f, *a["bare"], a["at"]) if "bare" in a else macui.add_more(f, where_to_add(name)) if "card" in a else
                 macui.settings(f, name, called(name), a["rows"], a["at"], a["held"], a["to"]))
        if self.list:
            can = self.list["can"]
            can = can.result() if can.done() and not can.exception() else self.names
            dim, l = set(self.names) - set(can), self.list
            if l["popup"]:
                f = macui.pick_list(f, "Pinned", l["groups"][0][1], l["at"], dim)
            else:
                f = macui.chooser(f, l["groups"], l["folder"], l["at"], dim, self._going(), self.hidden)
            if l["options"]:
                f = self._box(f, l["options"])
        if self.note:
            words, until, *more = self.note                 # more: an icon, and something to say under the words
            if time.time() < until:
                f = macui.notice(f, more[0], words, *more[1:]) if more else macui.note(f, words)
            else:
                self.note = None
        return f, delay
