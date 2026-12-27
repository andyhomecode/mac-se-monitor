"""Flying toasters, after After Dark. They can't fly through each other: a fast one gets stuck behind a slow one, and after a while
slips around it. Now and then one's in a great hurry, and now and then it isn't a toaster at all."""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import art
import cryptids
import icons
from paint import pen, words
from screen import W, H, DATA, font

S = 64                       # sprite size
FLAP = [0, 0, 1, 2, 3, 3, 2, 1]
FLAP_FRAMES = 4              # screen frames per wing position
BOX_W, BOX_H = 60, 54        # the room each one takes up
HURRY, VISIT = 23, 41        # seconds from one in a hurry to the next, and between visits from a friend
SAYS = {"dogcow": "Moof!", "mac": "Hello."}
FRIENDS = "dogcow", "alien", "cryptid", "mac", "burger"
THIN = "bigfoot", "yeti", "flatwoods", "jackalope"          # the ones who fit between toasters


def alien(t):
    """Swimming through the air, more or less."""
    f = np.zeros((H, W), bool)
    g = f.copy()
    x, y, wave = 100, 100, 7 * np.sin(t * 9)
    for pic, fat, on in (g, 3, 1), (f, 0, 1):                # its edge, then itself
        with pen(pic) as d:
            for s in (-1, 1):
                d.line((x + s * 7, y - 26, x + s * 13, y - 34), on, 3 + 2 * fat); d.ellipse((x + s * 13 - 3 - fat, y - 38 - fat, x + s * 13 + 3 + fat, y - 32 + fat), on)
                d.line((x + s * 5, y + 4, x + s * 23, y - 2 - s * wave), on, 4 + 2 * fat)
                d.line((x + s * 4, y + 16, x + s * (6 + wave * .5), y + 27), on, 4 + 2 * fat)
            d.ellipse((x - 17 - fat, y - 28 - fat, x + 17 + fat, y + 2 + fat), on); d.rounded_rectangle((x - 7 - fat, y, x + 7 + fat, y + 18 + fat), 5, on)
    with pen(f) as d:
        for s in (-1, 1):
            d.polygon([(x + s * 3, y - 9), (x + s * 5, y - 17), (x + s * 13, y - 20), (x + s * 13, y - 13), (x + s * 8, y - 8)], 0)
        d.line((x - 4, y - 3, x + 4, y - 3), 0)
    at = np.s_[y - 38:y + 30, x - 28:x + 29]
    return f[at], (f | g)[at]


def sprite(sheet, col, row):
    """(ink, mask): white pixels, and the whole silhouette including its black parts."""
    ink = sheet[row * S:row * S + S, col * S:col * S + S]
    # Thicken it so dotted outlines close up, flood the outside, then thin it back.
    pad = Image.fromarray(np.pad(ink, 3)).convert("L").filter(ImageFilter.MaxFilter(3))
    ImageDraw.floodfill(pad, (0, 0), 128)
    solid = Image.fromarray((np.asarray(pad) != 128).astype(np.uint8) * 255)
    mask = np.asarray(solid.filter(ImageFilter.MinFilter(3)))[3:-3, 3:-3] > 0
    return ink, mask | ink


class Toasters:
    name, fps = "toasters", 30
    box, enter, title = None, "iris", "Flying Toasters"      # full screen, so no window to zoom
    loading = "Warming up\u2026", None                       # the picture is a toaster, below
    asked = True             # only for the Screen Saver button
    frames = 30 * 600

    def __init__(self, sample=False, when=None):
        im = np.asarray(Image.open(os.path.join(DATA, "flyingtoasters.png")).convert("RGBA"))
        sheet = (im[..., 3] > 0) & (im[..., 0] > 128)
        self.wings = [sprite(sheet, c, 2) for c in range(4)]
        self.toast = sprite(sheet, 0, 3)
        self.dogcow, self.mac, self.burger = art.cairo("z", 2, night=True), art.happy_mac("happy", 2), art.bigger(icons.BURGER)
        self.loading = self.loading[0], self.wings[0]
        self._begin()

    def _begin(self):
        self.rng, self.i, self.flock = np.random.default_rng(1989), 0, []
        for k in range(11):
            self._add("toast" if k % 5 > 2 else "toaster", True)

    def _free(self, x, y, me=None):
        """The one that's in the way there, or None."""
        return next((o for o in self.flock if o is not me and abs(o["x"] - x) < BOX_W and abs(o["y"] - y) < BOX_H), None)

    def _add(self, kind, anywhere=False):
        """One more, where there's room: from the top or the right, unless it's the start. False if there isn't any."""
        for _ in range(60):
            if anywhere:
                x, y = self.rng.uniform(-20, W), self.rng.uniform(-40, H - 40)
            else:
                k = self.rng.uniform(0, W + H * .8)
                x, y = (k, -S - 2) if k < W else (W + 2, k - W - 40)
            if kind in ("hurry", "friend"):                 # these come from the corner, to cross the whole screen
                x, y = (W + 2, self.rng.uniform(-S, 60)) if self.rng.random() < .5 else (self.rng.uniform(W * .7, W), -S - 2)
            if not self._free(x, y):
                who = FRIENDS[self.i // (VISIT * self.fps) % len(FRIENDS)]
                speed = dict(hurry=2.9, friend=1.3).get(kind) or self.rng.choice((.8, 1.1, 1.6, 2.1))
                self.flock.append(dict(kind=kind, x=x, y=y, speed=speed, phase=int(self.rng.integers(32)), stuck=0, shoved=0, side=1, patience=int(self.rng.integers(20, 75)), around=0, who=cryptids.deal(THIN) if who == "cryptid" else who))
                return True
        return False

    def _step(self):
        """Everyone moves, those in front first. Nobody ever ends up on top of anybody."""
        self.i += 1
        for me in sorted(self.flock, key=lambda o: 2 * o["x"] - 1.5 * o["y"]):
            dx, dy = -2 * me["speed"], 1.5 * me["speed"]
            if me["shoved"]:                                # out of the way of one in a hurry
                me["shoved"] -= 1
                dx, dy = dx + 3.4 * me["side"], dy + 4.5 * me["side"]
            other = self._free(me["x"] + dx, me["y"] + dy, me)
            if other and me["shoved"] and other["kind"] != "hurry" and not other["shoved"]:
                other["shoved"], other["side"] = 6, me["side"]                     # and so on down the line
            if other and me["kind"] == "hurry" and other["kind"] != "hurry":
                across = 1.5 * (other["x"] - me["x"]) + 2 * (other["y"] - me["y"])
                other["shoved"], other["side"] = 9, 1 if across > 0 else -1
            if other and not me["around"]:
                me["stuck"] += 1
                if me["stuck"] > (2 if me["kind"] == "hurry" else me["patience"]):         # enough of this
                    me["around"] = 1 if other["y"] < me["y"] else -1               # under it, or past it on the left
                k = min(other["speed"], me["speed"])
                dx, dy = -2 * k, 1.5 * k
            elif other:
                dx, dy = (dx * .25, dy * 1.5) if me["around"] > 0 else (dx * 1.4, 0)
                if self._free(me["x"] + dx, me["y"] + dy, me):                      # not that way, then
                    me["around"] *= -1
                    dx, dy = (dx * .25, me["speed"] * 2) if me["around"] > 0 else (-2.8 * me["speed"], 0)
            else:
                me["stuck"] = max(me["stuck"] - 1, 0)
                if not me["stuck"]:
                    me["around"] = 0
            for part in (1, .5, .25):                       # as far as there's room for
                if not self._free(me["x"] + dx * part, me["y"] + dy * part, me):
                    me["x"] += dx * part
                    me["y"] += dy * part
                    break
        gone = [o for o in self.flock if o["x"] < -S - 4 or o["y"] > H + 4]
        self.flock = [o for o in self.flock if o not in gone]
        for kind, every in ("hurry", HURRY), ("friend", VISIT):
            if self.i % (every * self.fps) == 9 * self.fps:
                self._add(kind)
        while sum(o["kind"] in ("toast", "toaster") for o in self.flock) < 11:
            if not self._add("toast" if sum(o["kind"] == "toast" for o in self.flock) < 4 else "toaster"):
                break

    def frame(self, i):
        if i < self.i:
            self._begin()
        while self.i < i:
            self._step()
        f = np.zeros((H, W), bool)
        for o in self.flock:
            x, y, kind = round(o["x"]), round(o["y"]), o["kind"]
            if kind == "friend":
                self._friend(f, o["who"], x, y, i)
                continue
            beat = 1 if kind == "hurry" else FLAP_FRAMES    # flapping for all it's worth
            art.stamp(f, self.toast if kind == "toast" else self.wings[FLAP[(i + o["phase"]) // beat % len(FLAP)]], x, y)
        for o in self.flock:
            if o["kind"] == "friend" and o["who"] in SAYS and 40 < o["x"] < W - 170 and -10 < o["y"]:
                with pen(f) as d:
                    x, y = round(o["x"]) + 58, max(round(o["y"]) - 26, 4)
                    d.rounded_rectangle((x, y, x + 100, y + 34), 10, 1, 0); d.polygon([(x + 12, y + 33), (x - 8, y + 48), (x + 30, y + 33)], 1)
                    words(d, x + 50, y + 1, SAYS[o["who"]], font(24, "New York", "bold"), 0, .5)
        return f

    def _friend(self, f, who, x, y, i):
        bob = round(3 * np.sin(i * .25))
        if who == "alien":
            art.stamp(f, alien(i / self.fps), x + 2, y - 6 + bob)
        elif who in cryptids.WHO:                           # they notice you on the way
            art.stamp(f, tuple(p[-66:, 20:80] for p in (cryptids.look(who) if 190 < x < 290 else cryptids.flipped(cryptids.walk(who, i / self.fps)))), x + 2, y - 4)
        elif who == "mac":
            ink, mask = self.mac
            art.stamp(f, (ink, mask), x + (60 - ink.shape[1]) // 2, y + 26 - ink.shape[0] // 2 + bob)
        elif who == "burger":
            art.stamp(f, self.burger, x, y - 4 + bob)
        else:
            art.stamp(f, self.dogcow, x + 4, y + 8 + bob)
