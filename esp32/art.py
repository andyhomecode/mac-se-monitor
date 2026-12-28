"""Makes src/art_data.h: the Chicago font, the Happy Mac and the bomb, for the screens an ESP32 draws by itself.
They come from the display service's own data, and stay out of git, since they're Apple's:  make art"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE + "/../bs-mac-display-service")
import numpy as np
import art, screen


def packed(name, a):
    """Rows top down, each padded to whole bytes, leftmost dot in the high bit."""
    b = np.packbits(np.asarray(a, bool), axis=1)
    return f"constexpr int {name}_W = {a.shape[1]}, {name}_H = {a.shape[0]};\nconst uint8_t {name}[] = {{{','.join(map(str, b.ravel()))}}};\n"


def list_of(name, kind, a):
    return f"const {kind} {name}[] = {{{','.join(str(int(v)) for v in a)}}};\n"


def piece(paint):
    """An extension: a piece of a jigsaw, 32 by 32, with something on it. Ours, after the one in System 7. (what's white, what's not clear)"""
    y, x = np.mgrid[0:32, 0:32]
    ball = lambda cx, cy, r: (x - cx) ** 2 + (y - cy) ** 2 <= r * r
    solid = (x <= 24) & (y >= 7)
    solid |= ball(12, 4, 4.2) | ball(27, 19, 4.2)           # a knob on top, and one on the right
    solid &= ~(ball(2, 19, 4.2) | ball(12, 29, 4.2))        # and the holes for the next ones'
    inside = solid.copy()                                   # all but its edge
    for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0)):
        inside &= np.roll(np.pad(solid, 1), (dy, dx), (0, 1))[1:-1, 1:-1]
    im = art.Image.fromarray(inside)
    paint(screen.ImageDraw.Draw(im))
    return np.asarray(im, bool), solid


def waves(d):
    for r in (9, 5):
        d.arc((15 - r, 21 - r, 15 + r, 21 + r), 220, 320, 0, 2)
    d.rectangle((14, 20, 16, 22), 0)


def joined(d):                                              # a Mac, and its cable going out through the knob
    d.rectangle((7, 10, 16, 23), 1, 0); d.rectangle((9, 12, 14, 16), 0); d.line((12, 20, 14, 20), 0)
    d.line((17, 19, 30, 19), 0); d.line((17, 20, 30, 20), 0)


f = screen.font(12, "Chicago")
light, shape = np.asarray(art.happy_mac("happy"), bool)             # and around the shape it's clear
out = "// Made by art.py. Apple's, so it stays out of git.\n#pragma once\n#include <cstdint>\nnamespace macse { namespace art {\n"
out += packed("FONT", f.strip) + list_of("EDGES", "int16_t", f.edges) + list_of("OFFSETS", "int16_t", f.offsets)
out += f"constexpr int FIRST = {f.first}, LAST = {f.last}, LINE = {f.line};\n"
for name, paint in (("WIFI", waves), ("JOINED", joined)):
    lit, solid = piece(paint)
    out += packed(name, lit) + packed(name + "_SHAPE", solid)
out += packed("HAPPY", light) + packed("SHAPE", shape) + packed("BOMB", ~np.asarray(art.Image.open(os.path.join(art.DATA, "bomb.png")).convert("1"), bool)) + "}}\n"
open(HERE + "/src/art_data.h", "w").write(out)
