"""Bits of the 1984 Mac, shared by the scenes. Drawn from scratch to its proportions."""
import numpy as np
from PIL import Image, ImageDraw
from screen import W, H, bits, canvas, font
import art
import icons

# The icons, in columns from the right. The first word is the scene each one opens.
COLUMNS = [[("disk", art.original("floppy"), "Macintosh SE"), ("moon", art.MOON, "Moon"), ("radar", art.RADAR, "Radar"),
            ("plane", art.JET, "Airport"), ("notice", art.as_icon(art.macpaint_document()), "Notice Board"), ("trash", art.original("trash"), "Trash")],
           [("gazette", art.NEWS, "Gazette"),
            ("ransom", art.original("document"), "Untitled"),
            ("atc", art.SCOPE, "ATC"), ("stocks", art.CHART, "Stocks"),
            ("chart", icons.WHEEL, "Star Chart")]]
# The rest are in folders, which make the third column. Each opens a window of icons.
FOLDERS = {
    "Weather": [("weather", icons.WEATHER, "Local 8s"), ("comfort", icons.CHAIR, "Comfort"), ("alert", icons.ALERT, "Alerts"), ("aurora", icons.AURORA, "Aurora"),
                ("hurricanes", icons.HURRICANE, "Hurricanes"), ("iceberg", icons.ICEBERG, "Iceberg"), ("apocalypse", art.bomb(), "Warning"), ("warroom", icons.EAGLE, "War Room")],
    "Space": [("iss", icons.STATION, "Station"), ("launch", icons.ROCKET, "Launch"), ("dsn", icons.DISH, "Deep Space"),
              ("voyagers", icons.VOYAGER, "Voyagers"), ("asteroids", icons.ROCK, "Asteroids"), ("planetarium", icons.PLANETARIUM, "Planetarium")],
    "Earth": [("quakes", icons.QUAKE, "Quakes"), ("volcanoes", icons.VOLCANO, "Volcanoes"), ("well", icons.WELL, "New Paltz"),
              ("co2", icons.PLOTTER, "Mauna Loa"), ("japan", icons.FUJI, "Tokyo"), ("yen", icons.YEN, "Yen"), ("sea", icons.WAVES, "The Sea"), ("inflation", icons.BURGER, "Inflation"), ("debt", icons.DOLLAR, "Debt")],
    "New York": [("departures", icons.SUBWAY, "Departures"), ("citibike", icons.BIKE, "Citi Bike"), ("complaints", icons.PHONE, "311"), ("sports", icons.BALL, "Sports"),
                 ("power", icons.BULB, "Power"),
                 ("subway", icons.TOKEN, "Subway"), ("harbor", icons.PERISCOPE, "Harbor"), ("inspections", icons.DETECTIVE, "Inspector"),
                 ("tower", icons.TOWER, "Empire"), ("lifts", icons.LIFT, "Elevators"), ("trailways", icons.COACH, "Trailways")],
    "Reading": [("news", art.as_icon(art.kermit()), "News"), ("wikipedia", icons.CARDS, "Wikipedia"), ("word", icons.BOOK, "Word"),
                ("horoscope", icons.STARS, "Horoscope"), ("calendar", icons.CALENDAR, "Calendar"), ("philosophy", icons.TEMPLE, "Philosophy"),
                ("oldpaper", icons.PRESS, "Old News"), ("museum", icons.FRAME, "Museum")],
    "Toys": [("magic8", icons.EIGHT, "Magic 8"), ("thoughts", icons.THOUGHT, "Thoughts"), ("arithmetic", icons.OWL, "Arithmetic"),
             ("stereo", icons.TAPE, "Stereo"), ("casino", icons.DICE, "Casino"), ("countdown", icons.TREE, "Countdown"), ("bitcoin", icons.COIN, "Bitcoin")],
    "Genki": [("numbers", icons.NUMBERS, "Numbers"), ("hiragana", icons.HIRAGANA, "Hiragana"), ("vocabulary", icons.VOCABULARY, "Vocabulary"),
              ("sayit", icons.SAY_IT, "Say It"), ("phrases", icons.PHRASES, "Phrases")]}
FOLDERS["Screen Savers"] = [("toasters", icons.TOASTER, "Flying Toasters"), ("nightlights", icons.CITY, "Night Lights"), ("mirrorlines", icons.MIRROR, "Mirror Lines"),
                            ("happymac", art.original("mac"), "Happy Mac"), ("wiremaze", icons.MAZE, "Wire Maze"),
                            ("life", icons.GLIDER, "Game of Life"), ("fractals", icons.TRIANGLES, "Fractals"),
                            ("lightspeed", icons.WARP, "Light Speed"), ("grandfinale", art.as_icon(art.cairo("u")), "Grand Finale")]
COLUMNS.append([(name, art.original("folder"), name) for name in FOLDERS if name not in ("Genki", "Screen Savers")])      # no room for that one: it's in the picker
COLUMNS[1].append(("Genki", art.original("folder"), "Genki"))                    # the third is full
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


def _tabs(names, folder, slid, w, h):
    """The strip of tabs, on gray: the folder that's open large and in the middle, and the ones before and after small, at the sides.

    slid: as in chooser(). They slide along, and grow as they get to the middle."""
    f = np.indices((h, w)).sum(0) % 2 == 0
    im = Image.fromarray(f)
    d = ImageDraw.Draw(im)
    big = font(24)
    near = range(-2, 3) if len(names) > 2 else (0,)
    for step in sorted(near, key=lambda n: -abs(n + slid)):
        words, off = names[(folder + step) % len(names)], step + slid
        far = min(abs(off), 1)                              # 0 in the middle, 1 at the side
        size = 1 - far / 2                                  # Chicago 24 is Chicago 12 doubled
        long = d.textlength(words, big)
        half, tall = long * size / 2 + 12, round(31 - 11 * far)
        side = 8 + long / 4 + 18                            # how far from the edge it is once it's there
        middle = w / 2 + (w / 2 - side) * off if abs(off) <= 1 else (w - side if off > 0 else side) + (1 if off > 0 else -1) * (abs(off) - 1) * 2 * side
        d.polygon([(middle - half - 6, h), (middle - half, h - tall + 2), (middle - half + 3, h - tall), (middle + half - 3, h - tall), (middle + half, h - tall + 2), (middle + half + 6, h)], 1, 0)
        ink = Image.new("1", (int(long) + 2, 30), 0)
        q = ImageDraw.Draw(ink)
        q.fontmode = "1"
        q.text((0, 0), words, 1, big)
        ink = ink.resize((max(round(ink.width * size), 1), round(30 * size)), Image.NEAREST)
        im.paste(0, (round(middle - long * size / 2), h - tall + 2), ink)
    return np.array(im)


def chooser(f, groups, folder, at, dim=(), slid=0):
    """A copy of a frame with a window to pick an app from. The knob goes through every one of them, a folder at a time, each under its tab.

    groups: [(folder, [(scene, what it's called)])]. folder: which of those. at: which app in it, which is the black one.
    dim: scenes with nothing to show. slid: how much of a page, -1 to 1, the last turn still has to go."""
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
    half = d.textlength(groups[folder][0], big) / 2 + 17
    if not slid:
        d.line((cx - half, tabs, cx + half, tabs), 1, 2)    # it's open
    words = groups[folder][1][at][1]
    d.text((cx - int(d.textlength(words, big)) // 2, y + h - 30), words, 0, big)
    f[:] = np.asarray(im)
    return f


def favorites(f, apps, at, dim=()):
    """A copy of a frame with a list over it: a few apps, one to a line, with the picked one black. apps: [(scene, what it's called)]."""
    f, pictures, big, deep = f.copy(), _icons(), font(24), 40
    w = max(int(max(big.getlength(words) for _, words in apps)) + 84, 260)
    h = TITLE_H + 4 + len(apps) * deep
    x, y = (W - w) // 2, (H - h) // 2
    window(f, x, y, w, h, "Favorites")
    for k, (name, words) in enumerate(apps):
        top = y + TITLE_H + 1 + k * deep
        art.stamp(f, pictures.get(name, art.original("floppy")), x + 14, top + 4)
        im = Image.fromarray(f)
        d = ImageDraw.Draw(im)
        d.fontmode = "1"
        d.text((x + 60, top + 5), words, 0, big)
        f[:] = np.asarray(im)
        row = f[top:top + deep, x + 2:x + w - 2]
        if name in dim:
            _gray(row)
        if k == at:
            row ^= True
    return f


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
        return FOLDER_BOX[0] + 42 + k % 3 * 78 - 16, FOLDER_BOX[1] + TITLE_H + INFO_H + 5 + k // 3 * 56, 32, 32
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


def balloon(f, tip, title, text, width=150, avoid=None):
    """Balloon Help, from System 7: what the thing at tip is, in a speech balloon. It goes wherever it fits.

    avoid: (x, y, w, h) it shouldn't cover. Returns the balloon's place, or None if there's no room."""
    small, bold = font(9, "Geneva"), font(9, "Geneva", "bold")
    im = Image.fromarray(f)
    d = ImageDraw.Draw(im)
    d.fontmode = "1"
    rows, row = [], ""
    for word in text.split():
        longer = f"{row} {word}".strip()
        if row and small.getlength(longer) > width:
            rows.append(row)
            longer = word
        row = longer
    rows.append(row)
    w = int(max(bold.getlength(title), *(small.getlength(r) for r in rows))) + 20
    h = 12 * len(rows) + 30
    tx, ty = round(tip[0]), round(tip[1])
    for right, up in ((1, 1), (0, 1), (1, 0), (0, 0)):      # which side of the tip it's on
        x, y = tx + 8 if right else tx - 8 - w, ty - 14 - h if up else ty + 14
        if x < 3 or y < 3 or x + w > W - 5 or y + h > H - 5:
            continue
        if avoid and x < avoid[0] + avoid[2] and avoid[0] < x + w and y < avoid[1] + avoid[3] and avoid[1] < y + h:
            continue
        break
    else:
        return None
    a, b = (x + 9, x + 21) if right else (x + w - 21, x + w - 9)
    edge = y + h if up else y
    inside = edge - 1 if up else edge + 1
    d.rounded_rectangle((x + 1, y + 1, x + w + 1, y + h + 1), 8, 0)
    d.rounded_rectangle((x, y, x + w, y + h), 8, 1, 0)
    d.polygon([(a, inside), (b, inside), (tx, ty)], 1)
    d.line((a, edge, tx, ty), 0); d.line((b, edge, tx, ty), 0); d.line((b + 1, edge, tx, ty), 0)
    d.text((x + 10, y + 7), title, 0, bold)
    for n, r in enumerate(rows):
        d.text((x + 10, y + 21 + n * 12), r, 0, small)
    f[:] = np.asarray(im)
    return x, y, w, h


def explain(f, tip, title, text, i, start=(440, 300), width=150, avoid=None):
    """The arrow goes over to something, and up pops its balloon. i: frames since it set off."""
    if i < 0:
        return
    if i >= 12:
        balloon(f, tip, title, text, width, avoid)
    art.stamp(f, art.POINTER, *glide(start, tip, i / 10))
