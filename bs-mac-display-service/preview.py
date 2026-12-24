#!/usr/bin/env python3
"""See the scenes on a PC, pixel for pixel, before there's any hardware.

  python3 bs-mac-display-service/preview.py                 all scenes, in a window
  python3 bs-mac-display-service/preview.py radar           just one
  python3 bs-mac-display-service/preview.py --out           write PNG, MP4 and clip files to bs-mac-display-service/out/
  python3 bs-mac-display-service/preview.py --show          write the whole show, changes and all, to bs-mac-display-service/out/show.mp4
  python3 bs-mac-display-service/preview.py --sample        use made-up planes and prices, and no news
  python3 bs-mac-display-service/preview.py radar --when 2026-11-27T12:00    an old storm (UTC)

The data comes from the data service, on this computer unless --data or $MAC_DATA says otherwise:

  python3 bs-mac-display-service/preview.py --data http://thinkcentre.local:8342
  python3 bs-mac-display-service/preview.py --data some/folder

In the window: space pauses, left/right change scene, s saves a picture,
z changes size, l locks on the scene, r fetches again, q quits.
"""
import argparse
import datetime as dt
import os
import subprocess
import sys
import time

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import feeds
import transitions
from screen import W, H, FRAME_BYTES, pack
from show import SCENES, Show

OUT = os.path.join(HERE, "out")


def write(scene):
    os.makedirs(OUT, exist_ok=True)
    frames = [scene.frame(i) for i in range(scene.frames)]
    for f in frames:
        assert f.shape == (H, W) and f.dtype == bool
    base = os.path.join(OUT, scene.name)
    Image.fromarray(frames[-1]).save(base + ".png")
    with open(base + ".clip", "wb") as f:   # raw frames, as the ESP32 might store them
        for fr in frames:
            f.write(pack(fr))
    assert os.path.getsize(base + ".clip") == FRAME_BYTES * len(frames)
    print(f"{scene.name}: {len(frames)} frames, {FRAME_BYTES * len(frames) / 1e6:.2f} MB raw")
    if len(frames) > 1:
        movie(base + ".mp4", frames, scene.fps)


SHOW = {"atc": 25, "radar": 28}                             # seconds in --show, if not 5: long enough to get around


def film(scenes, seconds=5, fps=60):
    """One movie of every scene in turn, with the changes between them. Ends where it began."""
    def play():
        for k, s in enumerate(scenes):
            n = SHOW.get(s.name, seconds) if s.frames > 1 else 3
            for i in range(n * fps):
                f = s.frame(i * s.fps // fps % s.frames)
                yield f
            new = scenes[(k + 1) % len(scenes)]
            for g in transitions.change(s, f, new, new.frame(0)):
                yield from [g] * (fps // transitions.FPS)
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, "show.mp4")
    movie(path, play(), fps)
    print("wrote", path)


def movie(path, frames, fps):
    p = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "gray", "-s", f"{W}x{H}",
         "-r", str(fps), "-i", "-", "-vf", "scale=iw*2:ih*2:flags=neighbor",
         "-pix_fmt", "yuv420p", "-crf", "12", path], stdin=subprocess.PIPE)
    for f in frames:
        p.stdin.write((f * np.uint8(255)).tobytes())
    p.communicate()
    if p.returncode:
        raise SystemExit("ffmpeg failed")


def window(show):
    import tkinter as tk
    try:
        from PIL import ImageTk
    except ImportError:
        ImageTk = None      # works without it (Debian: python3-pil.imagetk), but slower
    root = tk.Tk()
    root.title("Mac SE")
    root.configure(bg="black")
    label = tk.Label(root, bd=0, bg="black")
    label.pack(padx=24, pady=24)
    label.image = None
    st = dict(zoom=2, due=time.time())

    def key(e):
        k = e.keysym.lower()
        if k in ("q", "escape"): root.destroy()
        elif k == "space": show.paused = not show.paused
        elif k == "right": show.go(1)
        elif k == "left": show.go(-1)
        elif k == "l": show.lock()
        elif k == "z": st["zoom"] = st["zoom"] % 3 + 1
        elif k == "r": show.again()
        elif k == "s":
            os.makedirs(OUT, exist_ok=True)
            path = os.path.join(OUT, time.strftime("shot_%Y%m%d_%H%M%S.png"))
            Image.fromarray(show.shown).save(path); print("saved", path)

    def tick():
        t0 = time.time()
        f, delay = show.tick()
        z = st["zoom"]
        big = (f * np.uint8(255)).repeat(z, 0).repeat(z, 1)
        if ImageTk:
            if label.image is None or label.image.width() != W * z:
                label.image = ImageTk.PhotoImage("L", (W * z, H * z))
                label.configure(image=label.image)
            label.image.paste(Image.fromarray(big))
        else:
            label.image = tk.PhotoImage(data=b"P5 %d %d 255\n" % (W * z, H * z) + big.tobytes())
            label.configure(image=label.image)
        # aim for the next frame's time, not "a while from now", so it can't drift slow
        st["due"] = max(st["due"] + delay, t0)
        root.after(max(1, round((st["due"] - time.time()) * 1000)), tick)

    root.bind("<Key>", key)
    tick()
    root.mainloop()


ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("scenes", nargs="*", metavar="scene", help=", ".join(SCENES) + " (default: all)")
ap.add_argument("--out", action="store_true")
ap.add_argument("--show", action="store_true")
ap.add_argument("--sample", action="store_true")
ap.add_argument("--data", help="the data service's address, or its folder")
ap.add_argument("--when", type=lambda s: dt.datetime.fromisoformat(s).replace(tzinfo=dt.timezone.utc),
                help="UTC time for the moon, radar and history")

if __name__ == "__main__":
    a = ap.parse_args()
    feeds.WHERE = a.data or feeds.WHERE
    names = a.scenes or list(SCENES)
    if set(names) - set(SCENES):
        ap.error("scenes are: " + ", ".join(SCENES))

    def make(n):
        try:
            return SCENES[n](sample=a.sample, when=a.when)
        except feeds.Nothing:                               # no storms, no music: make some up
            return SCENES[n](sample=True, when=a.when)
    if a.show:
        film([make(n) for n in names])
    elif a.out:
        for n in names:
            write(make(n))
    else:
        window(Show(names, a.sample, a.when))
