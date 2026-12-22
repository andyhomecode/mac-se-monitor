"""Getting from one scene to the next the way a Mac did: no fades.

Windows shrink to their icon and grow out of it, as flickering outlines.
Full-screen scenes come and go with HyperCard-style effects. Everything passes
through the desktop, so any scene can follow any other."""
import numpy as np
from screen import W, H
import macui

FPS = 30
STEPS, TRAIL = 11, 4         # how long a zoom takes, and how many outlines show at once
_y, _x = np.mgrid[0:H, 0:W]
# Each is a number from 0 to 1 per pixel: when that pixel changes from old to new.
EFFECTS = {
    "iris": np.maximum(abs(_x - W / 2) / (W / 2), abs(_y - H / 2) / (H / 2)),
    "barn door": abs(_x - W / 2) / (W / 2),
    "wipe": _x / W,
    "venetian blinds": _y % 38 / 38,
    "checkerboard": (_x % 64 / 64 + (_x // 64 + _y // 57) % 2) / 2,
}


def effect(name, a, b, k):
    return np.where(EFFECTS[name] < k, b, a)


def outline(f, x, y, w, h, lit):
    """A rectangle in black and white side by side, so it shows on gray, black or white.
    Swapping the two on each step makes it flicker."""
    for inset, ink in ((0, lit), (1, not lit)):
        x0, y0 = max(int(x) + inset, 0), max(int(y) + inset, 0)
        x1, y1 = min(int(x + w), W) - 1 - inset, min(int(y + h), H) - 1 - inset
        if x1 > x0 and y1 > y0:
            f[y0, x0:x1 + 1] = f[y1, x0:x1 + 1] = f[y0:y1 + 1, x0] = f[y0:y1 + 1, x1] = ink


def zoom(f, a, b, steps=STEPS):
    """Outlines racing from rectangle a to rectangle b over a still picture."""
    a, b = np.array(a, float), np.array(b, float)
    grow = 1.35 if b[2] > a[2] else 1 / 1.35              # quicker the bigger they are
    at = lambda n: a + (b - a) * (grow ** n - 1) / (grow ** steps - 1)
    for n in range(steps + TRAIL):
        g = f.copy()
        for m in range(max(n - TRAIL + 1, 0), min(n, steps) + 1):
            outline(g, *at(m), (n + m) % 2 == 0)
        yield g


def change(old, was, new, now):
    """Every frame between two scenes. was and now are pictures of old and new."""
    home = macui.desktop()
    if old.box:
        x, y, w, h = old.box
        f = was.copy()
        f[y + 5:y + 14, x + 10:x + 19] ^= True             # the close box, clicked
        yield from [f] * 4
        yield from zoom(home, old.box, macui.icon_box(old.name))
    else:
        for k in range(1, 16):
            yield effect(old.leave, was, home, k / 15)
    yield from [home] * 10
    if new.box:
        picked = macui.desktop(picked=new.name)
        for f in (picked, home, picked):                   # double-click
            yield from [f] * 3
        yield from zoom(macui.desktop(open=new.name), macui.icon_box(new.name), new.box)
    else:
        for k in range(1, 16):
            yield effect(new.enter, home, now, k / 15)
