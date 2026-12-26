#!/usr/bin/env python3
"""Makes data/smokey.png, Smokey Bear's own face in black and white dots, from a color picture of it: python3 getsmokey.py smokey-in-color.png

Smokey and his picture belong to the U.S. Forest Service, and the law (18 U.S.C. 711) says who may use them to make money. This doesn't.
Black stays black. His fur's brown strokes and his hat are white, and what's shaded, on his cheek and the hat, is gray."""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from screen import DATA, bayer

WIDE = 240
COLORS = dict(black=(0, 0, 0), white=(255, 255, 255), yellow=(255, 207, 35), ochre=(212, 172, 30), brown=(184, 92, 0))


def main(path):
    im = Image.open(path).convert("RGB")
    around, key = im.copy(), (255, 0, 255)
    for c in ((0, 0), (im.width - 1, 0), (0, im.height - 1), (im.width - 1, im.height - 1)):
        if around.getpixel(c) != key:
            ImageDraw.floodfill(around, c, key, thresh=70)
    here = Image.fromarray(np.where((np.asarray(around) == key).all(-1), 0, 255).astype("uint8")).copy()
    ImageDraw.floodfill(here, (im.width // 2, im.height // 4), 128)                             # only him, and not the specks around him
    solid = np.asarray(here) == 128
    a = np.asarray(im).astype(int)
    kind = np.stack([((a - np.array(c)) ** 2).sum(-1) for c in COLORS.values()]).argmin(0)
    is_a = lambda *names: np.isin(kind, [list(COLORS).index(n) for n in names]) & solid
    grow = lambda m, f: np.asarray(Image.fromarray((m * 255).astype("uint8")).filter(f)) > 127
    cheek = grow(grow(is_a("brown"), ImageFilter.MinFilter(17)), ImageFilter.MaxFilter(23)) & is_a("brown")
    ys, xs = np.nonzero(solid)
    box = tuple(int(v) for v in (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
    tall = round(WIDE * (box[3] - box[1]) / (box[2] - box[0]))
    small = lambda m: np.asarray(Image.fromarray((m * 255).astype("uint8")).crop(box).resize((WIDE, tall), Image.LANCZOS)) / 255.
    light, shade, dim = small(is_a("white", "yellow", "ochre", "brown")) > .46, small(is_a("ochre")) > .5, small(cheek) > .5
    ink = light & ~(shade & ~bayer(np.full(light.shape, .62))) & ~(dim & ~bayer(np.full(light.shape, .42)))
    mask = small(solid) > .5
    Image.merge("LA", [Image.fromarray((m * 255).astype("uint8")) for m in (ink & mask, mask)]).save(os.path.join(DATA, "smokey.png"), optimize=True)


if __name__ == "__main__":
    main(sys.argv[1])
