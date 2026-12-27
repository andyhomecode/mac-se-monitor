"""What a television from 1990 put over the picture when somebody turned it up: square letters out of one chip, a row of blocks, and no window anywhere.
It isn't the Macintosh's, on purpose, so it uses nothing of the Mac's."""
import numpy as np

from screen import H, W

DOT = 5                                                     # of ours to one of theirs
LETTERS = {c: [[p == "#" for p in row] for row in rows.split()] for c, rows in {
    "V": "#...# #...# #...# #...# #...# .#.#. ..#..", "O": ".###. #...# #...# #...# #...# #...# .###.", "L": "#.... #.... #.... #.... #.... #.... #####",
    "U": "#...# #...# #...# #...# #...# #...# .###.", "M": "#...# ##.## #.#.# #.#.# #...# #...# #...#", "E": "##### #.... #.... ####. #.... #.... #####",
    "0": ".###. #...# #..## #.#.# ##..# #...# .###.", "1": "..#.. .##.. ..#.. ..#.. ..#.. ..#.. .###.", "2": ".###. #...# ....# ...#. ..#.. .#... #####",
    "3": "##### ...#. ..#.. ...#. ....# #...# .###.", "4": "...#. ..##. .#.#. #..#. ##### ...#. ...#.", "5": "##### #.... ####. ....# ....# #...# .###.",
    "6": "..##. .#... #.... ####. #...# #...# .###.", "7": "##### ....# ...#. ..#.. .#... .#... .#...", "8": ".###. #...# #...# .###. #...# #...# .###.",
    "9": ".###. #...# #...# .#### ....# ...#. .##.."}.items()}


def text(f, x, y, said, right=False):
    """Write some of those letters on a picture. right: x is where they end."""
    said = str(said)
    x = x - (6 * len(said) - 1) * DOT if right else x
    for c in said:
        a = np.kron(np.array(LETTERS[c], bool), np.ones((DOT, DOT), bool))
        f[y:y + a.shape[0], x:x + a.shape[1]] |= a
        x += 6 * DOT


def volume(f, level, usual, most):
    """Over a picture: how loud it is, a block for every step up to most. The one that's the usual is taller. level: None if we don't know yet.

    The chip blanked the picture behind what it wrote, so this does too: from the bottom of the deck's cassette on, and the room's name beside that."""
    step = 480 // most
    x0, y, wide, tall = (W - step * most) // 2, 288, step - 2, 26
    f[236:H - 9, 9:W - 9] = False
    f[216:236, 9:204] = False
    text(f, x0, 236, "VOLUME")
    if level is None:
        return
    text(f, x0 + step * most - 2, 236, level, True)
    for k in range(most):
        x = x0 + k * step
        if k + 1 == usual:
            f[y - 11:y + tall + 11, x - 1:x + wide + 1] = True
            if k >= level:                                  # only its outline, until it's that loud
                f[y - 8:y + tall + 8, x + 1:x + wide - 1] = False
        elif k < level:
            f[y:y + tall, x:x + wide] = True
        else:
            f[y + tall // 2 - 2:y + tall // 2 + 2, x:x + wide] = True
