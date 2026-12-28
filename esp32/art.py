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


f = screen.font(12, "Chicago")
light, shape = np.asarray(art.happy_mac("happy"), bool)             # and around the shape it's clear
out = "// Made by art.py. Apple's, so it stays out of git.\n#pragma once\n#include <cstdint>\nnamespace macse { namespace art {\n"
out += packed("FONT", f.strip) + list_of("EDGES", "int16_t", f.edges) + list_of("OFFSETS", "int16_t", f.offsets)
out += f"constexpr int FIRST = {f.first}, LAST = {f.last}, LINE = {f.line};\n"
out += packed("HAPPY", light) + packed("SHAPE", shape) + packed("BOMB", ~np.asarray(art.Image.open(os.path.join(art.DATA, "bomb.png")).convert("1"), bool)) + "}}\n"
open(HERE + "/src/art_data.h", "w").write(out)
