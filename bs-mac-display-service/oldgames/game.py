"""What every old game is made with. scenes/oldgames.py tells it that time has gone by (step), and of every click of a knob (turn) and every press; and it draws itself.
What it makes a noise about, it tells its din (effects.py). bot(dt) is somebody pretty good playing it. When it's over, over is when that was."""
import random

import effects
from screen import H, W, font


class Game:
    title, goal = "", ""
    left = right = push = ""                                # what each knob does, for the page before it
    both = True                                             # is the left knob for the game?
    best = 0                                                # the highest score, since the server started
    after = 5.                                              # seconds that the end of it stays up

    def __init__(self, rng=None, live=False):
        self.rng, self.live = rng or random.Random(), live
        self.t, self.over, self.score, self.din = 0., None, 0, effects.Din()
        self.setup()

    def setup(self):
        pass

    def turn(self, which, way):
        pass

    def press(self):
        pass

    def step(self, dt):
        pass

    def bot(self, dt):
        pass

    def draw(self, p):
        pass

    # -- what the cabinet calls

    def tick(self, dt):
        if not self.live and self.over is None:
            self.bot(dt)
        self.t += dt
        self.step(dt)

    def end(self):
        if self.over is None:
            self.over = self.t
            if self.live:
                type(self).best = max(self.best, self.score)

    def game_over(self, p, words="GAME OVER", y=100, g=0.):
        """The box at the end, with the score."""
        t = self.t - self.over
        if t < .8:
            return
        p.box(66, y, W - 66, y + 142, g, 1. - g, 4); p.box(73, y + 7, W - 73, y + 135, None, 1. - g, 2)
        size = 48 if font(48, "Geneva", "bold").getlength(words) < 350 else 36
        p.say(words, W / 2, y + 8, size, 1. - g)
        p.say(f"{self.score:,}", W / 2, y + 56, 36, 1. - g)
        said = f"Best: {self.best:,}" if self.live and t % 4 < 2 else "Press to play again" if self.live else "Press to play"
        p.say(said, W / 2, y + 99, 24, 1. - g)
