"""The Magic 8 Ball. Nobody asked it anything. It has an opinion anyway."""
import numpy as np

import art
import feeds
import icons
from paint import pen, plain, shape, words
from screen import H, W, bayer, font

FPS, SECONDS = 15, 15
SHAKE, TURN = 3 * FPS, 10                                   # frames of shaking, then of turning it over
R, CX, CY = 158, 256, 171


def in_triangle(text, f, tall):
    """The words broken to fit a triangle that points down: each line narrower than the last. None if they won't."""
    out, y, todo = [], 0, text.split()
    while todo:
        room = (tall - y - f.line - 8) * 1.1547 - 4             # how wide it is at the bottom of this line
        row = []
        while todo and f.getlength(" ".join(row + todo[:1])) <= room:
            row.append(todo.pop(0))
        if not row:
            return None
        out.append(" ".join(row))
        y += f.line
    return out


class Magic8:
    name, fps, seconds, frames = "magic8", FPS, SECONDS, FPS * SECONDS
    short_for, long_for, stays = 10, 22, True
    uses = needs = "magic8",
    box, enter, title = None, "iris", "Magic 8"
    loading = "Consulting the ball\u2026", art.bigger(icons.EIGHT)

    def __init__(self, sample=False, when=None):
        d, _, _ = feeds.facts("magic8", sample)
        gy, gx = np.mgrid[0:H, 0:W]
        away = np.hypot(gx - CX, gy - CY)
        shine = np.clip(1 - np.hypot(gx - CX + 70, gy - CY + 86) / 90, 0, 1) * .7
        rim = np.clip((away - 120) / 38, 0, 1) ** 3 * .45
        self.ball = np.where(away < R, bayer(np.clip(shine + rim, 0, .8)), False) | (abs(away - R) < 1.2)
        self.front = self.ball.copy()
        disc = np.hypot(gx - CX, gy - CY) < 74
        self.front[disc] = True
        with pen(self.front) as p:
            big = font(72, "New York", "bold")
            words(p, CX, CY - 46, "8", big, 0, .5)
        self.window = np.hypot(gx - CX, gy - CY) < 144
        text = plain(d["answer"])
        self.tall = 226
        for f in (font(36, "New York"), font(24, "New York"), font(18, "New York"), font(14, "New York", "bold"), font(12), font(12, "Geneva"), font(9, "Geneva")):
            rows = in_triangle(text, f, self.tall)
            if rows:
                break
        self.type, self.rows = f, rows or [text]

    def _answer(self, i):
        """The window, and the triangle floating up into it."""
        f = self.ball.copy()
        f[self.window] = False
        with pen(f) as d:
            d.ellipse((CX - 144, CY - 144, CX + 144, CY + 144), None, 1); d.ellipse((CX - 147, CY - 147, CX + 147, CY + 147), None, 1)
        k = np.clip((i - 4) / 20, 0, 1)
        bob = 3 * np.sin(i / 11) * (k == 1)
        half = self.tall * .57735
        top = CY - 88 + bob
        lean = .10 * np.sin(i / 14) * (1 - k) * 4
        points = [(CX - half * 1.0, top - lean * 40), (CX + half, top + lean * 40), (CX + lean * 60, top + self.tall)]
        face = shape(points) & self.window
        if k < 1:                                            # still deep in the murk
            f[face] = bayer(np.full((H, W), k * .9))[face]
        else:
            f[face] = True
            with pen(f) as d:
                y = top + 8
                for row in self.rows:
                    words(d, CX, y, row, self.type, 0, .5)
                    y += self.type.line
        if i < 90:                                           # bubbles
            with pen(f) as d:
                for n in range(7):
                    a = (i * (2 + n % 3) + n * 47) % 200
                    x, y, r = CX - 90 + n * 30 + 4 * np.sin(i / 5 + n), CY + 100 - a, 2 + n % 3
                    if np.hypot(x - CX, y - CY) < 134 and not face[int(y), int(x)]:
                        d.ellipse((x - r, y - r, x + r, y + r), 0, 1)
        return f

    def frame(self, i):
        if i < SHAKE:
            k = min(i, SHAKE - i) / SHAKE * 2
            f = np.roll(self.front, (round(14 * k * np.sin(i * 1.3)), round(46 * k * np.sin(i * 1.9))), (0, 1))
            if i > 6 and i < SHAKE - 6:
                with pen(f) as d:
                    for side in (-1, 1):
                        for n in range(3):
                            x = CX + side * (216 + n * 13)
                            d.arc((x - 40, CY - 60 + n * 8, x + 40, CY + 60 - n * 8), *((150, 210) if side < 0 else (-30, 30)), 1, 2)
            return f
        i -= SHAKE
        if i < TURN:                                         # it turns over: the 8 slides off the edge
            f = self.ball.copy()
            k = (i + 1) / TURN
            wide = 74 * np.cos(k * np.pi / 2)
            y = CY - np.sin(k * np.pi / 2) * (R - 6)
            with pen(f) as d:
                d.ellipse((CX - 74 * (1 - k * .4), y - wide, CX + 74 * (1 - k * .4), y + wide), 1)
            f[np.hypot(*np.ogrid[-CY:H - CY, -CX:W - CX]) > R + 1] = False
            return f
        return self._answer(i - TURN)
