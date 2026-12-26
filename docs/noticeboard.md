# Sending a notice

The Notice Board shows what's been sent to our [ntfy](https://docs.ntfy.sh/publish/) topic in the last day. Send one with ntfy's app, its web page, or
anything that can make a web request. `$TOPIC` is `NTFY_TOPIC` in `settings.env`. Anyone who knows it can post, so keep it to yourself.

    curl -d "Dinner's ready" ntfy.sh/$TOPIC

    curl -H "Title: Clarus" -H "Priority: high" -H "Tags: icon=moof, font=San Francisco" \
         -d "The cat is on the roof again" ntfy.sh/$TOPIC

    curl -H "Click: https://computerhistory.org/" -d "Worth reading" ntfy.sh/$TOPIC          # with a QR code
    curl -H "Attach: https://example.com/cat.jpg" -d "Look at this" ntfy.sh/$TOPIC           # a picture from the web
    curl -T cat.jpg -H "Filename: cat.jpg" -H "Message: Look at this" ntfy.sh/$TOPIC        # or a file from here

It's on the board within half a minute.

| What | How | What it does |
|---|---|---|
| Title | `Title:` | The heading on the card. Without one, there isn't any |
| Message | the text | On the card, as large as it fits. If it's too long, a click of the right knob shows all of it |
| Priority | `Priority: 4` or `high` | It comes before the others, its card has a frame that blinks, and it pops up once over whatever's on the screen |
| | `Priority: 5` or `urgent` | The same, but it's an emergency: it comes back every two minutes for an hour |
| | the rest | Pops up once, if Alerts is set to "Info and up" (hold the right knob there) |
| Link | `Click:` | A QR code beside the card, up to 270 letters. A click makes it larger |
| Picture | `Attach:`, or a file | Beside the card, in black and white dots. A click fills the screen with it. Only JPEG, GIF (its first picture) and PNG, up to 15 MB |
| Icon | the tag `icon=moof` | That picture beside the card. In an alert, it takes the place of the face with the "!" |
| Font | the tag `font=London` | One of the first Mac's fonts, for the words on the card |

Emoji in the message turn into the nearest picture in Cairo. Without a picture, a link or an icon, the card gets one of the engravings below.

**Throw one away** by holding the right knob, then OK. It's deleted at ntfy, too, and so it goes from every telephone that has it.

**The board by itself** is at `http://<the thinkcentre>:8343/noticeboard/`.

## Icons

Capitals and spaces don't matter. By Susan Kare, from Cairo:
`moof`, `clarus`, `dogcow`, `dog`, `ice cream`, `fish`, `leaf`, `pear`, `house`, `music`, `clef`, `die`, `dice`, `daisy`, `rose`, `cactus`, `up`, `film`, `right`, `pin`, `palm`, `eye`, `chair`, `bottle`, `cake`, `wine`, `moon`, `star`, `pineapple`, `boots`, `watch`, `left`, `bow`, `bulb`, `idea`, `sun`, `note`, `strawberry`, `grapes`, `tv`, `television`, `office`, `trolley`, `wave`, `waves`, `train`, `crab`, `pine`, `christmas tree`, `ankh`, `horus`, `knife`, `tower`, `skyscraper`, `envelope`, `mail`, `eagle`, `bird`, `hibiscus`, `flower`, `sunflower`, `down`, `coffee`, `tea`, `lizard`, `dinosaur`, `tree`, `suitcase`, `egg`, `breakfast`, `pencil`, `glasses`, `frog`, `ant`, `bug`, `turtle`, `key`, `planet`, `saturn`, `arrow`, `paintbrush`, `spray can`, `truck`, `face`, `baby`, `hand`, `point`, `anchor`, `firecracker`, `party`, `glove`, `mitten`, `shamrock`, `clover`, `cross`, `first aid`, `bandage`, `bell`, `match`, `fire`, `duck`, `lemon`, `ball`, `car`.

And larger ones:
`happy mac`, `mac`, `bomb`, `alert`, `question`, `wristwatch`, `trash`, `floppy`, `disk`, `folder`, `document`, `kermit`, `macpaint`, `jet`, `airplane`, `burger`, `bicycle`, `8 ball`, `detective`, `volcano`, `hurricane`.

## Engravings

From the 1880s. `icon=` takes these too, on the board (an alert that pops up keeps its "!"). When there's an icon of the same name, say `icon=engraved duck`.

`atlas`, `balloon`, `ballplayers`, `beehive`, `beer`, `bicycle`, `bow`, `bulldogs`, `camel`, `cat`, `clock`, `coach`, `crane`, `crockery`, `duck`, `elephant`, `eye`, `eyes`, `fare`, `finis`, `fire engine`, `fish`, `fruit`, `globe`, `goat`, `handshake`, `jester`, `knight`, `ladies`, `lady`, `lion`, `lion hat`, `locomotive`, `newsboy`, `owl`, `parasol`, `piano`, `punch`, `rabbit`, `ship`, `stag`, `sulky`, `teapot`, `tiger`, `tortoise`, `turkey`, `umbrella`, `wagon`, `waltz`, `watch`.

## Fonts

`New York`, `Chicago`, `Geneva`, `Monaco`, `Venice`, `London`, `Athens`, `San Francisco`, `Toronto`, `Los Angeles`. The words look best in `New York`, which is what you get without a tag.

## Where pictures go

The data service gets the picture, never the display. It only opens JPEG, GIF and PNG, whatever the file's called, and no larger than 40 megapixels; it only asks
public addresses, not anything at home; and it doesn't write down the file it got. What it keeps is a small gray copy of its own, which is deleted along
with its notice: after a day, or when it's thrown away.
