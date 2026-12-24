"""Transit agencies' two formats: timetables, a zip of tables, and live trains and boats, packed as protocol buffers."""
import csv
import io
import struct
import zipfile


def fields(b):
    """{field number: [values]} of one packed message. A value that's a message itself is left as bytes, to unpack in turn."""
    i, out = 0, {}

    def number():
        nonlocal i
        n = shift = 0
        while True:
            c = b[i]
            i += 1
            n |= (c & 127) << shift
            shift += 7
            if c < 128:
                return n
    try:
        while i < len(b):
            key = number()
            kind = key & 7
            if kind == 0:
                v = number()
            elif kind in (1, 2):
                size = 8 if kind == 1 else number()
                v = b[i:i + size]
                i += size
                if i > len(b):
                    raise IndexError
            elif kind == 5:
                v = struct.unpack("<f", b[i:i + 4])[0]
                i += 4
            else:
                raise ValueError("not a protocol buffer")
            out.setdefault(key >> 3, []).append(v)
    except (IndexError, struct.error):
        raise ValueError("a protocol buffer that's cut short") from None
    return out


def entities(body):
    """What's in a live feed: the fields of each entity. 3 is a trip update, and 4 a vehicle."""
    return [fields(e) for e in fields(body).get(2, [])]


def one(message, number, usual=None):
    return message.get(number, [usual])[0]


def words(message, number):
    return one(message, number, b"").decode("utf-8", "replace")


def tables(body, *names):
    """Tables from a timetable, each a list of dicts."""
    with zipfile.ZipFile(io.BytesIO(body)) as z:
        where = {n.rsplit("/", 1)[-1]: n for n in z.namelist()}
        return [list(csv.DictReader(io.StringIO(z.read(where[n + ".txt"]).decode("utf-8-sig")))) for n in names]
