# The data service

Fetches everything the displays show, and shares it two ways: as files in a folder, and over HTTP on port 8342.
They're the same names and the same bytes, so a display can use either.

    /v1/status.json              how every feed is doing
    /v1/feeds/<name>.json        what a feed last found
    /v1/pictures/...             pictures a feed's answer points to

There's a page for people at `/`. Everything is plain HTTP with no password, so keep it on the home network: anyone there
can read the latest message.

## Status: what's worth showing?

`/v1/status.json` has one entry per feed. **A display only needs two of these: show it if `usable` and not `empty`.**

| Field | |
|---|---|
| `usable` | There's an answer, and it's recent enough to show |
| `empty` | It works, but there's nothing to report: no plane, no message, no delays |
| `state` | `ok`, `failing` (the last try didn't work), `waiting` (hasn't tried yet), `stale` (too old, not refreshed yet), or `off` (not set up) |
| `error`, `error_time`, `failures` | What went wrong last, when, and how many times in a row |
| `fetched`, `as_of`, `expires` | When we got it, what time it describes, and when it's too old to show |
| `tried`, `next`, `every`, `took_ms`, `busy` | When it last looked and looks next, how often, how long it took, and whether it's looking now |

A feed can be `failing` and still `usable`: the last good answer stays until it expires. At the top, `ok` is true if every feed
is `ok` or `off`. `now` is the service's clock. Someone reading the file should compare `expires` with their own clock, in case the
service has died.

## A feed's answer

```json
{"format": 1, "feed": "moon", "title": "Moon", "source": "computed here",
 "fetched": 1798132133, "as_of": 1798132133, "expires": 1798153733, "empty": false,
 "data": {"phase": "Full Moon", "lit": 0.99, "elongation_deg": 176.1, "next_full": 1798160400, "next_new": 1799400000}}
```

All times are Unix seconds, UTC. Units are in the names. The facts are under `data`; how they look or read is up to each display.

| Feed | Looks every | `data` |
|---|---|---|
| `moon` | 10 min | `phase`, `lit` (0 to 1), `elongation_deg` (180 is full), `next_full`, `next_new` |
| `message` | 20 s | `urgent` and `latest`, each null or `title`, `text`, `priority`, `sent`, `until` (when to stop showing it) |
| `plane` | 20 s | `plane`: null or `flight`, `airline`, `type`, `type_code`, `altitude_ft`, `lat`, `lon`, `origin` (null or `code`, `city`) |
| `airport_delays` | 5 min | `airports`: `code`, `reason`, and `kind`: `ground_stop` (`until`), `ground_delay` (`average_min`), `late` (`direction`, `least_min`, `most_min`) or `closed` |
| `sp500` | 5 min | `price`, `previous_close`, `opens`, `closes`, `timezone`, and `day` and `year`, each with side-by-side lists `time`, `close`, `low`, `high` |
| `traffic` | 4 min | `box`, and `planes`: `name`, `airline`, `lat`, `lon`, `altitude_ft`, `speed_kt`, `track_deg`, `climb_fpm`, `squawk`, `age_s` (how long before `as_of`), `route` (null or a list of `code`, `city`) |
| `history` | midnight | `date`, and `stories`: `year`, `title`, `text`, `picture` (null, except maybe the first) |
| `radar_newyork`, `radar_us`, `radar_japan` | 5 min | `bbox`, `width`, `height`, `dbz`, and `frames`, oldest first: `time`, `picture` |

A `picture` is a name under `/v1/`. Radar pictures are gray PNGs, where a pixel is `dbz.nothing` for no echo, and otherwise
`pixel * dbz.scale + dbz.offset` in dBZ.

Extras, over HTTP only:

- `POST /v1/feeds/<name>/refresh` looks again now, waits, and answers with that feed's status. Asked too often, it doesn't look.
- `GET /v1/feeds/<name>.json?when=2026-11-27T12:00Z` is another time, for `moon`, `history`, `radar_newyork` and `radar_us`.

## Changing the format

**Add whatever you like; never rename, remove or change the meaning of what's there.** New fields and feeds don't break
anyone, as long as displays ignore what they don't know. If something really has to change, give it a new name and keep the old
one going. `format` and `/v1/` are for the day that isn't enough.

## Adding a source

Put a file in `feeds/` with a class and `FEEDS = [...]`; that's all. `feeds/airport_delays.py` is a simple one.
`fetch()` returns the facts or raises an error, and `runner.py` does the rest: timing, retries, saving, status. After a failure it
waits 1 minute, then 2, 4 and so on, up to 5 to 30 minutes, or as long as the website asks. It picks up where it left off after a restart,
so restarting doesn't use up OpenSky's 400 looks a day. **That limit is per home, not per computer:** don't leave a second copy running.

Keys go in `settings.env` (see `settings.env.example`). List any new one in `SECRETS` in `net.py`, which keeps it out of errors and logs.

    python3 bs-data-service/serve.py --once traffic         # try one, without Docker
    python3 -m unittest discover bs-data-service/tests

## For Andy's Bullshit Display

Nothing there has changed yet. All of this fits its `fetchJson()`: plain HTTP, and every answer it would want is a few KB at most
(use a filter for `sp500`, which is 12). For example, in `quotes.cpp`:

```cpp
JsonDocument filter, doc;
filter["expires"] = true;
filter["data"]["price"] = true;
filter["data"]["previous_close"] = true;
if (!fetchJson({"STOCKS", DATA_URL "/v1/feeds/sp500.json"}, doc, &filter)) return;
```

| Its feed | Here | What changes |
|---|---|---|
| `plane.cpp` | `plane` | The picking and the route lookup are done. An unknown airline is `""` |
| `ntfy.cpp` | `message` | Both queries are one. Deleted messages are already gone. Text is whole, not cut to 160 or turned to ASCII |
| `airports.cpp` | `airport_delays` | All airports, so pick yours. Closures that only affect private jets are left out |
| `quotes.cpp` | `sp500` | The yen and Bitcoin aren't here yet: one line each in `feeds/quotes.py` |
| `moon.cpp` | `moon` | More exact |

`thinkcentre.local` may not resolve on an ESP32 without its mDNS library; a fixed IP address is simpler. It should keep its
own fetching as a fallback, or it goes dark when the thinkcentre does.
