"""The airliner on approach to LGA flies past its window, then a dialog says who it is, until it clicks OK."""
import datetime as dt
import numpy as np
from PIL import Image, ImageDraw
from screen import W, H, canvas, bits, font, atkinson
import feeds
import macui
import sky

JW, JH = 236, 92


def jet():
    """Side view, nose left. Returns (ink, mask) as bool arrays."""
    ink, mask = Image.new("1", (JW, JH), 0), Image.new("1", (JW, JH), 0)
    d, m = ImageDraw.Draw(ink), ImageDraw.Draw(mask)

    def shape(pts, fill=1):
        m.polygon(pts, 1, 1)
        d.polygon(pts, fill, 0)

    shape([(176, 40), (206, 4), (224, 4), (216, 42)])                          # fin
    shape([(4, 52), (10, 45), (24, 38), (40, 35), (190, 35), (230, 40), (232, 44),
           (190, 58), (170, 62), (30, 62), (12, 59)])                          # body
    shape([(196, 44), (222, 44), (234, 54), (226, 55)])                        # tailplane
    shape([(92, 54), (124, 54), (166, 80), (152, 81)])                         # wing
    shape([(84, 64), (90, 61), (114, 61), (118, 66), (114, 74), (90, 74), (84, 71)])  # engine
    d.line((90, 62, 90, 73), 0)
    d.polygon([(14, 46), (24, 40), (30, 40), (30, 46)], 0)                     # cockpit
    for x in range(46, 186, 7):
        if x not in (102, 109):
            d.rectangle((x, 43, x + 2, 46), 0)
    for x in (37, 186):
        d.rectangle((x, 41, x + 5, 54), 1, 0)                                  # doors
    d.polygon([(186, 34), (207, 8), (212, 8), (199, 34)], 0)                   # tail stripe
    for x in (34, 128):                                                        # gear down
        d.line((x, 62, x, 72), 1); m.line((x, 62, x, 72), 1)
        for dd, v in ((m, 1), (d, 1)):
            dd.ellipse((x - 4, 71, x + 4, 79), v)
        d.ellipse((x - 1, 74, x + 1, 76), 0)
    return np.asarray(ink), np.asarray(mask)


class Plane:
    name, fps, frames = "plane", 30, 30 * 11
    SPEED = 4      # pixels per frame

    def __init__(self, sample=False, when=None):
        self.p = None
        if not sample:
            try:
                self.p = feeds.plane()
            except (OSError, ValueError) as e:
                print("plane:", e)
            if not self.p:
                print("plane: nobody on approach right now, so using a sample one")
        self.p = self.p or feeds.SAMPLE_PLANE
        self.ink, self.mask = jet()
        self.sky, self.city = self._sky(when or dt.datetime.now().astimezone()), self._city()
        self.boxes, self.box_at = self._dialog()
        self.desk = macui.desktop(("File", "Edit", "Airport", "Special"), icons=False)
        self.inside = macui.window(self.desk, 9, 27, W - 19, H - 35, "Approach to LaGuardia")

    def _sky(self, now):
        """Looking north from New York at the stars really up there now, day or night."""
        glow = np.clip((np.arange(H) - 215) / 300, 0, 1)[:, None] * np.ones((1, W))
        out = atkinson(glow)         # done once: the sky holds still
        stars = np.zeros((H, W), bool)
        sky.draw(stars, *sky.looking_north(now, 312, 4.6, 4.9))
        out[:245] |= stars[:245]
        return out

    def _city(self):
        """(ink, mask) twice the screen's width, so it can slide past."""
        rng = np.random.default_rng(11)
        ink, mask = np.zeros((H, W * 2), bool), np.zeros((H, W * 2), bool)

        def block(x, w, h, lit=.35):
            top = H - h
            mask[top:, x:x + w] = True
            ink[top:, x:x + w] = False
            ink[top, x:x + w] = ink[top:, x] = ink[top:, min(x + w, W * 2) - 1] = True
            for wy in range(top + 5, H - 3, 7):
                for wx in range(x + 4, x + w - 4, 5):
                    if rng.random() < lit:
                        ink[wy:wy + 3, wx:wx + 2] = True

        x = 0
        while x < W * 2 - 10:
            w = int(rng.integers(22, 52))
            block(x, min(w, W * 2 - x), int(rng.integers(24, 74)))
            x += w - 3
        for w, h in ((50, 84), (38, 104), (26, 116), (14, 126)):  # Empire State
            block(470 - w // 2, w, h, .5)
        ink[H - 150:H - 126, 470] = mask[H - 150:H - 126, 470] = True
        return ink, mask

    def _dialog(self):
        im, d = canvas()
        p = self.p
        flight = p["flight"]
        if flight[:3].isalpha():
            flight = flight[:3] + " " + flight[3:]
        where = p["city"] or p["origin"]
        lines = [" ".join(filter(None, (p["airline"], p["type"]))) or "Somebody",
                 f"from {where}" if where else "from who knows where",
                 f"{p['alt']:,} feet over Brooklyn"]
        w = int(max([d.textlength(flight, font(24))] + [d.textlength(s, font(12)) for s in lines])) + 100
        w, h = max(w, 270), 140
        macui.alert(d, w, h)
        icon = Image.new("1", (32, 32), 1)                          # jet from above
        i = ImageDraw.Draw(icon)
        i.polygon([(16, 0), (18, 3), (18, 11), (31, 20), (31, 23), (18, 18), (18, 26), (23, 30), (23, 31),
                   (16, 29), (9, 31), (9, 30), (14, 26), (14, 18), (1, 23), (1, 20), (14, 11), (14, 3)], 0)
        im.paste(icon, (22, 20))
        d.text((72, 14), flight, 0, font(24))
        for k, s in enumerate(lines):
            d.text((72, 46 + k * 18), s, 0, font(12))
        up, down = im.copy(), im
        macui.button(ImageDraw.Draw(up), w - 86, h - 36, 62, "OK")
        macui.button(d, w - 86, h - 36, 62, "OK", pressed=True)
        return [bits(q)[:h, :w] for q in (up, down)], ((W - w) // 2, 84)

    def frame(self, i):
        f = self.sky.copy()
        ink, mask = self.city
        s = min(i // 3, W)                                          # the city drifts past
        f = np.where(mask[:, s:s + W], ink[:, s:s + W], f)
        self._blit(f, W + 20 - i * self.SPEED, 72 + i // 8, i)
        view = f
        f = self.desk.copy()
        rows, cols = self.inside
        drop = H - rows.stop                                        # the picture's foot is the window's
        f[self.inside] = view[rows.start + drop:H, cols]
        # dialog zooms open once the jet's gone by, the way Finder windows did
        open_at = (W + 20 + JW) // self.SPEED - 20
        click, shut = self.frames - 20, self.frames - 13
        k = (i - open_at) / 8 if i < shut else 1 - (i - shut) / 8
        b, (x, y) = self.boxes[i >= click], self.box_at
        if k >= 1 and i < shut:
            f[y:y + b.shape[0], x:x + b.shape[1]] = b
        elif 0 < k <= 1:
            cx, cy = x + b.shape[1] / 2, y + b.shape[0] / 2
            for kk in (k, max(k - .25, .05)):
                hw, hh = b.shape[1] / 2 * kk, b.shape[0] / 2 * kk
                x0, x1, y0, y1 = int(cx - hw), int(cx + hw), int(cy - hh), int(cy + hh)
                f[y0, x0:x1] ^= True; f[y1, x0:x1] ^= True
                f[y0:y1, x0] ^= True; f[y0:y1, x1] ^= True
        return f

    def _blit(self, f, x, y, i):
        x0, x1 = max(x, 0), min(x + JW, W)
        if x0 >= x1:
            return
        part = np.s_[:, x0 - x:x1 - x]
        area = f[y:y + JH, x0:x1]
        area[self.mask[part]] = self.ink[part][self.mask[part]]
        bx, by = x + 110, y + 31                                    # beacon
        if i % 30 < 3 and 4 < bx < W - 4:
            f[by - 2:by + 3, bx] = f[by, bx - 3:bx + 4] = True
