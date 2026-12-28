"""Grand Theft Auto VI, as if it had been made for the Macintosh SE in 1987 and mailed on floppy disks: Leisure Suit Larry's manners, two people
from Leonida, and one car. A parody. It has nothing to do with Rockstar Games or Sierra, who would both have done it better.

Seven sets to walk through, and Miami from above to drive in (miami.py). All of it's the right knob. On foot, turning walks, and a press asks what
to do. In the car, turning steers, a press is the gas, on and off, and two are for backing up. A job has one place to get to, and then it's
MISSION COMPLETE, and they're back at the Flamingo, on foot. Whoever stops the car for a moment can get out, too.

By itself, it plays itself: Autopilot turns the same knob. It does that too when whoever was playing has gone for a snack. It's always a new game,
so there's always the loading screen, but a press skips that.

Crime doesn't pay. They can rob the store or the bank, or start a fight, and then it's a run to the car, and a chase, and they're always caught.

Whoever hits something has the police after them, coming down the same streets, until they've lost them. Bigfoot goes to the disco now and then."""
import collections
import math
import random
import time

import numpy as np

import art
import effects
import miami as m
import prefs
from paint import black, pen
from screen import H, W

FPS = 30
HANDS, AWAY = 90, 25                                        # seconds after the last touch that it stays, and until it plays by itself
LOAD, DANCE, SONG = 7.5, 11, 48                             # seconds of the loading screen, on the floor, and that the jukebox plays for a quarter
TALL = 4                                                    # one time in so many, he's there
CLICK, WALK, BEHIND = 13, 62, 21                            # how far a click of the knob walks, how fast, in fat dots a second, and how far behind the other one is
TWICE = .45                                                 # seconds: two presses closer than that are one, twice
STEER, GAS, BACK = math.radians(15), 98, -46                # for each click, and dots a second
NEAR = 34                                                   # that close, and they've arrived
CAR = 176                                                   # where it's parked, in front of the hotel
RUN, LAW, LEAD = 118, 116, 110                              # how fast they run, how fast the police do, and how far behind those start
PARKED = 2.6                                                # seconds with the engine off, and it asks if they're getting out
TANK = 300                                                  # seconds of gas, for a getaway that's going well
LOOT, BRAWL = 3.4, 5.5                                      # seconds to hold it up, and to fight
SAY, BIG = 3, 4                                             # how many of the screen's dots each of a letter's is

# (what the menu says, where they stand, [what happens], points, dollars, what it leads to). {me} is who's played, {you} is the other one.
THINGS = {
    "house": [
        ("Vacuum", 120, ["It's spotless. You found a sock, $1.35, and a very small alligator.", "It's spotless again. The alligator's bigger."], 20, 1.35, "vacuum"),
        ("Paint the wall", 74, ["It's turquoise. You'll have to take our word for it.", "It's flamingo pink now. It's a lot of look.", "It's back the way it was. {you} liked it before."], 20, 0, "paint"),
        ("Work out", 56, ["Eight! You can feel it. Mostly in your back.", "Eight more! Your sunglasses feel tight."], 20, 0, "workout"),
        ("Watch television", 98, ["Two detectives in white suits have a boat. You root for the other side."], 5, 0, None)],
    "beach": [
        ("Talk to the alligator", 92, ["He's in real estate. He has a lovely swamp to show you.", "He says the water's fine. He would."], 5, 0, None),
        ("Take a flamingo", 70, ["It's plastic. You take it anyway. You're a criminal now.", "You take another one. This is how it starts.", "They're all gone. The beach looks terrible."], 10, 0, "flamingo"),
        ("Get a tan", 128, ["You get a sunburn. In black and white, nobody can tell."], 5, 0, None),
        ("Call the lifeguard", 196, ["Nobody's there. He's gone to be in a television series."], 5, 0, None)],
    "hotel": [
        ("Steal the car", 176, ["The top's down and the keys are in it. It's a theft. It's an auto. It's pretty grand.", "Another one, in the same place. Who keeps leaving them here?",
                                 "This one has a bumper sticker: \"My other car is also stolen.\"", "The radio only gets one song. It's the one about the night."], 25, 0, "drive"),
        ("Look at the hotel", 112, ["The Flamingo. It's pink, with turquoise trim. You'll have to take our word for it."], 5, 0, None),
        ("Talk to {you}", 0, ["\"Trust?\" says {you}. \"Trust,\" says {me}. \"With the map?\" \"No.\"", "{you} says to stick together. It's easy. There's only one knob."], 5, 0, None),
        ("Feed the meter", 224, ["You put in a quarter. It's the one crime you won't commit."], 10, -.25, None)],
    "lounge": [
        ("Order a drink", 44, ["One pi\u00f1a colada. It's mostly umbrella.", "This one's only umbrella."], 5, -4, None),
        ("Talk to the white suit", 74, ["\"Hi. I'm Barry,\" he says. \"Is this seat taken?\" It's his own seat.", "He's 38, and still looking for love. He lost the manual."], 10, 0, None),
        ("Play the jukebox", 214, ["It's Phil Collins. It's always Phil Collins. You wait for the drums."], 5, -.25, "jukebox"),
        ("Dance", 146, ["You moonwalk into a table. The table gets more applause.", "Somebody asks if you're all right. You've never been better."], 20, 0, "dance"),
        ("Start a fight", 80, [""], 25, 0, "fight")],
    "shop": [
        ("Dress up {me}", 72, [""], 10, 0, "me"),
        ("Dress up {you}", 72, [""], 10, 0, "you"),
        ("Look in the mirror", 66, ["You look good. The mirror's from a carnival, but still."], 5, 0, None),
        ("Talk to the dummy", 150, ["It's the best talk you've had all day.", "It's changed its clothes. You're sure it has."], 5, 0, None),
        ("Look behind the curtain", 40, ["\"Occupied!\" says somebody with a deep voice. You can see a tail."], 5, 0, None)],
    "mart": [
        ("Talk to the alligator", 74, ["He's here for the chicken. There's a line behind him. It's not a close line."], 10, 0, None),
        ("Buy a hot dog", 176, ["It's been going around since 1983. You feel stronger. Then you don't."], 5, -.5, None),
        ("Rob the register", 184, ["\"This is a stickup,\" you say. She gives you a five. It's everything she's got."], 25, 5, "five"),
        ("Steal a candy bar", 128, ["You put it in your pocket. It doesn't fit in your pocket."], 15, 0, "candy"),
        ("Read a magazine", 128, ["A hard disk will hold 20 megabytes, it says. What would anyone put on it?"], 5, 0, None)],
    "bank": [
        ("Rob the bank", 128, ["\"Put it in a bag,\" you say. It's a hundred dollars, all in ones. It's a big bag."], 50, 100, "bag"),
        ("Look in the vault", 140, ["Somebody got here first. It was the president of the bank."], 10, 0, None),
        ("Open an account", 146, ["Eight percent interest, and a free toaster. You keep the toaster."], 10, 0, None),
        ("Use the money machine", 60, ["It wants your secret number. You try 1-2-3-4. It's everybody's."], 10, 20, None),
        ("Talk to the guard", 180, ["He's asleep. He's dreaming that he's in a game with colors."], 5, 0, None)]}
TALK = "Talk to the tall guy", 48, ["\"I like it here,\" says Bigfoot. \"If you tell anybody, who'll believe you? You were in a disco.\"",
                                 "He's down from New Paltz for the weekend. He had to shave to get in.", "\"Everybody has a blurry picture of me,\" he says. \"I'm just blurry.\""], 50, 0, None
# What there is to wear, how much, and what they say about it. miami.py knows what it looks like
CLOTHES = [("", "Your own clothes", 0, "Back to normal, or what passes for it in Miami."), ("tux", "A tuxedo", 20, "A secret agent. Everybody can tell."),
           ("suit", "A white suit", 12, "It's just like Barry's. He bought his new."), ("king", "The King", 18, "Thank you. Thank you very much."),
           ("astronaut", "An astronaut", 25, "The right stuff. It's rented."), ("pirate", "A pirate", 10, "The flamingo on the shoulder bites."),
           ("knight", "A knight", 15, "It's 94 degrees out. That's a baked potato."), ("ghost", "A ghost", 3, "It's a bedsheet. It says \"Property of the Flamingo Hotel.\""),
           ("flamingo", "A flamingo", 14, "The plastic ones are impressed."), ("gator", "An alligator", 16, "Somebody on the beach will want a word."),
           ("bigfoot", "Bigfoot", 15, "It itches. The real one would like it back."), ("pineapple", "A pineapple", 9, "All it needs is a drink to go in."),
           ("disk", "Disk 6", 6, "You found Disk 6! No. It's a costume."), ("police", "The police", 19, "It's only a costume. No writing tickets.")]
POWS = "Pow!", "Bam!", "Zowie!", "Oof!", "Crash!", "Bonk!", "My suit!", "My hair!", "Biff!", "Not the face!", "Kapow!", "Ow!"
# how it ends. It always does
ENDS = {"candy": "All that for a candy bar. It melted. It's still evidence.",
        "five": "All that for five dollars. The police keep the five. It's evidence.",
        "bag": "The police count it twice. It takes all night. It's ninety-eight dollars.",
        "fight": "The officer asks who started it. Everybody points at the jukebox.",
        "crash": "The officer wants $50 and your autograph. You're in his cousin's favorite game."}
AWAYS = [("Key West", (0, 6), "It's farther than it looks."), ("The State Line", (0, 0), "It's closed for lunch."), ("Cuba", (0, 3), "The car won't float."),
         ("Mexico", (1, 1), "That was a restaurant."), ("Hollywood", (2, 0), "Wrong Hollywood."), ("Freeport", (1, 5), "It's an island.")]
WHOOPS = "Out of gas!", "A flat tire!", "The bridge is up!", "The engine fell out!", "Wrong pedal!", "Is that a goose?"
PAINTS = "Fresh paint! Nobody would know it's the same car.", "It's a different gray. That's ten dollars.", "They missed a spot. The police won't."
GROOVY = "Groovy!", "Far out!", "Smooth!", "Ouch!", "Work it!", "Whoa!", "Radical!", "My back!"
NAGS = "Missed a spot!", "Looking good!", "Faster!", "I did it last time.", "Oh, very nice.", "Is it lunch yet?", "And the corners!", "My hero!"
CHEERS = "Is that all?", "Use your knees!", "My hero!", "Feel the burn!", "I lift that.", "Don't drop it!"
REPS, STROKES = 8, 20                                       # how many times to lift it, and clicks of the knob to paint a wall
ROOMS = "house", "beach", "hotel", "lounge", "shop", "mart", "bank"
EDGE = {-1: "The rest of Miami is on Disk 5. Disk 5 is on a boat.", 1: "The rest of Florida is on Disk 6. It's been delayed. Twice."}

QUIZ = [("What do you do with a pencil and a cassette?", ["Wind the tape", "Take notes", "Call for help"]),
        ("Who has the number 867-5309?", ["Jenny", "The police", "A zip code"]),
        ("What comes after \"Be kind\"?", ["Rewind", "Reply", "Rewrite"]),
        ("What does a busy signal mean?", ["They're talking", "They're in jail", "You won"]),
        ("Who shot J.R.?", ["Kristin", "The alligator", "Jason"]),
        ("What's a collar for?", ["Turning up", "Dogs", "Soup"])]

# (what for, [(where it is, the block it's on: its street's south of that, what happens there)], points, dollars)
JOBS = [("Take 40 plastic flamingos to the swamp. Don't ask.", [("The Swamp", (0, 3), "The flamingos are home. One of them was real.")], 200, 200),
        ("Get wigs for 40 plastic flamingos. Don't ask.", [("The Wig Shop", (3, 6), "Now they all have wigs. Nobody will suspect a thing.")], 200, -20),
        ("{me}'s fax has to make its flight. It's the whole machine.", [("The Airport", (2, 0), "The fax makes its flight. It has a window seat.")], 200, 150),
        ("Take {me}'s fax to the radio station. It's an emergency.", [("The Radio Station", (6, 1), "They read your fax on the air. It's a menu.")], 200, 40),
        ("Return a video. It isn't rewound, so drive fast.", [("The Video Store", (3, 1), "It's a day late. The fine is $3. This is why people turn to crime.")], 200, -3),
        ("You're lost. Buy a map.", [("The Gas Station", (5, 3), "You buy a map. It's of Cleveland.")], 200, -2),
        ("Find Disk 6. Somebody in this town has it.", [("The Disk Shop", (6, 4), "It isn't ready. They gave you a poster.")], 200, 0),
        ("They say there's a video of Disk 6. Get it.", [("The Video Store", (3, 1), "They only have it on Beta.")], 200, 0),
        ("Deliver one Cuban sandwich while it's hot.", [("The Radio Station", (6, 1), "It's still hot. It was on the engine. You get a tip: \"Slow down.\"")], 200, 12),
        ("Drive the alligator home. He's had a long day.", [("The Alligator's", (0, 5), "He asks you in for dinner. You've already eaten. He hasn't.")], 200, 50),
        ("The alligator has a date tonight. He needs hair.", [("The Wig Shop", (3, 6), "He looks wonderful.")], 200, 50),
        ("The alligator wants to rent a movie.", [("The Video Store", (3, 1), "He gets the one about the crocodile. He roots for it.")], 200, 25),
        ("Find a parking place. Nobody ever has.", [("Parking", (1, 2), "You found one! They'll put up a statue.")], 300, 0),
        ("It's {you}'s birthday. Get a cake.", [("The Cafe", (2, 3), "One cake, with an umbrella in it.")], 200, -8),
        ("It's {you}'s birthday. Get to the disco. Act natural.", [("The Disco", (8, 5), "Everybody's here. They all yell \"Surprise!\" It's a very small game.")], 200, 0)]
DONE = "MISSION COMPLETE"
YELPS = "Hey!", "Watch it!", "My mangoes!", "I'm walking!", "Not again!", "My hat!", "Ay, Dios!", "Yikes!"
CLONKS = "Clonk!", "Crunch!", "Boing!", "Sorry!", "Oops!", "Bonk!"


def dollars(n):
    return f"-${-n:,.2f}" if n < 0 else f"${n:,.2f}"


class Deck(list):
    """Shuffled, and dealt until it's empty. Then it's shuffled again."""

    def __init__(self, cards):
        super().__init__()
        self.cards = list(cards)

    def deal(self):
        if not self:
            self.extend(random.sample(self.cards, len(self.cards)))
        return self.pop()


# -- driving ------------------------------------------------------------------------------

EAST, SOUTH, WEST, NORTH = (1, 0), (0, 1), (-1, 0), (0, -1)


def lane(way, at):
    """The middle of the right lane, for somebody going that way through this corner."""
    return at[0] - way[1] * m.LANE, at[1] + way[0] * m.LANE


def corner(way, then, at):
    """Where to turn there."""
    if way == then:
        return lane(way, at)
    return at[0] - (way[1] + then[1]) * m.LANE, at[1] + (way[0] + then[0]) * m.LANE


def off(a, b):
    """How far to turn from b to a, the shorter way."""
    return (a - b + math.pi) % (2 * math.pi) - math.pi


class Traffic:
    """A car that stays in its lane, and turns where it likes."""

    def __init__(self, k, j, way, rng):
        self.rng, self.k, self.j = rng, k, j
        self.way = way
        self.x, self.y = lane(way, (m.XS[k], m.YS[j]))
        self.a, self.fast, self.v = math.atan2(way[1], way[0]), rng.uniform(34, 52), 0
        self.g, self.kind = rng.choice([(.5, ""), (.85, ""), (1., ""), (.6, ""), (.75, "taxi")])
        self.hurt = self.stuck = 0                          # stuck: how long it's been behind somebody
        self.temper = random.uniform(.6, 1.8)               # and how long until it honks
        self._next()

    def _next(self):
        self.k, self.j = self.k + self.way[0], self.j + self.way[1]                      # the corner that's coming
        can = [d for d in (EAST, SOUTH, WEST, NORTH) if d != (-self.way[0], -self.way[1]) and 0 <= self.k + d[0] < len(m.XS) and 0 <= self.j + d[1] < len(m.YS)]
        self.then = self.rng.choice(can + [d for d in can if d == self.way] * 2)
        self.goal = corner(self.way, self.then, (m.XS[self.k], m.YS[self.j]))

    def honks(self, dt, near):
        """What it says about whoever's in the way, if it's had enough."""
        self.stuck = self.stuck + dt if near and self.v < 6 and self.hurt <= 0 else 0
        if self.stuck > self.temper:
            self.stuck, self.temper = 0, random.uniform(1.2, 3.5)
            return "Taxi" if self.kind == "taxi" else random.choice(("Honk", "Honk Honk"))

    def step(self, dt, others):
        ahead = lambda c: 0 < (c.x - self.x) * self.way[0] + (c.y - self.y) * self.way[1] < 44 and abs((c.x - self.x) * self.way[1]) + abs((c.y - self.y) * self.way[0]) < 12
        wait = self.hurt > 0 or any(c is not self and ahead(c) and (self.way[0] or not isinstance(c, Traffic) or c.way == self.way) for c in others)
        self.hurt -= dt
        self.v += ((0 if wait else self.fast) - self.v) * min(5 * dt, 1)
        left = (self.goal[0] - self.x) * self.way[0] + (self.goal[1] - self.y) * self.way[1]
        go = self.v * dt
        if left <= go:
            self.x, self.y = self.goal
            self.way = self.then
            self._next()
        else:
            self.x, self.y = self.x + self.way[0] * go, self.y + self.way[1] * go
        self.a += off(math.atan2(self.way[1], self.way[0]), self.a) * min(9 * dt, 1)


class Walker:
    """Somebody on the sidewalk. They can always jump out of the way, and they always do."""

    def __init__(self, x, y, reach, rng):
        self.x, self.y, self.home, self.reach, self.d = x, y, x, reach, rng.choice((-1, 1)) * rng.uniform(7, 12)
        self.hop, self.said, self.look = (0, 0), "", rng.random()

    def step(self, dt, c, moving, t):
        away = math.hypot(self.x - c.x, self.y - c.y)
        if away < 22 and moving > 14 and not any(self.hop):
            side = 1 if (self.x - c.x) * -math.sin(c.a) + (self.y - c.y) * math.cos(c.a) > 0 else -1
            self.hop, self.said, self.until = (-math.sin(c.a) * side * 95, math.cos(c.a) * side * 95), random.choice(YELPS), t + 1.6
        if any(self.hop):
            self.x, self.y = self.x + self.hop[0] * dt, self.y + self.hop[1] * dt
            self.hop = tuple(v * (1 - min(5 * dt, 1)) if abs(v) > 6 else 0 for v in self.hop)
            return
        self.x += self.d * dt
        if abs(self.x - self.home) > self.reach:
            self.d = -math.copysign(self.d, self.x - self.home)


class Police:
    """Somebody's hit something. They go straight for the car when they can see it, and otherwise the way it went."""

    def __init__(self, x, y, a, at, fast):
        self.x, self.y, self.a, self.at, self.fast = x, y, a, at, fast
        self.v, self.ram, self.ticks, self.aim = fast * .7, 0., random.randrange(6), (x, y)

    def step(self, dt, d):
        self.ticks += 1
        if self.ticks % 5 == 1:
            here = self.x, self.y
            if m.clear(here, (d.x, d.y)):
                self.aim, self.at = (d.x + d.vx * .25, d.y + d.vy * .25), len(d.trail) - 1
            else:
                for more in (60, 34, 20, 10, 4, 1):
                    if self.at + more < len(d.trail) and m.clear(here, d.trail[self.at + more]):
                        self.at += more
                        break
                self.aim = d.trail[self.at]
        turn = off(math.atan2(self.aim[1] - self.y, self.aim[0] - self.x), self.a)
        self.a += min(max(turn, -5 * dt), 5 * dt)
        self.ram -= dt
        want = 0 if self.ram > 0 or not d.stars else self.fast * (.45 if abs(turn) > .9 else 1)
        self.v += (want - self.v) * min(3 * dt, 1)
        self.x, self.y = self.x + math.cos(self.a) * self.v * dt, self.y + math.sin(self.a) * self.v * dt
        self.x, self.y, hit = d.keep_out(self.x, self.y)
        if hit:
            self.v *= .9


class Drive:
    """Behind the wheel, with somewhere to be."""

    def __init__(self, job, seed=None, loot=None, flamingos=0, din=None):
        """loot: they're getting away with this, or trying to: five, candy, bag, or fight, which is nothing. It never works: after a while something happens to the car."""
        self.rng, self.job, self.leg = random.Random(seed), job, 0
        self.din = din or effects.Din()                     # where it makes its noise
        self.flamingos, self.alone = flamingos, True        # alone: it's playing itself, so the getaway's a short one
        self.loot, self.dead, self.fails = loot, None, self.rng.uniform(20, 31)
        self._aim()
        row = self.rng.randrange(1, len(m.YS) - 1)
        self.still, self.moved = 0., False                  # how long it's been parked, and if it's been anywhere
        way = self.rng.choice((NORTH, SOUTH))
        self.x, self.y = lane(way, (m.XS[-1], m.YS[row] - way[1] * 62))
        self.a = math.atan2(way[1], way[0])
        self.gear, self.vx, self.vy, self.stars, self.clean = 0, 0., 0., 0, -9.
        self.t, self.pop, self.held, self.told = 0., None, 0., None
        self.trail = [(self.x, min(max(self.y - way[1] * k, 14), m.CITY_H - 14)) for k in range(260, -1, -4)]              # where the car's been, as far as the police know
        self.police, self.called = [], 0.
        self.paint, self.sprayed, self.sprays, self.owed, self.hidden = 1., None, 0, 0, -9.       # how it's painted, when that began, how many times, for how much, and until when nobody knows them
        if loot:
            self.stars, self.clean = 3, 0.
        self.cars, near = [], (self.x, self.y)
        spots = [(k, j, d) for k in range(len(m.XS)) for j in range(len(m.YS)) for d in (EAST, SOUTH, WEST, NORTH) if 0 <= k + d[0] < len(m.XS) and 0 <= j + d[1] < len(m.YS)]
        for k, j, d in self.rng.sample(spots, 58):
            if math.dist((m.XS[k], m.YS[j]), near) > 90:
                self.cars.append(Traffic(k, j, d, self.rng))
        rows, cols = len(m.PLAN), len(m.PLAN[0])
        self.walkers = [Walker((m.XS[c] + m.XS[c + 1]) / 2 + self.rng.uniform(-30, 30), y, 38, self.rng) for c in range(cols) for r in range(rows) for y in (m.YS[r] + m.HALF + 4, m.YS[r + 1] - m.HALF - 4) if self.rng.random() < .6]
        self.things = []                                    # what's in the way: [x, y, what, how it's flying]
        for c in range(cols):
            for r in range(rows):
                x0, y0, x1, y1 = m.block(c, r)
                for x, y in ((x0 + 22, y0 + 3), (x1 - 22, y1 - 3), (x0 + 3, y1 - 22), (x1 - 3, y0 + 22)):
                    if self.rng.random() < .7:
                        self.things.append([x, y, self.rng.choice(("cone", "flamingo", "hydrant", "cone", "fruit")), None])

    def _aim(self):
        self.place, (col, row), self.done = self.job[1][self.leg]
        self.block = col, row
        self.goal = (m.XS[col] + m.XS[col + 1]) / 2, m.YS[row + 1]

    def route(self, block=None):
        """The way there from here (or to another block's street), for whoever drives when nobody does. Nobody turns around in the street, so it may be once around the block."""
        block, goal = (block, ((m.XS[block[0]] + m.XS[block[0] + 1]) / 2, m.YS[block[1] + 1])) if block else (self.block, self.goal)
        k, j = (min(range(len(at)), key=lambda n: abs(at[n] - v)) for at, v in ((m.XS, self.x), (m.YS, self.y)))
        dx, dy = abs(m.XS[k] - self.x), abs(m.YS[j] - self.y)
        c, s = math.cos(self.a), math.sin(self.a)
        if (abs(s) > abs(c) if max(dx, dy) < m.HALF else dx < dy):                         # on an avenue, or else on a street
            way = SOUTH if s > 0 else NORTH
            if not m.YS[0] < self.y + way[1] * 12 < m.YS[-1]:
                way = NORTH if self.y > m.YS[0] + 20 else SOUTH
            here = lane(way, (m.XS[k], self.y))
            j = min((n for n in range(len(m.YS)) if (m.YS[n] - self.y) * way[1] > 6), key=lambda n: abs(m.YS[n] - self.y))
        else:
            way = EAST if c > 0 else WEST
            if not m.XS[0] < self.x + way[0] * 12 < m.XS[-1]:
                way = WEST if self.x > m.XS[0] + 20 else EAST
            here = lane(way, (self.x, m.YS[j]))
            k = min((n for n in range(len(m.XS)) if (m.XS[n] - self.x) * way[0] > 6), key=lambda n: abs(m.XS[n] - self.x))
            if block[1] + 1 == j and 0 < (goal[0] - self.x) * way[0] < abs(m.XS[k] - self.x):                    # it's right here
                return [here, lane(way, goal)]
        ends = {(block[0], block[1] + 1, EAST), (block[0] + 1, block[1] + 1, WEST)}
        todo, came = collections.deque([(k, j, way)]), {(k, j, way): None}
        while todo:                                         # the fewest corners
            at = todo.popleft()
            turns = [d for d in (EAST, SOUTH, WEST, NORTH) if d != (-at[2][0], -at[2][1]) and 0 <= at[0] + d[0] < len(m.XS) and 0 <= at[1] + d[1] < len(m.YS)]
            last = next((d for d in turns if (at[0], at[1], d) in ends), None)
            if last:
                break
            for d in self.rng.sample(turns, len(turns)):
                to = at[0] + d[0], at[1] + d[1], d
                if to not in came:
                    came[to] = at
                    todo.append(to)
        points, then = [lane(last, goal)], last
        while at:
            points.append(corner(at[2], then, (m.XS[at[0]], m.YS[at[1]])))
            at, then = came[at], at[2]
        return [here] + points[::-1]

    def _spray(self):
        """At the Pay 'n Spray, they come out another color, and the police have never seen that car. That lasts, unless they've robbed somebody."""
        if self.sprayed is None:
            if self.stars and not self.dead and self.t > self.hidden and any(math.dist(m.garage(*at), (self.x, self.y)) < 17 for at in m.SPRAYS):
                at = min((m.garage(*at) for at in m.SPRAYS), key=lambda g: math.dist(g, (self.x, self.y)))
                (self.x, self.y), self.vx, self.vy, self.gear, self.stars, self.held = at, 0., 0., 0, 0, 0.
                self.sprayed, self.hidden, self.fails = self.t, self.t + 11, self.fails if self.sprays else max(self.fails, self.t + 20)
                self.shout("Psssshhht!", self.x, self.y)
                self.din.play("Spray")
            return self.sprayed is not None
        if self.t - self.sprayed > 1.9:                     # and out they come, forward
            self.sprayed, self.a, self.police = None, math.pi / 2, []            # and there's nobody out there
            self.paint = {1.: .5, .5: .8, .8: .3}.get(self.paint, .5)
            self.told, self.owed, self.sprays = (PAINTS[self.sprays % len(PAINTS)], self.t), 10, self.sprays + 1
        return True

    def _fail(self):
        self.dead, self.gear = self.t, 0
        self.din.play("Skid"); self.din.play("Burst")
        self.shout(self.rng.choice(WHOOPS) if self.alone else WHOOPS[0], self.x, self.y)

    def shout(self, words, x, y):
        self.pop = words, x, y, self.t

    def wanted(self):
        if self.t - self.clean > 1.2:
            self.stars, self.clean = min(self.stars + 1, 6), self.t
            if self.stars == 1:
                self.shout("Stop! Police!", self.x, self.y)

    def speed(self):
        return math.hypot(self.vx, self.vy)

    def step(self, dt):
        """What's happened, if it's over: "there", "wet" or "caught"."""
        self.t += dt
        want = 0 if self.dead else (0, GAS, BACK)[self.gear]
        if self.loot and self.t > self.hidden:
            if not self.stars:
                self.shout("It's them!", self.x, self.y)
            self.stars, self.clean = max(self.stars, min(3 + int(self.t / 7), 6)), max(self.clean, self.t - 2)
            if self.t > (self.fails if self.alone else TANK) and not self.dead:
                self._fail()
            elif self.dead and self.t - self.dead > 9:
                return "caught"
        if self._spray():
            self._police(dt)
            return None
        c, s = math.cos(self.a), math.sin(self.a)
        along, across = self.vx * c + self.vy * s, self.vy * c - self.vx * s
        along += (want - along) * min((1.6 if self.gear else 2.8) * dt, 1)
        across *= 1 - min(7 * dt, 1)                        # it slides a little in a turn
        self.vx, self.vy = along * c - across * s, along * s + across * c
        self.x, self.y = self.x + self.vx * dt, self.y + self.vy * dt
        self._bump()
        fast = self.speed()
        self.moved = self.moved or fast > 30
        self.still = self.still + dt if self.moved and not (self.gear or self.stars or self.loot) and fast < 4 else 0.
        for c in self.cars:
            c.step(dt, [self, *self.police, *self.cars] if abs(c.x - self.x) < 260 and abs(c.y - self.y) < 220 else [self])
            d = math.hypot(c.x - self.x, c.y - self.y)
            if honk := c.honks(dt, d < 60):
                self.din.play(honk)
            if d < 19 and c.hurt < 1:
                ux, uy = (self.x - c.x) / (d or 1), (self.y - c.y) / (d or 1)
                self.x, self.y = c.x + ux * 20, c.y + uy * 20
                if fast > 20:
                    self.vx, self.vy, c.hurt = ux * fast * .45, uy * fast * .45, 1.6
                    self.shout(random.choice(CLONKS), c.x, c.y)
                    self.din.play("Crash")
                    self.wanted()
        for q in self.walkers:
            calm = not any(q.hop)
            q.step(dt, self, fast, self.t)
            if calm and any(q.hop):                         # out of the way!
                self.din.play("Honk")
        for q in self.things:
            if q[3]:
                q[0] += q[3][0] * dt; q[1] += q[3][1] * dt
            elif fast > 15 and math.hypot(q[0] - self.x, q[1] - self.y) < 13:
                q[3] = self.vx * 1.4 + self.rng.uniform(-30, 30), self.vy * 1.4 + self.rng.uniform(-30, 30), self.t
                self.shout({"flamingo": "Squawk!", "fruit": "My mangoes!", "hydrant": "Psssh!"}.get(q[2], "Clonk!"), q[0], q[1])
                self.din.play({"fruit": "Squish", "hydrant": "Splash"}.get(q[2], "Clonk"))
                self.wanted()
        self.things = [q for q in self.things if not q[3] or self.t - q[3][2] < 1.1]
        self._police(dt)
        if math.hypot(self.x - self.goal[0], self.y - self.goal[1]) < NEAR:
            if self.leg == len(self.job[1]) - 1 and not self.loot:
                return "there"
            if self.leg == len(self.job[1]) - 1:
                self.leg = -1                               # there's always somewhere else to run to
            words = self.done
            self.din.play("Row")
            self.leg += 1
            self._aim()
            self.told = f"{words} Next: {self.place}.", self.t
        if self.x > m.SEA + 10:
            return "wet"
        return "caught" if self.held > 1.5 else None

    def _bump(self):
        """Buildings don't move. Neither does the edge of the map."""
        x, y, hit = self.keep_out(self.x, self.y)
        hard = self.speed()
        if abs(x - self.x) > abs(y - self.y):
            self.vx *= -.5
        elif hit:
            self.vy *= -.5
        self.x, self.y = x, y
        x, y = min(max(self.x, 14), m.CITY_W - 14), min(max(self.y, 14), m.CITY_H - 14)
        if (x, y) != (self.x, self.y):
            self.vx, self.vy = -self.vx * .5 if x != self.x else self.vx, -self.vy * .5 if y != self.y else self.vy
            self.x, self.y = x, y
        if hit and hard > 30:
            self.shout(random.choice(CLONKS), self.x, self.y)
            self.din.play("Crash")
            self.wanted()

    @staticmethod
    def keep_out(x, y):
        """(x, y, was it in a building?), just outside"""
        if m.solid()[min(max(int(y), 0), m.CITY_H - 1), min(max(int(x), 0), m.CITY_W - 1)]:
            for (x0, y0, x1, y1), _, _ in m.buildings():
                x0, y0, x1, y1 = x0 - 9, y0 - 9, x1 + 9, y1 + 9
                if x0 < x < x1 and y0 < y < y1:
                    out = min((x - x0, 0), (x1 - x, 1), (y - y0, 2), (y1 - y, 3))[1]
                    return ((x0, x1)[out], y, True) if out < 2 else (x, (y0, y1)[out - 2], True)
        return x, y, False

    def _police(self, dt):
        """One car for each star, up to four. Half of them come from behind, and half from up ahead. Out of their sight for a while, it's forgotten, a star at a time."""
        if math.dist(self.trail[-1], (self.x, self.y)) > 4:
            self.trail.append((self.x, self.y))
        far = lambda c: math.dist((c.x, c.y), (self.x, self.y))
        if self.stars:
            self.police = [c for c in self.police if far(c) < 430]
            if len(self.police) < min(self.stars, 4) and self.t > self.called:
                self.called = self.t + 1.6
                spots = [at for at in ((a, b) for a in m.XS for b in m.YS) if 175 < math.dist(at, (self.x, self.y)) < 330 and m.clear(at, (self.x, self.y))]
                ahead = [at for at in spots if (at[0] - self.x) * math.cos(self.a) + (at[1] - self.y) * math.sin(self.a) > 0]
                n = max(len(self.trail) - 48, 0)
                x, y = self.rng.choice(ahead) if ahead and len(self.police) % 2 else self.trail[n]
                self.police.append(Police(x, y, math.atan2(self.y - y, self.x - x), n, 88 + 3 * min(self.stars, 5) + min(self.t / 25, 6) + self.rng.uniform(-3, 3)))
            seen = any(far(c) < 165 for c in self.police)
            if self.t - self.clean > (18 if seen else 6):
                self.stars, self.clean = self.stars - 1, self.t
                if not self.stars:
                    self.shout("Lost them!", self.x, self.y)
                    self.din.play("Row")
        else:
            self.police = [c for c in self.police if far(c) < 190]
        for n, c in enumerate(self.police):
            c.step(dt, self)
            for o in [*self.police[:n], *self.cars]:        # they go around each other
                d = math.hypot(c.x - o.x, c.y - o.y)
                if d < 19:
                    c.x, c.y = o.x + (c.x - o.x) / (d or 1) * 19, o.y + (c.y - o.y) / (d or 1) * 19
            c.x, c.y, _ = self.keep_out(c.x, c.y)
            d = far(c)
            if d < 24 and self.speed() < 22:                # it's stopping, so they do too
                c.v = 0
            if d < 19:                                      # a nudge, from the law
                ux, uy = (self.x - c.x) / (d or 1), (self.y - c.y) / (d or 1)
                c.x, c.y = self.x - ux * 20, self.y - uy * 20
                if c.ram <= 0 and self.stars and self.speed() >= 22 and not self.dead:
                    self.vx, self.vy, c.ram, c.v = self.vx * .8 + ux * 38, self.vy * .8 + uy * 38, .7, 0
                    self.shout(self.rng.choice(("Pull over!", "Freeze!", "License!", "Wham!", "Hey, you!")), c.x, c.y)
                    self.din.play("Clonk")
        close = self.stars and any(far(c) < 30 for c in self.police)
        self.held = self.held + dt if close and self.speed() < 14 else max(self.held - 2 * dt, 0)

    def draw(self):
        v = m.View(self.x + self.vx * .35, self.y + self.vy * .3)
        p, t = v.p, self.t
        x, y = v.at(*self.goal)
        r = 13 + 4 * math.sin(t * 6)
        p.disc(x, y, r + 3, None, 1.); p.disc(x, y, r + 2, None, 1.); p.disc(x, y, r - 4, None, 1.)
        for a, b, what, fly in self.things:
            q = v.at(a, b)
            if -12 < q[0] < m.w + 12 and -12 < q[1] < m.h + 12:
                self._thing(p, *q, what, (t - fly[2]) if fly else 0)
        for q in self.walkers:
            a, b = v.at(q.x, q.y)
            if -9 < a < m.w + 9 and -9 < b < m.h + 9:
                swing = 2 * math.sin(t * 8 + q.look * 9)
                p.line([(a - 2 - swing, b - 2), (a + 2 + swing, b + 2)], 0, 4)
                p.oval(a - 3, b - 6, a + 3, b + 6, 1. if q.look < .5 else .3, 0); p.disc(a, b, 3, 0 if q.look < .5 else 1., 0)
        for c in self.cars:
            q = v.at(c.x, c.y)
            if -20 < q[0] < m.w + 20 and -20 < q[1] < m.h + 20:
                m.car(p, *q, c.a, c.g, c.kind)
        for n, c in enumerate(self.police):
            q = v.at(c.x, c.y)
            if self.stars:                                  # their lights, on the street
                on = int(t * 8 + n) % 2
                for side in (-1, 1):
                    if (side > 0) == bool(on):
                        a = c.a + side * 1.57
                        p.disc(q[0] + 6 * math.cos(a), q[1] + 6 * math.sin(a), 14, .5, None)
            m.car(p, *q, c.a, 1., "police", t=t + n if self.stars else 0)
        m.car(p, *v.at(self.x, self.y), self.a, self.paint, "ours")
        for k in range(self.flamingos):                     # it's holding on
            m.flamingo(p, *v.at(self.x - 11 * math.cos(self.a) - (k * 8 - 4 * self.flamingos + 4) * math.sin(self.a), self.y - 11 * math.sin(self.a) + (k * 8 - 4 * self.flamingos + 4) * math.cos(self.a) + 5), 1, .4)
        if self.sprayed is not None:
            q = self.t - self.sprayed
            for k in range(14):
                r = 9 + 7 * math.sin(k * 2.3 + q * 5)
                p.disc(*v.at(self.x + 22 * math.cos(k * 2.4) * (.4 + k % 3 * .3), self.y + 13 * math.sin(k * 2.4) * (.4 + k % 3 * .3)), r * min(q * 4, 1, max((2.1 - q) * 4, .3)), (.55, .8, .35)[k % 3], None)
        if self.loot in ("five", "candy", "bag") and self.sprayed is None:           # it's too big for the car
            q = self.a + math.pi + .3 * math.sin(t * 9)
            a, b = v.at(self.x + 15 * math.cos(self.a + math.pi), self.y + 15 * math.sin(self.a + math.pi))
            c, s = math.cos(q), math.sin(q)
            if self.loot == "bag":
                p.disc(a, b, 10, 1.); p.say("$", a + 1, b - 4, 0)
            else:
                p.poly([(a - 6 * s, b + 6 * c), (a + 22 * c - 6 * s, b + 22 * s + 6 * c), (a + 22 * c + 6 * s, b + 22 * s - 6 * c), (a + 6 * s, b - 6 * c)], 1. if self.loot == "five" else .15, 0 if self.loot == "five" else 1.)
                p.disc(a + 11 * c, b + 11 * s, 3, .4 if self.loot == "five" else 1.)
        v.tops()
        f = v.dots()
        f[2 * m.STRIP:] = False
        self._arrow(f, v)
        if self.stars and self.sprayed is None and not self.dead:                       # and where they could go instead
            at = min((m.garage(*at) for at in m.SPRAYS), key=lambda g: math.dist(g, (self.x, self.y)))
            self._sign(f, v, at)
        if self.pop and t - self.pop[3] < (2.4 if self.dead and self.pop[3] == self.dead else 1.1):
            a, b = v.at(self.pop[1], self.pop[2])
            words = m.text(self.pop[0], SAY, True)
            half = words.shape[1] / 2 + 6
            m.loud(f, words, min(max(a * 2, half), W - half), min(max(b * 2 - 44 - 26 * (t - self.pop[3]), 4), 270))
        return f

    @staticmethod
    def _thing(p, x, y, what, t):
        up = 26 * t * max(1 - t, 0)
        y -= up
        if what == "cone":
            p.disc(x, y, 4, 1., 0); p.disc(x, y, 2, 0)
        elif what == "hydrant":
            p.box(x - 3, y - 2, x + 3, y + 2, 1.); p.disc(x, y, 2, .4)
        elif what == "fruit":
            p.box(x - 7, y - 5, x + 7, y + 5, 1.)
            for a in (-4, 0, 4):
                p.line([(x + a, y - 5), (x + a, y + 5)], 0)
        else:
            m.flamingo(p, x, y + 5, 1, .42)

    def _sign(self, f, v, at):
        """Which way to the nearest Pay 'n Spray, or that that's it."""
        dx, dy = at[0] - self.x, at[1] - self.y
        away, a = math.hypot(dx, dy), math.atan2(dy, dx)
        words = m.text("SPRAY", 3, True)
        x, y = v.at(self.x, self.y)
        if away < 105:
            x, y = v.at(*at)
            if int(self.t * 4) % 3:
                m.loud(f, words, 2 * x, 2 * y + 22)
            return
        x, y = 2 * x + 150 * math.cos(a), 2 * y + 104 * math.sin(a)
        x, y = min(max(x, 88), W - 88), min(max(y, 46), 2 * m.STRIP - 50)
        m.loud(f, words, x, y - 12)
        c, s = math.cos(a), math.sin(a)
        tip = x + 66 * c, y + 28 * s
        with pen(f) as d:
            for wide, ink in ((4, 0), (0, 1)):
                d.polygon([(tip[0] + (16 + wide * 1.6) * c, tip[1] + (16 + wide * 1.6) * s), (tip[0] - wide * c - (14 + wide) * s, tip[1] - wide * s + (14 + wide) * c), (tip[0] - wide * c + (14 + wide) * s, tip[1] - wide * s - (14 + wide) * c)], ink)

    def _arrow(self, f, v):
        """Which way to go, around the car. It goes away when they can see the place."""
        dx, dy = self.goal[0] - self.x, self.goal[1] - self.y
        if math.hypot(dx, dy) < 80:
            return
        a = math.atan2(dy, dx)
        x, y = v.at(self.x, self.y)
        r = 76 + 5 * math.sin(self.t * 6)
        P = lambda u, s: (x * 2 + (r + u) * math.cos(a) - s * math.sin(a), y * 2 + (r + u) * math.sin(a) + s * math.cos(a))
        with pen(f) as d:
            for wide, ink in ((4, 0), (0, 1)):
                pts = [P(24 + wide * 1.6, 0), P(-2 - wide * .3, 19 + wide * 1.6), P(-2 - wide * .3, 7 + wide), P(-20 - wide, 7 + wide), P(-20 - wide, -7 - wide), P(-2 - wide * .3, -7 - wide), P(-2 - wide * .3, -19 - wide * 1.6)]
                d.polygon(pts, ink)


# -- the game ----------------------------------------------------------------------------------

class Game:
    """What's going on. turn() and press() are the knob, step() goes on a little, and draw() is the picture."""
    jobs, quiz, groovy, pows, nags, cheers = Deck(JOBS), Deck(QUIZ), Deck(GROOVY), Deck(POWS), Deck(NAGS), Deck(CHEERS)

    def __init__(self, room="hotel", quiz=True):
        self.t, self.mode, self.since, self.asks = 0., "title", 0., quiz
        self.juke = -SONG                                   # when somebody last put a quarter in it
        self.room, self.x, self.target, self.way, self.stride = room, 60., 60., 1, 0.
        self.mate, self.mateway, self.matestride = 38., 1, 0.
        self.score, self.cash, self.count, self.tried = 0, 40., 0, collections.Counter()
        self.din, self.had = getattr(self, "din", None) or effects.Din(), self.cash             # had: what was in their pockets a moment ago
        self.menu = self.says = self.going = self.drive = self.job = self.big = None
        self.then, self.pressed = None, -9.
        self.fight = self.loot = self.flee = self.end = None
        self.alone = getattr(self, "alone", True)
        self.flamingos, self.chore, self.coats, self.dirt = 0, None, 0, self._dirt()
        self.dance, self.tall = None, random.randrange(TALL) == 0
        self.wears, self.trying = dict(Jason="", Lucia=""), None

    @property
    def names(self):
        me = prefs.get("gta", "who", "Jason")
        return dict(me=me, you="Lucia" if me == "Jason" else "Jason")

    def looks(self, whose):
        """Me or you, for miami.py: who it is, and in what."""
        name = self.names[whose]
        return name.lower() + (":" + self.wears[name] if self.wears[name] else "")

    def _to(self, mode):
        self.mode, self.since = mode, self.t

    def say(self, words, then=None):
        self.says, self.then = dict(words=words.format(**self.names), since=self.t), then

    # -- the knob ----------------------------------------------------------------------

    def turn(self, way):
        if self.menu:
            self.menu["at"] = (self.menu["at"] + way) % len(self.menu["rows"])
            self.din.play("Boop")
        elif self.says:
            if self.mode == "walk" and not self.then and self.t - self.says["since"] > .8:
                self.says = None                            # they're walking off
        elif self.trying:
            self.trying.update(at=(self.trying["at"] + way) % len(CLOTHES), when=self.t)
            self.din.play("Boop")
        elif self.dance:
            self._groove(way)
        elif self.fight:
            self._punch()
        elif self.chore:
            self._work(way)
        elif self.flee and self.mode == "walk":             # they're long steps
            self.target = min(max(self.target, self.x - 90), self.x + 90) + way * CLICK * 3
        elif self.mode == "walk" and not self.going:
            if way != self.way:
                self.target = self.x                        # turning around doesn't wait for the last place
            self.target += way * CLICK
        elif self.mode == "drive" and not self.big and not self.drive.dead and self.drive.sprayed is None:
            self.drive.a += way * STEER

    def press(self):
        if self.menu:
            menu, self.menu = self.menu, None
            self.din.play("Beep")
            menu["do"](menu["at"])
        elif self.says:
            self._read()
        elif self.mode == "title":
            self._start()
        elif self.trying:
            self._wear()
        elif self.dance:
            self._sit()
        elif self.fight:
            self._punch()
        elif self.chore:
            self._quit()
        elif self.mode == "booked":
            self._sentence()
        elif self.loot or self.flee and self.mode == "walk":
            pass                                            # there's no time
        elif self.mode == "walk" and not self.going:
            self._ask()
        elif self.mode == "drive" and not self.big and not self.drive.dead and self.drive.sprayed is None:
            d = self.drive
            twice = self.t - self.pressed < TWICE
            d.gear = 2 if twice else 0 if d.gear else 1
            if d.gear:
                self.din.play("Vroom")
            self.pressed = -9. if twice else self.t

    def _start(self):
        """The game wants to know that they're old enough. The one it's a parody of did, too."""
        if not self.asks:
            return self._to("walk")
        self._to("quiz")
        ask, answers = Game.quiz.deal()
        some = random.sample(answers, len(answers))

        def do(n):
            if some[n] == answers[0]:
                self.score += 5
            self.say("Correct. You're old enough to play this. We're sorry." if some[n] == answers[0] else random.choice(("Wrong. You're too young for this. It's 1987, so go right in.", "Wrong, but nobody's checking. Come on in.")), lambda: self._to("walk"))
        self.menu = dict(head="You must be over 18 to play. Prove it. " + ask, rows=some, at=0, do=do)

    def things(self):
        """What there is to do here."""
        return THINGS[self.room] + ([TALK] if self.room == "lounge" and self.tall else [])

    def _groove(self, way):
        """Another move. Somebody likes it."""
        d = self.dance
        d["move"] = (d["move"] + way) % m.MOVES
        if self.t - d["said"][1] > .7:
            d["said"] = Game.groovy.deal(), self.t
            self.score += 1

    def _sit(self):
        said, self.dance = self.dance["then"], None
        self.say(said)

    def _wear(self):
        """That's the one."""
        (what, _, price, said), name, self.trying = CLOTHES[self.trying["at"]], self.names[self.trying["whose"]], None
        if self.wears[name] == what:
            price, said = 0, "It still fits."
        if price > self.cash:
            said += " You're short, so she takes what you've got."
        self.wears[name], self.cash = what, max(self.cash - price, min(self.cash, 0))
        self.say(said)

    def _parked(self):
        """The engine's off, and nobody's after them."""
        def do(n):
            if n == 0:
                return self._walk("hotel", 120.)
            self.drive.gear, self.drive.still = 1, 0.
        self.menu = dict(head="", rows=["Get out and walk", "Keep driving"], at=1, do=do)

    def _ask(self):
        things = self.things()
        rows = [t[0].format(**self.names) for t in things] + ["Never mind"]

        def do(n):
            if n < len(things):
                self.going = self.room, n
                self.target = float(things[n][1] or self.x)
        near = min(range(len(things)), key=lambda n: (abs((things[n][1] or self.x + 60) - self.x), n))
        self.menu = dict(head="", rows=rows, at=near, do=do)

    def _do(self):
        room, n = self.going
        self.going = None
        _, spot, said, points, money, leads = self.things()[n]
        many = self.tried[room, n]
        self.tried[room, n] += 1
        if leads == "flamingo":
            said, many = [said[min(many, 2)]], 0
            points, self.flamingos = points if self.flamingos < 2 else 0, min(self.flamingos + 1, 2)
        if leads in ("vacuum", "paint", "workout"):
            self.score, self.cash = self.score - points, self.cash - money                      # it isn't done yet
            self.chore = dict(what=leads, since=self.t, n=0, up=0., low=True, nag=("", -9.), next=self.t + 3, said=said[min(many, len(said) - 1) if leads == "vacuum" else many % len(said)], points=points, money=money)
            if not self.dirt:
                self.dirt = self._dirt()
            self.way, self.target = 1, self.x
        elif leads == "fight":
            self.fight = dict(since=self.t, word="", when=-9.)
        elif leads in ("five", "candy", "bag"):
            self.cash -= money                              # not until it's in their hands
            self.say(said[0], lambda: self._hold(leads, money))
        elif leads in ("me", "you"):
            now = self.wears[self.names[leads]]
            self.trying = dict(whose=leads, at=next(k for k, c in enumerate(CLOTHES) if c[0] == now), when=self.t, since=self.t)
        elif leads == "dance":
            self.dance = dict(since=self.t, move=random.randrange(m.MOVES), then=said[many % len(said)], said=("", -9))
        else:
            self.juke = self.t if leads == "jukebox" else self.juke
            self.say(said[many % len(said)], self._job if leads == "drive" else None)
        self.score += points if many < len(said) else 0
        self.cash += money

    def _over(self):
        """That was the end. It starts from the first disk, but it remembers how old they are."""
        t = self.t
        self.__init__("hotel", False)
        self.t = self.since = t

    @staticmethod
    def _dirt():
        return [[random.uniform(24, 232), random.uniform(143, 153), random.uniform(.05, .3)] for _ in range(26)]       # the last is how long it takes to come up

    def _work(self, way):
        """The knob's what they've got in their hands: it pushes the vacuum, rolls the paint, and lifts the weights, right for up and left for down."""
        c = self.chore
        if c["what"] == "vacuum":
            self.target = min(max(self.target + way * CLICK * 1.6, 22), m.w - 22)
        elif c["what"] == "paint":
            c["n"] += 1
            c["up"] += way
            self.din.play("Squish")
            c["path"] = [*c.get("path", [m.rolled(0, 0)]), m.rolled(c["n"] / STROKES, c["up"])]
            if c["n"] >= STROKES:
                self.coats += 1
                self._quit(True)
        else:
            c["up"] = min(max(c["up"] + way * .5, 0), 1)
            if c["up"] == 0:
                c["low"] = True
            elif c["up"] == 1 and c["low"]:
                c["low"], c["n"] = False, c["n"] + 1
                self.din.play("Clank")
                if c["n"] >= REPS:
                    self._quit(True)

    def _quit(self, done=False):
        c, self.chore, self.target = self.chore, None, self.x
        if done:
            self.score, self.cash = self.score + c["points"], self.cash + c["money"]
        self.say(c["said"] if done else random.choice(("That's enough for today.", "You'll finish tomorrow. You said that yesterday.")))

    def _chores(self, dt):
        """It takes as long as it takes. The other one's on hand with advice."""
        c = self.chore
        gap = 206 - self.mate
        self.mateway = (1 if gap > 0 else -1) if abs(gap) > 2 else -1
        self.mate += math.copysign(min(WALK * dt, abs(gap)), gap)
        self.matestride += WALK * dt * .145 if abs(gap) > 2 else 0
        if c["what"] == "vacuum":
            gap = self.target - self.x
            if abs(gap) > .5:
                self.way = 1 if gap > 0 else -1
                self.x += self.way * min(WALK * dt, abs(gap))
                self.stride += WALK * dt * .145
            nose = self.x + self.way * 24
            for d in self.dirt:
                d[2] -= dt if abs(d[0] - nose) < 8 else 0
            self.dirt = [d for d in self.dirt if d[2] > 0]
            if not self.dirt:
                return self._quit(True)
        elif c["what"] == "paint":
            was, to = c.get("at", m.rolled(0, 0)), c.get("path", [m.rolled(0, 0)])[-1]
            c["at"] = tuple(a + (b - a) * min(16 * dt, 1) for a, b in zip(was, to))
            self.x += (to[0] - 18 - self.x) * min(6 * dt, 1)
            self.target, self.way = self.x, 1
        if self.t > c["next"]:
            c["nag"], c["next"] = ((Game.cheers if c["what"] == "workout" else Game.nags).deal(), self.t), self.t + random.uniform(4.5, 7)

    def _punch(self):
        f = self.fight
        if self.t - f["when"] > .3:
            f.update(word=Game.pows.deal(), when=self.t, x=random.uniform(110, 330), y=random.uniform(24, 130))
            self.score += 1
            self.din.play("Pow")

    def _hold(self, what, money):
        """Look at that."""
        self.loot, self.cash = dict(since=self.t, what=what), self.cash + money
        self.din.play("Four Rows")

    def _run(self, why):
        """Somebody's called the police. The car's in front of the hotel."""
        self.loot = self.fight = None
        self.flee = dict(why=why, since=self.t, law=ROOMS.index(self.room) * m.w + self.x + LEAD)
        self.target = self.x

    def _book(self, why):
        """They always get caught."""
        self.end, self.flee, self.big, self.drive = why, None, None, None
        self._to("booked")

    def _sentence(self):
        why = self.end
        self.cash = max(self.cash - {"five": 5, "bag": 100}.get(why, 50 if why == "crash" else 0), 0)
        self.say(ENDS[why], self._over if why != "crash" else lambda: self._walk("lounge"))

    def _job(self):
        self.job = Game.jobs.deal()
        self.say("The job: " + self.job[0], self._go)

    def _go(self):
        if self.flee:
            self.job = "", random.sample(AWAYS, 3), 0, 0
        self.drive, self.pressed = Drive(self.job, loot=self.flee["why"] if self.flee else None, flamingos=self.flamingos, din=self.din), -9.
        self._to("drive")

    def _read(self):
        """They've read it."""
        self.says, then, self.then = None, self.then, None
        if then:
            then()

    def _walk(self, room, x=70.):
        self.tall = random.randrange(TALL) == 0
        self.room, self.x, self.target, self.way, self.mate, self.mateway, self.drive = room, x, x, 1, x - BEHIND, 1, None
        self.flee = self.big = None
        self._to("walk")

    # -- a little later -------------------------------------------------------------------

    def hum(self):
        """What goes on and on, where they are now."""
        if self.mode == "title":
            return "Disk Drive"
        if self.mode == "walk":
            if self.dance:
                return "Dance"
            if self.flee:
                return "Siren"
            if self.chore and self.chore["what"] == "vacuum":
                return "Vacuum"
            if self.room == "lounge" and not self.fight:
                return "Dance" if self.t - self.juke < SONG else "Dance, Next Door"            # somebody's paid for it
            return ""
        busy = self.says or self.menu or self.big
        return "Siren" if self.mode == "drive" and not busy and self.drive.stars and self.drive.police else ""

    def step(self, dt):
        self.t += dt
        if self.cash > self.had + .5:
            self.din.play("Cash")
        self.had = self.cash
        self.din.follow(self.mode, self.t - self.since, [(.05, "Shutter"), (1.7, "Shutter")] if self.mode == "booked" else [])
        if self.mode == "title" and self.t - self.since > LOAD:
            self._start()
        elif self.mode == "booked":
            if not self.says and self.t - self.since > 4.2:
                self._sentence()
        elif self.loot:
            if self.t - self.loot["since"] > LOOT:
                self._run(self.loot["what"])
        elif self.chore:
            self._chores(dt)
        elif self.fight:
            if self.t - self.fight["when"] > .75 and self.t - self.fight["since"] > .3:
                self._punch()
            if self.t - self.fight["since"] > BRAWL:
                self._run("fight")
        elif self.dance:
            self.mate += (self.x + 34 - self.mate) * min(4 * dt, 1)
            if self.t - max(self.dance["since"], 0 if self.alone else self.dance["said"][1]) > DANCE:              # somebody who's still at it can stay
                self._sit()
        elif self.trying:
            pass
        elif self.mode == "walk" and not self.menu:
            self._stroll(dt)
        elif self.mode == "drive" and not self.says and not self.menu:
            if self.big:
                if self.t - self.big[1] > 2.4:
                    word, self.big = self.big[0], None
                    if word == DONE:                        # and that's the driving done, until they steal another
                        self.say(self.drive.done, lambda: self._walk("hotel", 120.))
                    elif word == "SOGGY":
                        self.cash -= 20
                        self.say("It's a convertible, not a submarine. Drying off costs $20.", lambda: self._walk("beach"))
                    else:
                        self._book(self.flee["why"] if self.flee else "crash")
                return
            self.drive.alone = self.alone
            what = self.drive.step(dt)
            self.cash, self.drive.owed = max(self.cash - self.drive.owed, 0), 0
            if what == "there":
                self.score, self.cash = self.score + self.job[2], max(self.cash + self.job[3], min(self.cash, 0))
                self.big = DONE, self.t
                self.din.play("Fanfare")
            elif what:
                self.big = "SOGGY" if what == "wet" and not self.flee else "BUSTED", self.t
                self.din.play("Splash" if what == "wet" else "Skid")
            elif self.drive.still > PARKED:
                self._parked()

    def _stroll(self, dt):
        gap = self.target - self.x
        if abs(gap) > .5:
            fast = RUN if self.flee else WALK * (1.7 if abs(gap) > 60 else 1)
            self.way = 1 if gap > 0 else -1
            self.x += self.way * min(fast * dt, abs(gap))
            self.stride += fast * dt * .145
        elif self.going and not self.says:
            self._do()
        if self.flee:
            at = ROOMS.index(self.room) * m.w + self.x
            gap = self.flee["law"] - at                     # they need a moment, and they're out of breath when they're close
            if self.t - self.flee["since"] > .6:
                self.flee["law"] -= math.copysign(min((LAW if abs(gap) > 90 else 30) * dt, abs(gap)), gap)
            if self.t - self.flee["since"] > 1 and abs(self.flee["law"] - at) < 13:
                return self._book(self.flee["why"])
            if self.room == "hotel" and self.x <= CAR:      # they jump in
                return self._go()
        want = self.x - self.way * BEHIND
        if self.x < 34 and self.way > 0 or self.x > m.w - 34 and self.way < 0:
            want = self.x + self.way * BEHIND               # there's no room behind
        gap = want - self.mate
        if abs(gap) > 1.5:
            self.mateway = 1 if gap > 0 else -1
            pace = RUN * 1.1 if self.flee else WALK * 1.25
            self.mate += self.mateway * min(pace * dt, abs(gap))
            self.matestride += pace * dt * .145
        else:
            self.mateway = 1 if self.x > self.mate else -1
        side = 1 if self.x > m.w + 4 else -1 if self.x < -4 else 0
        if side:
            at = ROOMS.index(self.room) + side
            if 0 <= at < len(ROOMS):
                left = min(abs(self.target - self.x), 90)
                self.tall = random.randrange(TALL) == 0
                self.room, self.x = ROOMS[at], 0. if side > 0 else float(m.w)
                self.target, self.mate = self.x + side * max(left, 32), self.x - side * BEHIND
            elif self.flee:
                self.x = self.target = m.w - 2. if side > 0 else 2.
            else:
                self.x, self.target = (m.w - 2., m.w - 34.) if side > 0 else (2., 34.)
                self.say(EDGE[side])

    # -- the picture -------------------------------------------------------------------------

    def draw(self, help=False):
        if self.mode == "drive" and self.drive:
            f = self.drive.draw()
            if self.big:
                up = min((self.t - self.big[1]) * 5, 1)
                if self.big[0] == DONE:
                    self._complete(f, up)
                else:
                    m.loud(f, m.text(self.big[0], max(round(13 * up), 1), True), W / 2, 100, .5, 6)
        elif self.mode == "walk":
            f = self._scene()
        elif self.mode == "booked":
            f = m.dots(m.booked(self.t - self.since, self.looks("me"), self.looks("you"), self.flamingos))
            if not self.says:
                m.loud(f, m.text("BUSTED", 13, True), W / 2, 6, .5, 6)
        else:
            f = self._poster(self.mode == "title")
        if self.mode in ("walk", "drive"):
            self._strip(f)
        if self.menu:
            self._menu(f)
        elif self.says:
            self._say(f)
        elif self.drive and self.drive.told and self.drive.t - self.drive.told[1] < 5 and not self.big and not self.drive.dead:
            self._say(f, self.drive.told[0])
        elif self.chore:
            c = self.chore
            if c["what"] == "workout" and c["n"]:
                m.loud(f, m.text(f"{c['n']}!", 9, True), 2 * self.x, 14, .5, 5)
            if self.t - c["nag"][1] < 2.2:
                words = m.text(c["nag"][0], SAY, True)
                m.loud(f, words, min(2 * self.mate, W - words.shape[1] / 2 - 10), 124)
            if help or self.t - c["since"] < 3:
                m.loud(f, m.text({"vacuum": "Turn to push it.", "paint": "Turn to paint.", "workout": "Turn it up. Turn it down."}[c["what"]], SAY, True), W / 2 + 40, 6)
        elif self.fight and self.fight["word"]:
            a, since = self.fight, self.t - self.fight["when"]
            words = m.text(a["word"], 6 if since < .12 else 5, True)
            half = words.shape[1] / 2 + 8
            m.loud(f, words, min(max(a["x"], half), W - half), a["y"] - 14 * since, .5, 4)
        elif self.loot:
            words = m.text({"five": "$5!", "candy": "A candy bar!", "bag": "$100!"}[self.loot["what"]], 6, True)
            m.loud(f, words, W / 2, 8, .5, 5)
        elif self.flee and self.mode == "walk":
            if int((self.t - self.flee["since"]) * 3) % 4 < 3:
                words = m.text("RUN TO THE CAR!", 4, True)
                m.loud(f, words, W / 2 + 24, 10, .5, 4)
                x = W / 2 + 24 - words.shape[1] / 2 - 50
                with pen(f) as d:
                    for by, ink in ((5, 0), (0, 1)):
                        d.polygon([(x - by * 1.5, 26), (x + 20, 8 - by * 1.6), (x + 20, 20 - by), (x + 38 + by, 20 - by), (x + 38 + by, 32 + by), (x + 20, 32 + by), (x + 20, 44 + by * 1.6)], ink)
        elif self.trying:
            self._tag(f, help)
        elif self.dance:
            word, when = self.dance["said"]
            if self.t - when < .9:
                m.loud(f, m.text(word, 5, True), 2 * self.x + 34, 96 - 30 * (self.t - when), .5, 4)
            if help:
                m.loud(f, m.text("Turn for another move.", SAY, True), W / 2, 6)
        elif help and self.mode in ("walk", "drive") and not self.big and not (self.drive and self.drive.dead):
            for k, words in enumerate(("Turn to walk.", "Press to do something.") if self.mode == "walk" else ("Turn to steer. Press for gas.", "Press twice to back up.", "To get out, stop.")):
                m.loud(f, m.text(words, SAY, True), W / 2, 12 + k * 32)
        return f

    def _complete(self, f, up):
        """They did it. Nobody's more surprised than they are."""
        for k, words in enumerate(DONE.split()):
            m.loud(f, m.text(words, max(round(9 * up), 1), True), W / 2, 52 + k * 88, .5, 6)
        if self.t - self.big[1] > .7:
            pay = self.job[3]
            m.loud(f, m.text(f"Respect +{self.job[2]}" + (f"  {'+' if pay > 0 else ''}{dollars(pay)[:-3]}" if pay else ""), SAY, True), W / 2, 226)

    def _tag(self, f, help):
        """What it's called, and how much."""
        _, name, price, _ = CLOTHES[self.trying["at"]]
        rows = m.rows(name, 5, 250)
        for k, r in enumerate(rows):
            m.loud(f, m.text(r, 5, True), 373, 76 + 46 * k, .5, 4)
        m.loud(f, m.text(f"${price}" if price else "Free", 4, True), 373, 86 + 46 * len(rows), .5, 4)
        if help or self.t - self.trying["since"] < 4:
            for k, r in enumerate(("Turn for more.", "Press to wear it.")):
                m.loud(f, m.text(r, 2, True), 373, 246 + k * 24, .5, 3)

    def _scene(self):
        if self.trying:
            who, what = self.names[self.trying["whose"]].lower(), CLOTHES[self.trying["at"]][0]
            return m.dots(m.fitting(who + (":" + what if what else ""), self.t - self.trying["since"], self.t - self.trying["when"]))
        d = self.dance
        im, p = m.on_set(self.room, self.t, **(dict(ours=bool(d), brawl=bool(self.fight)) if self.room == "lounge" else dict(gone=self.flamingos) if self.room == "beach" else self._home() if self.room == "house" else {}))
        if self.room == "lounge" and self.tall and not self.fight:             # it's really him
            m.tall_guy(p, 24, 151, self.t, bool(d))
        me, you = self.looks("me"), self.looks("you")
        mine = self.stride if abs(self.target - self.x) > .5 else None
        theirs = self.matestride if abs(self.x - self.mate) > BEHIND + 2 or mine is not None else None
        up = dict(arm=(9, 17), other=(-7, 17))
        if self.chore:
            m.person(p, self.mate, m.FLOOR - 8, self.mateway, self.matestride if abs(self.mate - 206) > 2 else None, you)
            self._toil(p, me)
        elif self.fight:
            m.brawl(p, self.x + 14, 119, self.t, self.tall)
        elif self.loot:                                     # he can't believe it either
            m.person(p, self.mate, m.FLOOR, self.mateway, None, you)
            m.person(p, self.x, m.FLOOR + 1, self.way, None, me, **up)
            m.loot(p, self.x + self.way, 61 + 2 * math.sin(self.t * 5), self.loot["what"])
        elif self.flee:
            what, law = self.flee["why"], self.flee["law"] - ROOMS.index(self.room) * m.w
            for k in (24, 0):                               # the law
                if -20 < law + k < m.w + 20:
                    m.person(p, law + k, m.FLOOR, -1 if law > self.x else 1, self.t * 13 + k, "guard", 1., (9, 14 + 3 * math.sin(self.t * 9 + k)))
            m.person(p, self.mate, m.FLOOR, self.mateway, theirs, you)
            m.person(p, self.x, m.FLOOR + 1, self.way, mine, me, **(up if what != "fight" else {}))
            if what != "fight":
                m.loot(p, self.x, 61 + 3 * math.sin(self.t * 12), what)
        elif d:
            m.dancer(p, self.mate, m.FLOOR, -1, self.t + .5, you, (d["move"] + int((self.t - d["since"]) / 4) + 1) % m.MOVES)
            m.dancer(p, self.x, m.FLOOR + 1, 1, self.t, me, d["move"])
        else:
            m.person(p, self.mate, m.FLOOR, self.mateway, theirs, you)
            m.person(p, self.x, m.FLOOR + 1, self.way, mine, me)
        if self.flamingos and not d and not self.fight and not self.chore:
            self._carry(p)
        if self.room == "hotel":
            m.car_out_front(p, 0)
        return m.dots(im)

    def _home(self):
        c = self.chore or {}
        return dict(coat=self.coats, dirt=self.dirt, using=c.get("what"), done=c.get("path", ()))

    def _toil(self, p, me):
        c, foot = self.chore, m.FLOOR + 1
        if c["what"] == "vacuum":
            nose, moving = self.x + self.way * 24, abs(self.target - self.x) > .5
            m.person(p, self.x, foot, self.way, self.stride if moving else None, me, arm=(9, -14))
            m.vacuum(p, nose, foot + 1, self.x + self.way * 9, foot - 36, self.t)
        elif c["what"] == "paint":
            x, y = c.get("at", m.rolled(0, 0))              # it lies flat, with its handle down
            hand = (self.x + 10, foot - 38 + (y - 68) * .16)
            m.person(p, self.x, foot, 1, None, me, arm=(10, 2 - (y - 68) * .16))
            r = m.ROLLER
            for g, wide in ((0, 3), (1., 1)):
                p.line([(x + r, y), (x + r + 3, y), (x + r + 3, y + 7), (x, y + 9), hand], g, wide)
            p.d.rounded_rectangle((round(x) - r, round(y) - 4, round(x) + r, round(y) + 4), 2, 255, 0)
        else:
            up = c["up"]
            shake = math.sin(self.t * 30) * (up > .9)
            m.person(p, self.x, foot, 1, None, me, arm=(8, -4 + 24 * up), other=(-5, -4 + 24 * up), feet=((-7, 0), (6, 0)), bob=4 * (1 - up))
            m.barbell(p, self.x + 1 + shake, foot - 45 - 23 * up + 4 * (1 - up))

    def _carry(self, p):
        """Lucia has the flamingo. If she has something larger, Jason has it."""
        me, hers = self.names["me"] == "Lucia", bool(self.loot or self.flee and self.flee["why"] != "fight")
        x, way, step = (self.x, self.way, self.stride) if me and not hers else (self.mate, self.mateway, self.matestride) if not me or hers else (self.x, self.way, self.stride)
        for k in range(self.flamingos):                     # by the legs, over everybody's heads
            side, up = way if k == 0 else -way, m.FLOOR - 50 + math.sin(step * 2) * 1.5
            m.flamingo(p, x + side * 9, up + 5, side, 1.)
            m.Ink.limb(p, [(x + side * 2, m.FLOOR - 47), (x + side * 9, up)], 1., 3)
            p.disc(x + side * 9, up, 2.6, 1.)

    def _poster(self, title):
        f = m.dots(m.poster(self.t))
        face, edge = m.chrome("Grand Theft Auto", 5)
        y = 6
        m.put(f, edge, W / 2, y, False, .5); m.put(f, face, W / 2, y, True, .5)
        if not title:
            return f
        six, line = m.six()
        m.put(f, line, W / 2 + 6, 52, False, .5); m.put(f, six, W / 2 + 6, 52, True, .5)
        for k, words in enumerate(("in the Land of the", "Lounge Flamingos")):
            m.loud(f, m.text(words, 3 + k, True), W / 2, 188 + k * 32)
        t = self.t - self.since
        disk = min(1 + int(t * 1.3), 9)
        with pen(f) as d:
            d.rectangle((110, 288, 401, 334), 0); d.rectangle((112, 290, 399, 332), 1); d.rectangle((115, 293, 396, 329), 0)
            d.rectangle((120, 319, 120 + int(271 * (disk / 9) ** 2 * .93), 325), 1)
        m.put(f, m.text(f"Disk {disk} of 638" if t < LOAD - 1.3 else "That's enough disks", 2, True), W / 2, 298, True, .5)
        return f

    def _strip(self, f):
        """The score along the top is where the other one had it. This one's along the bottom, with the money."""
        top = 2 * m.STRIP
        f[top - 2:] = True
        f[top - 2:top] = False
        if self.mode == "drive":
            d = self.drive
            left = ("OFF", "GAS", "BACK")[d.gear]
            tag = m.text(left, 2, True)
            f[top + 3:H - 3, 8:78] = False
            m.put(f, tag, 43, top + 7, True, .5)
            m.put(f, m.text(("Run to: " if self.flee else "To: ") + d.place, 2, True), 90, top + 7, False)
            for k in range(6):                              # how much they're wanted
                x, y, on = W - 18 - k * 23, top + 14, k < d.stars and (d.t - d.clean > 1 or int(d.t * 8) % 2)
                pts = [(x + (10 if j % 2 == 0 else 4) * math.sin(j * math.pi / 5), y - (10 if j % 2 == 0 else 4) * math.cos(j * math.pi / 5)) for j in range(10)]
                with pen(f) as q:
                    q.polygon(pts, 0 if on else 1, 0)
        else:
            m.put(f, m.text(f"Score: {self.score}", 2, True), 12, top + 7, False)
            m.put(f, m.text(dollars(self.cash), 2, True), W - 12, top + 7, False, 1)

    @staticmethod
    def _box(f, x, y, wide, high):
        """A white box with a line inside its edge."""
        with pen(f) as d:
            d.rectangle((x - 2, y - 2, x + wide + 1, y + high + 1), 0); d.rectangle((x, y, x + wide - 1, y + high - 1), 1)
            d.rectangle((x + 4, y + 4, x + wide - 5, y + high - 5), None, 0, 3)

    def _say(self, f, words=None):
        rows = m.rows(words or self.says["words"], SAY, 440)
        wide, high = max(m.text(r, SAY).shape[1] for r in rows) + 40, len(rows) * 31 + 25
        x, y = (W - wide) // 2, 14
        self._box(f, x, y, wide, high)
        for k, r in enumerate(rows):
            m.put(f, m.text(r, SAY), x + 20, y + 16 + k * 31, False)

    def _menu(self, f):
        rows = [m.text(r, SAY) for r in self.menu["rows"]]
        head = m.rows(self.menu["head"], SAY, 430) if self.menu["head"] else []
        wide = max([r.shape[1] for r in rows] + [m.text(r, SAY).shape[1] for r in head]) + 56
        high = len(rows) * 30 + len(head) * 29 + (10 if head else 0) + 22
        x, y = (W - wide) // 2, 8 if not head else max((H - high) // 2, 6)
        self._box(f, x, y, wide, high)
        for k, r in enumerate(head):
            m.put(f, m.text(r, SAY), x + 28, y + 15 + k * 29, False)
        y += 11 + len(head) * 29 + (10 if head else 0)
        for k, r in enumerate(rows):
            on = k == self.menu["at"]
            if on:
                f[y + k * 30:y + k * 30 + 30, x + 10:x + wide - 10] = False
            m.put(f, r, x + 28, y + 4 + k * 30, on)


# -- nobody's there --------------------------------------------------------------------------------

def autopilot(g):
    """Plays the game, a frame at a time, with the same knob as anybody."""
    def wait(long):
        until = g.t + long
        while g.t < until:
            yield

    def read():
        if g.says:
            yield from wait(1.6 + len(g.says["words"]) * .052)
            if g.says:
                g.press()

    def choose(n):
        yield from wait(1.1)
        while g.menu and g.menu["at"] != n:
            g.turn(1 if n > g.menu["at"] else -1)
            yield from wait(.42)
        yield from wait(.7)
        if g.menu:
            g.press()

    rng, been, acted, bound, sweep = random.Random(), set(), None, None, 1
    while True:
        if g.mode == "title" or g.mode == "booked" and not g.says or g.loot or g.fight or g.going:
            yield
        elif g.chore:
            c = g.chore
            if c["what"] == "vacuum":                       # from one end of what's left to the other, and back, with room to turn around
                where = [at[0] for at in g.dirt] or [g.x]
                if g.x >= min(max(where) + 26, m.w - 24):
                    sweep = -1
                elif g.x <= max(min(where) - 26, 24):
                    sweep = 1
                if abs(g.target - g.x) < 12:
                    g.turn(sweep)
                yield from wait(.12)
            elif c["what"] == "paint":
                g.turn(-1 if c["n"] // 4 % 2 else 1)
                yield from wait(.32)
            else:
                g.turn(1 if c["low"] else -1)
                yield from wait(.26 + .02 * c["n"])
        elif g.menu and g.mode == "quiz":
            yield from wait(1.6 + len(g.menu["head"]) * .035)
            yield from choose(rng.randrange(3))
        elif g.says:
            yield from read()
        elif g.menu:
            yield from choose(len(g.menu["rows"]) - 1)
        elif g.trying:                                      # they can't decide
            for _ in range(rng.randrange(3, 8)):
                yield from wait(rng.uniform(.9, 1.5))
                if g.trying:
                    g.turn(1)
            yield from wait(1.8)
            if g.trying:
                g.press()
        elif g.dance:
            yield from wait(rng.uniform(.8, 1.7))
            if g.dance:
                g.turn(rng.choice((-1, 1)))
        elif g.mode == "drive":
            acted = None
            yield from _chauffeur(g)
            if g.big and g.big[0] == DONE:                  # and then they stretch their legs
                bound = rng.choice([r for r in ROOMS if r != "hotel" and r not in been] or [r for r in ROOMS if r != "hotel"])
            while g.big:
                yield
        elif g.flee:
            yield from _onward(g, wait)
        elif bound and g.room != bound:
            yield from _onward(g, wait, bound)
        elif not bound and (acted == g.room or g.room != "hotel" and been and (g.room in been or rng.random() < .5)):
            acted = g.room                                  # they're done here, or just passing through
            yield from _onward(g, wait)
        else:
            things = g.things()
            fresh = [n for n in range(len(things)) if things[n][5] != "drive" and g.tried[g.room, n] == min(g.tried[g.room, k] for k in range(len(things)) if things[k][5] != "drive")]
            crimes = [n for n in fresh if things[n][5] not in (None, "jukebox") or things[n] is TALK]
            n = rng.choice(crimes if crimes and rng.random() < .75 else fresh)
            if g.room == "hotel" and (been or not g.tried["hotel", 0]):
                n = 0
            been.add(g.room)
            bound = None
            if g.room != "hotel":                           # they come in, and look around
                spot = 60 + rng.random() * 90
                while abs(g.target - spot) > CLICK and g.mode == "walk" and not g.says:
                    g.turn(1 if spot > g.target else -1)
                    yield from wait(.12)
            while abs(g.target - g.x) > 1 and g.mode == "walk":
                yield
            yield from wait(.5)
            if g.mode == "walk" and not (g.says or g.menu or g.going):
                acted = g.room if n or g.room != "hotel" else None
                g.press()
                yield from choose(n)
        yield


def _onward(g, wait, to="hotel"):
    room, way = g.room, 1 if ROOMS.index(g.room) < ROOMS.index(to) else -1
    while g.room == room and g.mode == "walk" and not g.says and not g.menu:
        if g.flee:
            way = -1 if ROOMS.index(room) > ROOMS.index("hotel") or room == "hotel" and g.x > CAR else 1
        if abs(g.target - g.x) < 40:
            g.turn(way)
        yield from wait(.1)
    yield


def _chauffeur(g):
    """Follows the way there. If something's in it, it waits a moment, and then it doesn't. Some days it doesn't wait at all."""
    d, last, stuck, waited, tries, leg, way = g.drive, (g.drive.x, g.drive.y), 0., 0., 0, 0, None
    rash, shy, until = random.random() < .6, random.random() < .7, g.t + .8
    stop = None
    while g.t < until:
        yield
    ticked = g.t
    while g.mode == "drive" and g.drive is d and not g.says and not g.big and not g.menu:
        if d.sprayed is not None:
            stuck = 0.
            yield
            continue
        hide = min(m.SPRAYS, key=lambda at: math.dist(m.garage(*at), (d.x, d.y))) if shy and d.stars > 1 and d.t > 5 and not d.sprays else None
        if way is None or stop[:2] != (d.leg, d.sprays) or bool(stop[2]) != bool(hide):
            way, leg, stop = d.route(hide) + ([m.garage(*hide)] if hide else []), 0, (d.leg, d.sprays, hide)
        here = d.x, d.y
        a, b = way[leg], way[leg + 1]
        spot, along = _nearest(a, b, here)
        long = math.dist(a, b) or 1
        if along * long > long - 16 and leg < len(way) - 2:
            leg += 1
            continue
        q = along + 26 / long                               # past the end, if it comes to that, so it always has somewhere to go
        aim = a[0] + (b[0] - a[0]) * q, a[1] + (b[1] - a[1]) * q
        turn = off(math.atan2(aim[1] - d.y, aim[0] - d.x), d.a)
        if abs(turn) > STEER * .55 and g.t - ticked > .055:
            g.turn(1 if turn > 0 else -1)
            ticked = g.t
        ahead = any(0 < (c.x - d.x) * math.cos(d.a) + (c.y - d.y) * math.sin(d.a) < 58 and abs(-(c.x - d.x) * math.sin(d.a) + (c.y - d.y) * math.cos(d.a)) < 11 for c in d.cars)
        waited = waited + 1 / FPS if ahead else 0 if waited < 1.2 else waited - 1 / FPS
        go = 0 if ahead and waited < (.6 if d.stars else 0 if rash else 1.2) else 1
        if d.gear != go and g.t - g.pressed > TWICE + .02:
            g.press()
        stuck = stuck + 1 / FPS if math.dist(here, last) < 5 else 0
        if math.dist(here, last) >= 5:
            last = here
        if math.dist(spot, here) > 40:                      # somebody's pushed it off the way, so there's another one
            way = None
        if stuck > 1.6:                                     # back up, and try again. If that doesn't do it, everybody else goes home
            tries += 1
            if tries > 3:
                d.cars.clear()
            if d.gear:
                g.press()
            g.press(); g.press()
            d.gear = 2
            until, stuck, way = g.t + .8, 0, None
            while g.t < until and g.mode == "drive" and not g.big:
                yield
        yield


def _nearest(a, b, p):
    dx, dy = b[0] - a[0], b[1] - a[1]
    q = min(max(((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy or 1), 0), 1)
    return (a[0] + dx * q, a[1] + dy * q), q


class Gta:
    name, fps = "gta", FPS
    uses = needs = ()
    box, enter, title = None, "iris", "GTA VI"
    loading = "Please insert Disk 1 of 638\u2026", art.cairo("1", 3)
    seconds, frames = 100, 100 * FPS
    hands, long_for = HANDS, 170
    touched = 0                                             # when somebody last did something in it
    start = Deck(["beach", "lounge", "shop", "shop", "mart", "bank", "house", "house"])

    def __init__(self, sample=False, when=None):
        self.live, self.last, self.ticked, self.helped = False, 0, 0, -99
        self._fresh()

    @property
    def din(self):
        return self.game.din

    def _fresh(self):
        quiz = random.random() < .4                         # there isn't time for that and for somewhere else first
        self.game = Game("hotel" if quiz else Gta.start.deal(), quiz)
        self.pilot, self.last = autopilot(self.game), 0

    def begin(self):
        self.live = False
        self._fresh()

    def hands_on(self, by_hand):
        """Somebody opened it: a new game, from the first disk."""
        if by_hand and not self.live:
            self._mine(Game("hotel"))
        elif not by_hand and self.live and time.time() - Gta.touched > HANDS:
            self.begin()

    def _mine(self, game):
        self.game = game
        self.live, self.pilot, self.ticked = True, None, time.time()
        Gta.touched = self.helped = time.time()

    def _touch(self):
        if not self.live:                                   # what they see is what they get
            self._mine(self.game)
        elif self.pilot:
            self.helped = time.time()
        self.pilot, Gta.touched = None, time.time()
        self._catch_up()

    def turned(self, way):
        self._touch()
        self.game.turn(way)

    def pressed(self):
        self._touch()
        self.game.press()

    def _catch_up(self):
        """Their game goes by the clock."""
        now = time.time()
        for _ in range(min(int((now - self.ticked) * FPS), 6)):
            self._step()
        self.ticked = max(self.ticked + int((now - self.ticked) * FPS) / FPS, now - 1 / FPS)

    def _step(self):
        self.game.alone = not self.live or bool(self.pilot)
        if self.pilot:
            next(self.pilot)
        self.game.step(1 / FPS)

    def frame(self, i):
        if self.live:
            if not self.pilot and time.time() - Gta.touched > AWAY:
                self.pilot = autopilot(self.game)
            self._catch_up()
        else:                                               # it goes by the show's frames, so it waits when that does
            for _ in range(min(i - self.last, 4) if i >= self.last else 1):
                self._step()
            self.last = i
        mode, self.game.din.loop = self.game.mode, self.game.hum()
        if mode != getattr(self, "was", mode):              # it says how again when it's something else
            self.helped = time.time()
        self.was = mode
        return self.game.draw(self.live and not self.pilot and time.time() - self.helped < 7)

    def settings(self):
        return [prefs.Menu("who", "Play as", ("Jason", "Lucia"), "Jason")]

    def chosen(self):
        pass
