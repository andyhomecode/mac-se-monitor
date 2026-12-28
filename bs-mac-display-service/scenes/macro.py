"""Macro Econ: how the whole economy's doing, in one app. The yield curve, a roller coaster; a hundred people, and who's out of work; inflation, four ways, and what a dollar's done
since 1987; the national debt clock; and when the next numbers come out. The pages are drawn in money.py, inflation.py and debt.py.

By itself it shows the most important of them, and some of the others in turns. The knob goes through all, a click goes on to the next kind, and holding it says which kinds there are."""
import art
import feeds
import icons
import prefs
from scenes import debt, inflation, money

FPS = 15
KINDS = ("yields", "Yield Curve"), ("work", "Jobs"), ("prices", "Inflation"), ("things", "Since 1987"), ("debt", "National Debt"), ("coming", "Coming Up")
THINGS = 2                                                  # how many of the prices since 1987 come by each time


class Macro:
    name, fps = "macro", FPS
    uses, needs = ("yields", "economy", "inflation", "debt"), ()
    any_of = uses                                           # one of them's enough
    nothing = "nobody knows how the economy is."
    box, enter, title = None, "wipe", "Macro Econ"
    loading = "Adjusting for the season\u2026", art.bigger(icons.DOLLAR)
    turns, short_for, too_for = True, 24, 7
    too = property(lambda self: sorted(range(len(self.pages)), key=lambda n: self.pages[n][0] == "things"))                 # when it's on for long: all the rest, and then as many things as fit
    paged = flat = True
    visit = 0                                               # which of those that take turns come next

    def __init__(self, sample=False, when=None):
        self.sample = sample
        self._open()

    @staticmethod
    def settings():
        return [prefs.Check(key, label, group="what") for key, label in KINDS]

    def chosen(self):
        self._open()

    def _open(self):
        found = [p for some in (self._curve, self._economy, self._worth, self._debt) for p in self._try(some)]
        if not found:
            raise feeds.Nothing("no numbers")
        order, wanted = [key for key, _ in KINDS], {r.key for r in self.settings() if r.now(self.name)}
        found.sort(key=lambda p: order.index(p[0]))
        # [(kind, is it always there?, seconds, its picture)], in order
        self.pages = [p for p in found if p[0] in wanted] or found
        self._lay()

    def _try(self, some):
        try:
            return some()
        except (KeyError, ValueError, TypeError, IndexError, feeds.Nothing) as e:                    # the others will do
            print(f"macro: {some.__name__[1:]}: {type(e).__name__}: {e}", flush=True)
            return []

    def _curve(self):
        d = feeds.maybe("yields", self.sample)
        return [("yields", True, 14, lambda t: money.yields(d, t))] if d and d["days"] else []

    def _economy(self):
        d = feeds.maybe("economy", self.sample) or {}
        return [(kind, True, long, lambda t, draw=draw: draw(d, t)) for kind, has, long, draw in
                (("work", "unemployment", 10, money.work), ("prices", "cpi", 9, money.prices), ("coming", "coming", 8, money.coming)) if d.get(has)]

    def _worth(self):
        d = feeds.maybe("inflation", self.sample)
        if not d:
            return []
        worth = inflation.Inflation(d)
        return [("prices" if n < 3 else "things", False, inflation.EACH, lambda t, n=n: worth.draw(n, t)) for n in range(len(worth.pages))]

    def _debt(self):
        d = feeds.maybe("debt", self.sample)
        if not d:
            return []
        clock = debt.Debt(d, feeds.facts("debt", self.sample)[1])
        return [("debt", not back, debt.EACH[back], lambda t, back=back: clock.draw(t, back)) for back in (False, True)]

    def _lay(self):
        """What it shows by itself: those that are always there, some things from 1987, and one of the rest."""
        things = [n for n, p in enumerate(self.pages) if p[0] == "things"]
        rest = [n for n, p in enumerate(self.pages) if not p[1] and p[0] != "things"]
        some = {things[(Macro.visit * THINGS + k) % len(things)] for k in range(THINGS)} if things else set()
        some |= {rest[Macro.visit % len(rest)]} if rest else set()
        self.tour = [n for n, p in enumerate(self.pages) if p[1] or n in some]
        self.starts = [0]
        for n in self.tour:
            self.starts.append(self.starts[-1] + FPS * self.pages[n][2])
        self.frames = self.starts[-1]
        self.seconds = self.frames / FPS

    def begin(self):
        """On again, with others."""
        Macro.visit += 1
        self._lay()

    def _at(self, i):
        """(which page, how many seconds into it)"""
        i %= self.frames
        k = next(k for k, end in enumerate(self.starts[1:]) if i < end)
        return self.tour[k], (i - self.starts[k]) / FPS

    def frame(self, i):
        n, t = self._at(i)
        return self.pages[n][3](t)

    # -- by hand ----------------------------------------------------------------

    def stops(self):
        return len(self.pages)

    def first_stop(self, i):
        return self._at(i)[0]

    def jump(self, n):
        """The next kind of thing."""
        kinds = [p[0] for p in self.pages]
        return next((k for k in range(n + 1, len(kinds)) if kinds[k] != kinds[n]), 0)

    def pick(self, n, opened, t, age):
        return self.pages[n][3](age)
