"""The scenes on made-up data, and the show's choices. No network; needs the fonts (getfonts.py)."""
import json
import os
import sys
import tempfile
import time
import unittest
from unittest import mock

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import feeds
import samples
import show
from screen import H, W


def wait(s, done, most=20):
    """Tick until something's true, without waiting for the pictures' real times."""
    end = time.time() + most
    while time.time() < end:
        s.tick()
        if done():
            return True
        time.sleep(.002)
    return False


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
        for name, kind in show.SCENES.items():
            with self.subTest(name):
                s = kind(sample=True)
                self.assertGreater(s.frames, 0)
                for i in {0, s.frames // 2, s.frames - 1}:
                    f = s.frame(i)
                    self.assertEqual((f.shape, f.dtype), ((H, W), np.dtype(bool)))

    def test_all_draw_with_no_data_at_all(self):
        for name, kind in show.SCENES.items():
            with self.subTest(name):
                kind().frame(0)

    def test_all_draw_from_the_folder(self):
        for name in samples.ALL:
            self.put(name)
        for name in ("moon", "gazette", "plane", "notice", "atc", "stocks"):
            with self.subTest(name):
                show.SCENES[name]().frame(0)
        self.assertTrue(feeds.traffic()["live"])


class Feeds(WithFolder):
    def test_messages(self):
        now = time.time()
        m = lambda text, until: dict(title="", text=text, sent=int(now), until=until)
        self.put("message", dict(urgent=m("fire", now + 60), latest=m("lunch", now + 60)))
        self.assertEqual((feeds.message()["text"], feeds.message()["urgent"]), ("fire", True))
        self.put("message", dict(urgent=m("fire", now - 60), latest=m("x" * 500, now + 60)))
        self.assertEqual(len(feeds.message()["text"]), 160)
        self.put("message", dict(urgent=None, latest=m("lunch", now - 60)))
        self.assertIsNone(feeds.message())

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
        s = show.Show(["moon", "plane", "stocks", "toasters", "atc"], skip=True)
        self.assertEqual(s._find(0, 1)[0], 3)
        self.assertEqual(s._find(3, 1)[0], 0)
        self.assertEqual(s._find(3, -1)[0], 0)

    def test_starts_with_whatever_works(self):
        self.assertEqual(show.Show(["moon", "atc", "toasters"], skip=True).scene.name, "toasters")

    def test_makes_a_scene_again_only_with_new_data(self):
        self.put("moon")
        s = show.Show(["moon", "toasters"], skip=True)
        first = s.scene
        self.assertIs(s._find(1, 1)[1], first)
        self.put("moon", age=5)
        self.assertIsNot(s._find(1, 1)[1], first)

    def test_moves_on_by_itself(self):
        with mock.patch.dict(show.SECONDS, moof=.05, toasters=.05):
            s = show.Show(["moof", "toasters"], sample=True)
            self.assertTrue(wait(s, lambda: s.scene.name == "toasters"))
            self.assertTrue(wait(s, lambda: s.scene.name == "moof"))

    def test_keys(self):
        s = show.Show(["moof", "toasters", "train", "adventure"], sample=True)
        s.go(1); s.go(1)
        self.assertTrue(wait(s, lambda: s.scene.name == "train"))
        s.go(-1)
        self.assertTrue(wait(s, lambda: s.scene.name == "toasters"))
        s.go_to("adventure")
        self.assertTrue(wait(s, lambda: s.scene.name == "adventure"))
        s.paused = True
        self.assertTrue(wait(s, lambda: not s.change))
        i = s.i
        s.tick()
        self.assertEqual(s.i, i)

    def test_picking_a_scene_with_nothing_to_say_stays_put(self):
        self.put("moon")
        s = show.Show(["moof", "atc", "moon"], skip=True)
        self.assertEqual(s.available(), ["moof", "moon"])
        s.go_to("atc")
        self.assertTrue(wait(s, lambda: not s.job))
        self.assertIsNotNone(s.change)                      # the box that says why
        self.assertTrue(wait(s, lambda: not s.change))
        self.assertEqual(s.scene.name, "moof")
        s.go_to("moon")
        self.assertTrue(wait(s, lambda: s.scene.name == "moon"))

    def test_lock_stays_and_gets_new_data(self):
        self.put("moon")
        with mock.patch.dict(show.SECONDS, moon=.05, toasters=.05):
            s = show.Show(["moon", "toasters"], skip=True)
            s.lock()
            self.assertTrue(wait(s, lambda: not s.change))
            first = s.scene
            self.put("moon", age=5)
            self.assertTrue(wait(s, lambda: s.scene is not first))
            self.assertEqual((s.scene.name, s.change), ("moon", None))
            latest = s.scene
            self.put("moon", age=3600)                      # too old now, but we're locked on it
            self.assertFalse(wait(s, lambda: s.scene is not latest or s.change, .5))
            s.go(1)
            self.assertTrue(wait(s, lambda: s.scene.name == "toasters" and not s.change))
            self.put("moon")
            self.assertFalse(wait(s, lambda: s.scene.name == "moon", .5))
            s.lock()
            self.assertTrue(wait(s, lambda: s.scene.name == "moon"))

    def test_lock_runs_out(self):
        with mock.patch.object(show, "LOCK", .5), mock.patch.dict(show.SECONDS, moof=.05, toasters=.05):
            s = show.Show(["moof", "toasters"], sample=True)
            s.lock()
            self.assertTrue(wait(s, lambda: not s.locked))
            self.assertEqual((s.scene.name, s.note[0]), ("moof", "Unlocked"))
            self.assertTrue(wait(s, lambda: s.scene.name == "toasters"))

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
        s = show.Show(["moof", "plane", "stocks"], skip=True)
        self.assertEqual(s._excuse("stocks"), "Sorry, no word from the data service yet.")
        self.put("plane", dict(plane=None), empty=True)
        self.put("sp500", age=3600)
        self.states["sp500"]["source"] = "Yahoo Finance"
        self.put("moon")
        self.assertIn("no planes", s._excuse("plane"))
        self.assertRegex(s._excuse("stocks"), r"^Sorry, no word from Yahoo Finance since \w+ \d+:\d\d [AP]M\.$")

    def test_a_broken_scene_doesnt_stop_the_show(self):
        s = show.Show(["moof", "toasters"], sample=True)
        self.assertTrue(wait(s, lambda: not s.change))
        with mock.patch.object(s.scene, "frame", side_effect=ZeroDivisionError), mock.patch("traceback.print_exc"):
            self.assertTrue(wait(s, lambda: s.scene.name == "toasters"))


if __name__ == "__main__":
    unittest.main()
