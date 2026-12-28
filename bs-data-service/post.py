"""Sending things to our ntfy.sh topics, for whoever's on the same network: a notice for the Notice Board, a flight to follow, or a lottery ticket. Or a stock to watch, which we keep ourselves. And the page to do it from.

../ntfybs does the same from a terminal. What can go in a notice is in docs/noticeboard.md."""
import datetime as dt
import html
import json

import net
import ticketform
from feeds import message, tickets, tracker, watched
from places import ZONE, today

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
button:active{background:#000;color:#fff}small{display:block}.row{display:flex;justify-content:space-between;align-items:center;gap:1em;padding:.5em 0;border-bottom:1px dotted #000}.row form{padding:0}.row>span{min-width:0;overflow-wrap:anywhere}
.row img{display:block;max-width:100%%;max-height:7em;margin:.3em 0;border:1px solid #000}.row+.all{padding:1em 0 0}form p{margin:0 0 1em}a{color:#000}dialog{padding:0;border:1px solid #000;box-shadow:2px 2px 0 #000;width:min(94vw,50em);height:86vh}dialog[open]{display:flex;flex-direction:column}dialog::backdrop{background:#0006}
iframe{border:0;flex:1;min-height:0}dialog form{padding:.7em 1em;border-top:1px solid #000;text-align:right}.up{display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid #000;padding-bottom:.5em}.up form{padding:0}button:disabled{color:#fff;-webkit-text-stroke:.5px #000}
</style>%s</html>"""
FORMS = """%s<section data-part="notices"><h1><span>Notice Board</span></h1><form method="post" action="/v1/notices">
<label>Title<input name="title" maxlength="100"></label><label>Message<textarea name="text" rows="4" required maxlength="4000"></textarea></label>
<div class="two"><label>How loud<select name="priority"><option value="3">Usual<option value="4">Pops up<option value="5">Emergency</select></label><label>Typeface<select name="font"><option value="">New York%s</select></label></div>
<div class="two"><div><label>Picture<input name="icon" maxlength="500" placeholder="moof" autocapitalize="none" autocomplete="off"></label></div><label>Link<input type="url" name="click" maxlength="270"></label></div>
<p><a id="see" target="_blank" hidden>See all the pictures</a><small>Or the web address of a photo. A link gets a QR code, and there\u2019s room for a picture with it.</small></p>
<button>Post</button></form><div class="in" id="notices">%s</div></section>
<section data-part="flights"><h1><span>Follow a Flight</span></h1><form method="post" action="/v1/flights">
<div class="two"><label>Day it leaves<input type="date" name="date" required min="%s"></label><label>Time, if you know it<input type="time" name="time"></label></div>
<div class="two"><label>Flight<input name="flight" required maxlength="8" placeholder="UA131" autocapitalize="characters" autocomplete="off"></label><label>Note<input name="note" maxlength="60" placeholder="Bee Return"></label></div>
<button>Follow</button><small><br>The day and time where it leaves, as on the ticket.</small></form><div class="in" id="flights">%s</div></section>
%s
<section data-part="stocks"><h1><span>Stocks</span></h1><form method="post" action="/v1/stocks">
<label>Name or ticker<input name="stock" required maxlength="60" placeholder="AAPL" autocomplete="off"></label>
<button>Add</button><small><br>A company, a fund or an index. Hold the right knob in Stocks to say which ones show, and when to be told about them.</small></form><div class="in" id="stocks">%s</div></section>
<dialog><h1><span>Pictures</span></h1><iframe title="Pictures to pick from"></iframe><form method="dialog"><button>Cancel</button></form></dialog>
<script>
// After a mistake we're at the address that it was sent to. This is the page's own, with only the part that was showing
if (location.pathname !== "/post") history.replaceState(null, "", "%s")
// The display has the pictures, and a page of them. It says which one was picked
const box = document.querySelector("dialog"), frame = box.querySelector("iframe"), see = document.getElementById("see")
see.href = "http://" + location.hostname + ":8343/pictures"
see.hidden = false
see.onclick = e => {
  if (e.ctrlKey || e.metaKey || e.shiftKey) return
  e.preventDefault()
  if (!frame.src) frame.src = see.href
  box.showModal()
}
addEventListener("message", e => {
  if (e.source !== frame.contentWindow || typeof (e.data || {}).picture !== "string") return
  document.querySelector("[name=icon]").value = e.data.picture
  box.close()
})
// The lists keep up by themselves, and what's half filled in stays as it is
const look = async which => {
  try {
    const page = new DOMParser().parseFromString(await (await fetch("/post" + (which ? "?look=" + which : ""))).text(), "text/html")
    for (const id of ["flights", "notices", "tickets", "stocks"]) {
      const was = document.getElementById(id), now = page.getElementById(id)
      if (now && was.innerHTML !== now.innerHTML) was.replaceWith(now)
    }
  } catch {}                                                // it'll be there next time
}
setInterval(() => document.hidden || look(), 5000)
document.addEventListener("visibilitychange", () => document.hidden || look())
document.addEventListener("submit", async e => {
  if (!e.target.matches(".look")) return
  e.preventDefault()
  const button = e.target.querySelector("button")
  button.disabled = true
  await look(e.target.elements.look.value)
  button.disabled = false
})
</script>%s"""
PARTS = dict(notices=("notice", "board"), flights=("flight",), lotto=("lottery", "tickets", "ticket"), stocks=("stock",))        # /post?flights has only that one. The others are names that do as well
ALONE = """<style>section[data-part]:not([data-part="%s"]){display:none}</style><section><div class="in"><a href="/post">See everything</a></div></section>"""
LOUD = {4: "pops up", 5: "emergency"}


class Wrong(ValueError):
    """Something to fix, in words for whoever filled it in."""


def _send(topic, **what):
    if not topic:
        raise Wrong("There\u2019s no topic for that in settings.env.")
    return net.get(NTFY, 15, headers={"Content-Type": "application/json"}, body=json.dumps(dict(topic=topic, **{k: v for k, v in what.items() if v})).encode())


def _hold(hold, store, reply):
    """ntfy says back what it was sent. It may not be on its own list for a moment, so we put it on ours."""
    try:
        hold(store, reply.decode())
    except (ValueError, KeyError, AttributeError) as e:     # it's been posted all the same, and we'll hear about it soon
        print("post: a strange answer,", net.clean(e), flush=True)


def flight(form, store=None):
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
    reply = _send(tracker.topic(), message=text)
    if store:
        _hold(tracker.hold, store, reply)
    return f


def notice(form, store=None):
    """Put something on the Notice Board. form: title, text, priority, font, icon (a picture's name, or a photo's web address), click."""
    said = {k: (form.get(k) or "").strip() for k in ("title", "text", "priority", "font", "icon", "click")}
    if not said["text"]:
        raise Wrong("It has to say something.")
    if len(said["text"]) > LONG or said["click"] and not said["click"].lower().startswith(("http://", "https://")) or said["priority"] not in ("", "1", "2", "3", "4", "5"):
        raise Wrong("It\u2019s too long, or that isn\u2019t a web address.")
    photo = said["icon"] if said["icon"].lower().startswith(("http://", "https://")) else ""
    if photo:
        said["icon"] = ""
    tags = [f"{k}={said[k][:40].replace(',', ' ')}" for k in ("icon", "font") if said[k]]
    reply = _send(message.topic(), title=said["title"][:100], message=said["text"], priority=int(said["priority"] or 3), tags=tags, click=said["click"][:270], attach=photo[:500])
    if store:
        _hold(message.hold, store, reply)
    return dict(posted=True)


def ticket(text, store):
    """Keep an eye on some lottery tickets. text: a block of JSON, or words. Each goes in a message of its own, so that each can be thrown away."""
    try:
        some = tickets.read(text, today())
    except tickets.Unread as e:
        raise Wrong(str(e)) from None
    ours = (store.cache("tickets") or {}).get("tickets", ())
    have = {tickets.same(t) for t in ours}
    new = list({tickets.same(t): t for t in some if tickets.same(t) not in have}.values())
    if not new:
        raise Wrong("That\u2019s on the list already." if some else "There are no tickets in that.")
    if len(ours) + len(new) > tickets.MOST:
        raise Wrong(f"That\u2019s more than {tickets.MOST} tickets. Delete some old ones first.")
    for k, t in enumerate(new):
        try:
            reply = _send(tickets.topic(), message=json.dumps({"game": t["game"], "first_draw": t["first"], "last_draw": t["last"], "plays": t["plays"],
                                                               **{key: t[key] for key in ("time", "power_play", "note") if t.get(key)}}, separators=(",", ":")))
        except OSError as e:
            raise OSError(f"{k} of {len(new)} added, and then {net.clean(e)}") from None
        _hold(tickets.hold, store, reply)
    return dict(posted=len(new), tickets=[dict(game=tickets.GAMES[t["game"]].name, first=t["first"], last=t["last"], plays=len(t["plays"])) for t in new])


def stock(form, store):
    try:
        return watched.add(store, form.get("stock") or "")
    except watched.Unknown as e:
        raise Wrong(str(e)) from None


def clear(those, drop, only=""):
    """Get rid of all of them, or only of some: their names, with commas. drop: how one goes. Stops at the first that won't."""
    only, gone = {n for n in only.split(",") if n}, 0
    for name in [t["id"] for t in those if not only or t["id"] in only]:
        try:
            drop(name)
        except (OSError, ValueError) as e:
            raise OSError(f"{gone} gone, and then {net.clean(e)}") from None
        gone += 1
    return dict(gone=gone)


def _list(some, title, none, which, one, every, verb, line):
    """What's up, with a button to look again. Each has one to take it down, and there's one for all of them. That one only takes what was there when the page was made."""
    top = f'<div class="up"><b>{title}</b><form class="look" action="/post"><input type="hidden" name="look" value="{which}"><button>Refresh</button></form></div>'
    if not some:
        return f'{top}<small><br>{none}</small>'
    rows = "".join(f'<div class="row"><span>{line(t)}</span><form method="post" action="{one}{html.escape(t["id"])}"><button>{verb}</button></form></div>' for t in some)
    what = f"{verb} all {len(some)}?" if len(some) > 1 else f"{verb} it?"
    rows += (f'<form class="all" method="post" action="{every}" onsubmit="return confirm(\'{what}\')"><input type="hidden" name="ids" value="{html.escape(",".join(t["id"] for t in some))}">'
             f'<button>{verb} All</button></form>') * (len(some) > 1)
    return top + rows


def _flight(f):
    return f'<b>{html.escape(f["note"] or f["flight"])}</b><br>{html.escape(f["flight"])}, {dt.date.fromisoformat(f["date"]):%a %b %-d}'


def _notice(n):
    at, text = dt.datetime.fromtimestamp(n["sent"], ZONE), n["text"] if len(n["text"]) < 300 else n["text"][:300] + "\u2026"
    small = ", ".join(filter(None, (f"{at:%a %-I:%M %p}", LOUD.get(n["priority"]), n.get("icon"))))
    return "".join((f'<b>{html.escape(n["title"])}</b><br>' if n["title"] else "", html.escape(text), f'<img src="/v1/{html.escape(n["picture"])}" alt="The picture with it">' if n.get("picture") else "",
                    f'<small>{html.escape(small)}</small>', f'<small>{html.escape(n["click"])}</small>' if n.get("click") else ""))


def _stock(s):
    return f'<b>{html.escape(s["name"])}</b><br>{html.escape(s["id"])}'


def part(query):
    """Which of the PARTS an address asks for, from {name: words}, or "" for all of them."""
    return next((name for name, others in PARTS.items() if any(k.lower() in (name, *others) for k in query)), "")


def page(following, told="", posted=(), held=(), stocks=(), only=""):
    """following: the flights we have. told: what to say about what was just sent. posted: what's on the Notice Board. held: lottery tickets. stocks: the ones somebody added.
    only: just that one of the PARTS shows, with a way to the rest."""
    told = told and f'<section><div class="in" role="status">{html.escape(told)}</div></section>'
    flights = _list(following, "Following", "No flights yet.", "flights", "/v1/flights/delete/", "/v1/flights/clear", "Drop", _flight)
    notices = _list(posted, "On the board", "There\u2019s nothing on the board.", "notices", "/v1/message/delete/", "/v1/notices/clear", "Delete", _notice)
    lottery = _list(held, "Your tickets", "No tickets yet.", "tickets", "/v1/tickets/delete/", "/v1/tickets/clear", "Delete", ticketform.line)
    added = _list(stocks, "Watching", "Only the usual ones.", "stocks", "/v1/stocks/delete/", "/v1/stocks/clear", "Delete", _stock)
    return (LOOK % ("Post to the Macintosh", FORMS % (told + (ALONE % only if only else ""), "".join(f"<option>{f}" for f in FONTS[1:]), notices, today().isoformat(), flights,
                                                           ticketform.section(today(), lottery), added, "/post" + (f"?{only}" if only else ""), ticketform.script(today())))).encode()
