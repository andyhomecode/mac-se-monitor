"""Getting things from the internet."""
import http.client
import ipaddress
import json
import os
import re
import socket
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import zlib

AGENT = {"User-Agent": "Mozilla/5.0 (compatible)"}
MOST = 64 << 20                                             # bytes in one answer, squeezed or not. The biggest real one is half that
LONGEST = 120                                               # seconds for a whole answer, or more if it's one we wait longer for
SECRETS = "NTFY_TOPIC", "NTFY_FLIGHTS", "NTFY_LOTTERY", "NTFY_LOG", "BUSTIME_API_KEY", "AIRFRAMES_API_KEY", "DATA_GOV_KEY"              # settings that must never be printed or served


class Refused(ValueError):
    """The other end answered, but with an error. wait: seconds it asked us to stay away, or 0."""

    def __init__(self, code, headers):
        super().__init__(f"HTTP {code}")
        self.code, self.wait = code, 0
        for name in ("Retry-After", "X-Rate-Limit-Retry-After-Seconds"):
            if (headers.get(name) or "").isdigit():         # it can also be a date; then we use our own judgment
                self.wait = int(headers[name])


class Elsewhere(ValueError):
    """It's not somewhere we should be looking."""


def _outside(address, *args, **kw):
    """A connection, but never to anything at home: what's at the other end of a website's link is up to the website."""
    s = socket.create_connection(address, *args, **kw)
    if not ipaddress.ip_address(s.getpeername()[0].split("%")[0]).is_global:
        s.close()
        raise Elsewhere(f"{address[0]} isn't on the internet")
    return s


class _Plain(http.client.HTTPConnection):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self._create_connection = _outside


class _Secure(http.client.HTTPSConnection):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self._create_connection = _outside


class _PlainOutside(urllib.request.HTTPHandler):
    def http_open(self, ask):
        return self.do_open(_Plain, ask)


class _SecureOutside(urllib.request.HTTPSHandler):
    def https_open(self, ask):
        return self.do_open(_Secure, ask, context=self._context)


class _Moved(urllib.request.HTTPRedirectHandler):
    """Follows, but a key that was for one place isn't shown to another."""

    def redirect_request(self, ask, *rest):
        new = super().redirect_request(ask, *rest)
        if new and (new.type, new.host) != (ask.type, ask.host):
            new.headers = {k: v for k, v in new.headers.items() if k.lower() in ("user-agent", "accept-encoding", "range")}
        return new


def _opener(*handlers):
    """Only for the web: Python's own would also read files, and FTP."""
    out = urllib.request.OpenerDirector()
    for h in (*handlers, urllib.request.HTTPErrorProcessor(), urllib.request.HTTPDefaultErrorHandler()):
        out.add_handler(h)
    return out


_internet = _opener(_PlainOutside(), _SecureOutside(), _Moved())
_home = _opener(urllib.request.HTTPHandler())               # no redirects: a speaker has no business sending us elsewhere


def _all(r, ends):
    """The whole answer, unless it's enormous or takes forever."""
    out = bytearray()
    while piece := r.read1(1 << 16):
        out += piece
        if len(out) > MOST:
            raise ValueError(f"more than {MOST >> 20} MB")
        if time.monotonic() > ends:
            raise OSError("too slow")
    if r.length:                                            # it said there'd be more
        raise http.client.IncompleteRead(bytes(out), r.length)
    r.read()                                                # nothing's left, but this lets the line be used again
    return bytes(out)


def unzip(body, whole=True):
    """What's in something gzipped, unless that's enormous. A few bytes can unpack to gigabytes. whole: it's an error if the end is missing."""
    out, left = bytearray(), body
    while left:
        z = zlib.decompressobj(31)
        try:
            out += z.decompress(left, MOST + 1 - len(out))
        except zlib.error:
            raise ValueError("it's damaged") from None
        if len(out) > MOST:
            raise ValueError(f"unpacks to more than {MOST >> 20} MB")
        if not z.eof:
            if whole:
                raise EOFError("cut short")
            break
        left = z.unused_data.lstrip(b"\0")
    return bytes(out)


def get(url, timeout=20, headers=None, body=None, home=False):
    """What's at url. With a body, posts that. Asks for it squeezed, unless it's for part of a file. A part of one that's kept squeezed comes as it is.
    home: it's something here, such as a speaker. Everything else has to be on the internet."""
    headers = dict(AGENT, **headers or {})
    if "Range" not in headers:
        headers["Accept-Encoding"] = "gzip"
    if not url.startswith(("http://", "https://")):
        raise Elsewhere("that's not a web address")
    ends = time.monotonic() + max(6 * timeout, LONGEST)
    try:
        with (_home if home else _internet).open(urllib.request.Request(url, headers=headers, data=body), timeout=timeout) as r:
            found = _all(r, ends)
            return unzip(found) if r.headers.get("Content-Encoding") == "gzip" and r.status != 206 else found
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
                lines[at.netloc] = _Secure(at.netloc, timeout=timeout)
            line = lines[at.netloc]
            line.request("GET", at.path + ("?" + at.query if at.query else ""), headers=AGENT)
            r = line.getresponse()
            body = _all(r, time.monotonic() + LONGEST)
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
