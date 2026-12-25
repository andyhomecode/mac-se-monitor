"""The shared folder. This is the only thing the data service and the displays have in common.

  v1/status.json            how every feed is doing
  v1/feeds/moon.json        what a feed last found
  v1/pictures/radar_us/...  pictures a feed's answer points to
  cache/                    the service's own notes. Not shared

Everything is written under another name and then renamed, so nobody ever reads half a file."""
import json
import os
import re
import tempfile
import time

VERSION = "v1"
SHARED = re.compile(r"status\.json|feeds/[a-z0-9_]+\.json|pictures/[a-z0-9_]+/[A-Za-z0-9_-]+\.(png|jpg|gif)")
PICTURE = re.compile(r"pictures/[a-z0-9_]+/[A-Za-z0-9_-]+\.(?:png|jpg|gif)")
KEEP_PICTURES = 6 * 3600                                    # seconds, for pictures no longer in use


class Store:
    def __init__(self, folder):
        self.folder = os.path.abspath(folder)
        self.shared = os.path.join(self.folder, VERSION)
        for sub in ("feeds", "pictures"):
            os.makedirs(os.path.join(self.shared, sub), exist_ok=True)
        os.makedirs(os.path.join(self.folder, "cache"), exist_ok=True)

    def _write(self, path, body):
        handle, temp = tempfile.mkstemp(dir=os.path.dirname(path), prefix=".new-")
        try:
            with os.fdopen(handle, "wb") as f:
                f.write(body)
            os.chmod(temp, 0o644)                           # mkstemp makes them private
            os.replace(temp, path)
        except BaseException:
            os.unlink(temp)
            raise

    def write(self, name, value):
        """name is like "feeds/moon.json"."""
        self._write(os.path.join(self.shared, name), encode(value))

    def path(self, name):
        """The file behind a shared name, or None if that's not something we share."""
        return os.path.join(self.shared, name) if SHARED.fullmatch(name) else None

    def read(self, name):
        """What's in a shared JSON file, or None if it isn't there or got damaged."""
        return self._load(os.path.join(self.shared, name))

    def cache(self, name, value=None):
        """Read one of our own notes, or write it."""
        path = os.path.join(self.folder, "cache", name + ".json")
        if value is None:
            return self._load(path)
        self._write(path, encode(value))

    def _load(self, path):
        try:
            with open(path, "rb") as f:
                return json.load(f)
        except (OSError, ValueError):
            return None

    # -- pictures -------------------------------------------------------------

    def has_picture(self, name):
        return os.path.exists(os.path.join(self.shared, name))

    def picture(self, name, body):
        """Save a picture as, say, "pictures/history/1224.jpg", and return that name."""
        path = os.path.join(self.shared, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        self._write(path, body)
        return name

    def has_all(self, answer):
        return all(map(self.has_picture, PICTURE.findall(json.dumps(answer))))

    def forget(self, old, *others):
        """Delete the pictures of an old answer, except those another one uses."""
        for name in set(PICTURE.findall(json.dumps(old))) - set(PICTURE.findall(json.dumps(others))):
            try:
                os.unlink(os.path.join(self.shared, name))
            except FileNotFoundError:
                pass

    def tidy(self, feed, answer):
        """Delete a feed's old pictures, except the ones its answer uses."""
        folder, words = os.path.join(self.shared, "pictures", feed), json.dumps(answer)
        for name in os.listdir(folder) if os.path.isdir(folder) else ():
            path = os.path.join(folder, name)
            if f"pictures/{feed}/{name}" not in words and time.time() - os.path.getmtime(path) > KEEP_PICTURES:
                os.unlink(path)


def encode(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode()
