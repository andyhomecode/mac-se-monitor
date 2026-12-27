"""Cat facts, and photographs of cats. No internet needed: they're in data/catfacts.txt, which is made for editing, and data/cats/, which getcats.py made.

It's all of them at once, so that a display can choose. A fact that has a picture of its own says which."""
import json
import os
import re

from feeds import Feed

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")
LONGEST = 120


def facts(text):
    """[dict(words, picture)] from the file."""
    out = []
    for line in text.splitlines():
        if line.strip() and not line.startswith("#"):
            m = re.fullmatch(r"(?:\[([\w-]+)\] )?(.+)", line.strip())
            out.append(dict(words=m[2], picture=m[1]))
    return out


class Cats(Feed):
    name, title, source = "cat_facts", "Cat Facts", "made here, with photographs from the Library of Congress"
    every, keep, gap = 6 * 3600, 30 * 86400, 0

    def fetch(self, store, when=None):
        with open(os.path.join(HERE, "catfacts.txt"), encoding="utf-8") as f:
            found = facts(f.read())
        with open(os.path.join(HERE, "cats", "pictures.json"), encoding="utf-8") as f:
            about = json.load(f)
        pictures = {}
        for name, p in about.items():
            shared = f"pictures/cat_facts/{name}.jpg"
            if not store.has_picture(shared):
                with open(os.path.join(HERE, "cats", name + ".jpg"), "rb") as f:
                    store.picture(shared, f.read())
            pictures[name] = dict(p, picture=shared)
        return dict(facts=found, pictures=pictures)


FEEDS = [Cats()]
