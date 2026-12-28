"""The pretend ESP32 against a pretend server, which does everything a real one could, and some things it shouldn't.
    python3 test/test_viewer.py build/pretend [a word in the name of a test]"""
import concurrent.futures, json, os, queue, random, socket, struct, subprocess, sys, threading, time, urllib.parse, zlib

PICTURE = 21888
PROGRAM = sys.argv[1]
STILL = [b"C\0\0"]


def wav(level, seconds, rate=22254, bits=8):
    n = int(seconds * rate)
    data = bytes([128 + level]) * n if bits == 8 else struct.pack("<h", level * 256) * n
    return b"RIFF" + struct.pack("<I", 36 + len(data)) + b"WAVEfmt " + struct.pack("<IHHIIHH", 16, 1, 1, rate, rate * bits // 8, bits // 8, bits) + b"data" + struct.pack("<I", len(data)) + data


def msg(letter, body=b""):
    return letter.encode() + len(body).to_bytes(2, "big") + body


class Pictures:
    """Makes up a stream, and remembers what each picture should be."""
    def __init__(self, seed):
        self.r, self.now, self.sums = random.Random(seed), None, []

    def whole(self):
        self.now = self.r.randbytes(PICTURE // 4) + bytes(PICTURE - PICTURE // 4)
        self.sums.append("%08x" % zlib.crc32(self.now))
        return msg("K", zlib.compress(self.now))

    def change(self):
        flip = bytearray(PICTURE)
        for _ in range(self.r.choice([1, 50, 2000])):
            flip[self.r.randrange(PICTURE)] = self.r.randrange(1, 256)
        self.now = bytes(a ^ b for a, b in zip(self.now, flip))
        self.sums.append("%08x" % zlib.crc32(self.now))
        return msg("C", zlib.compress(bytes(flip)))


class Server:
    """Each connection to the stream gets the next of `shows`: a function that's given the socket. Sounds come from a dict."""
    def __init__(self, shows, sounds={}, slow={}, listed=None, port=0):
        self.shows, self.sounds, self.slow, self.asked = list(shows), sounds, slow, []
        self.listed = list(sounds) if listed is None else listed
        self.s = socket.create_server(("127.0.0.1", port))
        self.port, self.streams = self.s.getsockname()[1], []
        threading.Thread(target=self.run, daemon=True).start()

    def run(self):
        while True:
            try:
                line, _ = self.s.accept()
            except OSError:
                return
            threading.Thread(target=self.serve, args=(line,), daemon=True).start()

    def serve(self, line):
        try:
            head = b""
            while b"\r\n\r\n" not in head:
                head += line.recv(4096) or b"\r\n\r\n"
            path = head.split()[1].decode()
            self.asked.append(path)
            line.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            if path.startswith("/stream.bin"):
                self.streams.append(time.monotonic())
                if not self.shows:
                    time.sleep(60)
                show = self.shows.pop(0)
                if isinstance(show, bytes):
                    return line.sendall(show)
                line.sendall(b"HTTP/1.0 200 OK\r\nContent-Type: application/octet-stream\r\n\r\n")
                return show(line)
            name = urllib.parse.unquote(path[8:-4])
            body = json.dumps([dict(name=n, url="/sounds/" + urllib.parse.quote(n) + ".wav") for n in self.listed]).encode() if path == "/sounds.json" else self.sounds.get(name)
            time.sleep(self.slow.get(name, 0))
            line.sendall(b"HTTP/1.0 200 OK\r\nContent-Length: %d\r\n\r\n" % len(body) + body if body else b"HTTP/1.0 404 no\r\nContent-Length: 2\r\n\r\n{}")
        except OSError:
            pass
        finally:
            line.close()


class Pretend:
    def __init__(self, port, *options):
        self.lines, self.t0 = [], time.monotonic()
        self.p = subprocess.Popen([PROGRAM, "127.0.0.1", str(port), *options], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        threading.Thread(target=self.read, daemon=True).start()

    def read(self):
        for l in self.p.stdout:
            self.lines.append((time.monotonic(), *l.rstrip("\n").split(" ", 1)))

    def all(self, what):
        return [l[2] for l in list(self.lines) if l[1] == what]

    def wait(self, true, seconds=10, why=""):
        end = time.monotonic() + seconds
        while not true():
            assert time.monotonic() < end, f"waited {seconds} s for {why or 'it'}: {self.lines[-6:]}"
            assert self.p.poll() is None, self.p.stderr.read()[-3000:]
            time.sleep(.01)

    def level(self):
        l = self.all("level")
        return int(l[-1].split()[1]) if l else 0

    def end(self):
        self.p.terminate()
        code = self.p.wait(20)
        err = self.p.stderr.read()
        assert code == 0 and not err, f"ended with {code}: {err[-3000:]}"


def is_part(some, of):                                     # in the same order, with some left out
    it = iter(of)
    return all(x in it for x in some)


def test_every_picture_right():
    pics = Pictures(1)
    def show(line):
        all = b"".join([pics.whole()] + [pics.whole() if i % 40 == 39 else pics.change() for i in range(150)] + STILL)
        while all:                                          # cut up anyhow
            n = pics.r.choice([1, 2, 3, 100, 1460, 20000]); line.sendall(all[:n]); all = all[n:]
        time.sleep(30)
    p = Pretend(Server([show]).port)
    p.wait(lambda: len(p.all("every")) >= 151)
    p.wait(lambda: p.all("shown")[-1:] == pics.sums[-1:])
    assert p.all("every") == pics.sums
    assert is_part(p.all("shown"), pics.sums)
    p.end()


def test_slow_screen_is_never_behind():
    pics = Pictures(2)
    done = []
    def show(line):
        line.sendall(pics.whole())
        for _ in range(100):
            time.sleep(.02); line.sendall(pics.change())
        done.append(time.monotonic()); time.sleep(30)
    p = Pretend(Server([show]).port, "slow=150", "quiet")
    p.wait(lambda: done and p.all("shown")[-1] == pics.sums[-1])
    assert time.monotonic() - done[0] < .5, "it was behind"
    assert p.all("every") == pics.sums and is_part(p.all("shown"), pics.sums) and len(p.all("shown")) < 30
    p.end()


def test_nonsense_and_back_again():
    pics = Pictures(3)
    good = lambda: pics.whole() + pics.change()
    def then(bad, hold=False):
        def show(line):
            line.sendall(good()); time.sleep(.05); line.sendall(bad() if callable(bad) else bad)
            if hold: time.sleep(30)
        return show
    half = lambda: msg("K", zlib.compress(bytes(PICTURE)))[:-7]
    bent = msg("K", bytes(300))
    shows = [then(b"X\0\1x", True), then(msg("C", zlib.compress(bytes(100))), True), then(bent, True), then(half), lambda l: l.sendall(msg("C", zlib.compress(bytes(PICTURE)))),
             b"HTTP/1.0 503 no\r\n\r\n", b"nonsense\r\n\r\n", b"", lambda l: (l.sendall(good()), time.sleep(30))]
    n = len(shows)
    server = Server(shows)
    p = Pretend(server.port, "retry=100")
    p.wait(lambda: len(server.streams) == n and p.all("shown")[-1:] == pics.sums[-1:])
    assert p.all("every") == pics.sums
    said = " / ".join(p.all("trouble"))
    for words in ("a letter that isn't one of those", "not a picture", "hung up", "a change, with no picture to change", "HTTP 503", "isn't a web server"):
        assert words in said, f"{words!r} isn't in {said!r}"
    assert p.all("trouble")[-1] == ""
    p.end()


def test_silence():
    pics = Pictures(4)
    def quiet(line): line.sendall(pics.whole()); time.sleep(30)
    def alive(line):
        line.sendall(pics.whole())
        for _ in range(12): time.sleep(.25); line.sendall(b"C\0\0")
        line.sendall(pics.change()); time.sleep(30)
    server = Server([quiet, alive])
    p = Pretend(server.port, "silence=700", "retry=300")
    p.wait(lambda: len(p.all("every")) == 3)
    gap = server.streams[1] - server.streams[0]
    assert .9 < gap < 1.6, gap
    assert len(server.streams) == 2, "it hung up on one that was still there"
    assert "it's gone quiet" in p.all("trouble")
    p.end()


def test_no_server_yet():
    s = socket.create_server(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    p = Pretend(port, "retry=200")
    p.wait(lambda: any("doesn't answer" in t for t in p.all("trouble")))
    pics = Pictures(5)
    Server([lambda l: (l.sendall(pics.whole()), time.sleep(30))], port=port)
    p.wait(lambda: p.all("shown") == pics.sums, 3)
    p.end()


def test_one_voice_three_effects_and_one_under():
    sounds = {"One": wav(1, 1.5), "Two é/2": wav(2, .8), "E1": wav(4, 5), "E2": wav(8, 5, 11127), "E3": wav(16, 5, 44100, 16), "E4": wav(32, 5), "Round": wav(64, .1)}
    pics, go = Pictures(6), queue.Queue()
    def show(line):
        line.sendall(pics.whole())
        while True:
            line.sendall(go.get())
    server = Server([show, lambda l: (l.sendall(pics.whole()), time.sleep(30))], sounds)
    p = Pretend(server.port, "retry=200")
    p.wait(lambda: p.all("kept")[-1:] == ["7"])
    def say(*what, level, soon=1.0):
        go.put(b"".join(msg(l, n.encode()) for l, n in what))
        p.wait(lambda: p.level() == level, soon, f"{what} to be {level}, not {p.level()}")
    asked = len(server.asked)
    say(("S", "One"), level=1)
    say(("S", "Two é/2"), level=2)                          # cuts it off
    p.wait(lambda: p.level() == 0, 1.2)                     # and it ends by itself
    say(("M", "Round"), level=64)
    say(("E", "E1"), ("E", "E2"), level=64 + 12)
    say(("S", "One"), ("E", "E3"), level=64 + 28 + 1)
    say(("E", "E4"), level=64 + 8 + 16 + 32 + 1)            # the first effect goes
    say(("M", "Round"), level=64 + 8 + 16 + 32 + 1)         # it was already
    say(("E", ""), level=64 + 1)
    p.wait(lambda: p.level() == 64, 2)
    say(("M", ""), level=0)
    assert len(server.asked) == asked, "they were all here already"
    say(("M", "Round"), ("E", "E1"), level=68)
    go.put(b"X\0\0")                                     # and the connection's lost
    p.wait(lambda: p.level() == 0, 1)
    p.wait(lambda: len(server.streams) == 2, 2)
    p.end()


def test_sounds_that_arent_here_yet():
    sounds = {"Quick": wav(1, .5), "Late": wav(2, .5), "Old": wav(4, .5), "New": wav(8, .5), "Round": wav(16, .2), "Gone": wav(32, .5)}
    pics = Pictures(7)
    def show(line):
        line.sendall(pics.whole()); time.sleep(.3)
        line.sendall(msg("S", b"Quick")); time.sleep(.9)    # it isn't on the list, so it has to be fetched
        line.sendall(msg("S", b"Late")); time.sleep(.9)     # takes too long: never heard
        line.sendall(msg("S", b"Old") + msg("S", b"New")); time.sleep(.9)          # only the last
        line.sendall(msg("E", b"Gone") + msg("E")); time.sleep(.5)                 # and they've gone on
        line.sendall(msg("S", b"Nobody has this one"))
        line.sendall(msg("M", b"Round")); time.sleep(1)     # late, but it does start
        line.sendall(msg("S", b"Late")); time.sleep(30)     # and now it's here
    server = Server([show], sounds, slow=dict(Late=.6, Old=.1, Gone=.1, Round=.6), listed=[])
    p = Pretend(server.port)
    p.wait(lambda: p.level() == 18, 9)
    heard = [int(l.split()[1]) for l in p.all("level")]
    assert heard == [1, 0, 8, 0, 16, 18], heard
    p.end()


def test_room_for_sounds():
    sounds = {f"n{i}": wav(i + 1, .5, 20000) for i in range(6)}             # 10,000 bytes each
    pics = Pictures(8)
    def show(line):
        line.sendall(pics.whole()); time.sleep(.7)
        for i in (0, 5, 0, 4, 0): line.sendall(msg("S", b"n%d" % i)); time.sleep(.15)
        time.sleep(30)
    server = Server([show], sounds)
    p = Pretend(server.port, "room=35000")
    p.wait(lambda: len([l for l in p.all("level")]) >= 5)
    assert max(map(int, p.all("kept"))) == 3
    assert server.asked.count("/sounds/n0.wav") == 1, "the one that's used the most was thrown out"
    p.end()


def free_port(kind=socket.SOCK_STREAM):
    with socket.socket(socket.AF_INET, kind) as s:
        s.bind(("127.0.0.1", 0)); return s.getsockname()[1]


def ask(port, what, body=None, host="127.0.0.1", **headers):
    """(code, headers and all, the page)"""
    with socket.create_connection(("127.0.0.1", port), 5) as s:
        head = "".join(f"{k}: {v}\r\n" for k, v in headers.items()) + (f"Content-Length: {len(body)}\r\n" if body is not None else "")
        s.sendall(f"{'GET' if body is None else 'POST'} {what} HTTP/1.1\r\nHost: {host}\r\n{head}\r\n{body or ''}".encode())
        got = b""
        try:
            while some := s.recv(4096):
                got += some
        except ConnectionResetError:                        # hung up on
            pass
    head, _, page = got.decode().partition("\r\n\r\n")
    return int(head.split()[1]) if head else 0, head, page


def lookup(port, name, kind=1):
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.settimeout(2)
        s.sendto(b"\x12\x34\1\0\0\1\0\0\0\0\0\0" + b"".join(bytes([len(w)]) + w.encode() for w in name.split(".")) + b"\0" + struct.pack(">HH", kind, 1), ("127.0.0.1", port))
        return s.recv(512)


def test_setting_up_from_nothing():
    web, dns = free_port(), free_port(socket.SOCK_DGRAM)
    pics = Pictures(9)
    server = Server([lambda l: (l.sendall(pics.whole()), time.sleep(30))])
    dead = free_port()
    p = Pretend(dead, "screens", "retry=100", f"http={web}", f"dns={dns}", "patience=1000,700,1000,300,1000")
    p.wait(lambda: p.all("look") == ["HOTSPOT"])
    assert p.all("radio") == ["hotspot Mac SE abcd2345ef"] and len(p.all("shown")) == 1
    # A telephone comes, and looks whether there's an internet
    assert lookup(dns, "captive.apple.com")[-4:] == bytes([127, 0, 0, 1])
    code, head, _ = ask(web, "/hotspot-detect.html", host="captive.apple.com")
    assert code == 302 and "Location: http://127.0.0.1/\r\n" in head
    code, _, page = ask(web, "/")
    assert code == 200 and "Home é" in page and "<script>" not in page and "&#60;script&#62;" in page and 'It&#39;s &#34;me&#34;' in page
    assert "opensesame" not in page, "it gives the password away"
    # Other people's pages can't, and nonsense doesn't
    assert ask(web, "/save", "wifi=X&server=a", Origin="http://evil.example")[0] == 403
    assert ask(web, "/save", "wifi=X&password=short&server=a")[0] == 400
    assert ask(web, "/save", "wifi=X&server=a", host="evil.example")[0] == 403
    assert ask(web, "/x" * 5000)[0] == 0
    with socket.create_connection(("127.0.0.1", web)) as idle:             # says nothing at all, and doesn't hold it up for long
        idle.sendall(b"GET"); t = time.monotonic(); assert ask(web, "/")[0] == 200 and time.monotonic() - t < 4
    assert len(p.all("radio")) == 1
    form = lambda password: urllib.parse.urlencode(dict(wifi="Home é", other="", password=password, server=f"127.0.0.1:{server.port}"))
    shown = len(p.all("shown"))
    assert ask(web, "/save", form("wrongwrong"), Origin="http://127.0.0.1")[0] == 200
    p.wait(lambda: len(p.all("shown")) == shown + 2, why="'Trying', then 'Couldn't join'")
    assert "save" not in " ".join(p.all("radio"))
    code, _, page = ask(web, "/save", form("opensesame"))
    assert code == 200 and "Now look at the Mac" in page
    end = time.monotonic() + 5
    while p.p.poll() is None and time.monotonic() < end: time.sleep(.01)
    assert p.all("radio")[-2:] == [f"save Home é/opensesame/127.0.0.1/{server.port}", "restart"], p.all("radio")
    p.end()


def test_starting_up():
    pics = Pictures(11)
    def show(line):
        line.sendall(pics.whole()); time.sleep(.5); line.sendall(pics.change() + pics.change()); time.sleep(30)
    p = Pretend(Server([show]).port, "screens", "wifi=Home é", "boot=500,400,600")
    p.wait(lambda: "SERVER" in p.all("look"))
    p.wait(lambda: p.all("shown")[-1] == pics.sums[-1], 2)
    # The Happy Mac, then with one icon, then with two, and only then the server's, and the newest one at that
    assert p.all("look") == ["HAPPY", "SERVER"] and len(p.all("shown")) == 4 and pics.sums[0] not in p.all("shown"), p.all("shown")
    at = [l[0] for l in p.lines if l[1] == "shown"]
    assert .4 < at[1] - at[0] < .9 and .35 < at[2] - at[1] < .8 and .55 < at[3] - at[2] < 1, at
    p.end()


def test_happy_mac_then_the_trouble_then_the_picture():
    web, port = free_port(), free_port()
    p = Pretend(port, "screens", "wifi=Home é", "retry=100", f"http={web}", "patience=1000,700,1000,300,1200")
    p.wait(lambda: p.all("look") == ["HAPPY"])
    assert ask(web, "/")[0] == 0, "nobody should see the page while all's well"
    p.wait(lambda: p.all("look") == ["HAPPY", "TROUBLE"])
    code, _, page = ask(web, "/")
    assert code == 200 and "Wi-Fi" not in page and f"127.0.0.1:{port}" in page
    assert ask(web, "/", host="something.else")[0] == 403
    pics = Pictures(10)
    s = Server([lambda l: (l.sendall(pics.whole()), time.sleep(.5)), b"HTTP/1.0 500 no\r\n\r\n", b"HTTP/1.0 500 no\r\n\r\n", b"HTTP/1.0 500 no\r\n\r\n", b"HTTP/1.0 500 no\r\n\r\n",
                b"HTTP/1.0 500 no\r\n\r\n", b"HTTP/1.0 500 no\r\n\r\n", lambda l: (l.sendall(pics.whole() + pics.change()), time.sleep(30))], port=port)
    p.wait(lambda: p.all("look")[2:] == ["SERVER", "KEEP", "TROUBLE", "SERVER"], 5, "KEEP, then TROUBLE at once for a 500, then SERVER")
    p.wait(lambda: p.all("shown")[-1] == pics.sums[-1], 2)
    assert ask(web, "/")[0] == 0
    p.end()


tests = [(n, f) for n, f in globals().items() if n.startswith("test_") and (len(sys.argv) < 3 or sys.argv[2] in n)]
def run(t):
    try:
        t[1](); return t[0], None
    except BaseException as e:
        return t[0], f"{type(e).__name__}: {e}"
with concurrent.futures.ThreadPoolExecutor(len(tests)) as pool:             # they mostly wait
    results = list(pool.map(run, tests))
for name, wrong in results:
    print(f"  {'WRONG' if wrong else 'ok   '}  {name}{': ' + wrong if wrong else ''}")
print("PASS" if not any(w for _, w in results) else "FAIL")
sys.stdout.flush()
os._exit(any(bool(w) for _, w in results))
