"""Last night's lottery numbers, from New York State."""
import net
from feeds import Feed

URL = "https://data.ny.gov/resource/{}.json?$order=draw_date%20DESC&$limit=1"
GAMES = (("powerball", "Powerball", "d6yy-54nr"), ("mega_millions", "Mega Millions", "5xaw-6ayf"), ("millionaire", "Millionaire for Life", "a4w9-a3tp"), ("lotto", "New York Lotto", "6nbc-h7bj"),
         ("take_5", "Take 5", "dg63-4siq"), ("numbers", "Numbers", "hsys-3def"))


def drawing(game, row):
    """dict(numbers, bonus): what was drawn, and the ball from the other machine, if there is one."""
    split = lambda k: [int(n) for n in (row.get(k) or "").split()]
    if game == "powerball":                                 # its last number is the red one
        *numbers, bonus = split("winning_numbers")
    elif game in ("mega_millions", "millionaire", "lotto"):
        numbers, bonus = split("winning_numbers"), int(row[dict(mega_millions="mega_ball", millionaire="mill_ball", lotto="bonus")[game]])
    elif game == "take_5":                                  # twice a day
        numbers, bonus = split("evening_winning_numbers") or split("midday_winning_numbers"), None
    else:                                                   # the zeros in front get lost
        numbers, bonus = [int(n) for n in (row.get("evening_daily") or row["midday_daily"]).zfill(3)], None
    if not numbers:
        raise ValueError(f"no numbers for {game}")
    return dict(numbers=numbers, bonus=bonus)


class Lottery(Feed):
    name, title, source = "lottery", "Lottery numbers", "the New York Lottery"
    every, keep = 2 * 3600, 3 * 86400

    def fetch(self, store, when=None):
        out = []
        for game, name, table in GAMES:
            row = net.get_json(URL.format(table))[0]
            out.append(dict(game=game, name=name, date=row["draw_date"][:10], **drawing(game, row)))
        return dict(games=out)


FEEDS = [Lottery()]
