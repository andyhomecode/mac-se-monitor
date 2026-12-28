# Sending a notice

The Notice Board shows what's been sent to our [ntfy](https://docs.ntfy.sh/publish/) topic in the last day. Send one with ntfy's app, its web page, or
anything that can make a web request. Or from http://thinkcentre.local:8342/post, on our own network, or with `./ntfybs`, which asks for
everything if you don't say (`./ntfybs --help`). `$TOPIC` is `NTFY_TOPIC` in `settings.env`. Anyone who knows it can post, so keep it to yourself.

    curl -d "Dinner's ready" ntfy.sh/$TOPIC

    curl -H "Title: Clarus" -H "Priority: high" -H "Tags: icon=moof, font=San Francisco" \
         -d "The cat is on the roof again" ntfy.sh/$TOPIC

    curl -H "Click: https://computerhistory.org/" -d "Worth reading" ntfy.sh/$TOPIC          # with a QR code
    curl -H "Attach: https://example.com/cat.jpg" -d "Look at this" ntfy.sh/$TOPIC           # a picture from the web
    curl -T cat.jpg -H "Filename: cat.jpg" -H "Message: Look at this" ntfy.sh/$TOPIC        # or a file from here

It's on the board within half a minute. The same page, http://thinkcentre.local:8342/post, has the board first, then flights, lottery tickets and stocks. With `?notices`, `?flights`,
`?lotto` or `?stocks` at the end it has only that, and a link to the rest. It shows what's up, keeps itself up to date, and takes down one or all of them.
So does `./ntfybs --delete`, which shows each one and asks, or `./ntfybs --delete all`, which doesn't ask.
Its Picture box takes a name from the lists below, or the web address of a photo.

| What | How | What it does |
|---|---|---|
| Title | `Title:` | The heading on the card. Without one, there isn't any |
| Message | the text | On the card, as large as it fits. If it's too long, a click of the right knob shows all of it |
| Priority | `Priority: 4` or `high` | It comes before the others, its card has a frame that blinks, and it pops up once over whatever's on the screen |
| | `Priority: 5` or `urgent` | The same, but it's an emergency: it stays up for 20 seconds, whatever Alerts is set to, and comes back every two minutes for an hour |
| | the rest | Pops up once, if Alerts is set to "Info and up" (hold the right knob there) |
| Link | `Click:` | A QR code beside the card, up to 270 letters. A click holds the card up close, with the code on it. When the notice pops up, the box goes back and forth between the words and the code, if it's up for 8 seconds or more |
| Picture | `Attach:`, or a file | Beside the card, in black and white dots. A click fills the screen with it, or if there's a link too, holds the card up close with both. Only JPEG, GIF (its first picture) and PNG, up to 15 MB |
| Icon | the tag `icon=moof` | That picture beside the card, over the QR code if there's a link. In an alert, it takes the place of the face with the "!" |
| Font | the tag `font=London` | One of the first Mac's fonts, for the words on the card |

Emoji in the message turn into the nearest picture in Cairo. Without a picture, a link or an icon, the card gets one of the engravings below.

**The Quiet button** lets only emergencies pop up until 4 in the morning. Pressed twice, nothing does. They're all still on the board.

**Throw one away** by holding the right knob, then OK. It's deleted at ntfy, too, and so it goes from every telephone that has it.

**The board by itself** is at `http://<the thinkcentre>:8343/noticeboard/`.

## Icons

`./ntfybs -i` takes part of a name, too, and lets you pick if a few have it. It reads the names from the lines here that start with one.

All of these, and the engravings, can be seen at `http://<the thinkcentre>:8343/pictures`. The posting page has a link to pick one from there.

Capitals and spaces don't matter. By Susan Kare, from Cairo:
`moof`, `clarus`, `dogcow`, `dog`, `ice cream`, `fish`, `leaf`, `pear`, `house`, `music`, `clef`, `die`, `dice`, `daisy`, `rose`, `cactus`, `up`, `film`, `right`, `pin`, `palm`, `eye`, `chair`, `bottle`, `cake`, `wine`, `moon`, `star`, `pineapple`, `boots`, `watch`, `left`, `bow`, `bulb`, `idea`, `sun`, `note`, `strawberry`, `grapes`, `tv`, `television`, `office`, `trolley`, `wave`, `waves`, `train`, `crab`, `pine`, `christmas tree`, `ankh`, `horus`, `knife`, `tower`, `skyscraper`, `envelope`, `mail`, `eagle`, `bird`, `hibiscus`, `flower`, `sunflower`, `down`, `coffee`, `tea`, `lizard`, `dinosaur`, `tree`, `suitcase`, `egg`, `breakfast`, `pencil`, `glasses`, `frog`, `ant`, `bug`, `turtle`, `key`, `planet`, `saturn`, `arrow`, `paintbrush`, `spray can`, `truck`, `face`, `baby`, `hand`, `point`, `anchor`, `firecracker`, `party`, `glove`, `mitten`, `shamrock`, `clover`, `cross`, `first aid`, `bandage`, `bell`, `match`, `fire`, `duck`, `lemon`, `ball`, `car`.

And larger ones:
`happy mac`, `mac`, `bomb`, `alert`, `question`, `wristwatch`, `trash`, `floppy`, `disk`, `folder`, `document`, `kermit`, `macpaint`, `jet`, `airplane`, `burger`, `bicycle`, `8 ball`, `detective`, `volcano`, `hurricane`.

## Engravings

From the 1880s. `icon=` takes these too, on the board (an alert that pops up keeps its "!"). When there's an icon of the same name, say `icon=engraved duck`.

`acorn`, `album`, `all seeing glasses`, `anchor`, `anvil`, `armchair`, `armillary`, `atlas`, `aunt`, `bacchante`, `badger seal`, `ball`, `ballerina`, `balloon`, `ballplayers`, `band instruments`, `bandstand`, `barrel`, `basket of fruit`, `baskets`, `bear`, `bee`, `beehive`, `beer`, `beetle`, `bell`, `bicycle`, `big head`, `big padlock`, `billiards`, `bird and grapes`, `birdcage`, `bock beer`, `boot`, `boot rack`, `bottle thief`, `bottles`, `bow`, `bowler`, `boxcar`, `braids`, `buck`, `buffalo`, `bull`, `bulldogs`, `butterfly`, `by cable`, `by telegraph`, `calendar watch`, `camel`, `cannon salute`, `capering jester`, `carpenter`, `cat`, `circus horse`, `circus rider`, `clock`, `coach`, `coal`, `cook in the stove`, `cow`, `cow and calf`, `cows head`, `crane`, `creeping fool`, `crockery`, `crowd of hens`, `crowing`, `crown`, `cuckoo clock`, `cupid`, `dancer`, `dandy`, `decanter`, `dentist`, `dessert`, `devil`, `dog and box`, `dogcart`, `donkey`, `druggists`, `duck`, `eagle`, `eagle druggist`, `ear`, `editorial`, `elephant`, `engine`, `enormous pig`, `ewe and lamb`, `eye`, `eyes`, `faithful dog`, `false teeth`, `fancy boot`, `fare`, `finis`, `fire engine`, `fireplace`, `fish`, `fishmonger`, `flock`, `flower girl`, `fountain`, `fox`, `frog`, `frog in reeds`, `fruit`, `fruit bowl`, `full sail`, `galloper`, `general news`, `gentleman`, `globe`, `goat`, `goat and dandy`, `goat with drum`, `good luck`, `gossiping hens`, `grand bed`, `grand hotel`, `grand piano`, `grapes`, `grin`, `grizzly`, `guard`, `hammer`, `handshake`, `hardware`, `hat stand`, `hats`, `hen`, `hen and chicks`, `herring`, `hog`, `home news`, `horse in plaid`, `horse race`, `horses head`, `horseshoe watch`, `hound`, `humorous`, `jester`, `juggler`, `king`, `knight`, `ladies`, `lady`, `lady and shoe`, `lamp`, `lamps`, `laurels`, `leaping jester`, `ledger`, `lion`, `lion druggist`, `lion hat`, `literary`, `little man`, `little owl`, `locomotive`, `lunch`, `mantel clock`, `masquerade`, `mastiff`, `milkmaid`, `miss`, `monkey druggist`, `moose`, `mortar`, `mower`, `mule`, `music`, `newfoundland`, `newsboy`, `night owl`, `oak`, `obelisk`, `oil well`, `old friends`, `old gent`, `old woman`, `omnibus`, `open trunk`, `our country`, `owl`, `padlock`, `palette`, `pancakes`, `parasol`, `parlor stove`, `parlor things`, `perch`, `pestle`, `phaeton`, `phoenix`, `piano`, `pie`, `pierrot`, `pig`, `pig rider`, `pigs`, `pitcher`, `press room`, `pump`, `punch`, `quill`, `rabbit`, `rakings`, `ram`, `ribbon`, `riverboat`, `roadrunner`, `rooster`, `rooster carried off`, `rose`, `roses`, `row of clocks`, `row of shoes`, `runaway`, `saddle`, `safe`, `sailor`, `santa`, `santa at the chimney`, `saw blade`, `scholar`, `schooner`, `scientific`, `scissors`, `sculptor`, `shaggy dog`, `sheaf`, `ship`, `shirt`, `shoe`, `side wheeler`, `skull`, `sloop`, `sofa`, `soldier`, `songbird`, `spectacles`, `sphinx`, `stag`, `stagecoach`, `star`, `stationery`, `steamer trunk`, `steeple clock`, `stooping rooster`, `stork`, `stout man`, `stove`, `stoves`, `straw hat`, `streetcar`, `string of fish`, `study`, `sulky`, `surrey`, `swallow`, `swallowtail`, `sweethearts`, `tailor`, `teapot`, `thin man`, `tiger`, `tools`, `top hat`, `tortoise`, `train`, `treasure trunk`, `trotter`, `trunk`, `trunk up`, `turkey`, `turkey hen`, `turtle`, `two bears`, `two books`, `two horses`, `two rabbits`, `umbrella`, `vase of birds`, `victory`, `villa`, `violin`, `wagon`, `walking lion`, `wall clock`, `waltz`, `washstand`, `watch`, `watchdog`, `water mill`, `wheel`, `white elephant`, `white pig`, `wine bottles`, `wise man`, `wooden chair`

## Fonts

`New York`, `Chicago`, `Geneva`, `Monaco`, `Venice`, `London`, `Athens`, `San Francisco`, `Toronto`, `Los Angeles`. The words look best in `New York`, which is what you get without a tag.

## Where pictures go

The data service gets the picture, never the display. It only opens JPEG, GIF and PNG, whatever the file's called, and no larger than 40 megapixels; it only asks
public addresses, not anything at home; and it doesn't write down the file it got. What it keeps is a small gray copy of its own, which is deleted along
with its notice: after a day, or when it's thrown away.

## A flight to follow

Flights go to a topic of their own, `NTFY_FLIGHTS` in `settings.env`, and show in the Flight Tracker. The date, the time it leaves if you know it, the flight, and a note:

    2027/02/06 UA131 Bee Return
    2/6 6:45pm UA131 Bee Return

    ./ntfybs flight 2027/02/06 18:45 UA131 Bee Return

The day and time are the ones where it leaves, as on the ticket. Without a time, it watches the same flight number on the days before, and goes by those. Post it again to change it, and drop it
at http://thinkcentre.local:8342/post?flights. It pops up the day before, three hours before, when it's up, 45 minutes before it lands and when it's down, as a Notice. If the plane says something's wrong,
that's an Emergency.

An airline's small planes often belong to somebody else and call themselves something else. If it can't find one, post it by the name it flies under, such as `RPA4412`.

## A lottery ticket

Tickets go to one more topic, `NTFY_LOTTERY`, and show in the Lottery. The easy way is the posting page: pick the numbers there, or copy its instructions into an app on your phone that can
read photos, give it pictures of your tickets, and paste back what it says. There's also a line of words. The game, the first drawing, how many drawings, and the numbers:

    ./ntfybs ticket powerball 12/30 4 8 15 16 23 12
    ./ntfybs ticket take 5 x7 both 3 9 21 30 38 \; 1 2 3 4 5
    ./ntfybs ticket win 4 12/30 box 0427
    ./ntfybs ticket tickets.json

The Powerball, Mega Ball or Millionaire Ball is the last number. Without a day it's the next drawing. The games are Powerball, Mega Millions, Millionaire for Life, Lotto, Take 5, Numbers and Win 4.

As JSON, all but `game` and `plays` can be left out:

    {"tickets": [{"game": "powerball", "first_draw": "2026-12-30", "last_draw": "2027-01-06", "power_play": true, "note": "Office pool",
                  "plays": [{"numbers": [4, 8, 15, 16, 23], "bonus": 12}]}]}

`time` is `midday`, `evening` or `both`, for the games that are drawn twice a day; `draws` can stand in for `last_draw`; a play can have a `multiplier` (Mega Millions), and a `type` and `bet` (Numbers and Win 4).

It checks every drawing the ticket is good for, with the numbers New York State publishes, usually by the next morning. A winner takes over the whole screen, and a big one comes back every two minutes for
an hour. A click ends it. It only names an amount when that's fixed: a jackpot, or a share of a pool, isn't. Always have the ticket itself checked at a store. A ticket goes three days after its last drawing, and a winner after a month.
