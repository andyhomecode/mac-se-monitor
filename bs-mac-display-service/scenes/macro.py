"""Macro Econ: how the whole economy's doing, as a set of Macintosh applications. The yield curve, a roller coaster; a hundred people, and who's out of work; inflation, four ways, and a century of it;
what a dollar's done since 1987; the national debt clock; and when the next numbers come out. They're in money.py, inflation.py and debt.py, and each has windows, and a slider that works them (tools.py).

By itself it shows most of them, some in turns, and the arrow drags their sliders. The knob goes from one to the next. A click takes hold of the slider that's up, so the knob moves that, and another lets go. Holding it says which kinds there are."""
import art
import feeds
import icons
import prefs
from scenes import debt, inflation, money
from scenes.tools import Hold

FPS = 15
KINDS = ("yields", "Yield Curve"), ("work", "Jobs"), ("prices", "Inflation"), ("things", "Since 1987"), ("debt", "National Debt"), ("coming", "Coming Up")
THINGS = 2                                                  # how many of the prices since 1987 come by each time


class Macro:
    name, fps = "macro", FPS
    uses, needs = ("yields", "economy", "inflation", "debt"), ()
    any_of = uses                                           # one of them's enough
    nothing = "nobody knows how the economy is."
    box, enter, title = (4, 24, 502, 312), "wipe", "Macro Econ"
    loading = "Adjusting for the season\u2026", art.bigger(icons.DOLLAR)
    turns, short_for, too_for, extras = True, 24, 12, ()    # a slider that nobody has hold of has no more to show
    too = property(lambda self: range(len(self.pages)))     # when it's on for long: all of them
    paged, settle = True, None                              # it takes a click, and not only a rest
    visit = 0                                               # which of those that take turns come next

    def __init__(self, sample=False, when=None):
        self.sample, self.hold, self.reading = sample, None, None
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
        found.sort(key=lambda p: order.index(p.kind))
        self.pages, self.hold = [p for p in found if p.kind in wanted] or found, None
        self._lay()

    def _try(self, some):
        try:
            return some()
        except (KeyError, ValueError, TypeError, IndexError, feeds.Nothing) as e:                    # the others will do
            print(f"macro: {some.__name__[1:]}: {type(e).__name__}: {e}", flush=True)
            return []

    def _curve(self):
        d = feeds.maybe("yields", self.sample)
        return [money.Yields(d)] if d and d["days"] else []

    def _economy(self):
        d = feeds.maybe("economy", self.sample)
        return money.apps(d) if d else []

    def _worth(self):
        d = feeds.maybe("inflation", self.sample)
        return inflation.apps(d) if d else []

    def _debt(self):
        d = feeds.maybe("debt", self.sample)
        return [debt.Debt(d, feeds.facts("debt", self.sample)[1])] if d else []

    def _lay(self):
        """What it shows by itself: those that are always there, and one of the rest. The shopping has other things in it each time."""
        rest = [n for n, p in enumerate(self.pages) if not p.always]
        some = {rest[Macro.visit % len(rest)]} if rest else set()
        self.tour = [n for n, p in enumerate(self.pages) if p.always or n in some]
        for p in self.pages:
            if isinstance(p, inflation.Things):
                p.shows(THINGS, Macro.visit * THINGS)
        self.starts = [0]
        for n in self.tour:
            self.starts.append(self.starts[-1] + round(FPS * self.pages[n].seconds))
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
        self.hold = None
        return self.pages[n].picture(t)

    # -- by hand ----------------------------------------------------------------

    def stops(self):
        return len(self.pages)

    def first_stop(self, i):
        return self._at(i)[0]

    def pick(self, n, opened, t, age):
        """opened: somebody has hold of its slider."""
        if not opened:
            self.hold = None
            return self.pages[n].picture(age)
        if not self.hold or self.hold.n != n:
            self.hold = Hold(n, self.pages[n])
        self.reading = self.hold                            # so the knob's for that
        return self.hold.picture(t)
