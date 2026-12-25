"""The lights and the shades: a Philips Hue bridge and a Lutron Caseta one, both on the home network. Nothing goes over the internet.

Each has to be told once that we may, by pressing the button on it. What it gives us then is a secret, kept in cache/home.json, which isn't shared.
A program can only do what's on the list that actions() makes."""
import asyncio
import json
import os
import re
import tempfile
import threading
import time

import net

HERE = "Living Room"
WAIT = 60                                                   # seconds to find the button
SHADES = dict(open=100, half=50, close=0)
BUILT_IN = re.compile(r"^(Storybook|Scene (previous|recall|storage)|HA_|Scene_)|\d{10}")          # scenes that apps make for themselves


class Busy(Exception):
    """It's still doing the last thing."""


def without(name, room):
    """"Living Room Left Shade" -> "Left Shade"."""
    name = " ".join(name.replace("_", " ").split())
    return re.sub(rf"^{re.escape(room)}\s+", "", name, flags=re.I) or name


class Hue:
    """The older of its two ways in, which needs no certificate."""

    def __init__(self, ip, key):
        self.ip, self.key = ip, key

    def _ask(self, path, body=None, put=False):
        import urllib.request
        ask = urllib.request.Request(f"http://{self.ip}/api{path}", None if body is None else json.dumps(body).encode(), net.AGENT, method="PUT" if put else None)
        try:
            with urllib.request.urlopen(ask, timeout=6) as r:
                found = json.loads(r.read())
        except OSError as e:                                # its address has the key in it, so it isn't repeated
            raise OSError(f"the lights: {type(e).__name__}") from None
        if isinstance(found, list) and found and "error" in found[0]:
            raise PermissionError(found[0]["error"].get("type"), f"the lights: {found[0]['error'].get('description', 'no')}")
        return found

    def pair(self):
        """The key, once somebody presses the button."""
        ends = time.monotonic() + WAIT
        while time.monotonic() < ends:
            try:
                self.key = self._ask("", dict(devicetype="mac_se#display"))[0]["success"]["username"]
                return self.key
            except PermissionError as e:
                if e.errno != 101:                          # 101: the button hasn't been pressed
                    raise
            time.sleep(1.5)
        raise TimeoutError("nobody pressed the button")

    def look(self):
        """(rooms, actions)"""
        groups, scenes = self._ask(f"/{self.key}/groups"), self._ask(f"/{self.key}/scenes")
        rooms = {k: g for k, g in groups.items() if g.get("type") in ("Room", "Zone") and g.get("lights")}
        order = sorted(rooms, key=lambda k: (rooms[k]["name"].lower() != HERE.lower(), rooms[k]["name"]))
        out, actions = [], []
        for k in order:
            g, name = rooms[k], rooms[k]["name"]
            on = g["state"]["any_on"]
            out.append(dict(name=name, on=on, bright=round(g.get("action", {}).get("bri", 254) / 2.54) if on else 0))
            if name.lower() == HERE.lower():
                mine = sorted({s["name"]: i for i, s in scenes.items() if s.get("group") == k and not BUILT_IN.search(s["name"])}.items())
                actions += [dict(id=f"hue-scene-{k}-{i}", place=name, name=n) for n, i in mine]
            actions += [dict(id=f"hue-{'off' if on else 'on'}-{k}", place=name, name="Lights off" if on else "Lights on")]
        if any(r["on"] for r in out):
            actions.append(dict(id="hue-off-0", place="Everywhere", name="Lights off"))
        return out, actions

    def do(self, words):
        what, group, *scene = words
        self._ask(f"/{self.key}/groups/{group}/action", dict(scene=scene[0]) if what == "scene" else dict(on=what == "on"), put=True)


class Lutron:
    """Keeps a line open, in a thread of its own: the bridge says when something moves."""

    def __init__(self, ip, papers):
        self.ip, self.papers, self.bridge = ip, papers, None
        self.loop = asyncio.new_event_loop()
        threading.Thread(target=self.loop.run_forever, daemon=True).start()

    def _run(self, work, timeout=15):
        job = asyncio.run_coroutine_threadsafe(work, self.loop)
        try:
            return job.result(timeout)
        except TimeoutError:
            job.cancel()
            raise OSError("the shades: no answer") from None

    def pair(self):
        from pylutron_caseta.pairing import async_pair
        try:
            self.papers = {k: v for k, v in self._run(async_pair(self.ip), WAIT).items() if k in ("key", "cert", "ca")}
        except OSError as e:
            if "no answer" in str(e):
                raise TimeoutError("nobody pressed the button") from None
            raise
        return self.papers

    def _line(self):
        if self.bridge and self.bridge.is_connected():
            return self.bridge
        from pylutron_caseta.smartbridge import Smartbridge
        old, self.bridge = self.bridge, None

        async def connect():
            if old:
                await old.close()
            with tempfile.TemporaryDirectory() as folder:   # it only takes them from files
                paths = []
                for k in ("key", "cert", "ca"):
                    paths.append(os.path.join(folder, k))
                    with open(os.open(paths[-1], os.O_WRONLY | os.O_CREAT, 0o600), "w") as f:
                        f.write(self.papers[k])
                bridge = Smartbridge.create_tls(self.ip, *paths)
                try:
                    await asyncio.wait_for(bridge.connect(), 12)
                except BaseException:
                    await bridge.close()
                    raise
                return bridge
        self.bridge = self._run(connect(), 20)
        return self.bridge

    def look(self):
        """(shades, actions)"""
        bridge = self._line()
        every = bridge.get_devices_by_domain("cover")
        mine = [s for s in every if HERE.lower() in s["name"].replace("_", " ").lower()] or every
        self.mine = [s["device_id"] for s in mine]
        actions = [dict(id=f"lutron-shades-{k}", place="Shades", name=n) for k, n in (("open", "Open"), ("half", "Halfway"), ("close", "Close"))] if mine else []
        actions += [dict(id=f"lutron-scene-{i}", place="Scene", name=s["name"]) for i, s in sorted(bridge.get_scenes().items(), key=lambda s: s[1]["name"])]
        return [dict(name=without(s["name"], HERE), level=max(s.get("current_state", 0), 0)) for s in mine], actions

    def do(self, words):
        bridge = self._line()
        if words[0] == "scene":
            return self._run(bridge.activate_scene(words[1]))
        for shade in self.mine:
            self._run(bridge.set_value(shade, SHADES[words[1]]))


class House:
    def __init__(self, folder):
        self.path = os.path.join(folder, "cache", "home.json")
        self.lock = threading.Lock()
        try:
            with open(self.path) as f:
                kept = json.load(f)
        except (OSError, ValueError):
            kept = {}
        self.kept = kept if isinstance(kept, dict) else {}
        self.parts = {}
        for name, kind, setting in (("lights", Hue, "HUE_IP"), ("shades", Lutron, "LUTRON_IP")):
            if os.environ.get(setting):
                self.parts[name] = kind(os.environ[setting], self.kept.get(name))

    def look(self):
        """What there is, how it is, and what can be done."""
        out = dict(lights="off", shades="off", rooms=[], blinds=[], actions=[])
        for name, part in self.parts.items():
            if name not in self.kept:
                out[name] = "pair"
                out["actions"].append(dict(id=f"pair-{name}", place="Set up", name=f"Connect the {name}"))
                continue
            try:
                found, actions = part.look()
                out[name] = "ok"
                out["rooms" if name == "lights" else "blinds"] = found
                out["actions"] += actions
            except PermissionError as e:
                if e.errno != 1:                            # 1: it doesn't know us any more
                    raise
                out[name] = "pair"
                out["actions"].append(dict(id=f"pair-{name}", place="Set up", name=f"Connect the {name}"))
            except Exception as e:                          # one of them being down is no reason to lose the other
                print(f"home: {name}: {type(e).__name__}: {net.clean(e)}", flush=True)
                out[name] = "down"
        return out

    def do(self, what):
        """Do one of the actions. KeyError if it isn't one."""
        if not self.lock.acquire(blocking=False):
            raise Busy
        try:
            can = {a["id"] for a in self.look()["actions"]}
            can |= {i.replace("hue-on-", "hue-off-") for i in can} | {i.replace("hue-off-", "hue-on-") for i in can if i != "hue-off-0"}           # someone may have used the switch
            if what not in can:
                raise KeyError(what)
            kind, *words = what.split("-")
            if kind == "pair":
                self.kept[words[0]] = self.parts[words[0]].pair()
                self._keep()
            else:
                self.parts["lights" if kind == "hue" else "shades"].do(words)
        finally:
            self.lock.release()

    def _keep(self):
        new = self.path + ".new"
        with open(os.open(new, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
            json.dump(self.kept, f)
        os.replace(new, self.path)
