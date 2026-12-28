"""The Oregon Trail, as it was on the school's computer in 1985: 2,000 miles from Independence, Missouri, in 1848, with four others and some oxen.
The right knob does it all: turn to choose, press to say so, and on the road a press stops the wagon. By itself it comes in somewhere along the way."""
import datetime
import math

from minigames.kit import folk, side
from oldgames.game import Game
from paint import wrapped
from screen import H, W, font

STOPS = (("Independence", 0, "town"), ("Kansas River", 102, "river"), ("Big Blue River", 185, "river"), ("Fort Kearney", 304, "fort"), ("Chimney Rock", 554, "chimney"), ("Fort Laramie", 640, "fort"), ("Independence Rock", 830, "rock"),
         ("South Pass", 932, "peaks"), ("Green River", 989, "river"), ("Soda Springs", 1151, "springs"), ("Fort Hall", 1208, "fort"), ("Snake River", 1390, "river"), ("Fort Boise", 1504, "fort"), ("Blue Mountains", 1664, "peaks"), ("The Dalles", 1789, "river"), ("Oregon", 1907, "valley"))
WHO = ("Banker", 1600, 1), ("Carpenter", 800, 2), ("Farmer", 400, 3)
NAMES = "Mary", "Zeke", "Beth", "Jed", "Doug", "Pam", "Cora", "Otis", "Ezra", "Hattie", "Clem", "Ruth", "Amos", "Della"
ILLS = "dysentery", "cholera", "typhoid", "measles", "a fever", "a snakebite", "exhaustion", "a broken leg"
PACES = ("Steady", 1.), ("Strenuous", 1.4), ("Grueling", 1.8)
MEALS = ("Filling", 2.2), ("Meager", 1.5), ("Bare bones", .9)                                  # pounds a day, each
GOODS = ("oxen", "Oxen", "yoke", 40, 3, 9, 1), ("food", "Food", "pounds", .2, 1000, 2000, 50), ("clothes", "Clothes", "sets", 10, 5, 20, 1), ("bullets", "Bullets", "boxes", 2, 5, 40, 1), ("parts", "Spare parts", "", 10, 3, 9, 1)
GRAVES = ("andy", "peperony and chease"), ("Doug", "He said it was shallow."), ("Zeke", "It was the water."), ("Aunt Ruth", "I told you so."), ("Otis", "Low on bullets. High on bears."), ("Clem", "He petted the buffalo."), ("Hattie", "She wanted to take the train."), ("Ezra", "Best before May 1848."), ("Jed", "Not a doctor.")
GAME = dict(buffalo=(500, 38, 34), bear=(300, 32, 30), deer=(90, 95, 22), rabbit=(4, 130, 12), squirrel=(1, 110, 9))       # pounds, dots a second, and how big
DAY, AUTO, HUNT, CARRY = .34, 9., 16., 100                  # seconds a day takes, that something said stays up, and to hunt; pounds you can carry


def ox(p, x, y, t, going):
    k = math.sin(t * 6) if going else 0
    for a, s in ((-15, 1), (-9, -1), (12, -1), (18, 1)):
        p.line([(x + a, y - 14), (x + a + 5 * k * s, y)], .85, 4)
    p.oval(x - 21, y - 34, x + 24, y - 9, 1., 0., 2); p.disc(x + 4, y - 24, 5, .4, None); p.disc(x + 14, y - 18, 4, .4, None)
    p.oval(x - 36, y - 38, x - 17, y - 22, 1., 0., 2); p.box(x - 30, y - 33, x - 28, y - 31, 0., None)
    p.line([(x - 24, y - 37), (x - 29, y - 44), (x - 34, y - 45)], 1., 2); p.line([(x + 23, y - 28), (x + 29, y - 14 + 2 * k)], 1., 2)


def wagon(p, x, y, t, going, tip=0.):
    """Heading west, so to the left."""
    a, b = math.cos(tip), math.sin(tip)
    P = lambda u, v: (x + u * a - v * b, y - 14 + u * b + v * a)
    shake = math.sin(t * 13) * going
    p.poly([P(-40, -20 + shake), P(44, -20 + shake), P(38, 2 + shake), P(-34, 2 + shake)], .5, 1., 2)
    p.poly([P(-50, -62 + shake), P(-30, -70 + shake), P(0, -72 + shake), P(32, -70 + shake), P(54, -60 + shake), P(43, -19 + shake), P(-39, -19 + shake)], 1., 0., 2)
    for u in (-24, 0, 24):
        p.line([P(u * 1.12, -69 + shake), P(u, -20 + shake)], .4, 2)
    for u, r in ((-25, 14), (26, 17)):
        c = P(u, 14 - r + 0)
        p.disc(*c, r, 0., 1., 4)
        for k in range(4):
            q = -t * 2.4 * going + k * math.pi / 4
            p.line([(c[0] - r * math.cos(q), c[1] - r * math.sin(q)), (c[0] + r * math.cos(q), c[1] + r * math.sin(q))], 1., 2)
        p.disc(*c, 4, 1., 0., 1)


def beast(p, kind, x, y, way, t):
    s = GAME[kind][2]
    k = math.sin(t * 14)
    X = lambda a: x + a * way * s / 34
    q = s / 34
    if kind in ("rabbit", "squirrel"):
        y -= abs(k) * 5
        p.oval(X(-26), y - 28 * q, X(22), y, 1., None); p.disc(X(28), y - 28 * q, 13 * q, 1., None)
        if kind == "rabbit":
            p.line([(X(26), y - 36 * q), (X(16), y - 68 * q)], 1., 3); p.line([(X(32), y - 36 * q), (X(28), y - 70 * q)], 1., 3)
        else:
            p.limb([(X(-24), y - 8 * q), (X(-46), y - 34 * q), (X(-30), y - 60 * q)], 1., 6, None or 1., 0)
        return
    for a, b in ((-20, 1), (-13, -1), (12, -1), (19, 1)):
        p.line([(X(a), y - 18 * q), (X(a + 8 * k * b), y)], 1., 4 if kind != "deer" else 2)
    if kind == "deer":
        p.oval(X(-28), y - 48 * q, X(24), y - 22 * q, 1., None); p.line([(X(18), y - 40 * q), (X(32), y - 68 * q)], 1., 5); p.oval(X(26), y - 78 * q, X(48), y - 62 * q, 1., None)
        for a in (-8, 6):
            p.line([(X(32), y - 76 * q), (X(32 + a), y - 100 * q), (X(32 + a * 2.2), y - 106 * q)], 1., 2)
    else:
        p.oval(X(-32), y - 44 * q, X(24), y - 8, .75 if kind == "bear" else 1., 1., 2)
        if kind == "buffalo":
            p.disc(X(12), y - 36 * q, 21 * q, .55, 1., 2); p.disc(X(33), y - 24 * q, 13 * q, .35, 1., 2); p.line([(X(34), y - 36 * q), (X(42), y - 46 * q)], 1., 3)
        else:
            p.disc(X(30), y - 36 * q, 13 * q, .75, 1., 2); p.disc(X(24), y - 48 * q, 5 * q, .75, 1., 1); p.disc(X(42), y - 33 * q, 4 * q, 0., 1., 1)


def land(p, kind, t):
    """What a place on the way looks like."""
    p.box(0, 0, W, 202, 0., None)
    for k in range(24):
        x, y = (k * 137) % W, (k * 41) % 96
        p.box(x, y, x + 1, y + 1, 1., None)
    if kind in ("peaks", "springs", "valley"):
        for x, w, h in ((90, 150, 128), (250, 180, 160), (420, 160, 120)):
            p.poly([(x - w, 172), (x, 172 - h), (x + w, 172)], .3, 1., 2)
            p.poly([(x - w * .22, 172 - h * .78), (x, 172 - h), (x + w * .22, 172 - h * .78), (x + w * .1, 172 - h * .7), (x, 172 - h * .8), (x - w * .1, 172 - h * .7)], 1., None)
    p.box(0, 170, W, 202, .45, 1., 2)
    if kind == "town":
        for k, (name, high) in enumerate((("BANK", 84), ("STORE", 104), ("HOTEL", 92))):
            x = 60 + k * 134
            p.box(x, 170 - high, x + 122, 172, .8 if k % 2 else .6, 1., 2); p.box(x + 8, 178 - high, x + 114, 204 - high, 0., 1., 2); p.say(name, x + 61, 179 - high, 18, 1.); p.box(x + 48, 132, x + 74, 171, 0., 1., 2)
    elif kind == "fort":
        for k in range(23):
            p.poly([(78 + k * 16, 171), (78 + k * 16, 92), (85 + k * 16, 82), (92 + k * 16, 92), (92 + k * 16, 171)], .75, 0., 1)
        for x in (60, 398):
            p.box(x, 66, x + 54, 171, .55, 1., 2); p.poly([(x - 6, 66), (x + 27, 44), (x + 60, 66)], .8, 1., 2); p.box(x + 20, 80, x + 34, 96, 0., None)
        p.box(226, 112, 286, 171, 0., 1., 3); p.line([(256, 84), (256, 14)], 1., 3)
        for k in range(7):
            y = 16 + k * 5
            p.line([(258 + n * 6, y + 3 * math.sin(t * 5 - n * .7)) for n in range(11)], 1. if k % 2 == 0 else .3, 4)
        p.box(258, 14, 282, 32, .3, None)
    elif kind == "chimney":
        p.poly([(130, 171), (214, 112), (238, 100), (246, 22), (262, 18), (268, 98), (300, 114), (400, 171)], .7, 1., 2)
        for a, b, y in ((206, 312, 122), (176, 350, 140), (150, 380, 156)):
            p.line([(a, y), ((a + b) / 2, y + 4), (b, y)], .3, 2)
    elif kind == "rock":
        p.poly([(40, 171), (70, 118), (130, 84), (230, 68), (330, 76), (420, 104), (470, 171)], .6, 1., 2)
        for k, w in enumerate(("J.S. 1847", "ZEKE", "1846", "PAM + DOUG", "B. FOOT")):
            p.say(w, 150 + k * 62, 96 + (k * 23) % 48, 14, 0.)
    elif kind == "springs":
        for x in (150, 262, 366):
            p.oval(x - 42, 164, x + 42, 188, .1, 1., 2)
            for k in range(5):
                q = (t * .8 + k / 5 + x) % 1
                p.disc(x + 16 * math.sin(k * 3 + x), 176 - 62 * q, 3 + 5 * q, None, 1., 2)
    elif kind == "river":
        p.box(0, 128, W, 202, .2, 1., 2)
        for k in range(26):
            x, y = (k * 83 + t * 40) % (W + 40) - 20, 138 + (k * 29) % 58
            p.line([(x, y), (x + 9, y - 3), (x + 18, y)], 1., 2)
        for k in range(9):
            x = 20 + k * 60
            p.poly([(x - 14, 128), (x, 96 - k % 3 * 9), (x + 14, 128)], .5, 1., 1)
    elif kind == "valley":
        for k in range(6):
            x = 36 + k * 88
            p.box(x - 4, 146, x + 4, 172, .5, 1., 1); p.disc(x, 132, 21, .6, 1., 2)
            for a, b in ((-9, -5), (6, 4), (3, -12)):
                p.disc(x + a, 132 + b, 3, 1., None)
        for k in range(60):                                 # as promised
            x, y = (k * 89 - t * 30) % W, (k * 57 + t * 260) % 196
            p.line([(x, y), (x - 3, y + 10)], 1., 2)


class Trail(Game):
    title, goal = "Oregon Trail", "2,000 miles, five people, one wagon."
    right, push = "Choose", "say so, or stop the wagon"
    both = False
    after = 12.

    def setup(self):
        r = self.rng
        names = r.sample(NAMES, 4)
        self.party = [dict(name="You", sick=None, days=0, dead=False), *(dict(name=n, sick=None, days=0, dead=False) for n in names)]
        self.looks = [folk(r, shades=False) for _ in range(5)]
        self.have = dict(oxen=3, food=700, clothes=5, bullets=100, parts=3)
        self.money, self.times, self.miles, self.at = 800., 2, 0., 0
        self.day, self.pace, self.meals, self.health = datetime.date(1848, 4, 1), 0, 0, 0.
        self.lost = self.day_t = 0.
        self.said, self.card, self.went, self.why = [], None, 0., None
        if self.live:
            self.ask("Who are you?", [f"{w}: ${m:,}" for w, m, _ in WHO], self._who)
        else:
            k = r.choice((0, 2, 3, 5, 7, 10, 11))
            self.at, self.miles = k, STOPS[k][1] + max((STOPS[k + 1][1] - STOPS[k][1]) * .5, 1)
            self.day += datetime.timedelta(int(self.miles / 14)); self.have["food"] = r.randrange(160, 500); self.health = 35
            if k > 5:
                self._dies(self.party[r.randrange(1, 5)], quiet=True)
            self.road()

    # -- what's on: a card, and what a press does with it

    def show(self, **card):
        self.card, self.went = card, 0.

    def ask(self, title, rows, do, at=0, picture=None):
        self.show(kind="menu", title=title, rows=rows, at=at, do=do, picture=picture)

    def say(self, words, then=None, picture=None):
        self.show(kind="say", words=words, then=then or self.road, picture=picture)

    def road(self):
        self.show(kind="road")

    def turn(self, which, way):
        c = self.card
        if c["kind"] == "menu":
            c["at"] = (c["at"] + way) % len(c["rows"])
        elif c["kind"] == "count":
            n = c["n"] + way * c["by"]
            c["n"] = min(max(n, 0), c["most"], int(self.money / c["price"] + 1e-6) // c["by"] * c["by"])
        elif c["kind"] == "hunt":
            c["aim"] = min(max(c["aim"] + way * 7, -80), 80)

    def press(self):
        c = self.card
        if self.went < .25:
            return
        if c["kind"] == "menu":
            c["do"](c["at"])
        elif c["kind"] == "count":
            c["do"](c["n"])
        elif c["kind"] in ("say", "grave", "list"):
            c.get("then", self.road)()
        elif c["kind"] == "road":
            self.stop()
        elif c["kind"] == "hunt" and self.went < HUNT:
            if not self.have["bullets"]:
                return self.din.play("Empty")
            self.din.play("Shot")
            self.have["bullets"] -= 1
            a = math.radians(c["aim"])
            c["shots"].append([256 + 34 * math.sin(a), 300 - 34 * math.cos(a), 430 * math.sin(a), -430 * math.cos(a)])

    # -- before it starts

    def _who(self, k):
        self.money, self.times = float(WHO[k][1]), WHO[k][2]
        self.ask("When do you leave?", ["March", "April", "May", "June", "July"], self._when, 1)

    def _when(self, k):
        self.day = datetime.date(1848, 3 + k, 1)
        self.have = dict.fromkeys(self.have, 0)
        self.say("Matt\u2019s General Store. \u201cYou\u2019ll want all of it,\u201d says Matt.", lambda: self.shop(0), "town")

    def shop(self, k, dear=1., then=None):
        """How many of each, one thing after another."""
        if k == len(GOODS):
            return (then or self._leave)()
        key, name, unit, price, want, most, by = GOODS[k]
        price *= dear

        def bought(n):
            self.money -= n * price
            self.have[key] += n * (20 if key == "bullets" else 1)
            self.shop(k + 1, dear, then)
        n = 0 if then else want if self.money > 700 or key == "oxen" and self.money > 300 else want // 2 // by * by
        self.show(kind="count", name=name, unit=unit, price=price, n=min(n, int(self.money / price) // by * by), most=most, by=by, do=bought)

    def _leave(self):
        if not self.have["oxen"]:
            return self.say("No oxen? Who\u2019s going to pull it, Doug? Go back and get some.", lambda: self.shop(0), "town")
        self.din.play("Harmonica")
        self.say(f"Five of you leave Independence on {self.date()}. It\u2019s 1,907 miles. Are we there yet?", None, "town")

    def date(self):
        return f"{self.day:%B} {self.day.day}"

    # -- at a stop

    def stop(self):
        here = STOPS[self.at]
        rows = ["Go on", "Hunt", "Rest 3 days", f"Pace: {PACES[self.pace][0]}", f"Meals: {MEALS[self.meals][0]}", "Supplies"]
        if here[2] == "fort" and self.miles - here[1] < 1:
            rows.append("Buy things")
        self.ask("Now what?", rows, self._stopped)

    def _stopped(self, k):
        if k == 0:
            self.road()
        elif k == 1:
            self.hunt() if self.have["bullets"] else self.say("You\u2019re out of bullets. The buffalo know.")
        elif k == 2:
            for _ in range(3):
                self._a_day(False)
            self.health = max(self.health - 24, 0)
            if self.card["kind"] == "menu":
                self.din.play("Harmonica")
                self.say("You rest for 3 days. Somebody plays the harmonica the whole time.")
        elif k == 3:
            self.pace = (self.pace + 1) % 3
            self.stop(); self.card["at"] = 3
        elif k == 4:
            self.meals = (self.meals + 1) % 3
            self.stop(); self.card["at"] = 4
        elif k == 5:
            h = self.have
            self.show(kind="list", rows=(("Money", f"${self.money:,.0f}"), ("Oxen", f"{h['oxen']} yoke"), ("Food", f"{h['food']:.0f} pounds"), ("Clothes", f"{h['clothes']} sets"), ("Bullets", h["bullets"]), ("Spare parts", h["parts"])))
        else:
            self.shop(0, 1.25 + self.at * .06, self.road)

    # -- the road

    @property
    def alive(self):
        return [m for m in self.party if not m["dead"]]

    def _dies(self, m, quiet=False, why=None):
        m["dead"], why = True, why or m["sick"] or "a fever"
        m["sick"] = None
        if quiet:
            return
        self.din.play("Dirge")
        self.why = f"{m['name']} died of {why}" if m["name"] != "You" else f"You have died of {why}"
        you = m["name"] == "You"
        last = not self.alive
        self.show(kind="grave", name="You" if you else m["name"], words=f"Died of {why}, {self.day:%B} 1848", mine=True, then=self.end if you or last else self.road)

    def _event(self):
        r, h = self.rng, self.have
        well = [m for m in self.alive if not m["sick"]]
        frail = .2 + self.health / 120
        kind = r.choices(("ill", "wheel", "ox", "thief", "fog", "storm", "lost", "fruit", "wagon", "family", "grave", "bigfoot", "doug"), (9 * frail * 2, 3, 2, 2.5, 2, 2.5, 2, 2, 2, 1.5, 3, .5, 1.5))[0]
        if kind == "ill" and well:
            m = r.choice(well[1:] or well) if r.random() < .8 else r.choice(well)
            m["sick"], m["days"] = r.choice(ILLS), 0
            self.say(f"{m['name']} {'have' if m['name'] == 'You' else 'has'} {m['sick']}.")
        elif kind == "wheel":
            if h["parts"]:
                h["parts"] -= 1
                self.say("A wheel broke. You had a spare. You\u2019re very pleased with yourself.")
            else:
                self.lost += 4
                self.say("A wheel broke, and there\u2019s no spare. It takes 4 days to whittle one.")
        elif kind == "ox" and h["oxen"] > 1:
            h["oxen"] -= 1
            self.say("An ox wandered off. The other one won\u2019t work alone.")
        elif kind == "thief":
            n = min(int(h["food"] * .2), 90)
            h["food"] -= n
            self.say(f"In the night a thief took {n} pounds of food, and left a thank-you note.")
        elif kind == "fog":
            self.lost += 1
            self.say("Heavy fog. You lose a day, and for a while, the wagon.")
        elif kind == "storm":
            self.lost += 1; self.health += 6
            self.say("Hail the size of biscuits. You lose a day. You also lose the biscuits.")
        elif kind == "lost":
            self.lost += 2
            self.say("Wrong trail. You lose 2 days. Nobody will say who had the map.")
        elif kind == "fruit":
            h["food"] += 30
            self.say("You find wild berries. 30 pounds, and nobody turned purple.")
        elif kind == "wagon":
            h["bullets"] += 20; h["parts"] += 1
            self.say("An abandoned wagon. You find a wheel, 20 bullets, and a piano.")
        elif kind == "family":
            h["food"] += 40; self.health = max(self.health - 8, 0)
            self.say("A Shoshone family shares their dinner, and tells you that you\u2019re holding the map upside down.")
        elif kind == "grave":
            name, words = r.choice(GRAVES)
            self.show(kind="grave", name=name, words=words, mine=False, then=self.road)
        elif kind == "bigfoot":
            self.say("Somebody large walks along with you for a mile. He won\u2019t say where he\u2019s going.")
        elif kind == "doug" and self.party[1]["dead"] is False:
            self.say(f"{self.party[1]['name']} asks if we\u2019re there yet. We are in the middle of Nebraska." if self.miles < 600 else f"{self.party[1]['name']} has been singing the same song for {int(self.miles)} miles.")

    def _a_day(self, going=True):
        """One of them goes by. Whatever happens on it puts up a card."""
        self.day += datetime.timedelta(1)
        r, n = self.rng, len(self.alive)
        eats = n * MEALS[self.meals][1]
        cold = self.day.month in (11, 12, 1, 2) or self.day.month == 10 and self.miles > 900
        if self.have["food"] > 0:
            self.have["food"] = max(self.have["food"] - eats, 0)
            self.health += (-1.2, 0, 1.2)[self.meals]
        else:
            self.health += 4
        self.health += (0, .8, 1.8)[self.pace] * going + (1.6 if cold and self.have["clothes"] < n else .3 * cold) - .3
        self.health = min(max(self.health, 0), 140)
        for m in self.alive:
            if m["sick"]:
                m["days"] += 1
                if r.random() < .012 + self.health / 1500 and m["days"] > 3:
                    return self._dies(m)
                if m["days"] > 9 and r.random() < .3:
                    m["sick"] = None
        if self.health > 125 and r.random() < .1:
            return self._dies(r.choice(self.alive[1:] or self.alive), why="hunger" if not self.have["food"] else "exhaustion")
        if not going:
            return
        if self.lost > 0:
            self.lost -= 1
            return
        self.miles += 17 * PACES[self.pace][1] * min(.4 + self.have["oxen"] * .25, 1.1) * (.7 if self.miles > 900 else 1) * (.4 if cold and self.miles > 900 else 1)
        name, far, what = STOPS[self.at + 1]
        if self.miles >= far:
            self.at, self.miles = self.at + 1, far
            return self._arrive(name, what)
        if r.random() < (.085 if self.live else .15):
            self._event()

    def _arrive(self, name, what):
        self.din.play(dict(valley="Fanfare", river="Splash").get(what, "Harmonica"))
        if what == "valley":
            self.score = (len(self.alive) * 400 + self.have["oxen"] * 8 + int(self.have["food"]) // 25 * 1 + self.have["bullets"] // 50 + int(self.money) // 5) * self.times
            return self.say(f"Oregon! It\u2019s {self.date()}, and {len(self.alive)} of you made it. It\u2019s raining.", self.end, "valley")
        if what == "river":
            deep = self.rng.uniform(1.8, 7)
            rows = ["Drive through it", "Float the wagon", "Ferry: $5", "Wait a day"]
            return self.ask(f"{name}: {deep:.0f} feet deep", rows, lambda k: self._cross(k, deep, name), picture="river")
        doug = next((m["name"] for m in self.alive if m["name"] != "You"), "the ox")
        here = {"fort": "There\u2019s a flag, a store, and somebody who\u2019ll tell you it\u2019s all uphill from here.", "chimney": "You can see it for days. Then for days you can\u2019t see anything else.", "rock": "Everyone carves their name on it. So does {doug}. Twice.",
                "peaks": "It\u2019s the top of the country. The oxen would like a word.", "springs": "The water\u2019s fizzy. Somebody will make money from that."}[what]
        self.say(f"{name}! {here.format(doug=doug)}", self.stop if what == "fort" and self.live else self.road, what)

    def _cross(self, k, deep, name):
        if k == 3 or k == 2 and self.money < 5:
            self._a_day(False)
            if self.card["kind"] == "menu":
                deep = max(deep - self.rng.uniform(-.4, 1.2), 1.5)
                self.card.update(title=f"{name}: {deep:.0f} feet deep" if k == 3 else "You don\u2019t have $5", do=lambda k: self._cross(k, deep, name))
            return
        bad = self.rng.random() < (min(max((deep - 2.4) * .22, .02), .85), .22, .04)[k]
        if k == 2:
            self.money -= 5
        self.show(kind="river", how=k, bad=bad, name=name)

    def _crossed(self):
        c, h = self.card, self.have
        if not c["bad"]:
            return self.say(("You made it across. The food is only a little damp.", "It floats! Somebody\u2019s very proud of that.", "The ferry gets you across. The ferryman never looked up.")[c["how"]])
        self.din.play("Splash")
        lost = int(h["food"] * .4), h["bullets"] // 3
        h["food"] -= lost[0]; h["bullets"] -= lost[1]
        if self.rng.random() < .3 and len(self.alive) > 1:
            m = self.rng.choice([m for m in self.alive if m["name"] != "You"])
            return self._dies(m, why="drowning")
        self.say(f"The wagon tips over. You lose {lost[0]} pounds of food, {lost[1]} bullets, and your dignity.")

    # -- dinner

    def hunt(self):
        self.show(kind="hunt", aim=0, shots=[], beasts=[], next=.2, got=[], hit=[])

    def _hunting(self, dt):
        c, r = self.card, self.rng
        c["next"] -= dt
        if c["next"] < 0 and self.went < HUNT - 2:
            kind = r.choices(tuple(GAME), (3, 1.3, 3, 2.5, 2))[0]
            way = r.choice((-1, 1))
            c["beasts"].append(dict(kind=kind, way=way, x=-50. if way > 0 else W + 50., y=r.uniform(70, 215)))
            c["next"] = r.uniform(.7, 1.9)
        for b in c["beasts"]:
            b["x"] += b["way"] * GAME[b["kind"]][1] * dt
        for s in c["shots"]:
            s[0] += s[2] * dt; s[1] += s[3] * dt
            for b in list(c["beasts"]):
                big = GAME[b["kind"]][2]
                if abs(s[0] - b["x"]) < big + 3 and -4 < b["y"] - s[1] < big * 1.6 + 6:
                    c["beasts"].remove(b); c["got"].append(b["kind"]); self.din.play("Pow"); c["hit"].append((b, self.t))
                    s[1] = -99
                    break
        c["shots"] = [s for s in c["shots"] if -10 < s[0] < W + 10 and s[1] > 24]
        c["beasts"] = [b for b in c["beasts"] if -70 < b["x"] < W + 70]
        if self.went > HUNT + 1 or not self.have["bullets"] and not c["shots"] and self.went > 1:
            pounds = sum(GAME[k][0] for k in c["got"])
            self.have["food"] += min(pounds, CARRY)
            self._a_day(False)
            if self.card is c:
                self.say("You got nothing. The rabbits are laughing." if not pounds else f"You shot {pounds:,} pounds of food, but you could only carry {CARRY} back." if pounds > CARRY else f"You bring back {pounds} pound{'s' * (pounds != 1)} of food.")

    # -- time

    def step(self, dt):
        self.went += dt
        kind = self.card["kind"]
        if self.over is not None:
            return
        if kind == "road":
            self.day_t += dt
            if self.day_t > DAY:
                self.day_t = 0.
                self._a_day()
        elif kind == "hunt":
            self._hunting(dt)
        elif kind == "river" and self.went > 4.2:
            self._crossed()
        elif kind in ("say", "grave", "list") and self.went > (AUTO if self.live else 4.6):
            self.card.get("then", self.road)()

    def bot(self, dt):
        """It makes up its mind after a while. It's easygoing."""
        c, r = self.card, self.rng
        if c["kind"] == "road":
            if self.went > 2.5 and self.have["bullets"] > 20 and self.have["food"] < 320 and r.random() < .03:
                self.hunt()
        elif c["kind"] == "menu":
            goal = c.setdefault("goal", (len(c["rows"]) - 1 if c["rows"][-1] == "Buy things" and self.money > 60 and not c.get("bought") else 0) if c["title"] == "Now what?" else r.choice((0, 1, 1, 2)))
            if self.went > 1.6 + .5 * abs(goal - c["at"]) and c["at"] == goal and self.went > 2.6:
                self.press()
            elif c["at"] != goal and self.went > 1.6 + .5 * c["at"]:
                self.turn("R", 1)
        elif c["kind"] == "count" and self.went > 1.5:
            if self.at and c["name"] == "Food" and c["n"] < 300 and c["n"] + 50 <= self.money / c["price"]:
                self.turn("R", 1)
            else:
                self.press()
        elif c["kind"] == "hunt" and c["beasts"] and self.went - c.get("shot", 0) > .5:
            b = min(c["beasts"], key=lambda b: abs(b["x"] + b["way"] * 25 - 256))
            t = math.hypot(b["x"] - 256, b["y"] - 300) / 430
            want = math.degrees(math.atan2(b["x"] + b["way"] * GAME[b["kind"]][1] * t - 256, 300 - b["y"] + GAME[b["kind"]][2] * .7))
            if abs(want - c["aim"]) > 4 and abs(want) < 78:
                self.turn("R", 1 if want > c["aim"] else -1)
            elif abs(want) < 70:
                c["shot"] = self.went
                self.press()

    # -- the picture

    def draw(self, p):
        p.box(0, 0, W, H, 0., None)
        getattr(self, "_draw_" + self.card["kind"])(p, self.card)
        if self.over is not None:
            t = self.t - self.over
            if t > 1.:
                made = STOPS[self.at][2] == "valley"
                self.game_over(p, "OREGON!" if made else "THE END", 90)

    @staticmethod
    def _rows(p, words, y, size=24, wide=W - 36, x=None, g=1.):
        f = font(size, "Geneva", "bold")
        rows = wrapped(words, f, wide)
        for k, row in enumerate(rows):
            p.say(row, x or 256, y + k * f.line, size, g)
        return len(rows)

    def _country(self, p, going):
        """What goes by."""
        t = self.day_t if going else 0
        far = self.miles + (17 * PACES[self.pace][1] * t / DAY if going and self.lost <= 0 else 0)
        for k in range(20):
            x, y = (k * 137) % W, (k * 37) % 70
            p.box(x, y, x + 1, y + 1, 1., None)
        high = self.miles > 560
        for k in range(-1, 5):                              # hills, or mountains
            x = k * 170 + far * 2.2 % 170
            n = int(far * 2.2 // 170) - k
            h = (64 + n * 37 % 46) if high else (22 + n * 13 % 20)
            if high:
                p.poly([(x - 120, 142), (x, 142 - h), (x + 120, 142)], .25, 1., 2); p.poly([(x - 24, 142 - h * .8), (x, 142 - h), (x + 24, 142 - h * .8), (x + 8, 142 - h * .74), (x - 6, 142 - h * .84)], 1., None)
            else:
                p.cap(x - 130, 142 - h, x + 130, 142 + h, 180, 360, .25, 1., 2)
        p.box(0, 140, W, 202, .4, 1., 2)
        for k in range(14):
            x = (k * 61 + far * 9) % (W + 40) - 20
            y = 150 + (k * 23) % 48
            if self.miles > 1100 and k % 3 == 0:
                p.oval(x - 8, y - 5, x + 8, y + 4, .8, 1., 1)
            else:
                p.line([(x - 4, y - 7), (x, y), (x + 4, y - 8)], 1., 2)
        if self.day.month in (11, 12, 1, 2):
            for k in range(50):
                p.disc((k * 71 + self.t * 40) % W, (k * 43 + self.t * 70) % 200, 2, 1., None)

    def _draw_road(self, p, c, going=None):
        going = self.lost <= 0 if going is None else going
        self._country(p, going)
        for k in range(min(self.have["oxen"], 2)):
            ox(p, 122 + k * 62, 188, self.t + k * .5, going)
        p.line([(140, 168), (250, 172)], .8, 3)
        wagon(p, 290, 190, self.t, going)
        walkers = [(m, w) for m, w in zip(self.party, self.looks) if not m["dead"] and not m["sick"]][:3]
        for k, (m, w) in enumerate(walkers):
            side(p, 376 + k * 42, 192, 62, w, -1, self.t + k * .3 if going else 0., 6)
        self._panel(p)

    def _panel(self, p):
        p.box(0, 202, W, H, 0., None); p.box(0, 202, W, 205, 1., None)
        n = 0 if self.health < 34 else 1 if self.health < 70 else 2 if self.health < 105 else 3
        name, far, _ = STOPS[min(self.at + 1, len(STOPS) - 1)]
        left = max(far - self.miles, 0)
        p.say(f"{self.date()}, 1848", 16, 209, 24, 1., 0); p.say(f"Health: {('good', 'fair', 'poor', 'awful')[n]}", W - 16, 209, 24, 1., 1)
        p.say(f"Food: {self.have['food']:,.0f} lb", 16, 241, 24, 1., 0)
        for k, m in enumerate(self.party):                  # five hats, or not
            x = W - 28 - (4 - k) * 34
            if m["dead"]:
                p.line([(x, 247), (x, 269)], 1., 3); p.line([(x - 7, 254), (x + 7, 254)], 1., 3)
            else:
                p.disc(x, 260, 9, .4 if m["sick"] else 1., 1., 2); p.box(x - 13, 253, x + 13, 256, 1., None); p.box(x - 7, 244, x + 7, 254, .4 if m["sick"] else 1., 1., 1)
        k = (self.miles - STOPS[self.at][1]) / max(far - STOPS[self.at][1], 1)
        size = 36 if font(36, "Geneva", "bold").getlength(f"{name}: {left:.0f} miles") < W - 24 else 24
        p.say(f"{name}: {left:.0f} miles", 256, 272 if size == 36 else 279, size, 1.)
        p.box(16, 320, W - 16, 334, None, 1., 2); p.box(W - 18 - (W - 36) * k, 322, W - 18, 332, 1., None)

    def _draw_say(self, p, c):
        if c["picture"]:
            land(p, c["picture"], self.t)
        else:
            self._draw_road(p, c, False)
        p.box(0, 202, W, H, 0., None); p.box(0, 202, W, 205, 1., None)
        f36, f24 = font(36, "Geneva", "bold"), font(24, "Geneva", "bold")
        big = len(wrapped(c["words"], f36, W - 24)) <= 2
        f = f36 if big else f24
        n = len(wrapped(c["words"], f, W - 24))
        self._rows(p, c["words"], 205 + (134 - n * f.line) / 2, 36 if big else 24, W - 24)

    def _draw_menu(self, p, c):
        n = len(c["rows"])
        if c["picture"]:
            land(p, c["picture"], self.t)
            p.box(0, 0, W, 38, 0., None); p.say(c["title"], 256, 4, 24, 1.); y, step, size = 134, 51, 36
        else:
            p.say(c["title"], 256, 10, 36, 1.); p.box(24, 56, W - 24, 58, 1., None); step = min(272 / n, 54); y, size = 64 + (272 - step * n) / 2, 36 if step > 44 else 24
        for k, row in enumerate(c["rows"]):
            on = k == c["at"]
            p.box(40, y + k * step, W - 40, y + (k + 1) * step - 3, float(on), 1. if on else 0. if not c["picture"] else 1., 2, r=8)
            p.say(row, 256, y + k * step + (step - (49 if size == 36 else 35)) / 2, size, 1. - on)

    def _draw_count(self, p, c):
        p.say(c["name"], 256, 8, 48, 1.); p.box(24, 70, W - 24, 72, 1., None)
        each = f"${c['price']:,.2f}" if c["price"] % 1 else f"${c['price']:,.0f}"
        p.say(f"{each} " + {"yoke": "for two oxen", "pounds": "a pound", "sets": "a set", "boxes": "for 20 bullets", "": "each"}[c["unit"]], 256, 78, 24, 1.)
        q = 5 * math.sin(self.t * 6)
        for s in (-1, 1):
            p.poly([(256 + s * (190 + q), 162), (256 + s * (168 + q), 142), (256 + s * (168 + q), 182)], 1., None)
        p.say(f"{c['n']:,}", 256, 112, 72, 1.); p.say(c["unit"], 256, 204, 24, 1.)
        p.box(24, 246, W - 24, 248, 1., None)
        p.say(f"That\u2019s ${c['n'] * c['price']:,.0f}. You\u2019ll have ${self.money - c['n'] * c['price']:,.0f}.", 256, 256, 24, 1.)
        p.say("Press to buy" if c["n"] else "Press for none", 256, 296, 24, 1.)

    def _draw_list(self, p, c):
        p.say("Supplies", 256, 8, 36, 1.); p.box(24, 54, W - 24, 56, 1., None)
        for k, (a, b) in enumerate(c["rows"]):
            p.say(a, 60, 66 + k * 44, 24, 1., 0); p.say(b, W - 60, 66 + k * 44, 24, 1., 1)

    def _draw_grave(self, p, c):
        self._country(p, False)
        p.box(0, 202, W, H, .4, None)
        for k in range(12):
            x, y = 14 + (k * 97) % 490, 214 + (k * 53) % 118
            p.line([(x - 5, y - 9), (x, y), (x + 5, y - 10)], 1., 2)
        p.box(70, 30, 442, 330, 1., 0., 4, r=120); p.box(70, 190, 442, 330, 1., None); p.line([(71, 180), (71, 330)], 0., 4); p.line([(441, 180), (441, 330)], 0., 4)
        p.say("Here lies", 256, 62, 24, 0.); p.say(c["name"], 256, 92, 48, 0.)
        f = font(36, "Geneva", "bold")
        size = 36 if len(wrapped(c["words"], f, 340)) <= 3 else 24
        self._rows(p, c["words"], 164, size, 344, g=0.)

    def _draw_river(self, p, c):
        land(p, "river", self.t)
        k = min(self.went / 3.6, 1)
        tip = -min(max(k - .55, 0) * 2.4, .5) if c["bad"] else .04 * math.sin(self.t * 4)
        low = max(k - .55, 0) * 70 if c["bad"] else 0
        x = 430 - 330 * k
        y = 176 + 3 * math.sin(self.t * 3) + low
        if c["how"] == 2:
            p.box(x - 130, y - 6, x + 66, y + 10, .7, 1., 2)
        for n in range(min(self.have["oxen"], 1)):
            ox(p, x - 88, y - 2, self.t, c["how"] != 2)
        wagon(p, x, y - 4, self.t, c["how"] == 0, tip)
        if c["how"] != 2:
            p.box(0, 180, W, 202, .2, None)
            for n in range(16):
                a = (n * 37 + self.t * 40) % (W + 20) - 10
                p.line([(a, 186 + n % 3 * 5), (a + 9, 183 + n % 3 * 5), (a + 18, 186 + n % 3 * 5)], 1., 2)
        p.box(0, 202, W, H, 0., None); p.box(0, 202, W, 205, 1., None)
        p.say(c["name"], 256, 222, 36, 1.); p.say("Oh, no..." if c["bad"] and k > .6 else ("Everybody hold on", "It\u2019s a boat now", "Please keep your oxen inside")[c["how"]], 256, 278, 24, 1.)

    def _draw_hunt(self, p, c):
        for k in range(9):
            x, y = 30 + (k * 173) % 460, 90 + (k * 61) % 150
            if k % 2:
                p.box(x - 3, y - 6, x + 3, y + 8, .5, None); p.poly([(x - 18, y - 4), (x, y - 40), (x + 18, y - 4)], .35, 1., 2)
            else:
                p.line([(x - 6, y - 9), (x, y), (x + 6, y - 10)], .8, 2)
        for b in c["beasts"]:
            beast(p, b["kind"], b["x"], b["y"], b["way"], self.t)
        for b, t in c["hit"]:
            if self.t - t < .9:
                p.loud(f"+{GAME[b['kind']][0]}", b["x"], b["y"] - 34 - 24 * (self.t - t), 24, 1., 0.)
        for x, y, _, _ in c["shots"]:
            p.disc(x, y, 4, 1., None)
        a = math.radians(c["aim"])
        p.limb([(256, 300), (256 + 34 * math.sin(a), 300 - 34 * math.cos(a))], 1., 5, 0., 1)
        p.poly([(240, 336), (246, 304), (266, 304), (272, 336)], .6, 1., 2); p.disc(256, 294, 10, 1., 0., 2); p.box(240, 284, 272, 288, 1., None); p.box(247, 275, 265, 286, 1., None)
        for k in range(3, 9):                               # where it's pointing
            p.disc(256 + (34 + k * 16) * math.sin(a), 300 - (34 + k * 16) * math.cos(a), 1.5, 1., None)
        p.box(0, 0, W, 30, 0., None); p.say(f"Bullets: {self.have['bullets']}", 10, 0, 24, 1., 0); p.say(f"{sum(GAME[k][0] for k in c['got']):,} lb", W - 10, 0, 24, 1., 1)
        p.box(196, 10, 316, 22, None, 1., 2); p.box(198, 12, 198 + 116 * max(1 - self.went / HUNT, 0), 20, 1., None)
