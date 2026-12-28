"""The screens an ESP32 draws by itself. The QR code against the display service's own, which telephones read, and that nothing runs out of its box.
Leaves build/screens.png to look at."""
import os, random, subprocess, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE + "/../bs-mac-display-service")
import numpy as np
from PIL import Image
import qr

parts, draw = sys.argv[1:3]
r, wrong = random.Random(3), 0
texts = ["WIFI:T:WPA;S:Mac SE;P:abcd2345ef;;", "a", "é♥", "x" * 17, "x" * 18, "x" * 106] + ["".join(chr(r.randrange(33, 127)) for _ in range(r.randrange(1, 107))) for _ in range(60)]
for t in texts:
    got = subprocess.run([parts, t], capture_output=True, text=True, check=True).stdout.split()
    wrong += [[int(c) for c in l] for l in got] != qr.code(t).astype(int).tolist()
wrong += subprocess.run([parts, "x" * 107], capture_output=True, check=True).stdout != b""
print(f"  {len(texts)} QR codes, {wrong} different")

data = subprocess.run([draw], capture_output=True, check=True).stdout
shots = np.unpackbits(np.frombuffer(data, np.uint8)).reshape(-1, 342, 512).astype(bool)
desk = np.indices((342, 512)).sum(0) % 2 == 0
spilled = 0
happy, shots = shots[:3], shots[2:]                           # the rest are boxes
for k, s in enumerate(shots[1:], 1):
    ys, xs = np.nonzero(s != desk)
    y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
    box = s[y0:y1 + 1, x0:x1 + 1]
    # inside the thick line there's a white edge all around, so no words touch it
    inner = box[5:-5, 5:-5]
    clean = inner[:6].all() and inner[-6:].all() and inner[:, :6].all() and inner[:, -6:].all()
    if k < len(shots) - 1 and not (clean and y0 >= 3 and x0 >= 3 and y1 <= 338 and x1 <= 508):
        spilled += 1; print(f"  WRONG  screen {k} runs out of its box")
Image.fromarray(np.vstack([np.hstack([np.pad(shots[i], 4) for i in row]) for row in ((0, 1), (2, 3), (4, 13))])).save(HERE + "/build/screens.png")
Image.fromarray(np.hstack([np.pad(s, 4) for s in happy])).save(HERE + "/build/startup.png")
same = (happy[0] == happy[1])[:280].all() and (happy[1] == happy[2])[:280].all() and (happy[0] != happy[1]).any() and (happy[1] != happy[2]).any()
wrong += not same                                           # the icons are at the bottom, and touch nothing else
print(f"  {len(shots) + 2} screens, {spilled} spilled")
print("FAIL" if wrong or spilled else "PASS"); sys.exit(bool(wrong or spilled))
