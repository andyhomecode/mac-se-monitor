#!/usr/bin/env python3
"""Get the original Macintosh fonts, bit for bit, from Apple's April 1984 system disk (System 1.1).

  python3 mockup/getfonts.py               download the disk image and pull out the fonts
  python3 mockup/getfonts.py disk.img      use an image you already have

Writes mockup/data/fonts.npz, which stays out of git: the fonts are Apple's."""
import hashlib
import os
import struct
import sys
import urllib.parse
import urllib.request

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "data", "fonts.npz")
SHA256 = "b0a35cfb484dd91c70e5a5a16e382f1d1ec41b87b5f8ebeaddd8da643c8ce5ef"
URL = "https://archive.org/download/mac-os-system-1.1-finder-1.1g-macintosh-system-disk-apr-1984-3.5-400k/" + \
    urllib.parse.quote("Apple Mac OS (System 1.1 Finder 1.1g) (Macintosh System Disk) (Apr 1984) (3.5-400k)/System Disk.img")


def files(disk):
    """(name, resource fork) of each file on an MFS disk, the flat file system before HFS."""
    info = disk[1024:2048]
    if info[:2] != b"\xd2\xd7":
        raise SystemExit("not a 400K Macintosh (MFS) disk image")
    first, count, _, size = struct.unpack(">HHHI", info[14:24])
    start, = struct.unpack(">H", info[28:30])

    def after(n):                               # the block map packs two 12-bit numbers in 3 bytes
        i = 64 + (n - 2) * 3 // 2
        return info[i] << 4 | info[i + 1] >> 4 if n % 2 == 0 else (info[i] & 15) << 8 | info[i + 1]

    for block in range(first, first + count):
        q, end = block * 512, block * 512 + 512
        while q < end - 51 and disk[q] & 0x80:
            n, length = struct.unpack(">HI", disk[q + 32:q + 38])
            fork = b""
            while n > 1 and len(fork) < length:
                at = start * 512 + (n - 2) * size
                fork += disk[at:at + size]
                n = after(n)
            chars = disk[q + 50]
            yield disk[q + 51:q + 51 + chars].decode("mac_roman"), fork[:length]
            q += 51 + chars + (51 + chars) % 2


def resources(fork, want):
    """(id, name, data) of each resource of one type."""
    if len(fork) < 256:
        return
    data, rmap = struct.unpack(">II", fork[:8])
    types, names = (rmap + n for n in struct.unpack(">HH", fork[rmap + 24:rmap + 28]))
    for i in range(struct.unpack(">H", fork[types:types + 2])[0] + 1):
        kind, last, refs = struct.unpack(">4sHH", fork[types + 2 + i * 8:types + 10 + i * 8])
        if kind != want:
            continue
        for j in range(last + 1):
            at = types + refs + j * 12
            num, name, where = struct.unpack(">hhI", fork[at:at + 8])
            where = data + (where & 0xFFFFFF)
            size, = struct.unpack(">I", fork[where:where + 4])
            n = names + name
            yield (num, "" if name < 0 else fork[n + 1:n + 1 + fork[n]].decode("mac_roman"),
                   fork[where + 4:where + 4 + size])


def strike(b):
    """Unpack a FONT resource: one wide strip of all the glyphs, and tables for cutting it up."""
    first, last, _, _, _, _, height, table, ascent, descent, leading, words = struct.unpack(">12h", b[2:26])
    n = last - first + 3                        # the extra ones: the missing-character box, and the end
    strip = np.unpackbits(np.frombuffer(b, np.uint8, height * words * 2, 26)).reshape(height, -1).astype(bool)
    edges = np.frombuffer(b, ">u2", n, 26 + height * words * 2).astype(int)
    offsets = np.frombuffer(b, ">i2", n - 1, 16 + table * 2).astype(int)   # offset << 8 | width, or -1
    return dict(strip=strip, edges=edges, offsets=offsets,
                metrics=np.array([first, last, ascent, descent, leading]))


def main():
    if len(sys.argv) > 1:
        with open(sys.argv[1], "rb") as f:
            disk = f.read()
    else:
        print("downloading Apple's system disk, 400K, from archive.org")
        with urllib.request.urlopen(URL, timeout=60) as r:
            disk = r.read()
        if hashlib.sha256(disk).hexdigest() != SHA256:
            raise SystemExit("that isn't the disk image this was written for")
    fonts = [f for _, fork in files(disk) for f in resources(fork, b"FONT")]
    family = {num // 128: name for num, name, _ in fonts if num % 128 == 0}      # id = family * 128 + size
    out = {}
    for num, _, data in fonts:
        if num % 128:
            for key, value in strike(data).items():
                out[f"{family.get(num // 128) or 'Chicago'}-{num % 128}/{key}"] = value
    np.savez_compressed(OUT, **out)
    print("wrote", OUT)
    print(", ".join(sorted({k.split("/")[0] for k in out})))


if __name__ == "__main__":
    main()
