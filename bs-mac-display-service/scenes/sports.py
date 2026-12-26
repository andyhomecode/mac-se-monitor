"""Our teams: games to come as TV would put them up, the ones being played in an arena, and a scoreboard of light bulbs when all we know is the score."""
import copy
import datetime as dt

import numpy as np

import art
import feeds
import icons
from paint import black, pen, words
from scenes.arena import Game
from scenes.gazette import plain
from scenes.matchup import SPORTS, Matchup
from screen import H, W, font

FPS, EACH, MOST = 15, 8, 4
CHEERS = dict(on=("LET'S GO!", "MAKE SOME NOISE", "DEFENSE!"), won=("WE WIN!", "HOW ABOUT THAT"), lost=("WAIT TILL NEXT YEAR", "NEXT TIME"), soon=("PLAY BALL!", "GET YOUR PEANUTS"))
DOT = 4


def bulbs(text, f=None):
    """Words as a bool array, one bulb to a pixel."""
    pic = (f or font(12)).picture(plain(text))
    return pic[:, :max(np.flatnonzero(pic.any(0)).max() + 1, 1)] if pic.any() else pic


class Sports:
    name, fps, seconds = "sports", FPS, EACH * 2
    short_for, long_for = property(lambda self: min(self.long[0] / FPS, 25)), property(lambda self: min(max(self.frames / FPS, self.seconds * 1.5), 180))         # one game, or all of them
    uses = needs = "sports",
    nothing = "none of our teams are playing."
    box, enter, title = None, "barn door", "Sports"
    loading = "Finding our seats\u2026", art.bigger(icons.BALL)

    def __init__(self, sample=False, when=None):
        d = self._games(sample)
        order = dict(on=0, final=1, soon=2)
        self.games = sorted(d["games"], key=lambda g: (order[g["state"]], g["time"]))[:MOST]
        self.stills = [None if g.get("watch") and (g["watch"]["plays"] or g["watch"]["big"]) else
                       Matchup(g) if g["state"] == "soon" and g["sport"] in SPORTS else self._board(g) for g in self.games]
        self.arenas = [Game(g) if s is None else None for g, s in zip(self.games, self.stills)]
        self.long = [a.frames if a else FPS * EACH for a in self.arenas]
        self.frames = sum(self.long)
        self.seconds = min(sum(self.long[:2]), FPS * 60) / FPS

    def _games(self, sample):
        return feeds.facts("sports", sample)[0]

    def _big(self, f, lit, x, y):
        """Put a picture on the board with every pixel a bulb."""
        h, w = lit.shape
        big = np.kron(lit, np.ones((DOT, DOT), bool)) & np.tile(self._dot(), (h, w))
        part = f[y:y + h * DOT, x:x + w * DOT]
        part |= big[:part.shape[0], :part.shape[1]]

    def _dot(self):
        d = np.zeros((DOT, DOT), bool)
        d[:3, :3] = True
        return d

    def _board(self, g):
        f = black()
        f[62:250:DOT, 16:496:DOT] = True                    # unlit bulbs
        with pen(f) as d:
            d.rectangle((6, 6, 505, 336), None, 1); d.rectangle((9, 9, 502, 333), None, 1)
            d.rectangle((9, 9, 502, 48), 1)
            words(d, 256, 12, {"on": "In Progress", "final": "Final", "soon": "Coming Up"}[g["state"]] + ": " + g["sport"].capitalize(), font(24, "New York", "bold"), 0, .5)
            for x in (6, 505):
                d.line((x, 337, x, H), 1, 4)
            d.line((9, 256, 502, 256), 1); d.line((9, 300, 502, 300), 1)
            t = dt.datetime.fromtimestamp(g["time"])
            when = g["detail"] if g["state"] != "soon" and g["detail"] else f"{t:%A, %-I:%M %p}"
            words(d, 256, 264, when, font(24, "New York", "bold"), 1, .5)
        us, them = g["us"], g["them"]
        top, low = (them, us) if us["home"] else (us, them)             # visitors go on top
        for n, side in enumerate((top, low)):
            y = 66 + n * 92
            name = bulbs(side["name"].upper())[2:14]
            if name.shape[1] > (78 if side["score"] is not None else 112):
                name = bulbs(side["code"].upper())[2:14]
            self._big(f, name, 24, y + 18)
            if side["score"] is not None:
                digits = [bulbs(c, font(24)) for c in str(side["score"])]
                s = np.hstack([np.pad(p[np.ix_(p.any(1), p.any(0))], ((0, 0), (2, 0))) for p in digits])
                self._big(f, s, 488 - s.shape[1] * DOT, y + 6)
        if g["state"] == "soon":
            self._big(f, bulbs("AT")[2:14], 440, 66 + 48)
        return f

    def frame(self, i):
        k, n = 0, i % self.frames
        while n >= self.long[k]:
            n -= self.long[k]
            k += 1
        if self.arenas[k]:
            return self.arenas[k].frame(n)
        if isinstance(self.stills[k], Matchup):
            return self.stills[k].frame(n / FPS)
        g = self.games[k]
        f = self.stills[k].copy()
        mood = g["state"] if g["state"] != "final" else "won" if g["us"]["won"] else "lost"
        cheers = CHEERS[mood] if g["sport"] == "baseball" or mood != "soon" else ("SEE YOU THERE", "GET YOUR HOT DOGS")
        say = cheers[n // (FPS * EACH // 2) % len(cheers)]
        with pen(f) as d:
            if n // 6 % 4:
                words(d, 256, 304, say, font(24), 1, .5)
            for b in range(21):                             # lights chasing round the edge
                if (b + i // 3) % 3 == 0:
                    for y in (54, 251):
                        d.ellipse((18 + b * 23.4, y - 2, 22 + b * 23.4, y + 2), 1)
        if n < 10:                                          # the board fills in from the left
            f[62:250, 16 + 480 * (n + 1) // 10:500] = False
        return f


class Pretend(Sports):
    """What a game in play looks like, for when there isn't one: real plays from games in 2026, as if they were on now.

    It only comes on when it's asked for."""
    name, title, asked, with_ = "pretend", "Simulated Game", True, "sports"
    uses = needs = ()

    def __init__(self, sample=False, when=None):
        super().__init__(True)
        self.seconds = self.frames / FPS                    # all of them

    def _games(self, sample):
        games = [g for g in copy.deepcopy(feeds.facts("sports", True)[0]["games"]) if g.get("watch")]
        for g in games:
            w = g["watch"]
            if g["state"] == "final":                       # go back to its last score
                last = max(n for n, p in enumerate(w["plays"]) if p["scored"])
                w["plays"], w["chance"] = w["plays"][:last + 1], None
                w["period"], w["clock"] = w["plays"][-1]["period"], w["plays"][-1]["clock"]
            g.update(state="on", pretend=True)
            g["us"]["won"] = g["them"]["won"] = None
        return dict(games=games)
