"""Sounds: which one is for what, and the hours when there are none. A control panel, so it's only there when somebody opens it, or holds down the Mute button.

The right knob goes from one menu to the next, and a press opens it. In an open one, each sound plays as the knob gets to it, and another press picks it. Held, it closes the menu and leaves it as it was. After the last menu come Inside apps, on or off, and OK, which goes back to whatever was on before.
What was picked is kept with the show's other settings (prefs.py). sounds.py knows what it means."""
import art
import macui
import prefs
import sounds
from paint import pen, words
from screen import H, W, font

BOX = 8, 26, W - 17, H - 34                                 # the window
TOP, DEEP, LEFT, WIDE = 52, 42, 228, 262                    # the first row, how far it is to the next, and where the menus are


class Sounds:
    name, fps, frames, seconds = sounds.APP, 15, 15 * 90, 90
    asked, hands = True, 90
    box, title = BOX, "Sounds"

    def __init__(self, sample=False, when=None):
        self.desk = macui.desktop(("File", "Edit", "Control"), open=self.name)
        macui.window(self.desk, *BOX, self.title)
        self.cue, self.fresh = None, False                  # for the show: a sound to play now, and is there something new to keep?
        self.begin()

    def begin(self):
        self.at, self.to = 0, None                          # which menu the knob's on, or past the last one, Inside apps, and OK. And if a menu's open, where in it

    # -- the menus --------------------------------------------------------------

    def _menus(self):
        """[(what it's kept as, what's in it, what's picked, its box)]"""
        out = [(key, [sounds.NONE, *sounds.names()], sounds.chosen(key), (LEFT, TOP + k * DEEP, WIDE, 38)) for k, (key, _, _) in enumerate(sounds.EVENTS)]
        start, end = sounds.hours()
        y = TOP + len(sounds.EVENTS) * DEEP
        out.append(("from", [sounds.NEVER, *sounds.HOURS], start, (98, y, 150, 38)))
        if start != sounds.NEVER:
            out.append(("until", sounds.HOURS, end, (LEFT + WIDE - 150, y, 150, 38)))
        return out

    def frame(self, i):
        f, menus, big, small = self.desk.copy(), self._menus(), font(24), font(18, "New York")
        self.at = min(self.at, len(menus) + 1)
        inside, ok = (self.at == len(menus) + k for k in (0, 1))
        with pen(f) as d:
            for k, (_, name, _) in enumerate(sounds.EVENTS):
                d.text((22, TOP + k * DEEP + 4), name, 0, big)
            y = TOP + len(sounds.EVENTS) * DEEP
            d.text((22, y + 4), "Quiet", 0, big)
            if len(menus) > len(sounds.EVENTS) + 1:
                d.text((LEFT + 36, y + 4), "until", 0, big)
            for _, some, now, box in menus:
                macui.menu_shut(d, box, now)
            macui.check_box(d, 24, y + DEEP + 6, "", sounds.inside())
            d.text((48, y + DEEP - 3), "Inside apps", 0, big)
            if sounds.quiet():
                words(d, LEFT - 6, y + DEEP + 1, f"Quiet until {sounds.hours()[1]}", small, 0)
            macui.button(d, LEFT + WIDE - 88, y + DEEP + 3, 82, "OK", ok, ok)
        if inside:
            f[y + DEEP - 2:y + DEEP + 27, 18:LEFT - 12] ^= True
        if inside or ok:
            return f
        _, some, now, (x, y, w, h) = menus[self.at]
        if self.to is None:
            f[y:y + h, x:x + w] ^= True
        else:
            long = max(w - 10, 184)
            macui.menu_open(f, some, some.index(now) if now in some else 0, self.to, min(x + 5, LEFT + WIDE - 5 - long), y, long)
        return f

    # -- by hand ----------------------------------------------------------------

    def turned(self, way):
        menus = self._menus()
        if self.to is None:
            self.at = (self.at + way) % (len(menus) + 2)
            return
        key, some, _, _ = menus[self.at]
        self.to = min(max(self.to + way, 0), len(some) - 1)
        if some[0] == sounds.NONE:
            self.cue = some[self.to]

    def pressed(self):
        menus = self._menus()
        if self.at > len(menus):
            return "close"
        if self.at == len(menus):
            prefs.put(self.name, "inside", not sounds.inside())
            self.fresh = True
            return
        key, some, now, _ = menus[self.at]
        if self.to is None:
            self.to = some.index(now) if now in some else 0
            return
        prefs.put(self.name, key, some[self.to])
        self.to, self.fresh = None, True

    def held(self):
        self.to = None
