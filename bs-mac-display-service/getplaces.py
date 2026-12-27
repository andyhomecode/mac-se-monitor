"""Get data/places/: photographs of places, for Dr. Gneiss's vacation slides in the Geology app. Only needed once; the files are in git.

From the Library of Congress (the Detroit Publishing Company, and Carol M. Highsmith), NASA and the U.S. Geological Survey, and Wikimedia Commons: all in the public domain, except two that are credited
in the README: the San Andreas Fault, by John Wiley (CC BY 3.0), and Shiprock, by Bowie Snodgrass (CC BY 2.0). All are cropped and made gray."""
import io
import json
import os
import time
import urllib.parse
import urllib.request

from PIL import Image, ImageFilter, ImageOps

from screen import DATA

SIZE = (504, 208)                                           # as big as the window
LOC, HIGH = "https://tile.loc.gov/storage-services/service/pnp/", "https://tile.loc.gov/image-services/iiif/service:pnp:highsm:"
DET = LOC + "det/4a"
# name: (where from, its left and right edges and its middle from top to bottom, 0 to 1, how light: under 1 is lighter)
PICTURES = {
    "sideling": ("Sideling Hill-East Side.jpg", .24, .86, .55, .7), "himalaya": ("nasa:iss008e13304", 0, 1, .32, .8), "ridges": ("nasa:iss074e0315614", 0, 1, .5, 1), "blueridge": ("Rainy Blue Ridge-27527.jpg", 0, 1, .42, .7),
    "clove": (DET + "10000/4a16000/4a16800/4a16872v.jpg", .05, .94, .52, .9), "tetons": (HIGH + "14200:14252/full/pct:25/0/default.jpg", 0, 1, .55, .75), "canyon": (DET + "30000/4a31000/4a31500/4a31593v.jpg", .02, .98, .53, 1.4),
    "iceland": ("Iceland Rift.JPG", 0, 1, .42, .9), "redsea": ("nasa:sts109-708-024", 0, 1, .74, .85), "andreas": ("Aerial-SanAndreas-CarrizoPlain.jpg", 0, 1, .5, .8), "palisades": (DET + "20000/4a23000/4a23400/4a23401v.jpg", .07, .75, .5, .8),
    "tower": ("Devils Tower CROP.jpg", 0, 1, .33, .8), "dome": (LOC + "cph/3c30000/3c36000/3c36200/3c36268v.jpg", .09, .94, .43, 1.1), "shiprock": ("Shiprock.snodgrass3.jpg", 0, 1, .42, .85),
    "causeway": (LOC + "pcrd/1b10000/1b11000/1b11400/1b11479v.jpg", .05, .97, .45, .75), "helens": ("MSH80 eruption mount st helens 05-18-80.jpg", 0, 1, .57, .8), "crater": ("Barringer Crater aerial photo by USGS.jpg", 0, 1, .62, .7),
    "mohonk": (DET + "00000/4a06000/4a06700/4a06748v.jpg", .05, .94, .48, .8), "gap": (DET + "20000/4a27000/4a27300/4a27345v.jpg", .06, .93, .38, .8), "dover": (LOC + "ppmsc/08300/08355v.jpg", .02, .98, .38, .9),
    "niagara": (DET + "20000/4a26000/4a26500/4a26545v.jpg", .08, .92, .45, .9)}


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible)"}), timeout=60) as r:
        return r.read()


def photograph(source):
    if source.startswith("http"):
        return get(source)
    if source.startswith("nasa:"):
        files = [i["href"] for i in json.loads(get("https://images-api.nasa.gov/asset/" + source[5:]))["collection"]["items"]]
        return get(next(h for size in ("~large.jpg", "~medium.jpg", "~orig.jpg") for h in files if h.endswith(size)).replace("http:", "https:").replace(" ", "%20"))
    time.sleep(3)                                                                              # Wikimedia asks for patience
    return get("https://commons.wikimedia.org/wiki/Special:FilePath/" + urllib.parse.quote(source) + "?width=1280")


def slide(raw, x0, x1, middle, light):
    im = Image.open(io.BytesIO(raw)).convert("L")
    w = (x1 - x0) * im.width
    h = w * SIZE[1] / SIZE[0]
    y = min(max(middle * im.height - h / 2, 0), im.height - h)
    im = ImageOps.autocontrast(im.crop((round(x0 * im.width), round(y), round(x1 * im.width), round(y + h))).resize(SIZE, Image.LANCZOS), 1)
    return im.point(lambda v: round(255 * (v / 255) ** light)).filter(ImageFilter.UnsharpMask(2, 90, 2))


if __name__ == "__main__":
    to = os.path.join(DATA, "places")
    os.makedirs(to, exist_ok=True)
    for name, (source, *how) in PICTURES.items():
        slide(photograph(source), *how).save(os.path.join(to, name + ".png"), optimize=True)
