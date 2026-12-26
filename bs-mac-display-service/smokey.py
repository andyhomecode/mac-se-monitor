"""Smokey Bear: his own face, from the Forest Service. getsmokey.py made it into dots."""
import functools
import os

import numpy as np
from PIL import Image

from screen import DATA


@functools.lru_cache(1)
def bear():
    """(ink, mask), with a white line around him, so there's an edge to him in the dark."""
    ink, mask = (np.pad(np.asarray(c) > 127, 4) for c in Image.open(os.path.join(DATA, "smokey.png")).split())
    edge = mask
    for _ in range(2):
        p = np.pad(edge, 1)
        edge = p[1:-1, 1:-1] | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
    return ink & mask | edge & ~mask, edge
