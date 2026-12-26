#!/usr/bin/env python3
"""See scenes as they look from the couch: 10 feet from a 9-inch screen, which is about as wide as three fingers held at arm's length.

  python3 bs-mac-display-service/couch.py departures weather       sheets of pictures in bs-mac-display-service/out/couch/
  python3 bs-mac-display-service/couch.py                          all of them
  ... --sample            made-up data. Otherwise from $MAC_DATA, or --data
  ... --frames 12         how many moments of each, evenly spread
  ... --more              what a click shows, too

Each sheet has every moment twice: as it is, and shrunk to 200 dots and smoothed, which is about what's left of it over there.
If the small one can't be read, neither can the Mac."""
import argparse
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import feeds
from screen import H, W
from show import SCENES

OUT = os.path.join(HERE, "out", "couch")
FAR = 200                                                   # dots across, from over there


def moments(name, many, sample, more):
    try:
        s = SCENES[name](sample=sample)
        tag = " (made up)" if sample else ""
    except feeds.Nothing:
        s, tag = SCENES[name](sample=True), " (made up: nothing real right now)"
    for k in range(many):
        i = int((k + .8) / many * s.frames)
        yield f"{name}{tag}  {i / s.fps:.1f} of {s.frames / s.fps:.0f} s", s.frame(min(i, s.frames - 1))
    if more and hasattr(s, "stops"):
        many = min(many, s.stops())
        for n in range(many):
            yield f"{name}  click on {n + 1} of {s.stops()}", s.pick(n, True, 6, 5)


def sheet(job):
    name, many, sample, more, where = job
    feeds.WHERE = where
    try:
        shots = list(moments(name, many, sample, more))
    except Exception as e:
        return f"{name}: {type(e).__name__}: {e}"
    small = FAR * H // W
    cols, cell, deep = 3, W + 8, H + small + 24
    rows = -(-len(shots) // cols)
    im = Image.new("L", (cols * cell, rows * deep), 96)
    d = ImageDraw.Draw(im)
    for k, (words, f) in enumerate(shots):
        x, y = k % cols * cell + 4, k // cols * deep
        one = Image.fromarray(np.asarray(f) * np.uint8(255))
        d.text((x, y + 1), words, 255)
        im.paste(one, (x, y + 14))
        im.paste(one.resize((FAR, small), Image.LANCZOS), (x + (W - FAR) // 2, y + 18 + H))
    im.save(os.path.join(OUT, name + ".png"))
    return f"{name}: {len(shots)} pictures"


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("scenes", nargs="*")
    ap.add_argument("--sample", action="store_true")
    ap.add_argument("--more", action="store_true")
    ap.add_argument("--frames", type=int, default=6)
    ap.add_argument("--data", default=feeds.WHERE)
    a = ap.parse_args()
    if set(a.scenes) - set(SCENES):
        ap.error("scenes are: " + ", ".join(SCENES))
    os.makedirs(OUT, exist_ok=True)
    with ProcessPoolExecutor(6) as pool:
        for said in pool.map(sheet, [(n, a.frames, a.sample, a.more, a.data) for n in a.scenes or SCENES]):
            print(said, flush=True)
