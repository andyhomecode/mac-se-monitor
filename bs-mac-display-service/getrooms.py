"""Makes data/rooms/*.png: two rooms for the museum, from photographs. Gray, 512 x 342; the scene turns them into dots.

  python3 bs-mac-display-service/getrooms.py [folder with louvre.jpg and accademia.jpg, if they've been downloaded already]

- Winged Victory of Samothrace, in the Louvre, by Valeria Esparza Arias, CC0
  https://commons.wikimedia.org/wiki/File:Victoria_de_Samotracia_en_el_Museo_del_Louvre.jpg
- Michelangelo's David, in the Accademia, by Livioandronico2013, CC BY-SA 4.0 (so accademia.png is too)
  https://commons.wikimedia.org/wiki/File:Michelangelo%27s_David_2015.jpg"""
import io
import os
import sys
import urllib.request

import numpy as np
from PIL import Image, ImageFilter

from screen import H, W

FROM = "https://commons.wikimedia.org/wiki/Special:FilePath/"
LOUVRE, ACCADEMIA = "Victoria_de_Samotracia_en_el_Museo_del_Louvre.jpg", "Michelangelo%27s_David_2015.jpg"


def photo(folder, name, file):
    if folder:
        return Image.open(os.path.join(folder, name + ".jpg")).convert("L")
    ask = urllib.request.Request(FROM + file + "?width=960", headers={"User-Agent": "Mozilla/5.0 (compatible)"})
    return Image.open(io.BytesIO(urllib.request.urlopen(ask, timeout=60).read())).convert("L")


def placed(im, k, x, y):
    """The photo k times its size, with its top left corner at x, y. (gray, where it is)"""
    im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS).filter(ImageFilter.UnsharpMask(2, 120))
    g, there = Image.new("L", (W, H)), Image.new("L", (W, H))
    g.paste(im, (x, y)); there.paste(255, (x, y, x + im.width, y + im.height))
    return np.asarray(g, float) / 255, np.asarray(there) > 0


def louvre(im):
    """The top of the Daru staircase. The stones of the wall go on to the right, where the picture hangs."""
    g, there = placed(im, .372, -88, -72)
    g = np.clip((g - .76) * 1.9 + .66, 0, 1)                # the marble a little lighter than the wall
    wall = np.full((H, W), .8)
    for r, y in enumerate(range(-20, H, 38)):
        for x in range(r % 2 * 48, W, 96):
            wall[max(y, 0):y + 38, x:x + 2] = .3
        if y >= 0:
            wall[y:y + 2] = .3
    wall[272:] = .2                                         # the balustrade
    wall[272:276] = .95; wall[282:284] = .6
    ramp = np.clip((np.arange(W) - 236) / 26, 0, 1)[None] * np.ones((H, 1))    # where the photo turns into the drawing
    ramp[~there] = 1
    return g * (1 - ramp) + wall * ramp


def accademia(im):
    """In front of him, looking up."""
    g, _ = placed(im, 560 / im.width, -84, -46)
    g = np.pad(g[:, :474], ((0, 0), (0, W - 474)), "reflect")                   # the photo's a little too narrow
    return np.clip((g - .42) * 1.3 + .42, 0, 1)


if __name__ == "__main__":
    folder = sys.argv[1] if len(sys.argv) > 1 else ""
    to = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "rooms")
    os.makedirs(to, exist_ok=True)
    for name, make, file in (("louvre", louvre, LOUVRE), ("accademia", accademia, ACCADEMIA)):
        Image.fromarray((make(photo(folder, name, file)) * 255).astype(np.uint8)).save(os.path.join(to, name + ".png"), optimize=True)
