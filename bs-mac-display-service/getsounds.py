#!/usr/bin/env python3
"""Get the four sounds of a Macintosh SE, and the icon for them, sample for sample, from Apple's April 1987 system disk (System 4.1).

  python3 bs-mac-display-service/getsounds.py               download the disk image and pull out the sounds
  python3 bs-mac-display-service/getsounds.py disk.img      use an image you already have

Writes Simple Beep, Clink-Klank, Boing (the disk says Bong) and Monkey in bs-mac-display-service/data/sounds/, and the Control Panel's icon for Sound in data/loudspeaker.npz. They stay out of git: they're Apple's.
System 6.0.8 has the very same ones. Any other .wav in that folder can be played, too: the later ones there came from Andy's collection."""
import hashlib
import io
import os
import struct
import sys
import urllib.parse
import urllib.request
import wave

import numpy as np

from getfonts import resources

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "sounds")
NAMES = {1: "Simple Beep", 2: "Clink-Klank", 3: "Boing", 4: "Monkey"}
SHA256 = "0d64e78dfa78af74398c9d3641824bd1892d5623dc17d0d80e656fda6bc2d1fb"
FOLDER = "Apple Mac OS (System 4.1 Finder 5.5) (System Tools 2.0) (Apr 1987) (3.5-800k)/System Tools 2.0.img"
URL = "https://archive.org/download/mac-os-system-4.1-finder-5.5-system-tools-2.0-apr-1987-3.5-800k/" + urllib.parse.quote(FOLDER)
NOTE, REST, FREQ, AMP, TIMBRE, WAIT, SOUND, BUFFER = 40, 41, 42, 43, 44, 10, 80, 81               # the Sound Manager's commands, as far as these four use them
RATE = 22255                                                # what the Mac plays at


def files(disk):
    """(name, resource fork) of each file on an HFS disk that isn't in too many pieces for its catalog entry."""
    info = disk[1024:1186]
    if info[:2] != b"BD":
        raise SystemExit("not an 800K Macintosh (HFS) disk image")
    size, = struct.unpack(">I", info[20:24])
    start = struct.unpack(">H", info[28:30])[0] * 512

    def read(extents):
        return b"".join(disk[start + at * size:start + (at + n) * size] for at, n in struct.iter_unpack(">HH", extents))
    tree = read(info[150:162])
    node, wide = struct.unpack(">I", tree[24:28])[0], struct.unpack(">H", tree[32:34])[0]
    while node:                                 # the leaves, one after another
        b = tree[node * wide:(node + 1) * wide]
        many, = struct.unpack(">H", b[10:12])
        at = struct.unpack(f">{many + 1}H", b[wide - 2 * many - 2:])[::-1]
        for k in range(many):
            r = b[at[k]:at[k + 1]]
            body = r[(r[0] + 2) // 2 * 2:]
            if r[0] and body[:1] == b"\2":
                yield r[7:7 + r[6]].decode("mac_roman"), read(body[86:98])[:struct.unpack(">I", body[36:40])[0]]
        node, = struct.unpack(">I", b[:4])


def recording(b, at):
    """(samples from -1 to 1, how many a second) of a sampled sound's header, and what follows it."""
    _, many, rate = struct.unpack(">3I", b[at:at + 12])
    return np.frombuffer(b[at + 22:at + 22 + many], np.uint8) / 128. - 1, rate / 65536


def play(b):
    """What a format 1 'snd ' does: (samples, how many a second)."""
    kinds, = struct.unpack(">H", b[2:4])
    at = 4 + 6 * kinds
    many, = struct.unpack(">H", b[at:at + 2])
    out, sound, rate, hz, loud, bent, phase = [], None, RATE, 440, 1, 0, 0
    for what, one, two in struct.iter_unpack(">HHi", b[at + 2:at + 2 + 8 * many]):
        what &= 0x7FFF
        if what == BUFFER:
            return recording(b, two)
        if what == SOUND:
            sound, rate = recording(b, two)
        elif what == NOTE:                      # a recording, faster or slower: middle C is as it was
            step = 2 ** ((two - 60) / 12)
            k = (np.arange(int(one / 2000 * rate)) * step).astype(int)
            out.append(sound[k[k < len(sound)]])
        elif what == REST:
            out.append(np.zeros(int(one / 2000 * rate)))
        elif what == TIMBRE:                    # from a sine to a square wave
            bent = one / 255
        elif what == FREQ:
            hz = 440 * 2 ** ((two - 69) / 12)
        elif what == AMP:
            loud = one / 255
        elif what == WAIT:                      # half milliseconds, like the others
            n = int(one / 2000 * rate)
            wave_ = np.sin(2 * np.pi * (phase + hz * np.arange(n) / rate))
            out.append(loud * np.clip(wave_ / (1 - bent), -1, 1))
            phase = (phase + hz * n / rate) % 1
        else:
            raise SystemExit(f"a command we don't know: {what}")
    return np.concatenate(out), rate


def wav(samples, rate):
    """As an 8-bit WAV, as good as they ever were."""
    keep = io.BytesIO()
    with wave.open(keep, "wb") as w:
        w.setparams((1, 1, round(rate), 0, "NONE", ""))
        w.writeframes(np.clip(np.round(samples * 128 + 128), 0, 255).astype(np.uint8).tobytes())
    return keep.getvalue()


def main():
    if len(sys.argv) > 1:
        with open(sys.argv[1], "rb") as f:
            disk = f.read()
    else:
        with urllib.request.urlopen(URL, timeout=60) as r:
            disk = r.read()
    if hashlib.sha256(disk).hexdigest() != SHA256:
        raise SystemExit("that's not the disk we know")
    found = dict(files(disk))
    icon, = (b for num, _, b in resources(found["Sound"], b"ICN#") if num == -4064)
    ink, mask = np.unpackbits(np.frombuffer(icon[:256], np.uint8)).reshape(2, 32, 32) == 1
    np.savez(os.path.join(os.path.dirname(OUT), "loudspeaker.npz"), ink=~ink & mask, mask=mask | ink)               # the waves aren't in its mask
    os.makedirs(OUT, exist_ok=True)
    for num, name, b in resources(found["System"], b"snd "):
        samples, rate = play(b)
        with open(os.path.join(OUT, NAMES[num] + ".wav"), "wb") as f:
            f.write(wav(samples, rate))
        print(f"{NAMES[num]}: {len(samples) / rate:.2f} seconds, {rate:.0f} a second")


if __name__ == "__main__":
    main()
