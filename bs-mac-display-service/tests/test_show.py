"""The scenes on made-up data, and the show's choices. No network; needs the fonts (getfonts.py)."""
import datetime as dt
import io
import json
import math
import os
import random
import sys
import tempfile
import threading
import time
import unittest
import urllib.request
import zlib
from unittest import mock
from zoneinfo import ZoneInfo

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import alarms
import art
import feeds
import lessons
import macui
import prefs
import paint
import samples
import show
import sky
import tour
import transitions
import vector
import cockpit
import cryptids
import effects
import moods
from scenes import alert, around, etch, fronts, gas, genki, inspections, lookup, matchup, noir, oddnews, oem, planetarium, rats, stocks, streets, trailways, visitors
from scenes.planetarium import Planetarium
from scenes.rooms import ROOMS
from scenes.savers import HappyMac, NightLights
from screen import H, W, font

ZONE = ZoneInfo("America/New_York")

cryptids.hiding = True                                      # pictures are compared here, so nobody drops in unless they're asked to


def wait(s, done, most=20):
    """Tick until something's true, without waiting for the pictures' real times."""
    end = time.time() + most
    while time.time() < end:
        s.tick()
        if done():
            return True
        time.sleep(.002)
    return False


def part(things):
    """All of them. But fast.py runs the long tests in several processes, and says which share is this one's: "2/6" is the third of six."""
    k, many = map(int, os.environ.get("TEST_PART", "0/1").split("/"))
    return list(things)[k::many]


def emergencies(short=False, rank=alarms.EMERGENCY):
    return [(b[1], b[3]) if short else b for b in alarms.bulletins() if b[5]["rank"] >= rank]


class WithFolder(unittest.TestCase):
    """The data service's folder, with only what a test puts there."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = os.path.join(folder.name, "v1")
        os.makedirs(os.path.join(self.folder, "feeds"))
        patch = mock.patch.object(feeds, "WHERE", folder.name)
        patch.start()
        self.addCleanup(patch.stop)
        self.states = {}

    def put(self, name, data=None, age=0, empty=False, format=1):
        now = int(time.time()) - age
        d = dict(data or samples.ALL[name]())
        e = dict(format=format, feed=name, fetched=now, as_of=int(d.pop("as_of", now)), expires=now + 600, empty=empty, data=d, new_thing=1)
        self.states[name] = {k: e[k] for k in ("fetched", "expires", "empty")}
        for path, value in ((f"feeds/{name}.json", e), ("status.json", dict(feeds=self.states))):
            with open(os.path.join(self.folder, path), "w") as f:
                json.dump(value, f)


class Scenes(WithFolder):
    def test_all_draw_with_made_up_data(self):
        for name, kind in part(show.SCENES.items()):
            with self.subTest(name):
                s = kind(sample=True)
                self.assertGreater(s.frames, 0)
                for i in {0, s.frames // 2, s.frames - 1}:
                    f = s.frame(i)
                    self.assertEqual((f.shape, f.dtype), ((H, W), np.dtype(bool)))

    def test_all_draw_with_no_data_at_all(self):
        for name, kind in part(show.SCENES.items()):
            with self.subTest(name):
                try:
                    kind().frame(0)
                except feeds.Nothing:                       # which is fine, for one that said so
                    self.assertTrue(getattr(kind, "needs", ()) or getattr(kind, "any_of", ()) or getattr(kind, "uses", ()))

    def test_all_draw_from_the_folder(self):
        for name in samples.ALL:
            self.put(name)
        for name in show.SCENES.keys() - {"radar"}:         # there are no made-up radar pictures
            with self.subTest(name):
                show.SCENES[name]().frame(0)
        self.assertTrue(feeds.traffic()["live"])


    def test_everything_on_the_desktop_opens_a_scene(self):
        icons = {name for name, *_ in macui.ICONS} - {"disk", "trash"} - set(macui.FOLDERS)
        self.assertEqual(icons, set(show.SCENES))
        for name, kind in show.SCENES.items():
            for feed in (*getattr(kind, "uses", ()), *getattr(kind, "needs", ()), *getattr(kind, "any_of", ())):
                self.assertIn(feed, {*samples.ALL, "radar_newyork", "radar_japan", "radar_us"}, name)

    def test_everything_has_a_place(self):
        names = [n for n, *_ in macui.ICONS]
        self.assertEqual(len(names), len(set(names)))        # and only one
        groups = show.grouped(list(show.SCENES))
        self.assertEqual([f for f, _ in groups], ["Desktop", *macui.FOLDERS])
        self.assertEqual(sum(len(inside) for _, inside in groups), len(show.SCENES))
        for folder, inside in groups:
            self.assertLessEqual(len(inside), 12, folder)    # that's all the list has room for
            if folder != "Desktop":
                self.assertEqual(inside, [n for n, *_ in macui.FOLDERS[folder]])                  # in the same order
        boxes = [macui.icon_box(n) for column in macui.COLUMNS for n, *_ in column]
        self.assertEqual(len(boxes), len(set(boxes)))
        self.assertTrue(all(x > 0 and y + 47 <= H for x, y, _, _ in boxes))

    def test_ways_in_and_out(self):
        """Between two in a folder, into another folder, out to the desktop, and back in."""
        made = {name: show.SCENES[name](sample=True) for name in ("iss", "dsn", "news", "moon", "stereo")}
        for a, b in (("iss", "dsn"), ("dsn", "news"), ("news", "moon"), ("moon", "stereo"), ("stereo", "news")):
            with self.subTest(f"{a} to {b}"):
                n = 0
                for f in transitions.change(made[a], made[a].frame(5), made[b], made[b].frame(0)):
                    self.assertEqual((f.shape, f.dtype), ((H, W), np.dtype(bool)))
                    n += 1 / transitions.FPS
                self.assertLess(n, 12)

    def test_every_way_in_and_out(self):
        for name, kind in part(show.SCENES.items()):
            with self.subTest(name):
                s = kind(sample=True)
                self.assertTrue(s.box or s.title)
                for f in (*transitions.opening(s, s.frame(0)), *transitions.closing(s, s.frame(5))):
                    self.assertEqual((f.shape, f.dtype), ((H, W), np.dtype(bool)))

    def test_the_scope_is_only_airliners_near_an_airport(self):
        atc = show.SCENES["atc"](sample=True)
        self.assertTrue(atc.close)
        for v in (*atc.close, *atc.region):
            self.assertTrue(all(p["alt"] < 10000 and not p["vfr"] for p in v.planes))
        d = samples.traffic()
        for p in d["planes"]:
            p["alt"] = p["altitude_ft"] = 35000
        with mock.patch("samples.traffic", return_value=d):
            high = show.SCENES["atc"](sample=True)
        self.assertGreater(high.stops(), 1)                  # late at night, those will do

    def test_horoscope_goes_on_from_last_time(self):
        for name in ("horoscope",):
            kind = show.SCENES[name]
            with self.subTest(name), mock.patch.object(kind, "first", -3):           # as if nobody had seen it yet: other tests have
                s = kind(sample=True)
                s.begin()
                self.assertEqual(kind.first, 0)
                s.begin()
                self.assertEqual((kind.first, kind(sample=True).first), (3, 3))     # new data doesn't start it over

    def test_a_couple_with_birthdays(self):
        d = samples.ALL["zodiac"]()
        self.put("zodiac", dict(d, people=[dict(bodies=d["bodies"]), dict(bodies=[dict(b, longitude_deg=(b["longitude_deg"] + 120) % 360) for b in d["bodies"]])]))
        real, made_up = show.SCENES["chart"](), show.SCENES["chart"](sample=True)
        self.assertEqual(made_up.couple, ("virgo", "capricorn"))
        self.assertEqual(real.couple, ("capricorn", "capricorn"))
        self.assertGreaterEqual(len(real.ties), 10)
        self.assertEqual(real.frame(real.frames - 5).shape, (H, W))

    def test_the_arena_replays_real_plays(self):
        s = show.SCENES["sports"](sample=True)
        games = [a for a in s.arenas if a]
        self.assertEqual({a.sport for a in games}, {"basketball", "baseball", "football"})
        for a in games:
            with self.subTest(a.sport):
                self.assertTrue(a.plays)
                for i in range(0, a.frames, 7):
                    self.assertEqual(a.frame(i).shape, (H, W))
        d = samples.ALL["sports"]()
        for g in d["games"]:                                # it's only just begun: no plays, no score by quarter
            g["watch"] = g["watch"] and dict(g["watch"], plays=[], big=[], shots=[], lines={}, chance=None)
        self.put("sports", d)
        self.assertEqual(show.SCENES["sports"]().arenas, [None] * 4)

    def test_a_game_to_come(self):
        noon = dt.datetime(2026, 12, 24, 12)
        self.assertEqual([matchup.day(noon + dt.timedelta(n), noon) for n in (0, 1, 2)], ["Today, 12:00 PM", "Tomorrow, 12:00 PM", "Saturday, 12:00 PM"])
        side = lambda name, home, **k: dict(code="X", name=name, home=home, **k)
        for sport in matchup.SPORTS:
            for home in (True, False):                      # one of them from before the data had cities
                m = matchup.Matchup(dict(sport=sport, time=time.time(), us=side("Timberwolves", home), them=side("Diamondbacks", not home, city="Golden State")))
                for t in (0, .3, .8, 5):
                    self.assertEqual(m.frame(t).shape, (H, W))

    def test_keys_pick_an_app_and_go_through_whats_in_it(self):
        s = show.Show(["alert", "atc", "calendar", "moon"], sample=True)
        self.assertTrue(wait(s, lambda: not s.change))
        self.assertEqual(show.grouped(s.names), [("Desktop", ["alert"]), ("Reading", ["calendar"]), ("Space", ["moon"]), ("Control Room", ["atc"])])
        where = lambda: (s.list["groups"][s.list["folder"]][0], s.list["at"])
        s.key("pagedown")                                    # the first touch only brings it up, at what's on
        self.assertGreater((s.tick()[0] ^ s.shown).sum(), 5000)                    # it's over the picture
        self.assertEqual(where(), ("Desktop", 0))
        seen = []
        for _ in range(4):
            s.key("pagedown"); seen.append(where())
        self.assertEqual(seen, [("Reading", 0), ("Space", 0), ("Control Room", 0), ("Desktop", 0)])               # all the way through, and round
        s.key("pageup")
        self.assertEqual(where(), ("Control Room", 0))       # back to the end of the folder before
        s.key("pageup"); s.key("pageup")
        self.assertEqual(where(), ("Reading", 0))
        s.key("up")
        self.assertIsNone(s.list)
        self.assertTrue(wait(s, lambda: s.scene.name == "calendar" and not s.change))
        for name in ("calendar", "atc", "alert"):
            with self.subTest(name):
                if s.scene.name != name:
                    s.go_to(name)
                    self.assertTrue(wait(s, lambda: s.scene.name == name and not s.change))
                s.key("right"); first, many = s.wheel["n"], s.scene.stops()
                self.assertGreater(many, 1)
                s.wheel["moved"] -= 1; one = s.tick()[0]         # not long enough to open
                s.key("right")
                self.assertEqual(s.wheel["n"], (first + 1) % many)
                s.wheel["moved"] -= 1
                self.assertTrue((s.tick()[0] ^ one).any())
                s.key("left"); s.key("left")
                self.assertEqual(s.wheel["n"], (first - 1) % many)
                s.key("down"); s.tick()                      # its window on the way
                s.wheel["moved"] -= 5; opened = s.tick()[0]
                s.key("down"); s.wheel["moved"] -= 5
                self.assertGreater((s.tick()[0] ^ opened).sum(), 3000)
                s.start -= 1000                              # it doesn't move on while someone's here
                s.tick(); s.tick()
                self.assertTrue(s.wheel and not s.change)
                for n in range(many):
                    for age in (0, .2, 5):
                        self.assertEqual(s.scene.pick(n, True, 90, age).shape, (H, W))
        s.wheel["when"] -= show.HANDS + 1
        s.tick()
        self.assertIsNone(s.wheel)

    def test_every_page_by_wheel(self):
        """Everything that can be picked draws, on its way and open, and no two in a row are alike."""
        for name, kind in part(show.SCENES.items()):
            if name in ("alert", "atc", "calendar", "radar") or not hasattr(kind, "pick"):
                continue
            with self.subTest(name):
                s = kind(sample=True)
                self.assertGreater(s.stops(), name != "comfort")     # that has the one page
                if hasattr(s, "first_stop"):
                    self.assertIn(s.first_stop(s.frames - 1), range(s.stops()))
                last = None
                for n in range(s.stops()):
                    for opened in (False,) if getattr(kind, "flat", False) else (False, True):
                        for age in (0, .2, 9):
                            f = s.pick(n, opened, 90, age)
                            self.assertEqual((f.shape, f.dtype), ((H, W), np.dtype(bool)))
                        if not opened:
                            answer = name == "planetarium" and s.cards[n][0] == "answer"          # the question comes to look like it
                            self.assertTrue(last is None or answer or (f ^ last).any(), n)
                            last = f

    def test_pages_go_on_from_the_one_thats_up(self):
        s = show.Show(["numbers", "horoscope"], sample=True)
        self.assertTrue(wait(s, lambda: not s.change))
        s.go_to("horoscope")
        self.assertTrue(wait(s, lambda: s.scene.name == "horoscope" and not s.change))
        here = s._first_stop()
        s.key("right")
        self.assertEqual(s.wheel["n"], (here + 1) % 12)
        s.key("down")
        self.assertTrue(s.wheel["open"])                     # all of what it says
        s.key("down")
        s.scene.flat = True                                  # one with nothing more to show
        s.key("down")
        self.assertEqual((s.note[0], s.wheel["open"]), ("That\u2019s all there is", False))

    def test_an_airplanes_window_closes_itself(self):
        s = show.Show(["atc", "moon"], sample=True)
        s.go_to("atc")
        self.assertTrue(wait(s, lambda: s.scene.name == "atc" and not s.change))
        s.key("down")
        self.assertTrue(s.wheel["open"])
        s.wheel["when"] -= s.scene.open_for + 1
        s.tick()
        self.assertFalse(s.wheel["open"])                   # still picked, for a little while
        s.wheel["when"] -= 7
        s.tick()
        self.assertIsNone(s.wheel)

    def test_the_wheel_opens_what_it_rests_on(self):
        s = show.Show(["atc", "inspections", "wikipedia", "museum", "calendar", "alert"], sample=True)
        for name in s.names:
            with self.subTest(name):
                if s.scene.name != name:
                    s.go_to(name)
                self.assertTrue(wait(s, lambda: s.scene.name == name and not s.change))
                settle = getattr(s.scene, "settle", show.SETTLE)
                s.key("right"); s.tick()
                self.assertFalse(s.wheel["open"])
                s.wheel["moved"] -= settle or 20; s.tick()
                self.assertEqual(s.wheel["open"], settle is not None)
                if settle is None:
                    continue
                s.key("right")                              # a story starts over, and a window stays open
                self.assertEqual(s.wheel["open"], not getattr(s.scene, "story", False))
                if not s.wheel["open"]:
                    s.key("down")                           # no need to wait
                    self.assertTrue(s.wheel["open"])
                s.key("down"); s.wheel["moved"] -= 20; s.tick()
                self.assertFalse(s.wheel["open"])           # closed by hand, it stays closed

    def test_a_warning_about_the_jets(self):
        now = int(time.time())
        warn = lambda age: dict(latest=dict(time=now - age, title="emergency level 5!", words="1,924 airborne (+335 above expected)", link=""))
        self.put("flying"); self.put("early_warning", warn(9000))
        self.assertFalse([b for b in emergencies() if b[5].get("kind") == "jets"])                # old news
        self.assertRaises(feeds.Nothing, alert.Alert)
        self.put("early_warning", warn(5))                   # not ten minutes: that was yesterday, just after midnight
        found, = emergencies()
        self.assertIn("1,924", found[2])
        s = alert.Alert()
        self.assertEqual(s.pick(0, False, 9, 5).shape, (H, W))
        self.assertTrue((alert.show_trouble("jets", 330, 86, 5, s.flying) ^ alert.show_trouble("plane", 330, 86, 5)).any())
        alert.show_trouble("jets", 330, 86, 5)               # and without our own counts
        self.put("early_warning", warn(9000))                # our own count can say so, too
        made_up = samples.flying()
        self.put("flying", dict(made_up, business=dict(made_up["business"], now=2031, over=687, level=5)))
        mine, = emergencies()
        self.assertIn("2,031 business jets are in the air worldwide, 687 more", mine[2])
        self.assertEqual(mine[0], found[0])                  # one alert a day for the jets, whoever says it

    def test_a_click_on_the_board_shows_whats_wrong(self):
        s = show.SCENES["departures"](sample=True)
        self.assertEqual((s.boards, len(s.signs), s.stops()), (2, 3, 5))               # two notices, and the lines elsewhere
        self.assertEqual(len(s.slides), 3)                  # the one that's on now comes round by itself
        self.assertEqual([s.jump(0), s.jump(1), s.jump(3)], [2, 2, 0])
        self.assertEqual([s.turn(0, 1), s.turn(1, 1), s.turn(2, -1), s.turn(4, 1)], [1, 0, 4, 2])                # the knob stays with the boards, or the signs
        self.assertTrue((s.pick(2, False, 9, 1)[:100] == s.pick(2, False, 9, 9)[:100]).all())
        self.assertFalse((s.pick(2, False, 9, 1) == s.pick(2, False, 9, 9)).all())                    # the words go up
        for alerts, others, signs in (([], ["A"], 1), ([], [], 1), (samples.service()["alerts"][:1], [], 1)):
            self.put("subway"); self.put("service", dict(alerts=alerts, others=others))
            s = show.SCENES["departures"]()
            self.assertEqual((len(s.signs), s.pick(s.stops() - 1, False, 9, 3).shape), (signs, (H, W)))
        self.put("service", dict(alerts=[dict(samples.service()["alerts"][0], title="[M14A] and [E][F] " * 40, words="", kind="", lines=["F", "M14A", "M9"])], others=[]))
        self.assertLessEqual(show.SCENES["departures"]()._long(0), 40)

    def test_deep_space_and_the_voyagers_are_one_app(self):
        s = show.SCENES["dsn"](sample=True)
        self.assertEqual(s.stops(), len(s.calls) + 3)
        self.assertIsNone(s.more(s.stops() - 1, 3))         # the ruler has nothing behind it
        self.put("deep_space_network", dict(contacts=[])); self.put("voyagers")
        s = show.SCENES["dsn"]()
        self.assertEqual((s.stops(), s.frame(0).shape), (3, (H, W)))
        self.put("voyagers", age=9999)
        with self.assertRaises(feeds.Nothing):
            show.SCENES["dsn"]()

    def test_miles_in_short(self):
        from scenes.asteroids import short
        self.assertEqual([short(m) for m in (337_412, 999_700, 1_540_000, 9_949, 12_345)], ["337K", "1.0M", "1.5M", "9.9K", "12K"])

    def test_the_great_lakes(self):
        import world
        m = world.Map((0, 0, 400, 300), -95, -70, 38, 50)
        spot = lambda lon, lat: bool(m.land[tuple(int(v) for v in m.at(lon, lat)[::-1])])
        self.assertEqual([spot(-87, 43.5), spot(-88, 47.7), spot(-85, 41), spot(-81, 42.3)], [False, False, True, False])

    def test_planes_on_the_globe_stand_out(self):
        s = show.SCENES["warroom"](sample=True)
        n = next(k for k, (_, what) in enumerate(s.pages) if isinstance(what, tuple) and what[0] == "tankers")
        def globe():
            return [s._draw(n, 4 + t, 4)[:, 240:] for t in (.1, .3)]               # crosshairs on, then off
        on, off = globe()
        self.assertGreater((on & ~off).sum(), 300)
        s.d["few"] = [dict(p, lat=30 + k, lon=-100 + k) for k in range(20) for p in s.d["few"][3:4]]
        self.assertGreater(len({s._draw(n, .1 + k * .9, 4)[:, 240:].tobytes() for k in range(4)}), 3)           # a crowd takes turns
        s.d["few"] = []
        globe()

    def test_the_war_room_opens_with_a_tank(self):
        scene = show.SCENES["warroom"](sample=True)
        now, (film, long) = scene.frame(0), scene.intro
        shots = [film(k / 14) for k in range(15)]
        self.assertEqual((len({f.tobytes() for f in shots}), long), (15, 2))
        frames = list(transitions.opening(scene, now, inside=True))
        self.assertEqual(len(frames), 9 + 60 + 15)          # the double-click, two seconds of tank, and the iris
        self.assertTrue((frames[9] == shots[0]).all() and (frames[-1] == now)[1:, 1:].all())          # the iris gets the very edge one picture later

    def test_the_war_room_with_little_to_go_on(self):
        d = samples.ALL["flying"]()
        self.put("flying", {k: v for k, v in d.items() if k not in ("few", "command", "tankers", "watchers")})
        s = show.SCENES["warroom"]()                        # no carriers, no guess, no trouble
        self.assertEqual(s.stops(), 5)
        d["military"].update(quiet=5)
        self.put("flying", d); self.put("carriers")
        self.put("defcon", dict(level=1, updated=None, why=None, headlines=[]))
        spot = lambda place, title: dict(place=place, lat=0, lon=179, title=title, words="", paper="Kyiv Independent", time=time.time() - 60)
        self.put("flashpoints", dict(spots=[spot("South China Sea", "Something went on for a very long time. " * 12), spot("Cuba", "")]))
        s = show.SCENES["warroom"]()
        self.assertEqual(s.stops(), 9)
        for n in range(s.stops()):
            for age in (0, .3, 2, 7.9):
                self.assertEqual(s.pick(n, False, 9, age).shape, (H, W))
        self.assertEqual(s.first_stop(s.frames - 1), 8)
        self.assertEqual([what["place"] for draw, what in s.pages if draw == s._spot], ["South China Sea"])            # one with nothing to say stays off

    def test_the_globe_hides_its_far_side(self):
        g = vector.Globe(-74, 40, 100, 256, 171)
        x, y, seen = g.at(-74, 40)
        self.assertTrue(seen and abs(x - 256) < 1 and abs(y - 171) < 1)
        self.assertFalse(g.at(106, -40)[2])
        self.assertLess(g.at(-74, 60)[1], y)                 # north is up, and east is right
        self.assertGreater(g.at(-50, 40)[0], x)

    def test_jets_before_theres_a_level(self):
        d = samples.ALL["flying"]()
        for kind in ("business", "military", "unlisted"):
            d[kind].update(usual=None, over=None, level=None, record=None)
            d["hours"][kind] = [None] * 300 + d["hours"][kind][300:]
            d["hours"][kind + "_usual"] = [None] * 336
        self.put("flying", dict(d, places=[]))
        s = show.SCENES["apocalypse"]()
        for n in range(5):
            for age in (0, 1, 5):
                self.assertEqual(s.pick(n, False, 9, age).shape, (H, W))

    def test_warning_is_an_application(self):
        s = show.SCENES["apocalypse"](sample=True)
        pages = [s.pick(n, False, 9, 7) for n in range(5)]
        for f in pages:                                     # the menus and the palette's title, wherever you are
            self.assertTrue((f[:42, :120] == pages[0][:42, :120]).all())
        self.assertEqual(len({f[43:330, 10:114].tobytes() for f in pages}), 5)           # with a different tool picked
        for n in (1, 2, 3, 4):                              # and they really scroll
            bars = [s.pick(n, False, 9, t)[322:334] for t in (0, 2.5, 7.9)]
            self.assertEqual(len({b.tobytes() for b in bars}), 3)
        self.assertTrue((s.pick(1, False, 9, 4.2) == s.pick(1, False, 9, 6.2)).all())    # up to now, and there it stays

    def test_the_cockpit_printer(self):
        said = [cockpit.said(m) for m in samples.messages()]
        self.assertEqual(said[1:3], ["Controller: climb to and maintain 31,000 feet.", "Pilot types: \u201cHOW IS THE RIDE AT FL310\u201d"])
        self.assertEqual(said[3], "Wind 185 mph at 31,000 feet. 51\u00b0 below zero.")
        self.assertEqual(cockpit.said(dict(kind="light", level="status", text="R OIL LEVEL LO")), "Status light: right oil level low.")
        self.assertIsNone(cockpit.said(dict(kind="something new")))
        many = cockpit.pick([dict(time=n, kind=k) for n, k in enumerate(["wind"] * 9 + ["chat"] * 4 + ["something new"])])
        self.assertEqual([m["time"] for m in many], [8, 11, 12])
        atc = show.SCENES["atc"](sample=True)
        atc.stops()
        n = next(k for k, p in enumerate(atc.hand.planes) if p["name"] == "DAL2140")
        private = (n + 1) % len(atc.hand.planes)
        atc.hand.planes[private]["name"] = "N5382F"
        before = atc.pick(n, True, 2, 2)
        self.assertFalse(atc.printers)                      # turning past one doesn't ask
        atc.pick(n, True, 3.1, 3)
        atc.printers[atc.hand.planes[n]["id"]].job.join(5)
        atc.pick(n, True, 3.2, 3)
        out = atc.pick(n, True, 12, 12)
        self.assertGreater(out[200:, 274:500].mean(), .7)    # paper
        self.assertTrue((out[20:300, 14:240] ^ before[20:300, 14:240]).mean() < .05)          # and the details are still there
        self.assertGreater(atc.open_for, 15)
        atc.pick(private, True, 13, 1)
        atc.pick(private, True, 20, 8)
        self.assertEqual((list(atc.printers), atc.open_for), ([atc.hand.planes[n]["id"]], 15))
        with mock.patch("feeds.samples.messages", return_value=[dict(kind="wind", time=5)]):
            broken = cockpit.Printer("a44212", "UAL1", True)
            broken.job.join(5)
        self.assertIsNone(broken.paper)

    def test_planes_are_picked_from_the_scope_thats_up(self):
        s = show.Show(["atc", "numbers"], sample=True)
        s.change, a = None, s.scene
        at, look, stay = a.legs[0]
        begins = at + look + transitions.STEPS                # near LaGuardia
        from scenes import atc
        talking = at + look + atc.ZOOM + atc.COUNT + 20       # about the first plane there
        s.i = 40
        s.key("right")
        self.assertEqual((a.hand.mile, a.hand.title), (atc.MILE, "New York"))
        self.assertGreater(a.stops(), len(a.close[0].planes))
        for frame, key in ((begins, "right"), (talking, "down"), (talking, "right")):
            s.wheel, s.i = None, frame
            s.key(key)
            here = a.hand.planes
            self.assertEqual((a.hand.mile, a.hand.title), (a.close[0].mile, "LaGuardia"))
            self.assertTrue(set(map(id, here)) <= set(map(id, a.close[0].planes)))
            if frame == talking:                            # a click opens that one, a turn goes past it
                k = next(k for k, p in enumerate(here) if p is a.close[0].shown[0])
                self.assertEqual((s.wheel["n"], s.wheel["open"]), (k, True) if key == "down" else ((k + 1) % len(here), False))
            self.assertEqual(a.pick(s.wheel["n"], s.wheel["open"], 4, 4).shape, (H, W))
        was = a.hand
        long = tour.plan(a, tour.LONG, a.seconds)[0]          # the long tour still has its own
        extra = next(k for k in range(0, long.frames, 15) if long.frame_of(k) is None)
        long.frame(extra + 30)
        self.assertIsNot(a.hand, was)
        s.wheel, s.tour, s.i = None, long, extra + 30
        s.key("down")
        self.assertEqual((a.hand.title, s.wheel["n"]), ("New York", long.first_stop(extra)))
        s.wheel, s.i = None, long.frames - 1
        s.key("left")
        self.assertIsNotNone(s.wheel)

    def test_the_antenna_goes_round(self):
        import antenna
        self.assertGreater(len({antenna.ping(k / 20).tobytes() for k in range(21)}), 18)

    def test_which_signs_to_show(self):
        with mock.patch.dict(prefs.KEPT, clear=True):
            kind = show.SCENES["horoscope"]
            with mock.patch.object(kind, "first", 6):
                s = kind(sample=True)
                self.assertEqual(s.stops(), 12)
                for r in s.settings():
                    prefs.put("horoscope", r.key, r.key in ("leo", "virgo"))
                s.chosen()
                self.assertEqual((s.signs, s._round(), s.seconds, kind.first), (["virgo", "leo"], ["leo", "virgo"], 40, 0))
                for time in tour.TIMES:
                    s.frame(0) if time == tour.MEDIUM else tour.plan(s, time, s.seconds)[0].frame(5)
                self.assertEqual([s.first_stop(0), s.first_stop(20 * s.fps)], [1, 0])

    def test_grand_theft_auto_in_1987(self):
        import miami
        from scenes import gta
        with mock.patch.dict(prefs.KEPT, clear=True):
            s = gta.Gta()
            for i in range(0, 50 * 30):                     # by itself, it gets somewhere
                s.frame(i)
            self.assertGreater(s.game.score, 0)
            s.hands_on(True)
            g = s.game
            self.assertEqual(g.mode, "title")
            other = gta.Game()
            for _ in range(int(gta.LOAD * 30) + 2):         # it's loaded, if nobody skips it
                other.step(1 / 30)
            self.assertEqual(other.mode, "quiz")
            s.pressed()                                     # but they can
            self.assertEqual((g.mode, len(g.menu["rows"])), ("quiz", 3))
            s.pressed(); s.pressed()                        # any answer will do
            self.assertEqual((g.mode, g.menu, g.says), ("walk", None, None))
            before = g.x
            s.turned(1); s.turned(1)
            for _ in range(40):
                g.step(1 / 30)
            self.assertAlmostEqual(g.x, before + 2 * gta.CLICK, delta=1)
            s.pressed()
            g.menu["at"] = 0
            s.pressed()                                     # steal the car
            for _ in range(200):
                g.step(1 / 30)
            self.assertIn("grand", g.says["words"])
            s.pressed(); s.pressed()
            d = g.drive
            d.cars.clear()
            self.assertEqual((g.mode, d.gear), ("drive", 0))
            s.pressed()                                     # gas
            self.assertEqual(d.gear, 1)
            for _ in range(30):
                g.step(1 / 30)
            self.assertGreater(d.speed(), 40)
            s.pressed()                                     # and off
            self.assertEqual(d.gear, 0)
            s.pressed()                                     # twice is back
            self.assertEqual(d.gear, 2)
            for _ in range(60):
                g.step(1 / 30)
            self.assertLess(d.vx * np.cos(d.a) + d.vy * np.sin(d.a), -20)
            a = d.a
            s.turned(-1)
            self.assertAlmostEqual(d.a, a - gta.STEER)
            d.x, d.y, d.vx, d.vy = miami.SEA + 20, 300, 0, 0
            g.step(1 / 30)
            self.assertEqual(g.big[0], "SOGGY")
            self.assertTrue(g.draw().any())
            gta.Gta.touched -= gta.AWAY + 1                 # they've gone for a snack
            s.frame(0)
            self.assertIsNotNone(s.pilot)
            s.turned(1)
            self.assertIsNone(s.pilot)
            s.begin(); s.hands_on(False)
            s.hands_on(True)                                # it's always a new game, from the first disk
            self.assertIsNot(s.game, g)
            self.assertEqual((s.game.mode, s.game.score), ("title", 0))
            g = s.game
            g.room, g.mode, g.tall, g.x = "lounge", "walk", True, 60.
            self.assertEqual(len(g.things()), len(gta.THINGS["lounge"]) + 1)      # he's here
            g.going, g.target = ("lounge", 3), 146.
            for _ in range(90):
                g.step(1 / 30)
            move, score = g.dance["move"], g.score
            g.turn(1)
            self.assertEqual((g.dance["move"], g.score), ((move + 1) % miami.MOVES, score + 1))
            self.assertTrue(g.draw().any())
            g.press()
            self.assertTrue(g.says and not g.dance)
            kinds = {t[5]: (room, n) for room, things in gta.THINGS.items() for n, t in enumerate(things) if t[5] in gta.ENDS}
            self.assertEqual(set(kinds), {"five", "candy", "bag", "fight"})
            for what, (room, n) in kinds.items():           # crime doesn't pay
                g = gta.Game(room, False)
                g.mode, had, fled, drove = "walk", g.cash, False, False
                g.going, g.target = (room, n), float(gta.THINGS[room][n][1])
                pilot = gta.autopilot(g)
                for _ in range(30 * 100):
                    next(pilot)
                    g.step(1 / 30)
                    fled, drove = fled or bool(g.flee) and g.mode == "walk", drove or g.mode == "drive"
                    if g.mode == "booked":
                        break
                self.assertEqual((g.mode, g.end, fled, drove), ("booked", what, True, True))
                self.assertTrue(g.draw().any())
                g.press()                                   # what they get for it
                self.assertLessEqual(g.cash, had)
                g.press()                                   # that's the end, so it starts again
                self.assertEqual((g.mode, g.score, g.flee), ("title", 0, None))
            for n, what in enumerate(("vacuum", "paint", "workout")):                    # the house, and what there is to do in it
                g = gta.Game("house", False)
                g.mode, g.going, g.target = "walk", ("house", n), float(gta.THINGS["house"][n][1])
                pilot, g.x = gta.autopilot(g), g.target
                g.step(1 / 30)
                self.assertEqual(g.chore["what"], what)
                self.assertTrue(g.draw().any())
                for k in range(30 * 40):
                    next(pilot)
                    g.step(1 / 30)
                    if g.says:
                        break
                self.assertEqual((g.chore, g.score, g.coats), (None, 20, int(what == "paint")), what)
                self.assertGreater(k, 30 * 2)
            d = gta.Drive(("", gta.AWAYS[:3], 0, 0, "beach"), 1, loot="bag")             # somebody who's never caught runs out of gas
            d.alone, d.t = False, gta.TANK - 1.
            d.step(1 / 30)
            self.assertIsNone(d.dead)
            for _ in range(45):
                d.step(1 / 30)
            self.assertTrue(d.dead)
            self.assertEqual(d.pop[0], "Out of gas!")
            g = gta.Game("mart", False)                     # standing there with it doesn't work, either
            g.mode = "walk"
            g._hold("candy", 0)
            for _ in range(30 * 9):
                g.step(1 / 30)
            self.assertEqual(g.mode, "booked")
            d = gta.Drive(gta.JOBS[0], 1)                   # they hit something
            d.cars.clear(); d.walkers.clear(); d.things.clear()
            d.t = 9.
            d.wanted()
            for _ in range(30 * 8):                         # and just sit there
                if d.step(1 / 30):
                    break
            self.assertEqual(d.step(1 / 30), "caught")
            d.x, d.y = miami.garage(*miami.SPRAYS[0])       # a coat of paint, and they've never seen that car
            self.assertTrue(miami.clear((d.x, d.y), (d.x, d.y + 40)))
            for _ in range(70):
                d.step(1 / 30)
            self.assertEqual((d.stars, d.sprays, d.owed), (0, 1, 10))
            self.assertNotEqual(d.paint, 1.)
            g = gta.Game("beach", False)                    # she carries it all over town
            g.mode, g.going, g.target, g.x = "walk", ("beach", 1), 70., 70.
            g.step(1 / 30)
            self.assertEqual(g.flamingos, 1)
            g.press()
            self.assertTrue(g.draw().any())
            for room, things in gta.THINGS.items():         # it all fits, whoever's playing
                for label, _, said, _, _, _ in things:
                    self.assertLess(miami.text(label.format(me="Jason", you="Lucia"), gta.SAY).shape[1], 420)
                    for words in said:
                        self.assertLessEqual(len(miami.rows(words.format(me="Jason", you="Lucia"), gta.SAY, 440)), 4, words)
            for job in gta.JOBS:
                self.assertLessEqual(len(miami.rows("The job: " + job[0].format(me="Jason", you="Lucia"), gta.SAY, 440)), 4)
                self.assertEqual(len(job[1]), 1)            # one place, and it's done
                self.assertLessEqual(len(miami.rows(job[1][0][2], gta.SAY, 440)), 4)
                for start in range(5):                      # the way there never goes through a building
                    d = gta.Drive(job, start)
                    for d.leg in range(len(job[1])):
                        d._aim()
                        way = d.route()
                        self.assertLess(math.dist(way[-1], d.goal), gta.NEAR)
                        for p, q in zip(way, way[1:]):
                            self.assertTrue((abs(p[0] - q[0]) < 1 or abs(p[1] - q[1]) < 1) and miami.clear(p, q), (job[1], way))
                        d.x, d.y = way[-1]
                        d.a = math.atan2(way[-1][1] - way[-2][1], way[-1][0] - way[-2][0])

    def test_views_of_and_from_space(self):
        from scenes import spaceview
        kind = show.SCENES["spaceview"]
        with mock.patch.dict(prefs.KEPT, clear=True), mock.patch.object(kind, "deck", []), mock.patch.object(kind, "films", []):
            s = kind(sample=True)
            self.assertEqual(["frames" in x for x in s.every], [False, True, False, True, False])
            film = next(n for n, x in enumerate(s.every) if x.get("key") == "americas")
            self.assertFalse((s.pick(film, False, 0, 0) == s.pick(film, False, .3, .3)).all())        # an hour later
            self.assertTrue((s.pick(film, False, 3, 3) == s.pick(film, False, 9, 9)).all())           # it stops at now
            still = next(n for n, x in enumerate(s.every) if x.get("id") == "PIA17172")
            coming = s.pick(still, False, 1, 1)
            self.assertTrue(coming[:130].any() and not coming[160:290].any())                         # a line at a time
            for keep, has in (("earth", {True}), ("deep", {False})):
                prefs.KEPT.clear()
                prefs.put("spaceview", "deep" if keep == "earth" else "earth", False)
                s.chosen()
                self.assertEqual({"frames" in x for x in s.every}, has)
            deal = [{"id": n} for n in range(7)]
            deck = []
            self.assertEqual(sorted(x["id"] for _ in range(7) for x in kind._deal(deck, deal, "id", 1)), list(range(7)))      # nobody twice
        self.assertTrue(set(spaceview.ABOUT) >= {"americas", "home"})
        self.assertEqual(spaceview._film.__wrapped__(("sample/saturn.jpg", "sample/saturn.jpg"))[1], [0, 1])

    def test_countdowns_to_every_holiday(self):
        import printshop
        from scenes import countdown
        self.assertEqual(set(printshop.PICTURES) - set(printshop.CAKES), set(countdown.HOLIDAYS))
        self.assertLessEqual({*countdown.WISHES, *countdown.SOLEMN, *countdown.LAST}, set(countdown.HOLIDAYS))
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "bs-data-service", "feeds", "calendar.py"), encoding="utf-8") as f:
            there = f.read()
        for name in countdown.HOLIDAYS:                     # the data service calls them the same
            self.assertIn('"' + name.replace("\u2019", "\\u2019") + '"', there)
        kind = show.SCENES["countdown"]
        with mock.patch.dict(prefs.KEPT, clear=True):
            s = kind(sample=True)
            self.assertEqual((s.stops(), len(s.lasts), {n: s.at(i)[0] for n, i in ((0, 0), (2, s.frames - 1))}), (40, countdown.SHOWN, {0: 0, 2: 2}))
            for n in range(s.stops()):
                self.assertFalse((s.pick(n, False, 1, 1) == s.pick(n, True, 1, 1)).all())
            prefs.put("countdown", "US", False)
            s.chosen()
            self.assertEqual({c["country"] for c in s.coming}, {"JP", "HOME"})
            late = s.coming[0]
            on, after = (kind(sample=True, when=dt.datetime.fromtimestamp(late["time"] + k)) for k in (3600, 90000))
            self.assertEqual(({c["name"] for c in on.coming}, after.coming[0]["name"] != late["name"]), ({late["name"]}, True))     # it's up all day, alone, and then it's the next one's turn
            prefs.put("countdown", "US", True)
            days = {c["name"]: c["time"] for c in kind(sample=True).coming}
            for name in days:                               # nothing's counted on the day. It's a party
                with mock.patch.object(countdown, "clock", side_effect=AssertionError):
                    s = kind(sample=True, when=dt.datetime.fromtimestamp(days[name] + 36000))
                    self.assertEqual({c["name"] for c in s.coming}, {name})
                    self.assertTrue(all(s.pick(n, False, 2, 2).any() for n in range(s.stops())))
            for n, how in enumerate(countdown.PARTIES):
                self.assertTrue(kind(sample=True)._party(s.coming[0], how, n).any())
            for name in list(days)[:-1]:                    # and the day before, the last two are the only ones
                s = kind(sample=True, when=dt.datetime.fromtimestamp(days[name] - 3600))
                self.assertEqual(len(s.coming) == 1, name in countdown.LAST, name)
        self.assertEqual([countdown.left_until(x, 0) for x in (90061, -5)], [(1, 1, 1, 1), (0, 0, 0, 0)])

    def test_either_zodiac(self):
        from scenes import horoscope
        kind = show.SCENES["horoscope"]
        self.assertEqual(set(horoscope.SIDEREAL), set(horoscope.SIGNS))
        with mock.patch.dict(prefs.KEPT, clear=True), mock.patch.object(kind, "first", 0):
            s = kind(sample=True)
            usual, says = s.frame(100), s.frame(12 * s.fps)
            prefs.put("horoscope", "zodiac", "Sidereal")
            s.chosen()
            changed = np.argwhere(usual ^ s.frame(100))
            self.assertGreater(changed[:, 0].min(), 296)    # only the dates, in their corner
            self.assertGreater(changed[:, 1].min(), 300)
            self.assertTrue((says == s.frame(12 * s.fps)).all())
            f = macui.settings(s.frame(100), "horoscope", "Horoscope", s.settings(), 0)
            self.assertTrue(f[60:300, 500].any() and f[100:300, 494:499].all())            # and all the signs fit in the box

    def test_signs_turn_into_each_other(self):
        import mystic
        for way in mystic.WAYS:
            with self.subTest(way):
                a, b = np.zeros((H, W), bool), np.ones((H, W), bool)
                self.assertTrue(mystic._field(way).min() == 0 and mystic._field(way).max() == 1)
                self.assertGreater(b.sum(), mystic.change(a, b, .5, way).sum())
                self.assertGreater(mystic.change(a, b, .7, way).sum(), mystic.change(a, b, .3, way).sum())
                self.assertTrue(mystic.change(a, b, .9999, way).all())
        kind = show.SCENES["horoscope"]
        fresh = mock.patch.object(kind, "first", -3)        # as if nobody had seen it yet: other tests have
        fresh.start()
        self.addCleanup(fresh.stop)
        s = kind(sample=True)
        s.begin()
        each = s.fps * 20
        self.assertTrue((s.frame(0) == s._draw(s.on, 0)).all())                              # not the first one: there's the curtain
        s.frame(each - 1)
        self.assertFalse((s.frame(each + 8) == s._draw(s.on, 8 / s.fps)).all())
        self.assertTrue((s.frame(each + 40) == s._draw(s.on, 40 / s.fps)).all())
        words = s._says(s.on)                               # and its stars into its words, another way
        came, half = s.turning[1], s.frame(each + 8 * s.fps + 11)
        self.assertFalse((half == words).all() or (half == s._stars(s.on, 8.55)).all())
        with mock.patch("mystic.change", side_effect=mystic.change) as change:
            s.frame(each + 8 * s.fps + 12)
        self.assertNotEqual(change.call_args[0][3], came)
        self.assertTrue((s.frame(each + 10 * s.fps) == words).all())
        one = s.pick(3, False, 0, 0)                        # by the knob, too
        self.assertFalse((s.pick(4, False, .5, .5) == s._draw(s.on, .5)).all())
        self.assertTrue((s.pick(4, False, 2, 2) == s._draw(s.on, 2)).all())
        self.assertFalse((s.pick(4, False, 3.5, 3.5) == s._says(s.on)).all())
        self.assertTrue((s.pick(4, False, 4.2, 4.2) == s._says(s.on)).all())
        self.assertFalse((one == s.last).all())

    def test_play_held_down_brings_up_the_stereo(self):
        for before in ("", "power", "saver", "pageup"):
            with self.subTest(before):
                s = show.Show(["numbers", "stereo", "toasters"], sample=True)
                s.change = None
                if before:
                    s.press(before)
                s.press("play-hold")
                self.assertFalse(s.off or s.saver or s.list)
                self.assertTrue(wait(s, lambda: s.scene.name == "stereo" and not s.change))
                self.assertTrue(s.by_hand)
        s = show.Show(["numbers"], sample=True)
        s.press("play-hold")                                # there isn't one
        self.assertEqual(s.steps, 0)

    def test_the_moon_in_its_window_or_not(self):
        with mock.patch.dict(prefs.KEPT, clear=True), mock.patch.object(show.SCENES["moon"], "RARE", 1):
            m, other = show.SCENES["moon"](sample=True), show.SCENES["stereo"](sample=True)
            self.assertEqual((m.box, m.stops(), m.visit), (None, 3, None))
            m.begin()
            self.assertGreater(m.seconds, 10)
            self.assertGreater(len({m.frame(i).tobytes() for i in range(0, m.frames, 6)}), 10)          # something's going on
            self.assertTrue((m.frame(0) == m.im).all() and m.visit is None)                              # and it's over
            prefs.put("moon", "full", False)
            m.chosen()
            self.assertEqual((m.box, m.stops(), m.seconds, m.visit), (m.PLACE, 0, 8, None))
            self.assertTrue((m.frame(50) == m.window).all())
            last = list(transitions.change(other, other.frame(0), m, m.frame(0)))[-1]
            self.assertEqual(last.shape, (H, W))
            list(transitions.change(m, m.frame(0), other, other.frame(0)))

    def _whatever_happens(self, elongation, side):
        from scenes import lunacy
        import numpy as np
        m = show.SCENES["moon"](sample=True)
        m.elongation, m.side, m._stage = elongation, side, None
        stage = m.stage()
        for name, (long, draw) in part(lunacy.EGGS.items()):
            with self.subTest(name):
                seen = set()
                for t in np.arange(0, long, .9):
                    draw(stage, f := m.sky.copy(), t)
                    self.assertEqual((f.shape, f.dtype), ((H, W), bool))
                    seen.add(f.tobytes())
                self.assertGreater(len(seen), 4)            # some hold still for a while

    def test_what_can_happen_to_a_new_moon(self):
        self._whatever_happens(0, 1)

    def test_what_can_happen_to_a_waning_moon(self):
        self._whatever_happens(260, -1)

    def test_what_happens_to_the_moon_comes_from_a_shuffled_deck(self):
        from scenes import lunacy
        self.assertEqual(len(lunacy.EGGS), 57)
        self.assertEqual(set(lunacy.EGGS) - set(lunacy.in_season(7)), {"santa"})
        self.assertEqual(set(lunacy.in_season(12)), set(lunacy.EGGS))
        now = lunacy.in_season()
        many = len(now)
        with mock.patch.multiple(lunacy.Deck, cards=[], last=None):
            dealt = [lunacy.Deck.deal() for _ in range(4 * many)]
        for k in range(4):                                  # every one of them before any comes again
            self.assertEqual(set(dealt[k * many:(k + 1) * many]), set(now))
        self.assertTrue(all(a != b for a, b in zip(dealt, dealt[1:])))

    @mock.patch("scenes.moon.random.randrange", lambda *a: 1)
    def test_a_locked_moon_stirs_every_half_hour(self):
        s = show.Show(["moon", "numbers"], sample=True)
        s.change = None
        s.stirred -= 1801
        s.tick()
        self.assertIsNone(s.scene.visit)                    # not unless it's locked
        s.lock()
        s.tick()
        self.assertIsNone(s.scene.visit)                    # and then it's half an hour from there
        s.stirred -= 1790
        s.tick()
        self.assertIsNone(s.scene.visit)
        s.stirred -= 11
        s.tick()
        self.assertEqual(s.scene.visit, 0)
        self.assertLess(time.time() - s.stirred, 5)         # the next one's in another half hour
        self.assertTrue(s.locked)
        s.i = s.scene.frames - 1
        s.tick()
        self.assertIsNone(s.scene.visit)
        s.tick()
        self.assertIsNone(s.scene.visit)                    # only one

    @mock.patch("scenes.moon.random.randrange", lambda *a: 1)
    def test_a_click_on_the_moon(self):
        from scenes import lunacy
        for full in (True, False):
            with self.subTest(full=full), mock.patch.dict(prefs.KEPT, moon=dict(full=full)):
                s = show.Show(["moon", "numbers"], sample=True)
                s.change, usual = None, s.scene.im
                s._open("moon")                             # with the long tour, which it has to get out of
                s.key("down")
                first = s.scene.egg
                self.assertEqual((s.i, s.wheel, s.tour, s.note), (0, None, None, None))
                self.assertGreater(s._seconds(), lunacy.EGGS[first][0] + 10)
                s.i = 80
                self.assertTrue((s.tick()[0] ^ usual).any())
                s.key("down")                               # the next one, right away
                self.assertNotEqual(s.scene.egg, first)
                self.assertEqual(s.i, 0)
                s.i = round(lunacy.EGGS[s.scene.egg][0] * s.scene.fps)
                self.assertTrue((s.tick()[0] == usual).all())
                s.i = 80                                    # it doesn't start over, if we're locked on it
                self.assertTrue((s.tick()[0] == usual).all())
                s.key("down")
                s.key("right")                              # the facts, or in the window, nothing to pick
                self.assertEqual((bool(s.wheel), bool(s.note)), (full, not full))

    def test_a_picked_airplanes_trail_blinks(self):
        atc = show.SCENES["atc"](sample=True)
        atc.stops()
        n = next(k for k, p in enumerate(atc.hand.planes) if len(p["spots"]) == 2)
        self.assertGreater(len({atc.pick(n, False, 5, 2 + k / 10).tobytes() for k in range(12)}), 1)
        self.assertEqual([c for c, *_ in atc.hand.planes[n]["spots"]], ["LGA", "ATL"])
        on = atc.pick(n, True, 5, 5)
        self.assertGreater((on ^ atc.pick(n, False, 5, 5)).sum(), 5000)

    def test_ten_years_only_when_theres_data(self):
        self.assertEqual(show.SCENES["yen"](sample=True).stops(), 4)
        d = samples.ALL["sp500"]()
        d.pop("decade")                                     # as from an older data service
        self.put("sp500", d)
        self.assertEqual(show.SCENES["stocks"]().stops(), 3)    # and no other markets, without data

    def test_four_markets(self):
        s = show.Show(["stocks"], sample=True)
        s.change = None
        self.assertEqual((s.scene.stops(), s.scene.seconds), (21, 72))
        s.key("down")
        self.assertEqual(s.scene.all[s.wheel["n"]], (1, 0))
        s.key("right"); s.key("down")
        self.assertEqual(s.scene.all[s.wheel["n"]], (2, 1))      # the next market, over the same stretch
        s.key("down")
        self.assertEqual(s.scene.all[s.wheel["n"]], (3, 1))
        s.key("down")
        self.assertEqual(s.scene.all[s.wheel["n"]], (4, 1))      # Apple, that somebody added
        s.key("down")
        self.assertEqual((s.scene.all[s.wheel["n"]], s.wheel["open"]), ((0, 1), False))
        for _ in range(3):
            s.key("left"); s.key("down")
        self.assertEqual(s.scene.frame(s.scene.frames - 1).shape, (H, W))

    def test_the_whole_economy_in_one_app(self):
        from scenes import macro
        self.assertFalse({"inflation", "debt"} & set(show.SCENES))
        with mock.patch.object(macro.Macro, "visit", 0), mock.patch.dict(prefs.KEPT, {}, clear=True):
            s, seen = show.SCENES["macro"](sample=True), []
            kinds, things = [key for key, _ in macro.KINDS], next(n for n, p in enumerate(s.pages) if type(p).__name__ == "Things")
            self.assertEqual(list(dict.fromkeys(p.kind for p in s.pages)), kinds)
            for _ in range(4):
                self.assertEqual(list(dict.fromkeys(s.pages[n].kind for n in s.tour)), kinds)       # some of everything, each time
                self.assertTrue(55 < s.seconds < 90)
                self.assertEqual(s.first_stop(s.frames - 1), s.tour[-1])
                seen.append((tuple(s.tour), s.pages[things].first))
                for i in range(0, s.frames, 97):
                    self.assertEqual(s.frame(i).shape, (H, W))
                s.begin()
            self.assertEqual(len(set(seen)), 4)
            long = tour.plan(s, tour.LONG, s.seconds)[0]
            self.assertEqual({long.first_stop(i) for i in range(0, long.frames, 5)}, set(range(len(s.pages))))
            self.assertLessEqual(long.seconds, tour.MOST)
            for key in kinds[1:]:
                prefs.put("macro", key, False)
            s.chosen()
            self.assertEqual({p.kind for p in s.pages}, {"yields"})
            prefs.KEPT.clear()

    def test_each_part_of_the_economy_is_an_application(self):
        s = show.SCENES["macro"](sample=True)
        for p in s.pages:
            name, bars = type(p).__name__, [box for box, _ in (*p.windows, p.tool)]
            self.assertEqual(p.tool[0][0], 4, name)
            for t in (0, .3, 2, 5, p.seconds, 60):
                f = p.picture(t)
                self.assertEqual(f.shape, (H, W))
                self.assertTrue(0 <= p.at <= p.many - 1, (name, t, p.at))
                for x, y, w, _ in bars:                     # nothing's drawn over a title bar
                    self.assertTrue((f[y:y + macui.TITLE_H, x:x + w] == p.still[y:y + macui.TITLE_H, x:x + w]).all(), (name, t))
            for a, (x, y, w, h) in enumerate(bars):         # they're beside one another, all on the screen
                self.assertTrue(x + w < W and y + h < H and y > macui.MENU_H, name)
                self.assertFalse(any(x < b[0] + b[2] and b[0] < x + w and y < b[1] + b[3] and b[1] < y + h for b in bars[a + 1:]), name)
            ends = {p.picture(3, n, 5).tobytes() for n in (0, p.many - 1)}
            self.assertEqual(len(ends), 2, name)            # the slider changes something
            self.assertEqual([p.where(n) for n in (0, p.many - 1)][1], 1, name)

    def test_the_knob_moves_a_slider(self):
        from scenes import tools
        with mock.patch.dict(prefs.KEPT, {}, clear=True):
            s = show.Show(["macro"], sample=True)
            self.assertTrue(wait(s, lambda: not s.change))
            many = len(s.scene.pages)
            s.i = 0
            s.tick(); s.press("right"); s.tick()
            self.assertEqual((s.wheel["n"], s.wheel["open"]), (1, False))               # a turn goes on to the next one
            s.wheel["moved"] -= 9; s.tick()
            self.assertFalse(s.wheel["open"])               # and it doesn't take hold by itself
            s.press("down"); s.tick()
            hold = s.scene.hold
            hold.at = 3
            for key, at in (("right", 4), ("right", 5), ("left", 4)):
                s.press(key); s.tick()
                self.assertEqual((s.wheel["n"], s.scene.hold.at), (1, at))
            for _ in range(9):
                s.press("left")
            self.assertEqual((s.wheel["n"], hold.at), (1, 0))                           # it stops at the end
            s.press("down"); s.tick()
            self.assertEqual((s.wheel["open"], s.scene.hold, s.reading), (False, None, None))
            s.press("right"); s.tick()
            self.assertEqual(s.wheel["n"], 2 % many)
        app = mock.Mock(many=100, at=50.)
        with mock.patch("time.time", return_value=1000.) as now:
            hold = tools.Hold(0, app)
            for wait_, at in ((1, 51), (.05, 56), (.05, 61), (.5, 62)):                 # quick turns go further
                now.return_value += wait_
                hold.turn(1)
                self.assertEqual(hold.at, at)

    def test_the_economy_with_only_some_of_it(self):
        with self.assertRaises(feeds.Nothing):
            show.SCENES["macro"]()
        self.put("yields", samples.yields())
        s = show.SCENES["macro"]()
        self.assertEqual((s.stops(), s.frame(s.frames - 1).shape), (1, (H, W)))
        self.put("inflation", dict(rate_pct="?"))           # a strange one doesn't take the others with it
        self.assertEqual(show.SCENES["macro"]().stops(), 1)
        with mock.patch.dict(prefs.KEPT, macro=dict(yields=False)):
            self.assertEqual(show.SCENES["macro"]().stops(), 1)                         # it's never empty

    def test_what_a_stock_makes_in_a_year(self):
        from scenes import stocks
        for start, end, days, rate in ((100, 121, 730.5, 10), (100, 90, 365.25, -10), (100, 110, 91.3125, 46.41), (50, 50, 90, 0)):
            self.assertAlmostEqual(stocks.yearly(start, end, days), rate, places=6)
        self.assertEqual([stocks.percents(p) for p in (-3.44, 99.94, 4730.2)], ["3.4%", "99.9%", "4,730%"])
        said = []
        with mock.patch.object(stocks, "words", side_effect=lambda d, x, y, text, *a: said.append(text)):
            show.SCENES["bitcoin"](sample=True)
        self.assertEqual([k for k, some in enumerate(" ".join(said).split("Bitcoin")[1:]) if "% a year" in some], [1, 3])       # not today, or the year

    def test_which_stocks_show(self):
        with mock.patch.dict(prefs.KEPT, {}, clear=True):
            s = show.SCENES["stocks"](sample=True)
            self.put("watched", samples.watched())
            rows = s.settings()
            self.assertEqual([r.words for r in rows], ["S&P 500", "Nasdaq", "Gold", "VIX", "Apple", "Add More\u2026"])
            self.assertEqual(len(rows[0].choices), 8)
            for key in ("sp500", "gold", "vix"):
                prefs.put("stocks", key, "Off")
            s.chosen()
            self.assertEqual((s.names, s.mood), (["nasdaq", "AAPL"], None))
            self.assertEqual(s.frame(s.frames - 1).shape, (H, W))
            for r in rows[:-1]:
                prefs.put("stocks", r.key, "Off")
            s.chosen()
            self.assertEqual((s.names, s.stops()), (["sp500"], 4))                       # it's never empty
            self.assertEqual(show.SCENES["yen"](sample=True).stops(), 4)
            self.assertFalse(hasattr(show.SCENES["yen"], "settings"))
            f, looks = s.frame(20), set()
            for at in range(len(rows) + 1):                 # more than fit in a box, so it scrolls
                looks.add(macui.settings(f, "stocks", "Stocks", rows, at).tobytes())
            self.assertEqual(len(looks), len(rows) + 1)
            self.assertEqual(macui.settings(f, "stocks", "Stocks", rows, 4, True, 1).shape, (H, W))

    def test_a_stock_that_moves(self):
        now = int(time.time())
        put = lambda up, at=now, name="sp500": self.put(name, dict(samples.sp500(), price=100 + up, previous_close=100., as_of=at))
        said = lambda: [(b[0].split(str(dt.date.today()))[1], b[1]) for b in alarms.moves(now)]
        with mock.patch.dict(prefs.KEPT, {}, clear=True):
            put(4.5)
            self.assertEqual(said(), [])                    # nobody's asked
            prefs.put("stocks", "sp500", "Alert at 2%"); prefs.put("stocks", "AAPL", "Alert at 5%")
            self.assertEqual(said(), [("up2", "S&P 500 is up 4.5%")])
            for up, want in ((1.9, []), (2, [("up1", "S&P 500 is up 2.0%")]), (-6.1, [("down3", "S&P 500 is down 6.1%")])):
                put(up)
                self.assertEqual(said(), want)
            self.assertEqual([b[5]["kind"] for b in alarms.popping()], ["money"])
            self.assertEqual([b for b in alarms.standing() if b[5].get("kind") == "money"], [])                         # it pops up, and that's all
            d = samples.watched()
            d["stocks"][0].update(price=94., previous_close=100., as_of=now)
            self.put("watched", d)
            self.assertEqual(said()[1:], [("down1", "Apple is down 6.0%")])
            d["stocks"][0]["as_of"] = now - 2 * 86400       # that was Friday
            self.put("watched", d)
            self.assertEqual(len(said()), 1)
        for change in (3., -3.):
            self.assertTrue(alert.show_trouble("money", 334, 86, 4, change).any())

    def test_the_yield_curve(self):
        from scenes import money
        d = samples.yields()
        months, flat = d["months"], [4.] * 12
        self.assertEqual([money.verdict(months, r).split()[0] for r in (d["days"][0][1], flat, d["days"][-1][1])], ["Downhill!", "Nearly", "Uphill,"])
        for days in (d["days"], d["days"][:1], [["2026-12-24", flat]]):
            for t in (0, 1.5, 3.3, 7, 60):
                self.assertEqual(money.Yields(dict(months=months, days=days)).picture(t).shape, (H, W))
        up, down = (money.ride(np.linspace(*ends, 460)) for ends in ((220, 90), (90, 220)))
        self.assertGreater(len(up), 2 * len(down))          # slowly up, and fast down

    def test_the_governments_numbers(self):
        from scenes import money
        self.assertEqual([name for _, name in money.PRICES], ["Headline CPI", "Core CPI", "PPI", "PCE"])                   # what they're really called
        d = samples.economy()
        for bare in ({}, dict(jobs=[], claims=[], pce=[], core=[]), dict(unemployment=d["unemployment"][-1:], cpi=d["cpi"][-1:]), dict(cpi=d["cpi"][:-3] + d["cpi"][-1:], jobs=d["jobs"][5:-1])):
            for app in money.apps(dict(d, **bare)):
                for t in (0, 1, 3, 30):
                    self.assertTrue(app.picture(t).any())
                for n in range(app.many):
                    self.assertTrue(app.says(n))
                    app.picture(1, n)
        self.assertTrue(money.Work(dict(d, unemployment=[[2020, 4, 14.8]], jobs=[])).picture(3).any())
        for app, times in zip(money.apps(d), ((1.9, 3.2, 4), (1.5, 2.5, 4), (1, 2, 3))):    # the wave, the charts and the watch
            self.assertEqual(len({app.picture(t).tobytes() for t in times}), 3, app.kind)
        late = [dict(what="jobs", at=int(time.time()) - 60, year=2026, month=12)]
        self.assertTrue((money.Coming(dict(d, coming=late)).picture(1) == money.Coming(dict(d, coming=[])).picture(1)).all())                 # it's out already

    def test_the_vix_has_words_for_it(self):
        s = show.SCENES["stocks"](sample=True)
        at = s.all.index((3, stocks.MOOD))
        self.assertEqual((s.jump(8), s.jump(9)), (at, at + 2))                        # gold today leads to the meter, and so on
        self.assertEqual((s.jump(at), s.jump(at + 1)), (at + 5, at + 5))
        seen = set()
        for vix in (0, 9, 11.9, 12, 19, 24, 31, 44, 45, 90, 400):
            how, what = moods.pick(vix, vix * 7)
            self.assertTrue(how[0].isupper() and what.islower())
            s.fear[3], s.mood = dict(s.fear[3], price=vix, before=20), (how, what)
            f = s.pick(at, False, 3, 3)
            self.assertFalse(f[:, 0].any() and f[:, -1].any())
            seen.add(f.tobytes())
        self.assertEqual(len(seen), 11)
        for _, how, what in moods.MOODS:                    # they all fit
            self.assertLess(max(font(48, "New York", "bold").getlength(w.capitalize()) for w in (how + " " + what).split()), W - 8)

    def test_posters_are_for_what_anybody_can_see(self):
        now = dt.datetime(2026, 12, 26, 9)
        names = {"2027 NYD Polar Bear Plunge": "Polar Bear Plunge", "New Years Eve 2026 confetti test": "New Year\u2019s Eve Confetti Test", "2027.01.08 Mulchfest: Inwood Hill": "Mulchfest: Inwood Hill",
                 "THE QUEENS NYC CHILER HALF MARATHON, 10K, 5K": "Queens NYC Chiler Half Marathon", "New Years Eve Celebration; Fireworks Display at Prospect Park": "Fireworks Display at Prospect Park",
                 "Kids Week: Nature Puppet Show": "Nature Puppet Show", "VIRGEN DE LA NUBE PROCESSION": "Virgen de la Nube Procession", "49th Annual Three Kings Day Parade": "49th Annual Three Kings Day Parade"}
        for typed, name in names.items():
            self.assertEqual(around.named(typed), name)
        self.assertEqual([around.located(dict(place=p)) for p in ("EAST 106 STREET between PARK AVENUE and 5 AVENUE", "Coney Island Beach & Boardwalk: Stillwell Avenue Area", "WEST 42 STREET", "Forest Park: a ,Forest Park: b")],
                         ["East 106th Street", "Coney Island Beach", "West 42nd Street", "Forest Park"])
        e = lambda name, hours=30, days=1: dict(name=name, kind="", borough="Queens", place="Forest Park: Lawn", closes="", starts=now.timestamp() + hours * 3600, ends=now.timestamp() + (hours + 2) * 3600, days=days)
        got = lambda *some: [name for _, name, _ in around.choose([*some], now)]
        self.assertEqual(got(*map(e, ("Celebration", "Maria\u2019s Wedding Parade", "Lawn Closure", "2026 No Amplified Sound", "Two Private Names", "Tree Installation", "Construction"))), [])
        self.assertEqual(got(e("Owls", 40), e("Jazz", 20), e("OWLS", 60), e("Late Jazz", -3)), ["Jazz", "Owls"])
        self.assertEqual(len(got(*(e(f"Parade {'ABCDEFGHIJKL'[k]}") for k in range(12)))), 2)
        now = dt.datetime.now()                             # the app goes by the real clock
        self.put("events", dict(events=[e("Celebration")]))
        with self.assertRaises(feeds.Nothing):
            show.SCENES["around"]()
        long = dict(e("The Annual " + "Extraordinarily Long " * 9 + "Parade"), place="THE " + "VERY LONG STREET " * 12, closes="Sidewalk and Curb Lane Closure", days=4)
        self.put("events", dict(events=[long]))
        s = show.SCENES["around"]()
        for f in (s.frame(5), s.pick(0, False, 3, 3), s.pick(0, True, 3, 3)):
            self.assertEqual(f.shape, (H, W))

    def test_the_city_by_day(self):
        self.put("city_alerts", dict(alerts=[], recent=[]))
        s = show.SCENES["oem"]()
        self.assertEqual((s.stops(), s.more(0, 1)), (1, None))                         # all quiet, and nothing to look back on
        days = samples.ALL["city_day"]()["days"]
        days[1]["trash"]["status"], days[1]["schools"]["status"] = "SOMETHING NEW", "PARTLY IN SESSION"
        self.put("city_day", dict(days=days))
        s = show.SCENES["oem"]()
        self.assertEqual((s.stops(), s.off["date"], oem.holiday(s.off)), (3, days[2]["date"], "Founders\u2019 Day"))
        self.assertEqual([oem.says(k, days[1]) for k in ("trash", "schools")], ["Something new", "Some open"])
        self.assertFalse((s.pick(1, False, 3, 3) == s.pick(1, True, 3, 3)).all())
        old = [dict(d, date=str(dt.date.today() - dt.timedelta(9 - k))) for k, d in enumerate(days)]
        self.put("city_day", dict(days=old))
        self.assertEqual(show.SCENES["oem"]().stops(), 1)                             # a calendar that ran out says nothing

    def test_the_citys_notices(self):
        now = dt.datetime(2026, 12, 26, 9).timestamp()
        for said, ours in (("1:00 AM on 12/28 to 7:00 AM on 12/29", "1 AM Monday to 7 AM Tuesday"), ("Until 4:45 PM on 12/26", "Until 4:45 PM today"), ("9 PM on 1/1", "9 PM Friday"), ("24/7", "24/7")):
            self.assertEqual(oem.days(said, now, True), ours)
        for said, ours in (("a show tomorrow, 12/27, at 9:25 PM", "a show tomorrow, at 9:25 PM"), ("a show tomorrow, 12/26, at 9 PM", "a show today, at 9 PM"), ("in memory of 9/11, call 9-1-1 or 3-1-1", None), ("1/2 inch", None)):
            self.assertEqual(oem.days(said, now), ours or said)
        for said, ours in (("Flood Watch - 12/28 - 12/29", "Flood Watch"), ("Con Edison Power Outage - (QN)", "Con Edison Power Outage, Queens"), ("Fireworks Display - 7/4 - Coney Island Beach (BK)", "Fireworks Display: Coney Island Beach, Brooklyn"),
                           ("Planned Flyover - 9/15 \x1a Hudson River (MN)", "Planned Flyover: Hudson River, Manhattan"), ("Risk of Rip Currents - 6/6 (BK/QN.S)", "Risk of Rip Currents, Brooklyn, Queens"), ("7/4", "7/4")):
            self.assertEqual(oem.called(said), ours)
        text = "Notification issued 12-26-2026 at 08:00 AM. The National Weather Service has issued the following: What: Flood Watch Where: NYC When: 1:00 AM on 12/28 Hazards: Rain. Protective Actions: - If wet, move. To view this message in American Sign Language (ASL): http://x"
        flood = dict(headline="Flood Watch - 12/28", words=text, sent=now)
        self.assertEqual(oem.brief(flood, now), ("1 AM Monday", "Rain."))
        self.assertEqual(oem.body(flood)[-2:], ["Protective Actions:", "- If wet, move."])
        self.assertEqual(oem.body(dict(flood, text="One.\n\n\n\nTwo.\n\nTo view this message in ASL")), ["One.", "", "Two."])
        now = time.time()                                   # the city has taken it down, but it's still today's news. Yesterday's isn't
        self.put("city_alerts", dict(alerts=[], recent=[dict(flood, sent=now - 5 * 3600, words=text.replace("move.", "move. " * 80)), dict(flood, sent=now - 30 * 3600)]))
        s = show.SCENES["oem"]()
        self.assertEqual(len(s.notices), 1)
        first, going, end = (s.pick(0, True, t, t) for t in (0, 20, 900))
        self.assertFalse((first == going).all() or (going == end).all())
        self.assertTrue((end == s.pick(0, True, 999, 999)).all())                      # it stops at the end
        self.assertGreater(s.reading.long, 40)                  # and it's left open long enough to get there

    def test_streets(self):
        what = lambda words, event=False: streets.what(dict(words=words, event=event))[1]
        self.assertEqual([what("The exit will be closed Monday."), what("A full bridge closure will take place in either direction (not at the same time)."), what("The south sidewalk will be closed. One lane in each direction will be maintained."),
                          what("Two lanes will be closed."), what("The right travel lane will be closed. The sidewalk stays."), what("Crews will install barriers."), what("x", True)],
                         ["Exit closed", "Closed one way", "Sidewalk closed", "Two lanes closed", "Lane closed", "Road work", "Streets closed"])
        self.assertEqual([streets.hours(w) for w in ("from 12:01am to 5am", "from 10 PM to 5 AM on", "all day")], ["midnight to 5 AM", "10 PM to 5 AM", ""])
        self.assertEqual(streets.called("Southbound Henry Hudson Parkway (HHP) to West 79th Street"), "Henry Hudson Parkway")
        self.assertEqual([streets.said(w, True) for w in ("E 106 ST", "3 AVE", "BROADWAY", "BAY RIDGE PKWY")], ["East 106th Street", "3rd Avenue", "Broadway", "Bay Ridge Parkway"])
        s = show.SCENES["streets"](sample=True)
        self.assertEqual({kind for kind, _ in s.order}, {"sign", "parade"})
        for n in range(s.stops()):
            self.assertFalse((s.pick(n, False, 3, 3) == s.pick(n, True, 3, 3)).all())
            self.assertGreaterEqual(s.reading.long, 10)
        self.put("street_closures", dict(closures=[]))
        self.put("parade_routes", dict(parades=[]))
        with self.assertRaises(feeds.Nothing):
            show.SCENES["streets"]()

    def test_look_up(self):
        now = dt.datetime.now().replace(hour=9, minute=0, second=0, microsecond=0)
        on = lambda n: f"{now + dt.timedelta(n):%-m/%-d}"
        a = lambda head, words: dict(headline=head, words=words, sent=(now - dt.timedelta(hours=1)).timestamp())
        jets = a(f"Planned Flyover - {on(1)} - Hudson River (MN)", f"Seven military F-16 aircraft will fly at 12:00 PM on {on(1)}.")
        got = lookup.sights([jets, dict(jets, sent=jets["sent"] - 60), a(f"Planned Flyover - {on(-2)} - Hudson River (MN)", "A C-17 at 9 AM."), a(f"Fireworks Display - {on(2)} - Coney Island Beach (BK)", "At 9:25 PM. It has been canceled."),
                             a("Flood Watch", "No fireworks.")], [], now)
        self.assertEqual([(s["kind"], s["clock"], s["where"], s["many"], s["big"]) for s in got], [("jets", "noon", "Hudson River", 7, False)])           # not over, not off, and not twice
        eve = dt.datetime(2026, 12, 31, 9)
        permit = dict(name="New Years Eve; Fireworks Display", place="Prospect Park: Long Meadow", borough="Brooklyn", starts=eve.timestamp(), ends=(eve + dt.timedelta(hours=15.25)).timestamp())
        s, = lookup.sights([], [permit], eve - dt.timedelta(2))
        self.assertEqual((lookup.day_of(s["when"], eve - dt.timedelta(2)), s["clock"], s["where"]), ("Thursday", "midnight", "Prospect Park, Brooklyn"))
        self.put("events", dict(events=[]))
        self.put("city_alerts", dict(alerts=[], recent=[]))
        s = show.SCENES["lookup"]()
        self.assertEqual((s.stops(), s.more(0, 1)), (1, None))                         # a duck
        later = dt.datetime.now() + dt.timedelta(1)
        many = [a(f"{kind} - {later + dt.timedelta(n):%-m/%-d} - Pier {n} (MN)", f"{words} at 9 PM.") for n, (kind, words) in enumerate((("Planned Flyover", "Four F-18"), ("Planned Flyover", "A C-130"), ("Drone Show", "Lights"), ("Fireworks Display", "A show"), ("Hot Air Balloon Glow", "A glow")))]
        self.put("city_alerts", dict(alerts=[], recent=many))
        s = show.SCENES["lookup"]()
        self.assertEqual([x["kind"] for x in s.sights], ["jets", "jets", "drones", "fireworks", "balloons"])
        for n in range(5):
            for f in (s.pick(n, False, 2, 2), s.pick(n, True, 2, 2)):
                self.assertEqual((f.shape, f.dtype), ((H, W), bool))

    def test_gasoline(self):
        self.assertEqual([gas.tenths(p) for p in (3.379, 3.5, 4.0)], [(3.37, 9), (3.5, 0), (4.0, 0)])
        self.assertEqual([gas.cents(c) for c in (-.469, 1.2)], ["47\u00a2", "$1.20"])
        d = samples.ALL["gasoline"]()
        self.put("gasoline", dict(d, weeks=d["weeks"][-20:]))
        s = show.SCENES["gas"]()
        self.assertEqual(s.stops(), 3)                      # no year ago, so nothing to compare
        self.put("gasoline", dict(d, dollars=12.349))
        s = show.SCENES["gas"]()
        self.assertEqual(s.stops(), 4)
        for n in range(4):
            for t in (0, 3, 9):
                self.assertEqual((s.pick(n, False, t, t).shape, s.pick(n, True, t, t).shape), ((H, W),) * 2)

    def test_rats_have_names_of_their_own(self):
        s = show.SCENES["rats"](sample=True)
        self.assertEqual(len(set(s.names)), len(s.rats))
        self.assertTrue(all(a != b for a, b in zip(s.hats, s.hats[1:])))
        self.assertEqual(s.names, show.SCENES["rats"](sample=True).names)
        self.assertLess(max(font(36, "New York").getlength(n) for n in rats.NAMES), 304)
        self.put("rats", dict(looked=5, passed=5, found=0, baited=0, rats=[], days=90, zip="10002"))
        self.assertEqual(show.SCENES["rats"]().stops(), 1)

    def test_odd_news_and_the_lottery(self):
        s = show.SCENES["oddnews"](sample=True)
        self.assertEqual([oddnews.picture(t) for t in ("Loose emu wrangled", "Man wins a carrot", "Something else")], ["U", "8", "2"])
        self.put("odd_news", dict(stories=[dict(title="Word " * 60, words="", sent=time.time()), dict(title="Incomprehensibilities " * 5, words="Long. " * 300, sent=time.time())]))
        s = show.SCENES["oddnews"]()
        for n in (0, 1):
            self.assertEqual((s.pick(n, False, 3, 3).shape, s.pick(n, True, 3, 3).shape), ((H, W),) * 2)
        g = dict(game="new_game", name="An Entirely New Game", date="2026-12-24", numbers=list(range(10, 17)), bonus=88)
        self.put("lottery", dict(games=[g]))
        s = show.SCENES["lottery"]()
        self.assertIsNone(s.more(0, 1))
        self.assertEqual(s.pick(0, False, 8, 8).shape, (H, W))

    def test_lottery_tickets(self):
        import slip
        from scenes.winner import Winner
        self.put("lottery", dict(games=[dict(game="numbers", name="Numbers", date="2026-12-24", numbers=[1, 2, 3], bonus=None)]))
        some = samples.tickets()["tickets"]
        self.put("tickets", dict(tickets=some))
        s = show.SCENES["lottery"]()
        self.assertEqual(s.stops(), 1 + 2 + 2 + 1)            # a win; two pages of plays; one that lost and is still good; and the drawing
        self.assertEqual([[k for _, k in Choices._listen(self, s, 8, lambda t: s.pick(n, False, t, t))].count("Jackpot") for n in range(s.stops())], [1, 0, 0, 0, 0, 0])
        for n in range(s.stops()):
            for t in (.1, 2, 8):
                self.assertEqual((s.pick(n, False, t, t).shape, s.pick(n, True, t, t).shape), ((H, W),) * 2)
        self.put("tickets", dict(tickets=[]))
        self.assertEqual(show.SCENES["lottery"]().stops(), 1)
        won, now = some[0]["results"][0], time.time()
        prize = lambda **k: dict(hits=[True] * 5, bonus=False, prize=dict(dict(words="5 of 5", amount=None, say="$1,000,000 a year for life", level=3), **k))
        for name, plays, said, rank in (("Powerball", won["plays"], "$100", alarms.NOTICE), ("Millionaire for Life", [prize()] * 2, "$1,000,000 a year for life", alarms.EMERGENCY),
                                        ("Mega Millions", [prize(amount=10, say="At least $10", level=1), prize(amount=20, say="$20", level=1)], "At least $30", alarms.NOTICE)):
            t = dict(some[0], name=name, results=[dict(won, plays=plays, found=now)])
            with mock.patch("alarms.feeds.maybe", lambda feed, *a: dict(tickets=[t]) if feed == "tickets" else None):
                (_, _, words, _, serious, more), = found = alarms.bulletins()
                self.assertEqual((words, more["rank"], serious, alarms.standing()), (f"{name}: {said}", rank, rank == alarms.EMERGENCY, []))
            fuss = Winner(found[0], 3)
            begin = 0
            for act, long in fuss.acts:
                for k in (0, .3, .6, .99):
                    self.assertEqual(fuss.at(begin + long * k).shape, (H, W))
                begin += long
            over = fuss.over(np.zeros((H, W), bool))
            self.assertEqual([next(over).shape for _ in range(20)][-1], (H, W))
            with self.assertRaises(StopIteration):          # a click is enough
                over.send(True)
        self.assertEqual(alarms.wins([dict(t, results=[dict(won, found=now - 3 * 86400)])], now), [])
        s = show.Show(["alert", "numbers"], skip=True)
        s.looking = mock.Mock(done=lambda: True, result=lambda: found)
        with mock.patch.object(s, "_keep"):
            s._interrupt()
        self.assertIn("Winner", s.change.__qualname__)
        self.assertFalse(s._due(found[0][0], alarms.NOTICE))

    def test_what_a_ticket_says(self):
        import datetime as dt
        import slip
        today = dt.date(2026, 12, 27)
        self.assertEqual([slip.day(d, today) for d in ("2026-12-26", "2026-12-27", "2026-12-28", "2026-12-30", "2027-01-05")], ["Yesterday", "Today", "Tomorrow", "Wednesday", "Tue, Jan 5"])
        for t in samples.tickets()["tickets"]:               # nothing it says about losing runs off the paper
            for r in t["results"]:
                self.assertIn(slip.lost(t, r), slip.LOST + slip.CLOSE)
        for text in slip.LOST + slip.CLOSE:
            self.assertLess(font(36, "New York", "bold").getlength(paint.plain(text)), slip.X1 - slip.X0 - 36, text)

    def test_quiet_runs_out_and_mute_is_kept(self):
        import datetime as dt
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(show, "KEEP", os.path.join(folder, "settings.json")):
            self.put("moon")
            s = show.Show(["moon", "numbers"], skip=True)
            s.press("quiet"); s.press("mute")
            ends = dt.datetime.fromtimestamp(s.quiet)
            self.assertEqual((ends.hour, ends.minute), (show.MORNING, 0))
            self.assertTrue(0 < s.quiet - time.time() <= 90000)
            s = show.Show(["moon", "numbers"], skip=True)       # as after an update
            self.assertTrue(s.quiet and s.muted and not s.silent)
            s.press("quiet")
            s = show.Show(["moon", "numbers"], skip=True)
            self.assertTrue(s.quiet and s.silent)
            s.quiet = time.time() - 1
            s.tick()
            self.assertEqual((s.quiet, s.silent, s.muted), (None, False, True))
            self.assertIsNone(show.Show(["moon"], skip=True).quiet)
            for bad in ("", "[]", '{"quiet": "x"}'):
                with open(show.KEEP, "w") as f:
                    f.write(bad)
                self.assertFalse(show.Show(["moon"], skip=True).quiet)
        self.assertEqual(show.morning(dt.datetime(2026, 12, 31, 4).timestamp()), dt.datetime(2027, 1, 1, 4).timestamp())
        self.assertEqual(show.morning(dt.datetime(2026, 12, 31, 3).timestamp()), dt.datetime(2026, 12, 31, 4).timestamp())

    def test_mute_shows_in_the_menu_bar(self):
        f = macui.desktop()
        a, b = macui.menu_mute(f), macui.menu_mute(macui.menu_lock(f), True)
        self.assertTrue((a ^ f).any() and not (a ^ f)[macui.MENU_H:].any())
        self.assertTrue((b ^ macui.menu_lock(f)).any())
        full = np.zeros((H, W), bool)
        self.assertIs(macui.menu_mute(full), full)

    def test_the_sea_is_as_high_as_the_buoy_says(self):
        from scenes.sea import Water
        for high, period in ((.5, 5), (5, 12)):
            r = np.random.default_rng(1)
            up = Water(high, period).at(r.uniform(0, 9e4, 4000), r.uniform(0, 9e4, 4000), 3.)[0]
            self.assertAlmostEqual(4 * up.std() / high, 1, delta=.08)

    def test_who_swims_by(self):
        import creatures
        s = show.SCENES["sea"](sample=True)
        for who, _ in creatures.ALL:
            s.lineup[0] = [(who, 20)]
            with self.subTest(who.__name__):
                near = [s._draw(0, t) for t in (6, 7)]
                s.lineup[0] = [(lambda t: None, 0)]
                self.assertTrue(any((a != s._draw(0, t)).any() for a, t in zip(near, (6, 7))))
        self.assertFalse((s.pick(0, True, 2, 2) == s.pick(0, False, 2, 2)).all())
        s.buoys[0]["past"] = []                             # no history: the map stays up
        s.maps.clear()
        self.assertTrue((s.pick(0, True, 12, 12) == s._where(0, 12)).all())

    def test_every_traffic_camera_can_be_found(self):
        from scenes import cams
        s = show.SCENES["cams"](sample=True)
        top = s._top()
        self.assertEqual(sorted(n for some in top.inside.values() for n in some), list(range(len(s.ids))))                # each is in one square
        self.assertEqual(len(top.inside[top.stops[top.at]]), max(map(len, top.inside.values())))                             # it starts where there are the most
        for n in range(0, len(s.ids), 7):
            way = s._way(n)
            self.assertLess(len(way), 9)
            self.assertEqual(way[-1].alone(), n)            # by itself, or the only one in its square
            self.assertTrue((0 <= way[-1].on(s.places[[n]])).all() and (way[-1].on(s.places[[n]]) <= cams.DOTS).all())
            for a, b in zip(way, way[1:]):
                self.assertEqual(a.inside[a.stops[a.at]], b.some)
                self.assertFalse(a.few)
        self.assertEqual(sorted(cams.nearest(s.places[:9])), list(range(9)))
        d = samples.ALL["cameras"]()["cameras"]
        for some in (d[:1], d[:2], [dict(c, lat=d[0]["lat"], lon=d[0]["lon"]) for c in d[:40]]):                              # one, two, and forty on the same pole
            self.put("cameras", dict(cameras=some))
            s = show.SCENES["cams"]()
            for i in range(0, s.frames, 40):
                self.assertEqual(s.frame(i).shape, (H, W))
        self.put("cameras", dict(cameras=[]))
        self.assertRaises(feeds.Nothing, show.SCENES["cams"])

    def test_the_knob_finds_a_camera_and_keeps_it(self):
        with mock.patch.dict(prefs.KEPT, clear=True):
            s = show.Show(["cams", "numbers"], sample=True)
            s.change = None
            c = s.scene
            c.hands_on(True)
            for _ in range(9):
                if c.trail[-1].few:
                    break
                deep = len(c.trail)
                s.press("down"); s.tick()
                self.assertEqual(len(c.trail), deep + 1)
            s.press("down"); s.tick()
            some, k = c.up
            self.assertLessEqual(len(some), 12)
            s.press("right"); s.tick()
            self.assertEqual(c.up, (some, (k + 1) % len(some)))
            n = some[c.up[1]]
            s.press("down-hold")                            # it's a favorite now, and that's kept
            self.assertEqual(prefs.get("cams", "favorites"), [c.ids[n]])
            with mock.patch.object(s, "_keep") as keep:
                s.tick()
                keep.assert_called_once()
            self.assertIsNone(s.asking)
            s.press("down"); s.tick()                       # back to the map, at the same camera
            v = c.trail[-1]
            self.assertEqual((c.up, v.alone()), (None, n))
            deep = len(c.trail)
            s.press("down-hold"); s.tick()                  # out, and then the rest of the way with the button
            self.assertEqual(len(c.trail), deep - 1)
            while len(c.trail) > 1:
                v = c.trail[-1]
                v.at = len(v.stops) - 1
                s.press("right"); s.tick()
                self.assertEqual(v.at, len(v.stops))
                s.press("down"); s.tick()
            s.press("down-hold"); s.tick()                  # there's no farther out
            v = c.trail[-1]
            v.at = 0
            s.press("left"); s.tick()                       # for the whole city it's Favorites
            self.assertEqual(v.at, len(v.stops))
            s.press("down"); s.tick()
            self.assertEqual(c.up, ([n], 0))
            s.press("down-hold"); s.tick()                  # not any more
            self.assertEqual(prefs.get("cams", "favorites"), [])
            s.press("down"); s.tick()
            self.assertEqual((c.up, len(c.trail)), (None, 1))
            s.press("left"); s.tick()                       # and with none, there's no button
            self.assertLess(c.trail[-1].at, len(c.trail[-1].stops))

    def test_how_weird_it_is(self):
        import weird
        order = ["Beechcraft Baron Aircraft", "IBM Typewriter", "Forklift", "Office Desk"]
        much = [weird.weirdness(n, 0) for n in order]
        self.assertEqual(much, sorted(much, reverse=True))
        self.assertEqual(len(set(much)), len(much))
        self.assertGreater(weird.weirdness("Office Desk", 500000), weird.weirdness("Office Desk", 0) + 2)                   # it must be some desk
        self.assertLess(weird.weirdness("HP Laser Printer", 0), weird.weirdness("Laser", 0))
        self.assertEqual(weird.weirdness("2 TYPEWRITERS", 0), weird.weirdness("typewriter", 0))
        self.assertEqual(weird.weirdness("Barnes", 0), weird.weirdness("qwxyz", 0))             # not a barn
        self.assertGreater(len(weird.ratings()), 1500)
        self.assertEqual({r for r in weird.ratings().values() if not 0 <= r <= 10}, set())

    def test_what_the_government_calls_things(self):
        from lotnames import called
        for theirs, ours in (("(5) IBM Wheelwriter 6 Series II typewriters", "5 IBM Wheelwriter 6 Series II Typewriters"), ("PHLEBOTOMY CHAIR", "Phlebotomy Chair"), ("24 Foot Rigid Inflatable boat, Hull no: 24RX9629", "24 Foot Rigid Inflatable Boat"),
                             ("Est 17ea BK Digital handheld radios", "About 17 BK Digital Handheld Radios"), ("2010 CHEVROLET CAMARO - TRANSMISSION LINE LEAKING", "2010 Chevrolet Camaro: Transmission Line Leaking"),
                             ("Acrylic Shower Base W/Center Drain", "Acrylic Shower Base with Center Drain"), ("Misc. Medical Supplies", "Miscellaneous Medical Supplies"), ("5 Trimble GSP/GNSS Equipment", "5 Trimble GSP/GNSS Equipment"), (" - ", "Something")):
            self.assertEqual(called(theirs), ours)

    def test_past_auctions(self):
        from scenes import surplus
        self.assertGreater(len(surplus.past()), 80)
        self.assertEqual(len({l["name"] for l in surplus.past()}), len(surplus.past()))
        s = show.SCENES["surplus"](sample=True)
        for l in surplus.past():
            self.assertEqual((bool(l["bid"]), len(l["state"])), (bool(l["bidders"]), 2), l)
            self.assertLess(l["ends"], "2027")
            self.assertEqual(s._past(l, 5).shape, (H, W))
            _, rows = s._fitted(l["name"], 424, 92, (36, 24))
            self.assertFalse(rows[-1].endswith("\u2026"), l)

    def test_the_knob_goes_through_the_surplus(self):
        with mock.patch.dict(prefs.KEPT, clear=True):
            s = show.Show(["surplus", "numbers"], sample=True)
            s.change = None
            c = s.scene
            c.hands_on(True)
            self.assertEqual([n for n, _ in c.catalog()], ["The Weirdest", "Highest Bids", "Ending Soon", "Nobody\u2019s Bid", "Around New York", "Past Auctions"])
            for _, some in c.catalog():
                self.assertTrue(some)
            s.tick(); s.press("down"); s.tick()
            some, k = c.up
            self.assertEqual((some[0]["name"], k), ("C-146A (Dornier 328-100) Aircraft", 0))                                    # the weirdest of all
            s.press("left"); s.tick()
            self.assertEqual(c.up[1], len(some) - 1)
            s.press("right"); s.press("right"); s.tick()
            one = some[1]["id"]
            s.press("down"); s.press("right")
            with mock.patch.object(s, "_keep") as keep:
                s.press("down"); s.tick()                   # Watch It
                keep.assert_called_once()
            self.assertEqual(prefs.get("surplus", "watching"), [one])
            s.press("down-hold"); s.tick()                  # back to the lot, and then to the catalog
            self.assertEqual((c.up, c.more), ((some, 1), None))
            s.press("down"); s.tick()
            self.assertEqual(c.more[0], 0)
            s.press("right"); s.press("right"); s.press("down"); s.tick()                       # or there right away, with the button
            self.assertEqual((c.up, c.more), (None, None))
            s.press("down"); s.press("down-hold"); s.tick()
            self.assertEqual((c.hand, c.up, s.asking), (True, None, None))
            self.assertEqual(c.catalog()[0], ("Watching", [some[1]]))
            c.at = 0
            s.press("down"); s.press("down"); s.press("right"); s.press("down"); s.tick()       # Let It Go
            self.assertEqual(prefs.get("surplus", "watching"), [])
            self.assertIsNotNone(c.more)
            s.press("left"); s.press("down"); s.tick()                                          # Back
            self.assertEqual((c.up[0], c.more), ([some[1]], None))
            s.press("down"); s.press("left"); s.press("down"); s.tick()
            c.at = len(c.catalog()) - 1
            s.press("down"); s.tick()
            gone = c.up[0]
            self.assertTrue(gone[0]["gone"])
            s.press("down"); s.tick()
            self.assertIsNone(c.up)
            s.press("down"); s.press("down-hold"); s.tick()
            self.assertEqual((c.hand, c.up), (True, None))
            s.press("down-hold"); s.tick()                  # and out of the catalog, too
            self.assertFalse(c.hand)

    def test_the_surplus_goes_by_itself_if_nobody_touches_it(self):
        from scenes import surplus
        self.now = time.time()
        with mock.patch.dict(prefs.KEPT, clear=True), mock.patch.object(surplus.time, "time", lambda: self.now):
            c = show.SCENES["surplus"](sample=True)
            c.begin(); c.hands_on(True)
            c.frame(0)
            self.assertTrue(c.hand)
            self.now += surplus.READY + 1
            c.frame(130)
            self.assertEqual((c.hand, len(c.round), c.round[0]["picture"]), (False, 1, True))
            self.now += surplus.EACH
            c.frame(5)                                      # by the clock, whatever the show's count
            self.assertEqual(c.playing, 1)
            again = show.SCENES["surplus"](sample=True)     # locked: the same app with new data
            again.hands_on(True)
            self.assertFalse(again.hand)
            c.pressed(); c.frame(6)
            self.assertEqual((c.hand, c.up[1], c.more[0]), (True, 1, 0))
            self.now += surplus.READY + 1                   # somebody's reading
            c.frame(7)
            self.assertTrue(c.hand)
            self.now += surplus.WATCH
            c.frame(8)
            self.assertFalse(c.hand)
            again.begin(); again.hands_on(True)             # opened again: the catalog
            self.assertTrue(again.hand)

    def test_the_surplus_by_itself(self):
        from scenes import surplus
        with mock.patch.dict(prefs.KEPT, clear=True):
            c = show.SCENES["surplus"](sample=True)
            for i in range(0, c.frames, 30):
                self.assertEqual(c.frame(i).shape, (H, W))
            self.assertEqual([l["gone"] for l in c.round], [k % surplus.PAST == surplus.PAST - 1 for k in range(surplus.ROUND)])
            self.assertEqual([l["name"] for l in c.round if not l["gone"] and (not l["picture"] or l["weird"] < 4.5)], [])       # nothing dull, and nothing without a picture
            before = c.round
            c.frame(0)
            self.assertIsNot(c.round, before)               # the next time around it's others
            c.frame(surplus.EACH * surplus.FPS)
            c.turned(1)                                     # somebody takes over at what's up
            self.assertEqual((c.up[0][:2], c.up[1]), (c.round[:2], 2))
            d = samples.ALL["surplus"]()["lots"]
            for some in d[:1], d[6:7], [dict(l, about=["word " * 3000]) for l in d[:3]], [dict(d[0], name="Extraordinarily " * 12, city="", state="", agency="")]:
                self.put("surplus", dict(lots=some))
                c = show.SCENES["surplus"]()
                for i in range(0, c.frames, 60):
                    self.assertEqual(c.frame(i).shape, (H, W))
                c.hands_on(True)
                for way in c.pressed, c.pressed, lambda: c.turned(1), c.pressed, c.held, lambda: None:
                    way()
                    self.assertEqual(c.frame(0).shape, (H, W))
            for none in [], [dict(d[0], ends="2020-01-01")]:                                    # it's over
                self.put("surplus", dict(lots=none))
                self.assertRaises(feeds.Nothing, show.SCENES["surplus"])

    def test_a_picture_of_the_surplus_in_its_window(self):
        from scenes import surplus
        w, h = surplus.PICTURE
        for tall, wide in (600, 800), (800, 600), (300, 1200), (1200, 200), (h, w), (70, 70):
            shot = np.random.default_rng(1).integers(0, 255, (tall, wide), np.uint8)
            self.assertEqual(surplus.fitted(shot).shape, (h, w))
        p = surplus.Prints()
        p.keep("blank", np.full((600, 800), 128, np.uint8))
        self.assertEqual(p.look("blank"), (None, True))
        self.assertEqual(p.look("other"), (None, False))
        for n in range(surplus.KEEP + 5):
            p.keep(str(n), shot)
        self.assertEqual(len(p.kept), surplus.KEEP)

    def test_taking_over_from_a_traffic_camera(self):
        with mock.patch.dict(prefs.KEPT, clear=True):
            c = show.SCENES["cams"](sample=True)
            prefs.put("cams", "favorites", ["gone", *c.ids[5:9]])
            c.begin()
            for i in range(0, c.frames, 18 * c.fps):
                c.frame(i)
            self.assertEqual((sorted(c.round[:4]), c.round[4:8]), ([5, 6, 7, 8], c.round[:4]))                             # only those, round and round, and not one that's been taken down
            c.begin()
            c.frame((18 * c.fps) - 1)                       # the first one's up
            c.turned(1)
            self.assertEqual(c.up, (c.round[:4], 1))
            c.begin()
            c.frame(int(2.5 * c.fps))                       # it's zooming in
            c.pressed()
            self.assertIsNone(c.up); self.assertEqual(len(c.trail), 3)
            c.begin()
            self.assertFalse(c.hand)
            c.hands_on(True)                                # somebody who opens it is at the favorites
            c.pressed()
            self.assertEqual(c.up, ([5, 6, 7, 8], 0))
            prefs.put("cams", "favorites", c.ids[5:6])      # just one: it's first, and then come others
            c.begin()
            c.frame(c.frames - 1)
            self.assertEqual(c.round[0], 5); self.assertEqual(len(set(c.round)), 12)

    def test_the_picked_square_blinks(self):
        from scenes import cams
        c = show.SCENES["cams"](sample=True)
        v = c._top()
        (row, col), wide = v.stops[v.at], cams.DOTS // 3
        on, off, again = (c._still(v, 1, age, 0, False) for age in (0, cams.BLACK + .1, cams.BLINK))
        self.assertTrue((on == again).all())
        inside = np.s_[row * wide + 8:(row + 1) * wide - 8, col * wide + 8:(col + 1) * wide - 8]
        self.assertTrue((on[inside] != off[inside]).all())
        self.assertFalse(off[row * wide + 2:row * wide + 5, col * wide + 4:(col + 1) * wide - 4].any())                      # an edge round it, meanwhile
        other = np.ones_like(on)
        other[row * wide:(row + 1) * wide + 1, col * wide:(col + 1) * wide + 1] = False
        self.assertTrue((on == off)[other].all())

    def test_the_only_traffic_camera_in_its_square(self):
        c = show.SCENES["cams"](sample=True)
        c.hands_on(True)
        ways = (c._way(n) for n in range(len(c.ids)))
        way = next(w for w in ways if not w[-1].few)
        n = way[-1].alone()
        c.trail = way
        c.frame(0)
        c.pressed()                                         # straight to it, and the knob goes on to the ones around it
        self.assertEqual(c.up[0][c.up[1]], n)
        self.assertEqual(sorted(c.up[0]), sorted(way[-1].some))
        c.pressed()
        self.assertEqual(c.trail[-1].alone(), n)

    def test_by_itself_it_takes_the_sharpest_traffic_camera(self):
        from scenes import cams, corner
        self.put("cameras")
        with mock.patch.object(cams, "lookout", cams.Lookout()):
            s, own = show.SCENES["cams"](), cams.lookout
            some = s._few()
            own._keep(s.ids[some[0]], None)                 # being repaired
            own._keep(s.ids[some[1]], np.full((240, 352), 90, np.uint8))                      # nothing to see
            own._keep(s.ids[some[2]], corner.made_up(3))
            self.assertEqual(s._next(), some[2])
            self.assertFalse(set(s._few()) & set(some))

    def test_a_traffic_camera_is_only_asked_while_somebody_looks(self):
        from scenes import cams, corner
        self.put("cameras")
        shots, asked = [np.repeat(corner.made_up(k)[:, :, None], 3, 2) for k in (3, 3, 9)], []

        def see(name):
            asked.append(name)
            return shots[min(len(asked), len(shots)) - 1]
        with mock.patch.object(cams, "lookout", cams.Lookout()), mock.patch.object(feeds, "can_ask", return_value=True), mock.patch.object(feeds, "traffic_camera", side_effect=see), \
                mock.patch.multiple(cams, QUIET=.4, EVERY=.05):
            with mock.patch.object(cams.lookout, "ask"):    # not yet
                s = show.SCENES["cams"]()
            own = cams.lookout
            s.hands_on(True)
            s._look([3], 0)

            def until(done):
                end = time.time() + 5
                while not done() and time.time() < end:
                    s.frame(0); time.sleep(.01)
                self.assertTrue(done())
            name = s.ids[3]
            until(lambda: len(asked) > 3)
            self.assertEqual(set(asked), {name})
            until(lambda: own.shots[name][1] == 2)          # three pictures, but two of them were the same
            f = s._seen(3, 99, 0)
            x, y, w, h = cams.LARGE
            self.assertTrue((f[y + macui.TITLE_H:y + macui.TITLE_H + 300, x + 1:x + 441] == own.look(name, 440, 300)[0]).all())
            end = time.time() + 5
            while own.thread.is_alive() and time.time() < end:
                time.sleep(.02)
            self.assertFalse(own.thread.is_alive())         # nobody's looking
            shots[:] = [None]                               # being repaired
            until(lambda: own.look(name, 440, 300)[1])
            with mock.patch.object(feeds, "traffic_camera", side_effect=OSError("no answer")):
                s._look([4], 0)
                until(lambda: s.ids[4] in own.done)
                self.assertEqual(own.look(s.ids[4], 440, 300), (None, False))                  # we don't know that there's nothing
                self.assertEqual(s._seen(4, 0, 0).shape, (H, W))
            shots[:], asked[:] = [np.repeat(corner.made_up(3)[:, :, None], 3, 2)], []
            s._look(list(range(20, 60)), 0)                 # and a few on either side, before the knob gets there
            until(lambda: len(set(asked)) == 1 + cams.AHEAD)
            self.assertEqual(asked[0], s.ids[20])
            self.assertEqual(set(asked), {s.ids[20 + k % 40] for k in range(-6, 7)})

    def test_what_traffic_cameras_are_called(self):
        from camnames import called
        for name, want in {"Grand St. @ Clinton St": "Grand St at Clinton St", "C2-BQE-02_WB_at_Union_St-Ex26": "BQE at Union St", "Sands St @ Jay St - quad - ptz - 149.26": "Sands St at Jay St",
                           "3 Ave @ E 86 St": "3rd Ave at E 86th St", "FDR Dr @ 111 ST": "FDR Dr at 111th St", "11 Ave/Rt 9A @ 14 St": "11th Ave / Route 9A at 14th St", "MLK Expy @ Walker St": "MLK Expwy at Walker St",
                           "WBB-6 North Rdwy @ Delancey St & Clinton St": "Williamsburg Bridge at Delancey St & Clinton St", "BB-64 South Rdwy @ Bklyn Twr Side Sapn": "Brooklyn Bridge at Brooklyn Tower Side Span",
                           "West st and Battery place": "West St at Battery Place", "C5-LIE-27-WB_at_Clearview_Exwy-Ex27": "LIE at Clearview Expwy", "Grand Army Plaza": "Grand Army Plaza", "@": "@", "Delancy St @ Essex St": "Delancey St at Essex St", "Houston St @ Lafeyette St": "Houston St at Lafayette St"}.items():
            self.assertEqual(called(name), want)

    def test_the_corner_with_and_without_a_picture(self):
        from scenes import corner
        self.put("corner")
        shots = np.repeat(corner.made_up(3)[:, :, None], 3, 2)
        shots = np.stack([shots] * 36)
        names, asked = ["a", "b", "c", "d"], []
        with mock.patch.object(corner, "camera", corner.Camera()), mock.patch.object(feeds, "can_ask", return_value=True), \
                mock.patch.object(feeds, "corner_pieces", side_effect=lambda: names), mock.patch.object(feeds, "corner_piece", side_effect=lambda n: asked.append(n) or shots), \
                mock.patch.object(corner, "QUIET", .3):
            s = show.SCENES["corner"]()
            end = time.time() + 5
            while corner.camera.shot is None and time.time() < end:
                s.frame(0); time.sleep(.01)
            self.assertIsNotNone(corner.camera.shot)
            self.assertEqual(asked, ["c", "d"])             # only the latest, to begin with
            x, y, w, h = corner.VIDEO
            f = s.frame(0)[y + h - 241:y + h - 1, x + 1:x + w - 1]
            self.assertEqual(f.shape, (240, 432))            # all of it, and inside its frame
            self.assertTrue((f == corner.camera.looks[432, 240][1]).all())
            end = time.time() + 5
            while corner.camera.thread.is_alive() and time.time() < end:
                time.sleep(.02)
            self.assertFalse(corner.camera.thread.is_alive())                          # nobody's looking, so it stops asking
            self.assertIsNone(corner.camera.shot)
            many = len(asked)
            with mock.patch.object(feeds, "corner_pieces", side_effect=OSError("the camera's down")):
                f = s.frame(0)                              # snow
                self.assertEqual(f.shape, (H, W)); self.assertEqual(len(asked), many)

    def test_the_corner_with_only_the_video(self):
        with mock.patch.dict(prefs.KEPT, clear=True):
            s = show.Show(["corner", "numbers"], sample=True)
            s.change = None
            self.assertEqual((s.scene.stops(), s.scene.flat, bool(s.scene.box)), (3, False, True))
            with mock.patch.object(s.scene, "_full", side_effect=AssertionError("nobody asked for that")):              # not with a click, nor when it's on for long
                s.scene.pick(0, True, 5, 5)
                for time in tour.TIMES:
                    t = tour.plan(s.scene, time, s.scene.seconds)[0] or s.scene
                    for i in range(0, t.frames, 12):
                        t.frame(i)
            s.press("down-hold")
            self.assertEqual([r.now("corner") for r in s.asking["rows"]], [False])
            s.tick()
            for what in ("down", "right", "down"):          # check it, then Done
                s.key(what)
            self.assertEqual((s.asking, s.scene.stops(), s.scene.flat, s.scene.box), (None, 1, True, None))
            for i in (0, 100, s.scene.frames - 1):
                f = s.scene.frame(i)
                self.assertTrue(f[60:280].any()); self.assertFalse(f[:29].any())                       # as wide as the screen, with nothing over it
            other = show.SCENES["numbers"](sample=True)
            for a, b in ((s.scene, other), (other, s.scene)):
                self.assertEqual(list(transitions.change(a, a.frame(0), b, b.frame(0)))[-1].shape, (H, W))
            with mock.patch.multiple(s.scene, **{n: mock.Mock(side_effect=AssertionError("no figures")) for n in ("_live", "_alert", "_hours", "_month", "_week")}):
                for time in tour.TIMES:
                    t = tour.plan(s.scene, time, s.scene.seconds)[0] or s.scene
                    for i in range(0, t.frames, 12):
                        self.assertEqual(t.frame(i).shape, (H, W))
            s.press("down-hold"); s.key("down"); s.key("right"); s.key("down")
            self.assertEqual((s.scene.stops(), s.scene.flat), (3, False))

    def test_the_corner_holds_still(self):
        from scenes import corner
        rng, c, street, last, changed = np.random.default_rng(2), corner.Camera(), corner._street(), None, []
        for n in range(40):                                 # a camera at night: the same street, with noise
            f = c.develop(np.clip(street + rng.normal(0, 3, street.shape), 0, 255).astype(np.uint8), n, 432, 240)
            if n > 20:
                changed.append((f != last).mean())
            last = f
        self.assertLess(max(changed), .02)

    def test_the_corner_whatever_the_figures(self):
        d = samples.ALL["corner"]()
        none = [dict(q, illegal=0) for q in d["hours"]]
        for data in (dict(d, illegal=0, hours=none, week=[[0] * 24] * 7, month=dict(d["month"], turns=dict(right=0, left=0, u=0))), dict(d, vehicles=0, illegal=0, hours=[]),
                     dict(d, vehicles=123456, illegal=98765, hours=[dict(q, illegal=q["illegal"] * 90) for q in d["hours"]], month=dict(d["month"], turns=dict(right=876543, left=99999, u=1234)))):
            self.put("corner", data)
            s = show.SCENES["corner"]()
            for n in range(3):
                for t in (0, 5.1, 7.9):
                    self.assertEqual(s.slides[n](t).shape, (H, W))
                    self.assertEqual(s.more(n, t) is not None and s.more(n, t).shape, n > 0 and (H, W))

    def test_wildfires_closes_in_evenly(self):
        s = show.SCENES["wildfires"](sample=True)
        q, wide, real = s.near[0], [], s._map
        with mock.patch.object(s, "_map", side_effect=lambda *a: wide.append(a[1] - a[0]) or real(*a)):
            for i in range(int(1.8 * s.fps) + 1):
                s._close(q, i / s.fps)
        steps = -np.diff(np.log(wide))
        self.assertTrue((steps > 0).all())                  # it never holds still on the way
        self.assertLess(np.abs(np.diff(steps)).max(), steps.max() / 4)                 # or lurches

    def test_wildfires_with_none_and_with_one_in_alaska(self):
        d = samples.ALL["wildfires"]()
        cold = dict(d["burning"][1], name="Tok", state="AK", lat=63.3, lon=-142.9, contained=None, cause=None)
        for burning in ([], [cold], [cold, *d["burning"]]):
            with mock.patch("scenes.wildfires.feeds.facts", return_value=(dict(d, burning=burning, how_many=len(burning), red_flags=2), time.time(), True)):
                s = show.SCENES["wildfires"]()
            for n in range(s.stops()):
                for opened in (False, True):
                    self.assertEqual(s.pick(n, opened, 3, 3).shape, (H, W))
        self.assertAlmostEqual(len(s._jersey()), 1)

    def test_the_court_in_recess_and_with_odd_cases(self):
        d = samples.ALL["scotus"]()
        alone = dict(d["coming"][0], name="In re Someone", question="", facts="")
        for change in (dict(coming=[], granted=[], news=[], waiting=0, bench=[]), dict(coming=[alone], decided=[dict(d["decided"][1], held="", by=None, all=False)])):
            with mock.patch("scenes.scotus.feeds.facts", return_value=(dict(d, **change), time.time(), True)):
                s = show.SCENES["scotus"]()
            for n in range(s.stops()):
                for opened in (False, True):
                    for t in (1, 6):
                        self.assertEqual(s.pick(n, opened, t, t).shape, (H, W))
        s = show.SCENES["scotus"](sample=True)
        self.assertTrue(s._held(dict(question="Whether it may.", held="It may.")) == "It may.")            # the question isn't the answer

    def test_every_room_and_every_note_fits(self):
        from paint import wrapped
        from scenes import quest
        s = quest.Quest()
        self.assertEqual(len({quest.SAID[k][0] for k in s.order[:quest.ROOMS]}), quest.ROOMS)
        for n in range(s.stops()):
            for t in (0, 3, 6.6, 12.9):
                self.assertEqual(s.pick(n, False, t, t).shape, (H, W))
            self.assertEqual(s.more(n, 1).shape, (H, W))
        for room, said, who, where, book, note in quest.SAID:
            self.assertLessEqual(len(wrapped(note, font(24, "New York"), 436)), 5, note)
            self.assertLessEqual(font(12).getlength(where), 210)

    def test_trouble_is_a_notice_when_papers_agree(self):
        spot = dict(place="Finland", lat=61.5, lon=27.5, title="Missile shot down over Finland", words="", paper="BBC", time=time.time() - 600)
        for worth, papers, there in ((9.5, 4, True), (9.5, 1, False), (7, 5, False)):
            with mock.patch("alarms.feeds.maybe", lambda name, *a: dict(spots=[dict(spot, worth=worth, papers=papers)]) if name == "flashpoints" else None):
                got = [b for b in alarms.bulletins() if b[5].get("kind") == "trouble"]
            self.assertEqual([b[5]["rank"] for b in got], [alarms.NOTICE] * there)

    def test_a_flight_says_each_thing_once(self):
        now, (up, later) = time.time(), samples.tracker()["flights"]
        today = dt.date.today()
        stage = lambda f, **k: [(b[0].removeprefix("flight" + f["id"]), b[5]["rank"]) for b in alarms.flights([dict(f, **k)], now)]
        self.assertEqual(stage(up), [])                      # it left three hours ago
        self.assertEqual(stage(up, departs=now - 900), [("up", alarms.NOTICE)])
        self.assertEqual(stage(up, arrives=now + 1200), [("soon", alarms.NOTICE)])
        self.assertEqual(stage(up, state="landed", arrives=now - 60), [("down", alarms.NOTICE)])
        self.assertEqual(stage(up, state="landed", arrives=now - 7200), [])
        self.assertEqual(stage(up, trouble="radio"), [("radio", alarms.EMERGENCY)])
        self.assertEqual(stage(up, diverted=True), [("diverted", alarms.NOTICE)])
        self.assertEqual(stage(later), [])
        self.assertEqual(stage(later, departs=now + 7200, date=f"{today}"), [("today", alarms.NOTICE)])
        self.assertEqual(stage(later, departs=now - 2400, date=f"{today}"), [])                 # it only usually leaves then
        self.assertEqual(stage(later, departs=now - 2400, departs_how="given", date=f"{today}"), [("late", alarms.NOTICE)])
        for f in (up, dict(later, **{"from": None, "to": None}, trouble="fuel")):                # with nothing known about where it goes
            for b in alarms.flights([dict(f, departs=now - 900)], now):
                self.assertEqual(len(b), 6)

    def test_where_a_flight_must_be_by_now(self):
        from scenes import tracker
        now, f = time.time(), samples.tracker()["flights"][0]
        lat, lon, gone, guess = tracker.whereabouts(f, now)
        self.assertTrue(.3 < gone < .5 and not guess and abs(lon + 48.2) < .5)
        f["plane"]["seen"] = now - 3600
        _, later, more, guess = tracker.whereabouts(f, now)
        self.assertTrue(later > lon + 8 and more > gone and guess)
        f["plane"]["seen"] = now - 86400
        self.assertLess(tracker.whereabouts(f, now)[2], 1)    # it doesn't fly past
        self.assertIsNone(tracker.whereabouts(samples.tracker()["flights"][1], now))

    def test_the_flight_clock(self):
        from scenes import tracker
        self.assertEqual(tracker.Tracker.digits(3661), [("01", "hours"), ("01", "min"), ("01", "sec")])
        self.assertEqual(tracker.Tracker.digits(90061)[0], ("01", "days"))
        self.assertEqual([len(n) for n, _ in tracker.Tracker.digits(200 * 86400)], [3, 2])
        self.assertTrue((tracker.fallen("1", "2", 0) == tracker.flap("1")).all() and (tracker.fallen("1", "2", 1) == tracker.flap("2")).all())
        a, b = samples.tracker()["flights"]
        now = time.time()
        for f in (a, b, dict(a, state="landed", elsewhere=True), dict(a, trouble="hijack"), dict(a, arrives=now - 5), dict(b, state="ground", departs=now - 2000), dict(b, departs=None, arrives=None),
                  dict(b, departs=None, arrives=None, date=f"{dt.date.today()}"), dict(b, departs=now + 200 * 86400), dict(a, note="A very long note about who is on it, and why, and more"),
                  dict(b, departs=None, arrives=None, **{"from": None, "to": None})):
            self.put("tracker", dict(flights=[f]))
            s = tracker.Tracker()
            for n in range(s.stops()):
                self.assertEqual(s.pick(n, False, 2, 2).shape, (H, W))
                self.assertEqual(s.more(n, 1).shape, (H, W))
        self.put("tracker", dict(flights=[]))
        with self.assertRaises(feeds.Nothing):
            tracker.Tracker()

    def test_the_worse_the_air_the_less_you_see(self):
        s = show.SCENES["air"](sample=True)
        for p in s.places:
            seen = []
            for aqi in (20, 90, 160, 350):
                p["aqi"] = aqi
                f = s._view(p, 1)[140:280, :380].astype(float)
                across = f.reshape(10, 14, 38, 10).mean((1, 3))
                seen.append(across.std())
            self.assertEqual(seen, sorted(seen, reverse=True), p["name"])

    def test_the_well_beats_its_record(self):
        s = show.SCENES["well"](sample=True)
        for depth, wants in ((s.well["usual_ft"]["least"] - 1, {"Highest before", "Lowest ever"}), (s.well["usual_ft"]["mean"], {"Highest ever", "Lowest ever"}), (s.well["usual_ft"]["most"] + 1, {"Highest ever", "Lowest before"})):
            s.depth = depth
            with mock.patch("scenes.well.words") as said:
                s.more(0, 9)
            self.assertEqual({c.args[3].split(":")[0] for c in said.call_args_list} & {"Highest before", "Highest ever", "Lowest before", "Lowest ever"}, wants)

    def test_somebody_walks_by_the_well(self):
        s, empty = cryptids.Sighting(3, cryptids.WOODS), np.zeros((H, W), bool)
        with mock.patch.object(cryptids, "hiding", False), mock.patch("cryptids.random.randrange", return_value=0):
            frames = []
            for t in np.arange(0, 9, .25):
                f = empty.copy()
                s.draw(f, t, 104, 0, 226, 9)
                frames.append(f)
            self.assertIn(s.who, cryptids.WOODS)
            s.now(0)                                        # and next time it's another chance
        there = [f.any() for f in frames]
        self.assertTrue(any(there) and not there[0] and not there[-1])
        self.assertTrue((frames[18] == frames[19]).all())   # looking at you
        self.assertFalse(any(f[:, 226:].any() for f in frames))
        self.assertIsNone(s.now(-1))                        # while they're hiding, nobody comes

    def test_all_the_way_down_to_tranquility_base(self):
        from scenes import apollo, lunacy
        stage = show.SCENES["moon"](sample=True).stage()
        long, draw = lunacy.EGGS["apollo"]
        at = lambda t: (lambda f: draw(stage, f, t) or f)(stage.sky.copy())
        self.assertTrue((at(0) == stage.bare).all() and (at(long) == stage.bare).all())
        for wide in np.geomspace(apollo.WIDEST, .0032, 40):                             # every map has the ground in it, out to its edges
            a = apollo._over(wide)
            self.assertGreater(min(a[:20].std(), a[-20:].std(), a[:, :20].std(), a[:, -20:].std()), .005, wide)
        for near, far in ((apollo._over(16.01), apollo._over(15.99)), (apollo._over(.25001), apollo._over(.24999))):
            self.assertLess(abs(near - far).mean(), .02)    # and nobody sees the change from one to the next
        self.assertEqual([apollo._height(m) for m in (1206, 1.2, .5, .02)], ["1,206 miles", "1 mile", "2,600 feet", "110 feet"])
        ink = apollo._print(24)[0]
        self.assertTrue(.2 < ink[16:252, 16:252].mean() < .5)

    def test_everybody_who_was_never_caught(self):
        self.assertEqual(set(cryptids.WHO), set(cryptids.NAMES))
        for who in cryptids.WHO:
            seen = set()
            for do, many in cryptids.STEPS.items():
                for k in range(many):
                    ink, mask = cryptids.look(who, do, k)
                    self.assertEqual((ink.shape, bool((ink & ~mask).any())), ((cryptids.TALL, cryptids.WIDE), False), (who, do, k))
                    self.assertFalse(mask[0].any(), (who, do, k))              # not cut off
                    seen.add(ink.tobytes())
            self.assertGreater(len(seen), 7, who)
            path, steps, _ = etch.drawing(who)              # and all of them can draw themselves
            self.assertGreater(len(steps), 60)
        with mock.patch.object(cryptids, "_deck", []):      # a new one: other tests may have left some in it
            self.assertEqual({cryptids.deal() for _ in range(3 * len(cryptids.WHO))}, set(cryptids.WHO))
            self.assertEqual(cryptids.deal(("yeti",)), "yeti")

    def test_somebody_looks_in(self):
        with mock.patch.object(cryptids, "hiding", False), mock.patch("cryptids.random.randrange", return_value=0):
            p = cryptids.Peek(9)
            p.begin(20)
            self.assertIn(p.who, cryptids.WHO)
            shows = []
            for t in np.arange(0, 20, .5):
                f = np.zeros((H, W), bool)
                p.draw(f, t)
                shows.append(f.any())
            self.assertTrue(0 < sum(shows) <= 2 * cryptids.PEEK + 1 and not shows[-1])
            with mock.patch.object(etch.Etch, "theirs", False):
                e = etch.Etch()
                self.assertIn(e.names[1], cryptids.WHO)
                at = e.lasts[0]
                self.assertFalse((e.frame(at) == e.frame(at + 60)).all())
                self.assertTrue(e._drawn(e.names[1], 0).dots().sum() < e._drawn(e.names[1], 90).dots().sum())
            for name in ("iceberg", "harbor", "trailways", "rats", "museum", "aurora", "dsn"):
                s = show.SCENES[name](sample=True)
                there = [s.frame(i).copy() for i in range(0, 5 * s.fps, s.fps)]
                s = show.SCENES[name](sample=True)
                with mock.patch.object(cryptids, "hiding", True):
                    self.assertTrue(any((a != s.frame(i)).any() for a, i in zip(there, range(0, 5 * s.fps, s.fps))), name)
            s = show.SCENES["wiremaze"]()                   # at the end of the maze
            s.frame(0)
            f = s.frame(len(s.walks[0][2]) - 50)
            self.assertGreater(f[20:78, 110:400].mean(), .6)

    def test_old_headlines_we_wont_put_up(self):
        from scenes.oldpaper import NOT_THESE
        self.assertTrue(NOT_THESE.search("REBECCA, COON SENT FOR PRESIDENT'S MEAL"))
        for fine in ("TYCOON DIES", "GRAPE HARVEST BEGINS", "JAPAN MOURNS EMPEROR", "RACCOON LOOSE IN WHITE HOUSE"):
            self.assertIsNone(NOT_THESE.search(fine), fine)

    def test_the_inspector_never_makes_up_a_grade(self):
        d = samples.ALL["inspections"]()
        s = show.SCENES["inspections"](sample=True)
        self.assertTrue(any(c["grade"] is None and not c["closed"] for c in d["cases"]))
        with mock.patch("scenes.inspections.words") as said, mock.patch.object(s, "_letter") as letter:
            s._card(s._desk(), d["cases"][0])
            self.assertIn("Pending", [str(c.args[3]) for c in said.call_args_list])
            letter.assert_not_called()

    def test_the_detectives_lines(self):
        s = show.SCENES["inspections"](sample=True)
        told = [x for many in (*noir.SAID.values(), *noir.CLEAN, *noir.ENDS.values(), noir.REST, noir.UNSAID, *noir.TASTES.values(), *noir.GOODBYES.values(), *noir.PRAISE.values()) for x in many]
        self.assertEqual(len(told), len(set(told)))
        for text in told:                                   # large, and typed out with time to read it
            self.assertLessEqual(s._tall(text, 36), 206, text)
            self.assertLess(len(text) / 26, 2.6, text)
        for text in noir.STARTS:
            self.assertLessEqual(font(24, "New York").getlength(text.format(day="Wednesday")), 308, text)
        mice = dict(s.cases[0], violations=[dict(code="04L", critical=True, words="")])
        s.cases = [mice] * len(noir.SAID["04L"])
        self.assertEqual(len({clues[0][0] for _, _, clues, _ in s._script()}), len(s.cases))     # nobody hears the same one twice

    def test_the_detective_knows_the_food(self):
        place = lambda cuisine, zip="10003", name="Joe's", grade="B": dict(name=name, cuisine=cuisine, zip=zip, grade=grade, closed=False)
        self.assertEqual([noir.kind(place(c)) for c in ("Italian", "Vegan", "Moon Cheese", None)], ["Italian", "Vegetarian", "Other", "Other"])
        self.assertEqual(noir.kind(place("American", name="Moof Diner")), "Diner")
        for name, bar in (("7B Bar", True), ("McSorley's Old Ale House", True), ("The Moof Pub", True), ("Clarus Juice Bar", False), ("Barbara's", False), ("Bar-B-Que Joe's", False), ("Sushi Bar Mac", False)):
            self.assertEqual(noir.kind(place("American", name=name)) == "Bar", bar, name)
        self.assertEqual([noir.kind(place(c, name=n)) for c, n in (("Donuts", "The Donut Pub"), ("Japanese", "Sake Bar Moof"), ("Irish", "Moof's Pub"))], ["Donuts", "Bar", "Bar"])
        self.assertTrue(noir.goodbyes(place("Chinese", "10013")))
        self.assertIn("We\u2019ll always have Paris.", noir.goodbyes(place("French", grade="A")))
        self.assertNotIn("We\u2019ll always have Paris.", noir.goodbyes(place("French")))
        self.assertFalse(noir.goodbyes(place("Chinese", "10009")))              # it isn't Chinatown
        self.assertLessEqual(set(noir.ALIASES.values()) | (set(noir.GOODBYES) | set(noir.PRAISE)) - {"Chinatown"}, set(noir.TASTES))

    def test_what_the_inspector_found(self):
        v = lambda code, critical: dict(code=code, critical=critical, words="")
        self.assertEqual(inspections.findings(dict(violations=[v("10F", False), v("02B", True), v("04L", True), v("99Z", True)])), ["Mice", "Hot food not hot", "Unclean equipment"])
        for text in inspections.PLAIN.values():             # large enough to read from across the room
            self.assertLessEqual(font(24, "New York").getlength(text), 240, text)

    def test_loading_words_are_from_the_time(self):
        for name, scene in show.SCENES.items():
            said = (getattr(scene, "loading", None) or ("",))[0]
            self.assertNotRegex(said.lower(), r"reticulat|splines|\bthinking|ponder|cogitat|\bai\b|claude|neural|generat|prompt|token", name)

    def test_every_picture_gets_a_room(self):
        for draw, (cx, cy), (w, h) in ROOMS:
            self.assertEqual(draw(1.5).shape, (H, W))
            self.assertLessEqual(cx + w / 2 + 4, W)
            draw(0)[:] = True                               # drawing on one doesn't change the next
            self.assertFalse(draw(0).all())

    def test_every_statue_stands_on_its_name(self):
        from scenes import rooms
        with open(os.path.join(rooms.DATA, "rooms", "statues.json"), encoding="utf-8") as f:
            statues = json.load(f)
        self.assertEqual(len(ROOMS), 4 + len(statues))       # each has its cutout
        self.assertEqual(len({s["file"] for s in statues}), len(statues))
        with open(os.path.join(rooms.DATA, "rooms", "statues", "README.md"), encoding="utf-8") as f:
            credits = f.read()
        for s in statues:
            self.assertIn(s["hall"], rooms.HALLS)
            self.assertIn(f"{s['name']}, {s['by']}]", credits)
            self.assertRegex(s["license"], r"^(CC0|Public domain|CC BY(-SA)? \d\.\d)$")
            self.assertTrue(s["photographer"])
            self.assertLessEqual(font(18, "New York").getlength(s["by"]), 236, s["by"])
            self.assertLessEqual(len(rooms.wrapped(s["name"], font(18, "New York"), 236)), 2, s["name"])
        for hall, ((cx, cy), (w, h)) in rooms.SPACE.items():
            self.assertGreaterEqual(cx - w / 2 + 8, 266, hall)   # the picture isn't over the statue, or off the wall
            self.assertLessEqual(cx + w / 2, W, hall)
            self.assertGreater(cy - h / 2, 8, hall)
            self.assertLess(cy + h / 2, rooms.FLOOR, hall)

    def test_every_sculpture_has_its_turn(self):
        from scenes.museum import Museum, VISIT
        s, seen = Museum(sample=True), []
        with mock.patch.object(Museum, "deck", []):
            for _ in range(len(ROOMS)):
                s.begin()
                for n in range(min(VISIT, s.stops())):
                    room = s._which(n)
                    self.assertIs(room, s._which(n))         # it stays, as long as the picture's up
                    seen.append(room)
        self.assertEqual(len({id(r) for r in seen[:len(ROOMS)]}), len(ROOMS))

    def test_folders_with_more_in_them_are_taller(self):
        for folder in macui.FOLDERS:
            x, y, w, h = macui.folder_box(folder)
            self.assertLess(y + h, H)
            for name, *_ in macui.FOLDERS[folder]:
                self.assertLess(macui.icon_box(name)[1] + 47, y + h, name)

    def test_japanese_lessons(self):
        for text, said in (("こんにち=は。", "konnichiwa."), ("わたし-は がくせい です。", "watashi wa gakusei desu."), ("これ-を ください。", "kore o kudasai."),
                           ("いってらっしゃい", "itterasshai"), ("まっちゃ", "matcha"), ("きんようび", "kin'youbi"), ("コーヒー", "koohii"), ("おちゃ じゅう きょう", "ocha juu kyou")):
            self.assertEqual(lessons.romaji(text), said)
        said = lambda n: (" ".join(lessons.romaji(p[1]) for p in lessons.parts(n)), "".join(p[2] for p in lessons.parts(n)))
        self.assertEqual(said(365), ("sanbyaku rokujuu go", "三百六十五"))
        self.assertEqual(said(18600), ("ichiman hassen roppyaku", "一万八千六百"))
        self.assertEqual(said(1000000), ("hyakuman", "百万"))
        self.assertEqual(list(lessons.KANA), [c for column in lessons.CHART for c in column if c != " "])
        for word, *_ in lessons.KANA.values():
            self.assertTrue(lessons.romaji(word).isascii(), word)
        for text in [t for w in lessons.WORDS for t in (w[1], w[4])] + [t for p in lessons.PHRASES for t in (p[0], p[2])]:
            self.assertTrue(lessons.romaji(text).replace("\u201c", "").replace("\u201d", "").isascii(), text)
        for _, counted in lessons.COUNTERS:
            self.assertEqual(len(counted.split()), 10)

    def test_lessons_go_on_from_last_time(self):
        kind = show.SCENES["hiragana"]
        with mock.patch.object(kind, "first", 0):
            seen = []
            for _ in range(3):
                s = kind(sample=True)
                s.begin()
                seen.append(s.first_stop(0))
            self.assertEqual(seen, [0, kind.visit, 2 * kind.visit])

    def test_japanese_is_smooth_and_large(self):
        import getkanji
        import kanji
        nothing = kanji.large("\ue000", 40)
        for c in getkanji.letters():                        # every letter in the lessons is in the font
            if c.strip():
                self.assertFalse(np.array_equal(kanji.large(c, 40), nothing), c)
        for name in ("numbers", "hiragana", "vocabulary", "sayit", "phrases"):
            s = show.SCENES[name](sample=True)
            with mock.patch("scenes.genki.words", wraps=genki.words) as said, mock.patch("scenes.genki.japanese", wraps=genki.japanese) as wrote:
                for n in range(s.many):
                    for t in (3., 4.5, 9.):
                        s._card(n, t)
                    s._more(np.zeros((H, W), bool), n)
            for call in said.call_args_list:                # 24 points, and none of our letters lost
                self.assertGreaterEqual(call.args[4].line, 29, (name, call.args[3]))
            self.assertTrue(wrote.called)
        for text in [v[3] for v in lessons.KANA.values()] + [p[4] for p in lessons.PHRASES] + [note for _, note in lessons.NUMBERS if note]:
            self.assertFalse(kanji.needed(text), text)

    def test_small_talk_by_hand(self):
        s = show.Show(["phrases", "numbers"], sample=True)
        s.change = None
        c = s.scene
        with mock.patch.dict(prefs.KEPT, clear=True), mock.patch.object(s, "_plan"):
            drawn = lambda: (c.on, c.frame(0).tobytes())[1] and c.on
            c._card(3, c.GUESS - .5)                        # by itself: first the one, and the answer after a moment
            self.assertEqual(c.on, (3, 0, False))
            c._card(3, c.GUESS + .5)
            self.assertEqual(c.on, (3, 0, True))
            c._card(3, c.ANSWER + .5)
            self.assertEqual(c.on, (3, 1, False))
            s.key("right")                                  # by hand: a balloon at a time, and on to the next card
            self.assertEqual((drawn(), c.on), ((4, 0, True), (4, 0, True)))
            s.key("left"); s.key("left")
            self.assertEqual(drawn(), (3, 0, True))
            s.key("down")                                   # the answers go away, on every one
            self.assertEqual(drawn(), (3, 0, False))
            s.key("right"); s.key("right")
            self.assertEqual(drawn(), (4, 0, False))
            self.assertTrue(prefs.get("phrases", "answers", True))                          # only until they've gone
            c.pressed_at -= 9
            s.key("down")
            self.assertEqual((drawn(), s.asking), ((4, 0, True), None))
            s.key("down")                                   # two quick ones: the options, and the answers are as they were
            self.assertEqual(drawn(), (4, 0, False))
            self.assertEqual([r.key for r in s.asking["rows"]], ["asks", "answers"])
            s.key("down"); s.key("left"); s.key("down")     # in English
            self.assertEqual(prefs.get("phrases", "asks"), "English")
            s.key("right"); s.key("down")                   # and no answers
            s.key("right"); s.key("down")
            self.assertEqual((s.asking, prefs.get("phrases", "answers"), c.hand["at"]), (None, False, 8))
            c.hand["since"] -= 9
            with mock.patch("scenes.genki.japanese") as wrote:
                self.assertEqual(drawn(), (4, 0, False))
                wrote.assert_not_called()                   # it doesn't give it away
                c._card(3, 5.)
                wrote.assert_not_called()
                c.pressed_at -= 9
                s.key("down"); drawn()
                self.assertTrue(wrote.called)
            c.hand["touched"] -= 999
            c.frame(0)
            self.assertIsNone(c.hand)
            s.press("down-hold")                            # held, as everywhere
            self.assertTrue(s.asking)
            for n in range(c.many):                         # all of it fits, in English
                for t in (2., 5., 7.5, 11.):
                    self.assertEqual(c._card(n, t).shape, (H, W))
                for text in c.cards[n][1:4:2]:
                    self.assertLessEqual(len(genki.wrapped(text, genki.font(36, "New York"), 448)), 3, text)

    def test_cards_both_ways_around(self):
        a, b = (show.SCENES[name](sample=True) for name in ("vocabulary", "sayit"))
        self.assertFalse(np.array_equal(a._side(0, False), b._side(0, False)))
        self.assertTrue(np.array_equal(a._side(0, True), b._side(0, True)))    # the same answer
        with mock.patch("scenes.genki.japanese") as wrote:                     # it doesn't give it away
            b._side(1, False)
            wrote.assert_not_called()

    def test_keys_where_theres_nothing_to_pick(self):
        with mock.patch.dict(prefs.KEPT, moon=dict(full=False)):
            s = show.Show(["moon", "numbers"], sample=True)
            self.assertTrue(wait(s, lambda: not s.change))
            s.key("right")
        self.assertTrue(s.note and not s.wheel)
        s.key("pageup"); s.list["when"] -= show.LIST + 1; s.tick()
        self.assertIsNone(s.list)

    def test_click_closes_a_popup(self):
        s = show.Show(["numbers", "alert"], skip=True)
        self.assertTrue(wait(s, lambda: not s.change))
        now = int(time.time())
        self.put("message", dict(latest=None, urgent=dict(title="Fire", text="Get out", sent=now, until=now + 600)))
        with mock.patch.object(show, "LOOK", 0):
            self.assertTrue(wait(s, lambda: s.change and s.told))
        s.key("down")
        for _ in range(transitions.FLASH + 1):              # its button goes black first
            s.tick()
        self.assertIsNone(s.change)

    def test_a_message_box_is_only_words(self):
        now = int(time.time())
        self.put("message", dict(latest=None, urgent=dict(title="", text="Call home", sent=now, until=now + 600)))
        a = show.SCENES["alert"]()
        self.assertTrue((a.frame(a.opening + 20) == a.frame(a.opening + 50)).all())         # nothing moves

    def test_every_kind_of_trouble_has_a_picture(self):
        from scenes import alert
        for head, kind in (("Flood Watch", "flood"), ("Tornado Warning", "storm"), ("Winter Storm Warning", "snow"), ("Extreme Heat Warning", "heat"), ("Hijack Code", "plane"),
                           ("Magnetic Storm", "sun"), ("Mass Transit Disruption", "city")):
            self.assertEqual(alert.trouble(head), kind, head)
        for kind in [k for k, _ in alert.KINDS] + ["city"]:
            for t in (0, 1.3, 5):
                self.assertEqual(alert.show_trouble(kind, 334, 86, t).shape, (86, 334), kind)

    def test_prices_after_an_early_close(self):             # as on Christmas Eve
        d = samples.sp500()
        now = int(time.time())
        d.update(opens=now - 5 * 3600, closes=now - 90 * 60)
        d["day"]["time"] = [d["opens"] + 300 * k for k in range(len(d["day"]["time"]))]
        self.put("sp500", dict(d, as_of=now))
        s = show.SCENES["stocks"]()
        self.assertEqual(s.frame(s.frames - 1).shape, (H, W))

    def test_calendar_any_month(self):
        import datetime as dt
        for day in ((2026, 12, 31), (2027, 2, 1), (2027, 5, 3), (2027, 8, 15)):
            s = show.SCENES["calendar"](sample=True, when=dt.datetime(*day))
            for i in range(0, s.frames, 11):
                self.assertEqual(s.frame(i).shape, (H, W))

    def test_japanese_song(self):
        import kanji
        self.assertTrue(kanji.needed("\u30c7\u30a3\u30b9") and not kanji.needed("Caf\u00e9"))
        self.assertGreater(kanji.picture("\u30c7\u30a3\u30b9").sum(), 30)
        self.assertLessEqual(kanji.picture("\u30c7" * 50, width=200).shape[1], 200)
        self.put("sonos", dict(playing=dict(room="Living Room", artist="", title="\u30c7\u30a3\u30b9", album="", at_s=None, of_s=None, cover="pictures/sonos/gone.jpg")))
        self.assertEqual(show.SCENES["stereo"]().frame(3).shape, (H, W))

    def test_what_its_like_out(self):
        from scenes import comfort
        for warm, damp, word in ((14, -20, "Freezing"), (41, 38, "Cold"), (61, 55, "Cool"), (74, 55, "Nice"), (74, 68, "Muggy"), (90, 50, "Hot"), (95, 10, "Dry")):
            self.assertEqual(comfort.zone(warm, damp), word)
            inside = paint.shape([comfort.at(*c) for c in next(z[1] for z in comfort.ZONES if z[0] == word)])
            x, y = comfort.at(warm, damp)                    # the word and the graph agree
            self.assertTrue(inside[round(y) - 1, round(x)], word)
        w = samples.ALL["weather"]()
        for now in (dict(temperature_f=-15, dew_point_f=-30), dict(temperature_f=112, dew_point_f=84)):       # off the graph
            self.put("weather", dict(w, now=dict(w["now"], **now), recent=[]))
            scene = show.SCENES["comfort"]()
            self.assertEqual((scene.frame(90).shape, scene.stops()), ((H, W), 1))                               # there's nowhere for the knob to go
        self.put("weather", dict(w, now=dict(w["now"], dew_point_f=None)))
        with self.assertRaises(feeds.Nothing):
            show.SCENES["comfort"]()

    def test_comfort_is_a_page_of_the_weather(self):
        whole, page = show.SCENES["weather"](sample=True), show.SCENES["comfort"](sample=True)
        for t in (.2, 1., 5.):                              # the same, but for how far the crawl has got
            self.assertTrue((whole.slides[1](t)[60:300] == page.slides[0](t)[60:300]).all())

    def test_the_face_in_an_alert_holds_still(self):
        s = show.SCENES["alert"](sample=True)
        shots = set()
        for k in range(30):
            f = np.zeros((H, W), bool)
            s._draw(f, 0, k / 10)
            x, y, _, _ = s._place(0)
            shots.add(f[y + 4:y + 78, x + 14:x + 78].tobytes())
        self.assertEqual(len(shots), 1)

    def test_the_weathers_logo(self):
        import logos
        for what in ("clear", "partly", "cloudy", "windy", "fog", "rain", "storm", "snow", "ice"):
            for day in (True, False):
                shots = [logos.sky(what, day, k / 5) for k in range(40)]
                self.assertEqual({s.shape for s in shots}, {logos.BADGE})
                self.assertGreater(len({s.tobytes() for s in shots}), 1, (what, day))          # it moves
        self.assertFalse((logos.sky("rain") == logos.sky("clear")).all())

    def test_the_weathers_opening(self):
        import logos
        for name in ("weather", "comfort"):
            scene = show.SCENES[name]
            shots = [scene.splash(k / 10) for k in range(int(scene.splash_for * 10))]
            self.assertEqual({(ink.shape, mask.all()) for ink, mask in shots}, {((252, 372), True)})
        self.assertFalse((logos.weather(1)[0] == logos.weather(1, "Comfort")[0]).all())
        after = logos.weather(logos.CLEARS + .8)[0]         # dry, and the clouds are gone
        self.assertTrue(after[:180, 330:].all())

    def test_traffic_cams_is_under_construction(self):
        scene = show.SCENES["cams"]
        shots = [scene.splash(k / 30) for k in range(scene.splash_for * 30)]
        (h, w), = {ink.shape for ink, _ in shots}
        self.assertTrue(w + 12 <= W and h + 40 <= H)
        for part, n in ((slice(0, 88), 4), (slice(w - 88, w), 3)):                             # both men are at it
            self.assertGreaterEqual(len({ink[:, part].tobytes() for ink, _ in shots}), n - 1)
        self.assertEqual(len({ink[:, 92:w - 92].tobytes() for ink, _ in shots}), 1)            # and the sign isn't

    def test_an_app_loads_with_its_own_icon(self):
        import art
        import macui
        ours = {"trailways", "gta", "toasters", "happymac"}      # the driver, a larger palm tree, a toaster in the air, and a happier Mac
        for name, icon, _ in macui.ICONS:
            scene = show.SCENES.get(name)
            if scene is None or name in ours or getattr(scene, "splash", None) or not getattr(scene, "loading", None):
                continue
            for a, b in zip(art.bigger(icon), scene.loading[1]):
                self.assertTrue(np.array_equal(a, b), name)

    def test_any_chance_of_rain(self):
        scene = show.SCENES["weather"](sample=True)
        some = [p for p in scene.periods if p.get("rain_pct") is not None][:6]
        for pct in range(101):                              # 3% was once too little to draw
            scene.periods = [dict(p, rain_pct=pct) for p in some]
            self.assertEqual(scene._rain()[0].shape, (H, W))

    def test_the_knob_in_comfort(self):
        s = show.Show(["comfort"], sample=True)
        s.change = None
        for what, opened in (("right", False), ("right", False), ("down", True), ("down", False), ("left", False)):                # only a click has more to show
            s.key(what)
            self.assertEqual((s.tick()[0].shape, s.wheel["n"], s.wheel["open"]), ((H, W), 0, opened))

    def test_the_weather_has_everything(self):
        s = show.SCENES["weather"](sample=True)
        self.assertEqual(s.about.count("map"), 3)
        self.assertGreaterEqual(s.about.count("nothing"), 1)                           # the radar, which has nothing more to say
        n = s.about.index("nothing")
        self.assertTrue((s.pick(n, True, 1, 1) == s.pick(n, False, 1, 1)).all())
        self.assertAlmostEqual(s.from_top[-1], s.seconds, 0)
        only = {k: v for k, v in samples.ALL["weather"]().items()}
        only["now"] = dict(only["now"], dew_point_f=None)
        self.put("weather", only)                           # with nothing but the forecast, there's still a forecast
        s = show.SCENES["weather"]()
        self.assertEqual((s.about.count("map"), s.about.count("nothing")), (0, 0))
        for n in range(s.stops()):
            self.assertEqual(s.pick(n, True, 1, 1).shape, (H, W))

    def test_the_weather_map(self):
        today = dt.date(2026, 12, 26)
        square = lambda w, s, e, n: [[[w, s], [e, s], [e, n], [w, n], [w, s]]]
        day = lambda date, **k: dict(dict(date=date, fronts=[], centers=[], areas=[]), **k)
        m = fronts.Fronts([day("2026-12-25"), day("2026-12-26", areas=[dict(kind="rain", rings=square(-76, 39, -72, 42)), dict(kind="snow", rings=square(-120, 30, -110, 40))]),
                           day("2026-12-27", centers=[dict(kind="low", lon=-80., lat=41.), dict(kind="high", lon=-79.9, lat=41.), dict(kind="high", lon=-120., lat=41.)],
                               fronts=[dict(kind=k, path=[[-84, 38 + n], [-70, 38.5 + n]]) for n, k in enumerate(("cold", "warm", "occluded", "stationary", "trough"))] + [dict(kind="cold", path=[[-75, 40], [-75, 40]])])], today)
        self.assertEqual([m.title(n) for n in range(len(m.days))], ["Today\u2019s Map", "Sunday\u2019s Map"])                 # yesterday's is gone
        for n, here in enumerate(("rain", "dry")):
            f = m.look(paint.black(), n, 1.)
            self.assertEqual((f.shape, m.here, f[:fronts.BOX[1]].any()), ((H, W), here, False))
        self.assertTrue((m.look(paint.black(), 0, 1.) ^ m.look(paint.black(), 0, 1.2)).any())                                 # it falls
        cold, warm = paint.black(), paint.black()
        for f, kind in ((cold, "cold"), (warm, "warm")):
            with paint.pen(f) as d:
                fronts.teeth(d, [(100, 100), (300, 100)], kind)
            self.assertGreater(f[:98].sum(), 200)            # going right, left is up
            self.assertFalse(f[103:].any())

    def test_things_grow_and_shrink(self):
        from scenes import inflation
        d = samples.ALL["inflation"]()
        century, dollar, things = inflation.apps(d)
        for app in (century, dollar, things):
            for n in range(app.many):
                self.assertEqual(app.picture(2, n, 2).shape, (H, W))
        self.assertEqual((dollar.levels[0], round(dollar.levels[-1], 3), dollar.says(dollar.many - 1)), (1, d["times"], str(d["year"])))
        things.shows(2, len(things.things) - 1)             # from the last one round to the first
        self.assertEqual([things.auto(t)[0] for t in (1, inflation.EACH + 1)], [things.many - 1, 0])
        pic = things.pics["house"]
        big, small, speck = (inflation.sized(pic, k)[0].shape[0] for k in (1.5, .5, .001))
        self.assertTrue(big > pic[0].shape[0] > small > speck > 0)
        self.assertEqual([inflation.verdict(v)[:9] for v in (1.75, .6, 1.02, .004)], ["75% deare", "40% cheap", "Kept up w", "Practical"])
        self.assertEqual([inflation.money(v) for v in (.645, 6.761, 427400)], ["64\u00a2", "$6.76", "$427,400"])
        bare = inflation.apps(dict(d, things=[], rate_pct=-1.2, year_ago_pct=None))
        self.assertEqual(len(bare), 2)
        for app in bare:
            for age in (0, 3, 5.9):
                app.picture(age)

    def test_lights_and_lifts_whatever_there_is(self):
        night = dict(date="2020-01-01", title="Signature White", why="", colors=["white"])
        for nights in ([night], [dict(night, title="A Very Long Name For Quite A Lot Of Colors At Once, Sparkling", why="In honor of " + "somebody or other " * 9, colors=["red", "orange", "teal", "plaid", "pink"])]):
            self.put("tower", dict(nights=nights))
            s = show.SCENES["tower"]()
            for i in range(0, s.frames, 20):
                s.frame(i)
        self.put("tower", dict(nights=[]))
        with self.assertRaises(feeds.Nothing):
            show.SCENES["tower"]()
        out = dict(station="A Station With A Very Long Name Indeed-Somewhere Av", lines=list("ABCDEFGJLMNQ") + ["LIRR"], kind="elevator", where="", since=None, until=None, why="")
        now = int(time.time())
        for data in (dict(subway=[]), dict(subway=[out, dict(out, kind="escalator", since=now - 9e6, until=now + 9e6, why="Capital Replacement")] * 30, worst=[], boroughs={}, near=0, have={}, days=30)):
            self.put("lifts", data)
            s = show.SCENES["lifts"]()
            for i in range(0, s.frames, 11):
                s.frame(i)

    def test_toasters_never_fly_through_each_other(self):
        from scenes import toasters
        s, kinds, stuck, around = show.SCENES["toasters"](), set(), 0, 0
        for i in range(0, 30 * 90):
            while s.i < i:
                s._step()
            for k, a in enumerate(s.flock):
                kinds.add(a["kind"])
                stuck, around = stuck + (a["stuck"] > 0), around + (a["around"] != 0)
                for b in s.flock[:k]:
                    self.assertFalse(abs(a["x"] - b["x"]) < toasters.BOX_W and abs(a["y"] - b["y"]) < toasters.BOX_H, (i, a, b))
        self.assertEqual(kinds, {"toast", "toaster", "hurry", "friend"})
        self.assertTrue(stuck and around)

    def test_the_inspector_deals_every_place_once(self):
        kind = show.SCENES["inspections"]
        with mock.patch.object(kind, "first", -inspections.VISIT), mock.patch.object(kind, "deck", {}):
            s, orders = kind(sample=True), []
            many = len(s.cases)
            for _ in range(3):
                seen = []
                while len(seen) < many:
                    s.begin()
                    seen += [s.cases[(s.first + k) % many]["name"] for k in range(inspections.VISIT)][:many - s.first]
                self.assertEqual(sorted(seen), sorted(c["name"] for c in s.cases))
                self.assertEqual([c["name"] for c in kind(sample=True).cases], [c["name"] for c in s.cases])       # new data doesn't shuffle them
                orders.append(seen)
            if many > 6:
                self.assertFalse(orders[0] == orders[1] == orders[2])

    def test_screen_savers_only_come_when_asked(self):
        self.assertIn("toasters", show.SAVERS)
        self.assertEqual(len(show.SAVERS), 9)
        for mixed in (False, True):
            s = show.Show(["moon", *show.SAVERS, "notice"], sample=True, mixed=mixed)
            for _ in range(8):
                k, scene = s._next(s.k)
                s._switch(k, scene)
                self.assertNotIn(scene.name, show.SAVERS)
        s.change, before, seen = None, s.scene.name, []
        for _ in range(12):
            s.press("saver")
            seen.append(s.saver["scene"].name)
            s.tick()
            s.press("up")                                    # it only wakes it up
            self.assertEqual((s.saver, s.list, s.scene.name), (None, None, before))
        self.assertEqual(sorted(seen[:9]), sorted(show.SAVERS))                       # each one once, in no special order
        s.press("saver")
        on = lambda: s.saver["scene"].name
        first = on()
        s.press("right")
        second = on()
        self.assertNotEqual(first, second)
        self.assertGreater((s.tick()[0] ^ s.shown).sum(), 300)                     # and it says which
        s.press("down")
        self.assertNotIn(on(), (first, second))
        s.press("left"); s.press("left")
        self.assertEqual(on(), first)
        s.tick()
        self.assertEqual(on(), first)
        s.saver["since"] -= show.SAVE_FOR + 1                # five minutes later
        s.tick()
        self.assertEqual(on(), second)
        s.press("down-hold")
        self.assertIsNone(s.saver)
        self.assertGreater(len({show.Show(["moon"], sample=True).savers[1] for _ in range(20)}), 2)
        s.press("up")
        s.list.update(folder=[g for g, _ in s.list["groups"]].index("Screen Savers"), at=0)
        s.press("up")
        self.assertEqual((s.saver["scene"].name, s.list, s.recent), (show.SAVERS[0], None, []))

    def test_screen_savers_draw_for_ten_minutes(self):
        for name in part(show.SAVERS):
            with self.subTest(name):
                s = show.SCENES[name]()
                lit = [s.frame(i).mean() for i in range(0, s.frames, 37)]
                self.assertLess(sorted(lit)[-8], .5)         # easy on the tube, but for a blink
                self.assertTrue((s.frame(5) == show.SCENES[name]().frame(5)).all())

    def test_the_happy_mac_and_the_corners(self):
        """It looks surprised on the way into a corner, and the screen blinks only if it gets within five dots."""
        s, w, h = HappyMac(), W, H
        s._last_hit(5 * 60 * s.fps)
        self.assertGreater(len(s.hits), 3)
        blinks, faces = [], set()
        for i in range(s.hits[1] + 60):
            f = s.frame(i)
            if f.mean() > .5:
                blinks.append(i)
            self.assertLessEqual(s._at(i)[0], s.far[0]); self.assertLessEqual(s._at(i)[1], s.far[1])
        self.assertTrue(blinks)
        for i in blinks:
            hit = max(k for k in s.hits if k <= i)
            self.assertLess(i - hit, 30)
            self.assertLessEqual(max(s._off(hit)), 5)
        x, y = s._at(s.hits[0] - 8)                         # on its way in
        self.assertTrue((s.frame(s.hits[0] - 8)[y:y + 99, x:x + 75] == art.happy_mac("surprised", 3)[0])[art.happy_mac("surprised", 3)[1]].all())
        near = lambda i: np.hypot(*s._off(i))
        heading = [i for i in range(9000) if s._heading(i)]
        self.assertTrue(all(near(i + 3) < near(i) or near(i) < 30 for i in heading))                          # never on its way out
        passing = [i for i in range(9000) if near(i) < s.CLOSE and i not in set(heading)]
        self.assertGreater(len(passing), len(heading) / 2)   # and it often goes by one without a second look
        for hit in s.hits:
            self.assertTrue(s._heading(hit - 15))
        self.assertFalse((art.happy_mac("surprised")[0] == art.happy_mac()[0]).all())

    def test_the_city_has_two_sides(self):
        """Every building's roofline leans two ways: that's the perspective."""
        s = NightLights()
        outline, _ = s._block(np.random.default_rng(1), 0, 200, 50, 40, 150, .6)
        slopes = [np.sign((q[2][1] - q[1][1]) / (q[2][0] - q[1][0])) for q in outline]
        self.assertEqual(sorted(slopes), [-1, 1])

    def test_the_planets_are_where_they_were(self):
        """Known places, from almanacs: the great conjunction of 2020, and the total eclipse over New York State in 2024."""
        t = dt.datetime(2020, 12, 21, 18, tzinfo=dt.timezone.utc)
        p = sky.planets(t)
        self.assertLess(abs(p["jupiter"][0] - p["saturn"][0]), .3)
        self.assertLess(abs(p["jupiter"][1] - p["saturn"][1]), .3)
        t = dt.datetime(2024, 4, 8, 19, 25, tzinfo=dt.timezone.utc)
        self.assertLess(abs(sky.planets(t)["sun"][0] - 17.6), .5)
        self.assertLess(abs(sky.planets(t)["sun"][1] - 7.5), .3)

    def test_the_star_quiz(self):
        """All year round: what it asks about is up, where it says, and one of the three names is right."""
        for month in range(1, 13):
            for hour in (3, 12, 21):
                s = Planetarium(when=dt.datetime(2027, month, 11, hour, tzinfo=ZONE))
                now = s._tonight()
                self.assertLess(sky.where_is(*sky.planets(now["t"])["sun"], now["t"])[0], -7)
                if hour != 21:                              # by then it depends on the time of year
                    self.assertEqual(now["live"], hour == 3)
                self.assertEqual(len(now["quiz"]), 8)
                for name, az, alt, choices in now["quiz"]:
                    self.assertGreater(alt, 10)
                    self.assertEqual((choices.count(name), len(set(choices))), (1, 3))
        for name, (ra, dec, mag, group, *_) in planetarium.STARS.items():             # and they're all in the catalog
            a = sky.STARS
            near = np.hypot((a[:, 0] - ra) * np.cos(np.radians(dec)), a[:, 1] - dec) < .15
            self.assertTrue((abs(a[near, 2] - mag) < .6).any(), name)
            self.assertIn(group, planetarium.figures())

    def test_the_sky_goes_all_the_way_round(self):
        s = Planetarium(when=dt.datetime(2026, 12, 26, 14, 5, tzinfo=ZONE))
        self.assertEqual(s._clock(), ("9 PM", "tonight"))
        self.assertEqual(Planetarium(when=dt.datetime(2026, 12, 26, 22, 7, tzinfo=ZONE))._clock(), ("10:07 PM", ""))
        faced = [(s._sky(90, t), s.facing)[1] for t in (0, planetarium.ROUND, 20, 40, planetarium.SKY - 1)]
        self.assertEqual(faced[:2], [90, 90])
        self.assertEqual(faced[2], 90 + 18 * planetarium.TURN)
        self.assertGreater(planetarium.SKY, planetarium.ROUND + 360 / planetarium.TURN)                 # there's time for all of it
        letter = lambda f, x: f[planetarium.COMPASS - 12:planetarium.COMPASS + 14, x - 16:x + 16]
        shapes = {letter(s._sky(a, 0), 256).tobytes() for _, a in planetarium.WAYS}                     # N, E, S and W, each in the middle when we look that way
        self.assertEqual(len(shapes), 4)
        first = s.cards.index(("sky", 0))
        with mock.patch("scenes.planetarium.time.monotonic") as clock:
            clock.return_value = 100.

            def after(seconds):                             # which way it's looking, once it's had that long to get there
                for _ in range(round(seconds * 10)):
                    clock.return_value += .1
                    s.pick(first, False, 0, 0)
                return s.facing
            for facing, way, to in ((0, 1, 18), (0, -1, 342), (93, 1, 108), (93, -1, 90), (355, 1, 0)):          # the knob goes on from where it's looking
                s.aim, s.facing = None, facing
                s.turn(first, way)
                self.assertAlmostEqual((after(2) - to + 180) % 360, 180, places=2, msg=str(facing))
            s.aim, s.facing = None, 0
            seen = []
            for n in range(20):                             # 20 clicks, a tenth of a second apart, and never a jump
                s.turn(first, 1)
                seen.append(after(.1))
            self.assertLess(max((b - a) % 360 for a, b in zip(seen, seen[1:])), 19)
            self.assertAlmostEqual((after(3) + 180) % 360, 180, places=2)                              # all the way round
            self.assertAlmostEqual(s.aim, 360)
            self.assertGreater(after(planetarium.REST), planetarium.TURN)                              # left alone, it goes on by itself
            s.jump(s.cards.index(("home", 0)))
            self.assertEqual((s._pick(first, 0, 0), s.facing)[1], 0)
        s.pick(first, False, 0, 0)
        self.assertEqual(s.hands, planetarium.SKY)

    def test_the_planetariums_chapters(self):
        """A press opens a chapter, the knob stays in it, and a press there goes back to the contents."""
        s = show.Show(["planetarium", "moon"], sample=True)
        s.change = None
        kind = lambda: s.scene.cards[s.wheel["n"]][0]
        s.key("right")
        self.assertNotEqual(kind(), "home")
        s.wheel["n"] = 1
        s.key("right")
        where = s.wheel["n"]
        s.wheel["n"] = 2
        s.key("down")
        self.assertEqual(s.scene.cards[s.wheel["n"]], ("quiz", 0))
        s.key("down")
        self.assertEqual(s.scene.cards[s.wheel["n"]], ("answer", 0))
        s.key("down")
        self.assertEqual(s.scene.cards[s.wheel["n"]], ("quiz", 1))
        for _ in range(9):
            s.key("right")
            self.assertEqual(kind(), "quiz")
        s.wheel["n"] = s.scene.cards.index(("answer", 7))    # the last one goes back to the contents
        s.key("down")
        self.assertEqual(s.wheel["n"], 2)
        for _ in range(7):
            s.key("left")
            self.assertEqual(kind(), "home")
        s.scene.visitors = visitors.Visitors()
        s.start = time.time() - s.scene.seconds + 1          # about to leave
        s.press("down-hold")                                 # and holding calls the saucer, without going anywhere
        s.tick()
        self.assertTrue(s.scene.visitors.now and s.wheel)
        s.wheel = None
        self.assertGreater(s.start + s.scene.seconds - time.time(), 10)

    def test_visitors_to_the_planetarium(self):
        """About five minutes on the screen from one saucer to the next, two in twenty for the dogcow and one to build, and shooting stars in between."""
        v, clock, sky_ = visitors.Visitors(3), [0.], np.zeros((H, W), bool)
        came, stars, was, now = [], 0, False, None
        with mock.patch.object(visitors.time, "monotonic", lambda: clock[0]):
            while len(came) < 40:
                clock[0] += .5
                f = v.over(sky_, "sky", 60, 250)
                if v.now and v.now != now:
                    came.append((v.now[0], v.now[1]))
                now = v.now
                lit = f.any() and not v.now
                stars, was = stars + (lit and not was), lit
            gaps = np.diff([t for t, _ in came])
            self.assertTrue((gaps > 250).all() and (gaps < 350).all())
            self.assertEqual([[sum(what == w for _, what in part) for w in ("look", "take", "build")] for part in (came[:20], came[20:])], [[17, 2, 1]] * 2)
            self.assertGreater(stars, 120)
            clock[0] += 900                                  # away for a while: that doesn't count, and nobody waited
            seen = v.seen
            v.over(sky_, "sky", 60, 250)
            self.assertEqual((v.now, v.seen), (None, seen))
            v.seen = v.saucer = v.saucer + 1
            v.over(sky_, "planet", 60, 0); self.assertIsNone(v.now)         # only over a sky, and only if there's time
            v.over(sky_, "sky", 5, 250); self.assertIsNone(v.now)
            v.over(sky_, "sky", 60, 250); self.assertTrue(v.now)
            v.call()
            self.assertFalse(v.called)                       # there's one here
            v.now = None
            v.call()
            self.assertTrue(v.over(sky_, "planet", 1, 0) is not sky_ and v.now)       # called, it comes to any card
        self.assertFalse(sky_.any())                         # it draws on a copy
        site = lambda t: (visitors.build(f := sky_.copy(), t), f[:297, 252:493])[1]
        stones = lambda t: site(t).sum()
        self.assertTrue(stones(2) < stones(5) < stones(8) < stones(10.3) and stones(21.95) < stones(18) / 5)
        done = site(10.3)[157:]                              # all there, before they sign it: straight sides, two alike, up to a point
        wide = done.sum(1).astype(int)
        self.assertEqual((set(np.diff(wide[:110])), wide[0], wide[-1]), ({0, 2}, 1, 239))                                     # lower down there's a ray gun next to it
        self.assertLess((done ^ done[:, ::-1]).sum(), 300)
        signed = site(18)[157:]
        self.assertTrue((done & ~signed).sum() > 800 and not (signed & ~done)[20:].any())                                      # cut into the stone, and only there
        self.assertLess((signed ^ signed[:, ::-1]).sum(), 500)
        self.assertGreater(planetarium.SKY, max(visitors.LASTS.values()) + 1)          # or it could never come by itself
        ground = lambda t: (visitors.abduct(f := sky_.copy(), t), f[240:].any())[1]
        self.assertEqual([bool(ground(t)) for t in (1, 2, 3.5, 5, 6.6, 8.5)], [False, True, True, True, False, False])            # it hops in, and it's gone

    def test_the_bus(self):
        """Buses that have left aren't offered, wherever we are in the timetable, and when it runs out so does the app."""
        s = show.SCENES["trailways"](sample=True)
        first = s._next("north")[0]
        short = dict(first, stops=first["stops"][:-1])       # two at the same time, and one stops short of the village
        with mock.patch.object(s, "_next", return_value=[short, first, short]):
            self.assertEqual(s._times("north"), [first])
        s.when = dt.datetime.fromtimestamp(first["leaves"] + 1)
        self.assertGreater(s._next("north")[0]["leaves"], first["leaves"])
        s.frame(0), s.frame(s.frames - 1)
        s.when = dt.datetime.fromtimestamp(first["leaves"]) + dt.timedelta(days=30)
        s.frame(0), s.frame(s.frames - 1)
        self.assertEqual(s._next("south"), [])
        self.assertIn("Run", trailways.quip(20, "north"))
        self.assertEqual((trailways.soon(5), trailways.soon(65), trailways.soon(900)), ("in 5 min", "in 1 h 05", ""))

    def test_holding_a_knob_goes_back(self):
        s = show.Show(["launch", "stocks", "moon"], sample=True)
        self.assertTrue(wait(s, lambda: not s.change))
        s.press("up")
        s.press("down-hold")                                 # puts the apps away
        self.assertIsNone(s.list)
        s.press("down-hold")                                 # nothing to go back from
        self.assertIsNone(s.wheel)
        s.press("right"); s.press("down")
        self.assertTrue(s.wheel["open"])
        s.press("down-hold")
        self.assertFalse(s.wheel["open"])
        s.wheel["moved"] -= 60; s.tick()
        self.assertFalse(s.wheel and s.wheel["open"])        # and it stays closed
        s.press("down-hold")
        self.assertEqual((s.wheel, s.i), (None, 0))
        s.press("power"); s.press("down-hold")
        self.assertFalse(s.off)                              # it only wakes it up

    def test_the_list_of_apps_opens_where_it_was(self):
        s = show.Show(["moon", "iss", "numbers", "notice"], sample=True)
        self.assertTrue(wait(s, lambda: not s.change))
        where = lambda: (s.list["groups"][s.list["folder"]][0], s._picked())
        s.key("pagedown")
        while where()[0] != "Space":                        # the left knob goes by folders
            tab = where()[0]
            s.key("pagedown")
            self.assertNotEqual(where()[0], tab)
        while where() != ("Space", "iss"):                  # and the right one by apps
            s.key("right")
            self.assertEqual(where()[0], "Space")
        s.key("up")
        self.assertTrue(wait(s, lambda: s.scene.name == "iss" and not s.change))
        s.key("pagedown")
        self.assertEqual(where(), ("Space", "iss"))
        s.list = None
        s.go(1)                                             # also once another one's on
        self.assertTrue(wait(s, lambda: s.scene.name == "numbers" and not s.change))
        s.key("up")
        self.assertEqual(where(), ("Space", "iss"))
        while where()[0] != "Recents":
            s.key("pageup")
        s.key("up")                                         # one that's opened from the recent ones goes back to those
        self.assertTrue(wait(s, lambda: s.scene.name == "iss" and not s.change))
        s.key("up")
        self.assertEqual(where()[0], "Recents")

    def test_the_wheels_turn_with_the_knobs(self):
        s = show.Show(["moon", "iss", "numbers"], sample=True)
        self.assertTrue(wait(s, lambda: not s.change))
        now, around = time.time(), show.AROUND
        with mock.patch.object(show.time, "time", lambda: now):
            s.key("pagedown")
            l = s.list
            self.assertEqual([(g, [n for n, _ in apps]) for g, apps in l["groups"]], [("Space", ["moon", "iss"]), ("Japan", ["numbers"])])
            self.assertEqual((l["folder"], l["at"], s._going()), (0, 0, (0, 0, 0)))
            for key, place, going in (("right", (0, 1), (0, 1)), ("right", (0, 0), (0, 1)), ("left", (0, 1), (0, -1)),                # round and round in one folder
                                      ("pagedown", (1, 0), (1, around)), ("right", (1, 0), (0, 1)), ("pagedown", (0, 0), (1, around)), ("pageup", (1, 0), (-1, -around))):
                s.key(key)
                self.assertEqual((l["folder"], l["at"], s._going()[:2]), (*place, going))
                now += .1
                self.assertEqual(s._going()[2] != 0, abs(going[1]) == around)                  # that fast, it's a blur
                self.assertLess(abs(s._going()[1]), abs(going[1]))
                now += show.WHIRL
                self.assertEqual([abs(k) for k in s._going()], [0, 0, 0])
            s.key("right"); s.key("right")                  # faster than it turns: it has further to go
            self.assertEqual(s._going()[:2], (0, 2))
            s.key("pagedown"); now += .1
            left, right, _ = s._going()
            s.key("right")                                  # and in the middle of a blur, it only goes on a little longer
            self.assertAlmostEqual(s._going()[0], left)
            self.assertAlmostEqual(s._going()[1], right + 1)

    def test_the_last_app_opened_outlives_a_restart(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(show, "KEEP", os.path.join(folder, "settings.json")):
            s = show.Show(["moon", "iss", "numbers"])
            s.came = "Space", "iss"
            s._keep()
            s = show.Show(["moon", "iss", "numbers"])
            s.change = None
            s.key("up")
            self.assertEqual((s.list["groups"][s.list["folder"]][0], s._picked()), ("Space", "iss"))
            for odd in ("x", [1], ["Space", "gone"], ["Space", ["moon"]]):
                with open(show.KEEP, "w") as f:
                    json.dump(dict(came=odd, pins=["moon"]), f)
                show.Show(["moon", "iss"]).key("up")        # an odd file is no trouble

    def test_favorites_are_the_last_ones_opened(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(show, "KEEP", os.path.join(folder, "settings.json")):
            with open(show.KEEP, "w") as f:
                json.dump(dict(muted=True, quiet=None, recent=["gone", "moon", "numbers"]), f)
            s = show.Show(["numbers", "notice", "moon"])
            self.assertEqual((s.muted, s.recent), (True, ["moon", "numbers"]))
            s.change = None
            s.press("up")
            self.assertEqual((s.list["groups"][s.list["folder"]][0], s.list["at"]), ("Recents", 0))               # the last one that isn't on now
            self.assertGreater((s.tick()[0] ^ s.shown).sum(), 3000)
            s.key("pageup"); s.key("pagedown")
            self.assertEqual((s.list["folder"], s.list["at"]), (0, 0))
            s.key("up")
            self.assertEqual((s.list, s.recent), (None, ["moon", "numbers"]))
            with open(show.KEEP) as f:
                kept = json.load(f)
            self.assertEqual((kept["muted"], kept["recent"], [n for n, _ in kept["picks"]]), (True, ["moon", "numbers"], ["moon"]))
            self.assertEqual([n for n, _ in show.Show(["numbers", "moon"]).mix.picks], ["moon"])

    def _notices(self, *some):
        now = int(time.time())
        return [dict(dict(id=f"n{k}", title="", text="Dinner", priority=3, sent=now - 60 * k, until=now + 9999, icon=None, font=None, click=None, picture=None), **m) for k, m in enumerate(some)]

    def test_the_notice_board(self):
        import clip
        from scenes import notice
        cat = Image.new("L", (300, 200), 128)
        found = self._notices(dict(text="\U0001f355"), dict(text="A " * 300, title="Long"), dict(priority=5, icon="moof", font="san francisco"), dict(click="https://example.com/"), dict(picture="pictures/message/a.png"),
                              dict(picture="pictures/message/gone.png", text=""), dict(text="W" * 90, font="No Such Font", icon="no such icon", title="W" * 90), dict(priority=4, click="https://example.com/" + "a" * 260), dict())
        with mock.patch("feeds.notices", return_value=found), mock.patch("feeds.picture", side_effect=lambda n: cat if "a.png" in n else (_ for _ in ()).throw(OSError("gone"))):
            s = show.SCENES["notice"](sample=True)
            self.assertEqual([m["id"] for m in s.notices], ["n2", "n7", "n0", "n1", "n3", "n4", "n5", "n6", "n8"])                 # priority first, then the newest
            self.assertEqual((s.stops(), len(s.slides)), (9, notice.FIRST))
            for n in range(9):
                for opened in (False, True):
                    self.assertEqual(s.pick(n, opened, 9, 6).shape, (H, W))
            blinks = lambda n: len({s._show(n, 20 + k / 8).tobytes() for k in range(8)}) > 1
            self.assertEqual([blinks(n) for n in (0, 1, 2)], [True, True, False])
            more = [n for n in range(9) if s.more(n, 5) is not None]
            self.assertEqual([s.notices[n]["id"] for n in more], ["n1", "n3", "n4", "n6"])       # the long ones, the code and the picture. One address is too long for a code
            for time_ in tour.TIMES:
                t = tour.plan(s, time_, s.seconds)[0]
                t and [t.frame(k) for k in range(0, t.frames, 97)]
        with mock.patch("feeds.notices", return_value=[]):
            with self.assertRaises(feeds.Nothing):
                notice.Notice(sample=True)
            moon = notice.Notice(sample=True, always=True)  # as on its own web page
            self.assertEqual((len(moon.notices), moon.question(0), moon.more(0, 3)), (2, None, None))
        self.assertGreater(len(notice.engravings()), 150)

    def _reads(self, s, screens=2):
        """Something long is open: the knob goes down to its end and back up to the top, and never on to the next thing."""
        from scenes import reader
        look = lambda: (time.sleep(.27), s.tick()[0].copy())[1]
        s.tick()
        n, top = s.wheel["n"], look()
        self.assertGreater(s.reading.far, 0)
        s.key("right")
        seen = [top, look()]
        self.assertFalse((seen[0] == seen[1]).all())
        self.assertTrue((seen[1] == look()).all())          # and it stays where it was put
        for _ in range(s.reading.far // reader.STEP + 3):
            s.key("right")
        look()
        self.assertEqual((s.reading.here, s.wheel["n"], s.wheel["open"]), (s.reading.far, n, True))
        for _ in range(s.reading.far // reader.STEP + 3):
            s.key("left")
        self.assertTrue((look() == top).all())
        self.assertEqual((s.reading.here, s.wheel["n"], s.wheel["open"]), (0, n, True))
        s.wheel["when"] -= show.HANDS + 1                   # it's left there for as long as it takes to read
        s.tick()
        self.assertEqual(s.wheel["open"], s.reading.long > show.HANDS + 1)

    def test_the_knob_scrolls_what_is_long(self):
        from scenes import reader
        long = "The boiler will be off on Tuesday from nine until three, while somebody replaces a valve. " * 14
        now = int(time.time())
        with mock.patch("feeds.notices", return_value=self._notices(dict(text="Lunch", click="https://example.com/"), dict(text=long))):
            s = show.Show(["notice", "numbers"])
            s.change = None
            s.key("down"); s.tick()
            self.assertIsNone(s.reading)                    # a code isn't long, so the knob goes on
            s.key("right"); s.tick()
            self.assertEqual((s.wheel["n"], s.wheel["open"], s.reading.down(time.time() - s.wheel["moved"])), (1, True, 0))    # and the next one begins at the top
            self._reads(s)
            s.key("down"); s.tick()
            self.assertEqual((s.wheel["open"], s.reading), (False, None))
            s.key("right"); s.tick()
            self.assertEqual(s.wheel["n"], 0)               # closed, the knob is for the notices again
        self.put("message", dict(latest=None, notices=[], urgent=dict(title="Boiler", text=long, sent=now, until=now + 600)))
        self.put("moon")
        s = show.Show(["alert", "numbers"], skip=True)
        s.told |= {b[0] for b in alarms.standing()}
        s.change, s.popped = None, {b[0]: (now, now) for b in alarms.standing()}
        self.assertEqual(s.scene.stops(), 1)
        s.key("right")                                      # it's the only one, so that opens it
        self.assertTrue(s.wheel["open"])
        s.wheel["moved"] -= .4
        self._reads(s)
        page = reader.Scroll(100)
        self.assertEqual([page.down(t) for t in (0, 4, 6, 99)], [0, 0, 30, 100])
        page.begin(9)
        self.assertEqual([page.down(t) for t in (9, 13, 15)], [0, 0, 30])
        self.assertFalse(reader.Scroll(0).turn(1))

    def test_the_knob_scrolls_a_sign_and_then_goes_on(self):
        from scenes import reader
        s = show.Show(["departures"], sample=True)
        s.change = None
        s.scene.signs = [(t, np.zeros((900, W), bool)) for t, _ in s.scene.signs]
        s.key("down"); s.tick()
        first = s.wheel["n"]
        self.assertEqual(first, s.scene.boards)
        turns = 0
        while s.wheel["n"] == first and turns < 40:
            s.key("right"); s.tick(); turns += 1
        self.assertEqual((s.wheel["n"], turns), (first + 1, -(-s.reading.far // reader.STEP) + 1))
        self.assertEqual(s.reading.here, 0)                 # the next one's from the top
        s.key("left"); s.tick()
        self.assertEqual((s.wheel["n"], s.reading.here), (first, 0))

    def test_every_long_page_scrolls(self):
        """Whichever app it's in."""
        from scenes import reader
        tall = reader.Page.__init__
        def longer(page, title, head, under, rows, photo=None, link=None):
            tall(page, title, head, under, [*rows, *["More of the same, and then some."] * 30], photo, link)
        found = set()
        with mock.patch.object(reader.Page, "__init__", longer):
            for name in ("streets", "oem", "lookup", "scotus", "tracker", "astronauts", "volcanoes", "alert"):
                s = show.Show([name], sample=True)
                s.change = None
                for n in range(s.scene.stops()):
                    now = time.time()
                    s.wheel = dict(n=n, open=True, turned=False, began=now - 1, moved=now - 1, when=now)
                    s.tick()
                    if s.reading:
                        s.key("right"); s.tick()
                        self.assertEqual((s.wheel["n"], s.wheel["open"], s.reading.hand[1]), (n, True, reader.STEP), name)
                        found.add(name)
                        break
        self.assertEqual(len(found), 8, found)

    def test_a_notice_arrives_every_way_there_is(self):
        import engraved
        from scenes import notice
        long = "The boiler will be off on Tuesday from nine until three, while somebody replaces a valve. " * 2
        with mock.patch("feeds.notices", return_value=self._notices(dict(), dict(text=long), dict(text="Lunch", title="Soon", priority=4))):
            s = notice.Notice(sample=True)
        ways = [*sorted(engraved.WAYS), "stamp"]
        for k, way in enumerate(ways):
            for n in range(3):
                s.plans[n].update(way=way, words=("pen", "stamp", "point", "visit")[k % 4], who=sorted(notice.PEOPLE)[k % 5], wipe=n > 0)
                for t in np.arange(k * .07, s.lasts[n] / s.fps, 1.3):
                    self.assertEqual(s._show(n, t).shape, (H, W))
        n = next(n for n, m in enumerate(s.notices) if len(m["text"]) > 90)
        s.plans[n].update(words="pen", wipe=False, way="hop")
        x, y = notice.CARD
        words = [(~s._show(n, t)[y + 12:y + 150, x + 14:x + 100]).sum() for t in (0, s._write(s.notices[n]) + .69)]
        self.assertGreater(words[1], words[0] + 300)        # they've been written
        came = s._write(s.notices[n]) + .7 + notice.COME + notice.READ + notice.GLASS + notice.GROW
        same = lambda t: s._show(n, t) == s._card(n)[0]
        self.assertFalse(same(came + 3)[120:300, 180:460].all())                            # and then the glass came
        self.assertTrue(same(came + 3)[66:84, 180:480].all())                               # with the top of the card still there behind it
        self.assertTrue(same(s.lasts[n] / s.fps - .1)[60:300, 180:480].all())                # and it's gone again before the next one
        for way in engraved.WAYS.values():                  # everything ends up in its place, the right way up
            x, y, turn, size = way(1.)
            self.assertTrue(abs(x) < 1.5 and abs(y) < 1.5 and min(turn % 360, -turn % 360) < 1.5 and abs(size - 1) < .02, way)
        plans = s.plans
        s.begin()
        self.assertIs(s.plans, plans)                       # not seen yet
        s.begin()
        self.assertIsNot(s.plans, plans)

    def test_a_picture_by_name_goes_over_the_code(self):
        from scenes import notice
        link = "https://example.com/"
        with mock.patch("feeds.notices", return_value=self._notices(*(dict(click=link, icon=i) for i in (None, "moof", "engraved duck", "nonsense")))), mock.patch("feeds.moon", return_value=feeds.moon(sample=True)):
            s = notice.Notice()
        tall = [len(s._beside(n)[0][0]) for n in range(4)]
        self.assertTrue(tall[1] > tall[0] + 40 and tall[2] > tall[0] + 40 and tall[3] == tall[0], tall)
        self.assertLessEqual(max(tall), notice.BESIDE[3])

    def test_the_page_of_pictures(self):
        import clip, gallery
        from scenes import notice
        some = gallery.everything()
        every = {n: names for part in some.values() for n, names in part.items()}
        self.assertEqual(sum(map(len, some.values())), len(every))                      # no name means two of them
        self.assertTrue(all(any(name in names for names in every.values()) for name in [*clip.CAIRO, *clip.OTHERS]))
        self.assertEqual(len(list(some.values())[-1]), len(notice.engravings()))
        self.assertIn('data-name="moof"', gallery.page())
        self.assertNotIn('data-name="dogcow"', gallery.page())                          # it's the same one, and can be found by that
        for name in random.sample(sorted(every), 12) + ["duck", "engraved duck"]:
            self.assertLessEqual(max(Image.open(io.BytesIO(gallery.picture(name))).size), gallery.SIZE, name)
            self.assertTrue(clip.icon(name) or notice.asked(name), name)                # a notice would get it too
        self.assertNotEqual(gallery.picture("duck"), gallery.picture("engraved duck"))
        self.assertIsNone(gallery.picture("../serve"))

    def test_a_code_is_shown_on_its_card(self):
        from scenes import notice
        card = notice.in_hand(notice.CLOSE, notice.CLOSE_AT)
        x0, y0, x1, y1 = notice.CLEAR
        self.assertTrue(card[y0:y1, x0:x1].all())           # there's room
        with mock.patch("feeds.notices", return_value=self._notices(dict(click="https://example.com/"), dict(click="https://example.com/", picture="p"))), mock.patch("feeds.picture", return_value=Image.new("L", (300, 200), 90)), \
                mock.patch("feeds.moon", return_value=feeds.moon(sample=True)):
            s = notice.Notice()
            for n in range(2):
                f = s.pick(n, True, 3, 3)
                self.assertTrue((f != card)[y0:y1, x0:x1].any())
                f = f.copy(); f[y0:y1, x0:x1] = True
                self.assertTrue((f == card).all())          # its edge, and the thumb

    def test_a_notice_is_thrown_away(self):
        with mock.patch("feeds.notices", return_value=self._notices(dict(), dict(text="Lunch"))), mock.patch("feeds.throw_away", return_value=False) as gone:
            s = show.Show(["notice", "numbers"])
            s.change = None
            s.key("right")
            s.press("down-hold"); s.tick()
            self.assertEqual([r.words for r in s.asking["rows"]], ["Add More\u2026", "Throw This Away\u2026"])
            s.key("right"); s.key("down"); s.tick()
            self.assertEqual((s.asking["ask"][0], s.asking["at"]), ("Throw this notice away?", 0))         # on Cancel
            s.key("down")
            self.assertIsNone(s.asking)
            gone.assert_not_called()
            for works, left in ((False, 2), (True, 1)):
                gone.return_value = works
                s.press("down-hold"); s.key("right"); s.key("down"); s.key("right"); s.tick(); s.key("down")
                s.tuning.join(5)
                s.tick()
                self.assertEqual((s.note[0], len(s.scene.notices)), ("Done" if works else "That didn\u2019t work", left))
            board = s.scene
            s.press("down-hold"); s.key("right"); s.key("down"); s.key("right"); s.tick(); s.key("down")
            s.tuning.join(5)
            self.assertTrue(wait(s, lambda: s.scene.name == "numbers"))               # that was the last one, so on to the next app
            self.assertEqual((board.spent, len(board.notices), [c[0][0] for c in gone.call_args_list]), (True, 1, ["n1", "n1", "n0"]))

    def test_where_to_add_more(self):
        import qr
        for name, part in (("notice", "notices"), ("tracker", "flights"), ("lottery", "lotto"), ("stocks", "stocks"), ("moon", "")):          # each has its own part of the page
            self.assertEqual(show.where_to_add(name), show.ADD + f"?{part}" * bool(part))
            self.assertIsNotNone(qr.picture(show.where_to_add(name), 262))
        for name in ("notice", "tracker", "lottery"):
            s = show.Show([name], sample=True)
            s.change = None
            s.press("down-hold")
            self.assertEqual(s.asking["rows"][0].words, "Add More\u2026")
            before = s.tick()[0]
            s.key("down")
            self.assertTrue(s.asking["card"])
            self.assertGreater((s.tick()[0] ^ before).sum(), 9000)
            s.press("down-hold")
            self.assertIsNone(s.asking)

    def test_an_empty_app_stays_away_and_says_so(self):
        from scenes import notice
        self.assertLessEqual(set(notice.BARE), set(notice.engravings()))
        self.put("message", dict(urgent=None, latest=None, notices=[]), empty=True)
        self.put("tracker", dict(flights=[]), empty=True)
        s = show.Show(["numbers", "notice", "tracker"], skip=True)
        self.assertEqual((s.available(), s._next(0)[1].name), (["numbers"], "numbers"))
        self.assertEqual((s._excuse("notice")[0], s._excuse("tracker")[0]), ("Nothing here", "No flights tracked"))
        for name in ("notice", "tracker"):
            self.assertTrue(wait(s, lambda: not s.change))
            s._open(name)
            self.assertTrue(wait(s, lambda: s.asking))
            self.assertEqual((s.asking["bare"][2], s.asking["at"], s.scene.name), ("Add More", 1, "numbers"))
            s.start = s.asking["start"]
            s.asking["when"] -= show.BARE + 1               # nobody touches it, so it goes away by itself
            s.tick()
            self.assertEqual((s.asking, s.scene.name), (None, "numbers"))
            s._open(name)
            self.assertTrue(wait(s, lambda: s.asking))
            s.key("left"); s.asking["when"] -= show.BARE + 1; s.tick()
            self.assertEqual(s.asking["at"], 0)             # somebody's there
            s.key("down"); s.asking["when"] -= show.HANDS + 1
            self.assertGreater(s.tick()[0].sum(), 9000)     # the card stays long enough to get a telephone out
            self.assertTrue(s.asking["card"])
            s.key("right")
            self.assertTrue(s.asking)
            s.key("down")
            self.assertIsNone(s.asking)
            s._open(name)
            self.assertTrue(wait(s, lambda: s.asking))
            s.key("down")                                   # OK
            self.assertIsNone(s.asking)
        for n in notice.BARE:                               # they all fit
            notice.Notice.shrugs = [n]
            f = macui.empty(np.zeros((H, W), bool), *notice.Notice.bare(), 1)
            self.assertFalse(f[:, 0].any() or f[:, -1].any() or f[0].any() or f[-1].any(), n)
        self.put("message")
        self.assertEqual(s._next(0)[1].name, "notice")

    def test_pictures_and_fonts_by_name(self):
        import clip
        from screen import font
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "docs", "noticeboard.md"), encoding="utf-8") as f:
            said = f.read()
        for name in [*clip.CAIRO, *clip.OTHERS]:
            ink, mask = clip.icon(name.upper())
            self.assertTrue(max(ink.shape) <= 96 and mask.any(), name)
            self.assertIn(f"`{name}`", said)
        for name, sizes in clip.FONTS.items():
            self.assertEqual(clip.typeface(name.lower().replace(" ", "")), name)
            self.assertIn(f"`{name}`", said)
            for size in sizes:
                font(size, name)
        self.assertEqual((clip.icon("nonsense"), clip.icon(None), clip.typeface(None)), (None, None, "New York"))
        from scenes import notice
        for name in notice.engravings():
            self.assertEqual(notice.asked(name.replace("_", " ").title()), name)
            self.assertIn(f"`{name.replace('_', ' ')}`", said)
        self.assertEqual((notice.asked("engraved duck"), notice.asked("nonsense"), notice.asked(None)), ("duck", None, None))

    def test_qr_codes(self):
        import qr
        q = qr.code("https://example.com/")
        self.assertEqual(q.shape, (25, 25))
        # Read back with a real decoder when it was written, and it mustn't change
        self.assertEqual(zlib.crc32(np.packbits(qr.code("https://ntfy.sh/")).tobytes()), 3806216890)
        self.assertEqual([len(qr.code("x" * n)) for n in (17, 18, 271)], [21, 25, 57])
        self.assertIsNone(qr.code("x" * 272))
        self.assertEqual(qr.picture("https://example.com/", 140).shape, (132, 132))
        self.assertIsNone(qr.picture("https://example.com/", 30))

    def test_choices_inside_an_app(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(show, "KEEP", os.path.join(folder, "settings.json")), mock.patch.dict(prefs.KEPT, clear=True):
            self.put("magic8")
            s = show.Show(["magic8", "numbers"])
            s.change = None
            s.press("down-hold")
            rows = s.asking["rows"]
            self.assertEqual([r.now("magic8") for r in rows], ["Everybody", True, True, True])
            s.tick()
            s.key("down")                                   # the menu opens, at who it is now
            for _ in range(9):
                s.key("right")                              # and stops at its end
            s.tick()
            s.key("down")
            self.assertEqual((s.asking["held"], rows[0].now("magic8")), (False, "Midwestern Dad"))
            for what in ("right", "down", "right", "down", "right", "down"):              # none of the three boxes, but the last one stays
                s.key(what)
            self.assertEqual([r.now("magic8") for r in rows[1:]], [False, False, True])
            self.assertIn("at least one", s.note[0])
            s.i = 50
            s.key("right"); s.key("down")                   # Done
            self.assertEqual((s.asking, s.i, s.scene.who, s.scene.said), (None, 0, "Midwestern Dad", "Don't touch the thermostat, and don't do that."))
            prefs.KEPT.clear()
            again = show.Show(["magic8", "numbers"])        # and it's all still there after a restart
            self.assertEqual((again.scene.who, prefs.get("magic8", "positive")), ("Midwestern Dad", False))
            again.change = None
            again.press("down-hold"); again.press("down-hold")
            self.assertIsNone(again.asking)                 # held again, it goes away
            again.press("down-hold"); again.key("pagedown")
            self.assertTrue(again.asking is None and again.list)              # the other knob is for the apps
            again.list = None
            again.press("down-hold")
            again.asking["when"] -= 99
            again.tick()
            self.assertIsNone(again.asking)
            prefs.load({"magic8": {"who": "Somebody who left", "positive": "yes"}, "moon": 3})                # a file somebody edited
            self.assertEqual([r.now("magic8") for r in again.scene.settings()], ["Everybody", False, True, True])
            many = [prefs.Menu("a", "Where", ["Here", "There"], "Here"), *(prefs.Check(str(k), "Sagittarius", group="g") for k in range(12))]
            for at in range(14):
                self.assertEqual(macui.settings(np.zeros((H, W), bool), "chart", "Star Chart", many, at, not at, 1).shape, (H, W))

    def test_the_ball_is_shaken_by_the_knob(self):
        with mock.patch.dict(prefs.KEPT, clear=True):
            s = show.Show(["magic8", "numbers"], sample=True)
            s.change = None
            for key in ("right", "down", "left"):
                was, s.i = (s.scene.who, s.scene.said), 90
                s.key(key)
                self.assertEqual((s.i, s.note), (0, None))
                self.assertNotEqual((s.scene.who, s.scene.said), was)

    def test_what_the_ball_says_is_large(self):
        from scenes import magic8
        self.assertEqual(magic8.spoken("Welp... *slaps knees* ...so / there"), [[("Welp...", False), ("slaps", True), ("knees", True), ("...so", False)], [("there", False)]])
        self.assertEqual(magic8.spoken("*Poof.*"), [[("Poof.", True)]])
        ball = show.SCENES["magic8"](sample=True)
        for who, said in (("Haiku Poet", "A crow on the wire. / It has seen what you will do. / It shakes its black head."), ("Yiddish-Using New Yorker", "Yes."), ("Somebody Extraordinarilylonglynamed", "word " * 40), ("The Original", "W" * 60)):
            ball.put(who, said)
            for i in (0, 30, 50, 80, 95, 200):
                self.assertEqual(ball.frame(i).shape, (H, W))
        ball.put("Pirate", "Yes.")
        self.assertIsNone(ball.near)                        # it's large enough where it is

    def test_pins_and_options(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(show, "KEEP", os.path.join(folder, "settings.json")):
            s = show.Show(["numbers", "notice", "moon", "hiragana", "toasters"])
            s.change = None
            s.press("up-hold")
            self.assertIsNone(s.list)                        # nothing's pinned yet, and a note says how
            self.assertLess(macui.note(np.zeros((342, 512), bool), s.note[0]).any(0).sum(), 505)

            def to(name):
                s.list = None
                s.press("up")
                for _ in s.list["groups"]:
                    for _ in s.list["groups"][s.list["folder"]][1]:
                        if s._picked() == name:
                            return
                        s.key("right")
                    s.key("pagedown")
                self.fail(name)

            def on(what):
                while macui.OPTIONS[s.list["options"]["at"]] != what:
                    s.key("pagedown")
            for name in ("numbers", "moon", "toasters", "notice"):
                to(name)
                s.press("up-hold")
                s.tick()
                self.assertEqual(s._choices(name), ["pin", "done"] if name == "toasters" else ["pin", "hide", "time", "done"])
                s.press("up")                               # Pin it. It's the last one
                self.assertEqual(s.pins[-1], name)
            s.key("pagedown"); s.press("up")                 # its place: a menu, with the fourth one checked
            o = s.list["options"]
            self.assertEqual((o["held"], o["to"]), ("place", 3))
            s.key("pageup"); s.key("left"); s.tick()
            self.assertEqual((s.pins, o["to"]), (["numbers", "moon", "toasters", "notice"], 1))                    # not until it's pressed
            s.press("down")
            self.assertEqual((s.pins, o["held"]), (["numbers", "notice", "moon", "toasters"], None))
            on("hide"); s.press("up")
            on("time"); s.press("up")
            for _ in range(3):
                s.key("right")
            self.assertEqual((s.hidden, s.times), ({"notice"}, {"notice": "Long"}))
            s.list["options"]["long"].result()
            s.tick()
            s.press("up")
            on("done"); s.press("up")
            self.assertEqual((s.list["options"], s._picked()), (None, "notice"))
            self.assertEqual([g for g, _ in s.list["groups"]][0], "Pinned")          # and it has a tab of its own
            self.assertGreater((s.tick()[0] ^ s.shown).sum(), 3000)
            s.press("up-hold"); s.press("down-hold")
            self.assertIsNone(s.list["options"])             # holding a knob puts the box away, and then the list
            s.press("down-hold")
            self.assertIsNone(s.list)

            s.press("up-hold")                              # anywhere else, it's what's pinned
            self.assertTrue(s.list["popup"])
            self.assertEqual([n for n, _ in s.list["groups"][0][1]], s.pins)
            self.assertEqual(s._picked(), "notice")          # the first that isn't on now
            s.tick()
            s.press("up-hold")
            self.assertIsNone(s.list)
            t = show.Show(["numbers", "notice", "moon", "hiragana", "toasters"])
            self.assertEqual((t.pins, t.hidden, t.times), (s.pins, s.hidden, s.times))
            with open(show.KEEP, "w") as f:                  # an odd file is no trouble
                json.dump(dict(pins=["gone", "moon", "moon"], hidden=["gone"], times=dict(moon="Forever", gone="Short")), f)
            t = show.Show(["numbers", "moon"])
            self.assertEqual((t.pins, t.hidden, t.times), (["moon"], set(), {}))
            to("hiragana")                                  # there's room for twelve
            s.pins = list(show.SCENES)[:show.PINS]
            s.press("up-hold"); s.press("up")
            self.assertEqual((len(s.pins), s.note[0][:15]), (show.PINS, "There\u2019s only ro"))

    def test_a_hidden_app_comes_only_when_picked(self):
        s = show.Show(["numbers", "moon", "hiragana"], sample=True)
        s.hidden = {"moon"}
        self.assertEqual(s._find(0, 1)[1].name, "hiragana")
        self.assertEqual(s._find(2, -1)[1].name, "numbers")
        s.mixed = True
        self.assertEqual({s._next(0)[1].name for _ in range(20)}, {"hiragana"})
        self.assertEqual(s._only(1)[1].name, "moon")
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(show, "KEEP", os.path.join(folder, "settings.json")):
            with open(show.KEEP, "w") as f:
                json.dump(dict(hidden=["numbers", "moon"]), f)
            self.assertEqual(show.Show(["numbers", "moon"]).scene.name, "numbers")     # all of them hidden: better than nothing

    def test_every_app_can_be_shorter_and_longer(self):
        for name in part(show.SCENES):
            if name in show.SAVERS or hasattr(show.SCENES[name], "rounds"):         # those count games
                continue
            with self.subTest(name):
                scene = show.SCENES[name](sample=True)
                getattr(scene, "begin", bool)()
                usual, turn, seen = show.usually(scene), 0, []
                for _ in range(3):
                    short, turn = tour.plan(scene, tour.SHORT, usual, turn)
                    if short:
                        self.assertLess(short.seconds, usual)
                        self.assertLessEqual(short.seconds, 33)
                        seen.append(short.first_stop(0))
                    if not turn:
                        break
                self.assertEqual(len(set(seen)), len(seen) if not hasattr(scene, "short") else 1)          # it takes turns
                long = tour.plan(scene, tour.LONG, usual)[0]
                if not getattr(scene, "asked", False):
                    self.assertGreater(long.seconds, usual * 1.15)
                    self.assertLessEqual(long.seconds, 200)
                self.assertIsNone(tour.plan(scene, tour.MEDIUM, usual)[0])
                for t in (short, long):
                    for i in {0, *(a for a in t.starts), *(max(a - 1, 0) for a in t.starts), t.frames - 1} if t else ():
                        self.assertEqual(t.frame(i).shape, (342, 512))
                        self.assertIn(t.first_stop(i), range(scene.stops() if hasattr(scene, "stops") else len(getattr(scene, "lasts", "1"))))
        many = mock.Mock(spec=["fps", "frames", "frame", "long_for"], fps=15, frames=99999, long_for=1072)
        self.assertEqual(tour.plan(many, tour.LONG, 80)[0].seconds, tour.MOST)       # never on for ages
        self.assertEqual([tour.about(s) for s in (3, 48, 89, 95, 151)], ["About 5 seconds", "About 50 seconds", "About 90 seconds", "About 1 1/2 minutes", "About 2 1/2 minutes"])

    @mock.patch("scenes.moon.random.randrange", lambda *a: 1)    # nobody visits the moon, which would take longer
    def test_the_time_to_show_is_kept(self):
        s = show.Show(["moon", "numbers", "hiragana"], sample=True)
        s.times = dict(numbers="Short", hiragana="Long")
        s.change = None
        s._switch(*s._find(0, 1))
        s.change = None
        self.assertAlmostEqual(s._seconds(), 20)
        first = s._first_stop()
        s.tick()
        s._switch(*s._find(2, 1)); s._switch(*s._find(0, 1))
        self.assertEqual(s._first_stop(), first + 2)         # on from where it was
        s._switch(*s._find(1, 1))
        self.assertGreater(s._seconds(), 44)

        def wait():
            for _ in range(200):
                s.job and s.job.result()
                s.tick()
                if not s.steps:
                    s.change = None
                    return
            self.fail()
        s._open("numbers")                                  # by hand, it's always long
        wait()
        self.assertEqual((s.scene.name, s.by_hand), ("numbers", True))
        self.assertGreater(s._seconds(), s.scene.seconds * 1.15)
        s.go(-1)                                            # not when it's only the next one
        wait()
        self.assertEqual((s.scene.name, s.by_hand, s._seconds()), ("moon", False, 8))
        s.i = 50
        s._open("moon")                                     # it's on already: now all of it
        self.assertEqual((s.i, s.by_hand, s._seconds()), (0, True, 28))

    def test_the_mix_favors_habits_and_still_shows_everything(self):
        import datetime as dt
        import random
        from collections import Counter
        from mix import Mix, alike
        at = lambda day, hour: dt.datetime(2027, 1, day, hour).timestamp()              # the 4th is a Monday
        self.assertEqual(alike(at(4, 8), at(11, 8)), 1)
        self.assertGreater(alike(at(4, 23), at(12, 1)), .4)      # near midnight is near midnight
        self.assertGreater(alike(at(4, 8), at(5, 8)), alike(at(4, 8), at(9, 8)))       # another weekday, or a Saturday
        self.assertLess(alike(at(4, 8), at(4, 20)), .1)
        names = [f"n{k}" for k in range(40)]
        habits = [("n1", at(d, 8)) for d in (4, 5, 6, 7, 8)] + [("n2", at(d, 20)) for d in (4, 5, 6, 7, 8)] + [("gone", at(8, 8))]

        def run(hour):
            m, seen, last, longest = Mix(names, habits, random.Random(4)), Counter(), {}, 0
            for k in range(3000):
                n = next(m.turns(at(11, hour)))
                self.assertGreater(k - last.get(n, -99), 8)      # not again so soon
                longest, last[n] = max(longest, k - last.get(n, 0)), k
                seen[n] += 1
                m.shown(n)
            self.assertLess(longest, 130)                   # and nobody's forgotten
            return seen
        morning, evening = run(8), run(20)
        self.assertGreater(morning["n1"], 2 * morning["n9"])
        self.assertGreater(morning["n1"], morning["n2"] + 20)
        self.assertGreater(evening["n2"], evening["n1"] + 20)
        m = Mix(["a", "b"])
        m.picked("a", 1000); m.picked("b", 1005); m.picked("a", 1100); m.picked("gone", 1200)
        self.assertEqual(m.picks[:2], [("b", 1005), ("a", 1100)])                      # the first was only in passing

    def test_a_mixed_show(self):
        s = show.Show(["moon", "numbers", "notice", "alert"], sample=True, mixed=True)
        s.quiet = time.time() + 99
        seen = []
        for _ in range(12):
            k, scene = s._next(s.k)
            self.assertNotEqual(k, s.k)
            s._switch(k, scene)
            seen.append(scene.name)
        self.assertEqual(set(seen), {"moon", "numbers", "notice"})                    # no alerts when it's quiet
        self.assertEqual(show.Show(["moon"], sample=True, mixed=True)._next(0)[1].name, "moon")

    def test_the_app_picker_has_room_for_every_name(self):
        groups = [(g, [(n, show.called(n)) for n in inside]) for g, inside in show.grouped(list(show.SCENES))]
        for some in (groups, groups[:2], groups[:1]):
            for k, (_, apps) in enumerate(some):
                for at, going in ((0, (0, 0, 0)), (0, (.4, 13.7, 2.1)), (len(apps) - 1, (-1, -1, 0))):
                    f = macui.chooser(np.zeros((342, 512), bool), some, k, at, {"tower"}, going)
                    x, y, w, h = macui.PICKER
                    self.assertTrue(f[y + 2, x + 2:x + w - 2].any())
                    f[y:y + h, x:x + w] = False
                    self.assertFalse(f.any())               # what's around it is still what's on
        bold = font(18, "New York", "bold")                 # and every name fits on its spoke
        for words in [g for g, _ in groups] + [words for _, apps in groups for _, words in apps]:
            self.assertLess(bold.getlength(words), macui.HALF - 46 - 4, words)
        row = np.arange(macui.DEEP)[:, None] * np.ones(macui.RIM, int)
        for right in (0, 1):                                # the one in the middle is just as it was drawn, the right way up
            half = macui._spoked([lambda: row % 16 < 8], 0, right)[macui.TALL // 2 - 8:macui.TALL // 2 + 8, 100:150]
            self.assertTrue((half == (row[macui.DEEP // 2 - 8:macui.DEEP // 2 + 8, :50] % 16 < 8)).all())
        longest = sorted((a for _, apps in groups for a in apps), key=lambda a: -len(a[1]))[:show.FAVORITES]
        many = [a for _, apps in groups for a in apps][:show.PINS]
        blank = np.zeros((342, 512), bool)
        box = lambda **k: macui.options(blank, many[0][0], longest[0][1], many, True, 2, 1, about="About 2 1/2 minutes", **k)
        for f in (macui.pick_list(blank, "Pinned", longest, 3, {longest[1][0]}), macui.pick_list(blank, "Pinned", many, 11), box(),
                  *(box(held="place", to=k) for k in range(show.PINS))):
            self.assertFalse(f[0].any() or f[-1].any() or f[:, 0].any() or f[:, -1].any())

    def test_the_casino_plays_at_the_odds(self):
        from scenes import casino
        self.assertEqual([casino.brief(n) for n in ("45,000 to 49,999.99", "25 bps increase", "50+ bps decrease", "No change")], ["45-50,000", "Up .25%", "Down .50%+", "No change"])
        self.assertEqual(casino.question("What price will Bitcoin hit in December?", "\u2193 47,500"), "Will Bitcoin fall to $47,500 in December?")
        self.assertEqual(casino.question("Will it move by...?", "June 30"), "Will it move by June 30?")
        self.assertEqual(casino.question("Rate in 2027", "Above 4%"), "Rate in 2027: above 4%")
        o = lambda name, pct: dict(name=name, pct=pct, change=-12.0)
        b = dict(house="Kalshi", title="Who?", kind="sports", one=True, volume=0, outcomes=[o("Somebody With A Very Long Name Indeed", 97), o("B", 1)])
        self.put("bets", dict(bets=[b, dict(b, title="Who else?", kind="weather", outcomes=[o(c, 12) for c in "ABCDEFG"]), dict(b, one=False, title="Will a very long question " * 9), dict(b, title="The best AI")]))
        s = show.SCENES["casino"]()
        self.assertEqual(s.stops(), 4)                      # not the last one: it's 1987
        for i in range(0, s.frames, 7):
            s.frame(i)
        for n in range(s.stops()):
            for _ in range(6):                              # each click is another go, and it stays how it came out
                s.pick(n, True, 0, 0)
                was = s.played and s.played[3]
                for age in (1, 3, 5, 9, 14):
                    s.pick(n, True, age, age)
                self.assertEqual(s.played and s.played[3], was)
        with mock.patch("random.random", return_value=.96):
            self.assertTrue(s._luck(3))
        with mock.patch("random.random", return_value=.98):
            self.assertFalse(s._luck(3))
        self.put("bets", dict(bets=[dict(b, title="The best AI")]))
        with self.assertRaises(feeds.Nothing):
            show.SCENES["casino"]()

    SONG = dict(room="Den", artist="A", title="B", album="", at_s=10, of_s=99)

    def deck(self, now, tapes=("Aloha", "Mod")):
        """A Stereo with that on, and its next picture after everything it was asked is done."""
        self.put("sonos", now)
        self.put("sonos_playlists", dict(playlists=[dict(id=f"fv{k}", name=n, kind="playlist") for k, n in enumerate(tapes)] + [dict(id="fv9", name="WNYC", kind="station")]))
        s = show.SCENES["stereo"]()

        def settle():
            s.clicked -= 9
            s.frame(0)
            s.job and s.job.join(5)
            return s.frame(0)
        return s, settle

    def test_the_tape_stops_with_the_music(self):
        s, _ = self.deck(dict(playing=None, paused=self.SONG))
        a = s.frame(0)
        time.sleep(.3)
        self.assertTrue((a == s.frame(4)).all())             # not a reel, not a needle
        self.assertEqual(s.tape["song"][2], "B")             # but it's still in there
        s, _ = self.deck(dict(playing=self.SONG, paused=None))
        a, moved = s.frame(0), np.zeros((H, W), bool)
        for _ in range(4):                                   # the needle can be back where it was, but not every time
            time.sleep(.13)
            moved |= a ^ s.frame(4)
        self.assertTrue(moved[110:186].any())
        s, settle = self.deck(dict(playing=self.SONG, paused=None))
        with mock.patch("feeds.toggle", side_effect=lambda: self.put("sonos", dict(playing=None, paused=self.SONG)) or False) as toggle:
            s.pressed()
            self.assertFalse(s.tape["on"])                   # right away
            settle()
            self.assertEqual((s.tape["on"], toggle.call_count), (False, 1))
        s.looked = 0                                         # someone starts it with a phone
        self.put("sonos", dict(playing=self.SONG, paused=None))
        settle()
        self.assertTrue(s.tape["on"])

    def test_the_tape_counter_rolls_like_an_odometer(self):
        from scenes import stereo
        x, y = stereo.COUNTER

        def counter(at, many=3):
            f = np.zeros((H, W), bool)
            stereo.odometer(f, at, many)
            wide, tall = stereo.WHEEL, stereo.TALL // 2
            left = x - many * wide // 2
            return [f[y - tall:y + tall, left + k * wide:left + (k + 1) * wide - 1] for k in range(many)]
        same = lambda a, b, *many: [bool((p == q).all()) for p, q in zip(counter(a, *many), counter(b, *many))]
        self.assertEqual(same(227, 227.5), [True, True, False])
        self.assertEqual(same(59, 59.5), [True, False, False])                           # 059 takes the tens along
        self.assertEqual(same(60, 160), [False, True, True])                             # to 060, and not to 100
        self.assertEqual(same(199, 199.5), [False] * 3)
        self.assertEqual(same(1239, 1239.5, 4), [True, True, False, False])
        paint = stereo._wheel()[0] > .5                     # a dot at a time, all the way round, and at an even pace
        middle = lambda at: counter(at)[2][8:12]
        for k in range(150):
            rows = (np.arange(4) + 5 + k) % 150
            self.assertTrue((middle(k / 15 + 1e-6) == paint[rows, :stereo.WHEEL - 1]).all(), k)
        self.assertTrue((counter(9.5)[1] == counter(.5)[2]).all())                  # the tens are just as far along
        s, _ = self.deck(dict(playing=None, paused=self.SONG))
        s.frame(0)
        self.assertEqual(s.count, 10)
        s.tape["at"] = 90                                   # another place: it spins there, and doesn't jump
        seen = [s.frame(0) is not None and s.count for _ in range(40)]
        self.assertTrue(10 < seen[0] < seen[3] < 90)
        self.assertEqual(seen[-1], 90)

    def test_the_tape_counter_keeps_time(self):
        """Sonos tells whole seconds, and when it was in whole seconds, too. The wheels turn evenly all the same."""
        s, _ = self.deck(dict(playing=self.SONG, paused=None))
        begin = now = 1_800_000_000.
        with mock.patch("scenes.stereo.time.time", side_effect=lambda: now):
            look = lambda at, old=None, on=True, **more: s._read(dict(playing=dict(self.SONG, at_s=at, of_s=300, **more) if on else None, paused=None if on else dict(self.SONG, at_s=at, of_s=300)), int(now), old)
            s.tape, s.last, seen = look(10), None, []
            for k in range(1, 901):
                now = begin + k / 15
                if k % 45 == 0:
                    s.tape = look(10 + int(now - begin + k % 7 / 7), s.tape)
                s._run()
                seen.append(s.count)
            self.assertLess(abs(np.diff(seen) - 1 / 15).max(), 1e-3)
            s.tape = look(int(s.count), s.tape, False)      # paused, and it stays where it was
            s._run()
            self.assertAlmostEqual(s.count, seen[-1], 3)
            s.tape = look(200, s.tape)                      # somebody went on to another place
            s._run()
            self.assertTrue(seen[-1] < s.count < 199)
            for k in range(60):
                now += 1 / 15
                s._run()
            self.assertAlmostEqual(s.count, 204, 1)

    def test_the_labels_are_on_crooked_and_inside_the_deck(self):
        import dymo
        from scenes import stereo
        self.assertEqual([t[0] for t in stereo.LABELS], ["VOLUME", "PRESS: PLAY/PAUSE", "HOLD: CATALOG"])
        x, y = stereo.COUNTER
        taken = np.zeros((H, W), int)
        taken[y - 26:y + 26, x - 42:x + 41] = 1             # as wide as it gets, for ten minutes and more
        for text, x, y, tall, tilt in stereo.LABELS:
            self.assertTrue(.5 < abs(tilt) < 3)
            on = dymo.label(text, tall, tilt)[1]
            top, left = round(y - len(on) / 2), round(x - on.shape[1] / 2)
            self.assertTrue(top > 236 and top + len(on) < 333 and left > 8 and left + on.shape[1] < 503)
            taken[top:top + len(on), left:left + on.shape[1]] += on
        self.assertEqual(taken.max(), 1)

    def test_the_catalog_gets_new_ones_when_its_opened(self):
        s, _ = self.deck(dict(playing=self.SONG, paused=None))
        new = [dict(id="fv7", name="Abba", kind="album"), dict(id="fv0", name="Aloha", kind="playlist"), dict(id="fv1", name="Mod", kind="playlist"), dict(id="fv9", name="WNYC", kind="station")]
        gate = threading.Event()
        with mock.patch("feeds.again", side_effect=lambda feed: gate.wait(5) and (self.put(feed, dict(playlists=new)) or True)) as again:
            s.held(); s.turned(1)
            f = s.frame(0)                                  # it opens at once, with what it had
            self.assertEqual((len(s.tapes), s.rack), (2, 1))
            gate.set(); s.looking.join(5)
            self.assertTrue((f ^ s.frame(0)).any())
            self.assertEqual(([t["name"] for t in s.tapes], s.rack), (["Abba", "Aloha", "Mod"], 2))               # an album too, and still at Mod
            again.assert_called_once_with("sonos_playlists")
        with mock.patch("feeds.again", return_value=False):
            s.held(); s.held(); s.looking.join(5); s.frame(0)
            self.assertEqual(len(s.tapes), 3)               # no answer: what we had

    def test_the_left_knob_is_the_volume_in_the_stereo(self):
        s, _ = self.deck(dict(playing=self.SONG, paused=None))
        gate, level = threading.Event(), [17]
        gate.set()

        def turn(n):
            gate.wait(5)
            level[0] += n
            return level[0], 17
        with mock.patch("feeds.volume", side_effect=turn) as volume:
            plain = s.frame(0)
            s.turned_left(1); s.frame(0); s.dial.join(5)
            self.assertGreater((plain ^ s.frame(0))[216:330].sum(), 3000)
            self.assertTrue((plain == s.frame(0))[80:110].all())                         # no box: only over the bottom
            self.assertEqual(s.level, 18)
            gate.clear()
            s.turned_left(1); s.frame(0)
            for way in (1, 1, 1, -1):                       # more, while it's still telling the speakers
                s.turned_left(way); s.frame(0)
            gate.set(); s.dial.join(5); s.frame(0); s.dial.join(5)
            self.assertEqual(([c.args for c in volume.call_args_list], s.level), ([(1,), (1,), (2,)], 21))
            s.dialed -= 9
            self.assertTrue((plain == s.frame(0))[216:258, 12:200].all())                # and it goes away
        with mock.patch("feeds.volume", return_value=None):
            s.turned_left(1); s.frame(0); s.dial.join(5)
            self.assertIn("answering", s.sign[0][1])

    def test_the_volume_shows_the_usual(self):
        import osd
        for level in (None, 0, 5, 17, 60, 100):
            f = np.ones((H, W), bool)
            osd.volume(f, level, 17, 60)
            self.assertTrue(f[:216].all())
            tall = [x for x in range(12, 500) if f[278, x] and not f[278, x - 1]]                        # above the row there's only that one
            self.assertEqual(len(tall), 0 if level is None else 1, level)

    def test_the_left_button_is_as_ever_in_the_stereo(self):
        s = show.Show(["stereo", "numbers"], sample=True)
        s.change = None
        s.key("pagedown"); s.tick(); s.scene.dial.join(5)
        self.assertIsNone(s.list)
        self.assertEqual(s.scene.level, 18)
        s.key("up")
        self.assertTrue(s.list)
        self.assertEqual((s.steps, s.scene.name), (0, "stereo"))
        folder = s.list["folder"]
        s.key("pagedown")                                   # then it's for the folders
        self.assertNotEqual(s.list["folder"], folder)
        self.assertEqual((s.scene.level, s.scene.clicks), (18, 0))
        s.list = None
        s.pins = ["numbers"]
        s.press("up-hold")
        self.assertTrue(s.list["popup"])

    def test_the_knob_skips_songs(self):
        s, settle = self.deck(dict(playing=self.SONG, paused=None))
        with mock.patch("feeds.skip", side_effect=lambda n: self.put("sonos", dict(playing=dict(self.SONG, title="C"), paused=None)) or True) as skip:
            for way in (1, 1, -1, 1):
                s.turned(way)
                s.frame(0)
            self.assertFalse(skip.called)                    # it waits for the knob to rest
            settle()
            skip.assert_called_once_with(2)
            self.assertEqual((s.tape["song"][2], s.sign), ("C", None))
            s.turned(1); s.turned(-1); settle()
            self.assertEqual(skip.call_count, 1)             # never mind
        with mock.patch("feeds.skip", return_value=False):
            s.turned(-1); settle()
            self.assertIn("skip", s.sign[0][0])

    def test_the_catalog(self):
        s, settle = self.deck(dict(playing=None))
        with mock.patch("feeds.play", return_value="3 rooms") as play, mock.patch("feeds.skip") as skip, mock.patch("feeds.toggle") as toggle:
            deck = s.frame(0)
            s.held()
            self.assertGreater((s.frame(0) ^ deck).sum(), 9000)
            s.turned(1); s.turned(1); s.turned(1)            # round to the second, and no stations
            self.assertEqual((s.rack, play.called), (1, False))
            self.put("sonos", dict(playing=self.SONG, paused=None))
            gate = threading.Event()
            play.side_effect = lambda _: gate.wait(5) and "3 rooms"
            s.pressed()
            self.assertEqual((s.rack, s.sign, s.tape["song"][2], s.tape["on"]), (None, None, "Mod", False))    # the deck, at once
            s.pressed()
            gate.set()
            settle()
            play.side_effect = None
            play.assert_called_once_with("fv1")
            self.assertEqual((s.rack, s.tape["song"][2], s.tape["on"], s.sign), (None, "B", True, None))
            s.held()
            self.assertEqual(s.rack, 1)                      # it's where we left it
            s.held()
            self.assertIsNone(s.rack)
            s.held(); s.touched -= 40; s.frame(0)
            self.assertIsNone(s.rack)                        # it closes by itself
            play.return_value = None
            s.held(); s.pressed(); settle()
            self.assertIn("answering", s.sign[0][1])
            self.assertFalse(skip.called or toggle.called)
        type(s).last = None
        with self.assertRaises(feeds.Nothing):
            self.deck(dict(playing=None), ())

    def test_the_stereo_opens_straight_away(self):
        s, moon = (show.SCENES[n](sample=True) for n in ("stereo", "moon"))
        was, now = moon.frame(0), s.frame(0)
        frames = list(transitions.change(moon, was, s, now))
        self.assertLess(len(frames) / transitions.FPS, .6)
        self.assertTrue((frames[-1] == now).all())
        self.assertGreater((frames[0] == was).mean(), .9)     # over the old picture: no desktop

    def test_whats_serious(self):
        for severity, urgency, yes in (("Severe", "Expected", True), ("Moderate", "Immediate", True), ("Moderate", "Expected", False), ("Unknown", "Unknown", True),
                                       ("Extreme", "Past", False), ("Minor", "Immediate", False), (None, None, True)):
            self.assertEqual(alarms.serious(dict(severity=severity, urgency=urgency)), yes, (severity, urgency))
        now = time.time()
        for head, kind, yes in (("Flooding", "Geo", True), ("Flu Season", "Health", False), ("Missing Vulnerable Adult Alert", "Safety", False)):
            self.put("city_alerts", dict(alerts=[dict(headline=head, words="Look out.", severity="Severe", urgency="Immediate", category=kind, sent=now)]))
            self.assertEqual([b[1] for b in alarms.bulletins()], [head] * yes)

    def test_nothings_made_up_unless_asked(self):
        """With no data at all, a scene that needs some stays away. Only the preview shows an example."""
        for name, kind in show.SCENES.items():
            if getattr(kind, "needs", ()) or getattr(kind, "any_of", ()):
                with self.assertRaises(feeds.Nothing, msg=name):
                    kind()
        self.assertIsNone(show.Show(["hiragana", "quakes"], skip=True)._ready("quakes"))
        self.assertIsNotNone(show.Show(["hiragana", "quakes"])._ready("quakes"))
        self.put("plane", dict(plane=None))
        with self.assertRaises(feeds.Nothing):
            feeds.plane()

    def test_where_home_is(self):
        import places
        with mock.patch.object(places, "_home", []):
            self.assertAlmostEqual(places.home()[0], 40.7, 1)    # nobody to ask
            self.put("here", dict(lat=35.7, lon=139.7))
            self.assertEqual(places.home(), (35.7, 139.7))
            t = dt.datetime(2026, 12, 25, 3, tzinfo=dt.timezone.utc)                       # noon in Tokyo
            self.assertGreater(sky.where_is(*sky.planets(t)["sun"], t)[0], 25)

    def test_the_two_services_agree_about_the_planets(self):
        import ast
        with open(os.path.join(os.path.dirname(show.__file__), "..", "bs-data-service", "feeds", "zodiac.py")) as f:
            theirs = next(n.value for n in ast.parse(f.read()).body if isinstance(n, ast.Assign) and n.targets[0].id == "ELEMENTS")
        rows = {k.value: tuple(map(float, v.value.split())) for k, v in zip(theirs.generators[0].iter.func.value.keys, theirs.generators[0].iter.func.value.values)}
        self.assertEqual(rows, sky.ELEMENTS)

    def test_what_the_inspector_and_the_casino_choose(self):
        from scenes import casino
        case = lambda n, z, grade, score=20, closed=False: dict(name=f"{z}-{n}", zip=z, grade=grade, score=score, closed=closed, date=f"2026-11-{n % 28 + 1:02d}")
        some = inspections.choose([case(n, "10002", "C") for n in range(90)] + [case(n, "10003", "B") for n in range(12)] + [case(n, "10003", "A") for n in range(30)] + [case(99, "10009", None, 5)])
        count = lambda z, a: sum(c["zip"] == z and (c["grade"] == "A") == a for c in some)
        self.assertEqual((len(some), count("10003", True), count("10003", False), count("10002", False)), (40, 10, 12, 18))
        bet = lambda house, title, kind="x": dict(house=house, title=title, kind=kind)
        got = casino.mixed([bet("K", "Price of Bitcoin on June 1"), bet("K", "Price of Bitcoin on May 2"), bet("K", "Rain?"), bet("P", "Snow?")] + [bet("P", f"{n} geese", "geese") for n in range(9)])
        self.assertEqual([b["title"] for b in got], ["Price of Bitcoin on June 1", "Snow?", "Rain?", *[f"{n} geese" for n in range(5)]])

    def test_only_ordinary_pictures(self):
        folder = os.path.join(self.folder, "pictures", "x")
        os.makedirs(folder)
        from PIL import Image
        for end, kind in (("jpg", "JPEG"), ("png", "TIFF")):
            Image.new("L", (9, 9)).save(os.path.join(folder, f"a.{end}"), kind)
        self.assertEqual(feeds.picture("pictures/x/a.jpg").size, (9, 9))
        with self.assertRaises(OSError):
            feeds.picture("pictures/x/a.png")                # not what it says it is
        with mock.patch.object(feeds, "PIXELS", 80), self.assertRaises(OSError):
            feeds.picture("pictures/x/a.jpg")

    def test_the_stereos_own_knob(self):
        """The show hands it over, and stays while it's in use."""
        s = show.Show(["stereo", "moon"], sample=True)
        s.change, s.start = None, time.time() - 23
        with mock.patch.multiple(s.scene, create=True, turned=mock.DEFAULT, pressed=mock.DEFAULT, held=mock.DEFAULT) as did:
            for what in ("left", "right", "down", "down-hold"):
                s.press(what)
            self.assertEqual([c.args for c in did["turned"].call_args_list], [(-1,), (1,)])
            self.assertEqual((did["pressed"].call_count, did["held"].call_count, s.wheel), (1, 1, None))
            self.assertGreater(s.start + s.scene.seconds - time.time(), 28)
            s.press("up"); s.press("down-hold")              # with the list of apps up, it's Back
            self.assertEqual((s.list, did["held"].call_count), (None, 1))

    def test_app_search_has_everything(self):
        from scenes import search
        pages, big = search.look_up(), search.font(24)
        self.assertEqual(set(search.TOPICS), set(show.SCENES) - {"search"})
        self.assertEqual({n for page in pages.values() for n, _, _ in page}, set(search.TOPICS))
        self.assertEqual("".join(pages), search.LETTERS)
        for c, page in pages.items():
            self.assertTrue(0 < len(page) < 30, c)
            self.assertEqual(len({n for n, _, _ in page}), len(page))                          # once each
            for name, called, topic in page:
                self.assertEqual(called, macui.label(name))
                self.assertIn(c, {w[0].upper() for w in (topic or called.replace("-", " ")).split()}, called)
                self.assertLess(search.FIRST + 44 + big.getlength(called) + (big.getlength(topic) + 12 if topic else 0), search.RIGHT - 26, (called, topic))
        a = {n: topic for n, _, topic in pages["A"]}
        self.assertEqual((a["aurora"], a["surplus"]), ("", "Auctions"))                       # Andy's own two

    def test_app_search_by_hand(self):
        from scenes import search
        with mock.patch.object(show.Show, "_keep"):
            s = show.Show(["stereo", "moon", "surplus", "aurora", "toasters", "search"], sample=True)
            self.assertTrue(s._skips("search"))              # it never comes round by itself
            s._open("search")
            self.assertTrue(wait(s, lambda: s.scene.name == "search" and not s.change))
            self.assertEqual((s.recent, s.mix.picks), ([], []))                               # it's only on the way to something
            page = lambda: search.LETTERS[s.scene.at[0]]
            self.assertEqual(page(), "A")
            s.key("pageup"); self.assertEqual(page(), "Z")   # the left knob has the letters, round and round
            s.key("pagedown"); s.key("pagedown"); self.assertEqual((page(), s.list), ("B", None))
            s.key("pageup")
            s.key("left"); s.key("right")                    # the right one has the apps
            self.assertEqual(s.scene.at, [0, 0])
            while s.scene.picked != "surplus":
                s.key("right")
            self.assertGreater(s._seconds() - time.time() + s.start, 55)
            s.key("down")                                   # and opens one, as the list would
            self.assertTrue(wait(s, lambda: s.scene.name == "surplus" and not s.change))
            self.assertTrue(s.by_hand)
            self.assertEqual((s.recent, [n for n, _ in s.mix.picks], s.came), (["surplus"], ["surplus"], ("Recents", "surplus")))
            s.key("up")                                     # the list opens there too
            self.assertEqual((s.list["groups"][s.list["folder"]][0], s._picked()), ("Recents", "surplus"))
            s.list = None
            s._open("search")                               # and next time it's where it was
            self.assertTrue(wait(s, lambda: s.scene.name == "search" and not s.change))
            self.assertEqual(s.scene.picked, "surplus")
            s.key("up")
            self.assertIsNotNone(s.list)                    # its button is the list of apps, as ever
            s.list = None
            s.scene.at = [search.LETTERS.index("F"), 0]
            while s.scene.picked != "toasters":
                s.key("right")
            s.key("down")
            self.assertEqual((s.saver["scene"].name, s.recent, s.came), ("toasters", ["surplus"], ("Screen Savers", "toasters")))

    def test_app_search_pictures(self):
        from concurrent.futures import Future
        from scenes import search
        s = search.Search()
        for k in range(len(search.LETTERS)):
            for at in (0, len(search.look_up()[search.LETTERS[k]]) - 1):
                s.at = [k, at]
                f = s.frame(0)
                self.assertEqual((f.shape, f.dtype), ((H, W), bool))
                self.assertEqual((f[search.TOP + 5:, search.RIGHT - 6] == False).sum() > 40, True)                   # the bar's in sight
        s.at = [25, 0]
        still = s.frame(0)
        s.turned_left(1)
        turning = [s.frame(0) for _ in range(search.FLIP + 2)]
        self.assertFalse((turning[0] == turning[-1]).all())
        self.assertTrue((turning[-1] == turning[-2]).all())
        self.assertFalse((still == turning[-1]).all())
        s.can = Future(); s.can.set_result([s.page[1][0]])  # the rest have nothing to show
        gray = s.frame(0) != turning[-1]
        row = lambda k: gray[search.TOP + 7 + k * search.ROW:search.TOP + 6 + (k + 1) * search.ROW, search.FIRST:search.RIGHT - 1].any()
        self.assertEqual([row(k) for k in range(3)], [True, False, True])

    def _etch(self):
        for key, value in dict(sheet=None, touched=0, theirs=False, deck=[]).items():
            patch = mock.patch.object(etch.Etch, key, value)
            patch.start()
            self.addCleanup(patch.stop)
        s = show.Show(["moon", "etch"], sample=True)
        self.assertEqual(s.scene.name, "moon")
        return s

    def test_both_knobs_draw_when_somebody_opened_it(self):
        s = self._etch()
        s.go_to("etch")
        self.assertTrue(wait(s, lambda: s.scene.name == "etch" and not s.change))
        self.assertTrue(s.scene.both)
        self.assertIsNotNone(s.scene.writing)               # it says hello, until a knob's touched
        before = None
        for what, way in (("pagedown", (1, 0)), ("pageup", (-1, 0)), ("right", (0, -1)), ("left", (0, 1))):
            s.key(what)
            self.assertIsNone(s.scene.writing)
            self.assertIsNone(s.list)
            at = s.scene.goal
            if before:
                self.assertEqual((np.sign(at[0] - before[0]), np.sign(at[1] - before[1])), way)
            before = at
        for _ in range(8):
            s.key("pagedown")
        self.assertTrue(wait(s, lambda: etch.Etch.sheet.at == s.scene.goal))
        self.assertGreater(s._seconds() - time.time() + s.start, etch.MINE - 5)               # and it waits for them
        self.assertTrue(etch.Etch.sheet.dots().any())
        at = etch.Etch.sheet.at
        s.key("down")                                       # shaken: there's nothing on it, and the pen's where it was
        self.assertFalse(etch.Etch.sheet.dots().any())
        self.assertEqual(etch.Etch.sheet.at, at)
        s.pins = ["moon"]
        s.back_out("up-hold")                               # what's pinned is still there, held
        self.assertTrue(s.list)
        s.back_out("up-hold")
        self.assertIsNone(s.list)
        s.key("right")
        s.came = "Woo Woo", "etch"
        s.key("up")
        self.assertEqual((s.steps, s._picked()), (1, "etch"))                     # the list of apps is up, where it was opened
        s.key("up")
        self.assertEqual((s.steps, s.list, s.scene.name, s.scene.leaving), (0, None, "etch", False))              # so another press has it stay
        s.key("up")
        self.assertTrue(wait(s, lambda: s.scene.name == "moon" and not s.change))
        self.assertTrue(s.list)                             # still up over the next app, and that knob's the one for apps again
        s.key("left")
        self.assertEqual(s._picked(), "etch")               # it's alone in its folder
        s.key("pageup")
        self.assertEqual(s._picked(), "moon")

    def test_by_itself_only_the_inside_knob_draws(self):
        s = self._etch()
        s.go(1)
        self.assertTrue(wait(s, lambda: s.scene.name == "etch" and not s.change))
        self.assertFalse(s.scene.both)
        s.key("pagedown")
        self.assertTrue(s.list)
        s.list = None
        s.tick()
        on = s.scene.on.dots()
        s.key("right")                                      # it's theirs, with what was on it
        self.assertTrue(s.scene.both)
        self.assertTrue((etch.Etch.sheet.dots() >= on).all())
        s.key("pagedown")
        self.assertIsNone(s.list)
        s.scene.hands_on(False)                             # back from an alert: still theirs
        self.assertTrue(s.scene.both)
        etch.Etch.touched -= etch.MINE + 1
        s.scene.begin()
        s.scene.hands_on(False)
        self.assertFalse(s.scene.both)
        self.assertEqual(s.scene.names[0], etch.YOURS)      # what they drew comes round first
        self.assertTrue((s.scene.frame(0) == s.scene.frame(30)).all())

    def test_every_picture_is_one_line(self):
        for name in etch.PICTURES:
            with self.subTest(name):
                path, steps, _ = etch.drawing(name)
                self.assertLessEqual(len(steps), 16 * etch.FPS)
                self.assertTrue((path >= etch.EDGE).all() and (path <= (etch.WIDE - etch.EDGE, etch.HIGH - etch.EDGE)).all())
                self.assertEqual((steps[0], steps[-1]), (0, len(path) - 1))
        dots = np.array([[1, 1, 0, 0, 1], [1, 0, 0, 0, 1], [1, 1, 0, 0, 0]], bool)               # two pieces: all of both, and no lifting the pen
        self.assertEqual({(y, x) for x, y in etch.walk(dots)}, {tuple(p) for p in np.argwhere(dots)})

    def test_the_stereo_comes_on_by_hand_with_the_music_off(self):
        s = show.Show(["stereo", "moon"], sample=True)
        s.skip = True
        good = dict(expires=time.time() + 99, empty=False)
        state = dict(sonos=dict(good, empty=True), sonos_playlists=good, moon=good)
        self.assertFalse(s._has_something("stereo", state))
        self.assertTrue(s._has_something("stereo", state, True))
        self.assertFalse(s._has_something("stereo", dict(state, sonos_playlists=None), True))
        self.assertTrue(s._has_something("stereo", dict(state, sonos=good, sonos_playlists=None)))

    def test_kermit_gets_the_news(self):
        from scenes.news import HELLO, LOGO
        news = show.SCENES["news"](sample=True)
        self.assertEqual(news.starts, sorted(news.starts))
        logo, first = (next(k for k, line in enumerate(news.shown) if line.startswith(what)) for what in ("     .####", "1. "))
        self.assertLess(logo, first)
        self.assertLess(news.online, HELLO)                  # the call goes through behind the frog
        self.assertLess(news.starts[logo] - HELLO, .1)       # then the logo comes right away
        self.assertLess(news.starts[first], 10)              # it gets to the news soon
        self.assertLess(max(map(len, LOGO.split("\n"))) * 7, 480)
        i = HELLO * news.fps
        self.assertGreater((news.frame(i - 1) ^ news.frame(i + 1)).sum(), 2000)                 # the frog says hello, then goes

    def test_citi_bikes_whatever_there_is(self):
        far = dict(name="A Very Long Street Name & An Even Longer Avenue Name Plaza", miles=.2, bikes=0, electric=0, docks=0)
        for data in (dict(bikes=5, electric=5, docks=0), dict(bikes=0, electric=0, docks=9, name=None, nearby=[]), dict(bikes=0, electric=0, docks=0),
                     dict(bikes=150, electric=70, docks=90, name="Here", nearby=[far] * 9)):
            self.put("citibike", data)
            bikes = show.SCENES["citibike"]()
            self.assertTrue((bikes.frame(60) ^ bikes.frame(0))[280:].any())             # somebody's riding by, outside the windows

    def test_the_eyes_watch_the_bike_and_the_dogcow_faces_ahead(self):
        from scenes import citibike
        bikes = show.SCENES["citibike"](sample=True)
        x, y, w, h = citibike.EYES
        def pupil(t):                                        # the middle of the black in the left eye
            eye = ~bikes.frame(int(t * bikes.fps))[y + 30:y + h - 12, x + 18:x + 57]
            rows, across = np.mgrid[:eye.shape[0], :eye.shape[1]]
            inside = ((across - 19) / 18) ** 2 + ((rows - 50) / 41) ** 2 < 1
            return across[eye & inside].mean()
        self.assertLess(pupil(1.5), pupil(0) - 3)            # over on the left
        self.assertGreater(pupil(7), pupil(1.5) + 6)         # and off to the right
        right, left = (citibike._outing(3, 0, False, way) for way in (1, -1))
        for a, b in zip(right, left):
            self.assertTrue((a == b[:, ::-1]).all())
        dog = citibike.art.cairo("z", 2)[1][:, ::-1]         # Kare's looks to the left
        self.assertTrue(right[1][-dog.shape[0]:, 6:6 + dog.shape[1]][dog].all())
        for i in range(0, bikes.frames, 5):                  # out to the right, home to the left, never backwards
            now, soon = citibike._where(i / bikes.fps), citibike._where((i + 1) / bikes.fps)
            if now and soon:
                self.assertGreater((soon[0] - now[0]) * now[1][2], 0)

    def test_a_quiet_airport_is_left_out(self):
        self.put("traffic", dict(samples.traffic(), planes=[]))
        atc = show.SCENES["atc"]()
        self.assertEqual((atc.tour, atc.stops()), ([], 0))
        self.assertTrue(atc.frame(atc.frames - 1).any())

    def test_tails_are_short(self):
        atc = show.SCENES["atc"](sample=True)
        long = lambda t: sum(np.hypot(a[0] - b[0], a[1] - b[1]) for a, b in zip(t, t[1:]))
        for v, miles in ((atc.region[0], 6.6), (atc.close[0], 6)):
            path = [[atc.now - 600 + 60 * n, -73.9, 40.3 + n / 20, 8000] for n in range(11)]          # 3 miles a minute
            x, y = v.xy(-73.9, 40.8)
            p = dict(path=path, dx=0, dy=0)
            self.assertAlmostEqual(long(atc._tail(v, p, x, y)) / v.mile, miles, 2)
            self.assertEqual(atc._tail(v, dict(path=[], dx=0, dy=0), x, y), [(x, y), (x, y)])

class Feeds(WithFolder):
    def test_notices(self):
        now = int(time.time())
        n = lambda name, until: dict(id=name, title="", text=name, priority=3, sent=now, until=until, icon=None, font=None, click=None, picture=None)
        self.put("message", dict(urgent=None, latest=None, notices=[n("lunch", now + 60), n("breakfast", now - 60)]))
        self.assertEqual([m["id"] for m in feeds.notices()], ["lunch"])
        self.put("message", dict(urgent=None, latest=None))          # as an older data service would say it
        self.assertEqual(feeds.notices(), [])

    def test_delays_in_words(self):
        got = feeds.airport_delays(["EWR", "JFK", "LGA"], sample=True)
        self.assertEqual([(d["code"], d["what"]) for d in got], [("EWR", "Departures 16 to 30 min late"), ("LGA", "Ground stop until 5:15 pm")])
        self.assertEqual(feeds._trouble(dict(kind="ground_delay", average_min=79)), "Delays average 1 h 19 min")

    def test_stale_delays_arent_shown_but_old_planes_are(self):
        self.put("airport_delays", age=3600)
        self.put("traffic", age=3600)
        self.assertEqual(feeds.airport_delays(["LGA"]), [])
        self.assertTrue(feeds.traffic()["live"])

    def test_a_newer_format_is_left_alone(self):
        self.put("moon", format=2)
        self.assertIsNone(feeds.load("moon"))


class Choices(WithFolder):
    def test_skips_what_has_nothing_to_say(self):
        self.put("moon")
        self.put("plane", dict(plane=None), empty=True)
        self.put("sp500", age=3600)
        s = show.Show(["moon", "plane", "stocks", "numbers", "atc"], skip=True)
        self.assertEqual(s._find(0, 1)[0], 3)
        self.assertEqual(s._find(3, 1)[0], 0)
        self.assertEqual(s._find(3, -1)[0], 0)

    def test_starts_with_whatever_works(self):
        self.assertEqual(show.Show(["moon", "atc", "numbers"], skip=True).scene.name, "numbers")

    def test_makes_a_scene_again_only_with_new_data(self):
        self.put("moon")
        s = show.Show(["moon", "numbers"], skip=True)
        first = s.scene
        self.assertIs(s._find(1, 1)[1], first)
        self.put("moon", age=5)
        self.assertIsNot(s._find(1, 1)[1], first)

    def test_an_emergency_comes_first_but_only_once(self):
        self.put("moon")
        s = show.Show(["moon", "hiragana", "numbers", "alert"], skip=True)
        self.assertEqual(s.names[s._next(0)[0]], "hiragana")
        self.put("aurora", dict(samples.ALL["aurora"](), kp=5))
        self.assertNotIn("alert", [s.names[s._next(k)[0]] for k in range(3)])       # it's up, but nothing to interrupt for
        self.assertNotIn("alert", s.available())
        self.assertEqual(s._excuse("alert")[0], "Nothing here")
        self.put("squawks")
        at, scene = s._next(0)
        self.assertEqual(scene.name, "alert")
        s._switch(at, scene)
        self.assertEqual(s.names[s._next(s.k)[0]], "hiragana")                          # picks up where it was
        s._switch(1, s._ready("hiragana"))
        self.assertEqual(s.names[s._next(1)[0]], "numbers")

    def test_what_is_an_emergency(self):
        now = int(time.time())
        quake = lambda mag, tsunami=False, ago=600, lat=36, lon=141: dict(magnitude=mag, place="Honshu", time=now - ago, lat=lat, lon=lon, depth_mi=9, tsunami=tsunami)
        for quakes, many in (([quake(5.1)], 0), ([quake(5.6)], 1), ([quake(4.8, True)], 1), ([quake(7, ago=8 * 3600)], 0)):
            self.put("tokyo_quakes", dict(quakes=quakes))
            self.assertEqual(len(emergencies(True)), many, quakes)
        for quakes, many in (([quake(6)], 0), ([quake(6.6)], 1), ([quake(8, lat=-31, lon=58)], 0)):
            self.put("quakes", dict(quakes=quakes))
            self.assertEqual(len(emergencies(True)), many, quakes)
        self.put("tokyo_quakes", dict(quakes=[quake(7.1)]))
        self.put("quakes", dict(quakes=[dict(quake(7), time=now - 600)]))
        self.assertEqual(emergencies(True), [("Earthquake in Japan", "USGS")])       # the same one, in both
        self.put("tokyo_quakes", dict(quakes=[])); self.put("quakes", dict(quakes=[]))
        city = lambda head, **more: dict(dict(headline=head, words="Stay away.", severity="Extreme", urgency="Immediate", category="Safety", sent=now), **more)
        self.put("city_alerts", dict(alerts=[city("Mass Transit Disruption", category="Transport"), city("Flood Advisory", severity="Moderate"), city("Subway Service Restored"),
                                             city("Building Collapse")]))
        self.assertEqual(emergencies(True), [("Building Collapse", "Notify NYC")])
        self.put("city_alerts", dict(alerts=[]))
        self.put("message", dict(latest=None, urgent=dict(title="", text="Call home", sent=now, until=now + 60)))
        self.assertEqual(emergencies(True), [("Urgent", "ntfy")])
        self.put("message", dict(latest=dict(title="", text="Lunch", sent=now, until=now + 60), urgent=None))
        self.assertEqual(emergencies(True), [])

    def test_the_station_is_announced(self):
        now = dt.datetime(2026, 12, 26, 18, 0).timestamp()
        one = lambda away, **k: dict(dict(starts=now + away, peaks=now + away + 120, ends=now + away + 300, degrees=36, from_deg=330, to_deg=97), **k)
        places = lambda away, more=(): [dict(name="New York", passes=[*more, one(away)]), dict(name="New Paltz", passes=[one(away + 10, degrees=88)])]
        self.assertEqual(alarms.flyovers(places(90000), now), [])                       # not yet
        (a, head, words, *_, more), = alarms.flyovers(places(43200), now)
        self.assertEqual((head, more["rank"]), ("Space Station, Tomorrow", alarms.INFO))
        self.assertTrue("northwest at 6:00 AM tomorrow, from New York or New Paltz" in words and "straight up" in words, words)
        (b, head, _, _, first, _), = alarms.flyovers(places(600), now)
        self.assertEqual((head, first, a == b), ("Space Station, Soon", True, False))
        self.assertEqual(alarms.flyovers(places(-60), now)[0][1], "Space Station, Now")
        self.assertEqual(alarms.flyovers([dict(name="New York", passes=[one(-900)])], now), [])
        self.assertEqual(alarms.flyovers([], now), [])

    def test_flags(self):
        import flags
        seen = {flags.flag(c).tobytes() for c in (*flags.ACROSS, *flags.DOWN, *flags.NORDIC, "US", "CN", "CA", "JP", "GB", "IN", "CH", "TR", "IL", "KR", "BR", "??")}
        self.assertGreater(len(seen), 30)
        self.assertEqual(flags.flag("US").shape, (40, 60))

    def test_which_alerts_pop_up(self):
        """Holding the right knob in Alerts says which, and for how long, even with nothing wrong."""
        now = int(time.time())
        s = show.Show(["numbers", "alert"], skip=True)
        self.assertTrue(wait(s, lambda: not s.change))
        self.put("message", dict(urgent=None, latest=None, notices=[]), empty=True)
        self.assertNotIn("alert", s.available())
        s._open("alert")
        self.assertTrue(wait(s, lambda: s.asking))
        self.assertEqual((s.asking["bare"][0], s.asking["bare"][2]), ("Nothing here", "Settings"))
        self.assertEqual([r.now("alert") for r in show.SCENES["alert"].settings()], ["Notice and up", "Medium"])
        self.assertEqual(s.names[s._next(0)[0]], "numbers")                             # it doesn't come round by itself
        s.key("left"); s.key("down")                        # Settings, over the app that was on
        self.assertEqual((s.scene.name, s.asking["name"], len(s.asking["rows"])), ("numbers", "alert", 2))
        s.tick()
        s.press("right"); s.press("down"); s.press("right"); s.press("right"); s.tick()         # the slider, as far as it goes
        self.assertEqual((alarms.stays(), s.asking["held"]), (20, True))
        s.press("down"); s.press("left"); s.press("down"); s.press("left"); s.tick(); s.press("down")
        self.assertEqual(prefs.get("alert", "rank"), "Info and up")
        s.press("down-hold")
        self.assertIsNone(s.asking)
        s.tick()
        note = lambda n, priority: dict(id=n, title="", text=n, priority=priority, sent=now, until=now + 9000, icon=None, font=None, click=None, picture=None)
        self.put("message", dict(urgent=dict(title="", text="Fire", sent=now, until=now + 9000), latest=None, notices=[note("a", 2), note("b", 4), note("c", 5), dict(note("d", 4), sent=now - 7200)]))
        self.put("squawks", dict(planes=[dict(flight="N1", type="Cessna", squawk="7600", miles=3, bearing_deg=90, altitude_ft=900)]))
        for choice, want in (("Info and up", ["Fire", "b", "N1", "a"]), ("Notice and up", ["Fire", "b"]), ("Emergency only", ["Fire"])):
            prefs.put("alert", "rank", choice)
            self.assertEqual([next(w for w in ("Fire", "N1", "a", "b") if b[2].startswith(w)) for b in alarms.popping()], want)
        self.assertEqual((s._due("b", alarms.NOTICE), s._due("c", alarms.EMERGENCY)), (True, True))
        s.popped = dict(b=(now - 130, now - 130), c=(now - 130, now - 130))
        self.assertEqual((s._due("b", alarms.NOTICE), s._due("c", alarms.EMERGENCY)), (False, True))               # only an emergency comes back
        for rank, blinks in ((alarms.NOTICE, 0), (alarms.EMERGENCY, 24)):
            self.assertEqual(len(list(alert.Popup(("x", "Hello", "You", "ntfy", False, dict(rank=rank))).over(np.zeros((H, W), bool)))), blinks + alarms.stays(rank) * transitions.FPS)

    def test_an_emergency_pops_up_over_a_locked_scene(self):
        from scenes import alert
        self.put("moon")
        with mock.patch.object(show, "LOOK", 0), mock.patch.object(alarms, "STAYS", (3, 3, 3)):
            s = show.Show(["numbers", "moon", "alert"], skip=True)
            self.assertTrue(wait(s, lambda: not s.change))
            s.lock()
            now = int(time.time())
            self.put("message", dict(latest=None, urgent=dict(title="Fire", text="Get out", sent=now, until=now + 600)))
            s.start, i = time.time() - 5, s.i
            self.assertTrue(wait(s, lambda: s.change and s.told))
            self.assertTrue(wait(s, lambda: not s.change))
            self.assertEqual((s.scene.name, bool(s.locked)), ("numbers", True))
            self.assertGreater(time.time() - s.start, 4.5)                             # it picks up where it was
            for _ in range(60):
                s.tick(); time.sleep(.002)
            self.assertIsNone(s.change)                      # and it doesn't come straight back

    def test_the_buttons(self):
        self.put("moon")
        s = show.Show(["moon", "hiragana"], skip=True)
        self.assertTrue(wait(s, lambda: not s.change))
        s.press("power")
        self.assertFalse(s.tick()[0].any())
        s.press("right")                                    # the first press only wakes it
        self.assertEqual((s.off, s.wheel, s.list), (False, None, None))
        self.assertTrue(s.tick()[0].any())
        s.start -= 3
        s.press("saver")
        a = s.tick()[0].copy()
        for _ in range(40):                                  # some of them start in the dark
            b = s.tick()[0]
        self.assertTrue((a ^ b).any() and s.saver)
        time.sleep(.3)
        s.press("pagedown")
        self.assertEqual((s.saver, s.list, s.scene.name), (None, None, "moon"))
        self.assertLess(abs(time.time() - s.start - 3), .25)            # it goes on from where it was
        s.press("saver"); s.press("power")
        self.assertTrue(s.off and not s.saver)
        s.press("power")
        self.assertFalse(s.off)
        s.press("mute")
        self.assertTrue(s.muted)
        s.press("lock")
        self.assertTrue(s.locked)

    def test_play_and_pause(self):
        """The button works whatever's on the screen, and leaves that alone."""
        s = show.Show(["stereo", "moon"], sample=True)
        s.sample, s.change = False, None
        said = lambda: (s.tuning.join(5), s.note[0])[1]
        with mock.patch("feeds.toggle", side_effect=[False, True, None, False, True]) as toggle:
            s.press("play")
            self.assertEqual(said(), "Music paused")
            s.press("play")
            self.assertEqual(said(), "Music on")
            s.press("play")
            self.assertIn("answering", said())
            s.press("saver"); s.press("play"); s.tuning.join(5)
            self.assertTrue(s.saver)
            s.press("power"); s.press("play"); s.tuning.join(5)
            self.assertTrue(s.off)
            self.assertEqual(toggle.call_count, 5)

    def test_quiet(self):
        self.put("moon")
        with mock.patch.object(show, "LOOK", 0):
            s = show.Show(["numbers", "moon", "alert"], skip=True)
            s.press("quiet"); s.press("quiet")
            self.assertEqual((s.silent, s.note[0]), (True, "No alerts"))
            self.assertTrue(wait(s, lambda: not s.change))
            now = int(time.time())
            note = dict(id="n", title="", text="Lunch", priority=4, sent=now, until=now + 600, icon=None, font=None, click=None, picture=None)
            self.put("message", dict(latest=None, urgent=dict(title="Fire", text="Get out", sent=now, until=now + 600), notices=[note]))

            def nothing():
                for _ in range(60):
                    s.tick(); time.sleep(.002)
                self.assertFalse(s.change)
            nothing()
            self.assertEqual((s.told, [s._next(k)[1].name for k in (0, 1)]), (set(), ["moon", "numbers"]))
            s.press("quiet")
            self.assertEqual((s.quiet, s.silent, s.note[0]), (None, False, "Alerts are on"))
            s.press("quiet")                                # now only the emergency comes
            self.assertEqual((s.silent, s.note[0]), (False, "Only emergencies"))
            self.assertTrue(wait(s, lambda: s.change and s.told))
            self.assertEqual(s.told, {f"message{now}"})
            s.change = None
            nothing()
            s.press("quiet"); s.press("quiet")              # and then the other one
            self.assertTrue(wait(s, lambda: s.change and "noticen" in s.told))

    def test_a_click_turns_the_button_black_and_closes_the_box(self):
        from scenes import alert
        self.put("moon")
        was = np.zeros((H, W), bool)
        link = "https://example.com/"
        some = [alert.Popup(("id", "Fire", "Get out", "ntfy", True, dict(rank=rank, kind=kind, click=link if kind == "message" else None))) for rank, kind in
                ((alarms.EMERGENCY, "message"), (alarms.NOTICE, "message"), (alarms.EMERGENCY, "wind"))]
        for box in [*some, None]:
            for after in (0, 3, 40, 200):                   # before it's begun, while the screen blinks, and with the words and the code
                if box is None and after > 100:
                    continue
                s = show.Show(["moon"], sample=True)
                s.back = time.time(), s.start
                s.change = box.over(was) if box else transitions.sorry(was, "No.")
                x, y = box.button if box else (W // 2 + 143, H // 2 + 36)
                button = np.s_[y - 4:y + 4, x - 44:x - 30] if box else np.s_[y - 4:y + 4, x - 28:x - 22]
                for _ in range(after):
                    f = s.tick()[0]
                s.press("down")
                shown = 0
                while s.change:
                    f = s.tick()[0]
                    if s.change:
                        shown += 1
                        self.assertLess(f[button].mean(), .5, (after, shown))
                self.assertEqual(shown, transitions.FLASH - 1)
        s.back = time.time(), s.start
        s.change = some[0].over(was)
        s.tick(); s.press("down"); s.press("down"); s.tick()  # two clicks: it's gone at once
        self.assertIsNone(s.change)

    def test_acknowledged_or_only_closed(self):
        from scenes import alert
        self.put("moon")
        now, was = time.time(), np.zeros((H, W), bool)
        flood = lambda name, rank=alarms.NOTICE: (name, "Flood Watch", "Water.", "NWS", True, dict(rank=rank, level=3, about="Flood Watch"))
        s = show.Show(["moon"], skip=True)
        s.names = ["moon", "alert"]

        def pops(b):
            s.change = s.back = None
            s.popped = {}
            s.looking = mock.Mock(done=lambda: True, result=lambda: [b])
            s._interrupt()
            return bool(s.change)
        self.assertTrue(pops(flood("a")))
        s.tick(); s.press("left"); s.press("right"); s.press("down")
        self.assertFalse(s.hushed)                          # back on Close
        self.assertTrue(pops(flood("a")))
        s.tick(); s.press("right")
        self.assertTrue(s.up[1].never)                      # either way goes to the other one
        s.press("right"); s.press("pagedown")
        self.assertFalse(s.up[1].never)                     # and the knob for apps doesn't
        self.assertTrue(pops(flood("a")))
        s.tick(); s.press("left"); f = s.tick()[0]
        x, y = s.up[1].ok_at[0] - 142, s.up[1].ok_at[1]
        self.assertFalse(f[y - 3, x + 20:x + 100].any())    # the ring's round that one
        s.press("down")
        self.assertEqual([pops(flood("a")), pops(flood("b")), pops(flood("b", alarms.EMERGENCY)), pops(("c", "Heat", "Hot.", "NWS", True, dict(rank=alarms.INFO, level=3)))], [False, False, True, True])
        self.assertIn("b", s.told)
        later = lambda b, days: alarms.is_hushed(b, s.hushed, now + days * 86400)
        self.assertEqual([later(flood("a", alarms.EMERGENCY), 2), later(flood("b"), 2)], [True, False])                 # that one for good, the next one a day later
        for kind, link in (("message", None), ("message", "https://example.com/"), ("wind", None)):
            box = alert.Popup(("id", "Fire", "Get out", "ntfy", True, dict(rank=alarms.EMERGENCY, kind=kind, click=link)))
            g, frames = box.over(was), []
            for k in range(24 + 19 * transitions.FPS):
                next(g)
            box.turned(-1)                                  # late, so it stays for longer. Then the arrow clicks Close, whatever was picked
            frames = list(g)
            self.assertEqual((len(frames), box.never), (alert.THINK * transitions.FPS, False))
            self.assertTrue((frames[0] != frames[-20]).any())

    def test_holding_the_knob_opens_the_alerts(self):
        now = int(time.time())
        for saver in (False, True):
            self.put("message", dict(latest=None, urgent=dict(title="Fire", text="Get out", sent=now, until=now + 600)))
            with mock.patch.object(show, "LOOK", 0):
                s = show.Show(["numbers", "alert"], skip=True)
                self.assertTrue(wait(s, lambda: not s.change))
                if saver:
                    s.press("saver")
                self.assertTrue(wait(s, lambda: s._popped_up()))
                s.press("right"); s.tick()
                self.assertEqual((s.up[1].never, bool(s.saver)), (True, saver))         # the knob's for the box, whatever's behind it
                s.press("down-hold")
                self.assertFalse(s.hushed)
                self.assertTrue(wait(s, lambda: s.scene.name == "alert" and not s.change and not s.steps))
                self.assertIsNone(s.saver)

    def test_each_step_of_quiet_has_its_face(self):
        s, faces = show.Show(["moon"], sample=True), set()
        s.change = None
        for under in ("until 4 in the morning", "until 4 in the morning", ""):
            s.press("quiet")
            _, _, face, said = s.note
            faces.add(face[0].tobytes())
            self.assertEqual(said, under)
            self.assertEqual(s.tick()[0].shape, (H, W))
        self.assertEqual(len(faces), 3)

    def test_an_alert_waits_for_the_app_picker(self):
        self.put("moon")
        with mock.patch.object(show, "LOOK", 0):
            for opens in ("pageup", "up-hold", "down-hold"):
                s = show.Show(["alert", "moon", "numbers"], skip=True)
                s.pins = ["moon", "numbers"]
                self.assertTrue(wait(s, lambda: not s.change))
                if opens == "down-hold":                    # what pops up, and for how long
                    s._open("alert")
                    self.assertTrue(wait(s, lambda: s.asking))
                    s.press("left"); s.press("down")
                else:
                    s.press(opens)
                self.assertTrue(s.list or s.asking, opens)
                now = int(time.time())
                self.put("message", dict(latest=None, notices=[], urgent=dict(title="Fire", text="Get out", sent=now, until=now + 600)))
                for _ in range(60):
                    s.tick(); time.sleep(.002)
                self.assertFalse(s.change or s.popped, opens)
                if s.list:
                    at = s.list["at"]
                    s.press("pagedown")
                    self.assertTrue(s.list["at"] != at or opens == "pageup")            # the knob is still the list's
                    s.list["when"] -= 999                   # they walk away
                else:
                    s.asking["when"] -= 999
                self.assertTrue(wait(s, lambda: s.change and s.popped), opens)
                self.assertFalse(s.list or s.asking)
                self.put("message", dict(latest=None, urgent=None, notices=[]))

    def test_the_web_page_has_every_control(self):
        import serve
        for name in show.KEYS + show.BUTTONS:
            self.assertRegex(serve.PAGE, f'data-(do|back|on|press)="{name}"')
        self.assertNotIn("<select", serve.PAGE)

    def test_the_notice_board_by_itself(self):
        import serve
        b = serve.Board(sample=True)
        first = b.picture()
        self.assertEqual(first.shape, (H, W))
        was = b.scene
        b.picture()
        self.assertIs(b.scene, was)
        with mock.patch("feeds.notices", return_value=[]):
            b.picture()
        self.assertIsNot(b.scene, was)

    def test_it_sleeps_when_nobody_watches(self):
        import serve
        s = show.Show(["numbers", "moon"], skip=True)
        ticks, tick = [], s.tick
        s.tick = lambda: ticks.append(1) or (tick()[0], .01)
        with mock.patch.multiple(serve, IDLE=.3, SNORE=.05, STILL=.02):
            screen = serve.Screen(s)
            server = serve.Server(("127.0.0.1", 0), serve.handler(screen))
            for run in (server.serve_forever, screen.run):
                threading.Thread(target=run, daemon=True).start()

            def ask(path):
                with urllib.request.urlopen(f"http://127.0.0.1:{server.server_port}{path}", timeout=9) as r:
                    return r.read(30000)

            def sleeps():
                end = time.time() + 5
                while not screen.asleep and time.time() < end:
                    time.sleep(.01)
                self.assertTrue(screen.asleep)
            try:
                sleeps()                                    # nobody has looked yet
                many, beat = len(ticks), screen.beat
                for _ in range(8):                          # asking how it is isn't watching
                    self.assertIn(b'"asleep": true', ask("/status.json")); self.assertIn(b"true", ask("/healthz")); time.sleep(.02)
                self.assertEqual(len(ticks), many)
                self.assertGreater(screen.beat, beat)       # but it's alive
                for path in "/screen.png", "/screen.bin":
                    sleeps()
                    number = screen.number
                    ask(path)
                    self.assertGreater(screen.number, number)       # a new picture, not the one from before
                sleeps()
                with urllib.request.urlopen(f"http://127.0.0.1:{server.server_port}/stream", timeout=9) as r:
                    for _ in range(8):                      # as long as someone's watching, it stays awake
                        r.read(2000); time.sleep(.1)
                        self.assertFalse(screen.asleep)
                sleeps()                                    # and they left
                screen.press(lambda: s.press("mute"))       # a key wakes it, too
                time.sleep(.2)
                self.assertTrue(s.muted)
                sleeps()
            finally:
                screen.stopping = True
                screen.wake.set()
                server.shutdown(); server.server_close()

    def _tapes(self, *names):
        """A folder of sounds, and nothing chosen yet, at noon."""
        import sounds, wave
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        for name in names:
            with wave.open(os.path.join(folder.name, name + ".wav"), "wb") as w:
                w.setparams((1, 1, 1000, 0, "NONE", "")); w.writeframes(bytes(170))
        for patch in (mock.patch.object(sounds, "FOLDER", folder.name), mock.patch.object(sounds, "quiet", return_value=False), mock.patch.dict(prefs.KEPT, {}, clear=True)):
            patch.start()
            self.addCleanup(patch.stop)
        sounds.data.cache_clear()
        self.addCleanup(sounds.data.cache_clear)
        return folder.name

    def test_sounds(self):
        import sounds
        self._tapes("Simple Beep", "Click", "Quack")
        s = show.Show(["numbers", "alert", "atc"], skip=True)
        self.assertTrue(wait(s, lambda: not s.change))
        for key in ("right", "pagedown", "up", "down-hold"):
            s.press(key)
            self.assertEqual((s.heard(), s.heard()), (["Click"], []), key)
        s.press("right"); s.press("right")
        self.assertEqual(s.heard(), ["Click"])              # at once, they're one
        s.press("lock"); s.press("lock")
        self.assertEqual(s.heard(), [])                     # only the knobs click
        s.press("mute"); s.press("right"); s.tick()
        self.assertEqual((s.muted, s.cues), (True, []))
        s.press("mute")
        self.assertEqual(s.heard(), ["Simple Beep"])        # it says how loud it is
        with mock.patch.object(sounds, "quiet", return_value=True):
            s.press("right"); s.sound("emergency")
        self.assertEqual(s.cues, [])
        prefs.put("sounds", "emergency", "Quack")
        note = lambda rank: ("x", "Hello", "You", "ntfy", False, dict(rank=rank))
        for rank, noises in ((alarms.NOTICE, ["Simple Beep"]), (alarms.EMERGENCY, ["Quack"])):
            s.list = s.asking = s.change = s.back = None
            s.popped = {}
            s.looking = mock.Mock(done=lambda: True, result=lambda: [note(rank)])
            s._interrupt()
            self.assertEqual([n for _, n in s.cues], noises)
            self.assertEqual(s.heard(), noises[:1])
            s.press("down")                                 # closed, so that's enough of it
            self.assertEqual([n for _, n in s.cues], ["Click"])
            s.cues = []
        s.change = s.back = None
        s.go_to("atc")                                      # it has nothing, and a box says so
        self.assertTrue(wait(s, lambda: s.change))
        self.assertEqual(s.heard(), ["Simple Beep"])

    def test_a_click_on_the_paper_has_all_of_it(self):
        story = lambda n, **k: dict(dict(title=f"Story {n}", words="How it starts.", picture=None, shows="", credit="", by="Pat Doe", sent=int(time.time()) - 7200, link=f"https://www.npr.org/{n}", whole=["More of it. " * 9] * 9), **k)
        old = dict(year=1950, title="Pat", picture=None, text="Something happened.")
        self.put("history", dict(date=f"{dt.date.today()}", stories=[dict(old, about="The Event", words="It was in 1950.", link="https://en.wikipedia.org/wiki/E"), old]))
        self.put("news", dict(headlines=["x"], stories=[story(1), story(2, whole=[]), story(3, whole=[], words="")]))
        g = show.SCENES["gazette"]()
        self.assertEqual((g.first_news, [g.has_more(n) for n in range(g.stops())]), (2, [True, False, True, True, False]))
        for n, far in ((0, 0), (1, None), (2, 600), (3, 0), (4, None)):
            f = g.pick(n, True, 5, 5)
            self.assertEqual((f == g.pages[n]).all(), far is None, n)
            if far is not None:
                self.assertGreaterEqual(g.reading.far, far, n)
        first = g.pick(2, True, 5, 5)
        g.reading.turn(1)
        time.sleep(.3)
        self.assertTrue((first != g.pick(2, True, 5, 5)).any())                         # the knob goes through it

    def test_an_address_in_an_alert(self):
        for said, there in (("Rain. - http://www.weather.gov/safety/flood", "http://www.weather.gov/safety/flood"), ("Info: www.weather.gov/okx/. To view this message in ASL: http://on.nyc.gov/2g", "http://www.weather.gov/okx/"),
                            ("Visit NYC.gov/snow, or call 311.", "http://NYC.gov/snow"), ("(see https://a.org/b?c=1&d=(e)).", "https://a.org/b?c=1&d=(e)"), ("(see coned.com)", "http://coned.com"),
                            ("There may be flooding.Info: write to bob@nyc.gov, 0.5-1.5 inches.To view this message: http://x.gov", None), ("Stay in.Use stairs", None), ("", None)):
            self.assertEqual(alarms.address(said), there, said)

    def test_an_alerts_address_is_a_code_at_the_bottom(self):
        import qr
        from scenes import reader
        now = int(time.time())
        a = dict(event="Flood Watch", severity="Severe", urgency="Expected", headline="Flood Watch", words="Water. " * 80 + "- http://www.weather.gov/safety/flood", sent=now, until=now + 9000)
        self.put("weather_alerts", dict(alerts=[a, dict(a, event="High Wind Warning", words="Wind. " * 80)]))
        s = show.SCENES["alert"]()
        code = qr.picture("http://www.weather.gov/safety/flood", reader.CODE)
        high, wide = code.shape
        shown = {}
        for n, b in enumerate(s.found):
            s.pick(n, True, 5, 5)
            f = s.pick(n, True, 500, 500)                   # the end of it
            self.assertTrue(b[5]["whole"].endswith(("Water.", "Wind.")))
            shown[b[1]] = any((f[y:y + high, x:x + wide] == code).all() for y in range(H - high) for x in range(10, 30)), s.reading.long - s.reading.far / reader.SPEED
        self.assertEqual({k: v[0] for k, v in shown.items()}, {"Flood Watch": True, "High Wind Warning": False})
        self.assertGreater(shown["Flood Watch"][1], shown["High Wind Warning"][1] + 15)         # time to get a telephone out
        many = len(reader.Page("a", "b", "c", ["d"]).paper)
        self.assertEqual(len(reader.Page("a", "b", "c", ["d"], link="http://a.b/" + "x" * 400).paper), many)          # too long for one

    def test_the_alarm_center_beeps(self):
        self._tapes("Simple Beep", "Click", "Quack")
        prefs.put("sounds", "emergency", "Quack")
        now = int(time.time())
        self.put("message", dict(latest=None, urgent=dict(title="Fire", text="Get out", sent=now, until=now + 600)))
        some = [(f"b{k}", "Flood Watch", "Water.", "NWS", False, dict(level=3, rank=rank)) for k, rank in enumerate((alarms.EMERGENCY, alarms.NOTICE, alarms.INFO))]
        want = ["Simple Beep", "Simple Beep", "Quack"]                                  # the worst is the last to pop up
        with mock.patch.object(alarms, "standing", return_value=some), mock.patch.object(show, "popping", return_value=[]):
            for time_ in ("Medium", "Short", "Long"):
                s = show.Show(["numbers", "alert"], skip=True)
                s.times["alert"] = time_
                s.go_to("alert") if s.scene.name != "alert" else None
                s.opened = False
                self.assertTrue(wait(s, lambda: s.scene.name == "alert" and not s.change), time_)
                s.cues = []

                def run(many):
                    heard = []
                    for _ in range(many):
                        s.tick()
                        heard += s.heard()
                    return heard
                self.assertEqual(run(s.scene.opening), want, time_)
            s.lock()
            s.i = 0
            self.assertEqual(run(s.scene.opening), [])      # round again, and not a word
            for quiet, silent, hears in ((time.time() + 999, False, ["Quack"]), (time.time() + 999, True, [])):
                s = show.Show(["numbers", "alert"], skip=True)
                s.go_to("alert")
                self.assertTrue(wait(s, lambda: s.scene.name == "alert" and not s.change))
                s.quiet, s.silent, s.cues, s.i, s.noises = quiet, silent, [], 0, dict(s.scene.noises)
                self.assertEqual(run(s.scene.opening), hears)

    def test_when_it_is_quiet(self):
        import sounds
        at = lambda h: time.mktime((2026, 12, 28, h, 30, 0, 0, 0, -1))
        with mock.patch.dict(prefs.KEPT, {}, clear=True):
            self.assertEqual([h for h in range(24) if sounds.quiet(at(h))], [0, 1, 2, 3, 4, 5, 6, 7, 22, 23])
            prefs.put("sounds", "from", "1 PM"); prefs.put("sounds", "until", "3 PM")
            self.assertEqual([h for h in range(24) if sounds.quiet(at(h))], [13, 14])
            prefs.put("sounds", "from", "3 PM")             # no time at all
            self.assertFalse(any(sounds.quiet(at(h)) for h in range(24)))
            prefs.put("sounds", "from", "Never")
            self.assertFalse(any(sounds.quiet(at(h)) for h in range(24)))
            prefs.put("sounds", "from", "teatime")
            self.assertEqual(sounds.hours(), ("10 PM", "3 PM"))

    def test_picking_sounds(self):
        import sounds
        self._tapes("Simple Beep", "Click", "Quack")
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(show, "KEEP", os.path.join(folder, "settings.json")):
            s = show.Show(["numbers", "moon", "sounds"], sample=True)
            self.assertNotIn("sounds", [s.names[s._next(k)[0]] for k in range(3)])          # never by itself
            s.sample = False
            s.press("mute-hold")
            self.assertTrue(wait(s, lambda: s.scene.name == "sounds" and not s.change))
            s.heard()
            s.press("down"); s.tick()                       # the first menu: None, Click, Quack, Simple Beep
            self.assertEqual(s.heard(), ["Click"])
            s.press("left"); s.tick()
            self.assertEqual(s.heard(), ["Quack"])          # that sound, in place of the click
            s.press("down-hold"); s.tick()                  # never mind
            self.assertEqual((s.scene.to, sounds.chosen("alert")), (None, "Simple Beep"))
            s.press("down"); s.press("left"); s.press("down"); s.tick()
            self.assertEqual((s.scene.to, sounds.chosen("alert")), (None, "Quack"))
            with open(show.KEEP) as f:
                self.assertEqual(json.load(f)["prefs"], dict(sounds=dict(alert="Quack")))
            self.assertEqual([r["name"] for r in sounds.ready()][:4], ["Quack", "Simple Beep", "Click", "Modem"])
            s.heard()
            s.press("down"); s.press("left"); s.press("left"); s.press("down")
            self.assertEqual((sounds.chosen("alert"), s.scene.cue), ("None", None))
            many = len(s.scene._menus())
            s.press("left"); s.press("left")
            self.assertEqual(s.scene.at, many)              # past OK, inside the apps
            before = s.scene.frame(0)
            for on in (False, True):
                s.press("down")
                self.assertEqual(sounds.inside(), on)
                self.assertEqual("Modem" in [r["name"] for r in sounds.ready()], on)
                self.assertEqual((s.scene.frame(0) == before).all(), on)
            s.press("left"); s.press("left"); s.press("down")                       # and past until
            self.assertEqual(s.scene._menus()[s.scene.at][0], "from")
            for _ in range(24):
                s.press("left")
            s.press("down"); s.tick()
            self.assertEqual((sounds.hours()[0], len(s.scene._menus())), ("Never", many - 1))
            before = s.scene.frame(0)
            s.press("right"); s.press("right")              # OK
            self.assertTrue((before != s.scene.frame(0))[300:].any())
            s.press("down")
            self.assertTrue(wait(s, lambda: s.scene.name == "numbers" and not s.change))    # where we were
            self.assertFalse(s.by_hand)
            s.press("mute-hold")
            self.assertTrue(wait(s, lambda: s.scene.name == "sounds" and not s.change))
            s.before = None                                 # or if there's no such place, what's next
            s.press("left"); s.press("down")
            self.assertTrue(wait(s, lambda: s.scene.name != "sounds"))
        os.remove(os.path.join(sounds.FOLDER, "Quack.wav"))
        prefs.put("sounds", "alert", "Quack")
        self.assertEqual(sounds.chosen("alert"), "Simple Beep")                         # it's gone

    def test_one_speaker(self):
        import io, sounds, wave
        folder = self._tapes()
        for name, wide, body, want in (("a", 1, bytes([0, 100, 200, 100]), bytes([50, 150])), ("b", 2, np.array([1000, -2000, 5, 7], "<i2").tobytes(), np.array([-500, 6], "<i2").tobytes())):
            with wave.open(os.path.join(folder, name + ".wav"), "wb") as w:
                w.setparams((2, wide, 44100, 0, "NONE", "")); w.writeframes(body)
            with wave.open(io.BytesIO(sounds.data(name))) as r:
                self.assertEqual((r.getnchannels(), r.getframerate(), r.readframes(9)), (1, 44100, want))

    def test_the_stream_says_what_to_play(self):
        import serve, sounds
        self._tapes("Simple Beep", "Click")
        self.assertIsNone(sounds.data("../numbers"))
        s = show.Show(["numbers"], sample=True)
        screen = serve.Screen(s)
        server = serve.Server(("127.0.0.1", 0), serve.handler(screen))
        for run in (server.serve_forever, screen.run):
            threading.Thread(target=run, daemon=True).start()
        home = f"http://127.0.0.1:{server.server_port}"
        try:
            self.assertIn(b"Simple Beep", urllib.request.urlopen(home + "/sounds").read())
            listed = json.load(urllib.request.urlopen(home + "/sounds.json"))
            self.assertEqual([r["name"] for r in listed][:3], ["Simple Beep", "Click", "Modem"])
            self.assertEqual(urllib.request.urlopen(home + "/sounds/Dance%2C%20Next%20Door.wav").read()[:4], b"RIFF")
            self.assertEqual(urllib.request.urlopen(home + listed[0]["url"]).read(), sounds.data("Simple Beep"))
            with urllib.request.urlopen(home + "/stream.bin?sounds", timeout=5) as loud, urllib.request.urlopen(home + "/stream.bin", timeout=5) as quiet:
                def heard(r, long):
                    found, end = [], time.time() + long
                    while time.time() < end:
                        kind, n = r.read(1), int.from_bytes(r.read(2), "big")
                        body = r.read(n)
                        found += [body.decode()] if kind == b"S" else []
                        self.assertIn(kind, (b"K", b"C", b"S"))
                    return found
                heard(loud, .3); heard(quiet, .1)
                screen.press(lambda: s.press("down"))
                screen.press(lambda: s.play("No Such Sound"))
                self.assertEqual(heard(loud, .6), ["Click"])
                self.assertEqual(heard(quiet, .3), [])
            s.scene.din = din = effects.Din()
            s.scene.frame = lambda i, frame=s.scene.frame: (setattr(din, "loop", "Siren"), frame(i))[1]
            s.wheel = s.change = None
            with urllib.request.urlopen(home + "/stream.bin?sounds=all", timeout=5) as every, urllib.request.urlopen(home + "/stream.bin?sounds", timeout=5) as some:
                def told(r, until, body=None):
                    found, end = [], time.time() + 4
                    while (not found or found[-1] != until) and time.time() < end:
                        kind, n = r.read(1), int.from_bytes(r.read(2), "big")
                        body = r.read(n)
                        found += [(kind, body.decode())] if kind not in b"KC" else []
                    return found
                screen.press(lambda: (setattr(s, "by_hand", True), setattr(s, "touched", time.time())))
                self.assertEqual(told(every, (b"M", "Siren")), [(b"M", "Siren")])
                screen.press(lambda: din.play("Honk"))
                self.assertEqual(told(every, (b"E", "Honk")), [(b"E", "Honk")])
                with urllib.request.urlopen(home + "/stream.bin?sounds=all", timeout=5) as late:                                # somebody who's just come hears it, too
                    self.assertEqual(told(late, (b"M", "Siren")), [(b"M", "Siren")])
                screen.press(lambda: s.press("mute"))
                self.assertEqual(sorted(told(every, (b"M", ""))), [(b"E", ""), (b"M", "")])
                screen.press(lambda: s.press("mute"))
                self.assertEqual(told(some, (b"S", "Simple Beep")), [(b"S", "Simple Beep")])                                    # and those who only want the Mac's get those
        finally:
            screen.stopping = True
            screen.wake.set()
            server.shutdown(); server.server_close()

    def test_sounds_we_made(self):
        import io, re, sounds, wave
        self._tapes("Click")
        self._recordings()
        self.assertEqual((sounds.names(), effects.LOOPS - set(effects.ALL)), (["Click"], set()))                        # they aren't in the menus
        size = 0
        for name in effects.ALL:
            body = sounds.data(name)
            size += len(body)
            with wave.open(io.BytesIO(body)) as r:
                self.assertEqual((r.getnchannels(), r.getsampwidth(), r.getframerate()), (1, 1, 22254), name)
                x = np.frombuffer(r.readframes(10 ** 7), np.uint8).astype(int) - 128
            self.assertTrue(.03 < len(x) / 22254 <= (16 if name in effects.LOOPS else 5), name)
            self.assertTrue(30 < abs(x).max() < 127, name)
            self.assertLess(abs(x[-1] - x[0]) if name in effects.LOOPS else abs(x[-1]), 30 if name in effects.LOOPS else 2, name)          # no tick at the end
        self.assertLess(size, 2 * 2 ** 20)                  # an ESP32 has to keep them all
        home, asked = os.path.dirname(os.path.abspath(effects.__file__)), set()
        for folder in ("", "scenes", "oldgames"):
            for file in os.listdir(os.path.join(home, folder)):
                if file.endswith(".py") and file != "effects.py":
                    with open(os.path.join(home, folder, file)) as f:
                        code = f.read()
                    asked |= {n for n in effects.ALL if f'"{n}"' in code}
                    for n in re.findall(r'din\.(?:play|step)\([^\n]*?"([A-Z][A-Za-z ,]+)"\)', code):
                        self.assertIn(n, effects.ALL, file)
        self.assertEqual(set(effects.ALL) - asked, set())  # none that nobody plays

    def _recordings(self):
        """An empty folder, for recordings that take the place of ours."""
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        patch = mock.patch.object(effects, "RECORDINGS", folder.name)
        patch.start()
        self.addCleanup(patch.stop)
        effects.data.cache_clear()
        self.addCleanup(effects.data.cache_clear)
        return folder.name

    def test_a_recording_takes_the_place_of_ours(self):
        import sounds
        self._tapes("Click")
        folder, ours = self._recordings(), effects.data("Chatter")
        with open(os.path.join(folder, "Chatter.wav"), "wb") as f:
            f.write(b"a recording")
        effects.data.cache_clear(); sounds.data.cache_clear()
        self.assertEqual(sounds.data("Chatter"), b"a recording")
        self.assertNotEqual(ours, b"a recording")
        self.assertEqual(sounds.data("Klaxon")[:4], b"RIFF")                            # the others are still ours

    def test_the_fortune_tellers_chimes(self):
        s = show.SCENES["horoscope"](sample=True)
        s.begin()
        heard = self._listen(s, 45)
        self.assertEqual({k for _, k in heard}, {"Sparkle"})
        self.assertEqual([when for when, _ in heard], [8, 20, 28, 40])                  # to the words, the next sign, and so on
        s.on = None
        self.assertEqual([when for when, _ in self._listen(s, 6, lambda t: s.pick(2, False, t, t))], [3])

        def curtain(by_hand, **more):
            """What's heard while it opens, and then while it closes."""
            out, w = [], show.Show(["numbers", "horoscope"], sample=True)
            w.change, w.touched, w.muted = None, time.time(), more.get("muted", False)
            for name in ("horoscope", "numbers"):
                w._switch(w.names.index(name), w._ready(name)) if not by_hand else (setattr(w, "steps", 1), setattr(w, "opened", True), w._switch(w.names.index(name), w._ready(name)))
                some = []
                while w.change:
                    w.tick()
                    some += [n for n in w.overheard() if n]
                out.append([n for n in some if n.startswith("Chimes")])
            return out
        plain = mock.patch("mystic.cloth", side_effect=lambda f, *a: f)                   # it takes a while to draw
        plain.start()
        self.addCleanup(plain.stop)
        with mock.patch("sounds.quiet", return_value=False), mock.patch.dict(prefs.KEPT, {}, clear=True):
            self.assertEqual(curtain(True), [["Chimes, Falling", "Chimes, Rising"]] * 2)
            self.assertEqual(curtain(False), [[], []])      # it's only come round by itself
            self.assertEqual(curtain(True, muted=True), [[], []])
        with mock.patch("sounds.quiet", return_value=True):
            self.assertEqual(curtain(True), [[], []])

    def test_a_din(self):
        d = effects.Din()
        rows = [(.2, "Pop"), (1, "Ball"), (5, "Bell")]
        run = lambda what, *times: [n for t in times for n in (d.follow(what, t, rows), d.take())[1]]
        self.assertEqual(run("a", 0, .5, 1.2), [])          # nobody's listening
        d.on = True
        self.assertEqual(run("a", 1.3, 1.4), [])            # and what they missed, they missed
        self.assertEqual(run("a", 0, .1, .2, .3, .9, 1, 1.1), ["Pop", "Ball"])
        self.assertEqual(run("b", .3, .3, .4), ["Pop"])     # another one
        self.assertEqual(run("b", 5.1, 5.2), [])            # it was somewhere else for a while
        self.assertEqual(run("c", 4.9, 5), ["Bell"])
        for n, want in ((3, []), (3, []), (4, ["Peg"]), (4, []), (2, ["Peg"])):
            d.step("wheel", n, "Peg")
            self.assertEqual(d.take(), want)
        d.play("Pop"); d.play("Ball"); d.play("Pop")
        self.assertEqual((d.take(), d.take()), (["Pop", "Ball"], []))

    def test_who_hears_the_apps(self):
        import sounds
        self._tapes("Click", "Simple Beep")
        s = show.Show(["gazette", "numbers"], sample=True)
        self.assertTrue(wait(s, lambda: not s.change))
        g, page = s.scene, s.scene.fps * 8

        def turn(key=None):
            """A page goes by, or somebody turns to it."""
            s.cues, s.inside = [], []
            if key:
                s.press(key)
            else:
                s.i = page * 2 if s.i // page != 2 else page
            s.tick()
            return s.heard(), s.overheard()
        turn(); self.assertEqual(turn(), ([], []))          # it's come round by itself
        self.assertEqual(turn("right"), ([], ["Page"]))     # in place of the click
        self.assertEqual(turn("right"), ([], ["Page"]))
        for patch in (mock.patch.object(sounds, "quiet", return_value=True), mock.patch.dict(prefs.KEPT, dict(sounds=dict(inside=False)))):
            with patch:
                self.assertNotIn("Page", turn("right")[1])
        s.press("mute")
        self.assertEqual(turn("right"), ([], []))
        s.press("mute"); turn()
        self.assertEqual(turn("right"), ([], ["Page"]))
        s.touched -= show.EARSHOT; s.tick()
        self.assertEqual(s.overheard(), [""])               # they've left, so whatever's still playing stops
        self.assertEqual(s.overheard(), [])
        s.wheel = None
        self.assertEqual(turn(), ([], []))
        s.by_hand, s.touched = True, time.time()            # opened by hand, it turns its pages out loud
        turn(); self.assertEqual(turn(), ([], ["Page"]))
        s.press("up"); s.tick()                             # the list of apps is up
        self.assertEqual(s.overheard(), [""])
        g.din.loop = s.under = "Siren"
        self.assertEqual(s.humming, "")
        s.list = None
        self.assertEqual(s.humming, "Siren")

    def _listen(self, scene, seconds, draw=None):
        """[(when, what)] that it says in that long, with what hums as (when, "+Siren") and (when, "-")."""
        out, was = [], ""
        for i in range(round(seconds * scene.fps)):
            din = scene.din
            din.on, din.loop = True, ""
            (draw or (lambda t: scene.frame(i)))(i / scene.fps)
            din = scene.din
            out += [(round(i / scene.fps, 1), n) for n in din.take()]
            if din.loop != was:
                was = din.loop
                out.append((round(i / scene.fps, 1), "+" + was if was else "-"))
        return out

    def test_the_apps_by_the_clock(self):
        make = lambda name: show.SCENES[name](sample=True)
        news = make("news")
        short = news.seconds
        news.hands_on(True)
        self.assertTrue(2 < news.seconds - short < 4)       # the call takes longer when somebody can hear it
        self.assertEqual(self._listen(news, news.seconds), [(.2, "Modem"), (round(news.off + .03, 1), "Hang Up")])
        self.assertAlmostEqual(news.online, .2 + effects.CONNECTED, delta=.3)
        for n in range(news.stops()):                       # nor does it ring at every headline
            self.assertEqual(self._listen(news, 1, lambda t: news.pick(n, False, t, t)), [])
        news.hands_on(False)
        self.assertEqual(news.seconds, short)
        board = make("departures")
        self.assertEqual(self._listen(board, 3)[0], (.1, "Board"))
        paper = make("gazette")
        self.assertEqual(self._listen(paper, 17), [(8, "Page"), (16, "Page")])
        court = make("scotus")
        n = next(n for n, w in enumerate(court.what) if w[0] == "decided")
        self.assertEqual([k for _, k in self._listen(court, 5, lambda t: court.pick(n, False, t, t))], ["Gavel"] * 3)
        bus = make("trailways")
        self.assertEqual(self._listen(bus, 10), [(6.3, "Bus Horn")])
        balls = make("lottery")
        n = next(n for n, (_, chances) in enumerate(balls.about) if n >= balls.stops() - len(balls.games))
        many = len(balls.games[0]["numbers"]) + (balls.games[0]["bonus"] is not None)
        heard = [k for _, k in self._listen(balls, 8, lambda t: balls.pick(n, False, t, t))]
        self.assertEqual((heard.count("Pop"), heard.count("Ball")), (many, many))
        self.assertFalse(hasattr(make("atc"), "din"))       # Andy had its sounds taken out
        flight = make("tracker")
        soon = dict(flight.some[0], state="ground", departs=int(flight.now) + 65, trouble=None)
        heard = self._listen(flight, 9, lambda t: flight._clock(soon, t))
        self.assertTrue(8 <= len(heard) <= 9, heard)
        self.assertEqual({k for _, k in heard}, {"Flap", "Flaps"})                      # a second's one flap, and a minute's more

    def test_the_war_room_talks(self):
        with mock.patch.dict(prefs.KEPT, {}, clear=True):
            w = show.SCENES["warroom"](sample=True)
            for n in range(w.stops()):
                heard = self._listen(w, 8, lambda t: w.pick(n, False, t, t))
                self.assertEqual([k for _, k in heard], ["+Chatter", "-"] * (len(heard) // 2), n)       # while it's writing
                self.assertTrue(heard and heard[-1][0] < 4, n)
                if w.pages[n][0] in (w._spot, w._defcon):   # and not between the title and the rest
                    self.assertEqual(len(heard), 4, n)
            self.assertTrue(w.fresh)
            page = lambda: [k for _, k in self._listen(w, 1, lambda t: w.pick(w.stops() - 1, False, t, t))]
            self.assertNotIn("Klaxon", page())
            w.defcon = dict(w.defcon, level=w.defcon["level"] % 5 + 1)
            self.assertIn("Klaxon", page())                 # it's changed
            self.assertNotIn("Klaxon", page())

    def test_the_casino_is_loud(self):
        c = show.SCENES["casino"](sample=True)
        found = {}
        for n, (play, b) in enumerate(c.games, 1):
            found.setdefault(play.__name__, n)
        for kind, n in found.items():
            for won in (0, 1):
                with mock.patch.object(c, "_luck", return_value=bool(won) if kind == "_slots" else 0):
                    c.played = None
                    heard = self._listen(c, 7, lambda t: c.pick(n, True, t, t))
                names = [k for _, k in heard]
                if kind == "_slots":
                    self.assertEqual((names[0], names.count("Reel Stop"), names.count("Jackpot")), ("Lever", 3, won))
                elif kind == "_race":
                    self.assertEqual((names.count("Bell"), "+Gallop" in names), (2, True))
                else:
                    self.assertEqual((names[-1], heard[-1][0]), ("Bell", 4.5))
                    at = [when for when, k in heard if k == "Peg"]
                    self.assertGreater(at[-1] - at[-2], 2 * (at[2] - at[1]))             # slower and slower
        self.assertEqual(set(found), {"_slots", "_race", "_wheel"})

    def test_old_games_beep(self):
        from oldgames.missiles import CITIES
        for name in ("tetris", "missiles", "oregon"):
            g = show.SCENES[name]()
            self.assertIsNone(g.din)                        # by itself it's quiet
            g.pressed()
            g.din.on = True
            self.assertEqual(g.din.take(), [])
        t = show.SCENES["tetris"](); t.pressed(); game = t.game
        game.din.on, game.kind = True, "T"
        game.turn("R", 1)
        self.assertEqual(game.din.take(), ["Blip"])
        game.press()
        self.assertEqual(game.din.take(), ["Drop"])
        for many, name in ((1, "Row"), (4, "Four Rows")):
            game.gone, game.grid = [], [["T" if y > 19 - many and x else None for x in range(10)] for y in range(20)]
            game.kind, game.turns, game.x, game.y = "I", 1, 0, 0
            game.x -= min(x for x in range(-3, 4) if game._fits(x, 8, 1)) * -1
            game.press()
            self.assertIn(name, game.din.take(), many)
        m = show.SCENES["missiles"](); m.pressed(); game = m.game
        game.din.on = True
        run = lambda seconds: [n for _ in range(round(seconds * 30)) for n in (game.tick(1 / 30), game.din.take())[1]]
        self.assertEqual(run(1.5), ["Red Alert"])
        run(.5); game.press()
        self.assertEqual(game.din.take(), ["Launch"])
        self.assertIn("Burst", run(2))
        game.foes = [dict(x0=0, y0=0, x=CITIES[0], y=290, vx=0, vy=60, tx=CITIES[0], splits=False, n=.5)]
        self.assertIn("City", run(1))
        game.ammo = [0] * 3; game.press()
        self.assertIn("Empty", game.din.take())
        o = show.SCENES["oregon"](); o.pressed(); game = o.game
        game.din.on = True
        game._dies(game.party[1]); self.assertEqual(game.din.take(), ["Dirge"])
        for what, name in (("river", "Splash"), ("fort", "Harmonica"), ("valley", "Fanfare")):
            game._arrive("Somewhere", what); self.assertEqual(game.din.take(), [name])
        game.have["bullets"] = 1
        game.hunt(); game.went = 1; game.press(); game.press()
        self.assertEqual(game.din.take(), ["Shot", "Empty"])

    def test_miami_is_noisy(self):
        from scenes import gta
        g = gta.Gta()
        g.hands_on(True)
        game = g.game
        game.din.on = True
        self.assertEqual((game.hum(), g.din), ("Disk Drive", game.din))
        run = lambda seconds: [n for _ in range(round(seconds * 30)) for n in (game.step(1 / 30), game.din.take())[1]]
        game.alone = False
        game._walk("lounge")
        self.assertEqual(game.hum(), "Dance, Next Door")
        game.going = "lounge", next(n for n, t in enumerate(game.things()) if t[5] == "jukebox")
        game._do()                                          # a quarter's worth of it, out loud
        self.assertEqual(game.hum(), "Dance")
        run(gta.SONG + 1); game.says = None
        self.assertEqual(game.hum(), "Dance, Next Door")
        n = next(n for n, t in enumerate(game.things()) if t[5] == "dance")
        game.going = "lounge", n
        game._do()
        self.assertEqual(game.hum(), "Dance")
        for _ in range(4):                                  # as long as somebody's still at it
            run(gta.DANCE - 2); game.turn(1)
            self.assertTrue(game.dance)
        run(gta.DANCE + 1)
        self.assertFalse(game.dance)
        game.says = None
        game.cash += 5; self.assertEqual(run(.1), ["Cash"])
        game._ask(); game.turn(1); game.press()
        self.assertEqual(game.din.take(), ["Boop", "Beep"])
        game.going = None
        game._run("bag"); self.assertEqual(game.hum(), "Siren")
        game.flee = None
        game.job = gta.JOBS[0]; game._go(); d = game.drive
        self.assertIs(d.din, game.din)
        self.assertEqual(game.hum(), "")
        game.press(); self.assertEqual(game.din.take(), ["Vroom"])
        c = d.cars[0]
        c.kind, c.v, c.hurt = "taxi", 0, 0
        self.assertEqual([h for h in (c.honks(.1, True) for _ in range(19)) if h], ["Taxi"])       # it's had enough of them
        d.stars, d.police = 2, [gta.Police(0, 0, 0, 0, 9)]
        self.assertEqual(game.hum(), "Siren")
        game.say("Hello."); self.assertEqual(game.hum(), "")
        game.says = None; game._book("crash")
        self.assertEqual(run(2), ["Shutter"] * 2)
        random.seed(5); heard = set()                       # and all by itself, for a few minutes
        g.begin(); game = g.game
        for _ in range(30 * 240):
            g.game.din.on = True
            g._step(); heard |= {*g.game.din.take(), g.game.hum()}
        self.assertEqual(heard - set(effects.ALL), {""})
        self.assertGreater(len(heard), 8)

    def test_a_winner_rings(self):
        self._tapes("Simple Beep")
        s = show.Show(["numbers", "alert"], skip=True)
        self.assertTrue(wait(s, lambda: not s.change))
        ticket = samples.tickets()["tickets"][0]
        won = dict(ticket, results=[dict(ticket["results"][0], found=time.time())])
        with mock.patch("alarms.feeds.maybe", lambda feed, *a: dict(tickets=[won]) if feed == "tickets" else None):
            found, = alarms.bulletins()
        s.looking = mock.Mock(done=lambda: True, result=lambda: [found])
        s._interrupt()
        self.assertEqual([n for _, n in s.cues][-3:], ["Reel Stop", "Reel Stop", "Jackpot"])
        s.press("down")
        self.assertNotIn("Jackpot", [n for _, n in s.cues])

    def test_the_sounds_of_an_se(self):
        import getsounds, struct
        recorded = struct.pack(">IIIIIBB", 0, 100, 11127 << 16, 0, 0, 0, 60) + bytes(range(100))
        made = lambda *cmds: b"\0\1\0\1\0\5\0\0\0\0" + struct.pack(">H", len(cmds)) + b"".join(struct.pack(">HHi", *c) for c in cmds)
        at = 12 + 8
        x, rate = getsounds.play(made((0x8051, 0, at)) + recorded)
        self.assertEqual((len(x), rate, x[64]), (100, 11127, -.5))
        x, _ = getsounds.play(made((0x8050, 0, 12 + 24), (40, 10, 60), (40, 10, 48)) + recorded)
        self.assertEqual((len(x), x[55], x[57]), (110, x[0], x[1]))                      # an octave down is half as fast
        x, rate = getsounds.play(made((44, 90, 0), (43, 255, 0), (42, 0, 69), (10, 2000, 0)))
        self.assertAlmostEqual(np.abs(np.fft.rfft(x)).argmax() * rate / len(x), 440, 0)
        self.assertEqual(getsounds.wav(np.array([-1, 0, 1.]), 8000)[-3:], b"\x00\x80\xff")

    def test_the_stream_skips_what_has_not_changed(self):
        import serve
        s = show.Show(["moon"], sample=True)
        up = [np.zeros((H, W), bool)]
        s.tick = lambda: (up[0], .01)
        with mock.patch.object(serve, "STILL", .5):
            screen = serve.Screen(s)
            server = serve.Server(("127.0.0.1", 0), serve.handler(screen))
            for run in (server.serve_forever, screen.run):
                threading.Thread(target=run, daemon=True).start()
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{server.server_port}/stream", timeout=5) as r:
                    def get():
                        self.assertEqual(r.readline(), b"--frame\r\n")
                        self.assertEqual(r.readline(), b"Content-Type: image/png\r\n")
                        many = int(r.readline().split(b":")[1])
                        r.readline()
                        body = r.read(many)
                        self.assertEqual(r.readline(), b"\r\n")
                        return np.asarray(Image.open(io.BytesIO(body))).astype(bool), time.monotonic()
                    first, began = get()
                    twice, then = get()                     # once more, soon, for Chrome
                    self.assertLess(then - began, .4)
                    number = screen.number
                    again, later = get()                    # and then only to say we're still here
                    self.assertFalse(first.any() or twice.any() or again.any())
                    self.assertGreater(later - then, .4)
                    self.assertGreater(screen.number, number + 5)
                    up[0], began = np.ones((H, W), bool), time.monotonic()  # a new one doesn't wait
                    new, then = get()
                    self.assertTrue(new.all())
                    self.assertLess(then - began, .3)
            finally:
                screen.stopping = True
                screen.wake.set()
                server.shutdown(); server.server_close()

    def test_only_what_changed(self):
        import serve
        rng = np.random.default_rng(1)

        def take(message, had):                             # what a device does
            letter, body = message[:1], message[3:]
            self.assertEqual(int.from_bytes(message[1:3], "big"), len(body))
            if not body:
                return had
            got = np.frombuffer(zlib.decompress(body), np.uint8)
            self.assertEqual(len(got), 21888)
            return got if letter == b"K" else got ^ had
        frame, viewer, had, now, letters = rng.random((H, W)) < .5, serve.Changes(), None, 1000, ""
        for step in range(400):
            now += .1
            if step % 100 < 40:                             # moving, and then still for 6 seconds
                y, x = rng.integers(H - 40), rng.integers(W - 40)
                frame[y:y + 40, x:x + 40] ^= True           # in place, as a scene might
            message = viewer.next(frame, now)
            if message:
                letters += message[:1].decode() if len(message) > 3 else "."
                had = take(message, had)
            self.assertTrue((np.unpackbits(had).reshape(H, W) == frame).all(), step)
        self.assertEqual(letters[0], "K")
        self.assertEqual(letters.count("K"), 2)             # one to begin, and one after 30 seconds
        self.assertEqual(letters.count("."), 4)
        self.assertEqual(len(letters), 164)
        self.assertEqual(serve.Changes().next(np.ones((H, W), bool), 0)[:1], b"K")
        viewer = serve.Changes()
        viewer.next(rng.random((H, W)) < .5, 0)
        self.assertEqual(viewer.next(np.ones((H, W), bool), 1)[:1], b"K")              # shorter than the changes

    def test_the_stream_of_changes(self):
        import serve
        s, drawn = show.Show(["numbers", "moon"], sample=True), set()
        tick = s.tick

        def draw():
            f, wait = tick()
            drawn.add(np.packbits(f, axis=1).tobytes())
            return f, min(wait, .02)
        s.tick = draw
        screen = serve.Screen(s)
        server = serve.Server(("127.0.0.1", 0), serve.handler(screen))
        for run in (server.serve_forever, screen.run):
            threading.Thread(target=run, daemon=True).start()
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{server.server_port}/stream.bin", timeout=9) as r:
                had = None
                for k in range(40):
                    letter, many = r.read(1), int.from_bytes(r.read(2), "big")
                    if many:
                        got = np.frombuffer(zlib.decompress(r.read(many)), np.uint8)
                        had = got if letter == b"K" else got ^ had
                    self.assertIn(had.tobytes(), drawn)     # exactly one that the show drew
                    if k == 20:
                        screen.press(lambda: s.go(1))
        finally:
            screen.stopping = True
            screen.wake.set()
            server.shutdown(); server.server_close()

    def test_after_a_long_sleep_it_begins_anew(self):
        def fresh():
            s = show.Show(["numbers", "hiragana"], skip=True)
            self.assertTrue(wait(s, lambda: not s.change))
            return s
        s = fresh()
        name, start, scene = s.scene.name, s.start, s.scene
        s.slept(20)                                         # a nap: it goes on
        self.assertEqual((s.scene, s.start), (scene, start + 20))
        s.slept(9000)
        self.assertNotEqual(s.scene.name, name)
        self.assertTrue(s.change)                           # from the desktop
        self.assertTrue(wait(s, lambda: not s.change))
        for hold in "lock", "pause":                        # these stay on the same app
            s = fresh()
            s.lock() if hold == "lock" else setattr(s, "paused", True)
            name = s.scene.name
            s.slept(600)
            self.assertEqual(s.scene.name, name)
            self.assertTrue(wait(s, lambda: not s.change))
        s = fresh()
        name = s.scene.name
        with mock.patch.object(show, "WAKE", .01), mock.patch.object(s, "_ready", side_effect=lambda n, *a: time.sleep(.2) or show.Show._ready(s, n, *a)):
            s.slept(9000)                                   # nothing's ready in time: the old one stays until it is
            self.assertEqual(s.scene.name, name)
            self.assertTrue(wait(s, lambda: s.scene.name != name))
        for button in "power", "saver":                     # off stays off
            s = fresh()
            s.press(button)
            s.slept(9000)
            self.assertTrue(s.off or s.saver)
            s.tick()

    def test_an_emergency_comes_back_for_an_hour(self):
        now = int(time.time())
        s = show.Show(["numbers", "alert"], skip=True)
        self.put("message", dict(latest=None, urgent=dict(title="Fire", text="Get out", sent=now, until=now + 9000)))
        shown = []
        with mock.patch.object(show, "time") as clock:
            for t in range(now, now + 5400, 5):
                clock.time.return_value = t
                s.change = None
                s._interrupt()                              # asks
                if s.looking:
                    s.looking.result()
                    s._interrupt()                          # and hears
                if s.change:
                    shown.append(t - now)
        self.assertEqual(shown, list(range(0, 3600, 120)))
        self.put("message", dict(latest=None, urgent=None))
        self.assertEqual(emergencies(True), [])              # deleted, so that's the end of it

    def test_popup_holds_any_message(self):
        from scenes.alert import Popup
        for title, text in (("Urgent", "Hi"), ("A very long title that goes on and on and on for quite a while", "word " * 60), ("x" * 90, "y" * 160)):
            x, y, w, h = Popup(("id", title, text)).box
            self.assertTrue(x > 0 and y > 0 and x + w < W and y + h < H, text)

    def test_the_alarm_center_has_codes_and_no_everyday_flights(self):
        from scenes import alert
        fire = ("m", "CNN", "Go read some news.", "ntfy", True, dict(level=5, rank=alarms.EMERGENCY, kind="message", click="https://www.cnn.com/"))
        with mock.patch("alarms.bulletins", side_effect=lambda sample=False, fits=None: [fire]):
            s = alert.Alert()
            words, code, again = (s.pick(0, False, 9, t) for t in (3, 9, 16))
            self.assertTrue((words != code).any() and (words == again).all())
            self.assertTrue((s.frame(s.opening + 9 * s.fps) != s.frame(s.opening + 3 * s.fps)).any())
        flight = lambda n, level: (n, n, "", "Flight Tracker", False, dict(level=level, rank=alarms.NOTICE, kind="flight", at=None, until=None))
        self.put("tracker", dict(flights=[dict(callsign="UAL1", **{"from": None, "to": None})]))
        with mock.patch("alarms.flights", return_value=[flight("Is Today", 2), flight("Is Late", 3)]), mock.patch("feeds.airport_delays", return_value=[]):
            self.assertEqual([[b[0] for b in some()] for some in (alarms.bulletins, alarms.standing)], [["Is Today", "Is Late"], ["Is Late"]])

    def test_a_bell_in_the_menu_bar_when_there_are_no_alerts(self):
        self.put("message")
        s = show.Show(["notice"], skip=True)
        self.assertTrue(wait(s, lambda: not s.change))
        for others in ((), ("lock",), ("lock", "mute"), ("mute",)):
            s.locked = s.muted = False
            for o in others:
                s.press(o)
            s.change, s.note = None, None
            corner = np.s_[:20, 400:]
            s.silent = False
            without = s.tick()[0][corner].copy()
            s.silent = True
            self.assertGreater((without & ~s.tick()[0][corner]).sum(), 40, others)     # it's drawn, and it's on nothing else
            self.assertFalse((~without & s.shown[corner] & s.tick()[0][corner]).any(), others)

    def test_a_popup_shows_the_words_and_the_code_in_turn(self):
        from scenes import alert
        was = np.zeros((H, W), bool)
        kept = mock.patch.dict(prefs.KEPT, clear=True)       # and it's put back afterwards
        kept.start(); self.addCleanup(kept.stop)
        for choice, rank, want in (("Short", alarms.EMERGENCY, [5, 10, 15]), ("Medium", alarms.NOTICE, [4]), ("Short", alarms.NOTICE, [])):      # 4 seconds isn't enough for a telephone
            prefs.put("alert", "time", choice)
            box = alert.Popup(("id", "Fire", "Get out", "ntfy", True, dict(rank=rank, kind="message", click="https://example.com/")))
            frames = list(box.over(was))[24 * (rank == alarms.EMERGENCY):]
            x, y, w, h = box.box
            self.assertTrue(x > 0 and y > 0 and x + w < W and y + h < H)
            words = [f[y + 60:y + h - 60, x + 20:x + 250] for f in frames]
            self.assertEqual([k / transitions.FPS for k in range(1, len(words)) if (words[k] != words[k - 1]).any()], want)
        with mock.patch("feeds.maybe", side_effect=lambda feed, *a: dict(urgent=dict(title="", text="Fire", sent=1, until=time.time() + 99, click="https://example.com/")) if feed == "message" else None):
            self.assertEqual(alarms.bulletins()[0][5]["click"], "https://example.com/")

    def test_an_alert_pops_up_with_its_moving_picture(self):
        from scenes import alert
        for kind in ("jets", "quake", "trouble", None):
            box = alert.Popup(("id", "Coastal Flood", "Water. " * 20, "us", False, dict(rank=alarms.NOTICE, kind=kind, at=(61, 27) if kind == "trouble" else None) if kind else dict(rank=alarms.NOTICE)))
            frames = list(box.over(np.zeros((H, W), bool)))
            x, y, w, h = box.box
            picture = np.s_[y + 80:y + 79 + alert.SHOW_H, x + 13:x + w - 13]
            self.assertFalse((frames[2][picture] == frames[40][picture]).all(), kind)

    def test_the_city_has_a_visitor_now_and_then(self):
        s = NightLights()
        n = s.UFO - 2
        with mock.patch.object(NightLights, "_ufo") as ufo:
            for city in range(s.UFO):
                s.frame(round((city * s.NIGHT + s.UFO_AT + 3) * s.fps))
        self.assertEqual(ufo.call_count, 1)
        self.assertEqual(s.frame(round((n * s.NIGHT + s.UFO_AT + 9.5) * s.fps)).shape, (H, W))

    def test_the_arrow_clicks_the_popups_button(self):
        from scenes import alert
        box = alert.Popup(("id", "Fire", "Get out"))
        frames = list(box.over(np.zeros((H, W), bool)))[24:]
        self.assertEqual(len(frames), 20 * transitions.FPS)  # an emergency, whatever's been picked
        x, y = box.button
        near = np.s_[y - 6:y + 6, x - 40:x - 4]              # the button, left of the arrow
        self.assertGreater(frames[0][near].mean(), .5)
        self.assertLess(frames[-6][near].mean(), .5)         # pressed
        self.assertGreater(frames[-1][near].mean(), .5)

    def test_a_mild_warning_waits_its_turn(self):
        self.put("moon")
        d = samples.ALL["weather_alerts"]()
        self.put("weather_alerts", dict(alerts=[dict(e, severity="Minor") for e in d["alerts"]]))
        s = show.Show(["moon", "hiragana", "numbers", "alert"], skip=True)
        self.assertEqual([s.names[s._next(k)[0]] for k in range(3)], ["hiragana", "numbers", "alert"])

    def test_moves_on_by_itself(self):
        with mock.patch.object(show, "usually", return_value=.05):
            s = show.Show(["notice", "moon"], sample=True)
            self.assertTrue(wait(s, lambda: s.scene.name == "moon"))
            self.assertTrue(wait(s, lambda: s.scene.name == "notice"))

    def test_keys(self):
        s = show.Show(["notice", "numbers", "power", "macro"], sample=True)
        s.go(1); s.go(1)
        self.assertTrue(wait(s, lambda: s.scene.name == "power"))
        s.go(-1)
        self.assertTrue(wait(s, lambda: s.scene.name == "numbers"))
        s.go_to("macro")
        self.assertTrue(wait(s, lambda: s.scene.name == "macro"))
        s.paused = True
        self.assertTrue(wait(s, lambda: not s.change))
        i = s.i
        s.tick()
        self.assertEqual(s.i, i)

    def test_picking_a_scene_with_nothing_to_say_stays_put(self):
        self.put("moon")
        s = show.Show(["hiragana", "atc", "moon"], skip=True)
        self.assertEqual(s.available(), ["hiragana", "moon"])
        s.go_to("atc")
        self.assertTrue(wait(s, lambda: not s.job))
        self.assertIsNotNone(s.change)                      # the box that says why
        self.assertTrue(wait(s, lambda: not s.change))
        self.assertEqual(s.scene.name, "hiragana")
        s.go_to("moon")
        self.assertTrue(wait(s, lambda: s.scene.name == "moon"))

    def test_lock_stays_and_gets_new_data(self):
        self.put("moon")
        with mock.patch.dict(show.SECONDS, moon=.05), mock.patch.object(Planetarium, "seconds", .05):
            s = show.Show(["moon", "planetarium"], skip=True)
            s.lock()
            self.assertTrue(wait(s, lambda: not s.change))
            first = s.scene
            nearly = lambda: setattr(s, "start", time.time() - 99)               # new data only comes in at the end, and that's a while off
            self.put("moon", age=5)
            nearly()
            self.assertTrue(wait(s, lambda: s.scene is not first))
            self.assertEqual((s.scene.name, s.change), ("moon", None))
            latest = s.scene
            self.put("moon", age=3600)                      # too old now, but we're locked on it
            nearly()
            self.assertFalse(wait(s, lambda: s.scene is not latest or s.change, .5))
            s.go(1)
            self.assertTrue(wait(s, lambda: s.scene.name == "planetarium" and not s.change))
            self.put("moon")
            self.assertFalse(wait(s, lambda: s.scene.name == "moon", .5))
            s.lock()
            self.assertTrue(wait(s, lambda: s.scene.name == "moon"))

    def test_lock_runs_out(self):
        with mock.patch.object(show, "LOCK", .5), mock.patch.object(show, "usually", return_value=.05):
            s = show.Show(["notice", "moon"], sample=True)
            s.lock()
            self.assertTrue(wait(s, lambda: not s.locked))
            self.assertEqual((s.scene.name, s.note[0]), ("notice", "Unlocked"))
            self.assertTrue(wait(s, lambda: s.scene.name == "moon"))

    def test_a_mission_ends_and_so_does_the_driving(self):
        import miami
        from scenes import gta

        def run(g, seconds):
            for _ in range(round(seconds * 30)):
                g.step(1 / 30)
        with mock.patch.dict(prefs.KEPT, clear=True):
            g = gta.Game("hotel", False)
            g.job = gta.JOBS[0]
            g._go()
            g.drive.x, g.drive.y = g.drive.goal
            g.step(1 / 30)
            self.assertEqual((g.big[0], g.score, g.cash), ("MISSION COMPLETE", 200, 240))
            for _ in range(40):
                g.step(1 / 30)
                self.assertTrue(g.draw().any())
            run(g, 2)
            self.assertIn("flamingos", g.says["words"])
            g.press()
            self.assertEqual((g.mode, g.room, g.drive), ("walk", "hotel", None))
            g.job = gta.JOBS[1]                             # or they've had enough of driving
            g._go()
            d = g.drive
            d.cars.clear(); d.things.clear(); d.walkers.clear()
            run(g, 6)
            self.assertIsNone(g.menu)                       # they haven't been anywhere yet
            g.press(); run(g, 1); g.press(); run(g, gta.PARKED + 2)
            self.assertEqual(g.menu["rows"], ["Get out and walk", "Keep driving"])
            self.assertTrue(g.draw().any())
            g.press()                                       # it was only for the gas
            self.assertEqual((g.mode, g.menu, d.gear), ("drive", None, 1))
            run(g, 1); g.press(); run(g, gta.PARKED + 2)
            d.stars = 1                                     # they can't get out with the police there
            g.menu, d.still = None, 9
            g.step(1 / 30)
            self.assertIsNone(g.menu)
            d.stars = 0
            run(g, gta.PARKED + 1)
            g.turn(-1); g.press()
            self.assertEqual((g.mode, g.room), ("walk", "hotel"))

    def test_the_vacuuming_gets_done(self):
        from scenes import gta
        for seed in range(60):
            random.seed(seed)
            g = gta.Game("house", False)
            g.mode, g.going, g.target, g.x = "walk", ("house", 0), 120., 120.
            pilot = gta.autopilot(g)
            for _ in range(30 * 25):
                next(pilot); g.step(1 / 30)
                if g.says:
                    break
            self.assertTrue(g.says and not g.dirt, seed)
        random.seed()

    def test_the_costume_shop(self):
        import miami
        from scenes import gta
        self.assertEqual(gta.ROOMS[3:6], ("lounge", "shop", "mart"))
        self.assertEqual({c[0] for c in gta.CLOTHES}, {"", *miami.COSTUMES})
        with mock.patch.dict(prefs.KEPT, clear=True):
            g = gta.Game("shop", False)
            g.mode = "walk"
            for whose, name in (("me", "Jason"), ("you", "Lucia")):
                for k, (what, called, price, said) in enumerate(gta.CLOTHES):
                    with self.subTest(what=what, name=name):
                        g.cash, g.says, g.wears[name], g.x = 5., None, "", 72.
                        g.going, g.target = ("shop", int(whose == "you")), 72.
                        g.step(1 / 30)
                        self.assertEqual((g.trying["whose"], g.trying["at"]), (whose, 0))
                        for _ in range(k):
                            g.turn(1)
                        self.assertLessEqual(max(miami.text(r, 5, True).shape[1] for r in miami.rows(called, 5, 250)), 268)
                        self.assertTrue(g.draw().any())
                        g.press()
                        self.assertEqual((g.trying, g.wears[name], g.cash), (None, what, max(5. - price, 0)))
                        self.assertLessEqual(len(miami.rows(g.says["words"], gta.SAY, 440)), 4)
                        self.assertEqual(g.looks(whose), name.lower() + (":" + what if what else ""))
                        for g.room in gta.ROOMS:            # and all over town in it
                            self.assertTrue(g.draw().any())
                        g.room = "shop"
            g._book("candy")
            self.assertTrue(g.draw().any())
            for what in miami.COSTUMES:
                im = miami.sheet(.5)
                for move in range(miami.MOVES):
                    miami.dancer(miami.Ink(im), 100, 140, 1, .3, "lucia:" + what, move)
            g = gta.Game("shop", False)                     # by itself, they can't decide, but they do
            g.mode, g.x, g.going, g.target = "walk", 72., ("shop", 0), 72.
            pilot = gta.autopilot(g)
            for _ in range(30 * 25):
                next(pilot); g.step(1 / 30)
                if g.says:
                    break
            self.assertTrue(g.says and g.wears["Jason"])

    def test_every_game_at_the_party(self):
        """Played by itself, by nobody, and by somebody who only turns and presses."""
        from minigames import GAMES
        from minigames.kit import Pen
        from paint import wrapped
        from screen import font
        self.assertEqual((len(GAMES), len({g.title for g in GAMES})), (30, 30))
        big = font(24, "Geneva", "bold")
        for G in part(GAMES):
            with self.subTest(game=G.title):
                self.assertLessEqual(font(36, "Geneva", "bold").getlength(G.title), W - 96)
                self.assertLessEqual(len(wrapped(G.goal, big, W - 28)), 2)
                self.assertTrue(G.left or G.right or G.push)
                self.assertGreaterEqual(G.after, 1.5)       # there's time to see what one got
                won = []
                for seed in range(8):
                    for how in ("bot", "nobody", "anything"):
                        g, r = G(random.Random(seed)), random.Random(seed)
                        for n in range(round((G.seconds + G.after) * 30) + 3):
                            if how == "bot":
                                for m in g.bot():
                                    g.does(*m)
                            elif how == "anything" and r.random() < .4:
                                g.does("turn", r.choice("LR"), r.choice((-1, 1, 1)))
                                if r.random() < .08:
                                    g.does("press", r.choice(G.on))
                            g.tick(1 / 30)
                            if seed < 3 and n % 23 == 0:
                                p = Pen()
                                g.draw(p)
                                f = p.dots()
                                self.assertEqual((f.shape, f.dtype, f.all()), ((H, W), bool, False))
                        self.assertIsNotNone(g.over)
                        self.assertIn(g.tokens, range(-2, 11))
                        self.assertTrue(g.says and big.getlength(g.says) < W - 8, g.says)
                        if how == "bot":
                            won.append(g.tokens)
                self.assertGreater(sum(won) / len(won), 4)  # it's pretty good at it

    def test_santa_con_is_all_year(self):
        from minigames import GAMES, SantaCon, in_season
        self.assertIn(SantaCon, GAMES)
        for month in range(1, 13):
            self.assertEqual(in_season(month), GAMES)

    def test_cryptids_come_to_the_party(self):
        import cryptids
        from minigames import GAMES, kit
        came = []
        for n, G in enumerate(GAMES):
            who = sorted(cryptids.NAMES)[n % len(cryptids.NAMES)]
            with self.subTest(game=G.title), mock.patch.object(cryptids, "hiding", False), mock.patch.object(kit, "GUESTS", 1), mock.patch.object(cryptids, "deal", return_value=who):
                g = G(random.Random(n))
                self.assertEqual(g.visitor, who)
                self.assertEqual(sum(w.get("cryptid") == who for w in g.guests()), bool(g.guests()))
                with mock.patch.object(kit, "_seen", wraps=kit._seen) as seen:
                    while g.over is None or g.t < g.over + g.after:
                        for m in g.bot():
                            g.does(*m)
                        g.tick(.2)
                        g.draw(p := kit.Pen())
                        self.assertTrue(p.dots().any())
                came += [G.__name__] * bool(seen.call_count)
        self.assertGreaterEqual(len(came), 22, came)
        self.assertIsNone(GAMES[0](random.Random(1)).visitor)                                    # while they're hiding, nobody

    def test_the_circle_in_washington_square(self):
        from minigames.downtown import WashRotation
        g = WashRotation(random.Random(3))
        g.next = 99                                         # he stays where he is
        way = 1 if g.next_to(1) != g.cop else -1
        g.turn("R", way)
        g.tick(.2)
        self.assertEqual((g.puffs, g.over), (1, None))
        for _ in range(4):                                  # back and forth between two doesn't count
            way = -way
            g.turn("R", way)
            g.tick(.2)
        self.assertLessEqual(g.puffs, 2)
        while g.over is None:
            g.turn("R", 1)
            g.tick(.2)
        self.assertEqual(g.has, g.cop)
        self.assertIn("Then him", g.says)

    def test_puff_puff_pass(self):
        """It has to go all the way around."""
        from minigames.downtown import WashRotation
        def ends(many):
            g = WashRotation(random.Random(4))
            them = [k for k in range(g.n) if k != g.cop]
            g.many = [0] * g.n
            for k, n in zip(them, many * 9):
                g.many[k] = n
            g.puffs = 24
            g.time_up()
            return g.tokens, g.says, len(them)
        self.assertEqual(ends([4])[:2], (8, "24 puffs! All fair!"))
        tokens, says, n = ends([4, 4, 4, 4, 1, 4, 4][:7])
        self.assertEqual((tokens, says), (7, "24 puffs! 1 got less") if n > 4 else (8, "24 puffs! All fair!"))
        self.assertEqual(ends([0, 4, 4, 4, 4, 4, 4])[:2], (6, "24 puffs! 1 got none"))
        self.assertEqual(ends([9, 0, 0, 0, 0, 0, 0])[0], max(8 - 2 * (n - 1), -2))

    def test_getting_the_door(self):
        from minigames.downtown import Pardon
        for quick, want in ((.1, 4), (1.2, 3), (None, 1)):   # two quarters, one, and half of them gone
            with self.subTest(quick=quick):
                g = Pardon(random.Random(1))
                first = g.them[0]
                g.them = [first]
                while first["state"] != "in":
                    g.tick(1 / 30)
                    if quick is not None and first["when"] is not None and g.t > first["when"] + quick and not g.open:
                        g.does("press", "R")
                self.assertEqual(g.coins, want)
        g = Pardon(random.Random(1))
        g.them = [dict(g.them[0], wants=False, x=g.DOOR - 40., at=0)]
        g.tick(1 / 30)
        g.does("press", "R")                                # in the face
        self.assertEqual((g.coins, g.them[0]["state"]), (1, "ow"))
        for seed in range(60):                              # whoever gets the door right away, for everybody who turns to it, never hits anyone
            g = Pardon(random.Random(seed))
            while g.over is None:
                g.tick(1 / 30)
                if not g.open and any(m["when"] is not None and .3 < g.t - m["when"] and not m["state"] for m in g.them):
                    g.does("press", "R")
            self.assertFalse([m for m in g.them if m["state"] == "ow"], seed)
            self.assertGreaterEqual(g.tokens, 5)

    def test_everybody_gets_into_the_street_fight(self):
        from minigames.fighters import FIGHTS, TEAMS, called
        from minigames.kit import Pen
        from minigames.nightlife import Fighter
        with mock.patch.object(Fighter, "deck", []):
            seen = [Fighter(random.Random(n)).who for n in range(len(FIGHTS))]
        self.assertEqual({tuple(n for n, _ in f) for f in seen}, {tuple(n for n, _ in f) for f in FIGHTS})
        self.assertEqual([called(n) for n in ("JFK", "JAY-Z", "KATZ\u2019S", "BODEGA CAT")], ["JFK", "Jay-Z", "Katz\u2019s", "Bodega Cat"])
        for n, pair in part([*enumerate(FIGHTS)]):
            for k in (0, 1):
                with self.subTest(pair[k][0]), mock.patch.object(Fighter, "deck", [n]):
                    g = Fighter(random.Random(1))
                    while g.over is None:
                        g.does("turn", "LR"[k], 1 - 2 * k)
                        g.tick(.2)
                    self.assertEqual(g.says, f"{called(pair[k][0])} win{'' if pair[k][0] in TEAMS else 's'}!")
                    for _ in range(6):                      # the other one's going down
                        g.draw(Pen())
                        g.tick(.2)

    def test_showtime(self):
        """Now and then a punch is a flying kick, a spin or four punches."""
        from minigames.kit import Pen
        from minigames.nightlife import MOVES, Fighter
        for word in sum(MOVES.values(), ()):
            self.assertLess(font(36, "Geneva", "bold").getlength(word), W - 20)
        for kind in MOVES:
            with self.subTest(kind), mock.patch.object(Fighter, "COOL", 1), mock.patch.dict("minigames.nightlife.MOVES", {kind: MOVES[kind]}, clear=True):
                g = Fighter(random.Random(1))
                g.x = [200., 310.]
                g.tick(1.3)
                g.does("turn", "L", 1)
                self.assertEqual((g.move[0][0], g.hp), (kind, [100, 100]))
                g.does("turn", "L", 1)                      # he's busy
                for _ in range(24):
                    g.tick(1 / 30)
                    g.draw(Pen())
                self.assertTrue(80 < g.hp[1] < 90, g.hp)
                self.assertGreater(g.x[1], 310)
        many = 0
        for seed in range(40):
            g, was = Fighter(random.Random(seed)), -9.
            while g.over is None:
                for m in g.bot():
                    g.does(*m)
                g.tick(1 / 30)
                many += max(m[2] for m in g.move) > was
                was = max(m[2] for m in g.move)
        self.assertTrue(40 < many < 160, many)              # one to four in a fight

    def test_the_doors_slam_on_the_right_floor(self):
        from minigames import Elevator, Honk, Landlord
        from minigames.kit import HAIR, Pen, folk, nape
        g = Elevator(random.Random(3))
        g.tick(1.)
        g.at = (g.want + 1) % 12
        g.does("press", "R")
        self.assertEqual((g.over, g.wrong), (None, 1))      # that's somebody else's
        g.at = g.want
        g.does("press", "R")
        self.assertEqual((g.over, g.says), (1., "Yours, with 1 stop"))
        g = Landlord(random.Random(3))                      # the roller lies flat, so a stroke up is wide
        g.does("turn", "R", -1)
        g.tick(1.)
        self.assertTrue(all(g.been.getpixel((int(g.x) + a, int(g.y))) for a in (-36, 36)))
        for hair in HAIR:                                   # who's in front, from behind
            nape(Pen(), 90, 90, 20, folk(random.Random(1), hair=hair))
        g = Honk(random.Random(3))
        g.does("press", "R")
        while g.t < g.over + g.after:
            g.tick(.2)
            g.draw(Pen())

    def test_the_whole_bill_at_brunch(self):
        from minigames import Brunch
        for seed in range(20):
            g = Brunch(random.Random(seed))
            self.assertAlmostEqual(g.right_, g.sum + g.sum * g.pct / 100)
            g.does("press", "R")                            # no tip at all
            self.assertLessEqual(g.tokens, 0)
            g = Brunch(random.Random(seed))
            while g.tip < g.right_ - g.step_ / 2:
                g.does("turn", "R", 1)
            g.does("press", "R")
            self.assertEqual((g.tokens, g.says), (10, "Exactly right!"))
            g = Brunch(random.Random(seed))
            g.tip = 0
            g.does("press", "R")
            self.assertEqual((g.tokens, g.says), (0, "That isn\u2019t even the bill!"))

    def test_the_bodega_waits_for_the_first_sandwich(self):
        from minigames.kitchen import ORDERS, STUFF, Bodega
        for a, b in ((.2, 15), (1.6, None), (None, 32)):    # quick, slow, and gone home
            with self.subTest(a=a):
                g, last = Bodega(random.Random(4)), 0
                while g.over is None:
                    g.tick(1 / 30)
                    self.assertLessEqual(set(g.wants), set(g.shelf))
                    self.assertIn(len(g.shelf), (6, 7))
                    self.assertTrue(0 <= g.left_s <= g.seconds)
                    if a and g.t - last > a:
                        last = g.t
                        if g.shelf[int(g.at) % len(g.shelf)] == g.wants[len(g.made)]:
                            g.does("press", "R")
                        else:
                            g.does("turn", "R", 1)
                if b:
                    self.assertAlmostEqual(g.over, b, delta=.1)
                else:
                    self.assertTrue(15 < g.over < 32 and g.done == 1, (g.over, g.done))
                self.assertEqual(g.tokens > 0, a is not None)

    def test_he_pulls_the_doors_open(self):
        from minigames.underground import Conductor
        g = Conductor(random.Random(2))
        for _ in range(6):
            g.turn("R", 1)
        while not g.grip:
            g.tick(1 / 30)
        at, was, back = g.t, g.c, 0
        while g.over is None:
            c = g.c
            g.tick(1 / 30)
            back += g.c > c + .001
        self.assertTrue(2.5 < g.t - at < 3.2)               # it's a struggle
        self.assertGreater(back, 8)                         # the doors win some of it
        self.assertEqual((g.tokens, g.c, g.says), (-2, 0, "He pulled it open!"))
        g = Conductor(random.Random(2))                     # they were wide open
        while g.over is None:
            g.tick(1 / 30)
        self.assertEqual((g.grip, g.says), (None, "He got on!"))

    def test_a_nap_on_the_subway(self):
        from minigames.kit import Pen
        from minigames.nap import LINES, Nap
        for letter, line in LINES.items():
            self.assertGreaterEqual(len(line), 11, letter)
        for seed in range(40):
            for late, want in ((0, range(9, 11)), (.6, range(4, 7)), (-1.2, (-1,)), (-3, (-2,)), (1.2, (0,)), (None, (0,))):
                with self.subTest(seed=seed, late=late):
                    g = Nap(random.Random(seed))
                    self.assertIn(g.n, range(6, 10))
                    self.assertTrue(4 <= (g.n - g.nod) * g.pace <= 6)                 # about five seconds with one's eyes shut
                    g.tick(.5)
                    g.does("press", "R")
                    while g.over is None:
                        g.tick(1 / 60)
                        if late is not None and g.at >= g.n + late:
                            g.does("press", "R")
                    self.assertIn(g.tokens, want)
                    self.assertEqual(g.off == g.n, late in (0, .6))
                    self.assertLess(g.t, g.seconds)         # it's woken up at the end by itself
        g = Nap(random.Random(1))                           # nobody stays awake
        while g.t < 12 and g.shut is None:
            g.tick(.1)
        self.assertIsNotNone(g.shut)

    def test_how_every_game_ends(self):
        """With a picture of its own, for whoever did well and for whoever didn't. A press of the knob, and it's the next game."""
        import minigames
        from minigames import endings, endings_indoors
        from minigames.kit import Pen
        from scenes import nycparty as n
        kinds = [g for g in minigames.GAMES if g.closing]
        self.assertEqual([g.title for g in minigames.GAMES if not g.closing], ["The Gallerist"])
        self.assertEqual({g.__name__ for g in kinds}, set(endings.ENDS) | set(endings_indoors.ENDS))
        for kind in part(kinds):
            with self.subTest(kind.title):
                seen = set()
                for seed in range(6):
                    g = kind(random.Random(seed))
                    while g.over is None:
                        for e in g.bot() if seed < 3 else ():
                            g.does(*e)
                        g.tick(1 / 30)
                    pictures = []
                    for t in (0., 1.2, 2.6, g.closing):
                        p = Pen(0.)
                        endings.draw(p, g, t)
                        pictures.append(p.dots()[11:258])
                        self.assertTrue(pictures[-1].any() and not pictures[-1].all())
                    self.assertTrue((pictures[0] != pictures[1]).any())                      # it moves
                    seen.add(pictures[1].tobytes())
                self.assertGreater(len(seen), 1)
        p = n.Party(True, lambda: minigames.Brunch)
        p.press("R")
        p._go("play")
        g = p.game
        g.finish(5, "")
        while g.t < g.over + g.after + .3:
            p.step(1 / 30)
            p.press("R")                                    # not so fast
        self.assertIs(p.game, g)
        while p.game is g:
            self.assertLess(g.t, g.over + g.after + 1.)
            p.press("R")
            p.step(1 / 30)
        self.assertEqual(p.scores, [(g.title, 5)])

    def test_buying_the_block(self):
        from minigames.downtown import Gallerist
        for seed in range(40):
            g = Gallerist(random.Random(seed))
            self.assertTrue(440 <= sum(g.price) / 5 <= 560)
            k = min(range(5), key=lambda k: g.price[k])
            g.to = k * g.EACH
            need = -(-g.price[k] // 100)
            for n in range(need):
                self.assertIsNone(g.sold[k])
                g.tick(.2)
                g.does("press", "R")
            self.assertIsNotNone(g.sold[k])
            self.assertEqual(g.checks, 10 - need)
            g.does("press", "R")                            # it's only art now
            self.assertEqual(g.checks, 10 - need)

    def test_what_becomes_of_the_block(self):
        """Art from each gallery, or a dance if there isn't any. And nobody says the same thing twice in a row."""
        from unittest import mock
        from minigames import galleries, kit
        from minigames.downtown import SHOPS, Gallerist
        from paint import wrapped
        from screen import font
        for many in range(6):
            with self.subTest(galleries=many), mock.patch.object(galleries, "opening", wraps=galleries.opening) as opening, mock.patch.object(galleries, "party", wraps=galleries.party) as party:
                g = Gallerist(random.Random(many))
                for k in range(many):
                    g.sold[k] = 0.
                g.time_up()
                while g.t < g.over + g.after:
                    g.tick(.1)
                    g.draw(kit.Pen())
                self.assertEqual((opening.called, party.called), (many > 0, many == 0))
                if many:
                    self.assertEqual(opening.call_args[0][1], g.arts[:many])
        kinds = {kind for _, kind in SHOPS}
        self.assertEqual(kinds, set(galleries.TRADE))
        self.assertEqual(set(galleries.SEEN), set(galleries.ART))
        g = Gallerist(random.Random(1))
        g.price = [5000] * 5
        said = []
        for _ in range(10):
            g.does("press", "R")
            said.append(g.words[g.near][0])
            g.tick(.2)
        self.assertEqual(len(set(said)), 10)
        big = font(24, "Geneva", "bold")
        for w in (*galleries.FAR_OFF, *galleries.NEARER, *galleries.CLOSE, *galleries.TRADE.values()):
            self.assertLessEqual(len(wrapped(w, big, 306)), 3, w)
        for w in galleries.CURSES:                          # in pictures that there are
            for c in w.split("|", 1)[1]:
                self.assertTrue(" " < c <= "~", w)
            galleries.reply(kit.Pen(), w, 256, 92, (256, 160))

    def test_haggling(self):
        """Somebody sensible gets a good price about half of the time."""
        from minigames.hustle import CLOSE, Haggle
        good = 0
        for seed in range(300):
            g = Haggle(random.Random(seed))
            g.mood = 0
            while g.over is None:
                self.assertEqual((len(set(g.offers)), sorted(g.offers)), (5, g.offers))
                self.assertGreaterEqual(g.offers[0], 50)
                self.assertGreaterEqual(g.offers[-1], g.secret)
                for m in g.bot():
                    g.does(*m)
                g.tick(1 / 30)
            good += g.paid is not None and g.paid <= g.secret * CLOSE
        self.assertTrue(.4 < good / 300 < .7, good / 300)

    def test_a_round_of_the_party(self):
        from scenes import nycparty as n
        s = show.SCENES["nycparty"]()
        for _ in range(2):                                  # by itself: some games, and then the backpack
            s.begin()
            seen = [s.party.mode for i in range(100 * n.FPS) if not s.party.step(1 / n.FPS)]
            self.assertEqual((seen[0], seen[-1]), ("title", "finale"))
            self.assertEqual(len(s.party.scores), 2)
            self.assertTrue(s.party.draw().any())
        with mock.patch.object(n.Party, "draw", return_value=None):
            for time_, many in (("Short", 1), ("Medium", 2), ("Long", 3)):               # by its Time to Show, and it's over when it's over
                for _ in range(4):
                    s.begin()
                    r, i, games = tour.plan(s, time_, 50)[0], 0, []
                    self.assertAlmostEqual(r.seconds, 12 + many * (n.SPLASH + n.EACH), delta=1)
                    for again in range(2):                  # and again, if nothing else comes
                        while not games or s.party is games[0] or i < r.frames:
                            r.frame(i)
                            i += 1
                            if not games and i >= r.frames:
                                break
                            self.assertLess(i, 300 * n.FPS)
                        self.assertEqual((s.party.mode, len(s.party.scores)), ("finale", many))
                        self.assertAlmostEqual(s.party.since, n.FINALE, delta=.2)
                        games.append(s.party)
                    self.assertIsNot(*games)
                    if many == 1:
                        self.assertLess(r.seconds, 50)
        for game in n.Party(True, s._deal).games:            # each one's sign, with what its knobs do
            p = n.Party(True, s._deal)
            p.mode, p.game = "splash", game()
            self.assertTrue(isinstance(p.game.left, str) and isinstance(p.game.right, str) and isinstance(p.game.push, str), game)
            p.draw()
        p = n.Party(True, s._deal)
        p.turn("R", 1)
        p.press("R")                                        # only the first one
        self.assertEqual((p.mode, type(p.game)), ("splash", p.games[0]))
        for _ in range(30 * 20):
            p.step(1 / 30)
        self.assertEqual((p.mode, len(p.scores)), ("finale", 1))
        p.press("R")
        self.assertEqual(p.mode, "title")
        p.at = 0
        p.press("R")
        for _ in range(30 * 300):                           # how long the games are is up to luck
            p.step(1 / 30)
            if p.mode == "finale":
                break
        self.assertEqual((p.mode, len(p.scores)), ("finale", n.ROUND))
        for scores in ([("Bodega", 0)], [("Closing Doors", -2)], [("The Tourist", 10)] * 6):
            p.scores, p.since = scores, 9.
            self.assertTrue(p.draw().any())

    def test_both_knobs_at_the_party(self):
        from minigames import Honk, Pizza
        s = show.Show(["nycparty", "numbers"], sample=True)
        s.change = None
        scene = s.scene
        self.assertFalse(scene.both)
        s.key("right")                                      # it was playing by itself. Now it's ours
        self.assertEqual((scene.party.live, scene.party.mode, scene.both), (True, "title", False))
        s.key("down")
        self.assertEqual((scene.party.mode, scene.both), ("splash", True))
        scene.party.game, scene.party.mode = Pizza(random.Random(1)), "play"
        s.key("pagedown")
        self.assertAlmostEqual(scene.party.game.f, .1)
        s.key("up")                                         # the left button bites, too
        self.assertIsNotNone(scene.party.game.over)
        self.assertIsNone(s.list)
        self.assertIs(s.scene, scene)
        scene.party.game = Honk(random.Random(1))
        s.key("pagedown")                                   # it does nothing in this one, but it isn't for the apps either
        self.assertIsNone(s.list)
        s.key("up")                                         # and this is how to leave
        self.assertFalse(scene.party.live)
        self.assertTrue(s.list)

    def _old_game(self, kind, live, seconds, seed):
        """Somebody who turns and presses at random, or nobody."""
        from minigames.kit import Pen
        r = random.Random(seed)
        g = kind(r, live)
        for k in range(int(seconds * 30)):
            if live and g.over is None and r.random() < .3:
                g.turn(r.choice("LR"), r.choice((-1, 1))) if r.random() < .8 else g.press()
            g.tick(1 / 30)
            if k % 40 == 0:
                p = Pen(0.)
                g.draw(p)
                self.assertEqual(p.dots().shape, (H, W))
            if g.over is not None and g.t > g.over + 4:
                g = kind(r, live)
        return g

    def test_old_games_by_anybody(self):
        from oldgames import missiles, tetris, trail
        for kind in (tetris.Tetris, missiles.Missiles, trail.Trail):
            for live in (False, True):
                for seed in range(2):
                    with self.subTest(kind=kind.title, live=live, seed=seed):
                        self._old_game(kind, live, 70, seed)

    def test_tetris(self):
        from oldgames import tetris
        g = tetris.Tetris(random.Random(1), True)
        g.kind, g.turns, g.x, g.y = "I", 0, 3, 0
        for _ in range(20):
            g.turn("L", -1)                                 # the left one moves it, as far as the wall
        self.assertEqual(min(g.x + a for a, _ in tetris.cells("I", g.turns)), 0)
        g.turn("R", 1)                                      # the right one turns it
        self.assertEqual(len({a for a, _ in tetris.cells("I", g.turns)}), 1)
        self.assertEqual(tetris.cells("T", 4), tetris.cells("T", 0))
        g.grid[tetris.HIGH - 1] = ["O"] * 9 + [None]
        g.grid[tetris.HIGH - 2] = ["O"] * 9 + [None]
        for _ in range(20):
            g.turn("L", 1)
        before = g.score
        g.press()                                           # and a press drops it, into the gap
        self.assertEqual(g.gone, [tetris.HIGH - 2, tetris.HIGH - 1])
        self.assertGreaterEqual(g.score - before, tetris.POINTS[2])
        for _ in range(20):
            g.tick(1 / 30)
        self.assertEqual((g.lines, g.gone, sum(map(bool, sum(g.grid, [])))), (2, [], 2))
        while g.over is None:                               # straight up
            g.press(); g.tick(1 / 30)
        self.assertLessEqual(g.score, tetris.Tetris.best)

    def test_tetris_takes_its_time(self):
        """By itself. Andy found it stressful."""
        from oldgames import tetris
        for seed in range(6):
            with mock.patch.object(tetris.Tetris, "press", side_effect=AssertionError("it dropped one")):
                g, news = tetris.Tetris(random.Random(seed), False), []
                new, lines = g._new, g.lines
                g._new = lambda: (news.append(g.t), new())
                for _ in range(30 * 62):
                    at = g.y
                    g.tick(1 / 30)
                    self.assertLessEqual(g.y - at if not news or news[-1] != g.t else 0, 1)                            # a row at a time
            self.assertIsNone(g.over, seed)
            self.assertGreater(g.lines, lines)
            self.assertGreater(min(b - a for a, b in zip(news, news[1:])), 2.5)
            self.assertLess(len(news), 20)

    def test_missile_command(self):
        from oldgames import missiles
        g = missiles.Missiles(random.Random(1), True)
        g.press()
        self.assertEqual(g.ammo, [10, 10, 10])              # not until it starts
        g.step(2.)
        x, y = g.x, g.y
        g.turn("L", 1); g.turn("R", 1)
        self.assertEqual((g.x > x, g.y < y), (True, True))
        g.coming, g.foes = 0, [dict(x0=250, y0=26, x=250., y=140., vx=0., vy=10., tx=196, splits=False, n=.5)]
        g.x, g.y = 250., 150.
        g.press()
        self.assertEqual(g.ammo, [10, 9, 10])
        for _ in range(45):
            g.tick(1 / 30)
        self.assertEqual((g.foes, g.score, all(g.cities)), ([], 25, True))
        g = missiles.Missiles(random.Random(1), True)       # nobody defends them
        while g.over is None:
            g.tick(1 / 30)
            self.assertLess(g.t, 400)
        self.assertEqual((any(g.cities), g.phase), (False, "end"))

    def test_oregon_trail(self):
        from oldgames import trail
        from paint import wrapped
        g = trail.Trail(random.Random(3), True)
        def press():
            g.went = 1.
            g.press()
        press()                                             # the banker
        self.assertEqual(g.money, 1600)
        press(); press()
        self.assertEqual((g.card["kind"], g.card["name"], g.card["n"]), ("count", "Oxen", 3))
        g.turn("R", 1); press()
        self.assertEqual((g.have["oxen"], g.money), (4, 1440))
        for _ in range(4):
            press()
        press()
        self.assertEqual(g.card["kind"], "road")
        self.assertEqual((g.have["food"], g.have["bullets"]), (1000, 100))
        press()                                             # stop, and go hunting
        self.assertEqual(g.card["title"], "Now what?")
        g.turn("R", 1); press()
        self.assertEqual(g.card["kind"], "hunt")
        g.card["got"], g.went = ["buffalo"], trail.HUNT + 2
        food = g.have["food"]
        g.step(.01)
        self.assertLessEqual(g.have["food"] - food, trail.CARRY)
        self.assertIn("could only carry 100", g.card["words"])
        g.have["oxen"] = 0
        g._leave()
        self.assertIn("No oxen", g.card["words"])
        said, dead = set(), 0
        def heard(words, then=None, picture=None, own=trail.Trail.say):
            said.add(words)
            return own(g, words, then, picture)
        for seed in range(6):                               # whole journeys. They end, and everything fits
            g = trail.Trail(random.Random(seed), True)
            g.say = heard
            g.went, g.card["at"] = 1., seed % 3
            g.press()
            while g.over is None and g.t < 1500:
                g.bot(1 / 15); g.tick(1 / 15)
            self.assertIsNotNone(g.over)
            self.assertEqual(g.score > 0, trail.STOPS[g.at][2] == "valley")
            dead += 5 - len(g.alive)
        self.assertGreater(len(said), 20)
        self.assertGreater(dead, 0)
        for words in said:
            self.assertLessEqual(len(wrapped(words, trail.font(24, "Geneva", "bold"), W - 24)), 4, words)
        for name, words in trail.GRAVES:
            self.assertLessEqual(len(wrapped(words, trail.font(24, "Geneva", "bold"), 344)), 4, words)

    def test_old_games_change_hands(self):
        for name in ("tetris", "missiles", "oregon"):
            with self.subTest(name=name):
                s = show.Show([name, "numbers"], sample=True)
                s.change = None
                c = s.scene
                c.frame(0); c.frame(4)
                self.assertFalse(c.live or c.both)
                s.key("right")                              # it was playing by itself. Now it's ours, and it says how
                self.assertTrue(c.live and c.how)
                self.assertTrue(c.frame(5).any())
                c.how -= 1
                s.key("down")
                self.assertIsNone(c.how)
                self.assertEqual(c.game.t, 0)
                s.key("pagedown")                           # the left knob is for the game, or for the apps
                self.assertEqual(bool(s.list), name == "oregon")
                if name != "oregon":
                    s.key("up")                             # and its button leaves
                    self.assertFalse(c.live)
                    self.assertTrue(s.list)
                c._mine()
                c.how, c.game.over = None, 0.
                c.game.t, was = 9., c.game
                c.pressed()                                 # again
                self.assertIsNot(c.game, was)
                c.touched -= 999
                c.frame(6)                                  # and when they've gone, it plays by itself
                self.assertFalse(c.live)

    def test_a_cat_does_everything_it_does(self):
        from scenes import catfacts as c
        s = show.SCENES["catfacts"](sample=True)
        for n, act in enumerate(c.ACTS):
            with self.subTest(act=act.__name__):
                s._put(n)
                s.act, s.coat, s.chance = act, c.kitty.COATS[n % 5], n * .37 % 1
                still = s.frame(round((c.PHOTO + c.ZOOM) * c.FPS) + 200)
                shown = [s.frame(i) for i in range(round((c.PHOTO + c.ZOOM) * c.FPS), s.frames, 7)]
                self.assertTrue(all(f.shape == (H, W) and f.dtype == bool for f in shown))
                self.assertGreater(len({f.tobytes() for f in shown}), 15)
                self.assertEqual(still.tobytes(), s.frame(round((c.PHOTO + c.ZOOM) * c.FPS) + 200).tobytes())
        for pose in c.kitty.POSES:                          # and it's all there, in every pose
            for k in range(0, 24, 5):
                _, mask = c.kitty.look(pose, k, "tabby")
                self.assertFalse(mask[0].any() or mask[-1].any() or mask[:, 0].any() or mask[:, -1].any(), pose)

    def test_cat_facts_one_at_a_time(self):
        from paint import wrapped
        from scenes import catfacts as c
        s = show.SCENES["catfacts"](sample=True)
        s._put(next(k for k, fact in enumerate(s.facts) if fact["picture"] == "running"))
        self.assertIs(s.act, c.running)                     # with that picture it always runs. With others, it's only one of the things it does
        s.begin()
        first = s.n
        s.turned(1)
        second = s.n
        self.assertNotEqual(first, second)
        act = s.act
        s.pressed()
        self.assertEqual((s.n, s.act is act), (second, False))
        for act in c.ACTS:                                  # whatever it's doing, a press is something else, even if that was next
            s.act, s.acts.left = act, [act]
            s.pressed()
            self.assertIsNot(s.act, act)
        s.turned(-1)
        self.assertEqual(s.n, first)
        seen = set()
        for _ in s.facts:                                   # none comes again until they all have
            s.begin(); seen.add(s.n)
        self.assertGreaterEqual(len(seen), len(s.facts) - 2)
        self.assertFalse(s.hand)
        here = os.path.join(os.path.dirname(show.__file__), "..", "bs-data-service", "data", "catfacts.txt")
        if os.path.exists(here):                            # the real ones all fit at 36 points
            with open(here, encoding="utf-8") as f:
                for line in f:
                    if line.strip() and line[0] != "#":
                        words = line.strip().split("] ", 1)[-1]
                        self.assertLessEqual(len(wrapped(words, c.font(36, "New York"), c.ROOM)), c.ROWS, words)

    def test_cat_facts_without_photographs(self):
        from unittest import mock
        with mock.patch("feeds.picture", side_effect=OSError("gone")):
            s = show.SCENES["catfacts"](sample=True)
            s._put(0)
            self.assertIsNone(s.photo)
            self.assertTrue(s.frame(0).any())

    def test_building_codes(self):
        from scenes import codes as c
        s = show.SCENES["codes"]()
        for n in range(len(s.pages)):
            for t in (.1, 2.5, 6.5, 12.):
                self.assertEqual(s.draw(n, t).shape, (H, W))
        for x in c.LESSONS:                                 # what she says fits
            for text in x[3:5]:
                self.assertLessEqual(len(c.rows(text)), 3, text)
        self.assertEqual(len(c.ABOUT), len(c.QUIZ))
        self.assertEqual({x[0] for x in c.LESSONS}, set(c.CHAPTERS))
        self.assertEqual({s.pages[n][0] == "lesson" and c.LESSONS[s.pages[n][1]][0] for n in s.course} - {False}, set(c.CHAPTERS))       # by itself, one from each chapter
        for asked, some, right, why in c.QUIZ:
            self.assertLessEqual(len(c.rows(why)), 3, why)
            self.assertLessEqual(len(c.wrapped(asked, c.font(24, "New York", "bold"), 480)), 2, asked)
            self.assertTrue(0 <= right < len(some) == 3)
        self.assertEqual(sorted(k for what, k in s.pages if what == "quiz"), list(range(len(c.QUIZ))))
        self.assertEqual(sorted(k for what, k in s.pages if what == "lesson"), list(range(len(c.LESSONS))))
        seen = set()
        for _ in range(23):                                 # and every lesson gets its turn
            s.begin()
            seen |= set(s.course)
        self.assertGreaterEqual(sum(s.pages[n][0] == "lesson" for n in seen), len(c.LESSONS) - len(c.CHAPTERS))

    def test_what_the_post_it_says(self):
        """It's about today, and it fits, whatever the month and the week."""
        from minigames import indoors
        for asks in indoors.CHAT:                           # at the cocktail party: a question, and a good, a fair and a bad answer, that fit
            self.assertEqual(len(asks), 4, asks)
            self.assertGreaterEqual(min(map(indoors.Cocktail.size, asks[1:])), 18, asks)
        self.assertIn("Happy Month 12", indoors.stickies(dt.date(2026, 12, 27)))
        self.assertIn("Happy Week 52", indoors.stickies(dt.date(2026, 12, 27)))
        every = {w for k in range(0, 366 * 6, 5) for w in indoors.stickies(dt.date(2026, 1, 1) + dt.timedelta(k))}
        self.assertGreater(len(every), 100)
        for w in every:
            size, rows = indoors.sticky_rows(w)
            self.assertLessEqual(max(indoors.font(size, "Geneva", "bold").getlength(r) for r in rows), 146, w)
            self.assertLessEqual(len(rows) * size, 74, w)

    def test_picking_a_lesson(self):
        from scenes import codes
        s = show.Show(["codes", "numbers"], sample=True)
        s.change = None
        c = s.scene
        c.frame(0)
        s.press("down-hold")                                  # the chapters
        self.assertEqual((c.hand["list"], s.asking), (dict(chapter=None, at=0), None))
        page = c.hand["n"]
        for _ in range(3):
            s.key("right")
        self.assertEqual((codes.CHAPTERS[c.hand["list"]["at"]], c.hand["n"]), ("New York", page))
        s.key("down")                                       # and its lessons
        self.assertEqual(c.hand["list"], dict(chapter=3, at=0))
        self.assertTrue(c.frame(0).any())
        s.press("down-hold")                                  # back, and in again
        self.assertEqual(c.hand["list"], dict(chapter=None, at=3))
        s.key("down"); s.key("right"); s.key("down")
        self.assertIsNone(c.hand["list"])
        self.assertEqual(codes.LESSONS[c.pages[c.hand["n"]][1]][1], "Three Grades")
        c.frame(0)
        self.assertEqual(c.hand["been"], {c.hand["n"]})
        s.press("down-hold"); s.key("down")                   # it opens at the one that's on
        self.assertEqual(c.hand["list"], dict(chapter=3, at=1))
        s.press("down-hold"); s.press("down-hold")              # and all the way out leaves the page alone
        self.assertIsNone(c.hand["list"])
        self.assertEqual(codes.LESSONS[c.pages[c.hand["n"]][1]][1], "Three Grades")
        for chapter in (None, *range(len(codes.CHAPTERS))):  # every row goes somewhere, and has room
            for name, right, n in c._rows(chapter):
                self.assertTrue(0 <= n < len(c.pages))
                self.assertLess(codes.font(24).getlength(name) + codes.font(18, "New York").getlength(right), codes.WIDE - 90, name)
        s.press("down-hold"); c.hand["touched"] -= 999        # nobody's there: it goes away by itself
        c.frame(0)
        self.assertIsNone(c.hand)

    def test_answering_the_inspector(self):
        from scenes import codes
        s = show.Show(["codes", "numbers"], sample=True)
        s.change = None
        c = s.scene
        s.picture() if hasattr(s, "picture") else c.frame(0)
        s.key("right")
        self.assertEqual(c.hand["n"], 1)
        s.key("down")                                       # she has more to say
        self.assertTrue(c.hand["more"])
        quiz = next(n for n, (what, _) in enumerate(c.pages) if what == "quiz")
        while c.hand["n"] != quiz:
            s.key("right")
        right = codes.QUIZ[c.pages[quiz][1]][2]
        s.key("down")
        for _ in range(right):
            s.key("right")
        self.assertEqual((c.hand["n"], c.hand["at"]), (quiz, right))
        s.key("down")
        self.assertEqual(c.hand["marks"], {c.pages[quiz][1]: True})
        self.assertTrue(c.frame(0).any())
        s.key("right")
        self.assertEqual(c.hand["n"], quiz + 1)
        c.hand["touched"] -= 999                            # and when they've gone, it goes on by itself
        c.frame(0)
        self.assertIsNone(c.hand)

    def test_geology_draws_everything(self):
        from scenes.geology import COME_BACK, Geology
        s = Geology()
        for n in part(range(s.stops())):
            with self.subTest(stop=n):
                shown = [s.pick(n, False, t, t) for t in (0, .6, 1.4, 2.4, 5, 9, 11.9, 19.9, 60)]
                shown += [s.pick(n, True, t, t) for t in (0, 3, 4.5, 5.2, 12)]
                shown += [s._draw(n, t, COME_BACK[0]) for t in (5, 9.4, 11.9) if s.kind.get(n) == "fossil"]
                self.assertTrue(all(f.shape == (H, W) and f.dtype == bool and f.any() and not f.all() for f in shown))

    def test_what_dr_gneiss_says_fits(self):
        import deeptime
        import geofacts
        import gneiss
        import rockkey
        from paint import wrapped
        from scenes import geology as g
        from screen import font
        about = [e for e in (*g.EDGES, *g.FORCES)]
        said = [g.TITLE, *g.COME_BACK, *(d[2] for d in g.DAY), *(t[1] for t in g.TRAVELS), *(e[4] for e in g.ERAS), *(e[2] for e in about), *(x[3] for x in g.FOSSILS)]
        said += [f"This was its Earth. The star\u2019s New York, {n} degrees {way} of the equator." for n in (8, 48) for way in ("north", "south")]
        s = g.Geology()
        asked = [a[3] for n, a in enumerate(s.all) if s.kind[n] not in ("fossil", "step", "place", "key", "fact")]
        said += [e[2] for e in (*g.DISASTERS, *g.SEAS)] + [line for lines in deeptime.STEPS.values() for line in lines] + [text for _, *both in geofacts.PLACES.values() for text in both]
        said += [asks for _, asks, _ in rockkey.KEY.values()] + [text for _, *both in rockkey.ROCKS.values() for text in both]
        for text in said + [a[3] for a in asked]:
            with self.subTest(text=text):
                self.assertLessEqual(len(gneiss.rows(text)), 3)
        for question, some, right, why in asked:
            self.assertIn(right, range(len(some)), question)
        for fact in geofacts.FACTS:
            with self.subTest(fact=fact):
                self.assertLessEqual(len(wrapped(fact, font(36, "New York", "bold"), 470)), 4)
        for name, called, period, _, then in g.FOSSILS:
            with self.subTest(fossil=name):
                rows, wide = g._title_rows(called)
                self.assertLessEqual(len(rows), 2)
                self.assertLess(wide + g.fossil(name)[0].shape[1] * (len(rows) == 1 and wide <= 196), g.PW - 12)
                self.assertIn(period, g.WHEN)
                self.assertGreater(g.fossil(name)[0].shape[0], 60)
                if then:
                    self.assertEqual(g.plate(name).shape, (H, W))
                    self.assertLessEqual(font(18, "New York", "bold").getlength(then), 466)

    def test_a_geology_class_is_dealt_afresh(self):
        from scenes.geology import Geology
        s, seen = Geology(), set()
        for _ in range(12):
            s.begin()
            self.assertEqual((s.course[0], len(s.course), len(set(s.course))), (0, 7, 7))
            self.assertEqual(s.course, sorted(s.course))
            self.assertEqual([sum(s.kind[n] == what for n in s.course) for what in ("place", "fossil")], [1, 1])
            self.assertEqual([s.first_stop(a) for a in s.starts], s.course)
            self.assertEqual(s.first_stop(s.frames - 1), s.course[-1])
            seen |= set(s.course)
        self.assertGreater(len(seen), 25)

    def test_every_rock_can_be_found(self):
        import rockkey
        s = show.Show(["geology", "numbers"], sample=True)
        s.change = None
        g = s.scene
        there = lambda: g.tree[s.wheel["n"] - g.pages]
        at = lambda n: dict(n=n, open=False, turned=False, began=time.time(), moved=time.time(), when=time.time())
        for rock in rockkey.ROCKS:
            with self.subTest(rock=rock):
                s.wheel = at(g.kinds["key"][0])
                s.key("down")
                self.assertEqual(there(), ("root", 0))
                for node, k in rockkey.way(rock):
                    self.assertEqual(there(), (node, 0))
                    for _ in range(k):
                        s.key("right")
                    self.assertEqual(there(), (node, k))
                    s.key("down")
                self.assertEqual(there(), (rock, None))
        s.key("down")                                       # the next rock
        self.assertEqual(there(), ("root", 0))
        s.key("left")
        self.assertEqual(there(), ("root", 1))              # the last answer, not the page before
        s.wheel = at(g.stops() - 1)
        s.key("right")
        self.assertEqual(s.wheel["n"], g.kinds["key"][0] + 1)

    def test_her_slides_are_all_here(self):
        import geofacts
        import getplaces
        from scenes import geology as g
        self.assertEqual(set(geofacts.PLACES), set(getplaces.PICTURES))
        for name in geofacts.PLACES:
            self.assertEqual(g.place(name).shape, (g.PH, g.PW))

    def test_the_continents_end_up_where_they_are(self):
        from scenes import geology as g
        land, york, step = g._plates()
        self.assertEqual((len(land), len(york), step), (121, 121, 5))
        self.assertLess(abs(york[0] - (-74, 40.7)).max(), .5)
        self.assertLess(york[97][1], 0)                     # it's south of the equator, 485 million years ago
        self.assertTrue(land.any((1, 2)).all())
        self.assertAlmostEqual(land[0].mean(), .33, delta=.1)

    def test_padlock_only_in_a_menu_bar(self):
        import macui
        desk, black = macui.desktop(), np.zeros((H, W), bool)
        locked = macui.menu_lock(desk)
        y, x = np.nonzero(desk != locked)
        self.assertGreater(len(y), 40)
        self.assertLess(y.max(), macui.MENU_H - 1)
        self.assertIs(macui.menu_lock(black), black)
        self.assertTrue(macui.menu_lock(~black).all())      # all white isn't a menu bar

    def test_excuses(self):
        s = show.Show(["hiragana", "plane", "stocks"], skip=True)
        self.assertEqual(s._excuse("stocks"), "Sorry, no word from the data service yet.")
        self.put("plane", dict(plane=None), empty=True)
        self.put("sp500", age=3600)
        self.states["sp500"]["source"] = "Yahoo Finance"
        self.put("moon")
        self.assertIn("no planes", s._excuse("plane"))
        self.assertRegex(s._excuse("stocks"), r"^Sorry, no word from Yahoo Finance since \w+ \d+:\d\d [AP]M\.$")

    def test_a_broken_scene_doesnt_stop_the_show(self):
        s = show.Show(["notice", "numbers"], sample=True)
        self.assertTrue(wait(s, lambda: not s.change))
        with mock.patch.object(s.scene, "frame", side_effect=ZeroDivisionError), mock.patch("traceback.print_exception"), mock.patch("feeds.tell") as tell:
            self.assertTrue(wait(s, lambda: s.scene.name == "numbers"))
        tell.assert_not_called()                            # with made-up data, somebody's only trying things out

    def test_a_crash_goes_in_the_log(self):
        s = show.Show(["numbers"], sample=True)
        s.sample, s.skip = False, True                      # as on the real display
        with mock.patch("traceback.print_exception"), mock.patch("feeds.tell") as tell:
            s.made.clear()
            with mock.patch.object(show.Show, "_make", side_effect=ValueError("y1 is too small")):
                self.assertIsNone(s._ready("numbers"))
            said = tell.call_args[1]
            self.assertEqual((said["app"], said["name"], said["words"]), ("numbers", "Numbers", "ValueError: y1 is too small"))
            self.assertRegex(said["where"], r"^\w+\.py:\d+$")
            self.assertTrue(s._ready("numbers"))
            self.assertEqual(tell.call_args[1], dict(app="numbers", works="yes"))
            s.made.clear()
            s._ready("numbers")
            self.assertEqual(tell.call_count, 2)            # it's only news once


if __name__ == "__main__":
    unittest.main()
