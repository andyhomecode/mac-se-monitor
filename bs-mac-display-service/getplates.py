"""Get data/plates.npz: where the continents were, every five million years for the last 600, and where New York was. Only needed once; the file is in git.

From the GPlates Web Service (https://gws.gplates.org, by EarthByte, University of Sydney), with the model of Merdith and others, 2021
(https://doi.org/10.1016/j.earscirev.2020.103477, CC BY 4.0). They're today's coasts, carried back: where the sea was in those days is another matter."""
import concurrent.futures
import json
import os
import urllib.request

import numpy as np
from PIL import Image, ImageDraw

from screen import DATA

URL = "https://gws.gplates.org/reconstruct/{}/?time={}&model=MERDITH2021{}"
STEP, OLDEST, WIDE, TALL = 5, 600, 720, 360
NEW_YORK = -73.98, 40.72


def get(what, when, more=""):
    for k in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(URL.format(what, when, more), headers={"User-Agent": "Mozilla/5.0 (compatible)"}), timeout=90) as r:
                return json.load(r)
        except (OSError, ValueError):
            if k == 3:
                raise


def rings(shape):
    kind, c = shape["type"], shape["coordinates"]
    return [c[0]] if kind == "Polygon" else [p[0] for p in c] if kind == "MultiPolygon" else []


def one(when):
    im = Image.new("1", (WIDE, TALL), 0)
    d = ImageDraw.Draw(im)
    for f in get("coastlines_low", when)["features"]:
        for ring in rings(f["geometry"]):
            if len(ring) > 2 and max(p[0] for p in ring) - min(p[0] for p in ring) < 359.9:
                d.polygon([((x + 180) * 2, (90 - y) * 2) for x, y in ring], 1, 1)
            elif len(ring) > 2:                              # round a pole, and so along the edge
                d.polygon([((x + 180) * 2, (90 - y) * 2) for x, y in ring], 1, 1)
    at = get("reconstruct_points", when, "&points={},{}".format(*NEW_YORK))["coordinates"][0]
    print(when, at, flush=True)
    return np.packbits(np.asarray(im)), at


if __name__ == "__main__":
    times = list(range(0, OLDEST + 1, STEP))
    with concurrent.futures.ThreadPoolExecutor(3) as pool:
        found = list(pool.map(one, times))
    np.savez_compressed(os.path.join(DATA, "plates.npz"), land=np.array([f[0] for f in found]), york=np.array([f[1] for f in found], "f4"), step=STEP)
