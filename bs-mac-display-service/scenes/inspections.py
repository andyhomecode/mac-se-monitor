"""Restaurant inspections on the Lower East Side, as the city's own report: the grade card on the left, and what was wrong on the right.

The names, dates, points and grades are the city's. When it hasn't given a grade, the card says so. Only the violations are in our words, since the city's are long."""
import datetime as dt

import numpy as np
from PIL import Image, ImageDraw

import art
import feeds
import icons
from paint import black, fill, large, paragraph, pen, shape, words
from screen import H, W, font

FPS, EACH, VISIT = 15, 11, 3                                # seconds for each place, and places
MOST = 3                                                    # things wrong that fit next to the card
PESTS = "04K", "04L", "04M", "04N"                          # what everybody wants to know first
PLAIN = {                                                   # by the city's code. These are real places, so nothing here says more than the code does
    "02A": "Undercooked food", "02B": "Hot food not hot", "02C": "Food not reheated", "02D": "Food not reheated", "02F": "Food served raw", "02G": "Cold food too warm", "02H": "Food cooled wrong", "02I": "Food cooled wrong",
    "03A": "Unapproved source", "03B": "Untagged shellfish", "03C": "Unclean eggs", "04A": "No food certificate", "04C": "Bare hands on food", "04D": "Hands not washed", "04H": "Contaminated food",
    "04J": "No thermometer", "04K": "Rats", "04L": "Mice", "04M": "Roaches", "04N": "Flies", "04O": "Live animal inside", "04P": "Banned ingredient", "05A": "Sewage disposal", "05C": "Unsafe equipment",
    "05D": "No sink for hands", "05E": "No toilet", "05F": "Lacks cold storage", "05H": "No plan for refills", "06A": "Staff hygiene", "06B": "Eating or smoking", "06C": "Food unprotected",
    "06D": "Unwashed surfaces", "06E": "Utensils misplaced", "06F": "Wiping cloths", "06G": "No safety plan", "08A": "Attracts pests", "08B": "Open garbage", "08C": "Pesticide misuse",
    "09A": "Damaged cans", "09B": "Improper thawing", "09C": "Worn surfaces", "09E": "No hand wash sign", "10A": "Toilet upkeep", "10B": "Plumbing", "10C": "Poor lighting", "10D": "Poor ventilation",
    "10E": "No fridge gauge", "10F": "Unclean equipment", "10G": "Dishwashing", "10H": "Cups and straws", "20-04": "Missing posters", "20-06": "Grade not posted", "20-08": "Missing notice",
    "28-01": "Nuisance", "28-05": "Mislabeled food", "28-06": "No pest contract"}


def findings(case):
    """What was wrong, in a few words each: pests first, then the critical ones, then the rest."""
    order = sorted(case["violations"], key=lambda v: (PESTS.index(v["code"]) if v["code"] in PESTS else 9, not v["critical"]))
    return list(dict.fromkeys(PLAIN[v["code"]] for v in order if v["code"] in PLAIN))


class Inspections:
    name, fps = "inspections", FPS
    uses = needs = "inspections",
    box, enter, title = None, "wipe", "Inspections"
    loading = "Washing our hands\u2026", art.bigger(icons.GRADE)
    first, paged = -VISIT, True

    def __init__(self, sample=False, when=None):
        d, _, _ = feeds.facts("inspections", sample, when)
        self.cases = d["cases"]
        if not self.cases:
            raise feeds.Nothing
        self.frames, self.seconds = FPS * EACH * len(self.cases), EACH * min(VISIT, len(self.cases))

    def begin(self):
        Inspections.first = (Inspections.first + VISIT) % len(self.cases)

    @staticmethod
    def _desk():
        f = black()
        fill(f, shape((0, 0, W, H), "rectangle"), .25)
        return f

    def _card(self, f, c, x=14, y=16, w=190, h=310):
        """The card in the window. Only the city gives grades."""
        with pen(f) as d:
            d.rectangle((x + 5, y + 5, x + w + 5, y + h + 5), 0)
            d.rectangle((x, y, x + w, y + h), 1, 0); d.rectangle((x + 6, y + 6, x + w - 6, y + h - 6), None, 0, 3)
            mid = x + w / 2
            if c["closed"]:
                d.rectangle((x + 9, y + 9, x + w - 9, y + h - 9), 0)
                large(d, mid, y + 84, "CLOSED", w - 22, (48, 36, 24), 1, .5, style="bold")
                paragraph(d, mid, y + 158, "by order of the Health Department", w - 40, 110, (24, 18), 1, .5)
                return
            words(d, mid, y + 14, "Sanitary", font(24, "New York"), 0, .5)
            words(d, mid, y + 40, "Inspection", font(24, "New York"), 0, .5)
            d.line((x + 8, y + 74, x + w - 8, y + 74), 0, 3)
            if c["grade"]:
                g = self._letter(c["grade"])
            else:
                words(d, mid, y + 134, "Grade", font(36, "New York"), 0, .5)
                words(d, mid, y + 180, "Pending", font(36, "New York"), 0, .5)
        if c["grade"]:
            gh, gw = g.shape
            gx, gy = round(mid - gw / 2), y + 77 + (h - 86 - gh) // 2
            f[gy:gy + gh, gx:gx + gw] &= ~g

    @staticmethod
    def _letter(grade, w=150, h=196, thick=40):
        """The letter, as heavy as the real one."""
        im = Image.new("1", (w, h), 0)
        d = ImageDraw.Draw(im)
        if grade == "A":
            d.polygon([(w / 2 - 25, 0), (w / 2 + 25, 0), (w - 1, h), (w - 43, h), (w / 2, 46), (42, h), (0, h)], 1)
            d.rectangle((36, 116, w - 37, 149), 1)
        elif grade == "B":
            for y0, y1, x1 in ((0, 108, w - 10), (88, h - 1, w - 1)):
                d.rounded_rectangle((0, y0, x1, y1), (y1 - y0) // 2, 1); d.rectangle((0, y0, x1 // 2, y1), 1)
            for y0, y1, x1 in ((34, 82, w - 50), (118, h - 35, w - 42)):
                d.rounded_rectangle((thick, y0, x1, y1), (y1 - y0) // 2, 0); d.rectangle((thick, y0, (thick + x1) // 2, y1), 0)
        else:
            d.ellipse((0, 0, w + 8, h - 1), 1); d.ellipse((thick, 36, w + 8 - thick, h - 37), 0)
            d.polygon([(w / 2 + 16, h / 2), (w, 66), (w + 9, 66), (w + 9, h - 66), (w, h - 66)], 0)
        return np.asarray(im)

    def _report(self, f, c, t):
        """What they found, checked off one at a time."""
        x, y, w, h = 218, 16, 280, 310
        found = findings(c)
        day = dt.date.fromisoformat(c["date"])
        with pen(f) as d:
            d.rectangle((x + 5, y + 5, x + w + 5, y + h + 5), 0); d.rectangle((x, y, x + w, y + h), 1, 0)
            end = paragraph(d, x + 12, y + 8, c["name"].split(" / ")[0], w - 20, 88, (36, 24, 18), 0)
            end += large(d, x + 12, end, c["address"], w - 20, (24, 18), 0)
            if c.get("cuisine") and end < 110:
                large(d, x + 12, end, c["cuisine"], w - 20, (24, 18), 0)
            y0 = 146
            d.line((x + 12, y0 - 4, x + w - 12, y0 - 4), 0, 3)
            if not found:
                paragraph(d, x + 12, y0 + 14, "No violations" if not c["violations"] else "Other violations", w - 20, 100, (36, 24), 0)
            for k, text in enumerate(found[:MOST]):
                if t < .8 + k * .7:
                    break
                yy = y0 + 6 + k * 43
                self._check(d, x + 12, yy + 8)
                large(d, x + 35, yy, text, w - 40, (24, 18), 0)
            d.line((x + 12, 282, x + w - 12, 282), 0)
            words(d, x + 12, 288, f"{day:%b %-d}", font(24, "New York"), 0)
            if c["score"] is not None:
                words(d, x + w - 12, 288, f"{c['score']} point{'s' * (c['score'] != 1)}", font(24, "New York"), 0, 1)

    @staticmethod
    def _check(d, x, y):
        d.rectangle((x, y, x + 17, y + 17), 1, 0, 2)
        d.line((x + 4, y + 4, x + 13, y + 13), 0, 3); d.line((x + 13, y + 4, x + 4, y + 13), 0, 3)

    def _all(self, c):
        """Everything they found, on a page of its own."""
        f, found = self._desk(), findings(c)
        with pen(f) as d:
            d.rectangle((21, 21, W - 11, H - 11), 0); d.rectangle((16, 16, W - 16, H - 16), 1, 0)
            large(d, 32, 22, c["name"].split(" / ")[0], W - 64, (36, 24), 0)
            d.line((32, 68, W - 32, 68), 0, 3)
            rows = found if len(found) <= 7 else found[:6] + [f"and {len(found) - 6} more"]
            for k, text in enumerate(rows or ["No violations"]):
                y = 76 + k * 34
                if k < len(found[:7 if len(found) <= 7 else 6]):
                    self._check(d, 32, y + 8)
                words(d, 62 if rows else 32, y, text, font(24, "New York"), 0)
        return f

    def _draw(self, c, t):
        f = self._desk()
        self._card(f, c)
        self._report(f, c, t)
        return f

    def frame(self, i):
        k, into = divmod(i, FPS * EACH)
        return self._draw(self.cases[(max(self.first, 0) + k) % len(self.cases)], into / FPS)

    # -- by hand: the wheel's the next place, and a click has everything they found ---------

    def stops(self):
        return len(self.cases)

    def first_stop(self, i):
        return (max(self.first, 0) + i // (FPS * EACH)) % len(self.cases)

    def pick(self, n, opened, t, age):
        return self._all(self.cases[n]) if opened else self._draw(self.cases[n], age)
