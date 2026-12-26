"""Little problems in arithmetic, set by an owl with a calculator for a stomach. A cousin of 1976's Little Professor.

The sum goes up on the blackboard and stays there long enough to work out before the owl gives the answer. By hand, a click gives it."""
import numpy as np

import art
import feeds
import icons
from paint import black, large, paragraph, pen, plain, words
from screen import H, W, font

FPS, EACH, MOST, THINK = 12, 9, 6, 5                         # seconds for each, how many, and seconds to think
KEYS = "7 8 9 \u00f7 4 5 6 x 1 2 3 - 0 ? = +".split()
X, Y, KW, KH = 52, 208, 34, 28                              # the keypad
BOARD = 254, 14, 506, 300


class Arithmetic:
    name, fps = "arithmetic", FPS
    turns, long_for = True, property(lambda self: EACH * len(self.sums))
    uses = needs = "arithmetic",
    box, enter, title = None, "iris", "Arithmetic"
    loading = "Sharpening pencils\u2026", art.bigger(icons.OWL)

    def __init__(self, sample=False, when=None):
        d, _, _ = feeds.facts("arithmetic", sample)
        self.sums = [(plain(p["ask"].replace("\u2212", "-").replace("\u00d7", "x")), plain(p["answer"].replace("\u2212", "-")), plain((p["why"] or "").replace("\u00d7", "x"))) for p in d["problems"][:2 * MOST]]
        self.frames, self.seconds = FPS * EACH * len(self.sums), EACH * min(MOST, len(self.sums))
        f = black()
        with pen(f) as p:
            # The owl
            p.polygon([(18, 70), (8, 28), (54, 46), (190, 46), (236, 28), (226, 70), (236, 330), (8, 330)], 1)
            p.ellipse((2, 292, 242, 360), 1)
            p.polygon([(122, 4), (204, 26), (122, 48), (40, 26)], 1, 0); p.polygon([(74, 38), (74, 52), (170, 52), (170, 38), (122, 50)], 1, 0)
            p.line([(122, 26), (192, 34), (192, 58)], 0, 2); p.ellipse((188, 56, 196, 68), 0)
            p.polygon([(114, 120), (130, 120), (122, 138)], 0)
            p.rectangle((34, 144, 210, 192), 0); p.rectangle((38, 148, 206, 188), None, 1)
            for x, y in ((30, 206), (214, 206), (28, 240), (216, 240), (28, 274), (216, 274)):       # feathers
                p.arc((x - 9, y - 9, x + 9, y + 9), 10, 170, 0, 2)
            p.rectangle((X - 6, Y - 6, X + 4 * 36 + 2, Y + 4 * 30 + 2), None, 0)
            for n, key in enumerate(KEYS):
                self._key(p, n, False)
            # The blackboard
            x0, y0, x1, y1 = BOARD
            p.rectangle(BOARD, 1); p.rectangle((x0 + 7, y0 + 7, x1 - 7, y1 - 7), 0)
            p.rectangle((x0, y1 + 1, x1, y1 + 7), 1); p.rectangle((440, y1 - 4, 462, y1), 1); p.line((x0 + 16, y1 + 8, x0 + 8, 342), 1, 4); p.line((x1 - 16, y1 + 8, x1 - 8, 342), 1, 4)
        self.still = f

    @staticmethod
    def _key(p, n, down):
        x, y = X + n % 4 * 36, Y + n // 4 * 30
        p.rectangle((x, y, x + KW - 2, y + KH - 4), int(not down), 0); p.line((x + 1, y + KH - 3, x + KW - 2, y + KH - 3), 0, 2)
        words(p, x + KW // 2 - 1, y + 6, KEYS[n], font(12), int(down), .5)

    def _draw(self, k, i, typed):
        """The owl and a sum, with this much of its answer in."""
        ask, answer, why = self.sums[k]
        f, shown, either = self.still.copy(), typed == answer, " or " in ask
        with pen(f) as d:
            look = [(-8, 3), (8, 3), (0, 6), (10, -2)][i // 10 % 4] if not shown else (9, 0)
            for x in (74, 170):                              # eyes behind big round glasses
                d.ellipse((x - 32, 64, x + 32, 128), 1, 0); d.ellipse((x - 30, 66, x + 30, 126), None, 0); d.ellipse((x - 29, 67, x + 29, 125), None, 0)
                if i % 47 > 44:
                    d.line((x - 16, 96, x + 16, 96), 0, 3)
                else:
                    a, b = x + look[0], 96 + look[1]
                    d.ellipse((a - 13, b - 13, a + 13, b + 13), 0); d.ellipse((a - 8, b - 9, a - 1, b - 2), 1)
            d.line((106, 90, 138, 90), 0, 3)
            if shown:                                        # happy eyebrows
                d.arc((44, 50, 104, 80), 200, 340, 0, 3); d.arc((140, 50, 200, 80), 200, 340, 0, 3)
            words(d, 198, 151, typed or "?", font(24, "Monaco", "bold"), 1, 1)

            # The sum, in chalk
            left, right, big = BOARD[0] + 18, BOARD[2] - 24, font(72, "New York")
            if either:                                       # "which is prime?"
                large(d, (left + right) / 2, 32, ask, right - left, (72, 48, 36), 1, .5)
                if not shown:
                    paragraph(d, (left + right) / 2, 130, "Which is prime?", right - left, 90, (36,), 1, .5)
                else:
                    words(d, (left + right) / 2, 112, answer, big, 1, .5)
                    paragraph(d, (left + right) / 2, 206, why or "is prime", right - left, 76, (36, 24), 1, .5)
            else:
                a, sign, b = ask.split(" ")
                words(d, right, 22, a, big, 1, 1); words(d, right, 98, b, big, 1, 1)
                self._sign(d, sign, left + 20, 142)
                d.line((left, 186, right + 4, 186), 1, 5)
                if typed:
                    words(d, right, 198, typed, big, 1, 1)
                elif i % 6 < 3:
                    d.rectangle((right - 34, 262, right, 266), 1)
        return f

    @staticmethod
    def _sign(d, sign, x, y):
        """+, -, x or a division sign, in thick chalk."""
        if sign in "+-\u00f7":
            d.rectangle((x - 17, y - 2, x + 17, y + 3), 1)
        if sign == "+":
            d.rectangle((x - 2, y - 17, x + 3, y + 17), 1)
        elif sign == "\u00f7":
            for dy in (-14, 14):
                d.ellipse((x - 4, y + dy - 4, x + 4, y + dy + 4), 1)
        elif sign == "x":
            d.line((x - 13, y - 13, x + 13, y + 13), 1, 6); d.line((x + 13, y - 13, x - 13, y + 13), 1, 6)

    def frame(self, i):
        k, into = divmod(i % self.frames, FPS * EACH)
        return self._answer(k, i, into - FPS * THINK)

    def _answer(self, k, i, n):
        """n: frames since the owl started to press the keys."""
        answer = self.sums[k][1]
        typed = answer[:max(n // 4, 0)]
        f = self._draw(k, i, typed)
        if n >= 0 and typed != answer and answer[len(typed)] in KEYS:
            with pen(f) as d:
                self._key(d, KEYS.index(answer[len(typed)]), True)
        return f

    # -- by hand: rest on a sum for as long as you like, and click for the answer -----------------------

    paged, settle = True, None

    def stops(self):
        return len(self.sums)

    def first_stop(self, i):
        return i // (FPS * EACH)

    def pick(self, n, opened, t, age):
        return self._answer(n, int(t * FPS), int(age * FPS) if opened else -1)
