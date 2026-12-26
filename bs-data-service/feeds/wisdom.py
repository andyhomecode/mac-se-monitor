"""Things that need no internet at all: the Magic 8 Ball, Deep Thoughts, dead philosophers, and arithmetic.

The words are andysbullshitdisplay's own lists (src/feeds/magic8.cpp and so on). A new pick every ten minutes."""
import json
import os
import random
import time

from feeds import Feed

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "wisdom.json")) as _f:
    WORDS = json.load(_f)


TONES = {"+": "positive", "?": "uncertain", "-": "negative"}


def voices(text):
    """[dict(name, positive, uncertain, negative)] from data/magic8.txt, which says how it's written."""
    out = []
    for line in text.splitlines():
        mark, _, said = line.partition(" ")
        if mark == "==":
            out.append(dict(name=said, positive=[], uncertain=[], negative=[]))
        elif mark in TONES and said:
            out[-1][TONES[mark]].append(said)
    return out


with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "magic8.txt")) as _f:
    VOICES = voices(_f.read())


def answer(pick):
    """What the ball itself says, for a display that only wants that, and everyone else who could be in it."""
    ball = VOICES[0]
    return dict(answer=pick.choice([a for tone in TONES.values() for a in ball[tone]]), voices=VOICES)


def problems(pick):
    """Eight sums. Times tables up to 12, adding and taking away up to 200, and spotting primes."""
    out = []
    prime = lambda n: all(n % d for d in range(2, int(n ** .5) + 1))
    for _ in range(8):
        a, b, kind = pick.randint(2, 12), pick.randint(2, 12), pick.choice(["times", "divide", "add", "take", "prime"])
        if kind == "times":
            out.append(dict(kind=kind, ask=f"{a} \u00d7 {b}", answer=str(a * b), why=""))
        elif kind == "divide":
            out.append(dict(kind=kind, ask=f"{a * b} \u00f7 {b}", answer=str(a), why=""))
        elif kind == "prime":
            odd = [n for n in range(11, 100, 2)]
            p, n = pick.choice([n for n in odd if prime(n)]), pick.choice([n for n in odd if not prime(n)])
            d = next(d for d in range(3, n) if n % d == 0)
            first, second = pick.sample((p, n), 2)
            out.append(dict(kind=kind, ask=f"{first} or {second}", answer=str(p), why=f"{n} = {d} \u00d7 {n // d}"))
        else:
            a, b = sorted((pick.randint(3, 200), pick.randint(3, 200)), reverse=True)
            out.append(dict(kind=kind, ask=f"{a} {'+' if kind == 'add' else '\u2212'} {b}", answer=str(a + b if kind == "add" else a - b), why=""))
    return out


class Wisdom(Feed):
    every, keep, gap, replay = 600, 6 * 3600, 0, True
    source = "made here"

    def __init__(self, name, title, choose):
        self.name, self.title, self.choose = name, title, choose

    def fetch(self, store, when=None):
        return self.choose(random.Random(f"{self.name} {(when or time.time()) // self.every}"))


FEEDS = [Wisdom("magic8", "Magic 8 Ball", answer),
         Wisdom("deep_thoughts", "Deep Thoughts", lambda r: dict(words=r.choice(WORDS["deep_thoughts"]), who="Jack Handey")),
         Wisdom("philosophy", "Philosophy", lambda r: r.choice(WORDS["philosophy"])),
         Wisdom("arithmetic", "Arithmetic", lambda r: dict(problems=problems(r)))]
