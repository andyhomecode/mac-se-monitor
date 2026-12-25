"""What comes on by itself: some of what's been opened by hand, at about this time of the week, and everything else in turn.

There's a shuffled deck of all the scenes. Most turns take its next card, so each one comes up before any comes up again. The
other turns go to a favorite, drawn by how often it was opened lately, with more weight for around this hour and this day."""
import datetime as dt
import math
import random

SHARE = .5                                                  # the most turns that favorites can take
SHY = 5                                                     # how many good picks it takes to get halfway there
FADE = 30 * 86400                                           # seconds until a pick counts half as much
HOURS = 2                                                   # how near in the day counts as about this time
ANYTIME = .08                                               # what a pick at quite another time still counts
GAP = 8                                                     # scenes before one can come again
PASSING = 20                                                # seconds: one that's left sooner, for another, wasn't what they were after
MOST = 500                                                  # picks to keep


def alike(then, now):
    """How much one time of the week is like another, ANYTIME to 1."""
    a, b = dt.datetime.fromtimestamp(then), dt.datetime.fromtimestamp(now)
    apart = abs(a.hour + a.minute / 60 - b.hour - b.minute / 60)
    apart = min(apart, 24 - apart)
    day = 1 if a.weekday() == b.weekday() else .7 if (a.weekday() > 4) == (b.weekday() > 4) else .3
    return ANYTIME + (1 - ANYTIME) * day * math.exp(-(apart / HOURS) ** 2 / 2)


class Mix:
    def __init__(self, names, picks=(), rng=random):
        self.names, self.rng = list(names), rng
        self.picks = [(n, t) for n, t in picks if n in self.names][-MOST:]             # (scene, when), oldest first
        self.gap = min(GAP, len(self.names) // 3)
        self.last, self.deck = [], []                       # the last few shown, latest last. What's left of the deck

    def picked(self, name, now):
        """Somebody opened it."""
        if self.picks and 0 <= now - self.picks[-1][1] < PASSING:
            self.picks = self.picks[:-1]
        self.picks = [*self.picks, (name, int(now))][-MOST:]

    def shown(self, name):
        """It's on, whoever chose it, so it needn't come again soon."""
        self.last = [*self.last, name][-self.gap:] if self.gap else []
        self.skip(name)

    def skip(self, name):
        """It's had its turn in this deck."""
        self.deck = [n for n in self.deck if n != name]

    def liking(self, now):
        """{scene: how much it's wanted at this time}"""
        found = {}
        for name, t in self.picks:
            found[name] = found.get(name, 0) + .5 ** (max(now - t, 0) / FADE) * alike(t, now)
        return found

    def turns(self, now):
        """The scenes to try, best first. Ask for skip() when one has nothing to show."""
        wanted = self.liking(now)
        total = sum(wanted.values())
        wanted = {n: w for n, w in wanted.items() if n not in self.last}
        if wanted and self.rng.random() < SHARE * total / (total + SHY):
            yield self.rng.choices(list(wanted), list(wanted.values()))[0]
        for _ in range(2):                                  # what's left of this deck, then a new one
            for name in list(self.deck):
                if name not in self.last:
                    yield name
            self.deck = self.rng.sample(self.names, len(self.names))
        yield from self.last                                # better than nothing
