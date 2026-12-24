"""The headlines, from a bulletin board: dial in with a modem, and everything's made of letters, even the photos.

NPR's photos arrive as ASCII art and then get decoded, line by line, into dots."""
import datetime as dt

import numpy as np
from PIL import Image, ImageOps

import art
import ascii
import feeds
import icons
from paint import black, lines, pen, plain, words
from screen import H, W, atkinson, font

FPS, VISIT = 15, 3                                          # VISIT: stories at a time
DIAL, HELLO, MENU, EACH, BYE = 4.6, 7, 6, 14, 4.5          # seconds
COLS, ROWS, CW, CH = 85, 31, ascii.CW, ascii.CH             # the screen, in 9-point letters
RATE = 110                                                  # letters a frame. A real 2400 did 16, but nobody has the time
ART = 44, 23                                                # a photo, in letters
PX, PY = 6, 20                                              # where it goes
PICTURES = (("music song album band opera concert", "A"), ("space nasa moon rocket planet star astronaut", "g"), ("storm rain flood hurricane snow weather climate heat", "@"),
            ("court trial judge law justice police lawsuit", "k"), ("book author novel poet", "a"), ("money price tax tariff economy inflation market bank job", "$"),
            ("dog cat animal bird fish whale", "\""), ("holiday christmas santa gift", "L"), ("flight plane airport travel border", "_"), ("film movie tv television show", "D"),
            ("food recipe eat restaurant coffee cook", "\\"), ("house home rent housing", "%"), ("science scientist health doctor vaccine hospital", "?"))
RULE = "=" * COLS


def topic(story):
    """A Cairo picture for a story that came without one."""
    said = set(plain(f"{story['title']} {story['words']}").lower().replace("'s", "").replace(",", " ").replace(".", " ").split())
    return next((c for some, c in PICTURES if said & {*some.split(), *(w + "s" for w in some.split())}), "D")


def _cut(text, most):
    """Whole words, no more than that many letters."""
    text = plain(text)
    return text if len(text) <= most else text[:most].rsplit(" ", 1)[0].rstrip(",:;") + "..."


class Screen:
    """A screenful of letters, and maybe other type, that comes in over the phone from the top."""

    def __init__(self):
        self.f = black()
        self.small, self.type = font(9, "Monaco"), font(12, "Monaco")

    def put(self, col, row, text, ink=1):
        with pen(self.f) as d:
            for k, line in enumerate([text] if isinstance(text, str) else text):
                if not ink:
                    d.rectangle((col * CW, (row + k) * CH, (col + len(line)) * CW - 1, (row + k + 1) * CH - 1), 1)
                d.text((col * CW, (row + k) * CH), line, ink, self.small)

    def status(self, left, right):
        self.put(0, 0, f" {left}{right:>{COLS - len(left) - 2}} ", 0)
        self.f[:CH, COLS * CW:] = True

    def done(self):
        """Work out when each letter gets here: the blanks at the end of a line take no time."""
        cells = self.f[:ROWS * CH, :COLS * CW].reshape(ROWS, CH, COLS, CW).any((1, 3))
        long = np.where(cells.any(1), COLS - cells[:, ::-1].argmax(1), 0) + 2
        self.starts = np.r_[0, np.cumsum(long)]
        self.long, self.time = long, int(np.ceil(self.starts[-1] / RATE))
        return self

    def show(self, i, prompt=None, typed="", at=0):
        """prompt: (column, row) where the block waits. typed: what we type there, starting at frame `at`."""
        n = i * RATE
        f = self.f.copy()
        row = int(np.searchsorted(self.starts, n, "right")) - 1
        if row < ROWS:
            col = n - self.starts[row]
            f[(row + 1) * CH:] = False
            f[row * CH:(row + 1) * CH, col * CW:] = False
            f[row * CH:(row + 1) * CH, col * CW:(col + 1) * CW] = True
        elif prompt:
            said = typed[:max((i - at) // 3, 0)]
            x, y = prompt[0] * CW, prompt[1] * CH
            if said:
                with pen(f) as d:
                    d.text((x, y), said, 1, self.small)
            if i // 7 % 2 or 0 < i - at < len(typed) * 3:
                f[y:y + CH, x + len(said) * CW:x + (len(said) + 1) * CW] = True
        return f


class News:
    name, fps, first = "news", FPS, -VISIT                   # first: which story this visit starts with
    uses = needs = "news",
    box, enter, title = None, "venetian blinds", "The BBS"
    loading = "Looking for the phone cord\u2026", art.bigger(icons.MODEM)

    def __init__(self, sample=False, when=None):
        d, at, _ = feeds.facts("news", sample)
        self.day = dt.datetime.fromtimestamp(at)
        self.stories = d.get("stories") or [dict(title=h, words="", picture=None) for h in d["headlines"][:8]]
        self.made = {}
        self.visit = min(VISIT, len(self.stories))
        self.heads = d["headlines"]
        self.hello, self.menu, self.bye = self._hello(), self._menu(), self._bye()
        self.seconds = DIAL + HELLO + MENU + EACH * self.visit + BYE
        self.frames = round(self.seconds * FPS)

    def begin(self):
        """It's about to be shown: carry on with the stories after the last ones."""
        News.first = (News.first + VISIT) % len(self.stories)

    # -- the screens ------------------------------------------------------------

    def _hello(self):
        s = Screen()
        big = ascii.banner("NEWSLINE")
        s.put((COLS - len(big[0])) // 2, 1, big)
        s.put(0, 11, "-=[ The board that never sleeps ]=-".center(COLS))
        # New York by night, out of Cairo's buildings
        sky, x = np.zeros((14 * CH, COLS * CW), bool), 0
        for what, times in (("R", 4), ("Q", 6), ("T", 4), ("E", 7), ("W", 4), ("R", 5), ("T", 5), ("Q", 5)):
            ink, mask = art.cairo(what, times)
            ys, xs = np.where(mask)
            pic = (mask & ink)[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
            pic = pic[:sky.shape[0], :max(sky.shape[1] - x, 0)]
            sky[sky.shape[0] - len(pic):, x:x + pic.shape[1]] |= pic
            x += pic.shape[1] + 3
        text, rng = [list(r) for r in ascii.drawing(sky)], np.random.default_rng(4)
        for row, col in zip(rng.integers(0, 8, 60), rng.integers(0, COLS, 60)):
            if all(c == " " for c in text[row][max(col - 1, 0):col + 2]):
                text[row][col] = rng.choice(list(".+*'"))
        s.put(0, 13, ["".join(r) for r in text])
        s.put(0, 27, RULE)
        day = self.day.timetuple()
        s.put(1, 28, f"Welcome back! You are caller number {day.tm_year % 100 * 366 + day.tm_yday:,}. One node, no waiting.")
        s.put(1, 29, f"{self.day:%A, %B %-d}   2400 baud   20 MEGS ONLINE!   Sysop: a beige computer")
        return s.done()

    def _menu(self):
        s = Screen()
        s.status("NEWSLINE BBS", "Main Menu")
        wide = 42
        rows = [".-" + "=" * (wide - 4) + "-."]
        for key, what in (("", ""), ("N", f"News from NPR ({len(self.stories)} new!)"), ("", ""), ("M", "Messages (0)"), ("", ""), ("F", "Files, 1,204 of them"), ("", ""),
                          ("D", "Door games"), ("", ""), ("C", "Chat with the sysop (asleep)"), ("", ""), ("G", "Goodbye! (hang up)"), ("", "")):
            rows.append("| " + (f" [{key}]  {what}" if key else "").ljust(wide - 4) + " |")
        rows.append("`-" + "=" * (wide - 4) + "-'")
        s.put(2, 3, rows)
        s.put(48, 3, ascii.glyph("]", 34, 14))
        s.put(48, 18, "   HERE BE DINOSAURS. (Art: Kare)")
        s.put(2, 20, "On the wire: " + _cut(self.heads[-1], 66))
        s.put(2, 22, "* * *  Please don't tie up the line. Somebody's mom needs the phone.  * * *")
        s.put(2, 25, "Your choice?")
        return s.done()

    def _story(self, k):
        story = self.stories[k]
        s, photo = Screen(), None
        s.status(f"NEWS   Message {k + 1} of {len(self.stories)}", f"From: {plain(story.get('by') or 'NPR')[:26]}   To: ALL")
        if story.get("picture"):
            try:
                im = ImageOps.exif_transpose(feeds.picture(story["picture"])).convert("L")
                size = ART[0] * CW, ART[1] * CH
                im = ImageOps.fit(im, size, Image.LANCZOS, centering=(.5, .35))
                photo = atkinson((np.asarray(ImageOps.autocontrast(im, 1), float) / 255) ** .9)
                art_ = ascii.picture(im, *ART)
            except OSError as e:
                print("news:", e, flush=True)
        if photo is None:
            art_ = ascii.glyph(topic(story), *ART)
        s.f[PY:PY + ART[1] * CH] = False
        x = PX + ART[0] * CW + 12
        with pen(s.f) as d:
            for n, row in enumerate(art_):
                d.text((PX, PY + n * CH), row, 1, s.small)
            title = plain(story["title"])
            for f_, step in ((font(24, "Monaco"), 30), (font(12, "Monaco"), 16)):
                blank = black()
                with pen(blank) as q:
                    deep = lines(q, 0, 0, W - x - 4, title, f_, 1, 99, step)
                if deep <= 150 and max(f_.getlength(w) for w in title.split()) < W - x - 4:
                    break
            if step == 16:                                  # struck twice, to make it bold
                lines(d, x + 1, PY, W - x - 4, title, f_, 1, 9, step)
            y = lines(d, x, PY, W - x - 4, title, f_, 1, 9, step) + 4
            words(d, x, y, "-" * ((W - x - 6) // CW), s.small); y += 15
            y = lines(d, x, y, W - x - 4, story["words"], s.type, 1, max((262 - y) // 15, 0), 15)
            if photo is not None and story.get("credit"):
                words(d, PX, PY + ART[1] * CH + 4, "Photo: " + plain(story["credit"])[:40], s.small)
        s.put(0, 27, "-" * COLS)
        s.put(1, 28, "MORE? [Y/n]")
        return s.done(), photo

    def _bye(self):
        s = Screen()
        big = ascii.banner("SO LONG!")
        s.put((COLS - len(big[0])) // 2, 2, big)
        s.put(20, 12, ascii.glyph("p", 44, 13))
        s.put(1, 27, "Thanks for calling. Call again tomorrow: there's always more.")
        s.put(1, 29, "+++")
        return s.done()

    # -- the call ---------------------------------------------------------------

    def _dial(self, i):
        f, t = black(), i / FPS
        said = [("ATZ", .2), ("OK", .7), ("ATDT 1-212-555-1988", 1.0), ("RINGING...", 2.2), ("RINGING...", 2.9), ("CONNECT 2400", 3.7)]
        big = font(24, "Monaco")
        y = 40
        with pen(f) as d:
            for text, at in said:
                if t > at:
                    n = int((t - at) * 24) if text.startswith("AT") else 99
                    words(d, 24, y, text[:n], big)
                    y += 36
            if i // 7 % 2:
                d.rectangle((24, y + 2, 36, y + 24), 1)
            for k, (name, on) in enumerate(dict(HS=1, AA=0, CD=t > 3.7, OH=t > 1, RD=t > 3.7 and i % 3, SD=1 < t < 1.9 and i % 2, TR=1, MR=1).items()):
                x = 60 + k * 50
                d.rectangle((x, 300, x + 24, 308), 1 if on else 0, 1)
                words(d, x + 12, 314, name, font(9, "Geneva"), 1, .5)
        return f

    def frame(self, i):
        i %= self.frames
        for long, what in ((DIAL, self._dial), (HELLO, self.hello.show)):
            long = round(long * FPS)
            if i < long:
                return what(i)
            i -= long
        long = MENU * FPS
        if i < long:
            return self.menu.show(i, (15, 25), "N", long - 16)
        i -= long
        k, n = divmod(i, EACH * FPS)
        if k < self.visit:
            k = (max(self.first, 0) + k) % len(self.stories)
            if k not in self.made:
                self.made[k] = self._story(k)
            s, photo = self.made[k]
            f = s.show(n, (13, 28), "Y", EACH * FPS - 14)
            into = n - s.time - FPS * 4                     # admire the letters first
            if photo is not None and into > 0:
                deep = min(into * 6, len(photo))
                f[PY:PY + deep, PX:PX + photo.shape[1]] = photo[:deep]
                if deep < len(photo):
                    f[PY + deep:PY + deep + 2, PX:PX + photo.shape[1]] = True
                else:
                    s_ = f[PY + len(photo):PY + len(photo) + 1, PX:PX + photo.shape[1]]
                    s_[:] = False
            return f
        f = self.bye.show(n)
        if n > self.bye.time + 14:
            with pen(f) as d:
                words(d, 6, 29 * CH, "+++ NO CARRIER", font(9, "Monaco"))
        return f
