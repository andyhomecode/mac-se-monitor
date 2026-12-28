"""Four old games, each an app of its own in the Games folder: Tetris, Missile Command, Mario Bros. and Oregon Trail (Andy, December 27, 2026). They're in oldgames/, and this is the cabinet.

By itself each one plays, as they did in the arcade when nobody had a quarter. Opened by hand, or at a touch of the right knob, it's somebody's: first how to play, then a new game.
Tetris and Missile Command take both knobs, as Andy asked, and in Mario Bros. either one runs. There a press of the left one goes on to the next app. Oregon Trail is all on the right one."""
import random
import time

import art
import icons
from minigames.kit import Pen, hand, knob
from oldgames.missiles import Missiles
from oldgames.plumbers import Plumbers
from oldgames.tetris import Tetris
from oldgames.trail import Trail
from paint import wrapped
from screen import W, font

FPS, SECONDS = 30, 62
HOW = 12                                                    # seconds that how to play it stays up, if nobody presses


class OldGame:
    """What the four of them share. kind: the game."""
    kind = None
    fps, seconds, frames = FPS, SECONDS, SECONDS * FPS
    uses = needs = ()
    box, enter = None, "iris"
    short_for, long_for, hands, away = 30, 180, 120, 60     # away: seconds until they've gone

    def __init__(self, sample=False, when=None):
        self.touched = 0.
        self.begin()

    def _new(self, live):
        self.live, self.game = live, self.kind(random.Random(random.random()), live)

    def begin(self):
        """Nobody's there."""
        self._new(False)
        self.how, self.last, self.ticked = None, 0, 0.

    def _mine(self):
        self._new(True)
        self.how = self.ticked = self.touched = time.time()

    def hands_on(self, by_hand):
        if by_hand and not self.live:
            self._mine()

    @property
    def din(self):
        """It only makes a noise when it's somebody's. In the arcade they never stopped."""
        return self.game.din if self.live else None

    @property
    def both(self):
        return self.live and self.kind.both

    # -- the knobs

    def _touch(self):
        """False if it was playing by itself until now."""
        self.touched = time.time()
        if self.live:
            self._catch_up()
            return True
        self._mine()

    def turned(self, way, which="R"):
        if self._touch() and self.how is None and self.game.over is None:
            self.game.turn(which, way)

    def turned_left(self, way):
        self.turned(way, "L")

    def pressed(self):
        if not self._touch():
            return
        g = self.game
        if self.how is not None:
            self.how = None if self.touched - self.how > .3 else self.how
        elif g.over is None:
            g.press()
        elif g.t - g.over > 1.5:                            # another quarter
            self._new(True)

    def quit(self):
        self.begin()

    # -- time

    def _catch_up(self):
        now = time.time()
        if self.how is not None and now - self.how > HOW:
            self.how = None
        many = int((now - self.ticked) * FPS)
        if self.how is None:
            for _ in range(min(many, 6)):
                self.game.tick(1 / FPS)
        self.ticked = max(self.ticked + many / FPS, now - 1 / FPS)

    def frame(self, i):
        if self.live:
            if time.time() - self.touched > self.away:
                self.begin()
                self.last = i
            else:
                self._catch_up()
        else:                                               # it goes by the show's frames, so it waits when that does
            if i < self.last:
                self.begin()
            for _ in range(min(i - self.last, 4)):
                self.game.tick(1 / FPS)
                if self.game.over is not None and self.game.t - self.game.over > self.game.after:
                    self._new(False)
            self.last = i
        p = Pen(0.)
        self._how(p, time.time() - self.how) if self.how is not None else self.game.draw(p)
        return p.dots()

    def _how(self, p, t):
        """What it is, and what each knob does."""
        g = self.kind
        p.say(g.title, 256, 6, 48, 1.); p.box(24, 68, W - 24, 71, 1., None)
        for k, row in enumerate(wrapped(g.goal, font(24, "Geneva", "bold"), W - 24)[:2]):
            p.say(row, 256, 78 + k * 30, 24, 1.)
        for which, turns, push, x in ((("L", g.left, "", 132),) if g.both else ()) + (("R", g.right, g.push, 380 if g.both else 256),):
            knob(p, x, 194, 36, t, bool(turns), bool(push))
            p.paste(*hand(which == "R"), x - 114 if which == "L" else x + 50, 176)
            p.say(f"Turn: {turns.lower()}", x, 250, 24, 1.)
            if push:
                p.say(f"Press: {push[0].lower() + push[1:]}", x, 280, 24, 1.)
        if t % 1 < .6:
            p.say("Press to start", 256, 312, 24, 1.)


class TetrisApp(OldGame):
    name, title, kind = "tetris", "Tetris", Tetris
    loading = "Waiting for the long one\u2026", art.bigger(icons.TETROMINO)


class MissileCommand(OldGame):
    name, title, kind = "missiles", "Missile Command", Missiles
    loading = "Counting the cities\u2026", art.bigger(icons.MISSILE)


class MarioBros(OldGame):
    name, title, kind = "mario", "Mario Bros.", Plumbers
    loading = "Going down the drain\u2026", art.bigger(icons.PLUMBER)


class OregonTrail(OldGame):
    name, title, kind, away, hands = "oregon", "Oregon Trail", Trail, 150, 180
    loading = "Yoking the oxen\u2026", art.bigger(icons.WAGON)
