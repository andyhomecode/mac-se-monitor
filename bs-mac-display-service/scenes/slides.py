"""One thing at a time, large enough to read from the couch. What most scenes are made of.

It plays by itself, for people who only look. The inside knob goes on, or back, through the same things. A click shows
something extra about the one that's up, if the scene has a more(), and another click puts it away.

A scene sets EACH, how many seconds one stays, and self.slides, a list of functions of (seconds since it came on), or of
(function, how many seconds this one stays). more(n, age) draws the extra, or gives None when that one has none."""


class Slides:
    paged, settle, wipe = True, None, None                  # settle: resting on one never opens it, only a click. wipe: one of transitions.EFFECTS, between two

    EACH = 7

    def lay_out(self, slides, each=None):
        """Say what the slides are. Sets frames and seconds to match."""
        self.slides, self.lasts = [], []
        for s in slides:
            draw, long = s if isinstance(s, tuple) else (s, each or self.EACH)
            self.slides.append(draw)
            self.lasts.append(round(long * self.fps))
        self.frames = sum(self.lasts)
        self.seconds = self.frames / self.fps
        self.flat = not hasattr(self, "more")

    def at(self, i):
        """(which slide, how many frames into it)"""
        i %= self.frames
        for n, long in enumerate(self.lasts):
            if i < long:
                return n, i
            i -= long

    def frame(self, i):
        n, k = self.at(i)
        f = self.slides[n](k / self.fps)
        if self.wipe and k < 7 and len(self.slides) > 1 and i >= k + 1:
            import transitions                              # it borrows from the scenes, too
            last = (n - 1) % len(self.slides)
            f = transitions.effect(self.wipe, self.slides[last](self.lasts[last] / self.fps), f, (k + 1) / 8)
        return f

    # -- by hand ----------------------------------------------------------------

    def stops(self):
        return len(self.slides)

    def first_stop(self, i):
        return self.at(i)[0]

    def pick(self, n, opened, t, age):
        extra = self.more(n, age) if opened and not self.flat else None
        return self.slides[n](min(age, self.lasts[n] / self.fps - .01) if self.holds else age) if extra is None else extra

    holds = False                                           # True: a slide that's looked at for longer stops at its end
