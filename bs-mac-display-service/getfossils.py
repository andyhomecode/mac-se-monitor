"""Get data/fossils/: engravings of fossils, and how they were pictured in 1893, for the Geology app. Only needed once; the files are in git.

From two books that are long out of copyright, by way of Project Gutenberg: H. Alleyne Nicholson, "The Ancient Life-History of the Earth", 1877 (https://www.gutenberg.org/ebooks/14279), and
H. N. Hutchinson, "Extinct Monsters", 1893, with plates by J. Smit and skeletons after O. C. Marsh (https://www.gutenberg.org/ebooks/42584)."""
import io
import os
import urllib.request
import zipfile

from PIL import Image, ImageOps

from screen import DATA

BOOKS = dict(a=14279, b=42584)
URL = "https://www.gutenberg.org/cache/epub/{0}/pg{0}-h.zip"
SIZE, SCENE = (300, 196), (512, 342)                        # as large as a fossil gets, and a plate: the whole screen
FAINT = "trilobite", "triceratops", "stegosaurus", "brontosaurus", "mammoth", "lepidodendron", "platysomus", "archaeopteryx"         # thin lines, for more ink
# name: (book, file, what part of it, 0 to 1, or None)
CUTS = {
    "trilobite": ("a", "fig031.jpg", (0, 0, .352, .69)), "horncoral": ("a", "fig043.jpg", None), "eurypterus": ("b", "fig_02.png", (.57, .02, 1, 1)), "pterichthys": ("a", "fig104.jpg", None),
    "lepidodendron": ("a", "fig110.jpg", None), "platysomus": ("a", "fig137.jpg", None), "footprint": ("a", "fig148a.jpg", None), "ammonite": ("a", "fig170.jpg", (0, 0, .59, 1)),
    "ichthyosaur": ("b", "fig_03.png", None), "stegosaurus": ("b", "fig_25.png", None), "brontosaurus": ("b", "fig_09.png", None), "archaeopteryx": ("a", "fig181.jpg", None),
    "triceratops": ("b", "fig_30.png", None), "iguanodon": ("b", "fig_21.png", None), "nummulites": ("a", "fig010.jpg", None), "brontops": ("b", "fig_45.png", None),
    "deinotherium": ("a", "fig246.jpg", None), "mammoth": ("b", "fig_52.png", None), "mastodon": ("b", "fig_54.png", None), "megatherium": ("a", "fig260.jpg", None)}
PLATES = dict(eurypterus="plate_i", ichthyosaur="plate_ii", stegosaurus="plate_x", brontosaurus="plate_iv", triceratops="plate_xi", iguanodon="plate_vii", brontops="plate_xv", mammoth="plate_xx",
              mastodon="plate_xxi", megatherium="plate_xviii")


def books(folder=None):
    """{book: {file: its bytes}}"""
    out = {}
    for k, n in BOOKS.items():
        here = folder and os.path.join(folder, f"{n}.zip")
        if here and os.path.exists(here):
            with open(here, "rb") as f:
                raw = f.read()
        else:
            with urllib.request.urlopen(urllib.request.Request(URL.format(n), headers={"User-Agent": "Mozilla/5.0 (compatible)"}), timeout=120) as r:
                raw = r.read()
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            out[k] = {os.path.basename(i.filename): z.read(i) for i in z.infolist() if i.filename.endswith((".jpg", ".png"))}
    return out


def clean(im):
    """White paper, black ink."""
    im = ImageOps.autocontrast(im.convert("L"), (1, 12))
    return im.point(lambda v: 255 if v > 226 else round(v * 255 / 226))


if __name__ == "__main__":
    import sys
    have, to = books(sys.argv[1] if len(sys.argv) > 1 else None), os.path.join(DATA, "fossils")
    os.makedirs(to, exist_ok=True)
    for name, (book, file, part) in CUTS.items():
        im = Image.open(io.BytesIO(have[book][file])).convert("L")
        if part:
            im = im.crop([round(p * (im.width, im.height)[k % 2]) for k, p in enumerate(part)])
        im = clean(im)
        im = im.crop(ImageOps.invert(im.point(lambda v: 255 if v > 200 else 0)).getbbox())
        im.thumbnail(SIZE, Image.LANCZOS) if im.width > SIZE[0] or im.height > SIZE[1] else None
        if name in FAINT:
            im = im.point(lambda v: round(255 * (v / 255) ** 2.6))
        im.save(os.path.join(to, name + ".png"), optimize=True)
    for name, file in PLATES.items():
        im = clean(Image.open(io.BytesIO(have["b"][file + ".png"])))
        ImageOps.fit(im, SCENE, Image.LANCZOS, .012).save(os.path.join(to, name + "_1893.png"), optimize=True)
