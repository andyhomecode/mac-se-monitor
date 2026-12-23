"""A very small text adventure that plays itself, in Monaco, the first Mac's fixed-width font."""
import numpy as np
from PIL import Image, ImageDraw
from screen import W, H, font
import macui

# Lines starting with > are typed by the player.
STORY = """\
BEIGE BOX
An Interactive Fiction. 128K required.

Inside the Case
You are inside a small beige computer. It is dark, except for a warm
glow to the north. Something is humming.

There is a floppy disk here.

> take disk
Taken. It is labelled "SYSTEM, APRIL 1984. DO NOT LOSE."

> north
Behind the Picture Tube
The glow is coming from here. A sign says 12,000 VOLTS.

> touch tube
You remember reading something about this.

> really touch tube
No.

> south
Inside the Case
There is a slot here, about 3.5 inches wide.
A dogcow is here.

> talk to dogcow
"Moof," says the dogcow.

> put disk in slot
Whirr. Clunk. Whirr.
Somewhere above you, a small face appears, and smiles.

*** You have started up ***

Your score is 128 out of a possible 512.

> """


class Adventure:
    name, fps = "adventure", 12
    box = 6, 24, W - 14, H - 30
    HOLD = 24

    def __init__(self, sample=False, when=None):
        self.desk = macui.desktop(("File", "Edit", "Commands", "Font"), open="adventure")
        self.inside = macui.window(self.desk, *self.box, "Beige Box")
        self.font = font(9, "Monaco")
        rows, _ = self.inside
        self.rows = (rows.stop - rows.start - 8) // self.font.line
        self.shots = []                                     # (finished lines, the one being typed) per frame
        done = []
        for line in STORY.split("\n"):
            if line.startswith("> "):
                self.shots += [(tuple(done), "> ")] * 5     # thinking
                self.shots += [(tuple(done), line[:k]) for k in range(3, len(line) + 1)]
                self.shots += [(tuple(done), line)] * 2
            done.append(line)
            if not line.startswith("> "):
                # time to read it: longer lines take longer
                self.shots += [(tuple(done), None)] * (1 + len(line) // 14)
        self.shots += [(tuple(done[:-1]), "> ")] * self.HOLD
        self.frames = len(self.shots)

    def frame(self, i):
        done, typing = self.shots[i]
        lines = list(done) + ([typing] if typing is not None else [])
        lines = lines[-self.rows:]
        im = Image.fromarray(self.desk)
        d = ImageDraw.Draw(im)
        d.fontmode = "1"
        rows, cols = self.inside
        x, y = cols.start + 7, rows.start + 5
        for k, line in enumerate(lines):
            d.text((x, y + k * self.font.line), line, 0, self.font)
        if typing is not None and (i // 4 % 2 == 0 or len(typing) > 2):
            cx, cy = x + int(d.textlength(typing, self.font)), y + (len(lines) - 1) * self.font.line
            d.rectangle((cx, cy, cx + 5, cy + self.font.height - 1), 0)
        return np.asarray(im)
