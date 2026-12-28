"""Indoors: elevators, offices, brunch, the store, a revolving door, a party, a landlord and a barber."""
import datetime
import functools
import math

import numpy as np
from PIL import Image, ImageChops, ImageDraw

import cryptids
import macui
from minigames import goods
from minigames.kit import Mini, Pen, ease, folk, front, head
from paint import wrapped
from screen import H, W, font


class Elevator(Mini):
    letter, title, goal = "E", "Hold the Door", "Find your floor before she finds you."
    right, push, seconds, after = "Find a button", "Press it", 6.5, 2.
    OPEN, CLOSE = 12, 13

    def setup(self):
        r = self.rng
        self.want = r.randrange(12)
        self.at = (self.want + r.choice((4, 5, 6, 7, 8, 9))) % 14
        self.lit, self.wrong, self.shut = set(), 0, None
        self.who = folk(r, bag=True, skirt=True, hair=r.choice(("curls", "bob", "long", "bun")), beard=False)
        self.takes = r.uniform(4.2, 5.4)
        self.rate = r.uniform(.12, .2)
        self.pushed = -9

    def guests(self):
        return [self.who]

    @staticmethod
    def spot(k):
        return (352 + k % 3 * 54, 254 - k // 3 * 46) if k < 12 else (378 + (k - 12) * 54, 304)

    def turn(self, which, way):
        self.at = (self.at + way) % 14

    def press(self, which):
        self.pushed = self.t
        if self.at < 12:
            self.lit.add(self.at)
            self.wrong += self.at != self.want
        if self.at == self.want:                            # in her face
            self.shut = self.t
            self.finish(max(12.5 - self.t * 2.2 - self.wrong * 2, 1), "All yours!" if not self.wrong else f"Yours, with {self.wrong} stop{'s' * (self.wrong > 1)}")

    def step(self, dt):
        if self.over is None and self.t >= self.takes:
            self.finish(0, "Thanks for holding it!")

    def bot(self):
        if self.t < .5 or not self.every(self.rate):
            return []
        goal = self.want
        if self.at == goal:
            return [("press", "R")]
        return [("turn", "R", 1 if (goal - self.at) % 14 <= 7 else -1)]

    def draw(self, p):
        p.box(0, 0, W, H, .72, None)
        p.poly([(24, 24), (292, 24), (292, 306), (24, 306)], .95)                                                         # the hall
        p.poly([(24, 306), (292, 306), (206, 214), (110, 214)], .7); p.box(110, 60, 206, 214, .85); p.box(136, 104, 180, 214, .5); p.disc(172, 162, 3, 0.); p.line([(24, 24), (110, 60)], 0., 2); p.line([(292, 24), (206, 60)], 0., 2)
        k = min(self.t / self.takes, 1)
        in_ = self.over is not None and self.shut is None
        h = 74 + 226 * k ** 1.7
        x, y = 158 + 14 * math.sin(self.t * 5) * k, 222 + 104 * k ** 1.7
        shut = min((self.t - self.shut) / .13, 1) ** 2 if self.shut is not None else 0
        jolt = 5 * math.sin(self.t * 70) * max(1 - (self.t - self.shut - .13) / .4, 0) if shut == 1 else 0
        u = h / 100

        def bags(P, bob):
            for s in (-1, 1):
                for n in range(2):
                    bx, by = P(s * (24 + n * 9), 46 + bob - n * 4)
                    p.poly([(bx - 10 * u, by), (bx + 10 * u, by), (bx + 12 * u, by + 28 * u), (bx - 12 * u, by + 28 * u)], (1., .6)[n]); p.arc(bx, by, 5 * u, 180, 360, 0., 2)
        front(p, x, y, h, self.who, None if in_ else self.t * 1.7, ((-24, 46), (24, 46)), "glad" if in_ else "shout", 0, 0, bags)
        for s in (0, 1):
            q = 134 * shut + (jolt if s else -jolt)
            p.box(*(24, 24, 24 + q, 306) if s == 0 else (292 - q, 24, 292, 306), .85, 0., 3)
        p.box(0, 0, 24, H, .55); p.box(292, 0, 320, H, .55); p.box(0, 0, 320, 24, .55); p.box(24, 306, 292, H, .35)
        if self.over is None and self.t > .4:
            p.bubble("Hold it!" if k < .5 else "HOLD IT!!", 90, 28, (x - 6, y - h * .97), 24 if k < .5 else 36, 250)
        elif shut == 1 and self.t - self.shut < .8:
            p.loud("SLAM!", 158 + jolt, 120, 72, 1., 0., 6)
        elif shut == 1:
            p.bubble("I saw that!", 158, 60, (158, 200), 24)
        # the panel
        p.box(324, 10, 508, H - 6, .9, 0., 3, r=10); p.box(340, 20, 492, 84, 0., 0., 3, r=5)
        p.say("GO TO", 376, 40, 18, 1.); p.say(self.want + 1, 452, 24, 48, 1.)
        for n in range(14):
            x, y = self.spot(n)
            on = n in self.lit or n == self.at and self.t - self.pushed < .15
            p.disc(x, y, 20, 0. if on else 1., 0., 3)
            if n < 12:
                p.say(n + 1, x + 1, y - 14, 24, 1. if on else 0.)
            else:
                for s in (-1, 1):
                    a, b = (4, 13) if n == self.OPEN else (13, 4)
                    p.poly([(x + s * b, y), (x + s * a, y - 8), (x + s * a, y + 8)], 1. if on else 0., None)
        x, y = self.spot(self.at)
        down = 5 if self.t - self.pushed < .15 else 0
        q = Pen.g
        p.cairo("p", x - 2 + 7 - down, y + 32 - down, 2, False, 1)


MAIL = ("Love the idea, let\u2019s follow up next week.", "Can you review the attached presentation and make the periods square instead of round? Thanks!", "With regards to your previous correspondence, we will review it and provide a response.",
        "Circling back on this.", "Per my last memo, please see my last memo.", "Let\u2019s take this offline, and then put it back on.", "Just bubbling this up to the top of your in-box.", "Thanks for your patience while we align on alignment.",
        "Great meeting! What was it about?", "Adding Doug, who can add someone else.", "Please advise.", "Let\u2019s not boil the ocean. A small lake is fine.", "I don\u2019t have the bandwidth to say what bandwidth is.", "We need to be more proactive about reacting.",
        "Looping in Legal. Hi, Legal.", "Can we push the 3:00 to never?", "Quick question, in nine parts, below.", "Moving forward, let\u2019s move forward.", "I hear you. I\u2019d like Finance to hear you.", "Happy Friday! It\u2019s about your parking space.",
        "Let\u2019s put a pin in it, and then find the pin.", "Attached is the attachment.", "Sorry, NOW it\u2019s attached.", "Do you have five minutes for an hour?", "The deck needs more synergy, and a cat.", "Who has the good stapler?", "Noted. Noted again.")


STICKY = ("TGIF", "Hang in there!", "Did you order food?", "Who took my yogurt?", "Doug called", "Doug called again", "Call Doug back", "Back in 5", "Back in 5 weeks", "Not my job", "Is it Friday?", "It\u2019s only Tuesday", "Smile!", "Don\u2019t reply all",
          "Rent is due", "Buy milk", "Call Mom", "Mom called. Call Mom", "Bigfoot called", "Password: PASSWORD", "Lunch?", "Lunch at 11:15", "No cake left", "Cake in 9B", "Free bagels", "The bagels are gone", "Ask Pam", "Pam knows", "Out sick (beach)", "Save your work!",
          "Fix this", "Fixed it", "Do not touch", "This is Doug\u2019s Mac", "I quit", "Never mind", "Look busy", "He\u2019s behind you", "Water the plant", "Sorry about the plant", "Meeting about meetings", "Live, laugh, lunch", "Printer is mad", "It\u2019s on floor 9", "Turn me over", "$5 for Jan\u2019s gift")
SEASON = {1: ("Happy New Year", "It\u2019s 1988 now"), 2: ("Be my Valentine", "28 days. Hurry"), 3: ("Clocks go ahead", "Go Mets"), 4: ("April Fool!", "Taxes!!!"), 5: ("Happy May Day", "Wear shorts?"), 6: ("Summer Fridays!", "Too nice out"), 7: ("Happy 4th", "AC is broken"),
          8: ("Everybody\u2019s away", "AC works. Too well"), 9: ("Back to school", "Not summer"), 10: ("Boo!", "Candy in 9B"), 11: ("Gobble gobble", "Bring a pie"), 12: ("Merry Xmas", "Happy New Year", "Secret Santa: Doug", "Party in 9B", "Happy Month 12!", "Happy Week 52!")}


def stickies(day):
    """What can be on the Post-it that day. The month and the week are always somebody's idea of a holiday (Andy, December 27, 2026)."""
    return (f"Happy Month {day.month}", f"Happy Week {day.isocalendar()[1]}", *SEASON[day.month], *STICKY)


def sticky_rows(text):
    """The words on it, as big as they fit: (size, rows)."""
    for size, most in ((24, 3), (18, 4)):
        f = font(size, "Geneva", "bold")
        rows = wrapped(text.upper(), f, 140)
        if len(rows) <= most and max(f.getlength(r) for r in rows) <= 144:
            break
    return size, rows


class Office(Mini):
    letter, title, goal = "L", "Office Job", "Write it. Send it. Write another one."
    right, push, seconds, after = "Type", "Send", 7., 1.6

    def setup(self):
        self.todo = self.rng.sample(MAIL, 14)
        today = stickies(datetime.date.today())
        self.sticky = self.rng.choice(today[:len(today) - len(STICKY)] if self.rng.random() < .4 else STICKY)               # the ones for today come up more
        self.n, self.sent, self.went, self.beep = 0, 0, -9, -9
        self.rate = self.rng.uniform(.1, .15)
        self.wait = 0
        self.to = self.rng.sample(("Everyone", "Doug", "The 9th Floor", "Legal", "All Vice Presidents", "Doug\u2019s Boss", "Accounting", "Pam", "Not Doug"), 9)

    @property
    def words(self):
        return self.todo[self.sent].split()

    def turn(self, which, way):
        if way > 0:
            self.n = min(self.n + 2, len(self.words))

    def press(self, which):
        if self.n >= len(self.words):
            self.sent, self.n, self.went = self.sent + 1, 0, self.t
        else:
            self.beep = self.t

    def time_up(self):
        self.finish(self.sent * 1.3, f"{self.sent} sent!" if self.sent > 1 else "One sent" if self.sent else "You\u2019re promoted")

    def bot(self):
        if self.t < .3 or not self.every(self.rate):
            return []
        if self.n >= len(self.words):
            self.wait += 1
            if self.wait > 2:
                self.wait = 0
                return [("press", "R")]
            return []
        return [("turn", "R", 1)]

    def draw(self, p):
        done = self.n >= len(self.words)
        p.box(0, 0, W, H, .5, None); p.box(0, 0, W, 34, 1.)
        for n, m in enumerate(("File", "Edit", "Blame", "Meet")):
            p.say(m, 60 + n * 78, 14, 12, 0., 0, "Chicago", "")
        x0, y0, x1, y1 = 16, 44, 494, 324
        p.box(x0 + 3, y0 + 3, x1 + 3, y1 + 3, 0.); p.box(x0, y0, x1, y1, 1.)
        for k in range(6):
            p.line([(x0 + 4, y0 + 5 + k * 2), (x1 - 4, y0 + 5 + k * 2)], 0., 1)
        p.box(x0 + 188, y0 + 3, x1 - 188, y0 + 18, 1., None); p.say("Memo", 256, y0 + 3, 12, 0., .5, "Chicago", ""); p.line([(x0, y0 + 20), (x1, y0 + 20)], 0., 1)
        to = {1: f"{cryptids.NAMES[self.visitor]}, 4th Floor"}.get(self.sent) if self.visitor else None
        p.say(f"To: {to or self.to[self.sent % 9]}", x0 + 14, y0 + 26, 24, 0., 0); p.line([(x0, y0 + 58), (x1, y0 + 58)], 0., 2)
        text = " ".join(self.words[:self.n])
        f = font(24, "Geneva", "bold")
        rows = wrapped(text, f, x1 - x0 - 30) if text else [""]
        for k, row in enumerate(rows):
            wide = p.say(row, x0 + 14, y0 + 68 + k * 32, 24, 0., 0)
        if self.t % .6 < .3 and not done:
            p.box(x0 + 18 + wide, y0 + 70 + (len(rows) - 1) * 32, x0 + 21 + wide, y0 + 96 + (len(rows) - 1) * 32, 0., None)
        bx, by = 400, 292
        flash = done and self.t % .4 < .2 or self.t - self.went < .12
        p.box(bx - 74, by - 24, bx + 74, by + 20, 0. if flash else 1., 0., 3 if done else 1, r=10); p.say("Send", bx, by - 17, 24, 1. if flash else 0. if done else .6, .5, "Chicago", "")
        p.box(24, 272, 156, 314, 0., 0., 2, r=4); p.say(f"SENT: {self.sent}", 90, 278, 24, 1.)
        self._sticky(p)
        k = (self.t - self.went) / .6
        if 0 <= k < 1:                                      # off it goes
            p.cairo("S", bx + 130 * k, by - 40 - 260 * k * k, 3)
        if self.t - self.beep < .7:
            p.bubble("Finish it first!", 256, 200, None, 24)


    def _sticky(self, p):
        """A Post-it on the bottom of the monitor. It flutters whenever something goes out."""
        size, rows = sticky_rows(self.sticky)
        x, y, wide, step = 165, 232, 152, {24: 31, 18: 24}[size]
        k = self.t - self.went
        lift = 11 * math.exp(-k * 3) * abs(math.sin(k * 11)) if k < 2 else 0
        p.poly([(x + 5, y + 5), (x + wide + 5, y + 5), (x + wide + 5, H), (x + 5, H)], 0., None)
        p.poly([(x, y), (x + wide, y), (x + wide, 318 - lift), (x + wide - 22, 338 - lift), (x, 338 - lift / 2)], .93, 0., 2)
        p.poly([(x + wide, 318 - lift), (x + wide - 22, 338 - lift), (x + wide - 17, 316 - lift)], .6, 0., 2)                # the corner that never stays down
        top = y + (106 - step * len(rows)) / 2 - 4
        for n, row in enumerate(rows):
            p.say(row, x + wide / 2, top + n * step, size, 0.)


MENU = ("Eggs, how you like", "Eggs, how WE like", "Toast (one)", "Toast, for the table", "Avocado, a feeling of", "Mimosas, bottomless", "Mimosas, the bottom", "Water, still", "Water, moving", "Foam", "Bread, for the smell", "The chair", "Butter, sung to", "Jam session", "Hash brown (the)", "Coffee, by itself", "Napkin, cloth", "Sharing fee", "Not sharing fee", "Sunlight")


class Brunch(Mini):
    letter, title, goal = "M", "Brunch Tip", "Leave the whole amount: the bill, and the tip that it suggests."
    right, push, seconds, after = "More or less", "Leave it", 8., 2.6

    def setup(self):
        r = self.rng
        self.items = [(w, r.choice((18, 22, 29, 34, 41, 48, 56, 75, 90, 120, 145))) for w in r.sample(MENU, r.choice((4, 5, 5)))]
        while sum(c for _, c in self.items) < 200:
            k = r.randrange(len(self.items))
            self.items[k] = self.items[k][0], self.items[k][1] + 60
        self.sum = sum(c for _, c in self.items)
        self.pct = r.randrange(25, 86, 5)
        self.right_ = self.sum * (1 + self.pct / 100)       # everything
        self.step_ = 20 if self.sum > 330 else 10
        self.left = self.sum // self.step_ * self.step_     # what's on the table: about the bill, to begin with
        self.aim = self.sum + (self.right_ - self.sum) * max(r.gauss(1, .11), .1)
        self.rate = r.uniform(.06, .1)

    def turn(self, which, way):
        self.left = max(self.left + way * self.step_, 0)

    def press(self, which):
        off = abs(self.left - self.right_)
        close = off <= self.step_ / 2 + .01
        self.finish(10 if close else max(9.4 - off / (self.right_ - self.sum) * 14, 0), "Exactly right!" if close else "That isn\u2019t even the bill!" if self.left < self.sum - self.step_ else f"${round(off)} too {'much' if self.left > self.right_ else 'little'}")

    def time_up(self):
        self.press("R")

    def bot(self):
        if self.t < 1. or not self.every(self.rate):
            return []
        return [("turn", "R", 1)] if self.aim - self.left > self.step_ / 2 else [("press", "R")] if self.t > 1.6 else []

    def draw(self, p):
        p.box(0, 0, W, H, .8, None)
        for x in range(0, W, 48):                           # a tablecloth
            for y in range(0, H, 48):
                if (x + y) // 48 % 2:
                    p.box(x, y, x + 47, y + 47, .95, None)
        k = ease(self.t / .35)
        x0, y0 = 18, 22 + (1 - k) * 330
        p.box(x0 + 5, y0 + 5, x0 + 285, H + 9, .2, None); p.box(x0, y0, x0 + 280, H + 9, 1.)
        p.say("YOLK", x0 + 140, y0 + 2, 36, 0., .5, "New York"); p.line([(x0 + 12, y0 + 46), (x0 + 268, y0 + 46)], 0., 2)
        for n, (what, cost) in enumerate(self.items):
            y = y0 + 52 + n * 24
            what = f"{cryptids.NAMES[self.visitor]}\u2019s half" if self.visitor and n == 1 else what
            p.say(what, x0 + 12, y, 14, 0., 0); p.say(cost, x0 + 268, y - 1, 18, 0., 1)
        y = y0 + 58 + len(self.items) * 24
        p.line([(x0 + 12, y), (x0 + 268, y)], 0., 2); p.say("SUBTOTAL", x0 + 12, y + 4, 24, 0., 0); p.say(f"${self.sum}", x0 + 268, y + 4, 24, 0., 1)
        p.box(x0 + 8, y + 40, x0 + 272, y + 108, 0., 0., 2, r=6); p.say("SUGGESTED TIP", x0 + 140, y + 42, 18, 1.); p.say(f"{self.pct}%", x0 + 140, y + 63, 36, 1.)
        p.oval(330, 20, 480, 128, 1., 0., 3); p.oval(350, 34, 460, 114, 1., 0., 1); p.cairo("`", 392, 74, 2); p.cairo("(", 436, 88, 2)
        p.box(318, 146, 498, 250, 1., 0., 4, r=8); p.say("YOU LEAVE", 408, 152, 18, 0.); p.say(f"${self.left}", 408, 170, 48, 0.)
        if self.over is not None:
            p.say(f"It was ${round(self.right_)}", 408, 224, 18, 0.) if self.t % .5 < .4 or self.t - self.over > .8 else None
        n = min(self.left // 80, 9)
        for q in range(int(n)):                             # the money
            y = 322 - q * 7
            p.poly([(334 + q % 2 * 5, y), (346 + q % 2 * 5, y - 20), (478 + q % 2 * 5, y - 20), (466 + q % 2 * 5, y)], .85, 0., 2)
        if n:
            p.oval(388, 322 - (n - 1) * 7 - 16, 424, 322 - (n - 1) * 7 - 4, 1.)


class SelfScan(Mini):
    letter, title, goal = "S", "Self Scan", "Slide it across the glass. Not too fast. Not too slow."
    right, seconds, after = "Move your hand", 10., 1.6
    A, B, FROM, TO, STEP = 66, 440, 196, 308, 24

    def setup(self):
        self.pile = self.rng.sample(goods.GOODS, 14)
        self.n, self.x, self.to = 0, float(self.A), float(self.A)
        self.in_, self.back, self.good = None, None, None
        self.scans, self.flash, self.word = [], -9, ("", -9)
        self.rate = self.rng.uniform(.06, .085)

    def turn(self, which, way):
        if self.back is None:
            self.to = max(min(self.to + way * self.STEP, self.B), self.A)

    def step(self, dt):
        was = self.x
        if self.back is not None:
            k = (self.t - self.back) / .32
            self.x = self.to = self.B + (self.A - self.B) * ease(k)
            if k >= 1:
                self.back, self.n, self.good, self.in_ = None, self.n + 1, None, None
            return
        self.x += (self.to - self.x) * min(dt * 16, 1)
        if was < self.FROM <= self.x:
            self.in_ = self.t
        elif self.x < self.FROM:
            self.in_ = None
        if was < self.TO <= self.x and self.in_ is not None and self.good is None and self.over is None:
            took = self.t - self.in_
            self.good = .2 <= took <= .8
            if self.good:
                self.flash = self.t
                self.scans.append(self.pile[self.n % 14])
            else:
                self.word = "Too fast!" if took < .2 else "Too slow!", self.t
        if self.x > self.B - 8:
            self.back = self.t

    def time_up(self):
        self.finish(len(self.scans) * 1.7, f"{len(self.scans)} scanned!" if len(self.scans) != 1 else "One scanned")

    def bot(self):
        if self.back is not None or self.t < .3:
            return []
        rate = self.rate if self.x < self.FROM - 30 or self.x > self.TO else self.rate * (.75 if self.n % 5 == 3 else 1.3)
        return [("turn", "R", 2 if self.n % 5 == 3 and self.x > 150 else 1)] if self.every(rate) else []

    def draw(self, p):
        p.box(0, 0, W, H, .9, None); p.box(0, 214, W, H, .75, 0., 3)
        p.box(136, 214, 372, H, .35, 0., 3); p.poly([(self.FROM - 34, 288), (self.TO + 34, 288), (self.TO + 16, 226), (self.FROM - 16, 226)], .1, 0., 3)
        c, lit = 252, self.t - self.flash < .25
        for k in range(-3, 4):
            p.line([(c + k * 14, 230), (c + k * 22, 284)], 1. if lit or (k + int(self.t * 12)) % 3 == 0 else .4, 2)
        p.line([(c - 60, 256 + 14 * math.sin(self.t * 9)), (c + 60, 256 - 14 * math.sin(self.t * 9))], 1., 3)
        p.box(164, 16, 340, 100, 0., 0., 3, r=6)            # what it says
        if lit or self.scans and self.t - self.flash < 1:
            what = self.scans[-1]
            p.say(what[0], 252, 24, 18, 1.); p.say(what[2], 252, 52, 36 if len(what[2]) < 9 else 24, 1.)
        elif self.t - self.word[1] < 1:
            p.say(self.word[0], 252, 26, 24, 1.); p.say("Please wait for", 252, 58, 14, 1.); p.say("assistance", 252, 74, 14, 1.)
        else:
            p.say("Welcome.", 252, 26, 24, 1.); p.say("Do our job.", 252, 58, 24, 1.)
        for k in range(min(4, 13 - self.n), 0, -1):         # what's left to do
            goods.good(p, self.pile[(self.n + k) % 14][1], (30, 98, 40, 104)[k % 4], (310, 306, 268, 262)[k % 4])
        p.poly([(396, 224), (500, 224), (494, 336), (402, 336)], .85, 0., 3)
        for s in (-22, 22):
            p.arc(448 + s, 224, 13, 180, 360, 0., 4)
        p.say("THANK", 448, 244, 18, 0.); p.say("YOU", 448, 266, 24, 0.); p.say("THANK YOU", 448, 300, 14, 0.)
        x, y = self.x, 196 + 6 * math.sin(self.x / 30)
        if self.back is None and self.over is None or self.over is not None and self.back is None:
            goods.good(p, self.pile[self.n % 14][1], x, y)
        p.limb([(x + 36, -20), (x + 20, y - 66)], .4, 30, by=3); p.disc(x + 14, y - 52, 18, .9, 0., 3)
        for k in (-1, 0, 1):
            p.limb([(x + 12 + k * 10, y - 46), (x + 7 + k * 13, y - 26)], .9, 7)
        # the receipt
        p.box(388, 14, 504, 26 + 23 * max(len(self.scans[-5:]), 1), 1.); p.box(382, 12, 510, 20, .2)
        for k, w in enumerate(self.scans[-5:]):
            p.say(w[2], 496, 22 + k * 23, 18, 0., 1)
        if lit:
            p.loud("BEEP", 252, 150, 36, 1.)


class Revolving(Mini):
    letter, title, goal = "Q", "Revolving Door", "Push yourself around, and get out in the lobby."
    right, push, seconds, after = "Push", "Step out", 7., 1.7
    X, Y, R = 236, 178, 128

    def setup(self):
        r = self.rng
        self.a, self.v = 180., 0.                           # where our part of it is, in degrees. 0 is the lobby
        self.others = [(q, r.choice((0., .3, .6, .9)), r.random() < .3) for q in (90, 180, 270) if r.random() < .7]
        self.out, self.rounds = None, 0
        self.aim, self.push_ = r.gauss(0, 13), r.uniform(150, 215)
        self.lobby = [(r.uniform(420, 496), r.uniform(50, 310), r.choice((.2, .5, .8)), r.random() * 6) for _ in range(5)]

    def turn(self, which, way):
        self.v = max(min(self.v + way * 24, 420), -200)

    def _off(self):
        return (self.a + 180) % 360 - 180

    def press(self, which):
        off = self._off()
        if abs(off) < 48:
            self.out = self.t, off
            fast = max(abs(self.v) - 230, 0)
            self.finish(max(11 - abs(off) / 7 - max(self.t - 2.2, 0) * 1.2 - fast / 40, 1), "Smooth!" if abs(off) < 14 and not fast else "You\u2019re in!" if not fast else "Whoa!")
        else:
            self.v *= .2                                    # into the glass
            self.bump = self.t

    def step(self, dt):
        self.a += self.v * dt
        self.v *= 1 - min(dt * 1.1, 1)

    def time_up(self):
        self.finish(0, "Still in there")

    def bot(self):
        if self.t < .3:
            return []
        off = self._off()
        if abs(off - self.aim) < 9 and self.t > .8:
            return [("press", "R")]
        return [("turn", "R", 1)] if self.v < self.push_ and self.every(.07) else []

    @staticmethod
    def person(p, x, y, a, top, hat, dizzy=0., hair=0.):
        c, z = math.cos(a), math.sin(a)
        R = lambda f, l: (x + f * c - l * z, y + f * z + l * c)
        p.limb([R(4, -17), R(17, -11)], top, 8); p.limb([R(4, 17), R(17, 11)], top, 8)
        p.oval(x - 15 - 6 * abs(z), y - 15 - 6 * abs(c), x + 15 + 6 * abs(z), y + 15 + 6 * abs(c), top, 0., 3)
        p.disc(x, y, 12, hair, 0., 2)
        if hat:
            p.disc(x, y, 16, .7, 0., 2); p.disc(x, y, 9, .7, 0., 2)
        if dizzy > 1:
            for k in range(3):
                q = dizzy * 5 + k * 2.1
                p.cairo("8", x + 26 * math.cos(q), y + 26 * math.sin(q), 1)

    def draw(self, p):
        X, Y, R = self.X, self.Y, self.R
        p.box(0, 0, W, H, .6, None)
        for x in range(0, X, 54):
            for y in range(0, H, 54):
                p.box(x, y, x + 53, y + 53, .82, .5, 1)
        p.box(X, 0, W, H, 1., None)
        for x in range(X, W, 48):                           # marble, on the lobby's side
            for y in range(0, H, 48):
                if (x // 48 + y // 48) % 2:
                    p.box(x, y, x + 47, y + 47, .8, None)
        p.box(X - 16, 0, X + 16, H, .3, 0., 3)
        p.disc(X, Y, R + 12, .3, 0., 3); p.disc(X, Y, R, .97, 0., 2)
        for a, b in ((-46, 46), (134, 226)):                # where you go in, and come out
            p.d.pieslice((X - R - 16, Y - R - 16, X + R + 16, Y + R + 16), a, b, int(.97 * 255))
        p.disc(X, Y, R - 1, .97, None)
        for k in range(4):
            q = math.radians(self.a + 45 + k * 90)
            p.limb([(X, Y), (X + (R - 4) * math.cos(q), Y + (R - 4) * math.sin(q))], .8, 5)
        p.disc(X, Y, 11, .2)
        fast = self.v / 200
        for q, top, hat in self.others:
            b = math.radians(self.a + q)
            self.person(p, X + 82 * math.cos(b), Y + 82 * math.sin(b), b + 1.57, top, hat, self.t if fast > 1.1 else 0, .5)
        for x, y, g, ph in self.lobby:
            self.person(p, x + 6 * math.sin(self.t + ph), y + 6 * math.cos(self.t * .8 + ph), ph + self.t * .3, g, False)
        b = math.radians(self.a)
        x, y, face = X + 82 * math.cos(b), Y + 82 * math.sin(b), b + 1.57
        if self.out:
            q = math.radians(self.out[1])
            k = ease((self.t - self.out[0]) / .8)
            x, y, face = X + (82 + 110 * k) * math.cos(q * (1 - k * .5)), Y + 82 * math.sin(q), q * (1 - k)
        self.person(p, x, y, face, 1., False, self.t if self.v > 260 else 0, 0.)
        if self.over is None:
            p.poly([(x - 12, y - 52), (x + 12, y - 52), (x, y - 32)], 0., 1., 2)
        p.loud("STREET", 52, 18, 18, 1.); p.loud("LOBBY", 452, 18, 18, 1.)


# What they say, and what you could: the first is what a New Yorker would, the second will do, and the third won't
CHAT = (("So, what do you do?", "Too much. You?", "I\u2019m in computers", "I have a list with me"), ("What\u2019s your rent?", "Don\u2019t. I\u2019ll cry.", "$600. It\u2019s a closet", "I own, actually"), ("How did you get here?", "Don\u2019t get me started", "The F, then the bus", "I drove"),
        ("Do you know Karen?", "THE Karen?", "From work?", "I am Karen"), ("Seen any good plays?", "I walked out of one", "Cats. Again.", "I like the TV"), ("Where are you from?", "Originally?", "Queens", "A happy place"), ("Isn\u2019t this dip great?", "Zabar\u2019s. I looked.", "What\u2019s in it?", "I dropped a tooth"),
        ("We\u2019re moving upstate", "You\u2019ll be back", "Oh, how nice", "Can I have your bed?"), ("I ran the Marathon", "I was stuck behind it", "Wow. Why?", "Prove it"), ("My kid\u2019s in pre-K", "How did you get IN?", "They grow so fast", "What for?"), ("Do you like jazz?", "I like leaving at ten", "Sure, some", "I brought my flute"),
        ("I\u2019m writing a novel", "Isn\u2019t everybody", "What about?", "I\u2019ll wait here"), ("Best pizza?", "The one that closed", "John\u2019s", "Chicago"), ("I just love your loft", "It\u2019s not legal", "Thanks!", "It\u2019s for rent"),
        ("I\u2019m near Myrtle", "Popeyes, Dunkin, or Checkers?", "East Williamsburg, nice", "I got bedbugs at Broadway Organics there"),
        ("The subway was awful!", "Ugh! When isn\u2019t it!", "I took an Uber", "My bad"),
        ("What high school did you go to?", "Rikers, mostly", "Brooklyn Tech", "Central Islip!" ),
        ("Do you have a car?","$500 for a garage?","Do I look poor?","Define \u2019have\u2019"))


class Cocktail(Mini):
    letter, title, goal = "W", "Cocktail Party", "Somebody\u2019s talking to you. Say something."
    right, push, seconds, after = "Think", "Say it", 13., 1.5
    MANY = 2

    def setup(self):
        r = self.rng
        self.asks = r.sample(CHAT, self.MANY)
        self.order = [r.sample((0, 1, 2), 3) for _ in self.asks]
        self.them = [folk(r, shades=False, bag=False, top=r.choice((0., .2, "stripes", .7))) for _ in self.asks]
        self.back = [folk(r) for _ in range(5)]
        self.n, self.at, self.said, self.got = 0, 1, None, []
        self.think = r.uniform(1.2, 2.)
        self.picks = [r.choice((0, 0, 0, 1, 1, 2)) for _ in self.asks]
        self.since = 0.

    def guests(self):
        return self.back

    @staticmethod
    def size(answer):
        """A long one is smaller, so that it fits."""
        return next((s for s in (24, 18) if font(s, "Geneva", "bold").getlength(answer) <= W - 72), 12)

    def turn(self, which, way):
        if self.said is None:
            self.at = min(max(self.at + way, 0), 2)

    def press(self, which):
        if self.said is None:
            self.said = self.t
            self.got.append(self.order[self.n][self.at])

    def step(self, dt):
        if self.said is not None and self.t - self.said > 1.1 and self.over is None:
            if self.n + 1 == self.MANY:
                self.time_up()
            else:
                self.n, self.said, self.at, self.since = self.n + 1, None, 1, self.t

    def time_up(self):
        score = sum((5, 3, 0)[g] for g in self.got)
        self.finish(score, "They love you!" if score > 8 else "Not bad" if score > 4 else "More dip?")

    def bot(self):
        if self.said is not None or self.t - self.since < self.think or not self.every(.3):
            return []
        want = self.order[self.n].index(self.picks[self.n])
        return [("press", "R")] if self.at == want else [("turn", "R", 1 if want > self.at else -1)]

    def draw(self, p):
        p.box(0, 0, W, H, .8, None)
        for x in range(0, W, 26):
            p.line([(x, 0), (x, 200)], .65, 2)
        p.box(330, 26, 470, 118, .1, 0., 4); _skyline(p, 334, 30, 466, 114)
        for k, w in enumerate(self.back):
            front(p, 210 + k * 64, 262, 150, w, None, ((-18, 46), (15, 72)), ("glad", "ok", "shout")[(k + int(self.t * 1.3)) % 3], math.sin(self.t + k))
        ask = self.asks[self.n]
        got = self.got[self.n] if self.said is not None else None
        w = self.them[self.n]
        mood = "ok" if got is None and self.t % 1 < .5 else "shout" if got is None else ("glad", "ok", "wow")[got]
        x = 92
        top = 1. if isinstance(w["top"], str) else w["top"]
        p.poly([(x - 66, 226), (x - 44, 168), (x + 44, 168), (x + 66, 226)], top, 0., 3); p.box(x - 14, 150, x + 14, 176, w["skin"], None)
        head(p, x, 116, 47, w, mood, .5, .05 * math.sin(self.t * 3))
        p.limb([(x + 56, 230), (x + 78, 196)], top, 16); p.poly([(x + 62, 152), (x + 102, 152), (x + 82, 178)], 1., 0., 3); p.line([(x + 82, 178), (x + 82, 206)], 0., 3); p.disc(x + 80, 196, 10, w["skin"]); p.disc(x + 86, 158, 4, .3)
        p.bubble(ask[0] if got is None else ("Ha! You\u2019re my favorite", "Oh, uh-huh", "I need a drink")[got], 336, 20, (150, 112), 24 if got is None else 24, 330)
        p.box(0, 222, W, H, 1., 0., 3)
        for k, which in enumerate(self.order[self.n]):
            on = k == self.at
            y = 226 + k * 38
            if on:
                p.box(6, y, W - 7, y + 36, 0., None, r=6)
            size = self.size(ask[1 + which])
            p.say(ask[1 + which], 60, y + 2 + (24 - size) // 2, size, 1. if on else 0., 0)
            if on:
                p.cairo("p", 30, y + 18, 1)


def _skyline(p, x0, y0, x1, y1):
    for k in range(9):
        x = x0 + k * (x1 - x0) / 9
        h = (30, 52, 38, 70, 44, 60, 34, 56, 40)[k]
        p.box(x, y1 - h, x + 13, y1, .3, None)
        for y in range(int(y1 - h + 5), int(y1 - 3), 8):
            p.box(x + 3 + (y // 8 + k) % 2 * 5, y, x + 5 + (y // 8 + k) % 2 * 5, y + 3, 1., None)


# -- cutting and painting ------------------------------------------------------------------------


class Rolls:
    """Something that both knobs push around, and what it's been over."""
    WIDE = H, W

    def begins(self, x, y, step, box):
        self.x, self.y, self.go, self.edge = float(x), float(y), step, box
        self.to = [float(x), float(y)]
        self.been = Image.new("L", (W, H), 0)
        self.pen = ImageDraw.Draw(self.been)

    def turn(self, which, way):
        k = 0 if which == "L" else 1
        self.to[k] = min(max(self.to[k] + way * self.go, self.edge[k]), self.edge[k + 2])

    def stroke(self, dt):
        for _ in range(3):                                  # in small pieces, so there aren't any gaps
            self.x += (self.to[0] - self.x) * min(dt * 6, .34)
            self.y += (self.to[1] - self.y) * min(dt * 6, .34)
            self.mark()


THINGS = "switch", "outlet", "painting", "window", "bug", "door", "sconce", "thermostat", "cat", "pipe", "calendar", "phone", "mirror", "vent", "clock"


class Landlord(Rolls, Mini):
    letter, title, goal = "R", "Landlord Special", "Paint the wall. And whatever\u2019s on it."
    left, right, seconds, after = "Left and right", "Up and down", 5., 2.2

    def setup(self):
        r = self.rng
        self.begins(46, 290, 30, (42, 18, W - 42, H - 40))
        spots = [(x, y) for y in (84, 206) for x in (64, 160, 256, 352, 448)]
        kinds = r.sample(THINGS, len(spots))
        if "door" not in kinds:
            kinds[7] = "door"
        self.things = [(k, x + r.randrange(-9, 10), y + r.randrange(-8, 9)) for k, (x, y) in zip(kinds, spots)]
        a, b = Pen(.62), Pen(1.)
        for k, x, y in sorted(self.things, key=lambda t: t[0] == "door", reverse=True):
            _fixture(a, k, x, y, False); _fixture(b, k, x, y, True)
        a.box(0, 316, W, H, .45, 0., 3); b.box(0, 316, W, H, 1., .6, 2)
        self.before, self.after_ = a.im, b.im
        self.path, self.rate, self.stood = 0, r.uniform(.05, .085), False

    def mark(self):
        self.pen.rectangle((self.x - 40, self.y - 17, self.x + 40, self.y + 17), 255)

    def step(self, dt):
        self.stroke(dt)

    def time_up(self):
        pct = np.asarray(self.been).mean() / 255 * 100
        covered = sum(self.been.getpixel((int(min(max(x, 0), W - 1)), int(y))) > 0 for _, x, y in self.things)
        self.finish(pct / 7.6, f"{pct:.0f}% white!" if covered < 6 else f"{covered} things painted over!")

    def bot(self):
        """Up, and over a little, and down."""
        if not self.every(self.rate):
            return []
        over = self.path % 2 == 0
        goal = self.edge[1] if over else self.edge[3]
        if abs(self.to[1] - goal) > 1:
            return [("turn", "R", -1 if over else 1)]
        self.path += 1
        return [("turn", "L", 1)] * 3 if self.to[0] < self.edge[2] else []

    def draw(self, p):
        if self.visitor and not self.stood:                 # against the wall, hoping not to be noticed
            self.stood = True
            x = 300 if abs(next(x for k, x, _ in self.things if k == "door") - 300) > 90 else 112
            q = Pen(im=self.before), Pen(im=self.after_)
            q[0].cryptid(self.visitor, x, 316, 170); q[1].im.paste(Image.composite(q[1].im, Image.new("L", (W, H), 150), _lump(self.visitor, x)))
        p.im.paste(Image.composite(self.after_, self.before, self.been))
        x, y = self.x, self.y
        for k in range(4):                                  # it's still wet
            q = (self.t * 40 + k * 23) % 30
            p.box(x - 32 + k * 19, y + 14, x - 29 + k * 19, y + 16 + q, 1., .7, 1)
        p.line([(x + 40, y), (x + 54, y), (x + 54, y + 34), (x, y + 42), (x, y + 62)], 0., 9); p.line([(x + 40, y), (x + 54, y), (x + 54, y + 34), (x, y + 42), (x, y + 62)], .7, 4)
        p.box(x - 9, y + 58, x + 9, y + 128, .35, 0., 3, r=8); p.line([(x - 3, y + 68), (x - 3, y + 118)], .8, 2)             # the handle's down, so that up and down is the way to go
        p.box(x - 42, y - 17, x + 42, y + 17, 1., 0., 3, r=8); p.line([(x - 34, y - 6), (x + 34, y - 6)], .7, 2); p.line([(x - 34, y + 6), (x + 34, y + 6)], .7, 2)


def _lump(who, x):
    """Black where the edge of somebody is who's been painted over."""
    a = Pen(.5)
    b = Pen(0.)
    a.cryptid(who, x, 316, 170); b.cryptid(who, x, 316, 170)
    there = np.asarray(ImageChops.lighter(a.im, b.im)) != 127
    there |= np.asarray(a.im) == 0
    edge = there & ~(np.roll(there, 2, 0) & np.roll(there, -2, 0) & np.roll(there, 2, 1) & np.roll(there, -2, 1))
    return Image.fromarray(np.where(edge, 0, 255).astype(np.uint8))


def _fixture(p, kind, x, y, over):
    """Something on the wall. over: it's been painted, and there's only a lump."""
    e, g = (.55, lambda v: 1.) if over else (0., lambda v: v)
    w = 1 if over else 2
    box = lambda a, b, c, d, v=1., **k: p.box(x + a, y + b, x + c, y + d, g(v), e, w, **k)
    disc = lambda a, b, r, v=1.: p.disc(x + a, y + b, r, g(v), e, w)
    line = lambda pts, wide=2: p.line([(x + a, y + b) for a, b in pts], e, 1 if over else wide)
    if kind == "switch":
        box(-18, -28, 18, 28, 1., r=4); box(-5, -10, 5, 10, .7); box(-4, -10, 4, 0, 1.); disc(0, -20, 2); disc(0, 20, 2)
    elif kind == "outlet":
        box(-18, -28, 18, 28, 1., r=4)
        for b in (-13, 13):
            disc(0, b, 11); line([(-4, b - 4), (-4, b + 3)], 3); line([(4, b - 4), (4, b + 3)], 3)
    elif kind == "painting":
        box(-42, -34, 42, 34, .3); box(-34, -26, 34, 26, .95); p.poly([(x - 34, y + 26), (x - 12, y - 8), (x + 4, y + 14), (x + 16, y), (x + 34, y + 26)], g(.5), e, w); disc(18, -14, 7)
    elif kind == "window":
        box(-40, -44, 40, 40, 1.); box(-33, -37, 33, 33, .15); line([(0, -44), (0, 40)], 5); line([(-40, -2), (40, -2)], 5); box(-46, 38, 46, 47, 1.)
        if not over:
            p.cairo("7", x + 17, y - 20, 1)
    elif kind == "bug":
        for s in (-1, 1):
            for q in (-7, 0, 8):
                line([(0, q), (s * 15, q - 5)])
        p.oval(x - 7, y - 14, x + 7, y + 15, g(.1), e, w); disc(0, -15, 6, .1); line([(-2, -20), (-9, -30)]); line([(2, -20), (9, -30)])
    elif kind == "door":
        box(-34, -110, 34, 112, .8); box(-24, -98, 24, -14, .7); box(-24, 0, 24, 100, .7); disc(26, 6, 6, .1); box(-38, -90, -30, -72, .2); box(-38, 60, -30, 78, .2)
    elif kind == "sconce":
        p.poly([(x - 22, y - 26), (x + 22, y - 26), (x + 12, y + 2), (x - 12, y + 2)], g(1.), e, w); box(-5, 2, 5, 16, .3); disc(0, 20, 8, .3)
        for k in (-1, 0, 1):
            line([(k * 12, -34), (k * 17, -46)], 2)
    elif kind == "thermostat":
        disc(0, 0, 23); disc(0, 0, 15, .8); line([(0, 0), (9, -9)], 3)
    elif kind == "cat":
        p.oval(x - 20, y - 6, x + 20, y + 32, g(.15), e, w); p.poly([(x - 15, y - 10), (x - 13, y - 32), (x - 4, y - 22), (x + 4, y - 22), (x + 13, y - 32), (x + 15, y - 10)], g(.15), e, w); disc(0, -10, 15, .15); disc(-6, -12, 4 if not over else 1); disc(6, -12, 4 if not over else 1); line([(18, 26), (34, 20), (36, 4)], 5)
    elif kind == "pipe":
        box(-9, -58, 9, 58, .85); box(-13, -28, 13, -18, .4); box(-13, 22, 13, 32, .4)
    elif kind == "calendar":
        box(-26, -34, 26, 34); box(-26, -34, 26, -18, .1)
        for a in range(4):
            for b in range(4):
                box(-20 + a * 11, -11 + b * 11, -13 + a * 11, -5 + b * 11, .8)
    elif kind == "phone":
        box(-20, -34, 20, 34, .2, r=6); p.limb([(x - 27, y - 24), (x - 27, y + 18)], g(.2), 11, e, w); disc(4, -8, 12)
        line([(-27, 24), (-20, 40), (-30, 48), (-20, 56)], 3)
    elif kind == "mirror":
        p.oval(x - 26, y - 38, x + 26, y + 38, g(.6), e, 1 if over else 4); line([(-12, -4), (8, -24)]); line([(-8, 10), (14, -12)])
    elif kind == "vent":
        box(-34, -20, 34, 20, .9)
        for q in range(-12, 16, 7):
            line([(-28, q), (28, q)], 3)
    else:
        disc(0, 0, 25); line([(0, 0), (0, -16)], 3); line([(0, 0), (11, 6)], 3)


STYLES = "mohawk", "stripes", "bowl", "horns", "star", "checkers", "nyc", "arrow", "island", "waves"


@functools.lru_cache(8)
def _wild(seed, kind):
    """A mask of somebody's hair before anybody's touched it. kind: up, out, or down."""
    p = Pen(0.)
    rng = np.random.default_rng(seed)
    x, y = ShapeUp.X, ShapeUp.Y
    for k in range(150):
        a = math.pi * (1.02 + rng.random() * .96) if kind == "up" else math.pi * (.86 + rng.random() * 1.28)
        r = 54 + 74 * rng.random() ** .7 if kind != "down" else 50 + 48 * rng.random()
        p.disc(x + r * 1.12 * math.cos(a), y - 14 + r * (1.05 if kind == "up" else .9) * math.sin(a), 15 + 9 * rng.random(), 1., None)
    if kind == "down":
        for s in (-1, 1):
            for k in range(50):
                p.disc(x + s * (64 + 42 * rng.random()), y - 30 + 138 * rng.random(), 16, 1., None)
    p.oval(x - 58, y - 46, x + 58, y + 96, 0., None)        # his face is in front of it
    return np.asarray(p.im) > 127


@functools.lru_cache(12)
def _style(name):
    """What it'll be: a mask."""
    p = Pen(0.)
    x, y = ShapeUp.X, ShapeUp.Y
    top = lambda grow: (x - 66 - grow, y - 84 - grow, x + 66 + grow, y + 60)
    if name == "mohawk":
        for k in range(-4, 5):
            p.poly([(x + k * 5 - 9, y - 66), (x + k * 11, y - 134 + abs(k) * 5), (x + k * 5 + 9, y - 66)], 1., None)
    elif name == "horns":
        for s in (-1, 1):
            p.poly([(x + s * 22, y - 72), (x + s * 74, y - 122), (x + s * 62, y - 48)], 1., None)
    elif name == "bowl":
        p.cap(*top(16), 170, 370, 1., None); p.box(x - 82, y - 36, x + 82, y - 14, 1., None)
    elif name == "island":
        p.disc(x, y - 92, 24, 1., None); p.poly([(x - 8, y - 76), (x + 8, y - 76), (x + 4, y - 60), (x - 4, y - 60)], 1., None)
    else:
        p.cap(*top(9), 188, 352, 1., None)
        if name == "stripes":
            for k in range(-4, 5, 2):
                p.box(x + k * 17 - 7, y - 110, x + k * 17 + 7, y, 0., None)
        elif name == "checkers":
            for a in range(-5, 6):
                for b in range(6):
                    if (a + b) % 2:
                        p.box(x + a * 16 - 8, y - 100 + b * 16, x + a * 16 + 8, y - 84 + b * 16, 0., None)
        elif name == "star":
            pts = [(x + (30 if k % 2 == 0 else 12) * math.sin(k * math.pi / 5), y - 62 - (30 if k % 2 == 0 else 12) * math.cos(k * math.pi / 5)) for k in range(10)]
            p.poly(pts, 0., None)
        elif name == "nyc":
            p.say("NYC", x, y - 86, 36, 0.); p.say("NYC", x + 1, y - 85, 36, 0.)
        elif name == "arrow":
            p.poly([(x, y - 48), (x - 34, y - 74), (x - 12, y - 74), (x - 12, y - 110), (x + 12, y - 110), (x + 12, y - 74), (x + 34, y - 74)], 0., None)
        elif name == "waves":
            for k in range(4):
                p.line([(x + a, y - 96 + k * 15 + 5 * math.sin(a / 9)) for a in range(-80, 81, 4)], 0., 5)
    m = np.asarray(p.im) > 127
    face = Pen(0.)
    face.oval(x - 56, y - 40, x + 56, y + 96, 1., None)
    return m & ~(np.asarray(face.im) > 127)


class ShapeUp(Rolls, Mini):
    letter, title, goal = "T", "Shape Up", "Run the clippers over all that hair."
    left, right, seconds, after = "Left and right", "Up and down", 8., 2.6
    X, Y = 256, 176

    def setup(self):
        r = self.rng
        self.wild = _wild(r.randrange(6), r.choice(("up", "out", "down")))
        self.style, self.name = _style(n := r.choice(STYLES)), n
        ys, xs = np.nonzero(self.wild)
        self.lim = xs.min(), ys.min(), xs.max(), ys.max()
        self.begins(xs.min() + 8, 60, 21, (40, 30, W - 40, H - 40))
        self.who = folk(r, hair="bald", glasses=False, shades=False, skin=r.choice((1., .9, .7, .55)), dye=r.choice((0., .1, .3)), beard=r.random() < .4)
        self.row, self.rate = 0, r.uniform(.06, .1)
        self.curl = np.zeros((H, W), bool)
        yy, xx = np.mgrid[0:H, 0:W]
        self.curl = np.sin(xx / 4.2 + 2.2 * np.sin(yy / 6.)) + np.sin(yy / 4.6 + 2 * np.sin(xx / 7.)) > 1.05
        self.pct = 0
        self.fluff = []

    def mark(self):
        self.pen.ellipse((self.x - 25, self.y - 25, self.x + 25, self.y + 25), 255)

    def step(self, dt):
        if self.over is None:
            self.stroke(dt)
            if self.wild[int(min(self.y, H - 1)), int(self.x)] and self.rng.random() < .5:
                self.fluff.append((self.x + self.rng.uniform(-20, 20), self.y, self.t))
        self.pct = (np.asarray(self.been) > 0)[self.wild].mean() * 100

    def time_up(self):
        self.finish(self.pct / 10.4, f"{self.pct:.0f}% off!" if self.pct < 75 else dict(mohawk="It\u2019s a mohawk!", horns="Horns!", bowl="The Bowl!", island="An island!", stripes="Racing stripes!", checkers="Checkers!", star="You\u2019re a star!", nyc="NYC!", arrow="This way down!", waves="Waves!")[self.name])

    def bot(self):
        """Across, and down a little, and back across."""
        if not self.every(self.rate):
            return []
        a, _, b, low = self.lim
        goal = b - 6 if self.row % 2 == 0 else a + 6
        if (self.to[0] < goal) if self.row % 2 == 0 else (self.to[0] > goal):
            return [("turn", "L", 1 if self.row % 2 == 0 else -1)]
        self.row += 1
        return [("turn", "R", 1)] * 2 if self.to[1] < low - 10 else []

    def draw(self, p):
        x, y = self.X, self.Y
        p.box(0, 0, W, H, .88, None)
        for a in range(10):                                 # the pole, and a mirror with lights
            q = (a * 34 + self.t * 40) % 340 - 30
            p.poly([(18, q + 34), (50, q), (50, q + 17), (18, q + 51)], .2, None)
        p.box(18, 14, 50, H, None, 0., 4); p.box(96, 20, 416, 260, .97, 0., 4)
        for k in range(6):
            p.disc(462, 40 + k * 44, 11, 1., 0., 2)
        if self.visitor:                                    # next, please
            p.cryptid(self.visitor, 372, 260, 150, "stand" if self.t % 3 < 2 else "dance", self.t)
        done = self.over is not None
        mood = "ok" if not done else "glad" if self.tokens > 5 else "wow"
        p.poly([(x - 130, H), (x - 96, 286), (x - 30, 262), (x + 30, 262), (x + 96, 286), (x + 130, H)], 1., 0., 3)
        for k in range(-3, 4):
            p.line([(x + k * 12, 276 + abs(k) * 4), (x + k * 32, H)], .75, 2)
        p.box(x - 20, y + 70, x + 20, y + 104, self.who["skin"], 0., 2)
        head(p, x, y + 12, 78, self.who, mood, .8 * math.sin(self.t * 1.3) if not done else 0)
        g = np.array(p.im)
        cut = np.asarray(self.been) > 0
        dye = self.who["dye"]
        still = self.wild & ~cut
        now = self.style & (cut | ~self.wild) if done and self.pct > 45 else self.style & cut
        for m, tone, line in ((now, dye * 255, 0), (still, 40 + dye * 200, 0)):
            edge = m & ~(np.roll(m, 2, 0) & np.roll(m, -2, 0) & np.roll(m, 2, 1) & np.roll(m, -2, 1))
            g[m] = tone
            if m is still:
                g[m & self.curl] = 255 if dye < .2 else 0
            g[edge] = line
        p.im.paste(Image.fromarray(g))
        for a, b, when in self.fluff[-24:]:
            d = self.t - when
            if d < 1.2:
                p.arc(a + 14 * math.sin(d * 6 + a), b + 190 * d * d, 6, 30, 260, 0., 3)
        if not done:
            a, b = self.x + 1.5 * math.sin(self.t * 90), self.y
            p.limb([(a + 26, b + 40), (a + 78, b + 128), (a + 110, H + 40)], .9, 26, by=3)
            p.poly([(a - 20, b - 18), (a + 20, b - 18), (a + 30, b + 60), (a - 2, b + 66)], .3, 0., 3); p.box(a - 24, b - 28, a + 24, b - 16, 1., 0., 3)
            for k in range(-4, 5):
                p.line([(a + k * 5, b - 28), (a + k * 5, b - 21)], 0., 2)
            p.disc(a + 18, b + 38, 15, .9, 0., 3)
        p.box(396, 270, 504, 318, 0., 0., 2, r=6); p.say(f"{self.pct:.0f}%", 450, 272, 36, 1.)
