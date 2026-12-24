"""How our teams are doing: the game that's on, just finished or coming up next, from ESPN's own site's data."""
import time

import net
from feeds import Feed
from places import unix

URL = "https://site.api.espn.com/apis/site/v2/sports/"
TEAMS = [("Liberty", "basketball/wnba/teams/ny"), ("Knicks", "basketball/nba/teams/ny"), ("Mets", "baseball/mlb/teams/nym"),
         ("Yankees", "baseball/mlb/teams/nyy"), ("Nationals", "baseball/mlb/teams/wsh"), ("Commanders", "football/nfl/teams/wsh")]
PLAYS = 20                                                  # of the latest plays to keep
RECENT, SOON = 36 * 3600, 72 * 3600                         # seconds that a final, or a game to come, is news
STATES = {"pre": "soon", "in": "on", "post": "final"}


def game(name, sport, reply):
    """The team's nearest game, or None in the off season."""
    team = reply["team"]
    if not team.get("nextEvent"):
        return None
    event = team["nextEvent"][0]
    match = event["competitions"][0]
    sides = {}
    for c in match["competitors"]:
        score = c.get("score")
        score = score.get("displayValue") if isinstance(score, dict) else score
        sides["us" if c["team"]["abbreviation"] == team["abbreviation"] else "them"] = dict(
            code=c["team"]["abbreviation"], name=c["team"].get("shortDisplayName") or c["team"].get("displayName", ""), city=c["team"].get("location", ""),
            score=int(score) if str(score or "").isdigit() else None, home=c["homeAway"] == "home", won=c.get("winner"))
    status = match["status"]["type"]
    return dict(id=event["id"], team=name, sport=sport, state=STATES.get(status["state"], "soon"), time=unix(event["date"]), detail=status.get("shortDetail", ""),
                us=sides["us"], them=sides["them"], record=(team.get("record", {}).get("items") or [{}])[0].get("summary", ""))


def watch(game, d):
    """What happened in a game: how it stood after each period, our chances, and the last few plays, from ESPN's reply about it.

    Basketball has every shot too: [feet from the left sideline, feet out from the basket, points or 0, was it ours], on one half court.
    A baseball play has the balls, strikes, outs and bases after it, and a football one where the ball is now."""
    match = d["header"]["competitions"][0]
    who = {c["id"]: "us" if c["team"]["abbreviation"] == game["us"]["code"] else "them" for c in match["competitors"]}
    ours = "home" if game["us"]["home"] else "away"
    theirs = "away" if game["us"]["home"] else "home"
    names = {p["athlete"]["id"]: p["athlete"].get("shortName") or p["athlete"]["displayName"]
             for side in d.get("rosters") or [] for p in side.get("roster") or []}
    drives = d.get("drives") or {}
    found = {p["id"]: dict(p, team=p.get("team") or drive.get("team") or {})                   # the drive that's on can be in both
             for drive in (drives.get("previous") or []) + [drives.get("current") or {}] for p in drive.get("plays") or []}
    plays, shots = [], []
    for p in d.get("plays") or list(found.values()):
        period, at = p.get("period") or {}, p.get("coordinate") or {}
        one = dict(words=p.get("text") or "", kind=p["type"].get("text", ""), team=who.get(str((p.get("team") or {}).get("id"))), period=period.get("number"),
                   clock=(p.get("clock") or {}).get("displayValue"), us=p.get(ours + "Score"), them=p.get(theirs + "Score"), scored=bool(p.get("scoringPlay")))
        if game["sport"] == "basketball" and p.get("shootingPlay") and 0 <= at.get("x", -1) <= 50 and -5 <= at.get("y", -99) <= 90:
            one["shot"] = [at["x"], at["y"], p.get("scoreValue") or 2 if one["scored"] else 0, one["team"] == "us"]
            if "free throw" not in one["words"].lower():
                shots.append(one["shot"])
        if game["sport"] == "baseball":
            people = {x.get("type"): names.get(x["athlete"]["id"]) for x in p.get("participants") or [] if x.get("athlete")}
            count, hit = p.get("resultCount") or {}, p.get("hitCoordinate")
            one.update(half=(period.get("type") or "").lower(), balls=count.get("balls", 0), strikes=count.get("strikes", 0), outs=p.get("outs", 0),
                       bases=[bool(p.get(b)) for b in ("onFirst", "onSecond", "onThird")], batter=people.get("batter"), pitcher=people.get("pitcher"),
                       hit=[hit["x"], hit["y"]] if hit else None)
        if game["sport"] == "football":
            end = p.get("end") or {}
            one.update(down=end.get("down"), to_go=end.get("distance"), to_end_zone=end.get("yardsToEndzone"), yards=p.get("statYardage"),
                       ball=who.get(str((end.get("team") or {}).get("id"))))
        if one["words"]:
            plays.append(one)
    chance = next((w["homeWinPercentage"] for w in reversed(d.get("winprobability") or [])), None)
    if chance is not None and not game["us"]["home"]:
        chance = 1 - chance - (d["winprobability"][-1].get("tiePercentage") or 0)
    lines = {who[c["id"]]: [x.get("displayValue") for x in c.get("linescores") or []] for c in match["competitors"]}
    out = dict(period=match["status"].get("period"), clock=match["status"].get("displayClock"), lines=lines, chance=chance and round(chance, 3),
               plays=plays[-PLAYS:], big=[p for p in plays if p["scored"]][-PLAYS:])
    return dict(out, shots=shots) if game["sport"] == "basketball" else out


def news(g, now):
    return g["state"] == "on" or (now - g["time"] < RECENT if g["state"] == "final" else g["time"] - now < SOON)


class Sports(Feed):
    name, title, source = "sports", "Our teams", "ESPN"
    every, keep = 1800, 3 * 3600
    playing = False

    def fetch(self, store, when=None):
        games = []
        for name, path in TEAMS:
            g = game(name, path.split("/")[0], net.get_json(URL + path))
            if g:
                games.append(g)
                g["watch"] = self._watch(g, path) if g["state"] != "soon" and news(g, time.time()) else None
        self.playing = any(g["state"] == "on" or (g["state"] == "soon" and g["time"] < time.time() + 60) for g in games)
        return dict(games=[g for g in games if news(g, time.time())])

    @staticmethod
    def _watch(g, path):
        """Nice to have, so the score doesn't depend on it."""
        try:
            return watch(g, net.get_json(URL + path.split("/teams/")[0] + "/summary?event=" + g["id"]))
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
            print("sports: no play-by-play,", net.clean(f"{type(e).__name__} {e}"), flush=True)
            return None

    def next(self, fetched):
        return fetched + (60 if self.playing else self.every)

    def empty(self, data):
        return not data["games"]


FEEDS = [Sports()]
