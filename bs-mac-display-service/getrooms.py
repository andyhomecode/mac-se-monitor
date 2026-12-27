"""Makes data/rooms/*.png: two rooms for the museum, from photographs, and the statues for the halls we've drawn. All gray; the scene turns them
into dots.

  python3 bs-mac-display-service/getrooms.py [folder with louvre.jpg, accademia.jpg, laocoon.jpg..., for the ones downloaded already]
  python3 bs-mac-display-service/getrooms.py folder laocoon pieta        only these

The statues are in data/rooms/statues.json: what's on the plinth, which hall, and whose photograph. They're cut out of it with rembg, which is only
needed here (pip install "rembg[cpu]" scipy). Wikimedia wants it slow: a photo every 6 seconds, and a wait when it says so.

- Winged Victory of Samothrace, in the Louvre, by Valeria Esparza Arias, CC0
  https://commons.wikimedia.org/wiki/File:Victoria_de_Samotracia_en_el_Museo_del_Louvre.jpg
- Michelangelo's David, in the Accademia, by Livioandronico2013, CC BY-SA 4.0 (so accademia.png is too)
  https://commons.wikimedia.org/wiki/File:Michelangelo%27s_David_2015.jpg"""
import io
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps

from screen import H, W

FROM = "https://commons.wikimedia.org/wiki/Special:FilePath/"
LOUVRE, ACCADEMIA = "Victoria_de_Samotracia_en_el_Museo_del_Louvre.jpg", "Michelangelo%27s_David_2015.jpg"


def photo(folder, name, file):
    """The photo, from the folder or from Commons. Put in the folder too, if there is one."""
    kept = folder and os.path.join(folder, name + ".jpg")
    if not kept or not os.path.exists(kept):
        ask = urllib.request.Request(FROM + file + "?width=1280", headers={"User-Agent": "Mozilla/5.0 (compatible)"})
        while True:
            time.sleep(6)
            try:
                got = urllib.request.urlopen(ask, timeout=60).read()
                break
            except urllib.error.HTTPError as e:
                if e.code != 429:
                    raise
                time.sleep(int(e.headers.get("Retry-After") or 60))
        if not kept:
            return Image.open(io.BytesIO(got))
        with open(kept, "wb") as f:
            f.write(got)
    return ImageOps.exif_transpose(Image.open(kept))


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


MOST_W, MOST_H = 236, 258                                  # of a statue, on the screen


def statue(im, session, tone, box=None, whole=None, add=(), drop=(), solid=False):
    """Cut out, as large as it's shown: its grays, and where it is. tone: how light it is altogether, 0 to 1.

    box: the part of the photo to use, left, top, right and bottom from 0 to 1. whole: "arch" keeps all of that, instead of cutting it out,
    and "light" keeps what isn't black. add: outlines of what was missed. drop: boxes with somebody in them. solid: no holes. All from 0 to 1."""
    from rembg import remove
    from scipy import ndimage
    im = im.convert("RGB")
    im.thumbnail((1280, 1280))
    w, h = im.size
    if whole == "light":
        there = np.asarray(im.convert("L").filter(ImageFilter.GaussianBlur(1))) > 26
    elif whole:
        there = np.ones((h, w), bool)
    else:
        there = np.asarray(remove(im, session=session, only_mask=True)) > 127
    there = Image.fromarray(there)
    d = ImageDraw.Draw(there)
    for outline in add:
        d.polygon([(x * w, y * h) for x, y in outline], 1)
    for l, t, r, b in drop:
        d.rectangle((l * w, t * h, r * w, b * h), 0)
    there = np.array(there)
    if solid:
        there = ndimage.binary_fill_holes(there)
    if box:
        l, t, r, b = (round(v * s) for v, s in zip(box, im.size * 2))
        im, there = im.crop((l, t, r, b)), there[t:b, l:r].copy()
    if whole == "arch":
        h, w = there.shape
        y, x = np.mgrid[:h, :w]
        there[(y < w / 2) & (np.hypot(x - w / 2, y - w / 2) > w / 2)] = False
    parts, n = ndimage.label(there)                         # without the crumbs
    size = ndimage.sum(there, parts, range(1, n + 1))
    there = np.isin(parts, 1 + np.flatnonzero(size > .02 * size.max()))
    g = np.asarray(im.convert("L"), float) / 255
    low, high = np.percentile(g[there], (2, 98))
    g = np.where(there, np.clip((g - low) / (high - low), 0, 1), np.median(g[there]))
    y, x = np.flatnonzero(there.any(1)), np.flatnonzero(there.any(0))
    inside = np.s_[y[0]:y[-1] + 1, x[0]:x[-1] + 1]
    g, there = (Image.fromarray((a[inside] * 255.).astype(np.uint8)) for a in (g, there))
    k = min(MOST_W / g.width, MOST_H / g.height)
    size = round(g.width * k), round(g.height * k)
    g, there = np.asarray(g.resize(size, Image.LANCZOS).filter(ImageFilter.UnsharpMask(2, 130)), float) / 255, there.resize(size, Image.LANCZOS)
    a, b, body = .15, 6., np.asarray(there) > 100
    for _ in range(30):                                     # as light as it should be
        q = (a * b) ** .5
        a, b = (q, b) if (g[body] ** q).mean() > tone else (a, q)
    return Image.merge("LA", (Image.fromarray((g ** q * 255).astype(np.uint8)), there))


def credits(statues):
    """Whose photographs they are, for people to read."""
    rows = ["# The statues' photographs", "", "Made by `getrooms.py` from `../statues.json`. Each is cut out of a photograph on Wikimedia Commons, made gray and small.",
            "The ones from a CC BY-SA photograph have its license too.", "", "| Statue | Photograph by | License |", "| --- | --- | --- |"]
    for s in statues:
        page = "https://commons.wikimedia.org/wiki/File:" + urllib.parse.quote(s["photo"].replace(" ", "_"))
        what = s["license"]
        if what.startswith("CC BY"):
            kind, version = what[3:].lower().rsplit(" ", 1)
            what = f"[{what}](https://creativecommons.org/licenses/{kind}/{version}/)"
        rows.append(f"| [{s['name']}, {s['by']}]({page}) | {s['photographer']} | {what} |")
    return "\n".join(rows) + "\n"


if __name__ == "__main__":
    folder, only = sys.argv[1] if len(sys.argv) > 1 else "", sys.argv[2:]
    to = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "rooms")
    os.makedirs(os.path.join(to, "statues"), exist_ok=True)
    for name, make, file in (("louvre", louvre, LOUVRE), ("accademia", accademia, ACCADEMIA)):
        if not only or name in only:
            Image.fromarray((make(photo(folder, name, file).convert("L")) * 255).astype(np.uint8)).save(os.path.join(to, name + ".png"), optimize=True)
    from rembg import new_session
    from scenes.rooms import DARK
    session = new_session("isnet-general-use")
    with open(os.path.join(to, "statues.json"), encoding="utf-8") as f:
        statues = json.load(f)
    for s in statues:
        if not only or s["file"] in only:
            # marble's mostly white, and bronze is mostly black
            im = photo(folder, s["file"], urllib.parse.quote(s["photo"]))
            how = {k: s[k] for k in ("box", "whole", "add", "drop", "solid") if k in s}
            cut = statue(im, session, s.get("tone", .74 if s["hall"] in DARK else .36), **how)
            cut.save(os.path.join(to, "statues", s["file"] + ".png"), optimize=True)
            print(s["name"], flush=True)
    with open(os.path.join(to, "statues", "README.md"), "w", encoding="utf-8") as f:
        f.write(credits(statues))
