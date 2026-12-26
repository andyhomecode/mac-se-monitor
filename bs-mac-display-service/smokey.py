"""A bear in a ranger's hat, with a shovel. He's drawn here, after the posters."""
import functools

import numpy as np
from PIL import Image, ImageDraw

from creatures import smooth
from screen import bayer

W, H, FINE = 236, 342, 3


@functools.lru_cache(4)
def bear(blink=False):
    """(ink, mask), standing at the left edge, cut off at the bottom."""
    im, solid, lines = Image.new("L", (W * FINE, H * FINE), 0), Image.new("L", (W * FINE, H * FINE), 0), Image.new("L", (W * FINE, H * FINE), 0)
    d, m, l = ImageDraw.Draw(im), ImageDraw.Draw(solid), ImageDraw.Draw(lines)
    up = lambda pts: [(x * FINE, y * FINE) for x, y in pts]

    def shape(points, tone, line=True):
        p = up(smooth(points))
        d.polygon(p, tone); m.polygon(p, 255)
        if line:
            l.polygon(p, 0)
            l.line(p + p[:2], 255, 2 * FINE, "curve")

    def oval(x, y, a, b, tone, line=True):
        box = [(x - a) * FINE, (y - b) * FINE, (x + a) * FINE, (y + b) * FINE]
        d.ellipse(box, tone); m.ellipse(box, 255)
        if line:
            l.ellipse(box, 0, 255, 2 * FINE)

    def stroke(points, wide=2):
        l.line(up(smooth(points, False)), 255, round(wide * FINE), "curve")
    FUR, LIGHT, HAT, JEANS = 82, 225, 190, 120
    # the shovel, behind his paw
    d.rectangle([202 * FINE, 96 * FINE, 209 * FINE, H * FINE], 235); m.rectangle([200 * FINE, 94 * FINE, 211 * FINE, H * FINE], 255); l.rectangle([200 * FINE, 94 * FINE, 211 * FINE, H * FINE], None, 255, 2 * FINE)
    shape([(191, 96), (188, 60), (196, 34), (206, 22), (216, 34), (224, 60), (221, 96)], 250)
    stroke([(206, 40), (206, 90)])
    # body and arms
    shape([(46, 200), (30, 240), (24, 300), (30, 360), (176, 360), (180, 300), (172, 240), (156, 200), (100, 184)], FUR)
    shape([(70, 214), (60, 256), (66, 292), (102, 300), (138, 292), (144, 256), (132, 214), (102, 204)], 118, False)
    shape([(28, 296), (100, 306), (176, 296), (184, 330), (182, 370), (22, 370), (20, 330)], JEANS)
    d.rectangle([22 * FINE, 296 * FINE, 182 * FINE, 311 * FINE], 235); l.rectangle([22 * FINE, 296 * FINE, 182 * FINE, 311 * FINE], None, 255, 2 * FINE)
    d.rectangle([86 * FINE, 292 * FINE, 118 * FINE, 316 * FINE], 255); l.rectangle([86 * FINE, 292 * FINE, 118 * FINE, 316 * FINE], None, 255, 2 * FINE)
    shape([(42, 206), (18, 236), (8, 280), (14, 316), (34, 318), (42, 284), (58, 244)], FUR)
    shape([(156, 204), (178, 214), (204, 232), (224, 222), (224, 200), (208, 192), (190, 196), (168, 190)], FUR)
    oval(206, 206, 17, 16, FUR)
    for y in (199, 207, 214):
        stroke([(194, y), (206, y - 2), (216, y)], 1.6)
    # his head
    oval(50, 92, 17, 17, FUR); oval(154, 92, 17, 17, FUR); oval(50, 94, 8, 8, 150, False); oval(154, 94, 8, 8, 150, False)
    shape([(102, 72), (60, 82), (42, 122), (46, 164), (70, 196), (102, 206), (134, 196), (158, 164), (162, 122), (144, 82)], FUR)
    shape([(102, 134), (76, 146), (68, 170), (80, 192), (102, 200), (124, 192), (136, 170), (128, 146)], LIGHT)
    shape([(102, 138), (86, 142), (86, 152), (102, 163), (118, 152), (118, 142)], 0, False)
    oval(94, 145, 4, 2, 200, False)
    stroke([(102, 162), (102, 174)], 2.4); stroke([(80, 172), (90, 180), (102, 174), (114, 180), (124, 172)], 2.6)
    for x in (78, 126):
        if blink:
            stroke([(x - 9, 124), (x, 128), (x + 9, 124)], 3)
        else:
            oval(x, 124, 9.5, 8, 255, False); oval(x, 125, 4.6, 5.6, 0, False); oval(x + 1.6, 122.6, 1.6, 1.6, 255, False)
        stroke([(x - 13, 112 if x < 100 else 108), (x, 105), (x + 13, 108 if x < 100 else 112)], 4)
    # and the hat
    shape([(4, 92), (30, 84), (102, 78), (174, 84), (200, 92), (180, 101), (102, 96), (24, 101)], HAT)
    shape([(52, 84), (56, 50), (72, 26), (90, 22), (102, 30), (114, 22), (132, 26), (148, 50), (152, 84), (102, 90)], HAT)
    stroke([(102, 30), (100, 46), (102, 56)]); stroke([(76, 32), (82, 46), (80, 56)], 1.6); stroke([(128, 32), (122, 46), (124, 56)], 1.6)
    p = up([(52, 70), (102, 77), (152, 70), (153, 84), (102, 91), (51, 84)])
    d.polygon(p, 20)
    small = lambda a: np.asarray(a.resize((W, H), Image.BOX))
    tone, where, line = small(im) / 255., small(solid) > 127, small(lines) > 100
    ink = bayer(tone) & where
    gy, gx = np.mgrid[:H, :W]
    fur = where & (abs(tone - FUR / 255) < .02)             # his fur has a grain to it
    ink[fur] = ((gx * 2 + gy + (3 * np.sin(gy / 9)).astype(int)) % 6 < 1)[fur]
    ink &= ~line
    face = Image.new("1", (W, H), 0)                        # SMOKEY, on the hat's band
    from paint import words
    from screen import font
    f = ImageDraw.Draw(face)
    f.fontmode = "1"
    words(f, 102, 73, "SMOKEY", font(12, "Chicago"), 1, .5)
    ink |= np.asarray(face)
    edge = where.copy()
    for _ in range(2):
        p = np.pad(edge, 1)
        edge = p[1:-1, 1:-1] | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
    rim = edge & ~where
    return ink | rim, edge
