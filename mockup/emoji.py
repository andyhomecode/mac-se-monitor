"""Emoji, 1984 style: the nearest picture in Cairo, the first Mac's picture font, set in line with the words.

swap() turns each emoji it knows into one private character. Illustrated is a font that draws those as pictures.
A few that Cairo hasn't got are drawn here to match. The rest are left for the caller to drop."""
import functools

import numpy as np

from screen import font

# Cairo character: the emoji it stands in for.
CAIRO = {
    "!": "🍦🍨🍧", '"': "🐟🐠🐡🎣🦈🐬🐳🐋", "#": "🍃🍂🍁🌿🪶", "$": "🍐", "%": "🏠🏡🏘🛖", "&": "🎶🎼", "'": "🎲",
    "(": "🌸💮🏵", ")": "🌹",
    "*": "🌵", "+": "⬆🔼👆☝📈", "[": "⬇🔽👇📉", "=": "⬅◀👈🔙", "-": "➡▶", "h": "⏩⏭", "p": "👉🫵", "/": "📌📍",
    "1": "🌴🏝🏖", "2": "👁👀", "3": "🪑💺", "4": "🍾🍶🍺🍻", "5": "🍰🎂🧁🥧🧀🍕", "6": "🍷🍸🍹🥂🥃",
    "7": "🌙🌛🌜🌚🌑🌒🌓🌔🌕🌖🌗🌘🌝😴💤", "8": "⭐🌟✨🌠💫", ":": "🍍", ">": "🎀🎁", "?": "💡", "@": "☀🌞🌅🌄🔆🌤",
    "<": "⌚⏰⏱⏲⌛⏳🕰" + "".join(map(chr, range(0x1F550, 0x1F568))),
    "A": "🎵🎤", "B": "🍓", "C": "🍇", "D": "📺", "E": "🏢", "R": "🏙🌆🌃🌇", "T": "🏭🏬🏫", "W": "🏨🏦",
    "G": "🚃🚋", "J": "🚂🚆🚇🚄🚅🚉🚊🚞", "I": "🌊💧💦", "K": "🦀🦞", "M": "👣🐾👟", "O": "🧿", "P": "🔪🗡",
    "S": "✉📧📨📩💌📬📫📭📪📮", "U": "🦅🐦🕊🦜🦉", "~": "🦆🐤🐥🐣", "X": "🌺", "Y": "🌼🌷💐", "Z": "🌻", "\\": "☕🍵",
    "]": "🦕🦖🐉🐲", "^": "🌳", "L": "🌲🎄", "_": "🧳💼👜🛍", "`": "🍳🥚", "a": "✏📝✍🖊🖋", "b": "👓🕶",
    "c": "🐸", "d": "🐜🕷🐛🪲🪰🦟🐞", "e": "🐢", "f": "🔑🗝", "g": "🪐🌍🌎🌏", "i": "🖌🎨",
    "l": "🚚🚛📦", "m": "🙂😀😃😄😁😆😅😂🤣😊☺😇😉😋😍🥰😘😎🤗👶", "t": "⚓🚢", "u": "🧨🎆🎇🎉🎊🥳💥", "v": "🧤", "w": "☘🍀",
    "x": "➕⛑🚑🏥", "y": "🩹🤕", "z": "🐶🐕🐩🦮", "{": "🔔🛎🚨📣📢", "|": "🔥🕯",
    "\x7f": "🍋🍊", "Ä": "⚾🎾🏀⚽🏐🥎", "Å": "🚗🚘🏎🚙🚕🚖"}
# Ours, to go with them. X is ink.
THUMB = """
..............XX..........
.............X..X.........
.............X...X........
.............X...X........
.............X...X........
............X....X........
............X...X.........
...........X....X.........
..........X....X..........
XXX......X.....XXXXX......
XXXXXX.XX......X....XXX...
XXX..XX.......X........X..
XXX..X.......X.XXXX....X..
XXX..X.........X...XXXXX..
XXX..X.........X.......X..
XXX..X........X.XX.....X..
XXX..X........X...XXXXX...
XXX..X.......X.XX....X....
XXX..X.......X...XXXXX....
XXX..XX.......XX....X.....
XXXXXX.XXX......XXXX......
XXX.......XXXXXX..........""".split()                       # Cairo's pointing hand: its cuff, heel and curled fingers
HEART = """
...XXXX...XXXX...
..XXXXXX.XXXXXX..
.XXXXXXXXXXXXXXX.
XXXXXXXXXXXXXXXXX
XXXXXXXXXXXXXXXXX
XXXXXXXXXXXXXXXXX
XXXXXXXXXXXXXXXXX
.XXXXXXXXXXXXXXX.
..XXXXXXXXXXXXX..
...XXXXXXXXXXX...
....XXXXXXXXX....
.....XXXXXXX.....
......XXXXX......
.......XXX.......
........X........""".split()
TEAR = """
..X..
..X..
.XXX.
XXXXX
XXXXX
.XXX.""".split()                                           # goes under the outer corner of Cairo's eye


def _ink(rows):
    return np.array([[c == "X" for c in row] for row in rows])


def _crying():
    eye, tear = picture(chr(PRIVATE + ord("2")), 1), _ink(TEAR)
    out = np.zeros((eye.shape[0] + 5, eye.shape[1] + 2), bool)
    out[:eye.shape[0], 2:] = eye
    out[-len(tear):, :5] |= tear
    return out


OWN = [("👍", lambda: _ink(THUMB)), ("👎", lambda: _ink(THUMB)[::-1]),
       ("❤♥💕💖💗💓💞💘💝💙💚💛🧡💜🖤🤍🤎", lambda: _ink(HEART)), ("😢😭🥺😞😔😟🙁☹😥😿", _crying)]
PRIVATE = 0xE000                                            # Unicode's do-it-yourself characters start here
SWAP = {ord(e): f" {chr(PRIVATE + char.encode('mac_roman')[0])} " for char, all_ in CAIRO.items() for e in all_}
SWAP.update({ord(e): f" {chr(PRIVATE + 256 + k)} " for k, (all_, _) in enumerate(OWN) for e in all_})


def is_picture(c):
    return PRIVATE <= ord(c) < PRIVATE + 256 + len(OWN)


def swap(text, plain):
    """Emoji to pictures, each its own word. plain cleans up everything in between."""
    out, words = [], ""
    for c in text.translate(SWAP):
        if is_picture(c):
            out += [plain(words), c]
            words = ""
        else:
            words += c
    return " ".join(filter(None, out + [plain(words)]))


@functools.lru_cache(None)
def picture(c, times):
    """A private character's picture, trimmed. True where there's ink."""
    code = ord(c) - PRIVATE
    ink = OWN[code - 256][1]() if code >= 256 else font(18, "Cairo").picture(bytes([code]).decode("mac_roman"))
    return ink[np.ix_(ink.any(1), ink.any(0))].repeat(times, 0).repeat(times, 1)


class Illustrated:
    """A font that can also draw the pictures, `times` their size."""

    def __init__(self, words, times=1):
        self.words, self.times = words, times

    def _parts(self, text):
        run = ""
        for c in text:
            if is_picture(c):
                if run:
                    yield self.words.picture(run)[:, :int(self.words.getlength(run))]
                run = ""
                yield np.pad(picture(c, self.times), ((1, 1), (1, 1)))
            else:
                run += c
        if run:
            yield self.words.picture(run)

    def picture(self, text):
        """One line, everything centred on its middle, no taller than it needs to be."""
        parts = list(self._parts(text)) or [np.zeros((1, 1), bool)]
        h = max(self.words.line, *(p.shape[0] for p in parts))
        out = np.zeros((h, sum(p.shape[1] for p in parts)), bool)
        x = 0
        for p in parts:
            y = (h - p.shape[0]) // 2
            out[y:y + p.shape[0], x:x + p.shape[1]] = p
            x += p.shape[1]
        return out

    def getlength(self, text, *args, **kwargs):
        return self.picture(text).shape[1]

    def getbbox(self, text, *args, **kwargs):
        h, w = self.picture(text).shape
        return 0, 0, w, h
