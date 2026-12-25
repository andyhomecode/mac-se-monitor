"""The lights and the shades, with made-up bridges. No real ones are touched."""
import json
import os
import stat
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import house
import web
from feeds import home
from runner import Runner
from store import Store

GROUPS = {"1": dict(name="Bedroom", type="Room", lights=["1"], state=dict(any_on=False), action=dict(bri=100)),
          "2": dict(name="Living Room", type="Room", lights=["2"], state=dict(any_on=True), action=dict(bri=127)),
          "3": dict(name="TV", type="Entertainment", lights=["2"], state=dict(any_on=True))}
SCENES = {"a1": dict(name="Relax", group="2"), "b2": dict(name="Storybook 7", group="2"), "c3": dict(name="Nap", group="1"), "d4": dict(name="Bright", group="2")}


class Shade:
    """What a Lutron bridge's line does."""
    def __init__(self):
        self.told = []

    def is_connected(self):
        return True

    def get_devices_by_domain(self, _):
        return [dict(device_id="5", name="Living Room_Left", current_state=40), dict(device_id="6", name="Bedroom_Shade", current_state=0)]

    def get_scenes(self):
        return {"9": dict(scene_id="9", name="Movie")}

    async def set_value(self, device, value):
        self.told.append((device, value))

    async def activate_scene(self, scene):
        self.told.append(scene)


class TheHouse(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.told, self.button = [], False
        for p in (mock.patch.dict(os.environ, HUE_IP="10.0.0.9", LUTRON_IP="10.0.0.8"), mock.patch.object(house.Hue, "_ask", self.hue), mock.patch("house.time.sleep"), mock.patch.object(house, "WAIT", .05)):
            p.start()
            self.addCleanup(p.stop)
        self.store = Store(self.folder.name)

    def hue(self, path, body=None, put=False):
        if path == "":
            if not self.button:
                raise PermissionError(101, "link button not pressed")
            return [dict(success=dict(username="KEY"))]
        if put:
            self.told.append((path, body))
            return []
        if not path.startswith("/KEY/"):
            raise PermissionError(1, "unauthorized user")
        return GROUPS if path.endswith("groups") else SCENES

    def paired(self):
        h = house.House(self.folder.name)
        h.kept = dict(lights="KEY", shades=dict(key="", cert="", ca=""))
        h.parts["lights"].key = "KEY"
        h.parts["shades"].bridge = Shade()
        return h

    def test_connecting(self):
        h = house.House(self.folder.name)
        self.assertEqual([a["id"] for a in h.look()["actions"]], ["pair-lights", "pair-shades"])
        with self.assertRaises(TimeoutError):
            h.do("pair-lights")
        self.button = True
        h.do("pair-lights")
        self.assertEqual(stat.S_IMODE(os.stat(h.path).st_mode), 0o600)
        self.assertEqual(house.House(self.folder.name).parts["lights"].key, "KEY")                 # it's kept
        self.assertNotIn("KEY", json.dumps(h.look()))
        self.assertIsNone(self.store.path("../cache/home.json"))
        h.parts["lights"].key = "OLD"                       # as after the bridge was reset
        self.assertEqual(h.look()["lights"], "pair")

    def test_look(self):
        d = self.paired().look()
        self.assertEqual(d["rooms"], [dict(name="Living Room", on=True, bright=50), dict(name="Bedroom", on=False, bright=0)])
        self.assertEqual(d["blinds"], [dict(name="Left", level=40)])
        self.assertEqual([a["id"] for a in d["actions"]], ["hue-scene-2-d4", "hue-scene-2-a1", "hue-off-2", "hue-on-1", "hue-off-0",
                                                           "lutron-shades-open", "lutron-shades-half", "lutron-shades-close", "lutron-scene-9"])

    def test_do(self):
        h = self.paired()
        for what in ("hue-scene-2-a1", "hue-off-2", "hue-off-0", "lutron-shades-half", "lutron-scene-9"):
            h.do(what)
        self.assertEqual(self.told, [("/KEY/groups/2/action", dict(scene="a1")), ("/KEY/groups/2/action", dict(on=False)), ("/KEY/groups/0/action", dict(on=False))])
        self.assertEqual(h.parts["shades"].bridge.told, [("5", 50), "9"])                       # only the living room's
        for what in ("hue-off-7", "hue-on-0", "hue-scene-2-zz", "lutron-shades-up", "pair-lights", "nonsense"):
            with self.assertRaises(KeyError):
                h.do(what)
        h.lock.acquire()
        with self.assertRaises(house.Busy):
            h.do("hue-off-2")

    def test_one_can_be_down(self):
        h = self.paired()
        with mock.patch.object(Shade, "get_devices_by_domain", side_effect=OSError("gone")):
            d = h.look()
        self.assertEqual((d["lights"], d["shades"], len(d["rooms"])), ("ok", "down", 2))

    def test_over_the_web(self):
        feed = home.Home()
        feed.house = self.paired()
        server = web.serve(Runner(dict(home=feed), self.store), "127.0.0.1", 0)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)

        def post(what, **headers):
            try:
                with urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{server.server_port}/v1/home/do/{what}", b"", headers), timeout=5) as r:
                    return r.status
            except urllib.error.HTTPError as e:
                e.close()
                return e.code
        self.assertEqual([post("hue-off-2"), post("hue-off-7"), post("../x")], [200, 404, 404])
        self.assertEqual(post("hue-off-2", Origin="https://example.com"), 403)                   # some other website's page
        self.assertEqual(post("hue-off-2", Origin=f"http://127.0.0.1:{server.server_port}"), 200)
        self.assertEqual(len(self.told), 2)

    def test_off_without_addresses(self):
        with mock.patch.dict(os.environ, HUE_IP="", LUTRON_IP=""):
            self.assertTrue(home.Home().off())


if __name__ == "__main__":
    unittest.main()
