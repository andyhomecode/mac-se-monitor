"""Little problems in arithmetic, set by an owl with a calculator for a stomach. A cousin of 1976's Little Professor."""
import numpy as np

import art
import feeds
import icons
from paint import black, lines, pen, plain, words
from screen import H, W, font

FPS, EACH = 12, 6
KEYS = "7 8 9 \u00f7 4 5 6 x 1 2 3 - 0 ? = +".split()
X, Y, KW, KH = 74, 208, 34, 28                              # the keypad


class Arithmetic:
    name, fps, seconds = "arithmetic", FPS, 48
    uses = needs = "arithmetic",
    box, enter, title = None, "iris", "Arithmetic"
    loading = "Sharpening pencils\u2026", art.bigger(icons.OWL)

    def __init__(self, sample=False, when=None):
        d, _, _ = feeds.facts("arithmetic", sample)
        self.sums = [(plain(p["ask"].replace("\u2212", "-").replace("\u00d7", "x")), plain(p["answer"].replace("\u2212", "-")), plain((p["why"] or "").replace("\u00d7", "x"))) for p in d["problems"][:8]]
        self.frames, self.seconds = FPS * EACH * len(self.sums), EACH * len(self.sums)
        f = black()
        with pen(f) as p:
            # The owl
            p.polygon([(40, 70), (30, 28), (76, 46), (212, 46), (258, 28), (248, 70), (258, 330), (30, 330)], 1)
            p.ellipse((24, 292, 264, 360), 1)
            p.polygon([(144, 4), (226, 26), (144, 48), (62, 26)], 1, 0); p.polygon([(96, 38), (96, 52), (192, 52), (192, 38), (144, 50)], 1, 0)
            p.line([(144, 26), (214, 34), (214, 58)], 0, 2); p.ellipse((210, 56, 218, 68), 0)
            p.polygon([(136, 120), (152, 120), (144, 138)], 0)
            p.rectangle((56, 144, 232, 192), 0); p.rectangle((60, 148, 228, 188), None, 1)
            for x, y in ((52, 206), (236, 206), (50, 240), (238, 240), (50, 274), (238, 274)):       # feathers
                p.arc((x - 9, y - 9, x + 9, y + 9), 10, 170, 0, 2)
            p.rectangle((X - 6, Y - 6, X + 4 * 36 + 2, Y + 4 * 30 + 2), None, 0)
            for n, key in enumerate(KEYS):
                self._key(p, n, False)
            # The blackboard
            p.rectangle((284, 20, 500, 290), 1); p.rectangle((291, 27, 493, 283), 0)
            words(p, 392, 34, "Today\u2019s Lesson", font(18, "New York"), 1, .5); p.line((330, 60, 454, 60), 1)
            p.rectangle((284, 291, 500, 297), 1); p.rectangle((440, 286, 462, 290), 1); p.line((300, 298, 290, 340), 1, 4); p.line((484, 298, 494, 340), 1, 4)
        art.stamp(f, art.cairo("$"), 312, 276)
        self.still = f
        self.type = next(s for s in (font(24, "Monaco", "bold"), font(12, "Monaco", "bold")) if all(s.getlength(f"{a}={b}".replace(" ", "")) < 164 for a, b, _ in self.sums) or s.times == 1)

    @staticmethod
    def _key(p, n, down):
        x, y = X + n % 4 * 36, Y + n // 4 * 30
        p.rectangle((x, y, x + KW - 2, y + KH - 4), int(not down), 0); p.line((x + 1, y + KH - 3, x + KW - 2, y + KH - 3), 0, 2)
        words(p, x + KW // 2 - 1, y + 6, KEYS[n], font(12), int(down), .5)

    def frame(self, i):
        k, into = divmod(i, FPS * EACH)
        ask, answer, why = self.sums[k % len(self.sums)]
        f = self.still.copy()
        shown = into >= FPS * 3.4
        typed = answer[:max(int((into - FPS * 2.6) / 3), 0)]
        with pen(f) as d:
            look = [(-8, 3), (8, 3), (0, 6), (10, -2)][into // 10 % 4] if not shown else (9, 0)
            for x in (96, 192):                              # eyes behind big round glasses
                d.ellipse((x - 32, 64, x + 32, 128), 1, 0); d.ellipse((x - 30, 66, x + 30, 126), None, 0); d.ellipse((x - 29, 67, x + 29, 125), None, 0)
                if i % 47 > 44:
                    d.line((x - 16, 96, x + 16, 96), 0, 3)
                else:
                    a, b = x + look[0], 96 + look[1]
                    d.ellipse((a - 13, b - 13, a + 13, b + 13), 0); d.ellipse((a - 8, b - 9, a - 1, b - 2), 1)
            d.line((128, 90, 160, 90), 0, 3)
            if shown:                                        # happy eyebrows
                d.arc((66, 50, 126, 80), 200, 340, 0, 3); d.arc((162, 50, 222, 80), 200, 340, 0, 3)
            either = " or " in ask                           # "which is prime?"
            line = (f"prime {typed}" if typed else ask.replace(" ", "") + "?") if either else ask.replace(" ", "") + "=" + typed
            words(d, 222, 154 if self.type.times > 1 or self.type.height > 20 else 162, line, self.type, 1, 1)
            if not typed and i % 6 < 3 and into > FPS * 1.2:
                d.rectangle((208, 182, 220, 184), 1)
            if FPS * 2.6 < into and typed != answer or into == int(FPS * 2.6):
                c = answer[min(len(typed), len(answer) - 1)]
                if c in KEYS:
                    self._key(d, KEYS.index(c), True)
            # The board fills up with the ones that are done
            for n, (a, b, _) in enumerate(self.sums[:k + shown]):
                done = f"{b} is prime, {next((x for x in a.split(' or ') if x != b), '')} isn\u2019t" if " or " in a else f"{a} = {b}"
                words(d, 392, 68 + n * 22, done, font(12), 1, .5)
            if why and shown:
                d.rectangle((285, 302, 500, 338), 0)
                lines(d, 290, 306, 206, why, font(9, "Geneva"), 1, 3, 11)
        return f
