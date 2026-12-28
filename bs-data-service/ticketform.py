"""The lottery part of the posting page: tickets picked with drop-downs, or a block of JSON, and the words to have a phone make that from a photo of one."""
import datetime as dt
import html
import json

from feeds.tickets import DRAWS, GAMES, KINDS, MULTIPLIED, PLAYS, TIMES, drawings

PROMPT = """I'm giving you one or more photos of New York Lottery draw-game tickets. Read them, and answer with only a block of JSON in a code block, and nothing else.

Use this shape:
{"tickets": [{"game": "powerball", "first_draw": "2026-12-30", "last_draw": "2026-12-30", "time": null, "power_play": false, "note": "", "plays": [{"numbers": [4, 8, 15, 16, 23], "bonus": 12, "multiplier": null, "type": null, "bet": null}]}]}

- One object in "tickets" for each ticket, even if a photo shows a few. One object in "plays" for each lettered line of numbers (A, B, C...), in the order on the ticket.
- "game" is one of these:
@GAMES@
- "numbers" has only the main numbers. The Powerball, Mega Ball or Millionaire Ball goes in "bonus". It's null for the other games.
- "first_draw" and "last_draw" are the first and last drawing the ticket is good for, as YYYY-MM-DD. They're the same for one drawing. That is not the day it was bought. Today is @TODAY@.
- "time" is "midday", "evening" or "both", for take_5, numbers and win_4. Otherwise it's null.
- "power_play" is true only if a Powerball ticket says Power Play: yes.
- "multiplier" is only for mega_millions: the 2, 3, 4, 5 or 10 printed beside each play.
- "type" and "bet" are only for numbers and win_4: "straight", "box" or "straight/box", and what was bet on that play in dollars, such as 0.50. Keep the digits in their order, with every zero.
- If you can't read something for sure, put null. Don't guess. After the code block, say what you couldn't read.
- Leave out serial numbers, bar codes, and where it was bought."""

SECTION = """<section data-part="lotto"><h1><span>Lottery Tickets</span></h1><form method="post" action="/v1/tickets" id="picks">
<label>Game<select id="game"></select></label>
<div class="two"><label>First drawing<select id="first"></select></label><label>Good for<select id="draws"></select></label></div>
<div class="two" id="also"></div><div id="plays"></div>
<p><button type="button" id="another">Another Play</button></p><label>Note<input id="ticketnote" maxlength="40" placeholder="Office pool"></label>
<input type="hidden" name="json"><button>Add Ticket</button><noscript>This one needs JavaScript. The one below doesn\u2019t.</noscript></form>
<form method="post" action="/v1/tickets" style="border-top:1px solid #000"><label>Or a block of JSON<textarea name="json" rows="5" required maxlength="20000" id="block" autocapitalize="none" autocomplete="off" spellcheck="false"></textarea></label>
<label>From a file<input type="file" id="file" accept=".json,.txt,application/json,text/plain"></label><button>Add Them</button></form>
<div class="in" style="border-top:1px solid #000"><b>From a photo of a ticket</b><p style="margin:.3em 0 .8em">Copy this into Claude, ChatGPT or Gemini on your phone, along with photos of your tickets. Then paste what it says in the box above, and check the numbers.</p>
<textarea id="prompt" rows="4" readonly aria-label="What to ask">@PROMPT@</textarea><p style="margin:.8em 0 0"><button type="button" id="copy">Copy</button></p></div>
<div class="in" id="tickets">@LIST@</div></section>"""

SCRIPT = """<script>
{
const games = @DATA@, at = id => document.getElementById(id), days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
const pick = (some, label, kind) => {                       // a drop-down. some: [[value, words]]
  const s = document.createElement("select")
  for (const [value, words] of some) s.add(new Option(words, value))
  s.dataset.kind = kind
  s.setAttribute("aria-label", label)
  return s
}
const under = (label, s) => {
  const l = document.createElement("label")
  l.append(label, s)
  return l
}
const upto = (low, high) => [["", "\\u2013"], ...Array.from({length: high - low + 1}, (_, k) => [low + k, low + k])]
const play = () => {
  const g = games[at("game").value], box = document.createElement("fieldset"), title = document.createElement("legend"), row = document.createElement("div"), more = document.createElement("div")
  title.textContent = "Play " + String.fromCharCode(65 + at("plays").children.length)
  row.className = "balls"
  more.className = "two"
  for (let k = 1; k <= g.many; k++) row.append(pick(upto(g.low, g.high), "Number " + k, "number"))
  if (g.bonus) {
    const b = pick(upto(1, g.bonus), g.called, "bonus")
    b.className = "bonus"
    b.title = g.called
    row.append(b)
  }
  if (at("game").value === "mega_millions") more.append(under("Multiplier", pick([["", "Don\\u2019t know"], ...@MULTIPLIED@.map(n => [n, n + "x"])], "Multiplier", "multiplier")))
  if (g.high < 10) {
    more.append(under("Type", pick(@KINDS@.map(k => [k, k]), "Type", "type")))
    more.append(under("Bet", pick([["", "Don\\u2019t know"], ...["0.50", "1.00", "2.00", "3.00", "4.00", "5.00", "10.00"].map(n => [n, "$" + n])], "Bet", "bet")))
  }
  box.append(title, row, more)
  if (g.bonus) box.append(Object.assign(document.createElement("small"), {textContent: "The last one is the " + g.called + "."}))
  at("plays").append(box)
  at("another").disabled = at("plays").children.length >= @PLAYS@
}
const start = () => {
  const g = games[at("game").value]
  at("first").replaceChildren(...g.next.map(([d, words, now]) => new Option(words, d, now, now)))
  at("also").replaceChildren()
  if (g.twice) at("also").append(under("Time", pick(@TIMES@.map(t => [t, t]), "Time", "time")))
  if (g.twice) at("also").querySelector("select").value = "evening"
  if (at("game").value === "powerball") at("also").append(under("Power Play", pick([["", "No"], ["yes", "Yes"]], "Power Play", "power_play")))
  at("plays").replaceChildren()
  play()
}
for (const [k, g] of Object.entries(games)) at("game").add(new Option(g.name, k))
for (let n = 1; n <= 30; n++) at("draws").add(new Option(n + (n > 1 ? " drawings" : " drawing"), n))
at("game").onchange = start
at("another").onclick = play
start()
at("picks").addEventListener("submit", e => {
  const plays = [...at("plays").children].map(box => {
    const p = {numbers: []}
    for (const s of box.querySelectorAll("select")) if (s.dataset.kind === "number") p.numbers.push(s.value); else if (s.value) p[s.dataset.kind] = s.value
    return p
  }).filter(p => p.numbers.some(n => n !== "") || p.bonus)  // one that was never started doesn't count
  const t = {game: at("game").value, first_draw: at("first").value, draws: at("draws").value, note: at("ticketnote").value, plays}
  for (const s of at("also").querySelectorAll("select")) t[s.dataset.kind] = s.value
  const wrong = !plays.length ? "Pick some numbers first." : plays.some(p => p.numbers.includes("")) ? "There\\u2019s a number missing." : games[t.game].bonus && plays.some(p => !p.bonus) ? "The " + games[t.game].called + " is missing."
    : games[t.game].high > 9 && plays.some(p => new Set(p.numbers).size < p.numbers.length) ? "The same number is in there twice." : ""
  if (wrong) {
    e.preventDefault()
    return alert(wrong)
  }
  e.target.elements.json.value = JSON.stringify({tickets: [t]})
})
at("file").onchange = async e => {
  if (e.target.files[0]) at("block").value = await e.target.files[0].text()
}
at("copy").onclick = async e => {
  const said = at("prompt")
  let ok = false
  try {
    await navigator.clipboard.writeText(said.value)         // only there over https, or on this computer itself
    ok = true
  } catch {
    said.focus()
    said.setSelectionRange(0, said.value.length)
    ok = document.execCommand("copy")
  }
  e.target.textContent = ok ? "Copied" : "Now copy it yourself"
  setTimeout(() => e.target.textContent = "Copy", 3000)
}
}
</script>"""
STYLE = """<style>fieldset{border:1px solid #000;margin:0 0 .8em;padding:.4em .7em .7em;min-width:0}.balls{display:flex;flex-wrap:wrap;gap:.35em;margin-bottom:.5em}.balls select{width:3.9em;padding:.35em .1em}
.balls .bonus{border-width:3px;border-radius:8px}fieldset label{margin:0}#prompt{font-size:13px}</style>"""


def _games(today):
    """What the page needs to know about each: with its last few drawings and the next, as [date, words, is it the next one?]."""
    out = {}
    for k, g in GAMES.items():
        some = drawings(k, today - dt.timedelta(14), today + dt.timedelta(28))
        before, after = [d for d in some if d < today][-4:], [d for d in some if d >= today][:10]
        out[k] = dict(name=g.name, many=g.many, low=g.low, high=g.high, bonus=g.bonus, called=g.called, twice=g.twice,
                      next=[[d.isoformat(), f"{d:%a, %b} {d.day}" + (" (past)" if d < today else ""), d == after[0]] for d in before + after])
    return out


def prompt(today):
    def rule(k, g):
        numbers = f"{g.many} digits from 0 to 9" if g.high < 10 else f"{g.many} numbers from {g.low} to {g.high}"
        return f'  "{k}" ({g.name}): {numbers}' + (f", and the {g.called} from 1 to {g.bonus}" if g.bonus else "")
    return PROMPT.replace("@GAMES@", "\n".join(rule(k, g) for k, g in GAMES.items())).replace("@TODAY@", today.isoformat())


def line(t):
    """One in the list of what we have."""
    first, last = dt.date.fromisoformat(t["first"]), dt.date.fromisoformat(t["last"])
    when = f"{first:%a %b} {first.day}" + (f" to {last:%a %b} {last.day}" if last > first else "") + (f", {t['time']}" if t.get("time") else "")
    plays = "".join("<small>" + html.escape(" ".join(map(str, p["numbers"])) + (f" + {p['bonus']}" if p.get("bonus") else "") + (f" {p['type']}" if p.get("type") else "")) + "</small>" for p in t["plays"])
    won = "".join(f"<br><b>{html.escape(p['prize']['words'])}: {html.escape(p['prize']['say'])}!</b>" for r in t["results"] for p in r["plays"] if p["prize"])
    return f"<b>{html.escape(t['name'])}</b>{'<br>' + html.escape(t['note']) if t['note'] else ''}<br>{when}{plays}{won}" + ("" if t["left"] or won else "<br>No luck.")


def section(today, listed):
    return STYLE + SECTION.replace("@PROMPT@", html.escape(prompt(today))).replace("@LIST@", listed)


def script(today):
    data = json.dumps(_games(today)).replace("<", "\\u003c")
    return SCRIPT.replace("@DATA@", data).replace("@MULTIPLIED@", json.dumps(MULTIPLIED)).replace("@KINDS@", json.dumps(KINDS)).replace("@TIMES@", json.dumps(TIMES)).replace("@PLAYS@", str(min(PLAYS, DRAWS)))
