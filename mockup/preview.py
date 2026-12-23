#!/usr/bin/env python3
"""See the scenes on a PC, pixel for pixel, before there's any hardware.

  python3 mockup/preview.py                 all scenes, in a window
  python3 mockup/preview.py radar           just one
  python3 mockup/preview.py --out           write PNG, MP4 and clip files to mockup/out/
  python3 mockup/preview.py --show          write the whole show, changes and all, to mockup/out/show.mp4
  python3 mockup/preview.py --sample        use made-up planes and prices, and no news
  python3 mockup/preview.py radar --when 2026-11-27T12:00    an old storm (UTC)

In the window: space pauses, left/right change scene, s saves a picture,
z changes size, r fetches again, q quits.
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
import transitions
from screen import W, H, FRAME_BYTES, pack
from scenes.adventure import Adventure
from scenes.gazette import Gazette
from scenes.moof import Moof
from scenes.moon import Moon
from scenes.notice import Notice
from scenes.plane import Plane
from scenes.radar import Radar
from scenes.ransom import Ransom
from scenes.stocks import Stocks
from scenes.toasters import Toasters
from scenes.traffic import Traffic
from scenes.train import Train

SCENES = {"moon": Moon, "gazette": Gazette, "radar": Radar, "moof": Moof, "plane": Plane, "train": Train,
          "notice": Notice, "ransom": Ransom, "toasters": Toasters, "adventure": Adventure,
          "traffic": Traffic, "stocks": Stocks}
SECONDS = {"moon": 8, "gazette": 15, "radar": 15, "moof": 18, "plane": 11, "train": 20,
           "notice": 10, "ransom": 14, "toasters": 21, "adventure": 26, "traffic": 56, "stocks": 18}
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


SHOW = {"traffic": 25}                                      # seconds in --show, if not 5: long enough to zoom in


def show(scenes, seconds=5, fps=60):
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


def window(names, make):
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
    print("fetching...")
    st = dict(scenes=[make(n) for n in names], k=0, i=0, zoom=2, paused=False, start=time.time(),
              shown=np.zeros((H, W), bool), change=None, due=time.time())

    def go(step):
        old = st["scenes"][st["k"]]
        was = old.frame(0) if st["change"] else st["shown"]       # already changing: skip ahead
        st.update(k=(st["k"] + step) % len(names), i=0)
        if getattr(st["scenes"][st["k"]], "fresh", False):
            st["scenes"][st["k"]] = make(names[st["k"]])
        new = st["scenes"][st["k"]]
        st["change"] = transitions.change(old, was, new, new.frame(0))

    first = st["scenes"][0]
    st["change"] = transitions.opening(first, first.frame(0))

    def key(e):
        k = e.keysym.lower()
        if k in ("q", "escape"): root.destroy()
        elif k == "space": st["paused"] = not st["paused"]
        elif k == "right": go(1)
        elif k == "left": go(-1)
        elif k == "z": st["zoom"] = st["zoom"] % 3 + 1
        elif k == "r": st["scenes"][st["k"]] = make(names[st["k"]]); st["i"] = 0
        elif k == "s":
            os.makedirs(OUT, exist_ok=True)
            path = os.path.join(OUT, time.strftime("shot_%Y%m%d_%H%M%S.png"))
            Image.fromarray(st["shown"]).save(path); print("saved", path)

    def tick():
        t0 = time.time()
        s = st["scenes"][st["k"]]
        f = next(st["change"], None) if st["change"] else None
        delay = 1 / transitions.FPS
        if f is None:
            if st["change"]:
                st.update(change=None, start=time.time())
            f = s.frame(st["i"] % s.frames)
            delay = 1 / max(s.fps, 10)
        if not st["change"] and not st["paused"]:
            st["i"] += 1
            if len(names) > 1 and time.time() - st["start"] > SECONDS[s.name]:
                go(1)
        st["shown"] = f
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
ap.add_argument("--when", type=lambda s: dt.datetime.fromisoformat(s).replace(tzinfo=dt.timezone.utc),
                help="UTC time for the moon and radar")

if __name__ == "__main__":
    a = ap.parse_args()
    names = a.scenes or list(SCENES)
    if set(names) - set(SCENES):
        ap.error("scenes are: " + ", ".join(SCENES))
    make = lambda n: SCENES[n](sample=a.sample, when=a.when)
    if a.show:
        show([make(n) for n in names])
    elif a.out:
        for n in names:
            write(make(n))
    else:
        window(names, make)
