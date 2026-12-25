"""Getting things from the internet."""
import gzip
import http.client
import json
import os
import re
import threading
import urllib.error
import urllib.parse
import urllib.request
import zlib

AGENT = {"User-Agent": "Mozilla/5.0 (compatible)"}
SECRETS = "NTFY_TOPIC", "BUSTIME_API_KEY", "AIRFRAMES_API_KEY"                              # settings that must never be printed or served


class Refused(ValueError):
    """The other end answered, but with an error. wait: seconds it asked us to stay away, or 0."""

    def __init__(self, code, headers):
        super().__init__(f"HTTP {code}")
        self.code, self.wait = code, 0
        for name in ("Retry-After", "X-Rate-Limit-Retry-After-Seconds"):
            if (headers.get(name) or "").isdigit():         # it can also be a date; then we use our own judgment
                self.wait = int(headers[name])


def get(url, timeout=20, headers=None, body=None):
    """What's at url. With a body, posts that. Asks for it squeezed, unless it's for part of a file. A part of one that's kept squeezed comes as it is."""
    headers = dict(AGENT, **headers or {})
    if "Range" not in headers:
        headers["Accept-Encoding"] = "gzip"
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=headers, data=body), timeout=timeout) as r:
            found = r.read()
            return gzip.decompress(found) if r.headers.get("Content-Encoding") == "gzip" and r.status != 206 else found
    except urllib.error.HTTPError as e:
        raise Refused(e.code, e.headers) from None
    except (http.client.HTTPException, EOFError, zlib.error) as e:             # hung up halfway, for one
        raise OSError(type(e).__name__) from None


def get_json(url, timeout=20, **options):
    return json.loads(get(url, timeout, **options))


_open = threading.local()


def get_many(url, timeout=8):
    """get(), for a run of pictures from one place. Keeps the connection open, because opening one can take seconds."""
    at = urllib.parse.urlsplit(url)
    lines = _open.__dict__.setdefault("lines", {})
    for last in (False, True):                              # the other end may have hung up since last time
        try:
            if at.netloc not in lines:
                lines[at.netloc] = http.client.HTTPSConnection(at.netloc, timeout=timeout)
            line = lines[at.netloc]
            line.request("GET", at.path + ("?" + at.query if at.query else ""), headers=AGENT)
            r = line.getresponse()
            body = r.read()
        except (OSError, http.client.HTTPException) as e:
            lines.pop(at.netloc).close()
            if last:
                raise OSError(str(e) or type(e).__name__) from e
            continue
        if r.status != 200:
            raise Refused(r.status, r.headers)
        return body


def png(body):
    """body, if it's really a PNG. Some places send an error page and say it's fine."""
    if not body.startswith(b"\x89PNG"):
        raise ValueError("not a PNG")
    return body


def clean(words):
    """An error message that's safe to show anyone: one short line, no secrets."""
    words = str(words)
    for name in SECRETS:
        if os.environ.get(name):
            words = words.replace(os.environ[name], "***")
    return re.sub(r"\s+", " ", words).strip()[:200]
