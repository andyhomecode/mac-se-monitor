"""Things from a store, about 70 dots wide, for scanning and for sandwiches. Some of them are Susan Kare's, from Cairo."""
import math

# (what it is, how to draw it, its price). A letter is Cairo's
GOODS = (("Ice Cream", "!", "$19.00"), ("One Pear", "$", "$7.45"), ("Cactus", "*", "$64.99"), ("House Wine", "4", "$3.10"), ("Cheese", "5", "$41.80"), ("Pineapple", ":", "$12.12"), ("Wristwatch", "<", "$4.99"), ("Light Bulb", "?", "$88.00"),
         ("Strawberry", "B", "$6 each"), ("Live Crab", "K", "$2.22"), ("Oyster Knife", "P", "$31.50"), ("Dinosaur", "]", "$900.00"), ("Pencil", "a", "$14.00"), ("Glasses", "b", "$0.35"), ("Somebody\u2019s Key", "f", "$1.75"), ("Anchor", "t", "$312.00"),
         ("Candle", "u", "$38.00"), ("One Mitten", "v", "$9.99"), ("Band-Aid", "y", "$22.00"), ("Duck", "~", "$17.76"), ("Fish", "\"", "$2 a pound"), ("Suitcase", "_", "$5.00"), ("Television", "D", "$49.95"), ("Baby", "m", "NO SALE"),
         ("Carburetor", "carburetor", "$119.00"), ("Cat Food", "catfood", "$8.99"), ("Pipe Wrench", "wrench", "$27.50"), ("Monkey", "monkey", "$1,250"), ("Chicken", "chicken", "$11.00"), ("Alarm Clock", "clock", "$6.30"), ("Apple", "apple", "$1,298"),
         ("Orange", "orange", "$3.75"), ("Banana", "banana", "$0.19"), ("Drumstick", "drumstick", "$7.00"), ("Coffee", "coffee", "$13.50"), ("Teapot", "teapot", "$45.00"), ("Frying Pan", "pan", "$72.00"), ("Stethoscope", "stethoscope", "$180.00"), ("Sock", "sock", "$24.00"), ("Milk", "milk", "$15.49"))


def carburetor(p, x, y):
    p.box(x - 24, y - 6, x + 24, y + 24, .6, 0., 3); p.box(x - 17, y - 30, x + 17, y - 6, .85, 0., 3); p.oval(x - 21, y - 36, x + 21, y - 24, .2, 0., 3); p.disc(x - 12, y + 9, 7, 1.); p.disc(x + 11, y + 9, 5, .1); p.limb([(x + 24, y), (x + 36, y - 12)], .8, 5); p.box(x - 32, y + 22, x + 32, y + 32, .4, 0., 3)


def catfood(p, x, y):
    p.box(x - 30, y - 18, x + 30, y + 26, 1., 0., 3); p.oval(x - 30, y - 27, x + 30, y - 9, .7, 0., 3); p.cap(x - 30, y + 16, x + 30, y + 36, 0, 180, 1., 0., 3); p.say("CAT", x, y - 6, 18, 0.); p.say("FOOD", x, y + 11, 14, 0.)


def wrench(p, x, y):
    p.limb([(x + 26, y + 32), (x - 8, y - 8)], .35, 11, by=3); p.poly([(x - 22, y - 34), (x - 2, y - 30), (x + 6, y - 12), (x - 4, y - 2), (x - 16, y - 8), (x - 10, y - 18), (x - 20, y - 22)], .85, 0., 3); p.poly([(x - 34, y - 20), (x - 22, y - 14), (x - 16, y - 4), (x - 28, y - 2)], .85, 0., 3)


def monkey(p, x, y):
    p.limb([(x - 16, y + 18), (x - 34, y + 4), (x - 30, y - 16)], .35, 8); p.limb([(x + 16, y + 18), (x + 36, y + 24)], .35, 8); p.oval(x - 18, y, x + 18, y + 38, .35, 0., 2); p.oval(x - 10, y + 8, x + 10, y + 34, .9, None)
    for s in (-1, 1):
        p.disc(x + s * 23, y - 16, 9, .9)
    p.disc(x, y - 16, 21, .35, 0., 2); p.oval(x - 15, y - 25, x + 1, y - 7, .95, None); p.oval(x - 1, y - 25, x + 15, y - 7, .95, None); p.oval(x - 13, y - 13, x + 13, y + 4, .95, None)
    p.disc(x - 6, y - 17, 3, 0., None); p.disc(x + 6, y - 17, 3, 0., None); p.arc(x, y - 9, 8, 20, 160, 0., 2)


def chicken(p, x, y):
    p.line([(x - 6, y + 24), (x - 6, y + 38)], 0., 3); p.line([(x + 8, y + 24), (x + 8, y + 38)], 0., 3); p.oval(x - 30, y - 14, x + 22, y + 28, 1., 0., 3); p.poly([(x - 28, y - 2), (x - 42, y - 22), (x - 18, y - 12)], 1., 0., 3); p.oval(x + 4, y - 34, x + 30, y - 4, 1., 0., 3); p.poly([(x + 14, y - 14), (x + 26, y - 12), (x + 20, y + 2), (x + 8, y - 4)], 1., None)
    for k in (-1, 0, 1):
        p.disc(x + 16 + k * 7, y - 36 + abs(k) * 2, 5, .3)
    p.poly([(x + 29, y - 22), (x + 41, y - 17), (x + 29, y - 13)], .6); p.disc(x + 20, y - 21, 3, 0., None); p.arc(x - 8, y + 4, 13, 20, 170, 0., 2)


def clock(p, x, y):
    p.limb([(x - 18, y + 24), (x - 26, y + 34)], .5, 5); p.limb([(x + 18, y + 24), (x + 26, y + 34)], .5, 5); p.disc(x - 17, y - 25, 12, .5, 0., 3); p.disc(x + 17, y - 25, 12, .5, 0., 3); p.disc(x, y + 4, 28, 1., 0., 4); p.line([(x, y + 4), (x, y - 15)], 0., 4); p.line([(x, y + 4), (x + 14, y + 10)], 0., 4)


def apple(p, x, y):
    p.oval(x - 26, y - 18, x + 6, y + 30, .5, 0., 3); p.oval(x - 6, y - 18, x + 26, y + 30, .5, 0., 3); p.box(x - 6, y - 8, x + 6, y + 24, .5, None); p.disc(x + 30, y, 12, .97, 0., 3); p.box(x + 32, y - 14, x + 46, y + 14, None, None); p.line([(x, y - 14), (x + 4, y - 30)], 0., 4); p.oval(x + 4, y - 34, x + 24, y - 22, .9, 0., 2)


def orange(p, x, y):
    p.disc(x, y + 2, 29, .7, 0., 3); p.disc(x + 6, y - 20, 4, 0.); p.oval(x + 8, y - 32, x + 30, y - 20, .3)


def banana(p, x, y):
    out = [(x + 40 * math.cos(a) * 1. - 4, y - 24 + 50 * math.sin(a)) for a in [math.radians(20 + k * 14) for k in range(10)]]
    back = [(x + 26 * math.cos(a) - 2, y - 26 + 27 * math.sin(a)) for a in [math.radians(20 + k * 14) for k in range(10)]]
    p.poly(out + back[::-1], .92, 0., 3); p.line([(x + 38 * math.cos(math.radians(20 + k * 14)) * .84 - 3, y - 25 + 40 * math.sin(math.radians(20 + k * 14))) for k in range(1, 9)], 0., 2); p.disc(*out[0], 4, 0.); p.disc(*out[-1], 4, 0.)


def drumstick(p, x, y):
    p.limb([(x + 8, y + 6), (x + 32, y + 28)], 1., 7, by=3); p.disc(x + 36, y + 26, 6, 1., 0., 3); p.disc(x + 31, y + 33, 6, 1., 0., 3); p.oval(x - 34, y - 34, x + 18, y + 16, .5, 0., 3); p.arc(x - 10, y - 10, 16, 190, 260, 1., 3)


def coffee(p, x, y):
    p.poly([(x - 23, y - 26), (x + 23, y - 26), (x + 16, y + 34), (x - 16, y + 34)], .3, 0., 3); p.poly([(x - 21, y - 10), (x + 21, y - 10), (x + 18, y + 16), (x - 18, y + 16)], 1.)
    p.box(x - 26, y - 34, x + 26, y - 25, 1., 0., 3); p.say("WE ARE", x, y - 9, 9, 0.); p.say("HAPPY", x, y + 1, 9, 0.)


def teapot(p, x, y):
    p.arc(x + 26, y + 6, 15, 270, 90, 0., 7); p.limb([(x - 22, y + 12), (x - 34, y - 2), (x - 42, y - 12)], .85, 7, by=3); p.oval(x - 28, y - 20, x + 28, y + 30, .85, 0., 3); p.cap(x - 18, y - 28, x + 18, y - 4, 180, 360, .85, 0., 3); p.disc(x, y - 30, 5, 0.); p.cairo("(", x, y + 6, 1)


def pan(p, x, y):
    p.limb([(x + 16, y), (x + 46, y - 14)], .2, 7); p.oval(x - 40, y - 18, x + 22, y + 28, .3, 0., 3); p.oval(x - 33, y - 12, x + 15, y + 20, .15, 0., 2); p.cairo("`", x - 9, y + 4, 1)


def stethoscope(p, x, y):
    p.line([(x - 22, y - 34), (x - 20, y - 6), (x, y + 6), (x + 20, y - 6), (x + 22, y - 34)], 0., 5); p.line([(x, y + 6), (x + 2, y + 26), (x + 20, y + 30), (x + 28, y + 18)], 0., 5); p.disc(x + 30, y + 14, 10, 1., 0., 4); p.disc(x - 22, y - 35, 4, .6); p.disc(x + 22, y - 35, 4, .6)


def sock(p, x, y):
    p.poly([(x - 16, y - 34), (x + 12, y - 34), (x + 10, y + 2), (x + 36, y + 14), (x + 34, y + 32), (x + 2, y + 32), (x - 16, y + 14)], 1., 0., 3); p.box(x - 16, y - 34, x + 12, y - 24, .3); p.line([(x - 15, y - 14), (x + 11, y - 14)], .2, 5); p.line([(x - 15, y - 3), (x + 10, y - 3)], .2, 5); p.disc(x + 30, y + 24, 5, 0.)


def milk(p, x, y):
    p.box(x - 21, y - 14, x + 21, y + 36, 1., 0., 3); p.poly([(x - 21, y - 14), (x - 12, y - 32), (x + 12, y - 32), (x + 21, y - 14)], .8, 0., 3); p.box(x - 13, y - 39, x + 13, y - 31, 1., 0., 3); p.say("MILK", x, y - 2, 14, 0.); p.oval(x - 11, y + 18, x + 9, y + 32, .2)


def good(p, name, x, y):
    """One of them, drawn with its middle there."""
    if len(name) == 1:
        p.cairo(name, x, y, 3)
    else:
        globals()[name](p, x, y)
