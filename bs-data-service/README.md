# The data service

Fetches everything the displays show, and shares it two ways: as files in a folder, and over HTTP on port 8342.
They're the same names and the same bytes, so a display can use either.

    /v1/status.json              how every feed is doing
    /v1/feeds/<name>.json        what a feed last found
    /v1/pictures/...             pictures a feed's answer points to
    /v1/messages/<plane>.json    what one plane has been saying. Only over HTTP, see below

There's a page for people at `/`, and one at `/post` for posting notices, flights and lottery tickets, seeing what's up and taking it down. `/post?notices`, `?flights`, `?lotto` and `?stocks` have only that part. The pictures it offers come from the
display service, on port 8343. Everything is plain HTTP with no password, so keep it on the home network: anyone there can read, post and delete
notices, flights and lottery tickets, and use the music's buttons.

## What a plane has been saying

`/v1/messages/a44212.json?flight=UAL1875` takes a plane's `id` and `name` from `traffic`. It isn't a feed: it asks Airframes.io on the spot,
two questions a plane, and remembers the answer for five minutes. The free key allows 10 questions a minute, 100 an hour and 500 a day, so only ask
when a person picks a plane. Needs `AIRFRAMES_API_KEY`.

`state` is `ok`, `busy` (we've asked all we may for now) or `off` (no key). `messages` has this flight's, oldest first, each with `time` and `kind`:

| `kind` | |
|---|---|
| `wind` | `altitude_ft`, `wind_kt`, `temp_c` (can be null) |
| `clearance` | `text`, what the controller sent |
| `arrival` | `at`, when it expects to land; `runway`, can be empty |
| `gate` | `gate`. Empty: it's asking for one |
| `faults` | `count`, `systems` |
| `light` | `text`, `level` (`warning`, `caution`, `advisory`, `status`): a light in the cockpit |
| `chat` | `text`, typed by a pilot. Phone numbers, long ID numbers and email addresses become `...` |
| `weight` | `lb` |
| `takeoff`, `divert` | |

There can be new kinds. Many planes have none: private ones don't send these, and someone with a radio has to have heard it.

## The camera at Clinton & Grand

Like the planes' messages, it's only looked at when somebody asks, so a display should ask only while it's showing it. `/v1/corner/live.json` has `pieces`, the names of
the latest ones, oldest first, about 3 seconds each. `/v1/corner/<piece>.jpg` is one of them: `fps` (12) pictures a second, 432 x 240 in color, one under the other in one tall JPEG.
It's Traffi's, by SKC Future Industries: https://traffi.skcfi.dev. The camera sends H.264, which PyAV unpacks.

## The city's traffic cameras

Where they are is in the `cameras` feed. `/v1/cameras/<id>.jpg` is what one of them sees now, 352 x 240 in color. It's only looked at when somebody asks, and it changes every 2 to 7 seconds, so there's no use asking
more than every 2. A 404 means it's being repaired. They're the Department of Transportation's: https://webcams.nyctmc.org. Say so wherever one's shown.

## Pictures of government surplus

What's for sale is in the `surplus` feed. `/v1/surplus/<id>.jpg` is a lot's first picture, usually 800 x 600, in color. Now and then it's a PNG, whatever the address says, and it's sent as one. It's fetched the first time that somebody asks,
and the last 40 are kept. A 404 means there isn't one.

## Status: what's worth showing?

`/v1/status.json` has one entry per feed. **A display only needs two of these: show it if `usable` and not `empty`.**

| Field | |
|---|---|
| `usable` | There's an answer, and it's recent enough to show |
| `empty` | It works, but there's nothing to report: no plane, no message, no delays |
| `state` | `ok`, `failing` (the last try didn't work), `waiting` (hasn't tried yet), `stale` (too old, not refreshed yet), or `off` (not set up) |
| `error`, `error_time`, `failures` | What went wrong last, when, and how many times in a row |
| `fetched`, `as_of`, `expires` | When we got it, what time it describes, and when it's too old to show |
| `code` | A fingerprint of the code that got it. Only for the service itself |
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
| `here` | 1 day | `lat`, `lon`: where home is, for whoever draws the sky or says how far something is |
| `message` | 20 s | `urgent` and `latest`, each null or `title`, `text`, `priority`, `sent`, `until` (when to stop showing it), `click`. `notices`: all of the last day's, the newest first, with `id`, `click`, `icon`, `font` and `picture` as well. `POST /v1/message/delete/<id>` throws one away, `POST /v1/notices/clear` throws away all of them, or with `ids`, those, and `POST /v1/notices` puts one up, with `title`, `text`, `priority`, `icon` (a picture's name, or a photo's web address), `font` and `click`. See [Sending a notice](../docs/noticeboard.md) |
| `plane` | 20 s | `plane`: null or `flight`, `airline`, `type`, `type_code`, `altitude_ft`, `lat`, `lon`, `origin` (null or `code`, `city`) |
| `airport_delays` | 5 min | `airports`: `code`, `reason`, and `kind`: `ground_stop` (`until`), `ground_delay` (`average_min`), `late` (`direction`, `least_min`, `most_min`) or `closed` |
| `sp500` | 5 min | `price`, `previous_close`, `opens`, `closes`, `timezone`, and `day`, `year` and `decade` (weekly, or null), each with side-by-side lists `time`, `close`, `low`, `high` |
| `sea` | 15 min | `buoys`, nearest first: `number`, `name`, `where`, `wave_m`, `period_s`, and maybe `average_period_s`, `from_deg`, `water_c`, `wind_mps`, `wind_from_deg` |
| `harbor` | 30 s | `boats`: `name`, `kind` (ferry or staten), `lat`, `lon`, `heading_deg`, `speed_kt`, `to`, `live` (false: by the timetable), and maybe `next`, `docked`, `route`, `arrives` |
| `inspections` | 6 h | 10002 and the zip codes around it, the last year: from each zip code the 30 worst and the 10 newest A's, the worst first. A display picks from those. `cases`: `name`, `address`, `zip`, `cuisine`, `date`, `score`, `grade` (null: not graded yet), `closed`, `miles`, `violations`: `code`, `critical`, `words` |
| `museum` | 6 h | `pictures`, new each day: `title`, `artist`, `about`, `date`, `medium`, `culture`, `picture`, `width`, `height` |
| `old_paper` | daily | `date`, `paper`, `city`, `picture`; `headlines`, largest first: `text` (as a machine read it), `x`, `y`, `w`, `h` (0 to 1 on the page), `picture` |
| `traffic` | 30 s | `box`; `planes`: `id`, `name`, `airline`, `type_code`, `lat`, `lon`, `altitude_ft`, `speed_kt`, `track_deg`, `climb_fpm`, `squawk`, `age_s` (how long before `as_of`), `route` (null or a list of `code`, `city`, `lat`, `lon`), `path`; and `past`: `name` and `path` of those that have landed or left |
| `flying` | 1 h | Worldwide, everyone seen in the first half of the hour before `as_of`. `everyone`; `business`, `military` and `unlisted` (the FAA's LADD list: owners who asked not to be shown), and among the military `command` (E-6B, E-4B), `tankers` and `watchers` (spy planes). They overlap. Each has `now`, `usual`, `over`, `level` (1 to 5, the most unusual hour of the past year), `quiet` (the same for too few: have they gone dark?) and `record` (how far over that was), null until there's enough history; `places` of the business jets: `[lat, lon, how many]` in 5-degree squares; `few`, where each of the last three kinds is: `kind`, `type`, `lat`, `lon`; `hours` (two weeks) and `days` (a year, the average hour): `start`, `step`, a list for each kind, and in `hours` its `_usual`; `history_days` of `history_wanted` |
| `carriers` | 6 h | The U.S. Navy's, from a weekly report, at sea first: `number`, `name`, `where` (a sea or port, and `lat`, `lon` are only its middle), `in_port`, `seen` (the report's time), `was` and `moved` (where before, and when that changed, or null) |
| `defcon` | 6 h | defconlevel.com's guess; the real one is secret. `level` (1 is the worst), `updated`, `why` (or null), `headlines`: `time`, `title` |
| `flashpoints` | 30 min | `spots`, up to 10 places with trouble, the most worrying first: `place`, `lat`, `lon`, `region`, `title`, `words`, `paper`, `papers` (how many have it), `time`, `worth`. How it's worked out is at the top of `feeds/flashpoints.py` |
| `early_warning` | 1 h | Kyle McDonald's level 5 alerts. `latest`: null or `time`, `title`, `words`, `link` |
| `tracker` | 30 s | `flights` somebody posted to `NTFY_FLIGHTS`, the next one first: `id`, `date`, `flight`, `callsign`, `airline`, `note`, `state` (`waiting`, `ground`, `air` or `landed`), `from` and `to` (null or `code`, `city`, `lat`, `lon`, `utc_offset_s` then), `departs` and `arrives` (or null) with `departs_how` and `arrives_how` (`given`, `usual`, `seen`, `guess`, or `plane` if it said so itself), `plane` (null or where it was `seen` last, `type`, `tail`, `altitude_ft`, `speed_kt`, `track_deg`, `climb_fpm`, `squawk`), `path` ([time, lat, lon, feet]), `trouble` (null, `hijack`, `radio`, `emergency`, `medical` or `fuel`), `diverted`, `elsewhere` (it came down in the wrong place), `gate`, `runway`. `POST /v1/flights` follows one, with `date`, `time`, `flight` and `note`, and `POST /v1/flights/delete/<id>` stops, as `/v1/flights/clear` does for all. `/post` is a page for people |
| `tickets` | 30 s | Lottery `tickets` somebody posted to `NTFY_LOTTERY`, winners first and then by the next drawing: `id`, `game`, `name`, `first` and `last` (the drawings it's good for), `time` (`midday`, `evening`, `both` or null), `note`, `power_play`, `called` (what the last number is called), `plays` (`numbers`, and perhaps `bonus`, `multiplier`, `type`, `bet`), `results` (each drawing so far: `date`, `time`, `numbers`, `bonus`, `won`, `found` (when we first knew), and `plays` with `hits`, `bonus` and `prize`: null or `words`, `amount` in dollars or null, `say`, `level` 1 to 3), `left` (drawings to go), `next` (null or `date`, `time`, `at`), `won`. `POST /v1/tickets` adds some, as JSON or as words, `POST /v1/tickets/delete/<id>` deletes one, and `/v1/tickets/clear` all. `/post` is a page for people |
| `squawks` | 2 min | `planes` in trouble within 150 miles: `squawk`, `kind` (`hijack`, `emergency`, `radio_failure`), `flight`, `type`, `miles`, `bearing_deg`, `altitude_ft` |
| `history` | midnight | `date`, and `stories`: `year`, `title`, `text`, `picture` (null, except maybe the first), and the page with more: `about` (its name), `words` (how it begins), `link` |
| `radar_newyork`, `radar_us`, `radar_japan` | 5 min | `bbox`, `width`, `height`, `dbz`, and `frames`, oldest first: `time`, `picture` |

Weather and the sky:

| Feed | Looks every | `data` |
|---|---|---|
| `weather` | 10 min | `now`: `sky`, `temperature_f`, `feels_like_f`, `dew_point_f`, `humidity_pct`, `wind_mph`, `gust_mph`, `wind_from_deg`, `pressure_in`, `visibility_mi` (some can be null); `forecast`: `name`, `day`, `starts`, `temperature_f`, `sky`, `words`, `rain_pct`, `wind`, `wind_from`; `recent`: `time`, `temperature_f`, `dew_point_f` about every hour for the last day, oldest first |
| `weather_map` | 2 h | The National Forecast Chart, east of 100° W: `days` (today and two more): `date`, `fronts`: `kind` (cold, warm, occluded, stationary, trough), `path` as [lon, lat] with its teeth on the left; `centers`: `kind` (high, low), `lon`, `lat`; `areas`: `kind` (rain, storms, mixed, snow), `rings` |
| `weather_alerts` | 2 min | `alerts`: `event`, `headline`, `words`, `severity`, `urgency`, `sent`, `until`. `severity` and `urgency` are the official ones: what's worth interrupting for is up to each display |
| `city_alerts` | 3 min | Notify NYC, in English only. `alerts`, which the city takes down after two hours: `headline`, `words`, `text` (the same with its line breaks), `category`, `severity`, `urgency`, `sent`. The city calls nearly everything "Extreme". `recent`: the last 30 of a month, for looking back, with any the list dropped too soon taken from their website |
| `air` | 30 min | `aqi`, `uv`, and `hours` with both |
| `air_quality` | 30 min | `places`, New York and New Paltz: `aqi`, `mostly` (what it's mostly made of), `usual` (the `median` and `worst` day at this time of year, from the last three), `days` (the worst of each, for 90) and `ahead` (today and three more) |
| `tides` | 1 h | `tides`: `time`, `feet`, `kind` (`high`, `low`), from yesterday on; `water_f` or null |
| `sun` | 10 min | `rises`, `sets`, `next_rises`, `daylight_s`, `change_s` (since yesterday), `season` (the next one), `micro_season` and `tokyo_micro_season`: `number`, `of`, `name` |
| `south_pole`, `tokyo` | 30 min | `temperature_f` and so on; Tokyo's is in `_c`, with `sky`, `day` (is it light?) and three `days` |
| `aurora` | 30 min | `kp`, a week of `past`, and `new_york_from`, the Kp it takes to see any here |

Space and the Earth:

| Feed | Looks every | `data` |
|---|---|---|
| `iss` | 20 min | `path`: a point every 5 minutes, from 50 minutes ago to 2.4 hours ahead: `time`, `lat`, `lon`, `altitude_mi`, `speed_mph`, `sunlit` |
| `iss_passes` | 6 h | When it can be seen going over in the next two days: `places`: `name`, `lat`, `lon`, `passes`: `starts`, `peaks`, `ends`, `degrees` (how high it gets), `from_deg`, `to_deg`, `top_deg` |
| `wildfires` | 2 h | `burning`, the biggest first: `name`, `acres`, `contained` (percent), `state`, `county`, `found`, `cause`, `people` (fighting it), `homes`, `lat`, `lon`, and an `outline` of [lon, lat] if there is one; `how_many`; `biggest` of the year, the same; `red_flags`; and `year` with `fires`, `acres` and `by_people` |
| `scotus` | 4 h | `term` (the year it started), `coming`: `docket`, `name`, `question`, `date`, `facts`; `decided`: `docket`, `name`, `date`, `by` (the justice), `all` (unsigned, from all of them), `held`, `question`, `facts`; `granted`, like `coming`, but `date` is when it was taken up; `news`: `title`, `words`, `time`; `waiting` (cases heard but not decided), and the `bench`: `name`, `since`, `by`, `chief`. From supremecourt.gov, Oyez and SCOTUSblog |
| `astronauts` | 12 h | `people` in space, by craft: `name`, `craft` (`ISS`, `Tiangong`, `Tesla` for the dummy, or empty), `came_on`, `since`, `country` (two letters), `nationality`, `agency`, `age`, `flights`, `spacewalks`, `days_ever`, `about`, `picture` |
| `launches` | 1 h | `launches`: `rocket`, `mission`, `company`, `time`, `precision`, `status`, `pad`, `place`, `lat`, `lon` |
| `deep_space_network` | 2 min | `contacts`: `dish`, `site`, `craft`, `code`, `up`, `down`, `band`, `rate_bps`, `round_trip_s`, `km` (null if they don't say) |
| `voyagers` | 12 h | `craft`: `name`, `launched`, `au`, `miles`, `light_s`, `miles_a_second` (away from the Earth, which moves too) |
| `asteroids` | 6 h | `asteroids`, closest first: `name`, `time`, `miles`, `moon_distances`, `feet_across`, `mph` |
| `fireballs` | 6 h | `fireballs`, newest first: `time`, `kilotons`, `lat`, `lon`, `altitude_mi` |
| `quakes`, `tokyo_quakes` | 10, 2 min | `quakes`, newest first: `magnitude`, `place`, `time`, `lat`, `lon`, `depth_mi`, `tsunami`; Tokyo's also have `miles` |
| `volcanoes` | 1 h | `volcanoes`, worst first: `name`, `color`, `level`, `since`, `lat`, `lon`, `region`, `elevation_ft`, and from Wikipedia `words` and `picture` |
| `iceberg` | 12 h | `iceberg`: `name`, `square_miles`, `manhattans`, `lat`, `lon`, `seen`, `tracked_since`, `path` |
| `hurricanes` | 30 min | `storms`: `name`, `kind`, `category`, `wind_mph`, `pressure_mb`, `lat`, `lon`, `moving_deg`, `moving_mph`, `path` |
| `well` | 30 min | `depth_ft` down to the water, `usual_ft` for the date (null or `mean`, `least`, `most`), `days` |
| `river` | 30 min | `height_ft`, `flow_cfs`, `usual_cfs`, `days_cfs` |

The city, reading, and the rest:

| Feed | Looks every | `data` |
|---|---|---|
| `subway` | 45 s | `station`, `trains`: `line`, `way`, `to`, `time` |
| `bus` | 60 s | `buses`: `line`, `to`, `time`, `live` (or from the timetable). Needs `BUSTIME_API_KEY` |
| `citibike` | 5 min | `bikes`, `electric` (how many of them), `docks`, `name` (or null), `nearby`: the same for the nearest five others, and `miles` |
| `corner` | 5 min | Clinton & Grand, from Traffi, which wants credit wherever it's shown: `vehicles` and `illegal` (turns) in the last 24 hours, `hours`: the same for each, with `time`; `month`: the last 30 days, and `turns` that were illegal: `right`, `left` and `u`; `week`: illegal turns by day, Monday first, and hour, over `week_days`. The video isn't in it, see below |
| `cameras` | 12 h | The city's traffic cameras that are working, about 970. `cameras`: `id`, `name` (the city's), `lat`, `lon`, `borough`. The pictures aren't in it, see above |
| `surplus` | 1 h | What the government's selling, by GSA Auctions. `lots`, about 300: `id`, `name` (theirs, often in capitals), `bid` (the highest, 0 without one), `bidders`, `open` (or it only starts later), `starts`, `ends`, `city`, `state`, `agency` (whose it was), `about` (what they say about it, in paragraphs, without the people to call), `picture` (is there one?). The pictures aren't in it, see above. Needs `DATA_GOV_KEY` |
| `service` | 3 min | What's wrong with the F, M14A and M9. `alerts`, on now first, then planned within a week: `lines`, `kind`, `planned`, `now`, `title`, `words`, `begins`, `ends`, `when` (their words for it), `here` (it's at our stop). Lines are in brackets, as [F]. `others`: the other subway lines in trouble right now |
| `city_day` | 3 h | `days`, today and the next six: `date`, and for `parking` (alternate side), `trash` and `schools`: `status` (in the city's words, such as SUSPENDED), `words` (a sentence), `why` (the holiday, or empty) |
| `street_closures` | 6 h | The city's weekly list of closings. `closures`: `area`, `place`, `words` (all of it, on its own lines), `event`, `starts`, `ends` (the first and last dates it names) |
| `parade_routes` | 12 h | `parades`: `name`, `kind`, `borough`, `starts`, `ends`, `miles`, `route`: `street`, `path` as [lon, lat]; `streets`: the map around it. The routes are worked out from the permits' words and the city's map |
| `events` | 6 h | What the city has given a permit for, in the next two weeks, but no ball games: `events`, soonest first: `name`, `kind`, `borough`, `place`, `closes` (the street, how much of it), `starts`, `ends`, `days` (how many it's on). Lawns being closed are in there, too |
| `rats` | 6 h | 10002, the last `days`: buildings the city `looked` at, `passed`, `found` (signs of rats, the last time they looked) and `baited`; `rats`, newest first: `address`, `date`, `again` (it was a second look) |
| `complaints` | 3 h | `complaints` to 311: `kind`, `what`, `last`, `calls` in `days` |
| `power` | 10 min | `megawatts`: `gas_oil`, `nuclear`, `hydro`, `wind`, `other` |
| `debt` | 6 h | `dollars`, `change`, `dollars_a_second` |
| `nasdaq`, `gold`, `yen`, `bitcoin`, `vix` | 5 min | The same as `sp500`. `gold` is dollars an ounce. `vix` is how nervous Wall Street is: about 12 is calm, and over 40 is a panic |
| `watched` | 5 min | `stocks` that somebody added at `/post`: `id` (its ticker), `name`, and the same as `sp500`. `dollars`: is its price in them? An index's isn't. Which ones there are is kept in the volume |
| `yields` | 3 h | The Treasury's yield curve: `months` that a loan is for, and `days`: [date, a percentage for each], one a week for a year, the latest last |
| `economy` | 12 h, and just after anything comes out | From the government: `unemployment` (percent), `jobs` (thousands added), and how much more than a year before for `cpi`, `core` (without food and fuel), `ppi` (wholesale) and `pce` (what the Fed goes by), each a list of [year, month, number]; `claims` for unemployment: [the week that ended, how many]; `coming`: `what`, `at`, and the `year` and `month` it's about. **The Bureau of Labor Statistics' dates are typed in, in `data/releases.json`: put in the next year's every December** |
| `gasoline` | 6 h | A gallon of regular in New York City: `dollars`, `week` (the Monday they asked), `weeks`: [date, dollars] since 2000; and `state_dollars`, `state_week` for the whole state |
| `sports` | 30 min, 60 s during a game | `games`: `team`, `sport`, `state` (`soon`, `on`, `final`), `time`, `detail`, `record`, `us` and `them`: `code`, `name`, `city`, `score`, `home`, `won`; `watch`: null or how it's going, below |
| `news` | 15 min | `headlines`, `stories`: `title`, `words`, `picture`, `shows` (what's in the picture), `credit`, `by`, `sent`, `link`, `whole` (all its paragraphs, for the first six) |
| `wikipedia` | 3 h | `date`, `pages`: `title`, `views`, `about` (a few words), `words` (a paragraph), `picture` |
| `odd_news` | 1 h | UPI's: `stories`, newest first: `title`, `words`, `sent` |
| `word` | 3 h | `word`, `says`, `kind`, `means`, `example`, `did_you_know` |
| `horoscope` | 6 h | `signs`, all twelve: `sign`, `words` |
| `zodiac` | 30 min | `bodies`: `name`, `longitude_deg`, `sign`, `in_sign_deg`, `backwards`; `people`: up to two, each with `bodies` when they were born, from `BIRTHDAYS`. No internet needed |
| `holidays` | 12 h | `holidays`: `date`, `name`, `country` |
| `earthview` | 20 min | `views` of the Earth: `key`, `what`, `craft`, `miles_up`, `frames`: `time`, `picture`, an hour apart for the last 24, oldest first. From the GOES and Himawari satellites. `epic` is the last day that NASA's camera a million miles out has sent |
| `deepspace` | 1 day | `pictures`, 51 of the best in NASA's library, always the same ones: `id`, `what`, `craft`, `year`, `about`, `picture`, and what to look at: `x`, `y` (0 to 1) and `zoom`. `mark`: where there's something too small to see, or null |
| `countdowns` | 10 min | `countdowns`: `name`, `country` (`US`, `JP`, or `HOME` for a birthday, with `who`), `year`, `date`, `time`: the next one of each major holiday, and of each birthday in `config/birthdays.txt`, soonest first. `time` is when it begins, at midnight in its own country |
| `sonos` | 20 s | `playing`: null or `room`, `artist`, `title`, `album`, `at_s`, `of_s`, `cover` (a picture, or null); `paused`: the same, for a song that's stopped halfway |
| `sonos_playlists` | 15 min, and when the catalog is opened | `playlists`: `id`, `name`, `kind` (`playlist`, `album` or `station`), from A to Z: the favorites, and the playlists made in the Sonos app. `POST /v1/sonos/play/<id>` puts one on, with the rooms in `SONOS_ROOMS` in one group, each at the volume it says there. `POST /v1/sonos/toggle` pauses the music, or lets it go on, and `/v1/sonos/skip/1` or `-1` goes to the next song or the one before. `/v1/sonos/volume/1` or `-1` is louder or softer: the loudest room in `SONOS_ROOMS` goes that far, up to 60, and the others in its group follow in proportion |
| `tower` | 3 h | `nights`: `date`, `title`, `why`, `colors` (words, from the top down or left to right), for tonight and up to two weeks. The Empire State Building's lights |
| `lifts` | 15 min | `subway`: what's out of order now: `station`, `lines`, `kind` (`elevator` or `escalator`), `where`, `since`, `until` (can be null), `why`; `have`: how many there are; and from 311, `worst`: the five buildings with the most `calls` in a year, `boroughs` and `near` (our community board): calls in the last `days` |
| `trailways` | 8 h | `north` (New York to New Paltz) and `south`: every bus from yesterday to four days from now: `leaves`, `arrives`, `bus` (its number), `stops`: `name`, `at`. [Trailways'](https://trailways.com/) own timetable (GTFS). The file is over 200 MB, so only the parts we need are fetched, about 250 KB |
| `bets` | 15 min | `bets`, the busiest at Kalshi and at Polymarket, and there can be several about the same thing: `house`, `title`, `kind`, `one` (true: only one outcome can come true), `outcomes`: `name`, `pct` (the odds), `change` (points since yesterday, can be null), likeliest first, or closest to even if several can come true; `volume` so far (contracts at Kalshi, dollars at Polymarket) |
| `lottery` | 2 h | New York's last drawings: `games`: `game`, `name`, `date`, `numbers` as drawn, `bonus` (the Powerball, say, or null) |
| `inflation` | 1 day | `rate_pct` for the year to `month` of `year`, `year_ago_pct`, `rates`: [year, percent] since 1918, `times`: what prices are now against `then` (1987), `things`: `id`, `was`, `now`, `year`, `price` (false: what $100's worth costs now), `times`, `against` (the same, next to all prices) |
| `cat_facts` | 6 h | `facts`: `words`, and `picture`, the name of the one that goes with it, or null (from `data/catfacts.txt`, made for editing); `pictures` by name: `title`, `year`, `who`, `width`, `height`, `picture`. `running` isn't one of them: that's Muybridge's cat, which the display has. No internet needed |
| `magic8`, `deep_thoughts`, `philosophy`, `arithmetic` | 10 min | `answer`, by the ball itself, and `voices`, everyone it could be: `name`, and lists of what they say, `positive`, `uncertain` and `negative` (from `data/magic8.txt`, made for editing); `words` and `who`; `problems`: `ask`, `answer`, `why`. No internet needed |

A plane's `path` is a list of `[time, lat, lon, feet]` for the last hour and a half, with the middle of straight stretches left out.

A game's `watch`, once it has started: `period`, `clock`, `lines` (the score by quarter or inning, `us` and `them`), `chance` that we win, 0 to 1,
the last few `plays`, and the `big` ones that scored: `words`, `kind`, `team`, `period`, `clock`, `us`, `them`, `scored`. Baseball's also have
`half`, `balls`, `strikes`, `outs`, `bases`, `batter`, `pitcher` and `hit`; football's `down`, `to_go`, `to_end_zone`, `ball` and `yards`; and
basketball has `shots`: `[feet from the left sideline, feet out from the basket, points or 0, was it ours]`.

A `picture` is a name under `/v1/`. The museum's are grayscale, to save room, and `history` keeps only the top story's; a color display would want both changed. Radar pictures are gray PNGs, where a pixel is `dbz.nothing` for no echo, and otherwise
`pixel * dbz.scale + dbz.offset` in dBZ.

Extras, over HTTP only:

- `POST /v1/feeds/<name>/refresh` looks again now, waits, and answers with that feed's status. Asked too often, it doesn't look.
- `GET /v1/feeds/<name>.json?when=2026-11-27T12:00Z` is another time, for `moon`, `sun`, `countdowns`, `history`, `radar_newyork` and `radar_us`.
  Those that ask a website go back a year at most, and one every 10 seconds; sooner than that, the answer is 429.

- `POST /v1/trouble` puts something in the log: an app on a display crashed (`app`, `name`, `where`, `words`), or it works again (`app`, `works`).

`flying` builds its own history the first time: the start of one of adsb.fi's files for each hour of 60 weeks, about 3 GB in all, one every
3 seconds or so. It takes about 10 hours, picks up where it left off, and keeps only the counts, in `cache/flying.json`. After that it's one file an hour.

## The log

When something's broken, `report.py` says so on an ntfy.sh topic of its own, `NTFY_LOG` in `settings.env`; subscribe to it in ntfy's app. Without one, it doesn't. It says so when:

- a feed has nothing left to show and has failed for an hour, or has failed for 6 hours even though its last answer is still good. A minute's trouble isn't mentioned;
- an app on the display crashed: what went wrong, and in which line;
- the display (`MAC_DISPLAY`) hasn't answered for 10 minutes;
- this service stopped without being asked to, and is back.

Each is told once, and once more when it works again (an app that crashed while it was on is only forgotten, after a day without another). The same thing isn't told twice in a day, and there are at least 10 minutes
between messages: whatever comes up meanwhile goes in one. What can't be sent is kept for later. If the whole computer is off, nobody's there to say so. Anyone who knows the topic can read it, so nothing private goes in.

## Changing the format

**Add whatever you like; never rename, remove or change the meaning of what's there.** New fields and feeds don't break
anyone, as long as displays ignore what they don't know. If something really has to change, give it a new name and keep the old
one going. `format` and `/v1/` are for the day that isn't enough.

Broken once, on 2026-12-25, before any other display used it: `serious` is gone from the alerts, and so is the `home` feed.

## Adding a source

Put a file in `feeds/` with a class and `FEEDS = [...]`; that's all. `feeds/airport_delays.py` is a simple one.
`fetch()` returns the facts or raises an error, and `runner.py` does the rest: timing, retries, saving, status. After a failure it
waits 1 minute, then 2, 4 and so on, up to 5 to 30 minutes, or as long as the website asks. It picks up where it left off after a restart,
so restarting doesn't ask everyone again. Only a feed whose own code has changed is asked at once. Some sites count questions per home, not per computer (The Space Devs: 15 an hour; USGS water: 50),
so **don't leave a second copy running**.

**What comes from the internet isn't trusted.** Get it with `net.get()`, which only takes web addresses, never one at home (unless `home=True`, for a speaker),
doesn't send keys along to another website, and stops at 64 MB or 2 minutes. Open pictures with `pictures.look()`, and zip files with `gtfs.py`.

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
| `quotes.cpp` | `sp500`, `yen`, `bitcoin` | |
| `moon.cpp` | `moon` | More exact |
| Everything else | see the tables above | Same sources and rules, usually with more detail. Daylight and sunrise are computed here |

`thinkcentre.local` may not resolve on an ESP32 without its mDNS library; a fixed IP address is simpler. It should keep its
own fetching as a fallback, or it goes dark when the thinkcentre does.
