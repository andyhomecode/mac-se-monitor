"""The pretend ESP32 against the real display service. It goes through a relay here, which passes everything on untouched,
takes it apart by itself with Python's own zlib, and so knows what every picture should be, dot for dot.
    python3 test/test_real.py build/pretend thinkcentre 60
Only looks, and never presses a key. It does count as somebody watching, so the show wakes up."""
import socket, subprocess, sys, threading, time, urllib.request, zlib

program, host, seconds = sys.argv[1], sys.argv[2], float(sys.argv[3])
PORT, sums, seen, connections = 8343, [], {}, []


def take_apart():
    data, picture = b"", None
    while b"\r\n\r\n" not in data:
        data += (yield)
    data = data.split(b"\r\n\r\n", 1)[1]
    while True:
        while len(data) >= 3 and len(data) >= 3 + int.from_bytes(data[1:3], "big"):
            end = 3 + int.from_bytes(data[1:3], "big")
            letter, body, data = chr(data[0]), data[3:end], data[end:]
            seen[letter] = seen.get(letter, 0) + 1
            if letter in "KC" and body:
                body = zlib.decompress(body)
                assert len(body) == 21888
                picture = body if letter == "K" else (int.from_bytes(body, "big") ^ int.from_bytes(picture, "big")).to_bytes(21888, "big")
                sums.append("%08x" % zlib.crc32(picture))
        data += (yield)


def relay(line):
    ask = b""
    while b"\r\n\r\n" not in ask:
        ask += line.recv(4096)
    up = socket.create_connection((host, PORT), 20)
    up.sendall(ask)
    stream = b"/stream.bin" in ask.split(b"\r\n")[0]
    if stream:
        connections.append(time.monotonic())
        apart = take_apart(); next(apart)
    while some := up.recv(65536):
        if stream:
            apart.send(some)
        line.sendall(some)
    line.close()


def listen(s):
    while True:
        threading.Thread(target=relay, args=(s.accept()[0],), daemon=True).start()


s = socket.create_server(("127.0.0.1", 0))
threading.Thread(target=listen, args=(s,), daemon=True).start()
p = subprocess.Popen([program, "127.0.0.1", str(s.getsockname()[1])], stdout=subprocess.PIPE, text=True)
lines = []
reader = threading.Thread(target=lambda: lines.extend(l.split() for l in p.stdout), daemon=True); reader.start()
time.sleep(seconds)
p.terminate(); p.wait(10); reader.join(5)
every, shown = [l[1] for l in lines if l[0] == "every"], [l[1] for l in lines if l[0] == "shown"]
kept, troubles = [int(l[1]) for l in lines if l[0] == "kept"], [" ".join(l[1:]) for l in lines if l[0] == "trouble"]
same = every == sums[:len(every)] and len(sums) - len(every) <= 3          # it may have been cut off in the middle of the last
print(f"{len(every)} pictures in {seconds:.0f} s, {len(shown)} of them shown, {len(connections)} connection. Messages: {seen}. Sounds here: {kept[-1:]}. Troubles: {troubles}")
fine = same and len(every) > 5 and len(connections) == 1 and kept and kept[-1] > 10
print("PASS" if fine else "FAIL")
sys.exit(not fine)
