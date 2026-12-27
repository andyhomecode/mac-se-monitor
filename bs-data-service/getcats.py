"""Makes data/cats/ out of photographs from the Library of Congress, which knows of no restrictions on them. It's been run already, so this is only for making them again.

python3 -I getcats.py FOLDER, with the photographs in it, named by their numbers there. Most are by Harry Whittier Frees, 1914, who dressed kittens up
for picture postcards, and waited for them to hold still. And in 1887 Eadweard Muybridge took 24 pictures of a cat running (plates 717 and on, of "Animal Locomotion"),
which become running_cat.png in the display's own data, since that cat runs across its screen."""
import json
import os
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "data", "cats")
SIZE = 640
# what it's called here: (its file there, its title, year, who took it, what part of it, in thousandths, or None for what's inside the edge of a glass plate)
FREES, HARRIS = "Harry Whittier Frees", "Harris & Ewing"
PICTURES = {
    "acrobats": ("the-acrobats", "The Acrobats", 1914, FREES, None), "aviator": ("the-aviator", "The Aviator", 1914, FREES, None), "bedtime": ("ready-for-bed", "Ready for Bed", 1914, FREES, None),
    "birthday": ("the-birthday-cake", "The Birthday Cake", 1914, FREES, None), "bowling": ("ten-pins", "Ten Pins", 1914, FREES, None), "breakdown": ("the-breakdown", "The Breakdown", 1914, FREES, None),
    "cook": ("the-cook", "The Cook", 1914, FREES, None), "dishes": ("washing-dishes", "Washing Dishes", 1914, FREES, None), "dive": ("ready-for-a-dive", "Ready for a Dive", 1914, FREES, None),
    "entangled": ("the-entanglement", "The Entanglement", 1914, FREES, None), "express": ("the-fast-express", "The Fast Express", 1914, FREES, None), "fire": ("fire", "Fire!", 1914, FREES, None),
    "hungry": ("a-hungry-bunch", "A Hungry Bunch", 1914, FREES, None), "joyride": ("a-joy-ride", "A Joy-Ride", 1914, FREES, None), "laundry": ("hanging-up-the-wash", "Hanging Up the Wash", 1914, FREES, None),
    "mischief": ("mischief-makers", "Mischief Makers", 1915, FREES, None), "outing": ("the-outing", "The Outing", 1914, FREES, None), "patient": ("the-nurse", "The Nurse", 1914, FREES, None),
    "picnic": ("the-picnic", "The Picnic", 1914, FREES, None), "planting": ("planting-time", "Planting Time", 1914, FREES, None), "pump": ("pumping", "Pumping", 1915, FREES, None),
    "ride": ("pick-a-pack", "Pick-a-Pack", 1914, FREES, None), "swing": ("swinging", "Swinging", 1914, FREES, None), "telephone": ("making-a-date", "Making a Date", 1914, FREES, None),
    "wedding": ("the-wedding", "The Wedding", 1914, FREES, None),
    "basket": ("2016892724", "Two Kittens at the White House", 1923, HARRIS, (150, 100, 900, 960)), "breakfast": ("2016890324", "Breakfast", 1934, HARRIS, (200, 150, 960, 880)),
    "pair": ("2016892680", "Two Cats", 1923, HARRIS, (130, 200, 860, 800)), "cat-show": ("93502603", "The Cat Show, Washington", 1920, "National Photo Company", (90, 90, 920, 940)),
    "lindbergh": ("92520559", "Lindbergh and Patsy", 1927, "", (298, 160, 640, 518))}


def inside(im):
    """Without the plate's edge: a white line, and then black."""
    w, h = im.size
    return im.crop((round(w * .062), round(h * .062), round(w * .925), round(h * .925)))


ROWS = (221, 287), (306, 376), (393, 463), (478, 546)       # where its four rows of six are on the plate, and its columns
COLUMNS = 154, 270, 386, 503, 620, 736, 851
EACH, BIG = (116, 66), 2


def running(plate):
    """Twenty-four cats on a sheet, six to a row, in gray, with nothing around them."""
    sheet = Image.new("LA", (EACH[0] * BIG * 6, EACH[1] * BIG * 4), (255, 0))
    for r, (top, foot) in enumerate(ROWS):
        for c, left in enumerate(COLUMNS[:6]):
            im = ImageOps.autocontrast(plate.crop((left + 3, top, COLUMNS[c + 1] - 1, top + EACH[1])), cutoff=1).resize(((COLUMNS[c + 1] - left - 4) * BIG, EACH[1] * BIG), Image.LANCZOS)
            dark = im.filter(ImageFilter.GaussianBlur(1.5)).point(lambda v: 255 if v < 118 else 0)
            w, h = im.size
            best = None                                     # the largest dark thing in it is the cat
            for y in range(h // 3, h * 3 // 4, 8):
                for x in range(w // 4, w * 3 // 4, 12):
                    if dark.getpixel((x, y)) == 255:
                        one = dark.copy()
                        ImageDraw.floodfill(one, (x, y), 128)
                        one = one.point(lambda v: 255 if v == 128 else 0)
                        size = one.histogram()[255]
                        if not best or size > best[0]:
                            best = size, one
                        dark = ImageChops.subtract(dark, one)
            sheet.paste(Image.merge("LA", (im, best[1])), (c * EACH[0] * BIG, r * EACH[1] * BIG))
    return sheet


if __name__ == "__main__":
    there, about = sys.argv[1], {}
    os.makedirs(OUT, exist_ok=True)
    for name, (file, title, year, who, part) in PICTURES.items():
        im = Image.open(os.path.join(there, file + ".jpg")).convert("L")
        w, h = im.size
        im = im.crop(tuple(round(v * s / 1000) for v, s in zip(part, (w, h, w, h)))) if part else inside(im)
        im = ImageOps.autocontrast(im, cutoff=1)
        im.thumbnail((SIZE, SIZE), Image.LANCZOS)
        im.save(os.path.join(OUT, name + ".jpg"), quality=86)
        about[name] = dict(title=title, year=year, who=who, width=im.width, height=im.height)
    with open(os.path.join(OUT, "pictures.json"), "w") as f:
        json.dump(about, f, indent=0)
    running(Image.open(os.path.join(there, "98514094.jpg")).convert("L")).save(os.path.join(HERE, "..", "bs-mac-display-service", "data", "running_cat.png"), optimize=True)
