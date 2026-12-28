"""The sounds inside the apps: the modem, the flaps, the sirens. They're all made here, out of numbers, at the 22 kHz and 8 bits of a Macintosh, so they're ours and they're in git.
The Macintosh's own are recordings, and in sounds.py. A WAV in data/recordings with the name of one of these takes its place: the War Room's Chatter is one. That isn't in git, and without it there's still ours.

An app that makes any has a Din. While it draws or plays, it tells that what has just happened, and the show (Show._listen) decides if anybody hears it: only when somebody has opened the
app, or has a hand on its knob. An app that comes round by itself doesn't say a word. To hear them all, look at /sounds."""
import functools
import io
import os
import wave

import numpy as np

from screen import DATA

RATE = 22254                                                # the SE's own: one for each line the tube draws
RECORDINGS = os.path.join(DATA, "recordings")               # one channel, and one for a loop has to go round without a tick
ALL, LOOPS = {}, set()                                      # {name: (what makes it, how loud)}, and those that go round and round


class Din:
    """What an app would like to be heard. on: is anybody listening? loop: what goes round and round under it all, or "". The show clears that before each picture, so say it with each one."""

    def __init__(self):
        self.on, self.loop, self.some, self.was, self.steps = False, "", [], (None, 0), {}

    def play(self, name):
        if self.on:
            self.some.append(name)

    def follow(self, what, t, rows):
        """For something that goes by the clock. rows: [(seconds, name)], and each plays as t passes it. what: which thing it is that t is about.
        Come upon in the middle, it doesn't make up for what's been missed."""
        was, then = self.was
        if was != what or t < then - .01 or t > then + 1:
            then = -1 if t < .5 else t
        self.was = what, t
        for when, name in rows:
            if then < when <= t:
                self.play(name)

    def step(self, what, n, name):
        """For something that turns over, or counts. It plays when that isn't what it was."""
        was = self.steps.get(what, n)
        self.steps[what] = n
        if was != n:
            self.play(name)

    def take(self):
        """What's happened since the last time, each once."""
        some, self.some = list(dict.fromkeys(self.some)), []
        return some


@functools.lru_cache(None)
def data(name):
    """One of them, as a WAV."""
    make, loud = ALL[name]
    try:
        with open(os.path.join(RECORDINGS, name + ".wav"), "rb") as f:
            return f.read()
    except FileNotFoundError:
        pass
    x = make()
    x = x / max(np.abs(x).max(), 1e-9) * loud
    if name not in LOOPS:                                   # it ends in silence, not with a tick
        n = min(len(x) // 4, 200)
        x[-n:] *= np.linspace(1, 0, n)
    keep = io.BytesIO()
    with wave.open(keep, "wb") as w:
        w.setparams((1, 1, RATE, 0, "NONE", ""))
        w.writeframes(np.clip(np.round(x * 127 + 128), 0, 255).astype(np.uint8).tobytes())
    return keep.getvalue()


# -- what they're made of --------------------------------------------------------

def sound(name, loud=.8, loop=False):
    def keep(make):
        ALL[name] = make, loud
        if loop:
            LOOPS.add(name)
        return make
    return keep


def clock(long):
    return np.arange(round(long * RATE)) / RATE


def wavy(pitch, long, shape="square"):
    """A tone of that many seconds. pitch: how high, or a list to slide through."""
    t = clock(long)
    high = np.interp(t, np.linspace(0, long, len(pitch)), pitch) if isinstance(pitch, (list, tuple)) else np.full(len(t), float(pitch))
    q = np.cumsum(high) / RATE % 1
    return dict(square=lambda: np.where(q < .5, 1., -1.), thin=lambda: np.where(q < .2, 1., -1.) + .6, saw=lambda: 2 * q - 1, round=lambda: np.sin(2 * np.pi * q), soft=lambda: 4 * np.abs(q - .5) - 1)[shape]()


def hiss(long, low=0, high=RATE, seed=1):
    return between(np.random.default_rng(seed).uniform(-1, 1, round(long * RATE)), low, high)


def between(x, low=0, high=RATE):
    """Only what's between those two pitches. It wraps around, so a loop still is one."""
    f = np.fft.rfft(x)
    at = np.fft.rfftfreq(len(x), 1 / RATE)
    x = np.fft.irfft(f / (1 + (low / np.maximum(at, 1e-3)) ** 4) / (1 + (at / high) ** 4), len(x))
    return x / max(np.abs(x).max(), 1e-9)


def dying(x, half, rise=.002):
    """Struck: loud at once, and half as loud after each so many seconds."""
    t = np.arange(len(x)) / RATE
    return x * .5 ** (t / half) * np.minimum(t / rise, 1)


def mix(long, *parts, around=False):
    """parts: (when, sound) or (when, sound, how loud). around: what sticks out at the end goes back to the beginning."""
    n = round(long * RATE)
    out = np.zeros(n)
    for when, x, *loud in parts:
        k = round(when * RATE)
        if around:
            np.add.at(out, (k + np.arange(len(x))) % n, x * (loud or [1])[0])
        elif k < n:
            x = x[:n - k]
            out[k:k + len(x)] += x * (loud or [1])[0]
    return out


def note(n):
    """How high a key on the piano is. 69 is the A above the middle C."""
    return 440 * 2 ** ((n - 69) / 12)


def tune(keys, each, shape="square", half=.12):
    """keys: one after another, None for a rest."""
    return mix(each * len(keys) + half * 2, *[(k * each, dying(wavy(note(n), each + half, shape), half)) for k, n in enumerate(keys) if n])


def ring(pitches, long, half):
    """Something of metal: higher ones die first."""
    return sum(dying(wavy(p, long, "round"), half * (pitches[0] / p) ** .7) / (1 + .4 * k) for k, p in enumerate(pitches))


# -- the modem -------------------------------------------------------------------

DIALED, CONNECTED = .36, 4.5                                # seconds until its first digit, and how long it all takes
KEYS = {str(n): (r, c) for r, row in zip((697, 770, 852, 941), ("123", "456", "789", "*0#")) for n, c in zip(row, (1209, 1336, 1477))}


@sound("Modem", .75)
def _modem():
    """A dial tone, the number, one ring, and then they sing to each other."""
    both = lambda a, b, long: (wavy(a, long, "round") + wavy(b, long, "round")) / 2
    t = clock(1.05)
    warble = np.where(np.random.default_rng(3).integers(0, 2, len(t) // 74 + 1).repeat(74)[:len(t)], 1070, 1270)
    warble = np.sin(2 * np.pi * np.cumsum(warble) / RATE)
    digits = [(DIALED + k / 14, both(*KEYS[c], .058)) for k, c in enumerate("212 555-1988") if c in KEYS]
    talk = hiss(.95, 500, 2600, 5) * (.75 + .25 * np.sign(np.sin(2 * np.pi * 27 * clock(.95))))
    return mix(CONNECTED, (0, dying(hiss(.02, 200, 3000), .004), .9), (.03, both(350, 440, DIALED - .06), .6), *digits,
               (1.32, both(440, 480, .75), .5), (2.2, dying(hiss(.02, 200, 3000), .004), .9),
               (2.3, wavy(2225, .62, "round"), .7), (2.92, both(1270, 2225, .16), .8), (3.02, warble * .55 + wavy(2225, 1.05, "round") * .3 * (clock(1.05) > .4)), (3.55, talk, .95))


@sound("Hang Up", .7)
def _hang_up():
    return mix(.22, (0, dying(hiss(.05, 300, 4000), .006)), (.07, dying(hiss(.1, 150, 1500, 2), .012), .8))


# -- the War Room ----------------------------------------------------------------

@sound("Chatter", .32, True)
def _chatter():
    """What every computer in the movies does when it writes something."""
    r = np.random.default_rng(1983)
    return mix(2., *[(k / 24, dying(wavy(r.choice((1180, 1480, 1480, 1760, 2100)), .03, "square"), .009), r.uniform(.6, 1)) for k in range(48) if r.random() < .93], around=True)


@sound("Klaxon", .9)
def _klaxon():
    blow = wavy([150, 235, 240, 236, 170], 1.1, "saw") + .7 * wavy([152, 238, 243, 239, 172], 1.1, "square")
    return between(blow, 120, 1900) * np.minimum(clock(1.1) / .04, 1)


# -- flaps, paper and wood -------------------------------------------------------

def _clack(seed):
    return dying(hiss(.05, 900, 5200, seed), .005, .0005) + .5 * dying(wavy(310 + 23 * (seed % 5), .05, "round"), .008, .0005)


@sound("Flap", .4)
def _flap():
    return mix(.09, (0, _clack(1)), (.03, _clack(2), .35))


@sound("Flaps", .5)
def _flaps():
    return mix(.24, *[(k * .033, _clack(k), 1 - .1 * k) for k in range(6)])


@sound("Board", .6)
def _board():
    """All of them at once, and then fewer."""
    r = np.random.default_rng(4)
    return mix(1.25, *[(when, _clack(k), r.uniform(.35, 1)) for k, when in enumerate(np.sort(1.1 * r.random(70) ** 1.25))])


@sound("Page", .45)
def _page():
    """Newsprint: it rustles, and then it lands."""
    x, t = hiss(.55, 1100, 6500, 8), clock(.55)
    crackle = 1 + 1.6 * np.repeat(np.random.default_rng(2).random(56) ** 4, len(t) // 55 + 1)[:len(t)]
    return x * crackle * np.sin(np.pi * np.minimum(t / .5, 1)) ** 1.5 + mix(.55, (.44, dying(hiss(.1, 150, 900, 3), .02), .8))


@sound("Gavel", .95)
def _gavel():
    return mix(.4, (0, dying(hiss(.03, 600, 5000), .003, .0005), .7), (0, ring((335, 790, 1310), .4, .035)), (.012, dying(wavy([190, 120], .3, "round"), .05), .8))


# -- the fortune teller --------------------------------------------------------------

BELLS = [n for n in range(84, 116) if n % 12 in (0, 2, 4, 7, 9)]           # five notes, over and over, so any of them go together


def _chimes(long, order, each, half, seed):
    """Little tubes of metal on strings, touched one after another. order: which of BELLS. each: seconds from one to the next, near enough."""
    r, when, parts = np.random.default_rng(seed), 0., []
    for n in order:
        high = note(n) * r.uniform(.997, 1.003)
        rest = max(long - when, .05)
        parts.append((when, ring([p for p in (high, high * 2.756, high * 5.404) if p < 9500], min(rest, half * 7), half * r.uniform(.8, 1.2)), r.uniform(.45, 1)))
        when += each * r.uniform(.6, 1.4)
    return mix(long, *parts)


@sound("Chimes, Falling", .5)
def _chimes_falling():
    """A hand along all of them, from the smallest."""
    return _chimes(1.7, BELLS[::-1], .05, .16, 7)


@sound("Chimes, Rising", .5)
def _chimes_rising():
    return _chimes(2., [*BELLS, BELLS[-3], BELLS[-1]], .055, .2, 3)


@sound("Sparkle", .38)
def _sparkle():
    """Only a few of the smallest, in no order."""
    return _chimes(1.1, [BELLS[k] for k in (6, 9, 8, 11, 10, 13, 12, 9, 13)], .055, .11, 5)


# -- the casino and the lottery ----------------------------------------------------

@sound("Peg", .5)
def _peg():
    return dying(hiss(.04, 1200, 5000, 7), .004, .0005) + .8 * dying(wavy(980, .04, "round"), .006, .0005)


@sound("Lever", .6)
def _lever():
    return mix(.55, *[(.05 * k, dying(hiss(.03, 500, 3000, k), .005), .5 + .05 * k) for k in range(6)], (.36, dying(wavy([260, 140], .18), .03)), (.36, dying(hiss(.1, 200, 1800, 9), .015)))


@sound("Reels", .28, True)
def _reels():
    return mix(1., *[(k / 16, dying(hiss(.04, 500, 3500, k % 5), .006), .7) for k in range(16)], (0, wavy(64, 1., "soft"), .25), around=True)


@sound("Reel Stop", .7)
def _reel_stop():
    return mix(.2, (0, dying(hiss(.06, 200, 2400), .01)), (0, dying(wavy([240, 150], .2, "soft"), .03)), (0, ring((1350, 2110), .2, .03), .3))


def _bell(high=1): return ring((1046 * high, 2093 * high, 2830 * high, 4210 * high), 1.3, .22)


@sound("Bell", .6)
def _one_bell():
    return _bell()


@sound("Jackpot", .75)
def _jackpot():
    """The bell on top, and what comes out at the bottom."""
    r = np.random.default_rng(7)
    return mix(2.6, *[(k * .085, dying(ring((1760, 3730), .3, .05), .06), .7) for k in range(22)], *[(.3 + 2 * q, ring((r.uniform(2600, 5200), 6900), .12, .03), .45) for q in r.random(34)])


@sound("Gallop", .4, True)
def _gallop():
    """Six feet, or eight. It's hard to say, with some of them."""
    hoof = lambda k: dying(wavy([210 - 14 * k, 90], .08, "round"), .016) + .5 * dying(hiss(.08, 300, 1800, k), .008)
    return mix(.96, *[(b + a, hoof(k), .9 - .15 * k) for b in (0, .32, .64) for k, a in enumerate((0, .085, .17))], around=True)


@sound("Pop", .6)
def _pop():
    return dying(wavy([330, 1150], .07, "round"), .022)


@sound("Ball", .4)
def _ball():
    """Ping-pong."""
    tock = dying(wavy(1320, .05, "round"), .007, .0005) + .3 * dying(hiss(.05, 1500, 6000), .003)
    return mix(.42, (0, tock), (.19, tock, .5), (.31, tock, .25))


# -- the old games ---------------------------------------------------------------

@sound("Blip", .4)
def _blip():
    return dying(wavy([520, 780], .06), .03)


@sound("Drop", .7)
def _drop():
    return mix(.18, (0, wavy([900, 200], .06), .35), (.05, dying(wavy([170, 70], .13, "soft"), .03)), (.05, dying(hiss(.08, 100, 1500), .012), .6))


@sound("Row", .5)
def _row():
    return tune((72, 76, 79, 84), .06, half=.05)


@sound("Four Rows", .55)
def _four_rows():
    return tune((72, 76, 79, 84, 79, 84, 88, 91, 96), .075, half=.07)


@sound("Game Over", .5)
def _game_over():
    return tune((67, 66, 65, 64, None, 60, None, 55, 48), .13, half=.12)


@sound("Launch", .5)
def _launch():
    return between(wavy([300, 1500, 1900], .3, "thin") * .5 + hiss(.3, 900, 5000) * .8, 200, 6000) * np.linspace(1, 0, round(.3 * RATE)) ** 1.4


@sound("Burst", .7)
def _burst():
    return dying(hiss(.6, 60, 1500), .11) + .8 * dying(wavy([170, 45], .6, "soft"), .1)


@sound("City", .95)
def _city():
    return dying(hiss(1.3, 30, 700, 3), .28) + dying(wavy([110, 28], 1.3, "soft"), .22) + .3 * dying(hiss(1.3, 700, 4000, 4), .08)


@sound("Empty", .4)
def _empty():
    return mix(.16, (0, wavy(130, .05)), (.08, wavy(110, .07)))


@sound("Count", .35)
def _count():
    return dying(wavy(1320, .04), .015)


@sound("Red Alert", .5)
def _red_alert():
    return np.concatenate([wavy([420, 940], .3) for _ in range(4)])


@sound("Splash", .7)
def _splash():
    r = np.random.default_rng(6)
    return mix(1.1, (0, dying(hiss(1.1, 250, 3800), .16)), (0, dying(wavy([160, 60], .3, "round"), .06)), *[(.25 + .7 * q, dying(wavy([r.uniform(380, 700), r.uniform(900, 1500)], .06, "round"), .02), .35) for q in r.random(11)])


@sound("Shot", .8)
def _shot():
    return dying(hiss(.5, 150, 5500), .035, .0005) + .35 * dying(hiss(.5, 80, 900, 2), .12)


@sound("Dirge", .5)
def _dirge():
    """Chopin's, 1839. They'd have known it."""
    keys = (46, .5), (46, .38), (46, .12), (46, .5), (49, .38), (48, .12), (48, .38), (46, .12), (46, .38), (45, .12), (46, .8)
    at, parts = 0, []
    for n, long in keys:
        parts.append((at * 1.25, dying(wavy(note(n + 12), long * 1.25 + .1, "thin"), long * .8, .01)))
        at += long
    return between(mix(at * 1.25 + .1, *parts), 60, 2600)


@sound("Harmonica", .5)
def _harmonica():
    """The first bar or two of Oh! Susanna, 1848. It was new."""
    keys = (60, .5), (62, .5), (64, 1), (67, 1), (67, 1.5), (69, .5), (67, 1), (64, 1), (60, 1.5), (62, .5), (64, 1), (64, 1), (62, 1), (60, 1), (62, 2)
    at, parts = 0, []
    for n, long in keys:
        t = clock(long * .2)
        reed = wavy(note(n + 12), long * .2, "thin") * (.8 + .2 * np.sin(2 * np.pi * 6 * t)) * np.minimum(t / .015, 1) * np.minimum((t[-1] - t) / .02, 1)
        parts.append((at * .2, reed))
        at += long
    return between(mix(at * .2, *parts), 200, 3800)


@sound("Fanfare", .55)
def _fanfare():
    top = mix(1.7, *[(when, dying(wavy(note(n), long, "thin"), long * .8, .008)) for n, when, long in ((67, 0, .14), (67, .15, .14), (67, .3, .14), (72, .45, .4), (76, .75, .3), (79, 1., .7))])
    low = mix(1.7, *[(when, dying(wavy(note(n), long, "saw"), long * .7, .01)) for n, when, long in ((48, 0, .4), (52, .45, .3), (55, .75, .25), (60, 1., .7), (64, 1., .7))])
    return between(top + .5 * low, 100, 5000)


# -- Miami -----------------------------------------------------------------------

@sound("Boop", .4)
def _boop():
    return dying(wavy(494, .08), .04)


@sound("Beep", .45)
def _beep():
    return mix(.2, (0, wavy(784, .06), .8), (.07, dying(wavy(1175, .12), .05)))


def _horn(a, b, long):
    t = clock(long)
    return between(wavy(a, long, "saw") + wavy(b, long, "saw"), 260, 3400) * np.minimum(t / .012, 1) * np.minimum((t[-1] - t) / .02, 1)


@sound("Honk", .7)
def _honk():
    return _horn(415, 523, .3)


@sound("Honk Honk", .65)
def _honk_honk():
    return mix(.5, (0, _horn(350, 440, .13)), (.2, _horn(350, 440, .28)))


@sound("Taxi", .6)
def _taxi():
    return mix(1.0, *[(k, _horn(466, 587, long)) for k, long in ((0, .1), (.16, .1), (.32, .62))])


@sound("Bus Horn", .8)
def _bus():
    return _horn(233, 294, .75) + .6 * _horn(175, 349, .75)


@sound("Crash", .85)
def _crash():
    r = np.random.default_rng(9)
    return mix(.9, (0, dying(hiss(.9, 120, 4500), .06, .0005)), (0, dying(wavy([140, 60], .3, "soft"), .05)), *[(.06 + .5 * q, ring((r.uniform(1900, 5000), 6100), .2, .03), .3) for q in r.random(16)], (.42, ring((620, 1390, 2250), .4, .06), .4))


@sound("Clonk", .65)
def _clonk():
    return mix(.3, (0, ring((430, 1010, 1730), .3, .035)), (0, dying(hiss(.04, 300, 3500), .006), .8))


@sound("Skid", .5)
def _skid():
    t = clock(.75)
    return (between(wavy([1500, 1250, 900], .75, "saw") * (1 + .5 * np.sign(hiss(.75, 0, 90))), 700, 4200) + .5 * hiss(.75, 900, 3500)) * np.minimum(t / .03, 1) * (1 - t / .75) ** .6


@sound("Vroom", .5)
def _vroom():
    t = clock(.7)
    return between(wavy([55, 130, 105], .7, "saw") + .6 * wavy([27, 66, 52], .7, "thin"), 40, 900) * np.minimum(t / .05, 1) * (1 - t / .7) ** .5


@sound("Spray", .4)
def _spray():
    t = clock(1.8)
    return hiss(1.8, 2500, 9000) * np.minimum(t / .03, 1) * np.where(np.abs(t - .62) < .07, .08, 1) * np.where(np.abs(t - 1.25) < .05, .08, 1)


@sound("Cash", .6)
def _cash():
    return mix(.9, (0, dying(hiss(.05, 400, 3500), .008), .7), (.07, dying(hiss(.05, 300, 2800, 2), .01), .7), (.14, _bell(1.5)[:round(.76 * RATE)]))


@sound("Pow", .75)
def _pow():
    return mix(.3, (0, dying(hiss(.12, 250, 3200), .014, .0005)), (0, dying(wavy([230, 65], .3, "soft"), .035)))


@sound("Shutter", .55)
def _shutter():
    """For the photograph: the front, and then the side."""
    return mix(.9, (0, dying(hiss(.03, 1200, 6000), .004)), (.05, dying(hiss(.05, 700, 5000, 3), .008), .8), (.12, wavy([3400, 7200], .75, "round") * np.linspace(1, 0, round(.75 * RATE)) ** 2, .16))


@sound("Clank", .55)
def _clank():
    return ring((880, 1870, 3140), .3, .04)


@sound("Squish", .35)
def _squish():
    t = clock(.2)
    return hiss(.2, 500, 2600) * np.sin(np.pi * t / .2)


@sound("Siren", .42, True)
def _siren():
    """Up and down, up and down, and then in a hurry."""
    slow = [520, 1180, 520]
    quick = [560, 1240] * 4 + [520]
    x = np.concatenate([wavy(slow, 1.6), wavy(slow, 1.6), wavy(quick, 1.6)])
    return between(x, 300, 2600)


@sound("Vacuum", .3, True)
def _vacuum():
    return between(wavy(180, 1., "saw") + .5 * wavy(362, 1., "saw") + 1.5 * hiss(1., 300, 3800), 120, 4200)


@sound("Disk Drive", .3, True)
def _disk():
    """Disk 1 of 638."""
    r = np.random.default_rng(638)
    step = lambda high: dying(wavy(high, .035), .012)
    at, parts = 0, [(0, hiss(3., 80, 500), .18)]
    while at < 2.8:
        for _ in range(r.integers(2, 9)):
            parts.append((at, step(r.choice((98, 110, 147, 165))), .9))
            at += .045
        at += r.choice((.08, .2, .34))
    return mix(3., *parts, around=True)


BEAT = .5
CHORDS = ((57, 60, 64), (53, 57, 60), (55, 59, 62), (52, 55, 59)) * 2                    # A minor, F, G, E minor, twice around
LEAD = {4: ((0, 76), (.75, 74), (1.5, 72), (2.5, 74), (3, 76)), 5: ((0, 77), (.75, 76), (1.5, 72), (2.5, 69), (3, 72)), 6: ((0, 74), (.75, 71), (1.5, 74), (2.5, 79), (3, 78)), 7: ((0, 76), (1.5, 71), (2, 74), (2.5, 76), (3, 79), (3.5, 83))}


@functools.lru_cache(1)
def _song():
    """Eight bars that never were a hit: a drum machine, a bass that can't sit still, and the cowbell. It's Miami."""
    kick = dying(wavy([190, 62, 46], .28, "round"), .06)
    clap = mix(.25, *[(k * .011, dying(hiss(.2, 900, 4200, k), .004 if k < 3 else .035)) for k in range(4)])
    hat, open_ = dying(hiss(.05, 5500, 10000), .008), dying(hiss(.2, 5000, 10000, 2), .035)
    cow = dying(between(wavy(562, .22) + wavy(845, .22), 500, 3800), .04)
    parts = []
    for bar, chord in enumerate(CHORDS):
        for b in range(4):
            at = (bar * 4 + b) * BEAT
            parts += [(at, kick, 1.), (at + BEAT / 2, open_, .32), *[(at + k * BEAT / 4, hat, .2 if k % 2 else .3) for k in range(4)]]
            if b % 2:
                parts.append((at, clap, .6))
            for k in range(4):                              # up an octave and down again
                if k or b % 2:
                    low = wavy(note(chord[0] - 24 + 12 * (k % 2)), BEAT / 4, "saw")
                    parts.append((at + k * BEAT / 4, dying(between(low, 30, 700), .07, .004), .62))
        for when in (0, .75, 1.5, 2.5, 3.25):               # the big hair
            stab = sum(wavy(note(n + 12), .3, "thin") + wavy(note(n + 12) * 1.006, .3, "saw") for n in chord)
            parts.append(((bar * 4 + when) * BEAT, dying(between(stab, 250, 3200), .07, .005), .34))
        for when in (.5, 1, 1.75, 2.5, 3, 3.5) if bar % 2 else (.5, 1.75, 2.5):
            parts.append(((bar * 4 + when) * BEAT, cow, .22))
        for when, n in LEAD.get(bar, ()):
            t = clock(.42)
            parts.append(((bar * 4 + when) * BEAT, dying(between(np.where((note(n) * t + .004 * np.sin(2 * np.pi * 5.5 * t)) % 1 < .5, 1., -1.), 200, 4200), .16, .01), .36))
    return mix(len(CHORDS) * 4 * BEAT, *parts, around=True)


@sound("Dance", .95, True)
def _dance():
    return np.tanh(_song() * 1.8)


@sound("Dance, Next Door", .65, True)
def _next_door():
    """The same song, from across the room. Not much of it is bass, or a small loudspeaker would have nothing to play."""
    return np.tanh(between(_song(), 140, 1300) * 2.2)
