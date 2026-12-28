"""Getting from one scene to the next the way a Mac did: no fades.

Windows shrink to their icon and grow out of it, as flickering outlines. Everything
passes through the desktop, so any scene can follow any other.

A scene says how it opens with a few attributes:
  box      where its window is, or None if it hasn't got one
  title    its name, for dialogs. A full-screen scene needs one, to ask about quitting
  dialog   True: ask first, in a dialog with a Full Screen check box
  loading  (what it says, a picture): show a loading box first
  splash   a logo, as a function of seconds, so it can move: show that first
  intro    (a function of 0 to 1, seconds): a short film first, all over the screen
  enter    the effect for filling the screen
  curtain  a function of two pictures: every frame from one to the other. It opens with that and none of the above, and closes with it too
  straight True: none of all that, just the effect, over whatever was there
Without dialog, loading, splash or intro, a scene with a box stays in its window, and one without goes straight to full screen."""
import itertools

import numpy as np
from PIL import Image, ImageDraw
from screen import W, H, font
from scenes.gazette import wrap
import art
import macui

FLASH = 7                                                   # frames that a button is black for, when somebody clicks it: about what a Mac did
FPS = 30
SPLASH = 1.25                # seconds a logo shows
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


def _paint(f):
    im = Image.fromarray(f)
    d = ImageDraw.Draw(im)
    d.fontmode = "1"
    return im, d


def _with(f, pic, at):
    g = f.copy()
    art.stamp(g, pic, *at)
    return g


def _move(f, a, b, steps=16):
    """The arrow crossing a still picture, then resting a moment."""
    for n in range(1, steps + 6):
        yield _with(f, art.POINTER, macui.glide(a, b, n / steps))


def _icon(scene):
    """The icon a scene opens from. Screen savers have none of their own, so they use the disk."""
    return scene.name if scene.name in [i[0] for i in macui.ICONS] else "disk"


def _middle(w, h):
    return (W - w) // 2, (H - h) // 2 - 10, w, h


def _effect(name, a, b):
    for k in range(1, 16):
        yield effect(name, a, b, k / 15)


def dialog(home, title, start):
    """Ask, in a box with the talking face; the arrow checks Full Screen and clicks OK."""
    box = x, y, w, h = _middle(330, 136)
    check, ok, cancel = (x + 74, y + 58), (x + w - 84, y + h - 38), (x + w - 172, y + h - 38)

    def look(on=False, pressed=False):
        im, d = _paint(home)
        macui.alert(d, w, h, x, y)
        d.text((x + 74, y + 18), title, 0, font(24))
        macui.check_box(d, *check, "Full Screen", on)
        macui.button(d, *cancel, 62, "Cancel", default=False)
        macui.button(d, *ok, 62, "OK", pressed=pressed)
        f = np.array(im)
        art.stamp(f, art.original("note"), x + 24, y + 22)
        return f
    yield from zoom(home, start, box)
    at, tick, press = (start[0] + 16, start[1] + 16), (check[0] + 5, check[1] + 5), (ok[0] + 34, ok[1] + 10)
    yield from [_with(look(), art.POINTER, at)] * 12
    yield from _move(look(), at, tick)
    yield from [_with(look(True), art.POINTER, tick)] * 10
    yield from _move(look(True), tick, press)
    yield from [_with(look(True, True), art.POINTER, press)] * 6
    yield from [home] * 2


def sorry(was, words, seconds=4):
    """The bomb, over whatever's there, to say why something can't be shown. Then Resume gets clicked. Send it True when somebody does that."""
    x, y, w, h = box = _middle(400, 128)

    def look(pressed):
        im, d = _paint(was)
        macui.alert(d, w, h, x, y)
        lines = wrap(d, words, font(12), w - 100, 3)
        for n, line in enumerate(lines):
            d.text((x + 72, y + 20 + n * 17), line, 0, font(12))
        macui.button(d, x + w - 180, y + h - 38, 70, "Restart", default=False)
        macui.button(d, x + w - 92, y + h - 38, 70, "Resume", pressed=pressed)
        f = np.array(im)
        art.stamp(f, art.bomb(), x + 22, y + 20)
        return f
    yield from _until_pressed(look, box, seconds)


def nothing(was, words, pic, seconds=4):
    """A box over whatever's there, for an app that's empty: a picture, a few large words and OK, which gets clicked. Send it True when somebody does that."""
    (ph, pw), f = pic[0].shape, font(36, "New York")
    long = int(f.getlength(words))
    x, y, w, h = box = _middle(pw + long + 72, max(ph + 40, 140))

    def look(pressed):
        im, d = _paint(was)
        macui.alert(d, w, h, x, y)
        d.text((x + pw + 46, y + (h - 38 - f.line) // 2), words, 0, f)
        macui.button(d, x + w - 92, y + h - 38, 70, "OK", pressed=pressed)
        g = np.array(im)
        art.stamp(g, pic, x + 24, y + (h - ph) // 2)
        return g
    yield from _until_pressed(look, box, seconds)


def _until_pressed(look, box, seconds):
    """A box with a button at the lower right, until somebody clicks, or else the arrow does. look(pressed) draws it."""
    x, y, w, h = box
    ok, still = (x + w - 57, y + h - 28), look(False)
    for f in itertools.chain([still] * round((seconds - 1) * FPS), _move(still, (x + w // 2, y + h + 40), ok)):
        if (yield f):
            yield from [look(True)] * FLASH
            return
    yield from [_with(look(True), art.POINTER, ok)] * 5


def quitting(was, title):
    """Command-Q: a box pops up over whatever's there, and Quit gets clicked almost at once."""
    words = f"Quit {title}?"
    w = max(300, int(font(12).getlength(words)) + 110)
    x, y, w, h = _middle(w, 104)

    def look(pressed):
        im, d = _paint(was)
        macui.alert(d, w, h, x, y)
        d.text((x + 74, y + 26), words, 0, font(12))
        macui.button(d, x + w - 172, y + h - 38, 62, "Cancel", default=False)
        macui.button(d, x + w - 84, y + h - 38, 62, "Quit", pressed=pressed)
        f = np.array(im)
        art.stamp(f, art.original("question"), x + 24, y + 20)
        return f
    yield from [look(False)] * 24
    yield from [look(True)] * 5


def _progress(f, bar, done):
    """The bar (its rectangle's corners), filled in up to done, 0 to 1."""
    x0, y0, x1, y1 = bar
    gy, gx = np.mgrid[y0 + 2:y1 - 1, x0 + 2:x1 - 1]
    f[y0 + 2:y1 - 1, x0 + 2:x1 - 1] = (gx - x0 - 2 >= (x1 - x0 - 3) * done) & ((gx + 2 * gy) % 4 != 0)


def splash(home, logo, start, seconds=SPLASH):
    """A program showing off its logo, which can move, while it loads."""
    ph, pw = logo(0)[0].shape
    box = x, y, w, h = (W - pw - 12) // 2, (H - ph - 40) // 2, pw + 12, ph + 40
    im, d = _paint(home)
    macui.alert(d, w, h, x, y)
    still = np.array(im)
    yield from zoom(home, start, box)
    for i in range(round(seconds * FPS)):
        f = still.copy()
        art.stamp(f, logo(i / FPS), x + 6, y + 20)
        yield f


def loading(home, words, picture, start):
    """A box with a picture, a bar that fills in fits and starts, and the wristwatch."""
    box = x, y, w, h = _middle(330, 112)
    ph, pw = picture[0].shape
    im, d = _paint(home)
    macui.alert(d, w, h, x, y)
    d.text((x + 100, y + 28), words, 0, font(12))
    bar = x + 100, y + 56, x + w - 26, y + 69
    d.rectangle(bar, 1, 0)
    still = np.array(im)
    art.stamp(still, picture, x + 52 - pw // 2, y + (h - ph) // 2)
    yield from zoom(home, start, box)
    n = 60
    for i in range(n + 6):
        f = still.copy()
        done = np.interp(i / n, (0, .15, .4, .45, .7, .9, 1), (0, .2, .28, .6, .66, .93, 1))    # disks were like that
        _progress(f, bar, done)
        art.stamp(f, art.original("watch"), x + w - 42, y + 26)
        yield f


def _folder(name, shut):
    """A folder's window, opening or shutting."""
    small, big, bare = macui.icon_box(name), macui.folder_box(name), macui.desktop()
    if shut:
        yield from zoom(bare, big, small, 7)
        return
    picked = macui.desktop(picked=name)
    for f in (picked, bare, picked):
        yield from [_with(f, art.POINTER, (small[0] + 16, small[1] + 16))] * 3
    yield from zoom(bare, small, big, 7)
    yield from [macui.desktop(folder=name)] * 8


def opening(new, now, inside=False):
    """From the desktop to a scene, whose first picture is now. inside: its folder is open already."""
    if getattr(new, "straight", False):
        yield from _effect(new.enter, macui.desktop(), now)
        return
    name = _icon(new)
    folder = macui.folder_of(name)
    if folder and not inside:
        yield from _folder(folder, False)
    start, home = macui.icon_box(name), macui.desktop(open=name)
    picked, plain = macui.desktop(picked=name), macui.desktop(folder=folder)
    ask, load, logo, film = (getattr(new, a, None) for a in ("dialog", "loading", "splash", "intro"))
    at = start[0] + 16, start[1] + 16
    for f in (picked, plain, picked):                      # double-click
        yield from [_with(f, art.POINTER, at) if ask else f] * 3
    if getattr(new, "curtain", None):
        yield from type(new).curtain(home, now)
        return
    if ask:
        yield from dialog(home, new.title, start)
    elif film:
        shots, long = film
        n = round(long * FPS)
        for i in range(n):
            home = shots(i / (n - 1))
            yield home
    elif logo:
        yield from splash(home, logo, start, getattr(new, "splash_for", SPLASH))
    elif load:
        yield from loading(home, *load, start)
    elif new.box:
        yield from zoom(home, start, new.box)
    if not new.box:
        yield from _effect(new.enter, home, now)


def closing(old, was, inside=False):
    """From a scene, last seen as was, to the desktop. inside: leave its folder open."""
    folder = macui.folder_of(_icon(old))
    yield from _closing(old, was, macui.desktop(folder=folder))
    if folder and not inside:
        yield from _folder(folder, True)


def _closing(old, was, home):
    if getattr(old, "curtain", None):
        yield from type(old).curtain(was, home)
        return
    if not old.box:
        yield from quitting(was, old.title)
        yield from zoom(home, (0, 0, W, H), macui.icon_box(_icon(old)))
        return
    x, y, w, h = old.box
    f = was.copy()
    f[y + 5:y + 14, x + 10:x + 19] ^= True                 # the close box, clicked
    yield from [f] * 4
    yield from zoom(home, old.box, macui.icon_box(old.name))


def change(old, was, new, now):
    """Every frame between two scenes. was and now are pictures of old and new."""
    if getattr(new, "straight", False):
        yield from _effect(new.enter, was, now)
        return
    folder = macui.folder_of(_icon(old))
    inside = folder is not None and folder == macui.folder_of(_icon(new))
    yield from closing(old, was, inside)
    yield from [macui.desktop(folder=folder if inside else None)] * 10
    yield from opening(new, now, inside)
