"""QR codes, for the address that came with a notice. A telephone can read one off the screen. This does byte mode, versions 1 to 10, at level L: up to 271 letters."""
import functools

import numpy as np

# For each version, level L: how many error correction bytes in each block, and how many bytes of data in each of its blocks
BLOCKS = {1: (7, [19]), 2: (10, [34]), 3: (15, [55]), 4: (20, [80]), 5: (26, [108]), 6: (18, [68] * 2), 7: (20, [78] * 2), 8: (24, [97] * 2), 9: (30, [116] * 2), 10: (18, [68] * 2 + [69] * 2)}
MIDDLES = {1: (), 2: (6, 18), 3: (6, 22), 4: (6, 26), 5: (6, 30), 6: (6, 34), 7: (6, 22, 38), 8: (6, 24, 42), 9: (6, 26, 46), 10: (6, 28, 50)}       # of the small squares
MASKS = (lambda y, x: (y + x) % 2, lambda y, x: y % 2, lambda y, x: x % 3, lambda y, x: (y + x) % 3, lambda y, x: (y // 2 + x // 3) % 2,
         lambda y, x: y * x % 2 + y * x % 3, lambda y, x: (y * x % 2 + y * x % 3) % 2, lambda y, x: ((y + x) % 2 + y * x % 3) % 2)

EXP = [1]
for _ in range(254):                                        # the field that the error correction is done in
    EXP.append(EXP[-1] << 1 ^ (0x11d if EXP[-1] & 128 else 0))
LOG = {v: k for k, v in enumerate(EXP)}


def _times(a, b):
    return EXP[(LOG[a] + LOG[b]) % 255] if a and b else 0


def _extra(data, many):
    """Reed and Solomon's bytes for a block."""
    maker = [1]
    for k in range(many):
        maker = [a ^ _times(b, EXP[k]) for a, b in zip(maker + [0], [0] + maker)]
    left = list(data) + [0] * many
    for k in range(len(data)):
        lead = left[k]
        for n, m in enumerate(maker):
            left[k + n] ^= _times(m, lead)
    return left[-many:]


def _check(value, maker, bits):
    """A value with its check bits after it, as the format and the version have them."""
    left = value << bits
    while left.bit_length() > bits:
        left ^= maker << left.bit_length() - maker.bit_length()
    return value << bits | left


def _penalty(q):
    """How hard it'd be to read, by the standard's four rules."""
    score, n = 0, len(q)
    for m in (q, q.T):
        for row in m.astype(int):
            edges = np.flatnonzero(np.diff(row)) + 1
            runs = np.diff(np.r_[0, edges, n])
            score += int((runs[runs >= 5] - 2).sum())
            line = "".join(map(str, row))
            for bad in ("10111010000", "00001011101"):
                score += 40 * sum(line.startswith(bad, k) for k in range(n - 10))
    a = q.astype(int)
    boxes = a[:-1, :-1] + a[1:, :-1] + a[:-1, 1:] + a[1:, 1:]
    return score + 3 * int(((boxes == 0) | (boxes == 4)).sum()) + 10 * int(abs(q.mean() * 100 - 50) // 5)


@functools.lru_cache(32)
def code(text):
    """The squares, True where black, without the white edge of 4 that it needs. None if the text's too long."""
    body = text.encode()
    version = next((v for v, (_, blocks) in BLOCKS.items() if len(body) + (3 if v > 9 else 2) <= sum(blocks)), None)
    if not version:
        return None
    many, blocks = BLOCKS[version]
    room = sum(blocks)
    bits = "0100" + format(len(body), "016b" if version > 9 else "08b") + "".join(format(b, "08b") for b in body)
    bits += "0" * min(4, room * 8 - len(bits))
    bits += "0" * (-len(bits) % 8)
    data = [int(bits[k:k + 8], 2) for k in range(0, len(bits), 8)]
    data += [(236, 17)[k % 2] for k in range(room - len(data))]
    parts, at = [], 0
    for long in blocks:
        parts.append(data[at:at + long])
        at += long
    extras = [_extra(p, many) for p in parts]
    stream = [p[k] for k in range(max(blocks)) for p in parts if k < len(p)] + [e[k] for k in range(many) for e in extras]

    n = 17 + 4 * version
    q, taken = np.zeros((n, n), bool), np.zeros((n, n), bool)
    for y, x in ((0, 0), (0, n - 7), (n - 7, 0)):           # the three large squares
        taken[max(y - 1, 0):y + 8, max(x - 1, 0):x + 8] = True
        q[y:y + 7, x:x + 7] = True
        q[y + 1:y + 6, x + 1:x + 6] = False
        q[y + 2:y + 5, x + 2:x + 5] = True
    for y in MIDDLES[version]:
        for x in MIDDLES[version]:
            if not taken[y, x]:
                taken[y - 2:y + 3, x - 2:x + 3] = q[y - 2:y + 3, x - 2:x + 3] = True
                q[y - 1:y + 2, x - 1:x + 2] = False
                q[y, x] = True
    for line, used in ((q[6], taken[6]), (q[:, 6], taken[:, 6])):
        line[8:n - 8], used[8:n - 8] = np.arange(8, n - 8) % 2 == 0, True
    form = [(8, k) for k in (0, 1, 2, 3, 4, 5, 7, 8)] + [(k, 8) for k in (7, 5, 4, 3, 2, 1, 0)], [(n - 1 - k, 8) for k in range(7)] + [(8, n - 8 + k) for k in range(8)]
    for y, x in form[0] + form[1] + [(n - 8, 8)]:
        taken[y, x] = True
    if version > 6:
        said = _check(version, 0x1f25, 12)
        for k in range(18):
            y, x = k // 3, n - 11 + k % 3
            q[y, x] = q[x, y] = said >> k & 1
            taken[y, x] = taken[x, y] = True

    spots, x, up = [], n - 1, True                          # up and down in columns of two, from the right
    while x > 0:
        x -= x == 6
        for y in range(n - 1, -1, -1) if up else range(n):
            spots += [(y, c) for c in (x, x - 1) if not taken[y, c]]
        x, up = x - 2, not up
    flow = "".join(format(b, "08b") for b in stream).ljust(len(spots), "0")
    for (y, x), bit in zip(spots, flow):
        q[y, x] = bit == "1"
    gy, gx = np.mgrid[0:n, 0:n]
    best = None
    for k, mask in enumerate(MASKS):
        tried = q ^ ((mask(gy, gx) == 0) & ~taken)
        said = format(_check(1 << 3 | k, 0x537, 10) ^ 0x5412, "015b")          # 1: level L
        for way in form:
            for (y, x), bit in zip(way, said):
                tried[y, x] = bit == "1"
        tried[n - 8, 8] = True
        score = _penalty(tried)
        if best is None or score < best[0]:
            best = score, tried
    return best[1]


def picture(text, wide):
    """A frame's worth of it, True where white, no wider than that and in whole dots, with its edge. None if there's no room."""
    q = code(text)
    if q is None or wide < len(q) + 8:
        return None
    k = wide // (len(q) + 8)
    return ~np.pad(q, 4).repeat(k, 0).repeat(k, 1)
