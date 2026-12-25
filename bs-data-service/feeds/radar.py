"""Rain and snow over America: NEXRAD composites from the Iowa Environmental Mesonet.

Each picture is a gray PNG. A pixel is 0 for no echo; anything else is value * 0.5 - 32.5 dBZ."""
import functools
import io
import json
import os
import time

import numpy as np
from PIL import Image

import net
import pictures
from feeds import Feed

WMS = ("https://mesonet.agron.iastate.edu/cgi-bin/wms/nexrad/n0q-t.cgi?"
       "SERVICE=WMS&REQUEST=GetMap&VERSION=1.1.1&LAYERS=nexrad-n0q-wmst"
       "&SRS=EPSG:4326&FORMAT=image/png&TRANSPARENT=true"
       "&BBOX={bbox}&WIDTH={w}&HEIGHT={h}&TIME={t}")
SIZE = 512, 342                                             # the Mac's screen
HOURS, STEP = 3, 600                                        # how far back, and seconds between pictures
LATE = 600                                                  # seconds until a picture is ready
SCALE, OFFSET = .5, -32.5                                   # from a pixel to dBZ


@functools.cache
def _palette():
    """The colors in their pictures, sorted, and the value each stands for."""
    with open(os.path.join(os.path.dirname(__file__), "..", "data", "n0q_palette.json")) as f:
        pal = json.load(f)
    table = {}
    for i in range(1, 256):
        table.setdefault(tuple(pal[i * 3:i * 3 + 3]), i)
    keys = np.array([r * 65536 + g * 256 + b for r, g, b in table])
    vals, order = np.array(list(table.values())), np.argsort(keys)
    return keys[order], vals[order]


def values(png):
    """Their colored picture as an array of our values."""
    im = np.asarray(pictures.look(png).convert("RGBA")).astype(int)
    keys, vals = _palette()
    code = im[..., 0] * 65536 + im[..., 1] * 256 + im[..., 2]
    i = np.clip(np.searchsorted(keys, code), 0, len(keys) - 1)
    return np.where((keys[i] == code) & (im[..., 3] > 0), vals[i], 0).astype(np.uint8)


def gray_png(array):
    out = io.BytesIO()
    Image.fromarray(array).save(out, "PNG", optimize=True)
    return out.getvalue()


def answer(region, bbox, frames):
    return dict(as_of=frames[-1]["time"], region=region, bbox=dict(zip(("west", "south", "east", "north"), bbox)),
                width=SIZE[0], height=SIZE[1], dbz=dict(scale=SCALE, offset=OFFSET, nothing=0), frames=frames)


class Radar(Feed):
    source = "NWS NEXRAD, through the Iowa Environmental Mesonet"
    every, keep, replay = 300, 3600, True

    def __init__(self, name, region, bbox):
        self.name, self.region, self.bbox = name, region, bbox
        self.title = f"Radar, {region}"

    def fetch(self, store, when=None):
        end = int((when or time.time() - LATE) // STEP * STEP)
        frames, trouble = [], None
        for t in range(end - HOURS * 3600, end + 1, STEP):
            name = f"pictures/{self.name}/{time.strftime('%Y%m%dT%H%M', time.gmtime(t))}.png"
            try:
                if not store.has_picture(name):
                    found = net.png(net.get_many(WMS.format(bbox=",".join(map(str, self.bbox)), w=SIZE[0], h=SIZE[1],
                                                            t=time.strftime("%Y-%m-%dT%H:%M:00Z", time.gmtime(t)))))
                    store.picture(name, gray_png(values(found)))
                    time.sleep(.2)
            except (OSError, ValueError) as e:
                trouble = e
                continue
            frames.append(dict(time=t, picture=name))
        if not frames or frames[-1]["time"] != end:         # a gap further back is fine, but this must be news
            raise trouble
        return answer(self.region, self.bbox, frames)


FEEDS = [Radar("radar_newyork", "New York", (-78.542, 38.4, -69.458, 43.0)),
         Radar("radar_us", "United States", (-126.027, 21.55, -65.373, 53.65))]
