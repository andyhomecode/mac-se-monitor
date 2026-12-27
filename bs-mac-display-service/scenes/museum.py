"""A few pictures from the Metropolitan Museum each day, in black and white, as MacPaint would have them: across a room with a famous sculpture in it, then with its card, and then up close."""
import random
import re

import numpy as np
from PIL import Image, ImageOps

import art
import cryptids
import feeds
import icons
from paint import black, fill, large, lines, paragraph, pen, shape, words
from scenes.rooms import ROOMS
from screen import H, W, atkinson, font

FPS, ROOM, WALL, NEAR, IN = 15, 5, 7, 10, 1.2               # seconds across the room, next to the card, up close, and to get there
EACH, VISIT = ROOM + WALL + NEAR, 3
FLOOR = 292


class Museum:
    name, fps = "museum", FPS
    turns, short_for, long_for = True, EACH, EACH * 4
    uses = needs = "museum",
    box, enter, title = None, "barn door", "Museum"
    loading = "Hanging the pictures\u2026", art.bigger(icons.FRAME)
    first, paged = -VISIT, True
    deck = []                                               # the rooms that haven't had a turn, shuffled
    settle, story = ROOM + WALL, True                       # by the wheel, as long in the room and at the card as ever

    def __init__(self, sample=False, when=None):
        d, _, _ = feeds.facts("museum", sample, when)
        self.works = []
        for p in d["pictures"]:
            try:
                im = feeds.picture(p["picture"]).convert("L")
                im.load()
                self.works.append((p, self._trimmed(ImageOps.autocontrast(im, 1))))
            except OSError as e:
                print("museum:", e, flush=True)
        if not self.works:
            raise feeds.Nothing
        self.walls, self.close, self.small, self.rooms = {}, {}, {}, {}
        self.visitor = cryptids.Somebody(10)
        self.frames, self.seconds = FPS * EACH * len(self.works), EACH * min(VISIT, len(self.works))

    def begin(self):
        Museum.first = (Museum.first + VISIT) % len(self.works)
        self.rooms.clear(); self.small.clear()              # other sculptures each time

    def _which(self, n):
        """The room this picture's in: the next in the deck, so every sculpture has its turn before one comes again."""
        if n not in self.rooms:
            if not Museum.deck:
                Museum.deck = random.sample(range(len(ROOMS)), len(ROOMS))
            self.rooms[n] = Museum.deck.pop()
        return ROOMS[self.rooms[n]]

    @staticmethod
    def _trimmed(im):
        """Without the bare paper around a print."""
        a = np.asarray(im, float)
        rows, cols = a.std(1) > 22, a.std(0) > 22
        if rows.sum() < 60 or cols.sum() < 60:
            return im
        y, x = np.flatnonzero(rows), np.flatnonzero(cols)
        box = max(x[0] - 4, 0), max(y[0] - 4, 0), min(x[-1] + 5, im.width), min(y[-1] + 5, im.height)
        return im.crop(box) if (box[2] - box[0]) * (box[3] - box[1]) > .3 * im.width * im.height else im

    @staticmethod
    def _dots(im, w, h):
        a = np.asarray(im.resize((w, h), Image.LANCZOS), float) / 255
        return atkinson(np.clip((a - .5) * 1.12 + .52, 0, 1) ** .9)

    def _room(self, n, t):
        """(a room with the picture at the other end of it, where the picture is)"""
        draw, (cx, cy), (most_w, most_h) = self._which(n)
        if n not in self.small:
            im = self.works[n][1]
            k = min((most_w - 24) / im.width, (most_h - 24) / im.height)
            self.small[n] = self._dots(im, round(im.width * k), round(im.height * k))
        dots = self.small[n]
        h, w = dots.shape
        x, y, f = cx - w // 2, cy - h // 2, draw(t)
        with pen(f) as d:
            d.rectangle((x - 9, y - 9, x + w + 13, y + h + 13), 0)
            d.rectangle((x - 12, y - 12, x + w + 9, y + h + 9), 1, 0); d.rectangle((x - 7, y - 7, x + w + 4, y + h + 4), 0); d.rectangle((x - 4, y - 4, x + w + 1, y + h + 1), 1)
        f[y - 1:y - 1 + h, x - 1:x - 1 + w] = dots
        who = self.visitor.now(t)
        if who:                                             # it's open late on Fridays, too
            pic = art.bigger(cryptids.look(who) if t > 2.6 else cryptids.look(who, "walk", 1), 2)
            art.stamp(f, pic if cx > W / 2 else cryptids.flipped(pic), (262 if cx > W / 2 else 250) - pic[0].shape[1] // 2, 338 - pic[0].shape[0])
        return f, (x - 12, y - 12, w + 22, h + 22)

    def _wall(self, n):
        """(the picture on the wall with its card next to it, where the picture is)"""
        if n in self.walls:
            return self.walls[n]
        p, im = self.works[n]
        k = min(262 / im.width, 226 / im.height)
        w, h = round(im.width * k), round(im.height * k)
        x, y = 28 + (262 - w) // 2, 30 + (226 - h) // 2
        f = np.ones((H, W), bool)
        fill(f, shape([(0, 0), (W, FLOOR)], "rectangle"), .16)
        with pen(f) as d:
            d.rectangle((0, FLOOR, W, FLOOR + 7), 1, 0)     # the skirting board, and the floor
            d.rectangle((0, FLOOR + 8, W, H), 0)
            for k in range(-9, 10):
                d.line((256 + k * 40, FLOOR + 8, 256 + k * 100, H), 1)
            d.line((0, FLOOR + 24, W, FLOOR + 24), 1)
            d.rectangle((x - 11, y - 11, x + w + 14, y + h + 14), 0)
            d.rectangle((x - 15, y - 15, x + w + 10, y + h + 10), 1, 0); d.rectangle((x - 9, y - 9, x + w + 4, y + h + 4), 0); d.rectangle((x - 5, y - 5, x + w, y + h), 1)
            cx, cw = 322, 178
            title = re.sub(r"\s*[\u2013\u2014]\s*", " - ", re.split(r"[(,;:]|, from", p["title"])[0]).strip()
            who = p["artist"] or p.get("culture") or p.get("department", "")
            d.rectangle((cx + 4, 34, cx + cw + 4, 266), 0); d.rectangle((cx, 30, cx + cw, 262), 1, 0)
            end = paragraph(d, cx + 12, 40, title, cw - 22, 116, (36, 24, 18, 14), 0)
            d.line((cx + 12, end + 6, cx + cw - 12, end + 6), 0)
            end = paragraph(d, cx + 12, end + 12, who, cw - 22, max(222 - end, 24), (24, 18, 14), 0)
            date = p["date"].replace("ca. ", "about ")
            if end < 232:
                large(d, cx + 12, 232, date, cw - 22, (24, 18, 14), 0)
        f[y - 2:y - 2 + h, x - 2:x - 2 + w] = self._dots(im, w, h)
        self.walls[n] = f, (x - 2, y - 2, w, h)
        return self.walls[n]

    def _near(self, n):
        """The picture filling the screen, and more of it off the edge."""
        if n not in self.close:
            im = self.works[n][1]
            k = max(W / im.width, H / im.height)
            self.close[n] = self._dots(im, max(round(im.width * k), W), max(round(im.height * k), H))
        return self.close[n]

    @staticmethod
    def _iris(f, box, t, view):
        """Closer: the view opens from where the picture is."""
        if t >= IN:
            return view.copy()
        q = (t / IN) ** 2 * (3 - 2 * t / IN)
        x, y, w, h = box
        f = f.copy()
        a, b, c, e = (round(p + (r - p) * q) for p, r in zip((x, y, x + w, y + h), (0, 0, W, H)))
        f[b:e, a:c] = view[b:e, a:c]
        return f

    def _draw(self, n, t):
        if t < ROOM:
            return self._room(n, t)[0]
        f, box = self._wall(n)
        t -= ROOM
        if t < WALL:
            return self._iris(*self._room(n, ROOM + t), t, f) if t < IN else f.copy()
        big, t = self._near(n), t - WALL
        bh, bw = big.shape
        k = min(max((t - IN - .8) / (NEAR - IN - 2.2), 0), 1)
        k = k * k * (3 - 2 * k)                             # slowly from one end of it to the other
        px, py = round((bw - W) * k), round((bh - H) * k)
        return self._iris(f, box, t, big[py:py + H, px:px + W])

    def frame(self, i):
        k, into = divmod(i, FPS * EACH)
        return self._draw((max(self.first, 0) + k) % len(self.works), into / FPS)

    # -- by hand: the wheel goes from room to room, and a click goes up close ----------------

    def stops(self):
        return len(self.works)

    def first_stop(self, i):
        return (max(self.first, 0) + i // (FPS * EACH)) % len(self.works)

    def pick(self, n, opened, t, age):
        return self._draw(n, min(ROOM + WALL + age, EACH - .1) if opened else min(age, ROOM + WALL - .1))
