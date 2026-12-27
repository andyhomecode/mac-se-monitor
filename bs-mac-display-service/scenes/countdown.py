"""Waiting for the next holiday, in America or Japan, all year. Each has its own picture, printed as The Print Shop would have (printshop.py):
a sign with a border, a banner on fanfold paper, a poster or gift wrap. Christmas has Santa checking the roofs, and New Year the ball in Times Square.

The next few come by themselves, and the inside knob goes through the rest of the year. A click says what each one is about.

The day before Christmas or New Year, that's the only one. And on the day of anything, nothing's counted: it's a party."""
import datetime as dt
import functools
import random
import time

import numpy as np
from PIL import Image

import art
import feeds
import prefs
import printshop
from paint import black, halo, large, paragraph, pattern, pen, shape, words, wrapped
from scenes.calendar import Calendar
from scenes.slides import Slides
from screen import H, W, bayer, font

FPS, FIRST, EACH, SHOWN = 15, 14, 9, 3                      # seconds for the next holiday, and for those after it, and how many come by themselves
PAPER = 232                                                 # how far down the paper goes. The clock's under it
# What goes round the border, from Cairo, what kind of page it is, and a line about it
HOLIDAYS = {
    "New Year": ("\\u", "", "A ball drops in Times Square, everybody kisses somebody, and it\u2019s time to buy a new calendar."),
    "Christmas": ("L", "", "Cookies for Santa, carrots for the reindeer, and a train going round the tree."),
    "Martin Luther King Day": ("8", "sign", "He had a dream, and told it to 250,000 people on the Mall in 1963. A day to do something for somebody."),
    "Groundhog Day": ("@7", "poster", "If Phil sees his shadow in Punxsutawney, it\u2019s six more weeks of winter. He\u2019s right about four times in ten."),
    "Valentine\u2019s Day": (")>", "wrap", "Roses are red, and today they cost twice as much. In Japan, it\u2019s women who give the chocolate."),
    "Presidents\u2019 Day": ("8", "sign", "Washington, Lincoln, and a very good price on a mattress."),
    "St. Patrick\u2019s Day": ("w", "banner", "New York has had the parade since 1762, fourteen years before it had a country."),
    "Easter": ("X\"", "wrap", "The first Sunday after the first full moon of spring. Wear a hat on Fifth Avenue."),
    "Mother\u2019s Day": (")Y", "sign", "Call her. The telephone company\u2019s ready: it\u2019s one of its busiest days of the year."),
    "Memorial Day": ("8", "sign", "Remember them. Then the pools open."),
    "Juneteenth": ("8", "poster", "On June 19, 1865, the news of freedom finally got to Galveston, Texas."),
    "Father\u2019s Day": ("%<", "banner", "He says he doesn\u2019t need anything. He\u2019d like a new grill."),
    "Fourth of July": ("8u", "poster", "Hot dogs at Coney Island, and explosions over the river."),
    "Labor Day": ("l%", "banner", "The first parade was in New York, in 1882. It\u2019s the last hot dog of summer, and nobody labors."),
    "Columbus Day": ("gt", "sign", "It\u2019s Indigenous Peoples\u2019 Day too, for the people who were already here. There\u2019s a parade up Fifth Avenue."),
    "Halloween": ("7{", "poster", "Sixty thousand people in costume go up Sixth Avenue. Some of them live here and always look like that."),
    "Veterans Day": ("8", "sign", "At the eleventh hour of the eleventh day of the eleventh month, the guns stopped. Say thank you."),
    "Thanksgiving": ("$5", "wrap", "Turkey, balloons as big as buildings, and a nap."),
    "Oshogatsu": ("L@", "poster", "Japan\u2019s New Year. Temple bells ring 108 times, and everyone gets up to see the first sun."),
    "Coming of Age Day": (">(", "wrap", "Everyone who has just grown up puts on a kimono and goes to city hall."),
    "Setsubun": ("(", "banner", "The last day of winter. Throw beans at a demon, and eat as many as you are old."),
    "Foundation Day": ("@", "poster", "Japan began on this day in 660 B.C., or so they say."),
    "Emperor\u2019s Birthday": ("(", "poster", "He waves from the balcony, and everyone waves back. It moves whenever there\u2019s a new emperor."),
    "Hinamatsuri": ("(X", "banner", "Girls\u2019 Day. The dolls come out on red steps. Put them away tomorrow, or she\u2019ll marry late."),
    "Spring Equinox": ("X(", "wrap", "Day and night are the same length. Visit your ancestors, and bring them something sweet."),
    "Showa Day": ("@#", "banner", "Golden Week begins: four holidays in a week, and everyone in Japan is on the same train."),
    "Constitution Day": ("a", "wrap", "The rules, since 1947."),
    "Greenery Day": ("^#", "poster", "Go outside and look at a tree."),
    "Children\u2019s Day": ("\"", "banner", "Fly a paper carp for every child in the house. They swim up waterfalls, and so will you."),
    "Tanabata": ("8", "poster", "Two stars in love meet once a year, across the Milky Way. Write a wish, and hang it on the bamboo."),
    "Marine Day": ("I\"", "poster", "Thank you, ocean."),
    "Mountain Day": ("^", "poster", "Japan is mostly mountains. Pick one."),
    "Obon": ("(8", "banner", "Your ancestors are home for three days. Light a lantern so they can find the house, and dance."),
    "Respect for the Aged": ("be", "wrap", "Call your grandparents. They\u2019re up."),
    "Autumn Equinox": ("#", "wrap", "Day and night are even again. Red spider lilies come out, right on time."),
    "Sports Day": ("x", "banner", "Everyone goes running, once. It began with the Tokyo Olympics of 1964."),
    "Culture Day": ("i\\", "sign", "Museums, mostly, and nearly always nice weather for them."),
    "Shichi-Go-San": ("w>", "banner", "Seven, five, three. Children of those ages go to the shrine in a kimono, and get a very long candy."),
    "Labor Thanksgiving": ("#5", "banner", "A holiday for hard work, on which nobody does any. It used to be for the rice.")}
# What to say on the day. The others are happy ones, by their names. The solemn ones get no confetti
WISHES = {"Christmas": "Merry Christmas!", "New Year": "Happy New Year!", "Martin Luther King Day": "Happy birthday, Dr. King", "Groundhog Day": "Good morning, Phil!", "St. Patrick\u2019s Day": "Kiss me, I\u2019m in New York!",
          "Memorial Day": "We remember", "Veterans Day": "Thank you, veterans", "Fourth of July": "Happy Fourth of July!", "Oshogatsu": "Akemashite omedeto!", "Setsubun": "Demons out! Luck in!",
          "Emperor\u2019s Birthday": "Happy birthday, Your Majesty!", "Tanabata": "Make a wish!", "Obon": "Welcome home!", "Respect for the Aged": "Call your grandparents!", "Marine Day": "Thank you, ocean!",
          "Mountain Day": "Go climb something!", "Greenery Day": "Go hug a tree!", "Labor Day": "Put your feet up!", "Labor Thanksgiving": "Thank you for your work!", "Foundation Day": "Happy birthday, Japan!"}
SOLEMN = "Memorial Day", "Veterans Day"
LAST = "Christmas", "New Year"                              # the day before these, there's nothing else
CAKE = "There\u2019s cake for breakfast, and nobody else gets to choose the movie.", "Sing it badly, and all together. That\u2019s how it goes.", "Whoever\u2019s oldest says it goes faster every year. Have some cake."
SAY = {"Oshogatsu": "o-SHO-gah-tsu", "Setsubun": "SETS-boon", "Hinamatsuri": "HEE-na-MAHT-su-ree", "Tanabata": "ta-na-BA-ta", "Obon": "o-BON", "Shichi-Go-San": "SHEE-chee-go-sahn", "Showa Day": "SHO-wa"}


def left_until(then, now):
    s = max(int(then - now), 0)
    return s // 86400, s // 3600 % 24, s // 60 % 60, s % 60


def clock(d, left, y):
    """Days, hours, minutes, seconds, each on a card."""
    cells = [(v, n) for v, n in zip(left, ("day", "hour", "minute", "second"))]
    cells = cells[1:] if not left[0] else cells
    wides = [172 if v > 99 else 108 if left[0] > 99 else 118 for v, _ in cells]
    x = 256 - sum(wides) // 2
    for (v, n), wide in zip(cells, wides):
        d.rounded_rectangle((x + 5, y, x + wide - 6, y + 66), 8, 1, 0); d.line((x + 5, y + 33, x + wide - 6, y + 33), 0, 2)
        words(d, x + wide / 2, y - 8, v, font(72, "New York"), 0, .5)
        words(d, x + wide / 2, y + 68, n + "s" * (v != 1), font(24, "New York"), 1, .5)
        x += wide


def about(c, n=0):
    """What it takes to print one: its picture, what goes round the border, what kind of page it is, and a line about it. n: whose birthday it is, so everybody's is different."""
    if c.get("who"):
        return printshop.CAKES[n % 3], (">5", "u>", "5<")[n % 3], ("poster", "sign", "wrap", "banner")[n % 4], CAKE[n % 3]
    return c["name"], *HOLIDAYS.get(c["name"], ("8>", "sign", "Take the day off. You\u2019ve earned it."))


def wish(c):
    return f"Happy birthday, {c['who']}!" if c.get("who") else WISHES.get(c["name"], f"Happy {c['name']}!")


class Eve:
    """The two that have a whole street of their own."""

    def __init__(self, c, now):
        self.what, self.then, self.now = c["name"], c["time"], now
        self.label = f"{c['name']} {c['year']}"
        self.new_year = "New Year" in self.what
        self.rng = np.random.default_rng(25)
        self.snow = [(self.rng.random() * W, self.rng.random() * H, 9 + self.rng.random() * 26, self.rng.random() * 6, n % 5 == 0) for n in range(110)]
        self.still = self._square() if self.new_year else self._town()

    # -- Christmas ---------------------------------------------------------------

    def _town(self):
        f = black()
        with pen(f) as d:
            d.ellipse((446, 122, 498, 174), 1)
            for x, y, r in ((462, 138, 5), (480, 150, 7), (470, 160, 3)):
                d.ellipse((x - r, y - r, x + r, y + r), 0)
            for x in range(0, W, 3):                         # a hill behind
                y = 262 - 20 * np.sin(x / 80) - 8 * np.sin(x / 31)
                d.line((x, y, x, 300), 1)
            for n, (x, w, h, roof) in enumerate(((4, 84, 58, 34), (104, 70, 74, 30), (196, 92, 52, 40), (308, 74, 66, 34), (400, 100, 56, 38))):
                y = 326 - h
                d.rectangle((x + 4, y, x + w - 4, 326), 0, 1)
                d.polygon([(x - 4, y), (x + w / 2, y - roof), (x + w + 4, y)], 1, 0)
                d.rectangle((x + w - 24, y - roof + 4, x + w - 12, y - 8), 0, 1); d.rectangle((x + w - 26, y - roof, x + w - 10, y - roof + 4), 1, 0)
                for k in range(2):
                    wx = x + 14 + k * (w - 44)
                    d.rectangle((wx, y + 10, wx + 14, y + 26), int(n != 2)); d.line((wx + 7, y + 10, wx + 7, y + 26), 0); d.line((wx, y + 18, wx + 14, y + 18), 0)
                d.rectangle((x + w // 2 - 7, 302, x + w // 2 + 7, 326), 1); d.ellipse((x + w // 2 - 4, 305, x + w // 2 + 4, 313), 0)
            d.rectangle((0, 326, W, H), 1)
        for x in (88, 180, 292, 386):
            tree = shape([(x + 8, 280), (x + 20, 328), (x - 4, 328)])
            f[tree] = pattern(.35)[tree]
        return f

    def _sleigh(self, d, x, y, t):
        for n in range(4):                                   # reindeer
            rx, ry = x + 58 + n * 28, y - 4 - 3 * np.sin(t * 5 - n)
            kick = 5 * np.sin(t * 11 + n * 1.6)
            d.ellipse((rx - 9, ry - 4, rx + 8, ry + 4), 1); d.line([(rx + 7, ry), (rx + 12, ry - 8), (rx + 17, ry - 7)], 1, 3)
            d.line([(rx + 11, ry - 9), (rx + 9, ry - 16)], 1); d.line([(rx + 10, ry - 12), (rx + 14, ry - 16)], 1)
            for leg, s in ((-7, 1), (-4, -1), (4, 1), (7, -1)):
                d.line((rx + leg, ry + 2, rx + leg + kick * s, ry + 11), 1)
            if n == 3:
                d.ellipse((rx + 16, ry - 9, rx + 21, ry - 4), int(t * 3) % 2, 1)
        d.line((x + 20, y - 6, x + 150, y - 6), 1)
        d.polygon([(x - 26, y - 14), (x - 18, y + 4), (x + 18, y + 4), (x + 26, y - 8), (x + 18, y - 4), (x - 14, y - 4)], 1)
        d.line([(x - 26, y + 10), (x + 24, y + 10), (x + 31, y + 3)], 1, 2); d.line((x - 12, y + 4, x - 12, y + 10), 1); d.line((x + 12, y + 4, x + 12, y + 10), 1)
        d.ellipse((x - 26, y - 26, x - 6, y - 4), 1, 0)       # the sack
        d.ellipse((x - 5, y - 18, x + 12, y - 2), 1, 0); d.ellipse((x, y - 27, x + 10, y - 17), 1, 0)       # himself
        d.polygon([(x - 1, y - 24), (x + 10, y - 25), (x - 5, y - 35)], 1, 0); d.ellipse((x - 8, y - 38, x - 3, y - 33), 1)
        d.line((x + 6, y - 11, x + 20, y - 13 - 3 * np.sin(t * 6)), 1, 2)

    # -- New Year ----------------------------------------------------------------

    def _square(self):
        f = black()
        with pen(f) as d:
            rng = np.random.default_rng(42)
            for x, w, h in ((0, 70, 230), (60, 60, 170), (122, 50, 120), (340, 54, 130), (390, 64, 190), (448, 64, 244)):
                y = H - 30 - h
                d.rectangle((x, y, x + w, H), 0, 1)
                for a in range(x + 6, x + w - 5, 9):
                    for b in range(y + 7, H - 34, 12):
                        if rng.random() < .55:
                            d.rectangle((a, b, a + 4, b + 6), 1)
            d.rectangle((186, 164, 326, H), 0, 1)             # One Times Square, with its ribbon of lights
            d.line((256, 22, 256, 164), 1, 3); d.polygon([(236, 164), (276, 164), (262, 148), (250, 148)], 1)
        return f

    def _ball(self, d, y, t):
        d.ellipse((234, y - 22, 278, y + 22), 0, 1)
        for a in range(-20, 24, 6):
            for b in range(-20, 24, 6):
                if a * a + b * b < 400 and (a + b + int(t * 6) * 6) % 18:
                    d.rectangle((256 + a - 1, y + b - 1, 256 + a + 1, y + b + 1), 1)
        for k in range(8):
            q = k * np.pi / 4 + t * .4
            d.line((256 + 27 * np.cos(q), y + 27 * np.sin(q), 256 + 33 * np.cos(q), y + 33 * np.sin(q)), 1)

    def draw(self, t):
        f = self.still.copy()
        left = left_until(self.then, self.now + t)
        there = self.then <= self.now + t
        with pen(f) as d:
            if self.new_year:
                hours = max(self.then - self.now - t, 0) / 86400
                self._ball(d, 126 if there else 50 + 70 * max(1 - hours, 0) ** 3, t)
                d.rectangle((166, 168, 346, 202), 0, 1, 2)     # its ribbon of lights
                news, lights = f"  HAPPY NEW YEAR  *  {self.label.upper()}  *", font(24)
                x = -(t * 60) % lights.getlength(news)
                row = np.zeros((29, 176), bool)
                with pen(row) as r:
                    words(r, x, 0, news, lights); words(r, x - lights.getlength(news), 0, news, lights)
                d.bitmap((168, 171), Image.fromarray(row), 1)
                for n in range(60):                          # the crowd
                    x, hop = n * 9 - 6 + n % 3, 3 * abs(np.sin(t * 5 + n * 1.7))
                    y = 326 + n % 3 * 5 - hop
                    d.ellipse((x, y, x + 9, y + 10), 1, 0); d.rectangle((x - 1, y + 9, x + 10, H + 9), 1, 0)
                    if n % 7 == 0:
                        d.polygon([(x + 1, y + 2), (x + 8, y + 2), (x + 4, y - 9)], 1, 0)
                for n, (sx, sy, speed, a, _) in enumerate(self.snow if there or left[0] == 0 else self.snow[:0]):      # confetti
                    y = (sy + t * speed * 2) % 330
                    d.rectangle((sx, y, sx + 2 + 2 * np.sin(t * 6 + a), y + 1), 1)
                self._shell(d, t, there)
                if there:
                    d.rectangle((24, 222, 488, 292), 0, 1, 2); words(d, 256, 228, WISHES["New Year"], font(48, "New York", "bold"), 1, .5)
                else:
                    half = 59 * (4 if left[0] else 3) + 4; d.rectangle((256 - half, 212, 256 + half, 316), 0, 1, 2); clock(d, left, 219)
            else:
                for x, y, speed, a, big in self.snow:
                    sx, sy = (x + 10 * np.sin(t + a)) % W, (y + t * speed) % 326
                    d.rectangle((sx, sy, sx + big, sy + big), 1)
                x = (t * 46) % 760 - 170
                self._sleigh(d, x, 208 - 12 * np.sin(x / 110), t)
                if there:
                    words(d, 256, 40, WISHES[self.what], font(48, "New York", "bold"), 1, .5)
                else:
                    clock(d, left, 12); words(d, 256, 112, f"until {self.what}", font(36, "New York", "bold"), 1, .5)
        return f

    def _shell(self, d, t, there):
        """Fireworks, once it's midnight."""
        for n in range(3 if there else 0):
            q = (t * .6 + n / 3) % 1
            x, y = (90, 420, 160)[n], (70, 60, 40)[n]
            for k in range(14):
                a = k * 2 * np.pi / 14
                for r in (q * 50, q * 50 - 5, q * 50 - 10):
                    if r > 0:
                        d.point((x + r * np.cos(a), y + r * np.sin(a) + 14 * q * q), 1)


# -- the printed ones ------------------------------------------------------------------------


@functools.lru_cache(8)
def _border(tiles, off):
    """A sheet of paper with little pictures marching round it."""
    f = black()
    f[:PAPER] = True
    pics, step = [art.cairo(c) for c in tiles], 30
    across, down = range(16, W, step), range(16 + step, PAPER - 28, step)
    ring = [(x, 16) for x in across] + [(across[-1], y) for y in down] + [(x, PAPER - 17) for x in reversed(across)] + [(16, y) for y in reversed(down)]
    for n, (x, y) in enumerate(ring):
        ink, mask = pics[(n + off) % len(pics)]
        hop = 2 if (n + off) % 2 else 0
        art.stamp(f, (ink, mask), x - ink.shape[1] // 2, y - ink.shape[0] // 2 - hop)
    with pen(f) as d:
        d.rectangle((33, 33, W - 35, PAPER - 35), 1, 0, 3); d.rectangle((38, 38, W - 40, PAPER - 40), 1, 0, 1)
    return f


@functools.lru_cache(24)
def _name(name, day, wide, tall):
    """What it's called and when it is, black on white, as large as they fit, to go in the middle of something."""
    for size, style in ((48, "bold"), (36, "bold"), (36, ""), (24, "bold")):
        big = font(size, "New York", style)
        rows = wrapped(name, big, wide)
        small = font(24, "New York")
        when = [day] if small.getlength(day) <= wide else day.split(", ")
        high = len(rows) * big.line + 6 + len(when) * small.line
        if high <= tall and all(big.getlength(r) <= wide for r in rows):
            break
    f = np.ones((tall, wide), bool)
    with pen(f) as d:
        y = (tall - high) // 2
        for r in rows:
            words(d, wide / 2, y, r, big, 0, .5)
            y += big.line
        for r in when:
            words(d, wide / 2, y + 6, r, small, 0, .5)
            y += small.line
    return f


def _sign(f, c, t):
    f[:] = _border(c["tiles"], int(t * 2) % 2 if len(c["tiles"]) == 1 else int(t * 1.5) % len(c["tiles"]))
    art.stamp(f, printshop.picture(c["art"], int(t * 4), 3), 38, 42 - 7)
    said = _name(c["name"], c["day"], 216, 146)
    f[43:189, 254:470] &= said


_ANGLE = np.arctan2(np.mgrid[:PAPER, :W][0] - 118., np.mgrid[:PAPER, :W][1] - 366.) / (2 * np.pi)


def _cut_out(f, pic, x, y):
    """With a white edge, as if with scissors."""
    fat = np.pad(pic[1], 6)
    for a in (0, 1):
        for n in (1, 2, 3):
            fat = fat | np.roll(fat, n, a) | np.roll(fat, -n, a)
    art.stamp(f, (np.ones_like(fat), fat), x - 6, y - 6)
    art.stamp(f, pic, x, y)


def _poster(f, c, t):
    rays = (_ANGLE * 18 + t * .35) % 1 < .5
    f[:PAPER] = rays | bayer(np.full((PAPER, W), .45))
    ink, mask = printshop.picture(c["art"], int(t * 4), 4)
    _cut_out(f, (ink, mask), 222, 8)
    said = _name(c["name"], c["day"], 214, 180)
    with pen(f) as d:
        d.rectangle((11, 26, 232, 218), 0); d.rectangle((5, 20, 226, 212), 1, 0, 3)
    f[26:206, 9:223] &= said


def _wrap(f, c, t):
    """Gift wrap: the same picture, over and over, sliding by, and a label."""
    k, dx, dy = int(t * 4), int(t * 12), int(t * 7)
    ink, mask = printshop.picture(c["art"], k, 1)
    f[:PAPER] = True
    wide, tall = 88, 66
    for r in range(-2, 5):
        for q in range(-2, 8):
            art.stamp(f, (ink, mask), q * wide + (r % 2) * wide // 2 + dx % wide - 20, r * tall + dy % (tall * 2) - 10)
    f[PAPER:] = False
    with pen(f) as d:
        d.rectangle((66, 46, 458, 200), 0); d.rectangle((58, 38, 450, 192), 1, 0, 4); d.rectangle((65, 45, 443, 185), 1, 0, 1)
    f[48:182, 70:438] &= _name(c["name"], c["day"], 368, 134)


@functools.lru_cache(4)
def _strip(name):
    """What the printer's been at for ten minutes: (all of the banner, where the pictures go)."""
    big = font(108, "New York", "bold")
    wide = round(big.getlength(name))
    long = wide + 2 * 250
    f = np.ones((186, long), bool)
    with pen(f) as d:
        for x in range(8, long, 16):                        # what the tractor pulls it by
            d.ellipse((x - 3, 5, x + 3, 11), 0); d.ellipse((x - 3, 175, x + 3, 181), 0)
        for x in range(0, long, 304):
            for y in range(0, 186, 6):
                d.line((x, y, x, y + 2), 0)
        for y in (17, 169):
            d.line([(x, y) for x in range(0, long, 1)], 0)
        words(d, 250, 18, name, big, 0)
    return f


def _banner(f, c, t):
    strip = _strip(c["name"])
    long = strip.shape[1]
    x = int(t * 120) - 130
    at = np.arange(W) + x
    f[44:44 + 186] = strip[:, at % long]
    for k in range(-1, 3):                                  # the pictures move, so they aren't on the strip
        for off in (12,):
            art.stamp(f, printshop.picture(c["art"], int(t * 4), 3), k * long + off - x, 44 + 14)
    with pen(f) as d:
        d.rectangle((0, 0, W, 43), 0)
        large(d, 256, 2, f"{c['name']}, {c['day'].split(', ')[1]}", 496, (36, 24), 1, .5)
        d.line((0, 43, W, 43), 0); d.line((0, 230, W, 230), 0)


# -- and on the day, a party ---------------------------------------------------------------------


def _confetti(d, t, bits, sway=8):
    for n, (x, y, r) in enumerate(bits):
        y = (y * 360 + t * (50 + r * 60)) % 360 - 8
        x = x * W + sway * np.sin(t * 2 + n)
        d.rectangle((x, y, x + 2 + 4 * abs(np.sin(t * 5 + n)), y + 3), n % 5 != 0, n % 5 == 0)


@functools.lru_cache(8)
def _greeting(said, wide=490):
    """What to say, white with a lot of black around it: (it, how high)."""
    for size, style, most in ((72, "bold", 1), (48, "bold", 2), (36, "bold", 3)):
        big = font(size, "New York", style)
        rows = wrapped(said, big, wide)
        if len(rows) <= most and all(big.getlength(r) <= wide for r in rows):
            break
    f = black()
    with pen(f) as d:
        for n, r in enumerate(rows):
            words(d, 256, n * (big.line - 4), r, big, 1, .5)
    return f, len(rows) * (big.line - 4) + 6


def _say(f, c, y, hop=0.):
    g, high = _greeting(wish(c))
    y = round(y - high / 2 - hop)
    out = black()
    out[max(y, 0):min(y + high, H)] = g[max(-y, 0):max(-y, 0) + min(y + high, H) - max(y, 0)]
    halo(f, out, 5)


def _rays(f, c, t, bits):
    y, x = np.mgrid[:H, :W]
    f[:] = ((np.arctan2(y - 140., x - 256.) / (2 * np.pi) * 24 + t * .5) % 1 < .5) & bayer(np.full((H, W), .5))
    art.stamp(f, printshop.picture(c["art"], int(t * 4), 5), 256 - 180, 6 - round(6 * abs(np.sin(t * 4))))
    with pen(f) as d:
        _confetti(d, t, bits)
    _say(f, c, 294)


def _shells(f, c, t, bits):
    """Fireworks. Each goes up, and comes out as a ring of what goes round the border."""
    with pen(f) as d:
        for n in range(5):
            u = t * .45 + n / 5
            turn, q = int(u), u % 1
            rng = random.Random(turn * 5 + n)
            x, y = rng.randint(50, 462), rng.randint(36, 120)
            if q < .3:
                up = y + (H - y) * (1 - q / .3) ** 1.6
                d.line((x, up, x, up + 14), 1, 3)
                continue
            q = (q - .3) / .7
            for k in range(22):
                a = k * 2 * np.pi / 22
                for r, wide in ((96, 3), (60, 2)):
                    r *= 1 - (1 - q) ** 3
                    if q < .85 or (k + int(t * 12)) % 2:
                        px, py = x + r * np.cos(a), y + r * np.sin(a) + 40 * q * q
                        d.ellipse((px - wide, py - wide, px + wide, py + wide), 1)
    _cut_out(f, printshop.picture(c["art"], int(t * 4), 3), 256 - 108, 172)
    _say(f, c, 118, 5 * np.sin(t * 2))


def _parade(f, c, t, bits):
    """Everybody's here."""
    f[:] = bayer(np.full((H, W), .25))
    ring = [art.cairo(ch, 2) for ch in c["tiles"]]
    for row in range(5):
        way = 1 if row % 2 else -1
        for k in range(-1, 8):
            pic = printshop.picture(c["art"], int(t * 4) + k, 1) if (k + row) % 2 else ring[(k + row) // 2 % len(ring)]
            x = (k * 76 + way * t * 40) % 684 - 90
            hop = 9 * abs(np.sin(t * 5 + k * 1.1 + row))
            art.stamp(f, pic, round(x), round(row * 70 + 62 - pic[0].shape[0] - hop))
    _, high = _greeting(wish(c), 420)
    with pen(f) as d:
        d.rectangle((14, 171 - high // 2 - 16, 498, 171 + high // 2 + 16), 0, 1, 4)
    _say(f, c, 171)


def _printed(f, c, t, bits):
    """The banner, all of it, with more to say this time."""
    _banner(f, dict(c, name=wish(c)), t)
    f[:44] = False
    with pen(f) as d:
        d.rectangle((0, 231, W, H), 0)
        for n, (x, y, r) in enumerate(bits):
            d.rectangle((x * W, (y * 342 + t * 60) % 342, x * W + 3, (y * 342 + t * 60) % 342 + 3), 1) if not 34 < (y * 342 + t * 60) % 342 < 236 else None
    ring = [art.cairo(ch, 2, night=True) for ch in c["tiles"]]
    for k in range(9):
        pic = ring[k % len(ring)]
        art.stamp(f, pic, 8 + k * 57, round(318 - pic[0].shape[0] - 20 * abs(np.sin(t * 4 + k * .7))))


def _quietly(f, c, t, bits):
    with pen(f) as d:
        d.rectangle((88, 8, 424, 240), 1); d.rectangle((94, 14, 418, 234), None, 0, 2)
    art.stamp(f, printshop.picture(c["art"], int(t * 4), 4), 256 - 144, 16)
    with pen(f) as d:
        large(d, 256, 258, wish(c), 490, (48, 36), 1, .5, style="bold")


PARTIES = _rays, _shells, _parade, _printed
KINDS = dict(sign=_sign, poster=_poster, wrap=_wrap, banner=_banner)


class Countdown(Slides):
    name, fps, title = "countdown", FPS, "Countdown"
    short, extra_for, too_for = (0,), 8, EACH
    uses = needs = "countdowns",
    nothing = "there is nothing to look forward to."
    box, enter = None, "iris"
    loading = "Wrapping presents\u2026", art.bigger(art.present())
    extras = 0, 1, 2

    def __init__(self, sample=False, when=None):
        d, _, _ = feeds.facts("countdowns", sample)
        self.now = when.timestamp() if when else time.time()
        people = sorted({c["who"]: c["date"][5:] for c in d["countdowns"] if c.get("who")}.items(), key=lambda p: p[::-1])
        nth = {who: n for n, (who, _) in enumerate(people)}
        self.every = [dict(c, day=f"{dt.date.fromisoformat(c['date']):%A, %B %-d}", **dict(zip(("art", "tiles", "kind", "why"), about(c, nth.get(c.get("who"), 0))))) for c in d["countdowns"] if c["time"] + 86400 > self.now]
        self.bits = np.random.default_rng(4).random((60, 3))
        self._choose()

    def settings(self):
        return [prefs.Check("US", "United States", group="where"), prefs.Check("JP", "Japan", group="where"), prefs.Check("HOME", "Birthdays", group="where")]

    def _choose(self):
        want = [s.key for s in self.settings() if s.now(self.name)]
        self.coming = [c for c in self.every if c["country"] in want]
        if not self.coming:
            raise feeds.Nothing
        self.eves = {}
        now = self.now
        eve = [c for c in self.coming if 0 < c["time"] - now <= 86400 and c["name"] in LAST]
        today = [c for c in self.coming if c["time"] <= now] if not eve else []      # it's already New Year in Japan, but that can wait
        self.coming = eve or today or self.coming
        if today:
            pages = []
            for c in today:
                how = [_quietly] if c["name"] in SOLEMN else random.sample(PARTIES, 2 if len(today) == 1 else 1)
                pages += [(c, functools.partial(self._page, c))] * (c["name"] in LAST) + [(c, functools.partial(self._party, c, h)) for h in how]
            self.coming = [c for c, _ in pages]
            self.lay_out([(draw, EACH) for _, draw in pages])
        else:
            self.lay_out([(functools.partial(self._page, c), EACH if k else FIRST * (1 + bool(eve))) for k, c in enumerate(self.coming)])
        self.lasts = self.lasts[:max(SHOWN, len(today) * 3)]                     # the others are for whoever turns the knob
        self.frames = sum(self.lasts)
        self.seconds = self.frames / FPS
        self.too = range(len(self.lasts), len(self.coming))
        self.__dict__.pop("_extras", None)

    chosen = _choose

    def _party(self, c, how, t):
        f = black()
        how(f, c, t, self.bits)
        return f

    def _page(self, c, t):
        if c["name"] in LAST:
            if c["name"] not in self.eves:
                self.eves[c["name"]] = Eve(c, self.now)
            return self.eves[c["name"]].draw(t)
        f = black()
        KINDS[c["kind"]](f, c, t)
        left, there = left_until(c["time"], self.now + t), c["time"] <= self.now + t
        with pen(f) as d:
            d.line((0, PAPER, W, PAPER), 1, 2)
            if there:
                for x, y, r in self.bits:
                    d.rectangle((x * W, PAPER + 6 + (y * 110 + t * (20 + r * 30)) % 110, x * W + 2 + 4 * r, PAPER + 8 + (y * 110 + t * (20 + r * 30)) % 110), 1)
        if there:
            g = black()
            with pen(g) as d:
                words(d, 256, 250 - 6 * abs(np.sin(t * 4)), "It\u2019s today!", font(72, "New York", "bold"), 1, .5)
            halo(f, g, 4)
        else:
            with pen(f) as d:
                clock(d, left, 240)
        return f

    def more(self, n, age):
        """What it's about, on the back of the card."""
        c = self.coming[n]
        f = black()
        f[:] = pattern(.5)
        with pen(f) as d:
            d.rectangle((22, 22, 502, 334), 0); d.rectangle((12, 10, 494, 324), 1, 0, 3); d.rectangle((18, 16, 488, 318), 1, 0, 1)
            y = 24 + large(d, 32, 24, c["name"], 376, (36, 24), 0, style="bold")
            said = SAY.get(c["name"])
            words(d, 32, y, f"{c['day']}" + (f"   {said}" if said and len(said) < 14 else ""), font(24, "New York"), 0)
            if c["country"] in ("US", "JP"):
                Calendar._flag(d, 416, 30, c["country"])
            d.line((32, y + 34, 474, y + 34), 0, 2)
            paragraph(d, 32, y + 42, c["why"], 442, 312 - y - 42, (36, 24), 0)
        return f
