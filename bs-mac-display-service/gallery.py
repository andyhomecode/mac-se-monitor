"""Every picture that a notice can ask for by name, on a web page: to look through, or for the posting page to pick one from.

The posting page (bs-data-service/post.py) opens it in a frame. A press on a picture tells that page its name, and nothing else."""
import functools
import html
import io
import urllib.parse

import numpy as np
from PIL import Image

import clip
from scenes import notice

SIZE = 128                                                  # dots, the most they're wide and tall here
PAGE = """<!DOCTYPE html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Pictures for a Notice</title><style>
*{box-sizing:border-box}body{font:14px/1.3 Geneva,Verdana,sans-serif;margin:0;color:#000;background:#fff}
header{position:sticky;top:0;background:#fff;border-bottom:1px solid #000;padding:.7em 1em}input{font:inherit;font-size:16px;width:100%%;border:1px solid #000;border-radius:0;padding:.35em}
h2{font:bold 16px Chicago,Geneva,Verdana,sans-serif;margin:0;padding:1em 1em .3em}section div{display:grid;grid-template-columns:repeat(auto-fill,minmax(136px,1fr));gap:4px;padding:0 1em 1em}
button{font:inherit;color:#000;background:#fff;border:1px solid transparent;padding:4px;display:grid;grid-template-rows:%dpx auto;justify-items:center;align-items:center;gap:4px;cursor:pointer}
button:hover,button:focus-visible{border-color:#000;outline:0}button:active{filter:invert(1)}[hidden]{display:none}img{image-rendering:pixelated}.alone button{pointer-events:none}</style>
<header><input type="search" placeholder="Find" aria-label="Find a picture" autocomplete="off"></header>%s<script>
if (parent === window) document.body.className = "alone"    // there's nobody to tell
for (const b of document.querySelectorAll("button")) b.onclick = () => parent.postMessage({picture: b.dataset.name}, "*")
document.querySelector("input").oninput = e => {
  const want = e.target.value.toLowerCase().trim()
  for (const s of document.querySelectorAll("section")) {
    let any = false
    for (const b of s.querySelectorAll("button")) { b.hidden = !b.dataset.all.includes(want); any = any || !b.hidden }
    s.hidden = !any
  }
}
</script></html>"""


@functools.lru_cache(1)
def everything():
    """{section: {name: every name it has}}. One with a few names is there once, by its first."""
    out = {}
    for title, some in (("By Susan Kare", clip.CAIRO), ("Larger ones", clip.OTHERS)):
        found = {}
        for name in some:
            ink, mask = clip.icon(name)
            found.setdefault((ink.shape, ink.tobytes(), mask.tobytes()), []).append(name)
        out[title] = {names[0]: " ".join(names) for names in found.values()}
    called = lambda name: ("engraved " if clip.icon(name) else "") + name.replace("_", " ")
    out["Engravings, from the 1880s"] = {called(n): called(n) for n in notice.engravings()}
    return out


@functools.lru_cache(1)
def page():
    parts = ""
    for title, some in everything().items():
        rows = "".join(f'<button type="button" data-name="{html.escape(n)}" data-all="{html.escape(names)}"><img loading="lazy" src="/pictures/{urllib.parse.quote(n)}.png" alt="">{html.escape(n)}</button>'
                       for n, names in some.items())
        parts += f"<section><h2>{title}</h2><div>{rows}</div></section>"
    return PAGE % (SIZE, parts)


@functools.lru_cache(500)
def picture(name):
    """One of them, as a PNG. None if there's no such thing."""
    if not any(name in some for some in everything().values()):
        return None
    pic = clip.icon(name, SIZE * 3 // 4, SIZE * 3 // 4)
    if pic is None:                                         # not the one that keeps them, or it'd forget the board's
        ink = notice.engraving.__wrapped__(notice.asked(name), SIZE, SIZE)
    else:
        ink = pic[0] | ~pic[1]
    out = io.BytesIO()
    Image.fromarray(np.asarray(ink, bool)).save(out, "PNG")
    return out.getvalue()
