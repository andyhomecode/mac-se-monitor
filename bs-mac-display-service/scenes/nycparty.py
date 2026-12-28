"""NYC Party: 30 very small games about New York, a few seconds each, for one knob or both. Before each a subway sign says how, and points at the knob.
The points are subway tokens. When the round's over they fall into a backpack.

By itself it plays them, pretty well: one, two or three of them, by its Time to Show. A turn or a press of the right knob, and it's somebody's: they can pick one game, or have the whole party.
While somebody's playing, both knobs are for the game, and a press of the left one goes on to the next app, unless the game wants it.
The games are in minigames/."""
import math
import random
import time

import art
import icons
from minigames import endings, in_season
from minigames.kit import Pen, bullet, ease, folk, front, hand, head, knob, token
from paint import wrapped
from scenes.catfacts import Deck
from screen import H, W, font

FPS = 30
TITLE, SPLASH, FINALE, READ = 2.4, 2.7, 9.5, 3.4            # seconds. READ: the splash, when somebody's to play
ROUND = 6                                                   # games in one, for somebody
GAMES = {"Short": 1, "Medium": 2, "Long": 3}                # and by itself (tour.py)
ALL = 170                                                   # seconds that it's on when somebody opened it
QUICK = 24                                                  # seconds that the only one may take
EACH = 16                                                   # seconds for a game, about
HOLD = 3                                                    # seconds that the backpack waits for the next app, if that's late
AWAY = 45                                                   # seconds until they've gone
WHOLE = "The Whole Party"
RANKS = (.25, "Tourist"), (.45, "From New Jersey"), (.62, "Moved here in May"), (.78, "New Yorker"), (.9, "Born here"), (9, "The Mayor")


class Party:
    """One round, and what's before and after it."""

    def __init__(self, live, deal, only=None):
        self.live, self.deal, self.only, self.many = live, deal, only, GAMES["Medium"]
        self.rng = random.Random(random.random())
        self.t = self.since = 0.                            # all of it, and what's on now
        self.mode, self.game, self.scores = "title", None, []
        self.at = 0                                         # what's picked on the title. 0: everything
        self.dancers = [folk(self.rng) for _ in range(7)]
        self.touched = set()
        self.games = in_season()

    def _go(self, mode):
        self.mode, self.since = mode, 0.

    def lasts(self):
        """How many seconds it'll have taken by itself. Nobody knows until the last game's over."""
        if self.mode == "finale":
            return self.t - self.since + FINALE
        return max(TITLE + self.many * (SPLASH + EACH) + FINALE, self.t + FINALE + 5)

    def next(self):
        """Another game, or that was the last one."""
        many = self.many if not self.live else 1 if self.only else ROUND
        if len(self.scores) < many:
            kind = self.only or self.deal()
            while not self.live and many == 1 and (kind.usual or kind.seconds) + kind.after + kind.closing > QUICK:
                kind = self.deal()
            self.game, self.touched = kind(self.rng), set()
            self._go("splash")
        else:
            self._go("finale")

    def step(self, dt):
        self.t += dt
        self.since += dt
        if self.mode == "title":
            if not self.live and self.since > TITLE:
                self.next()
        elif self.mode == "splash":
            if self.since > (READ if self.live else SPLASH):
                self._go("play")
        elif self.mode == "play":
            g = self.game
            if not self.live:
                moves = g.bot()
            elif getattr(g, "two", False) and g.t > 1.2:    # nobody's at the other knob
                moves = g.bot([k for k in (0, 1) if "LR"[k] not in self.touched])
            else:
                moves = []
            for m in moves:
                g.does(*m)
            g.tick(dt)
            if g.over is not None and g.t > g.over + g.after + g.closing:
                self.scores.append((g.title, g.tokens))
                self.next()

    # -- the knobs

    def turn(self, which, way):
        if self.mode == "title" and which == "R":
            self.at = (self.at + way) % (len(self.games) + 1)
        elif self.mode == "play":
            self.touched.add(which)
            self.game.does("turn", which, way)

    def press(self, which):
        """True if it was for the game."""
        if self.mode == "play":
            if which in self.game.on and self.game.push:
                self.game.does("press", which)
                self._skip()
                return True
            if which == "R":
                self._skip()
            return which == "R"
        if which == "L":
            return False
        if self.mode == "title":
            self.only = self.games[self.at - 1] if self.at else None
            self.scores = []
            self.next()
        elif self.mode == "splash" and self.since > .4:
            self._go("play")
        elif self.mode == "finale" and self.since > 1.5:
            self.scores = []
            self._go("title")
        return True

    def _skip(self):
        """They've seen this ending."""
        g = self.game
        if g.over is not None and g.t > g.over + g.after + min(.7, g.closing):
            g.t = g.over + g.after + g.closing

    # -- the pictures

    def draw(self):
        p = Pen(0.)
        getattr(self, "_" + self.mode)(p)
        return p.dots()

    def _title(self, p):
        t = self.since
        for k in range(26):                                 # the skyline, with its lights on
            h = 60 + (k * 47) % 96
            x = k * 21 - 8
            p.box(x, 210 - h, x + 22, 300, .22, .5, 1)
            for a in range(2):
                for b in range(h // 12):
                    if (k * 5 + a * 3 + b * 7 + int(t * 1.5 + k) // 3) % 4 == 0:
                        p.box(x + 5 + a * 8, 216 - h + b * 12, x + 9 + a * 8, 222 - h + b * 12, 1., None)
        for n, c in enumerate("NYC PARTY"):
            if c != " ":
                x, y = 56 + n * 50, 60 + 7 * math.sin(t * 5 - n * .8)
                p.disc(x, y, 27, 1., 0., 3); p.say(c, x + 1, y - 29, 48, 0.)
        for k, w in enumerate(self.dancers):
            a = t * 8 + k * 1.3
            front(p, 40 + k * 72, 262 - 7 * abs(math.sin(a)), 138, w, None, ((-28, 88 + 12 * math.sin(a)), (28, 88 - 12 * math.sin(a))), "glad" if k % 2 else "shout", math.sin(a), math.sin(a))
        if self.live:
            p.box(0, 262, W, H, 0., None)
            name = self.games[self.at - 1].title if self.at else WHOLE
            p.box(66, 268, 446, 308, 1., None, r=8); p.say(name, 256, 271, 24, 0.)
            for s in (-1, 1):
                q = 4 * math.sin(t * 6)
                p.poly([(256 + s * (214 + q), 288), (256 + s * (198 + q), 274), (256 + s * (198 + q), 302)], 1., None)
            p.say("Turn to pick. Press to play.", 256, 312, 24, 1.)
        else:
            p.box(0, 262, W, H, 0., None)
            p.say(f"{len(self.games)} games. No parking.", 256, 282, 36, 1.)

    def _splash(self, p):
        """How it's played, on a subway sign."""
        g, t = self.game, self.since
        p.box(0, 10, W, 13, 1., None)
        size = next((s for s in (48, 36, 24) if font(s, "Geneva", "bold").getlength(g.title) < W - 96), 24)
        bullet(p, 42, 52, 29, g.letter)
        p.say(g.title, 84, {48: 23, 36: 31, 24: 37}[size], size, 1., 0)
        f = font(24, "Geneva", "bold")
        for k, row in enumerate(wrapped(g.goal, f, W - 28)[:2]):
            p.say(row, 256, 88 + k * 32, 24, 1.)
        sides = (("L", g.left, 142), ("R", g.right, 370))
        for which, turns, x in sides:
            push = g.push if which in g.on else ""
            used = bool(turns or push)
            knob(p, x, 214, 36, t, bool(turns), bool(push), used)
            if used:
                q = 5 * math.sin(t * 7)
                p.paste(*hand(which == "R"), x - 118 + q if which == "L" else x + 54 - q, 196)
            rows = [w for w in (turns and (turns if getattr(g, "two", False) else f"Turn: {turns.lower()}"), push and f"Press: {push.lower()}") if w]
            for k, row in enumerate(rows):
                small = 24 if font(24, "Geneva", "bold").getlength(row) < 250 else 18
                x_ = x if g.left or "L" in g.on and g.push else 300
                p.say(row, min(max(x_, 8 + font(small, "Geneva", "bold").getlength(row) / 2), W - 8 - font(small, "Geneva", "bold").getlength(row) / 2), 272 + k * 32, small, 1.)

    def _play(self, p):
        g = self.game
        end = g.t - g.over - g.after if g.over is not None else -1
        if end >= 0 and g.closing:
            endings.draw(p, g, end)
        else:
            g.draw(p)
        p.box(0, 0, W, 11, 0., None)
        if g.clock:
            p.box(2, 2, 2 + (W - 5) * (g.left_s / g.seconds if g.over is None else 0), 8, 1., None)
        if g.over is not None and g.t - g.over > .5:
            self._result(p, g, g.t - g.over - .5)

    @staticmethod
    def _result(p, g, t):
        y = 258 + 90 * (1 - ease(t / .16))
        p.box(0, y, W, y + 90, 0., None); p.box(0, y + 3, W, y + 5, 1., None)
        f = font(36, "Geneva", "bold")
        size = 36 if f.getlength(g.says) < W - 20 else 24
        p.say(g.says, 256, y + (6 if size == 36 else 12), size, 1.)
        n = min(int(t / .07), g.tokens)
        if g.tokens > 0:
            for k in range(n):
                p.paste(*token(14, 0), 256 - g.tokens * 17 + k * 34 + 2, y + 49)
        elif t > .1:
            p.say("No tokens" if not g.tokens else f"{-g.tokens} tokens off", 256, y + 48, 24, .8)

    def _finale(self, p):
        """The tokens come down, and a backpack comes up."""
        t, total = self.since, max(sum(n for _, n in self.scores), 0)
        most = 10 * max(len(self.scores), 1)
        p.box(0, 0, W, H, 0., None); p.box(0, 10, W, 13, 1., None)
        up = ease((t - .4) / .6)
        gap = min(3.6 / max(total, 1), .16)
        start, fall = 1.1, .55
        landed = min(max(int((t - start - fall) / gap) + 1, 0), total) if t > start + fall else 0
        half = (len(self.scores) + 1) // 2
        for k, (name, n) in enumerate(self.scores):         # what each was
            left = k < half
            x, y = (12, 72 + k * 52) if left else (W - 12, 72 + (k - half) * 52)
            if len(self.scores) > 1:
                p.say(name, x, y, 18 if font(18, "Geneva", "bold").getlength(name) < 166 else 14, 1., 0 if left else 1)
                p.say(n, x + (30 if left else -30), y + 19, 24, 1., 0 if left else 1); p.paste(*token(10, int(t * 8 + k) % 8), x if left else x - 23, y + 24)
        jolt = 3 if landed and (t - start - fall) % gap < .04 and landed < total else 0
        y = H + 200 - 200 * up + jolt
        cx = 256
        p.arc(cx, y - 172, 26, 180, 360, .8, 7)             # the back of it, then what falls in, then the front
        p.oval(cx - 76, y - 176, cx + 76, y - 132, .15, 1., 3)
        for k in range(total):
            q = (t - start - k * gap) / fall
            if 0 < q < 1:
                x = cx + 46 * math.sin(k * 2.4) * (1.6 - .8 * q)
                p.paste(*token(14, int(t * 14 + k) % 8), x - 15, -30 + (y - 150 + 14) * q * q)
        g = .45
        p.poly([(cx - 78, y - 154), (cx - 60, y - 142), (cx - 20, y - 133), (cx + 20, y - 133), (cx + 60, y - 142), (cx + 78, y - 154), (cx + 88, y + 20), (cx - 88, y + 20)], g, 1., 3)
        for s in (-1, 1):
            p.limb([(cx + s * 84, y - 120), (cx + s * 112, y - 60), (cx + s * 90, y + 10)], .3, 9, 1.)
        p.box(cx - 56, y - 88, cx + 56, y + 20, .7, 1., 3, r=10); p.box(cx - 56, y - 88, cx + 56, y - 62, .3, 1., 3, r=8); p.disc(cx, y - 66, 7, 1.)
        p.say("I", cx - 22, y - 50, 24, 0., .5, "New York"); p.disc(cx - 6, y - 38, 6, 0., None); p.disc(cx + 4, y - 38, 6, 0., None); p.poly([(cx - 12, y - 35), (cx + 10, y - 35), (cx - 1, y - 22)], 0., None); p.say("NY", cx + 28, y - 50, 24, 0., .5, "New York")
        done = landed >= total and t > start + fall + .4
        p.loud(landed, 256, 16, 72, 1., 0.)
        if done:
            rank = next(w for top, w in RANKS if total / most <= top)
            k = ease((t - start - fall - total * gap - .4) / .2)
            p.box(256 - 250 * k, 262, 256 + 250 * k, 338, 0., 1., 3, r=8)
            if k == 1:
                p.say(rank if total else "Walk home", 256, 262, 36, 1.)
                p.say("Press to play again" if self.live and t % 3 > 1.5 else f"{total} token{'s' * (total != 1)}. That\u2019s ${total}." if total else "It\u2019s nice out.", 256, 304, 24, 1.)


class Round:
    """So many games by itself, for tour.py. How long it is changes as they're played."""
    rate = FPS

    def __init__(self, scene, many):
        self.scene, self.many, self.base, self.last = scene, many, 0, 0
        self.playing = False                                # until then, it's only what somebody wants to know

    @property
    def seconds(self):
        p = self.scene.party
        return ALL if self.playing and p.live else p.lasts() if self.playing else TITLE + self.many * (SPLASH + EACH) + FINALE

    @property
    def frames(self):
        return self.base + round(self.seconds * FPS)

    def frame(self, i):
        if i < self.last:
            self.base = 0
        elif self.playing and i >= self.frames + HOLD * FPS:                    # nothing came: again
            self.base = i
        self.last, self.playing, self.scene.many = i, True, self.many
        return self.scene.frame(i - self.base)

    def frame_of(self, i):
        return None

    def first_stop(self, i):
        return 0


class NYCParty:
    name, fps = "nycparty", FPS
    seconds = TITLE + 2 * (SPLASH + EACH) + FINALE          # more or less
    frames = round(seconds * FPS)
    uses = needs = ()
    box, enter, title = None, "iris", "NYC Party"
    loading = "Hopping the turnstile\u2026", art.bigger(icons.TOKEN)
    rounds, many, hands = GAMES, GAMES["Medium"], 120
    deck, touched = Deck(), 0.

    def __init__(self, sample=False, when=None):
        self.party, self.last, self.ticked = None, 0, 0.
        self.begin()

    def round(self, many):
        return Round(self, many)

    def _deal(self):
        return self.deck.deal(in_season())

    def begin(self):
        self.party, self.last = Party(False, self._deal), 0

    def _mine(self):
        self.party, self.ticked = Party(True, self._deal), time.time()
        NYCParty.touched = self.ticked

    def hands_on(self, by_hand):
        if by_hand and not self.party.live:
            self._mine()

    @property
    def both(self):
        """Is the left knob for the game? All through somebody's round, so that turning it when one ends doesn't do something else."""
        p = self.party
        return p.live and (p.mode in ("splash", "play") or p.mode == "finale" and p.since < 1.5)

    def _touch(self):
        """False if it was ours until now: then they've only just sat down."""
        NYCParty.touched = time.time()
        if self.party.live:
            self._catch_up()
            return True
        self._mine()

    def turned(self, way):
        if self._touch():
            self.party.turn("R", way)

    def turned_left(self, way):
        if self._touch():
            self.party.turn("L", way)

    def pressed(self):
        if self._touch():
            self.party.press("R")

    def pressed_left(self):
        """True if the game wanted it. Otherwise it's how to leave."""
        return self.party.live and self._touch() and self.party.press("L")

    def quit(self):
        self.begin()

    def _catch_up(self):
        now = time.time()
        many = int((now - self.ticked) * FPS)
        for _ in range(min(many, 6)):
            self.party.step(1 / FPS)
        self.ticked = max(self.ticked + many / FPS, now - 1 / FPS)

    def frame(self, i):
        if self.party.live:
            if time.time() - NYCParty.touched > AWAY:
                self.begin()
                self.last = i
            else:
                self._catch_up()
        else:                                               # it goes by the show's frames, so it waits when that does
            if i < self.last:
                self.begin()
            self.party.many = self.many
            for _ in range(min(i - self.last, 4)):
                self.party.step(1 / FPS)
            self.last = i
        return self.party.draw()
