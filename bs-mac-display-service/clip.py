"""Pictures and fonts that a message can ask for by name, with a tag such as icon=moof or font=London. docs/noticeboard.md lists them."""
import art
import icons

# Cairo's, the first Mac's picture font, by what they show. The first name is the one in the list
CAIRO = {"moof": "z", "clarus": "z", "dogcow": "z", "dog": "z", "ice cream": "!", "fish": '"', "leaf": "#", "pear": "$", "house": "%", "music": "&", "clef": "&", "die": "'", "dice": "'", "daisy": "(",
         "rose": ")", "cactus": "*", "up": "+", "film": ",", "right": "-", "pin": "/", "palm": "1", "eye": "2", "chair": "3", "bottle": "4", "cake": "5", "wine": "6", "moon": "7", "star": "8",
         "pineapple": ":", "boots": ";", "watch": "<", "left": "=", "bow": ">", "bulb": "?", "idea": "?", "sun": "@", "note": "A", "strawberry": "B", "grapes": "C", "tv": "D", "television": "D",
         "office": "E", "trolley": "H", "wave": "I", "waves": "I", "train": "J", "crab": "K", "pine": "L", "christmas tree": "L", "ankh": "V", "horus": "O", "knife": "P", "tower": "Q", "skyscraper": "R",
         "envelope": "S", "mail": "S", "eagle": "U", "bird": "U", "hibiscus": "X", "flower": "Y", "sunflower": "Z", "down": "[", "coffee": "\\", "tea": "\\", "lizard": "]", "dinosaur": "]", "tree": "^",
         "suitcase": "_", "egg": "`", "breakfast": "`", "pencil": "a", "glasses": "b", "frog": "c", "ant": "d", "bug": "d", "turtle": "e", "key": "f", "planet": "g", "saturn": "g", "arrow": "h",
         "paintbrush": "i", "spray can": "j", "truck": "l", "face": "m", "baby": "m", "hand": "p", "point": "p", "anchor": "t", "firecracker": "u", "party": "u", "glove": "v", "mitten": "v",
         "shamrock": "w", "clover": "w", "cross": "x", "first aid": "x", "bandage": "y", "bell": "{", "match": "|", "fire": "|", "duck": "~", "lemon": "\x7f", "ball": "\u00c4", "car": "\u00c5"}
# The rest, at 32 dots or about that
OTHERS = {"happy mac": art.happy_mac, "mac": lambda: art.original("mac"), "bomb": art.bomb, "alert": lambda: art.original("note"), "question": lambda: art.original("question"),
          "wristwatch": lambda: art.original("watch"), "trash": lambda: art.original("trash"), "floppy": lambda: art.original("floppy"), "disk": lambda: art.original("floppy"),
          "folder": lambda: art.original("folder"), "document": lambda: art.original("document"), "kermit": art.kermit, "macpaint": art.macpaint_document, "jet": lambda: art.JET, "airplane": lambda: art.JET,
          "burger": lambda: icons.BURGER, "bicycle": lambda: icons.BIKE, "8 ball": lambda: icons.EIGHT, "detective": lambda: icons.DETECTIVE, "volcano": lambda: icons.VOLCANO, "hurricane": lambda: icons.HURRICANE}

# The 1984 fonts, and the sizes each is good at, the largest first. Each is drawn in one of its own sizes, or in exactly twice or three times one
FONTS = {"New York": (48, 36, 24, 18), "Chicago": (48, 36, 24, 12), "Geneva": (48, 36, 24, 18), "Monaco": (36, 24, 12), "Venice": (42, 28), "London": (54, 36, 18), "Athens": (54, 36, 18),
         "San Francisco": (54, 36, 18), "Toronto": (48, 36, 24, 18), "Los Angeles": (48, 36, 24, 12)}
_plain = lambda name: "".join(c for c in (name or "").lower().replace("&", "and") if c.isalnum())


def icon(name, wide=96, tall=96):
    """That picture, (ink, mask), as large as fits in whole dots. None if there's no such thing."""
    for some, draw in ((CAIRO, art.cairo), (OTHERS, None)):
        for known, what in some.items():
            if _plain(known) == _plain(name):
                pic = draw(what) if draw else what()
                h, w = pic[0].shape
                return art.bigger(pic, max(min(wide // w, tall // h), 1))
    return None


def typeface(name):
    """The font that's meant, by its real name. New York if we haven't got it."""
    return next((f for f in FONTS if _plain(f) == _plain(name)), "New York")
