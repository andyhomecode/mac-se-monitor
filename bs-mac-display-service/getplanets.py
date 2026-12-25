"""Makes data/planets/*.png and data/constellations.json, for the Planetarium.

  python3 bs-mac-display-service/getplanets.py

- The photographs are NASA's, all in the public domain, from Wikimedia Commons (PHOTOS says which). Gray, on black, 236 dots square;
  the scene turns them into dots.
- The constellations' figures and names are from d3-celestial, copyright (c) 2015 Olaf Frohn, under the BSD 3-Clause License, which is in
  data/constellations-LICENSE.txt. https://github.com/ofrohn/d3-celestial"""
import io
import json
import os
import time
import urllib.parse
import urllib.request

import numpy as np
from PIL import Image, ImageFilter, ImageOps

from screen import DATA

SIZE = 236
PHOTOS = {"sun": "The Sun by the Atmospheric Imaging Assembly of NASA's Solar Dynamics Observatory - 20100819.jpg", "mercury": "Mercury in true color.jpg",
          "venus": "Venus globe.jpg", "earth": "The Earth seen from Apollo 17.jpg", "mars": "Mars Valles Marineris.jpeg", "jupiter": "Jupiter by Cassini-Huygens.jpg",
          "saturn": "Saturn during Equinox.jpg", "uranus": "Uranus2.jpg", "neptune": "Neptune Full.jpg", "pluto": "Pluto in True Color - High-Res.jpg"}
CELESTIAL = "https://raw.githubusercontent.com/ofrohn/d3-celestial/master/"


def get(url):
    ask = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible)"})
    return urllib.request.urlopen(ask, timeout=60).read()


def planet(name, im):
    """Trimmed to the planet, and square."""
    im = im.convert("L")
    a = np.asarray(im, float)
    y, x = (np.flatnonzero((a > 34).mean(k) > .01) for k in (1, 0))
    im = im.crop((x[0], y[0], x[-1] + 1, y[-1] + 1))
    im = ImageOps.contain(im, (SIZE - 12, SIZE - 12), Image.LANCZOS).filter(ImageFilter.UnsharpMask(2, 110))
    a = np.asarray(ImageOps.autocontrast(im, .5), float) / 255
    if name == "uranus":                                    # there's nothing on it to see, so it's at least round
        v, u = np.mgrid[-1:1:a.shape[0] * 1j, -1:1:a.shape[1] * 1j]
        a = a * np.clip(1.02 - .75 * np.hypot(u + .3, v + .25) ** 2 * .6, .12, 1)
    out = np.zeros((SIZE, SIZE))
    y, x = (SIZE - a.shape[0]) // 2, (SIZE - a.shape[1]) // 2
    out[y:y + a.shape[0], x:x + a.shape[1]] = a
    return Image.fromarray((out * 255).astype("uint8"))


def constellations():
    """{short name: dict(name, rank (1 is easiest to see), at: [ra, dec], lines: [[[ra, dec], ...], ...])}"""
    figures = {f["id"]: f["geometry"]["coordinates"] for f in json.loads(get(CELESTIAL + "data/constellations.lines.json"))["features"]}
    out = {}
    for f in json.loads(get(CELESTIAL + "data/constellations.json"))["features"]:
        if f["id"] in figures:
            p = f["properties"]
            spot = lambda q: [round(q[0] % 360, 2), round(q[1], 2)]
            out[f["id"]] = dict(name=p["name"], rank=int(p["rank"]), at=spot(f["geometry"]["coordinates"]), lines=[[spot(q) for q in run] for run in figures[f["id"]]])
    return out


if __name__ == "__main__":
    os.makedirs(os.path.join(DATA, "planets"), exist_ok=True)
    for name, file in PHOTOS.items():
        im = Image.open(io.BytesIO(get("https://commons.wikimedia.org/wiki/Special:FilePath/" + urllib.parse.quote(file) + "?width=500")))
        planet(name, im).save(os.path.join(DATA, "planets", name + ".png"), optimize=True)
        time.sleep(1)
    with open(os.path.join(DATA, "constellations.json"), "w") as f:
        json.dump(constellations(), f, separators=(",", ":"), ensure_ascii=False)
    with open(os.path.join(DATA, "constellations-LICENSE.txt"), "wb") as f:
        f.write(get(CELESTIAL + "LICENSE"))
