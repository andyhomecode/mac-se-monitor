"""Rain over Japan, from the Japan Meteorological Agency.

Web map tiles. At zoom 4 a pixel is about 8 km and four tiles cover the country. Its colors are steps of rain,
in mm an hour; here each is turned into the dBZ of a typical rain that heavy, to match the American pictures."""
import calendar
import io
import json
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from PIL import Image

import net
from feeds import Feed
from feeds.radar import OFFSET, SCALE, SIZE, STEP, answer, gray_png

JMA = "https://www.jma.go.jp/bosai/jmatile/data/nowc/"
ZOOM, TILES_X, TILES_Y = 4, (13, 14), (5, 6)
RAIN = {(242, 242, 255): 18, (160, 210, 255): 29, (33, 140, 255): 36, (0, 65, 255): 42,
        (250, 245, 0): 45, (255, 153, 0): 49, (255, 40, 0): 52, (180, 0, 104): 55}


def under(bbox):
    """Which pixel of the joined tiles is under each pixel of the picture: (rows, columns)."""
    west, south, east, north = bbox
    w, h = SIZE
    world = 256 * 2 ** ZOOM
    lon = west + (np.arange(w) + .5) / w * (east - west)
    lat = np.radians(north - (np.arange(h) + .5) / h * (north - south))
    return (((1 - np.arcsinh(np.tan(lat)) / np.pi) / 2 * world).astype(int) - TILES_Y[0] * 256,
            ((lon + 180) / 360 * world).astype(int) - TILES_X[0] * 256)


def values(tiles, bbox):
    """tiles: rows of PNGs."""
    im = np.vstack([np.hstack([np.asarray(Image.open(io.BytesIO(p)).convert("RGBA")) for p in row]) for row in tiles])
    im = im[np.ix_(*under(bbox))]
    out = np.zeros(im.shape[:2], np.uint8)
    for color, dbz in RAIN.items():
        out[(im[..., :3] == color).all(-1) & (im[..., 3] > 0)] = round((dbz - OFFSET) / SCALE)
    return out


class Japan(Feed):
    name, title, source = "radar_japan", "Radar, Japan", "Japan Meteorological Agency"
    every, keep = 300, 3600
    bbox = 121.832, 29.7, 153.368, 46.3

    def fetch(self, store, when=None):
        times = sorted(t["validtime"] for t in json.loads(net.get(JMA + "targetTimes_N1.json")) if t["basetime"] == t["validtime"])
        frames, trouble = [], None
        with ThreadPoolExecutor(4) as pool:
            for t in times:
                unix = calendar.timegm(time.strptime(t, "%Y%m%d%H%M%S"))
                if unix % STEP:
                    continue
                name = f"pictures/{self.name}/{t[:8]}T{t[8:12]}.png"
                try:
                    if not store.has_picture(name):
                        tile = lambda at: net.png(net.get_many(f"{JMA}{t}/none/{t}/surf/hrpns/{ZOOM}/{at[0]}/{at[1]}.png"))
                        got = list(pool.map(tile, [(x, y) for y in TILES_Y for x in TILES_X]))
                        n = len(TILES_X)
                        store.picture(name, gray_png(values([got[k:k + n] for k in range(0, len(got), n)], self.bbox)))
                except (OSError, ValueError) as e:
                    trouble = e
                    continue
                trouble = None
                frames.append(dict(time=unix, picture=name))
        if trouble or not frames:                           # trouble is only left over if the last one failed
            raise trouble or ValueError("no pictures listed")
        return answer("Japan", self.bbox, frames)


FEEDS = [Japan()]
