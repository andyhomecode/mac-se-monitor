"""Bits of the 1984 Mac, shared by the scenes. Drawn from scratch to its proportions."""
import numpy as np
from PIL import Image, ImageDraw
from screen import W, H, bits, canvas, font
import art
import icons

# The icons, in columns from the right. The first word is the scene each one opens.
COLUMNS = [[("disk", art.original("floppy"), "Macintosh SE"), ("gazette", art.NEWS, "News"), ("notice", art.as_icon(art.macpaint_document()), "Notice Board"),
            ("stereo", icons.TAPE, "Stereo"), ("countdown", icons.TREE, "Countdown"), ("trash", art.original("trash"), "Trash")]]
# The rest are in folders, which make the other columns, in the same order. Each opens a window of icons. In the list of apps, 12 fit.
FOLDERS = {
    "Weather": [("weather", icons.WEATHER, "Local 8s"), ("comfort", icons.CHAIR, "Comfort"), ("radar", art.RADAR, "Radar"), ("alert", icons.ALERT, "Alerts"),
                ("hurricanes", icons.HURRICANE, "Hurricanes"), ("aurora", icons.AURORA, "Aurora"), ("air", icons.CANARY, "Air Quality")],
    "New York": [("departures", icons.MTA, "MTA"), ("citibike", icons.BIKE, "Citi Bike"), ("streets", icons.BARRICADE, "Streets"),
                 ("oem", icons.SIREN, "OEM"), ("corner", icons.NO_TURN, "Clinton & Grand"), ("around", icons.POSTER, "Events"), ("trailways", icons.COACH, "Trailways")],
    "Only in NY": [("tower", icons.TOWER, "Empire"), ("complaints", icons.PHONE, "311"), ("inspections", icons.DETECTIVE, "Inspector"), ("lifts", icons.LIFT, "Elevators"),
                         ("rats", icons.RAT, "Rat Patrol"), ("harbor", icons.PERISCOPE, "Harbor"), ("power", icons.BULB, "Power")],
    "Data": [("stocks", art.CHART, "Stocks"), ("inflation", icons.BURGER, "Inflation"), ("debt", icons.DOLLAR, "Debt"), ("yen", icons.YEN, "Yen"),
             ("gas", icons.PUMP, "Gas"), ("bitcoin", icons.COIN, "Bitcoin"), ("sports", icons.BALL, "Sports")],
    "Reading": [("news", art.as_icon(art.kermit()), "Modem"), ("oldpaper", icons.PRESS, "Old News"), ("oddnews", icons.TABLOID, "Odd News"), ("wikipedia", icons.CARDS, "Wikipedia"),
                ("word", icons.BOOK, "Word"), ("scotus", icons.GAVEL, "Supreme Court"), ("philosophy", icons.TEMPLE, "Philosophy"), ("museum", icons.FRAME, "Museum"), ("calendar", icons.CALENDAR, "Calendar")],
    "Space": [("moon", art.MOON, "Moon"), ("planetarium", icons.PLANETARIUM, "Planetarium"), ("iss", icons.STATION, "ISS"), ("astronauts", icons.HELMET, "Astronauts"),
              ("launch", icons.ROCKET, "Launch"), ("dsn", icons.DISH, "Deep Space"), ("asteroids", icons.SHIP, "Asteroids")],
    "Earth": [("quakes", icons.QUAKE, "Quakes"), ("volcanoes", icons.VOLCANO, "Volcanoes"), ("sea", icons.WAVES, "The Sea"), ("iceberg", icons.ICEBERG, "Iceberg"), ("wildfires", icons.SMOKEY, "Wildfires"), ("well", icons.WELL, "New Paltz")],
    "Control Room": [("warroom", icons.EAGLE, "War Room"), ("atc", icons.ANTENNA, "ATC"), ("tracker", icons.GLOBETROT, "Flight Tracker"), ("plane", art.JET, "Airport"), ("apocalypse", art.bomb(), "Early Warning")],
    "Woo Woo": [("horoscope", icons.STARS, "Horoscope"), ("chart", icons.WHEEL, "Star Chart"), ("magic8", icons.EIGHT, "Magic 8"), ("lookup", icons.BINOCULARS, "Look Up"), ("thoughts", icons.THOUGHT, "Deep Thoughts"), ("quest", icons.RING, "Middle-earth"), ("lottery", icons.BALLS, "Lottery"),
                ("casino", icons.DICE, "Casino"), ("etch", icons.ETCH, "Etch A Mac"), ("arithmetic", icons.OWL, "Arithmetic")],
    "Japan": [("japan", icons.FUJI, "Tokyo"), ("numbers", icons.NUMBERS, "Numbers"), ("hiragana", icons.HIRAGANA, "Hiragana"), ("vocabulary", icons.VOCABULARY, "Vocabulary"),
              ("sayit", icons.SAY_IT, "Say It"), ("phrases", icons.PHRASES, "Phrases")],
    "Screen Savers": [("toasters", icons.TOASTER, "Flying Toasters"), ("nightlights", icons.CITY, "Night Lights"), ("mirrorlines", icons.MIRROR, "Mirror Lines"),
                      ("happymac", art.original("mac"), "Happy Mac"), ("wiremaze", icons.MAZE, "Wire Maze"), ("life", icons.GLIDER, "Game of Life"), ("fractals", icons.TRIANGLES, "Fractals"),
                      ("lightspeed", icons.WARP, "Light Speed"), ("grandfinale", art.as_icon(art.cairo("u")), "Grand Finale")]}
_on_desktop = [(name, art.original("folder"), name) for name in FOLDERS]
COLUMNS += [_on_desktop[k:k + 6] for k in range(0, len(_on_desktop), 6)]
ICONS = [i for column in [*COLUMNS, *FOLDERS.values()] for i in column]
ICON_X, COLUMN_W = 456, 88                                   # the first column's centre line, and the step left
FOLDER_BOX = 5, 44, 240, 156                               # a folder's window, with two rows in it
MENU_H, TITLE_H, INFO_H, SCROLL_H = 20, 19, 18, 16


def title_bar(d, x, y, w, title):
    """White bar, six pinstripes, close box, title in a gap in the middle."""
    d.rectangle((x, y, x + w - 1, y + TITLE_H - 1), 1, 0)
    for i in range(6):
        d.line((x + 2, y + 4 + i * 2, x + w - 3, y + 4 + i * 2), 0)
    d.rectangle((x + 8, y + 3, x + 20, y + 15), 1)
    d.rectangle((x + 9, y + 4, x + 19, y + 14), 1, 0)
    zx, zy, zw, zh = zoom_box((x, y, w, 0))
    d.rectangle((zx - 1, zy - 1, zx + zw, zy + zh), 1)
    d.rectangle((zx, zy, zx + zw - 1, zy + zh - 1), 1, 0)
    d.rectangle((zx, zy, zx + 6, zy + 6), 1, 0)
    tw = int(d.textlength(title, font(12)))
    tx = x + (w - tw) // 2
    d.rectangle((tx - 7, y + 3, tx + tw + 6, y + 15), 1)
    d.text((tx, y + 3), title, 0, font(12))


def zoom_box(box):
    """Where a window's zoom box is: the square in its top right corner that makes it bigger."""
    x, y, w, _ = box
    return x + w - 20, y + 4, 11, 11


def scroll_bar(d, x, y, w, where):
    """Horizontal scroll bar with the thumb at 0..1."""
    s = SCROLL_H
    d.rectangle((x, y, x + w - 1, y + s - 1), 1, 0)
    for yy in range(y + 1, y + s - 1):                       # light gray track
        for xx in range(x + s, x + w - s):
            if (xx + 2 * (yy % 2)) % 4 == 0:
                d.point((xx, yy), 0)
    for bx, way in ((x, 1), (x + w - s, -1)):
        d.rectangle((bx, y, bx + s - 1, y + s - 1), 1, 0)
        tip, back = (bx + 4, bx + 8) if way > 0 else (bx + 11, bx + 7)
        d.polygon([(tip, y + 7), (back, y + 3), (back, y + 5), (back + 3 * way, y + 5),
                   (back + 3 * way, y + 9), (back, y + 9), (back, y + 11)], 1, 0)
    tx = x + s + round(where * (w - 3 * s))
    d.rectangle((tx, y, tx + s - 1, y + s - 1), 1, 0)


def scroll_bar_down(f, x, y, h, where):
    """A vertical one: the horizontal one, tipped over."""
    im, d = canvas()
    scroll_bar(d, 0, 0, h, where)
    f[y:y + h, x:x + SCROLL_H] = bits(im)[:SCROLL_H, :h].T


def label(name):
    """What the desktop calls a scene, or None if it isn't there."""
    return next((words for n, _, words in ICONS if n == name), None)


def _icons():
    return {n: pic for n, pic, _ in ICONS}


def _gray(tile):
    """As in a menu: something there's no use picking."""
    tile |= np.indices(tile.shape).sum(0) % 2 == 0


TAB_X, TAB_LEAST = 6, 22                                     # where the front tab starts, and the least of one that shows, if there's room


def _stack(names, first, w):
    """Where each tab is with that one in front: {which: (its left side, how much of it shows, how tall it is, how large its name is)}. The rest are
    behind it, each further back than the last, and showing less of itself."""
    big, small = font(24), font(12)
    front, n = int(big.getlength(names[first])) + 26, len(names)
    out, x = {first: (TAB_X, front, 31, 1.)}, TAB_X + front + 3
    behind = [(first + k) % n for k in range(1, n)]
    whole = [int(small.getlength(names[i])) + 13 for i in behind]
    show = [min(TAB_LEAST, (w - 6 - x) // max(n - 1, 1), a) for a in whole]
    spare = w - 6 - x - sum(show)
    while spare > 0 and show != whole:                      # the nearer ones get more of what's left, until they're all there
        share = [.85 ** k * (a < b) for k, (a, b) in enumerate(zip(show, whole))]
        more = [min(int(np.ceil(spare * q / sum(share))), b - a) for q, a, b in zip(share, show, whole)]
        for k, m in enumerate(more):
            m = min(m, spare)
            show[k] += m
            spare -= m
    for k, (i, wide) in enumerate(zip(behind, show)):
        out[i] = x, wide, max(24 - k // 2, 19), .5
        x += wide
    return out


def _tabs(names, folder, slid, w, h):
    """The strip of tabs, on gray: the folder that's open in front, on the left, and the ones after it behind, small, with the starts of their names.

    slid: as in chooser(). On the way to the next one, the front tab goes out to the left and comes back as the last. The other way, the last one does that."""
    im = Image.fromarray(np.indices((h, w)).sum(0) % 2 == 0)
    d = ImageDraw.Draw(im)
    big, n = font(24), len(names)
    new = _stack(names, folder, w)
    tabs = [(k, new[(folder + k) % n], (folder + k) % n) for k in range(n)]                    # (how far back, where, which)
    if slid and n > 1:
        far, way = abs(slid), 1 if slid > 0 else -1
        old, gone = _stack(names, (folder - way) % n, w), (folder - way) % n if way > 0 else folder
        there, back = (new, old) if way > 0 else (old, new)                       # with the one that goes round at the back, and in front
        x, wide, tall, size = back[gone]
        out = 1 - far if way > 0 else far                   # how far out to the left it is
        mix = lambda a, b: tuple(p + (q - p) * far for p, q in zip(a, b))
        tabs = [((i - folder) % n + (far if way > 0 else 0), mix(new[i], old[i]), i) for i in new if i != gone]
        last = there[gone]
        tabs += [(-1, (x - (x + wide + 8) * out, wide, tall, size), gone), (n + 1, (last[0] + (w - last[0]) * (1 - out), *last[1:]), gone)]
    for _, (x, wide, tall, size), i in sorted(tabs, reverse=True):
        x, right, top, lean = round(x), round(x + wide), h - round(tall), round(8 * size - 2)           # how far its side leans out
        d.polygon([(x - 14, h), (x - 14, top), (right - 3, top), (right, top + 2), (right + lean, h)] if x > TAB_X else
                  [(x - 6, h), (x, top + 2), (x + 3, top), (right - 3, top), (right, top + 2), (right + lean, h)], 1, 0)
        words, room = names[i], (wide - round(20 * size - 2)) / size
        while words and big.getlength(words) > room + 2:    # as much of its name as shows
            words = words[:-1]
        words = words.rstrip()
        if words:
            ink = Image.new("1", (int(big.getlength(words)) + 2, 30), 0)
            q = ImageDraw.Draw(ink)
            q.fontmode = "1"
            q.text((0, 0), words, 1, big)
            ink = ink.resize((max(round(ink.width * size), 1), round(30 * size)), Image.NEAREST)
            im.paste(0, (x + round(12 * size), max(top + 2, h - round(30 * size) - (size < 1) * 2)), ink)
    return np.array(im)


def chooser(f, groups, folder, at, dim=(), slid=0, hidden=(), up=0):
    """A copy of a frame with a window to pick an app from. The left knob goes from folder to folder, and the right one through every app, a folder at a time, each under its tab.

    groups: [(folder, [(scene, what it's called)])]. folder: which of those. at: which app in it, which is the black one.
    dim: scenes with nothing to show. slid: how much of a page, -1 to 1, the last turn still has to go. hidden: scenes that never come on by themselves.
    up: how far the two tabs that say which knob does what are up, 0 to 1."""
    f = f.copy()
    x, y, w, h = 4, 7, 502, 326
    tabs, cx = y + TITLE_H + 34, x + w // 2
    window(f, x, y, w, h, "Applications")
    pictures, small, big = _icons(), font(12), font(24)
    f[y + TITLE_H:tabs, x + 1:x + w - 1] = _tabs([name for name, _ in groups], folder, slid, w - 2, tabs - y - TITLE_H)

    def page(n):
        """A folder's icons, four to a row, as large as they were drawn times two."""
        apps = groups[n][1][:12]
        g = np.ones((240, w - 2), bool)
        rows = (len(apps) + 3) // 4
        for k, (name, words) in enumerate(apps):
            tx, ty = 2 + k % 4 * 125, (240 - rows * 80) // 2 + k // 4 * 80
            art.stamp(g, art.bigger(pictures.get(name, art.original("floppy"))), tx + 30, ty)
            im = Image.fromarray(g)
            d = ImageDraw.Draw(im)
            d.fontmode = "1"
            d.text((tx + 62 - int(d.textlength(words, small)) // 2, ty + 65), words, 0, small)
            g = np.array(im)
            tile = g[ty:ty + 80, tx:tx + 124]
            if name in dim:
                _gray(tile)
            if n == folder and k == at:
                tile ^= True
                tile[[0, 0, -1, -1], [0, -1, 0, -1]] = True
        return g
    row = page(folder)
    if slid and len(groups) > 1:                            # the old page goes out as this one comes in
        gone, wide = round(slid * (w - 2)), w - 2
        other = page((folder - (1 if slid > 0 else -1)) % len(groups))
        both = np.hstack([other, row] if slid > 0 else [row, other])
        start = wide - gone if slid > 0 else -gone
        row = both[:, start:start + wide]
    f[tabs + 2:tabs + 242, x + 1:x + w - 1] = row
    im = Image.fromarray(f)
    d = ImageDraw.Draw(im)
    d.fontmode = "1"
    d.line((x, tabs, x + w - 1, tabs), 0, 2)
    if not slid:                                            # it's open
        d.line((x + 1 + TAB_X - 5, tabs, x + 1 + TAB_X + int(big.getlength(groups[folder][0])) + 26 + 5, tabs), 1, 2)
    name, words = groups[folder][1][at]
    words += " (hidden)" * (name in hidden)
    d.text((cx - int(d.textlength(words, big)) // 2, y + h - 30), words, 0, big)
    f[:] = np.asarray(im)
    if up > 0:
        _hump(f, 14, art.original("folder"), up)
        _hump(f, W - 14 - HUMP, art.original("application"), up)
    return f


HUMP = 56                                                   # how wide a tab at the bottom is


def _hump(f, x, pic, up):
    """A folder's tab that comes up from the bottom of the screen, on a knob's own side, with a picture of what that knob goes through. up: how far it's up, 0 to 1."""
    ink, mask = pic
    rows, columns = np.flatnonzero(mask.any(1)), np.flatnonzero(mask.any(0))
    ink, mask = (p[rows[0]:rows[-1] + 1, columns[0]:columns[-1] + 1] for p in (ink, mask))
    top = H - round(up * 38)
    im = Image.fromarray(f)
    d = ImageDraw.Draw(im)
    edge = [(x, H + 40), (x + 5, top + 5), (x + 10, top), (x + HUMP - 11, top), (x + HUMP - 6, top + 5), (x + HUMP - 1, H + 40)]
    d.polygon(edge, 1)
    d.line(edge, 0, 2)
    f[:] = np.asarray(im)
    tall, wide = mask.shape
    y, x = top + 3 + (34 - tall) // 2, x + (HUMP - wide) // 2
    seen = max(min(tall, H - y), 0)                         # the rest is still below the edge
    part = f[y:y + seen, x:x + wide]
    part[mask[:seen]] = ink[:seen][mask[:seen]]


MANY = 7                                                    # rows of apps that fit in a list


def pick_list(f, title, apps, at, dim=()):
    """A copy of a frame with a list over it: a few apps, one to a line, with the picked one black. apps: [(scene, what it's called)]."""
    f, pictures, big, deep = f.copy(), _icons(), font(24), 40
    w = max(int(max(big.getlength(words) for _, words in apps)) + 84, 260)
    first = min(max(at - MANY // 2, 0), max(len(apps) - MANY, 0))
    many = min(len(apps), MANY)
    h = TITLE_H + 4 + many * deep
    x, y = (W - w) // 2, (H - h) // 2
    window(f, x, y, w, h, title)
    for k, (name, words) in enumerate(apps[first:first + many]):
        top = y + TITLE_H + 1 + k * deep
        art.stamp(f, pictures.get(name, art.original("floppy")), x + 14, top + 4)
        im = Image.fromarray(f)
        d = ImageDraw.Draw(im)
        d.fontmode = "1"
        d.text((x + 60, top + 5), words, 0, big)
        _more_rows(d, x + w - 20, top + deep // 2, k == 0 and first > 0, k == many - 1 and first + many < len(apps))
        f[:] = np.asarray(im)
        row = f[top:top + deep, x + 2:x + w - 2]
        if name in dim:
            _gray(row)
        if first + k == at:
            row ^= True
    return f


def _more_rows(d, x, y, up, down):
    """The little triangles a long menu has at its top or bottom, for what doesn't fit."""
    if up:
        d.polygon([(x - 6, y + 3), (x + 6, y + 3), (x, y - 3)], 0)
    if down:
        d.polygon([(x - 6, y - 3), (x + 6, y - 3), (x, y + 3)], 0)


OPTIONS = "pin", "place", "hide", "time", "done"             # what's in the options box, from top to bottom
BOX = 34, 20, 444, 302                                      # where it is
NOTCHES = 112, 256, 400                                     # the slider's three places


def _nth(n):
    return f"{n}{'th' if n % 100 in (11, 12, 13) else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def _slider(d, ry, time, about):
    """The slider of an options box, at Short, Medium or Long, and what that means."""
    for k, (cx, words) in enumerate(zip(NOTCHES, ("Short", "Medium", "Long"))):
        d.text((cx - int(font(24).getlength(words)) // 2, ry + 2), words, 0, font(24))
        d.line((cx, ry + 34, cx, ry + 40), 0)               # a notch
    left, right = NOTCHES[0], NOTCHES[2]
    top = ry + 43                                           # the Control Panel's own volume control, lying down
    d.rounded_rectangle((left - 14, top, right + 14, top + 12), 6, 1, 0)
    d.rounded_rectangle((left - 12, top + 2, right + 12, top + 10), 4, 1, 0)
    for px in range(left - 10, right + 11):
        for py in range(top + 3, top + 10):
            if (px + py) % 2:
                d.point((px, py), 0)
    kx = NOTCHES[time]
    d.rounded_rectangle((kx - 5, top - 5, kx + 5, top + 17), 2, 1, 0)
    d.line((kx - 3, top - 4, kx - 3, top + 16), 0); d.line((kx + 3, top - 4, kx + 3, top + 16), 0)
    d.text((NOTCHES[1] - int(font(18, "New York").getlength(about)) // 2, ry + 72), about, 0, font(18, "New York"))


def _hare_and_tortoise(f, ry):
    for (ink, mask), cx in ((art.bigger(art.RABBIT, 3), NOTCHES[0]), (art.bigger(art.TORTOISE, 3), NOTCHES[2])):
        art.stamp(f, (ink, mask), cx - ink.shape[1] // 2, ry + 100 - ink.shape[0])


def options(f, name, title, pins, hidden, time, at, held=None, to=0, can=OPTIONS, about=""):
    """A copy of a frame with the box over it that says how the show treats an app.

    pins: [(scene, what it's called)] for everything pinned, in order. time: 0 to 2, how long it's on. at: which of OPTIONS the knob is on.
    held: the one it's changing instead of moving on. "place" has its menu open, with this app at `to`. can: the ones there are for this app.
    about: how many seconds that is, in words."""
    f = f.copy()
    x, y, w, h = BOX
    big, small = font(24), font(18, "New York")
    im = Image.fromarray(f)
    d = ImageDraw.Draw(im)
    d.fontmode = "1"
    alert(d, w, h, x, y)
    d.text((x + 64, y + 14), title, 0, big)
    d.line((x + 14, y + 52, x + w - 15, y + 52), 0)
    place = next((k for k, (n, _) in enumerate(pins) if n == name), None)
    rows = {"pin": (x + 10, y + 58, 150, 38), "place": (x + 268, y + 58, 158, 38), "hide": (x + 10, y + 98, 150, 38), "time": (x + 10, y + 142, w - 20, 104)}

    def check(what, words, on):                             # the box is as small as it always was; its name is for the couch
        rx, ry, _, rh = rows[what]
        check_box(d, rx + 10, ry + 13, "", on)
        d.text((rx + 32, ry + 4), words, 0, big)
    check("pin", "Pin", place is not None)
    check("hide", "Hide", hidden)
    rx, ry, rw, rh = rows["place"]                          # a pop-up menu, shut
    d.rectangle((rx + 8, ry + 5, rx + rw - 9, ry + rh - 6), 1, 0)
    d.line((rx + 11, ry + rh - 5, rx + rw - 8, ry + rh - 5, rx + rw - 8, ry + 8), 0)
    d.text((rx + 18, ry + 4), _nth(place + 1) if place is not None else "", 0, big)
    d.polygon([(rx + rw - 32, ry + 16), (rx + rw - 18, ry + 16), (rx + rw - 25, ry + 23)], 0)

    _slider(d, rows["time"][1], time, about)
    f[:] = np.asarray(im)
    icon = _icons().get(name, art.original("floppy"))
    art.stamp(f, icon, x + 18, y + 13)
    _hare_and_tortoise(f, rows["time"][1])

    for what in OPTIONS[:-1]:                               # what there's no use picking is gray, and what the knob is on is black
        rx, ry, rw, rh = rows[what]
        part = f[ry:ry + rh, rx:rx + rw]
        if what not in can:
            part |= np.indices(part.shape).sum(0) % 2 == 0
        elif what == OPTIONS[at] and held != what:
            part ^= True
        elif what == OPTIONS[at]:                           # the knob's moving it: a frame round it
            part[:2] = part[-2:] = part[:, :2] = part[:, -2:] = False
    im = Image.fromarray(f)
    d = ImageDraw.Draw(im)
    d.fontmode = "1"
    button(d, x + w // 2 - 40, y + h - 38, 80, "Done", True, OPTIONS[at] == "done")
    f[:] = np.asarray(im)
    return _places(f, name, pins, place, to) if held == "place" else f


def _places(f, name, pins, was, to):
    """The menu of places, open: everything that's pinned, in the order it would be with this one here. The check mark is where it's been."""
    deep, big, most = 30, font(24), 9
    order = [p for p in pins if p[0] != name]
    order.insert(to, pins[was])
    first = min(max(to - most // 2, 0), max(len(order) - most, 0))
    some = order[first:first + most]
    w = min(max(int(max(big.getlength(words) for _, words in order)) + 104, 200), 420)
    h = len(some) * deep + 4
    x = BOX[0] + BOX[2] - 24 - w
    y = min(max(BOX[1] + 62 - (to - first) * deep, 8), H - h - 8)
    im = Image.fromarray(f)
    d = ImageDraw.Draw(im)
    d.fontmode = "1"
    d.rectangle((x, y, x + w - 1, y + h - 1), 1, 0)
    d.line((x + 3, y + h, x + w, y + h, x + w, y + 3), 0)
    for k, (_, words) in enumerate(some, first):
        top = y + 2 + (k - first) * deep
        if k == was:
            d.line((x + 9, top + 15, x + 13, top + 20, x + 21, top + 8), 0, 2)
        d.text((x + 58 - int(big.getlength(str(k + 1))), top), str(k + 1), 0, big)
        d.text((x + 72, top), words, 0, big)
        _more_rows(d, x + w - 14, top + 15, k == first and first > 0, k == first + most - 1 and k + 1 < len(order))
    f = np.array(im)
    row = y + 2 + (to - first) * deep
    f[row:row + deep, x + 1:x + w - 1] ^= True
    return f


def _checks(rows):
    """How many columns the check boxes go in."""
    return 1 if sum(hasattr(r, "group") for r in rows) < 5 else 2


def settings(f, name, title, rows, at, held=False, to=0):
    """A copy of a frame with a box over it for what can be chosen inside an app (prefs.py): its menus, then its check boxes, then Done.

    at: which row the knob is on; the last is Done. held: that one's menu is open, with the knob at `to`."""
    f, big = f.copy(), font(24)
    checks, slides = [r for r in rows if hasattr(r, "group")], [r for r in rows if hasattr(r, "about")]
    menus = [r for r in rows if r not in checks and r not in slides]
    across = _checks(rows)
    down, deep = -(-len(checks) // across), 38 if len(checks) < 5 else 33
    w, h = 456, 60 + len(menus) * 46 + len(slides) * 110 + down * deep + 48
    x, y = (W - w) // 2, (H - h) // 2
    im = Image.fromarray(f)
    d = ImageDraw.Draw(im)
    d.fontmode = "1"
    alert(d, w, h, x, y)
    d.text((x + 64, y + 14), title, 0, big)
    d.line((x + 14, y + 52, x + w - 15, y + 52), 0)
    places, top = [], y + 58
    for r in menus:                                         # a pop-up menu, shut
        left = x + 24 + int(big.getlength(r.words)) if r.words else x + 10
        box = left, top, x + w - 14 - left, 38
        places.append(box)
        if r.words:
            d.text((x + 18, top + 4), r.words, 0, big)
        rx, ry, rw, rh = box
        d.rectangle((rx + 5, ry + 5, rx + rw - 6, ry + rh - 6), 1, 0)
        d.line((rx + 8, ry + rh - 5, rx + rw - 5, ry + rh - 5, rx + rw - 5, ry + 8), 0)
        words = r.now(name)
        while big.getlength(words) > rw - 46:
            words = words[:-1]
        d.text((rx + 14, ry + 4), words, 0, big)
        d.polygon([(rx + rw - 28, ry + 16), (rx + rw - 14, ry + 16), (rx + rw - 21, ry + 23)], 0)
        top += 46
    for r in slides:
        places.append((x + 10, top, w - 20, 104))
        n = r.choices.index(r.now(name))
        _slider(d, top, n, r.about[n])
        top += 110
    wide = (w - 20) // across
    for k, r in enumerate(checks):
        rx, ry = x + 10 + k // down * wide, top + k % down * deep
        places.append((rx, ry, wide if across > 1 else 48 + int(big.getlength(r.words)), deep))
        check_box(d, rx + 10, ry + deep // 2 - 6, "", r.now(name))
        d.text((rx + 32, ry + deep // 2 - 15), r.words, 0, big)
    f[:] = np.asarray(im)
    art.stamp(f, _icons().get(name, art.original("floppy")), x + 18, y + 13)
    for r, (_, ry, _, _) in zip(rows, places):
        if r in slides:
            _hare_and_tortoise(f, ry)
    moving = held and rows[at] in slides
    if at < len(rows):
        rx, ry, rw, rh = places[at]
        part = f[ry:ry + rh, rx:rx + rw]
        if moving:                                          # the knob's moving it: a frame round it
            part[:2] = part[-2:] = part[:, :2] = part[:, -2:] = False
        else:
            part ^= True
    im = Image.fromarray(f)
    d = ImageDraw.Draw(im)
    d.fontmode = "1"
    button(d, x + w // 2 - 40, y + h - 36, 80, "Done", True, at == len(rows))
    f[:] = np.asarray(im)
    if held and not moving:
        r, (rx, ry, rw, rh) = rows[at], places[at]
        _menu_open(f, r.choices, r.choices.index(r.now(name)), to, rx + 5, ry, rw - 10)
    return f


def question(f, words, ok):
    """A copy of a frame with a box over it that asks something. ok: is the knob on OK? It starts on Cancel."""
    big = font(24)
    w, h = int(big.getlength(words)) + 110, 112
    x, y = (W - w) // 2, (H - h) // 2 - 10
    im = Image.fromarray(f)
    d = ImageDraw.Draw(im)
    d.fontmode = "1"
    alert(d, w, h, x, y)
    d.text((x + 76, y + 24), words, 0, big)
    button(d, x + w - 196, y + h - 38, 82, "Cancel", not ok, not ok)
    button(d, x + w - 100, y + h - 38, 82, "OK", ok, ok)
    f = np.array(im)
    art.stamp(f, art.original("question"), x + 24, y + 22)
    return f


def _menu_open(f, some, was, to, x, y, w):
    """A pop-up menu, open, with the knob's place at the height the menu was, if there's room. The check mark is on the one that's chosen."""
    deep, big, most = 30, font(24), 9
    first = min(max(to - most // 2, 0), max(len(some) - most, 0))
    rows = some[first:first + most]
    h = len(rows) * deep + 4
    y = min(max(y + 4 - (to - first) * deep, 8), H - h - 8)
    im = Image.fromarray(f)
    d = ImageDraw.Draw(im)
    d.fontmode = "1"
    d.rectangle((x, y, x + w - 1, y + h - 1), 1, 0)
    d.line((x + 3, y + h, x + w, y + h, x + w, y + 3), 0)
    for k, words in enumerate(rows, first):
        top = y + 2 + (k - first) * deep
        if k == was:
            d.line((x + 9, top + 15, x + 13, top + 20, x + 21, top + 8), 0, 2)
        while big.getlength(words) > w - 48:
            words = words[:-1]
        d.text((x + 30, top), words, 0, big)
        _more_rows(d, x + w - 14, top + 15, k == first and first > 0, k == first + most - 1 and k + 1 < len(some))
    f[:] = np.asarray(im)
    row = y + 2 + (to - first) * deep
    f[row:row + deep, x + 1:x + w - 1] ^= True


def info(f, box, title, rows, picture=None):
    """A window of facts on a frame, like Get Info: rows of (what, the answer)."""
    x, y, w, h = box
    window(f, *box, title)
    if picture:
        art.stamp(f, picture, x + 12, y + 28)
    left = x + (54 if picture else 14)
    im = Image.fromarray(f)
    d = ImageDraw.Draw(im)
    d.fontmode = "1"
    for k, (what, answer) in enumerate(rows):
        d.text((left, y + 28 + k * 17), what, 0, font(9, "Geneva", "bold"))
        d.text((left + 62, y + 26 + k * 17), answer, 0, font(12))
    f[:] = np.asarray(im)


def folder_of(name):
    """The folder an icon is in, or None if it's on the desktop."""
    return next((folder for folder, inside in FOLDERS.items() if name in [i[0] for i in inside]), None)


def desktop(menus=("File", "Edit", "View", "Special"), open=None, picked=None, folder=None):
    """Gray desktop, menu bar and icons. A new frame each time, yours to draw on.

    open: the scene whose window is open, so its icon goes gray. picked: the one being clicked.
    folder: one whose window is open. If open or picked is in a folder, that one's is."""
    y, x = np.mgrid[0:H, 0:W]
    f = (x + y) % 2 == 0                                    # the 50% gray everyone remembers
    im, d = canvas()
    d.rectangle((0, 0, W, MENU_H - 2), 1)
    mx = 40
    for m in menus:
        d.text((mx, 3), m, 0, font(12))
        mx += int(d.textlength(m, font(12))) + 14
    f[:MENU_H] = bits(im)[:MENU_H]
    art.stamp(f, art.TINY_MAC, 17, 2)
    folder = folder or folder_of(open) or folder_of(picked)

    def show(some):
        for name, (ink, mask), label in some:
            if name in (open, folder):
                m = np.pad(mask, 1)
                inner = m[:-2, 1:-1] & m[2:, 1:-1] & m[1:-1, :-2] & m[1:-1, 2:]
                ink = (np.indices(ink.shape).sum(0) % 2 == 0) & inner           # gray, with a black edge
            icon(f, (ink ^ (name == picked), mask), label, icon_box(name)[0] + 16, icon_box(name)[1], name == picked)
    show(i for column in COLUMNS for i in column)
    if folder:
        f[window(f, *folder_box(folder), folder, (f"{len(FOLDERS[folder])} items", "7,204K available"))] = True
        show(FOLDERS[folder])
    return round_corners(f)


def folder_box(folder):
    """Where a folder's window goes. Three icons to a row."""
    x, y, w, h = FOLDER_BOX
    return x, y, w, h + max((len(FOLDERS[folder]) - 1) // 3 - 1, 0) * 56


def icon_box(name):
    folder = folder_of(name)
    if folder:
        k = [i[0] for i in FOLDERS[folder]].index(name)
        return FOLDER_BOX[0] + 49 + k % 3 * 75 - 16, FOLDER_BOX[1] + TITLE_H + INFO_H + 5 + k // 3 * 56, 32, 32
    c, k = next(((c, k) for c, column in enumerate(COLUMNS) for k, i in enumerate(column) if i[0] == name), (0, 0))     # not out on the desktop? Then it's on the disk
    return ICON_X - c * COLUMN_W - 16, 26 + round(k * 51.6), 32, 32


def icon(f, pic, label, cx, y, picked=False):
    """An icon centred on cx, with its name on white underneath."""
    art.stamp(f, pic, cx - 16, y)
    im, d = canvas()
    w = int(d.textlength(label, font(12)))
    d.rectangle((0, 0, w + 3, 13), 1)
    d.text((2, 0), label, 0, font(12))
    x = max(cx - w // 2 - 2, 0)
    f[y + 33:y + 47, x:x + w + 4] = bits(im)[:14, :w + 4] ^ picked


def window(f, x, y, w, h, title, info=None, scroll=None, active=True):
    """Draw a window on a frame and return the slice that is its inside.

    info: words spread across a strip under the title, as in a Finder window.
    scroll: 0..1 adds a scroll bar along the bottom."""
    im = Image.fromarray(f)
    d = ImageDraw.Draw(im)
    d.fontmode = "1"
    d.line((x + 2, y + h, x + w, y + h, x + w, y + 2), 0)   # shadow
    d.rectangle((x, y, x + w - 1, y + h - 1), 1, 0)
    top, bottom = y + TITLE_H, y + h - 1
    if active:
        title_bar(d, x, y, w, title)
    else:
        d.rectangle((x, y, x + w - 1, y + TITLE_H - 1), 1, 0)
        d.text((x + (w - int(d.textlength(title, font(12)))) // 2, y + 3), title, 0, font(12))
    if info:
        sizes = [int(d.textlength(s, font(12))) for s in info]
        for i, (s, n) in enumerate(zip(info, sizes)):
            left, right = x + 10, x + w - 10 - n
            d.text((left + (right - left) * i // max(len(info) - 1, 1), top + 1), s, 0, font(12))
        d.line((x, top + INFO_H - 3, x + w - 1, top + INFO_H - 3), 0)
        d.line((x, top + INFO_H - 1, x + w - 1, top + INFO_H - 1), 0)
        top += INFO_H
    if scroll is not None:
        scroll_bar(d, x, y + h - SCROLL_H, w, scroll)
        bottom = y + h - SCROLL_H
    f[:] = np.asarray(im)
    return np.s_[top:bottom, x + 1:x + w - 1]


def alert(d, w, h, x=0, y=0):
    """The modal dialog box: thin line, white gap, thick line."""
    d.rectangle((x, y, x + w - 1, y + h - 1), 1, 0)
    d.rectangle((x + 3, y + 3, x + w - 4, y + h - 4), 1, 0, 2)


def _menu(f, pic, x):
    """A copy of a frame with a small picture in the menu bar. The frame itself if the menu bar isn't showing."""
    ink, mask = art.TINY_MAC
    h, w = ink.shape
    if not f[1:MENU_H - 1, x - 4:x + pic[0].shape[1] + 2].all() or (f[2:2 + h, 17:17 + w] != ink)[mask].any():
        return f
    f = f.copy()
    art.stamp(f, pic, x, 3)
    return f


def menu_lock(f):
    """A padlock, at the right."""
    return _menu(f, art.PADLOCK, 480)


def menu_mute(f, locked=False):
    """A crossed-out loudspeaker, at the right, or beside the padlock."""
    return _menu(f, art.MUTED, 456 if locked else 477)


def menu_quiet(f, locked=False, muted=False):
    """A crossed-out bell, to the left of those: there'll be no alerts."""
    return _menu(f, art.NO_BELL, 479 - 23 * bool(locked) - 24 * bool(muted))


def note(f, words):
    """A copy of a frame with a word or two in a small box in the middle."""
    im = Image.fromarray(f)
    d = ImageDraw.Draw(im)
    d.fontmode = "1"
    tw = int(d.textlength(words, font(12)))
    w, h = tw + 48, 44
    x, y = (W - w) // 2, (H - h) // 2
    alert(d, w, h, x, y)
    d.text((x + 24, y + 15), words, 0, font(12))
    return np.array(im)


def notice(f, pic, words, under=""):
    """The same, large, with an icon twice its size, and perhaps some smaller words under the others."""
    pic, big, small = art.bigger(pic, 2), font(24), font(18, "New York")
    im = Image.fromarray(f)
    d = ImageDraw.Draw(im)
    d.fontmode = "1"
    w, h = 124 + int(max(d.textlength(words, big), d.textlength(under, small))), 100
    x, y = (W - w) // 2, (H - h) // 2
    alert(d, w, h, x, y)
    d.text((x + 100, y + (22 if under else 36)), words, 0, big)
    d.text((x + 100, y + 54), under, 0, small)
    f = np.array(im)
    art.stamp(f, pic, x + 18, y + 18)
    return f


def caption(f, text, x, y, right=False):
    """Small white print on black, for full-screen pictures. x is its left end, or its right."""
    im = Image.fromarray(f)
    d = ImageDraw.Draw(im)
    d.fontmode = "1"
    small = font(9, "Geneva")
    w = int(d.textlength(text, small))
    x -= w * right
    d.rectangle((x - 3, y - 1, x + w + 2, y + small.height), 0)
    d.text((x, y), text, 1, small)
    f[:] = np.asarray(im)


def glide(a, b, k):
    """Where the arrow is, k (0 to 1) of the way from a to b. It starts and stops gently."""
    k = min(max(k, 0), 1)
    k = k * k * (3 - 2 * k)
    return tuple(round(p + (q - p) * k) for p, q in zip(a, b))


def opening(f, a, b, k):
    """A window on its way from one box to another, k (0 to 1) of the way: outlines, as the Finder does it."""
    im = Image.fromarray(f)
    d = ImageDraw.Draw(im)
    for q in (k, max(k - .2, 0)):
        x, y, w, h = (p + (r - p) * q for p, r in zip(a, b))
        d.rectangle((x, y, x + w, y + h), None, 1); d.rectangle((x + 1, y + 1, x + w - 1, y + h - 1), None, 0)
    f[:] = np.asarray(im)


def button(d, x, y, w, label, default=True, pressed=False):
    h = 20
    if default:
        d.rounded_rectangle((x - 4, y - 4, x + w + 3, y + h + 3), 9, 1, 0, 3)
    d.rounded_rectangle((x, y, x + w - 1, y + h - 1), 5, 0 if pressed else 1, 0)
    d.text((x + (w - int(d.textlength(label, font(12)))) // 2, y + 3), label, int(pressed), font(12))


def check_box(d, x, y, label, on=False):
    d.rectangle((x, y, x + 11, y + 11), 1, 0)
    if on:
        d.line((x, y, x + 11, y + 11), 0)
        d.line((x, y + 11, x + 11, y), 0)
    d.text((x + 18, y - 2), label, 0, font(12))


def radio_button(d, x, y, label, on=False):
    d.ellipse((x, y, x + 11, y + 11), 1, 0)
    if on:
        d.ellipse((x + 3, y + 3, x + 8, y + 8), 0)
    d.text((x + 17, y - 2), label, 0, font(12))


def round_corners(f, r=5):
    """The Mac's screen had rounded corners, drawn in software."""
    y, x = np.mgrid[0:r, 0:r]
    cut = (r - x - .5) ** 2 + (r - y - .5) ** 2 > r * r
    f[:r, :r][cut] = f[:r, -r:][cut[:, ::-1]] = False
    f[-r:, :r][cut[::-1]] = f[-r:, -r:][cut[::-1, ::-1]] = False
    return f
