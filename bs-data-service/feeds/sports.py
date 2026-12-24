"""How our teams are doing: the game that's on, just finished or coming up next, from ESPN's own site's data."""
import time

import net
from feeds import Feed
from places import unix

URL = "https://site.api.espn.com/apis/site/v2/sports/"
TEAMS = [("Liberty", "basketball/wnba/teams/ny"), ("Knicks", "basketball/nba/teams/ny"), ("Mets", "baseball/mlb/teams/nym"),
         ("Yankees", "baseball/mlb/teams/nyy"), ("Nationals", "baseball/mlb/teams/wsh"), ("Commanders", "football/nfl/teams/wsh")]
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
            code=c["team"]["abbreviation"], name=c["team"].get("shortDisplayName") or c["team"].get("displayName", ""),
            score=int(score) if str(score or "").isdigit() else None, home=c["homeAway"] == "home", won=c.get("winner"))
    status = match["status"]["type"]
    return dict(team=name, sport=sport, state=STATES.get(status["state"], "soon"), time=unix(event["date"]), detail=status.get("shortDetail", ""),
                us=sides["us"], them=sides["them"], record=(team.get("record", {}).get("items") or [{}])[0].get("summary", ""))


def news(g, now):
    return g["state"] == "on" or (now - g["time"] < RECENT if g["state"] == "final" else g["time"] - now < SOON)


class Sports(Feed):
    name, title, source = "sports", "Our teams", "ESPN"
    every, keep = 1800, 3 * 3600
    playing = False

    def fetch(self, store, when=None):
        games = [g for name, path in TEAMS if (g := game(name, path.split("/")[0], net.get_json(URL + path)))]
        self.playing = any(g["state"] == "on" or (g["state"] == "soon" and g["time"] < time.time() + 60) for g in games)
        return dict(games=[g for g in games if news(g, time.time())])

    def next(self, fetched):
        return fetched + (90 if self.playing else self.every)

    def empty(self, data):
        return not data["games"]


FEEDS = [Sports()]
