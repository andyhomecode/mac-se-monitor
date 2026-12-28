"""What somebody chose inside an app: a voice for the Magic 8 Ball, which signs to show. Holding the right knob brings up a box with it.

An app that has some says so with settings(), a list of Menu, Slide, Check and Button, in that order. The show draws the box (macui.settings), turns the knob in it, keeps
the answers with its own (show.py), and tells the app with chosen() when the box goes away. The app asks with get()."""
KEPT = {}                                                   # {app: {what: the choice}}


class Menu:
    """One of several, in a pop-up menu. choices: what each says, and what's kept."""

    def __init__(self, key, words, choices, usual):
        self.key, self.words, self.choices, self.usual = key, words, choices, usual

    def now(self, app):
        kept = get(app, self.key, self.usual)
        return kept if kept in self.choices else self.usual


class Slide(Menu):
    """The Control Panel's slider, for three choices. about: what each one means, in a few words under it. Its pictures are for time: a rabbit, and a tortoise."""

    def __init__(self, key, words, choices, usual, about):
        super().__init__(key, words, choices, usual)
        self.about = about


class Check:
    def __init__(self, key, words, usual=True, group=None, note=""):
        """group: of those with the same one, at least one has to stay on. note: something to know about it, in small letters under the check boxes."""
        self.key, self.words, self.usual, self.group, self.note = key, words, usual, group, note

    def now(self, app):
        return get(app, self.key, self.usual) is True


class Button:
    """Something to do, in place of something to choose. It comes after the rest. ask: a question to put first (Show.ask). Without one, it's the card that says where to add more."""

    def __init__(self, words, ask=None):
        self.words, self.ask = words, ask


def get(app, key, usual=None):
    return KEPT.get(app, {}).get(key, usual)


def put(app, key, value):
    KEPT.setdefault(app, {})[key] = value


def load(kept):
    """From the show's file, which somebody may have edited."""
    KEPT.clear()
    KEPT.update({str(app): dict(some) for app, some in (kept or {}).items() if isinstance(some, dict)})
