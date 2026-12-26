"""Sending things to our two ntfy.sh topics, for whoever's on the same network: a notice for the Notice Board, or a flight to follow. And the page to do it from.

../ntfybs does the same from a terminal. What can go in a notice is in docs/noticeboard.md."""
import datetime as dt
import html
import json

import net
from feeds import message, tracker
from places import today

NTFY = "https://ntfy.sh/"                                   # with the topic in the message, and not in the address
FONTS = "New York", "Chicago", "Geneva", "Monaco", "Venice", "London", "Athens", "San Francisco", "Toronto", "Los Angeles"
LONG = 4000                                                 # letters in a notice, a little under ntfy's own limit

LOOK = """<!DOCTYPE html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>%s</title><style>
*{box-sizing:border-box}body{font:16px/1.45 Geneva,Verdana,sans-serif;margin:0;padding:1.2em;color:#000;background:#fff conic-gradient(#000 25%%,#fff 0 50%%,#000 0 75%%,#fff 0) 0 0/2px 2px}
section{max-width:30em;margin:0 auto 1.5em;background:#fff;border:1px solid #000;box-shadow:2px 2px 0 #000}
h1{font:bold 16px Chicago,Geneva,Verdana,sans-serif;text-align:center;margin:0;padding:3px;border-bottom:1px solid #000;background:repeating-linear-gradient(#fff 0 2px,#000 2px 3px)}
h1 span{background:#fff;padding:0 .6em}form,.in{padding:1em}label{display:block;margin:0 0 .8em}
input,select,textarea{font:inherit;width:100%%;border:1px solid #000;border-radius:0;background:#fff;color:#000;padding:.35em;display:block}
.two{display:flex;gap:1em}.two>*{flex:1;min-width:0}button{font:bold 16px Chicago,Geneva,Verdana,sans-serif;border:2px solid #000;border-radius:9px;background:#fff;color:#000;padding:.35em 1.4em}
button:active{background:#000;color:#fff}small{display:block}.row{display:flex;justify-content:space-between;align-items:center;gap:1em;padding:.5em 0;border-bottom:1px dotted #000}.row form{padding:0}
</style>%s</html>"""
FORMS = """%s<section><h1><span>Follow a Flight</span></h1><form method="post" action="/v1/flights">
<div class="two"><label>Day it leaves<input type="date" name="date" required min="%s"></label><label>Time, if you know it<input type="time" name="time"></label></div>
<div class="two"><label>Flight<input name="flight" required maxlength="8" placeholder="UA131" autocapitalize="characters" autocomplete="off"></label><label>Note<input name="note" maxlength="60" placeholder="Bee Return"></label></div>
<button>Follow</button><small><br>The day and time where it leaves, as on the ticket.</small></form>%s</section>
<section><h1><span>Notice Board</span></h1><form method="post" action="/v1/notices">
<label>Title<input name="title" maxlength="100"></label><label>Message<textarea name="text" rows="4" required maxlength="4000"></textarea></label>
<div class="two"><label>How loud<select name="priority"><option value="3">Usual<option value="4">Pops up<option value="5">Emergency</select></label><label>Typeface<select name="font"><option value="">New York%s</select></label></div>
<div class="two"><label>Picture<input name="icon" maxlength="40" placeholder="moof" autocapitalize="none"></label><label>Link<input type="url" name="click" maxlength="270"></label></div>
<button>Post</button></form></section>"""


class Wrong(ValueError):
    """Something to fix, in words for whoever filled it in."""


def _send(topic, **what):
    if not topic:
        raise Wrong("There\u2019s no topic for that in settings.env.")
    net.get(NTFY, 15, headers={"Content-Type": "application/json"}, body=json.dumps(dict(topic=topic, **{k: v for k, v in what.items() if v})).encode())


def flight(form):
    """Follow a flight. form: date, time, flight and note, as words. Returns it as we'll have read it."""
    date, time, name, note = (" ".join((form.get(k) or "").split()) for k in ("date", "time", "flight", "note"))
    text = " ".join(filter(None, (date.replace("-", "/"), time, "".join(name.split()), note[:60])))
    f = tracker.read(text, today())
    if not f:
        raise Wrong("That needs a day, such as 2027/02/06, and a flight, such as UA131.")
    if time and not f["time"]:
        raise Wrong("That time should look like 18:45 or 6:45pm.")
    if f["date"] < (today() - dt.timedelta(1)).isoformat():
        raise Wrong("That day\u2019s over.")
    _send(tracker.topic(), message=text)
    return f


def notice(form):
    """Put something on the Notice Board. form: title, text, priority, font, icon, click."""
    said = {k: (form.get(k) or "").strip() for k in ("title", "text", "priority", "font", "icon", "click")}
    if not said["text"]:
        raise Wrong("It has to say something.")
    if len(said["text"]) > LONG or said["click"] and not said["click"].lower().startswith(("http://", "https://")) or said["priority"] not in ("", "1", "2", "3", "4", "5"):
        raise Wrong("It\u2019s too long, or that isn\u2019t a web address.")
    tags = [f"{k}={said[k][:40].replace(',', ' ')}" for k in ("icon", "font") if said[k]]
    _send(message.topic(), title=said["title"][:100], message=said["text"], priority=int(said["priority"] or 3), tags=tags, click=said["click"][:270])
    return dict(posted=True)


def page(following, told=""):
    """following: the flights we have. told: what to say about what was just sent."""
    rows = "".join(f'<div class="row"><span><b>{html.escape(f["note"] or f["flight"])}</b><br>{html.escape(f["flight"])}, {dt.date.fromisoformat(f["date"]):%a %b %-d}</span>'
                   f'<form method="post" action="/v1/flights/delete/{html.escape(f["id"])}"><button>Drop</button></form></div>' for f in following)
    told = told and f'<section><div class="in" role="status">{html.escape(told)}</div></section>'
    return (LOOK % ("Post to the Macintosh", FORMS % (told, today().isoformat(), rows and f'<div class="in">{rows}</div>', "".join(f"<option>{f}" for f in FONTS[1:])))).encode()
