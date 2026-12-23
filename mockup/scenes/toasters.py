"""Flying toasters, after After Dark. Loops without a seam."""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from screen import W, H, DATA

S = 64                       # sprite size
WRAP_W, WRAP_H = 640, 480    # the sky repeats at this size, a bit bigger than the screen
FLAP = [0, 0, 1, 2, 3, 3, 2, 1]
FLAP_FRAMES = 4              # screen frames per wing position


def sprite(sheet, col, row):
    """(ink, mask): white pixels, and the whole silhouette including its black parts."""
    ink = sheet[row * S:row * S + S, col * S:col * S + S]
    # Thicken it so dotted outlines close up, flood the outside, then thin it back.
    pad = Image.fromarray(np.pad(ink, 3)).convert("L").filter(ImageFilter.MaxFilter(3))
    ImageDraw.floodfill(pad, (0, 0), 128)
    solid = Image.fromarray((np.asarray(pad) != 128).astype(np.uint8) * 255)
    mask = np.asarray(solid.filter(ImageFilter.MinFilter(3)))[3:-3, 3:-3] > 0
    return ink, mask | ink


class Toasters:
    name, fps = "toasters", 30
    box, enter, title = None, "iris", "Flying Toasters"      # full screen, so no window to zoom
    loading = "Warming up\u2026", None                       # the picture is a toaster, below
    frames = 320             # slow ones cross the wrapped sky once, fast ones twice

    def __init__(self, sample=False, when=None):
        im = np.asarray(Image.open(os.path.join(DATA, "flyingtoasters.png")).convert("RGBA"))
        sheet = (im[..., 3] > 0) & (im[..., 0] > 128)
        self.wings = [sprite(sheet, c, 2) for c in range(4)]
        self.toast = sprite(sheet, 0, 3)
        self.loading = self.loading[0], self.wings[0]
        rng = np.random.default_rng(1989)
        # back to front: (speed, toasters, slices)
        self.flock = [f for speed, n, t in ((1, 4, 3), (2, 4, 2)) for f in self._layer(rng, speed, n, t)]

    def _layer(self, rng, speed, toasters, slices):
        """Things at one speed keep their spacing forever, so space them out once."""
        spots = []
        while len(spots) < toasters + slices:
            x, y = int(rng.integers(WRAP_W)), int(rng.integers(WRAP_H))
            if all(max(min(abs(x - a), WRAP_W - abs(x - a)),
                       min(abs(y - b), WRAP_H - abs(y - b))) > S + 12 for a, b in spots):
                spots.append((x, y))
        return [(speed, i < toasters, x, y, int(rng.integers(len(FLAP) * FLAP_FRAMES)))
                for i, (x, y) in enumerate(spots)]

    def frame(self, i):
        f = np.zeros((H, W), bool)
        for speed, flies, x, y, phase in self.flock:
            x = (x - 2 * speed * i) % WRAP_W - S
            y = (y + 3 * speed * i // 2) % WRAP_H - S
            x0, x1, y0, y1 = max(x, 0), min(x + S, W), max(y, 0), min(y + S, H)
            if x0 >= x1 or y0 >= y1:
                continue
            ink, mask = self.wings[FLAP[(i + phase) // FLAP_FRAMES % len(FLAP)]] if flies else self.toast
            part = np.s_[y0 - y:y1 - y, x0 - x:x1 - x]
            area = f[y0:y1, x0:x1]
            area[mask[part]] = ink[part][mask[part]]
        return f
