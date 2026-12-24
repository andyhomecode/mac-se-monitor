"""What the detective says. By the city's code for what was wrong, how a night starts, and how it ends.

These are real restaurants: a line can be as moody as it likes, but it can't accuse anybody of more than the code does."""
import re

SAID = {
    "02A": ("It wasn’t cooked. Not all the way.", "The chicken had unfinished business.", "It needed more time. Don’t we all."),
    "02B": ("The hot food wasn’t hot.", "The soup had gone cold on me. They all do.", "It used to be hot. So did this town.", "The steam table had lost its steam.",
            "Lukewarm. Like my welcome.", "It was warm once. Then something died inside.", "I’ve had warmer handshakes from the D.A."),
    "02C": ("Somebody forgot to warm things up again.", "Leftovers. Nobody gave them a second chance."),
    "02D": ("It came out of a package, and it came out cold.",),
    "02F": ("It came raw. Nobody warned me.", "It was rare. Too rare."),
    "02G": ("The cold food was warming up to me.", "The fish was sweating. I hadn’t even asked it anything.", "It was supposed to be on ice. It wasn’t.", "The cold cuts weren’t so cold. They cracked in minutes.",
            "Forty-one degrees. That’s the law. They’d broken it.", "The milk was warmer than the waiter.", "The icebox was living a lie."),
    "02H": ("Things hadn’t cooled off the way they should.", "It needed to cool down. It took its time.", "Some things cool off too slowly. Grudges. Gravy."),
    "02I": ("Things hadn’t cooled off. I knew the feeling.",),
    "03A": ("Nobody could say where the goods came from.", "The goods had no papers.", "I asked who the supplier was. The room went quiet.", "It came from out of town. That’s all they’d tell me."),
    "03B": ("The clams had no I.D.", "The oysters clammed up. So did the clams."),
    "03C": ("A bad egg. Every town’s got one.", "The eggs were cracked. I’d crack too."),
    "04A": ("Nobody in charge had the papers.", "I asked to see a certificate. They showed me the door.", "The boss was out. The boss is always out.", "No license. Just a shrug.",
            "I said, who’s in charge here? They all looked at their shoes."),
    "04C": ("Bare hands. They left prints on everything.", "No gloves. An amateur.", "The sandwich had been handled."),
    "04D": ("Somebody’s hands weren’t clean.", "He said he’d washed his hands of it. He hadn’t."),
    "04H": ("The food had fallen in with bad company.", "The raw and the cooked were seen together.", "The lettuce knew too much about the chicken.", "Two foods. One cutting board. It never ends well.",
            "It was an innocent salad, once."),
    "04J": ("I asked for a thermometer. Nobody knew a thing.", "No thermometer. They were working on a hunch.", "How hot was it? Nobody could say."),
    "04K": ("A rat. There’s always a rat.", "I smelled a rat. I was right.", "Somebody ratted. It was a rat.", "The rat had been here longer than the chef.",
            "I followed the tail. It had a rat on it.", "He was big, gray, and he didn’t have a reservation."),
    "04L": ("Mice. They weren’t talking.", "The mice had left a trail. I didn’t need a magnifying glass.", "Somebody small had been here. Somebody with whiskers.", "It was quiet. Quiet as a mouse. That was the problem.",
            "They came for the cheese. They always come for the cheese.", "The mice ran the place. The chef just worked there.", "I asked for a table. The mice had it.", "Three mice. This time they saw everything."),
    "04M": ("Roaches. They’d seen it all.", "I hit the lights. The whole room ran.", "The roach gave me a look. He’d outlive us both.", "He had six legs and no alibi.",
            "They’d been in this town since before the subway.", "I turned on the lamp. Nobody stuck around for questions.", "A roach. He walked like he owned the place."),
    "04N": ("Flies. They buzzed when I came in.", "There was a fly in my soup. It was no accident.", "The flies had heard about the special.", "I wanted to be a fly on the wall. There was a line.",
            "The place was buzzing. Not in a good way.", "One fly’s a guest. More is a clientele."),
    "04O": ("An animal. It wasn’t on the menu.", "There was a cat. She’d been expecting me.", "Something with fur was on the payroll."),
    "05A": ("Something was wrong down in the pipes.",),
    "05C": ("The equipment had seen better days.", "The pans had a record as long as my arm."),
    "05D": ("There was nowhere to wash my hands of it.", "I looked for a sink. I’m still looking.", "The soap was a long walk away. Too long."),
    "05E": ("I asked for the washroom. There wasn’t one.",),
    "05F": ("They needed a bigger icebox.", "Too much food. Not enough cold."),
    "06A": ("The help could have used a hairnet.", "There was a hair. It wasn’t mine.", "His apron told me more than he did."),
    "06B": ("Somebody’d had a bite, or a smoke, on the job.", "There was a cup by the stove. It was still warm."),
    "06C": ("The goods were lying out in the open.", "The food had no cover. In this town, you need cover.", "Nobody was protecting the noodles.", "The onions needed a lid. We all need a lid.",
            "The rice was all alone. Anything could have happened.", "It was sitting there, uncovered. Like my case."),
    "06D": ("The counter wouldn’t come clean.", "I leaned on the counter. It leaned back.", "The knife had been used. Nobody’d washed it.", "The slicer had a past.",
            "The cutting board had scars. It didn’t want to talk.", "They wiped the place down. They missed something. They always do."),
    "06E": ("The ladle was left out to take the rap.", "The scoop was in over its head.", "A spoon. Out of place. Like me."),
    "06F": ("There was a rag. It didn’t belong there.", "The rag had been everywhere. It had no regrets.", "They threw in the towel. They should have washed it."),
    "06G": ("They had no plan. Neither did I.",),
    "08A": ("The place was too easy to get into, if you were small.", "There was a gap under the door. Somebody small would notice.", "I found a hole in the wall. I found a hole in their story.",
            "It was a good place to hide. If you had a tail.", "The place was asking for trouble. The kind with whiskers."),
    "08B": ("The garbage had a lid. Somebody lost it.", "The trash was out in the open. Like a confession.", "The garbage was talking. I could hear it from the street."),
    "08C": ("There was poison. It had no label.", "The bug spray was in the wrong hands.", "Bug spray. In a kitchen. I put my fork down."),
    "09A": ("The cans had taken a beating.", "The can was bent. It wouldn’t say who did it."),
    "09B": ("Something was thawing. Not the usual way.", "The shrimp was coming out of the cold.", "It was thawing on the counter. It had nowhere to go."),
    "09C": ("The counter had been around the block.", "The cutting board was past its prime. Who isn’t."),
    "09E": ("No sign said wash your hands.", "There should have been a sign. There’s never a sign."),
    "10A": ("The washroom told its own story.", "No paper. The oldest story in the city."),
    "10B": ("Somewhere, plumbing was up to something.", "Drip. Drip. Drip. It was trying to tell me something.", "It went down the drain. Then it thought about coming back.", "The pipes knew something.",
            "The sink was a dead end."),
    "10C": ("It was dark. Too dark.",),
    "10D": ("The air just hung there.", "The fan had quit. I didn’t blame it."),
    "10E": ("The icebox had no thermometer.", "How cold was it? The icebox wasn’t saying."),
    "10F": ("The walls had stories. They hadn’t been wiped off.", "I’ve seen cleaner getaways.", "The shelves had layers. So did the case.", "Dust doesn’t lie. It just lies there.", "The floor stuck to my shoe. I had a hunch it would.",
            "The stove was covering something up. Mostly grease.", "It was a tough case. The grease was tougher."),
    "10G": ("The dishes had a past.", "I got lipstick on my cup. It wasn’t my shade.", "The dishwasher was in hot water. It wasn’t hot enough.", "The forks weren’t clean. Nobody is."),
    "10H": ("The straws had been around.", "The paper cups had a history. They’re not supposed to."),
    "20-04": ("A poster was missing. I noticed.", "There was a pale square on the wall where a poster should be."),
    "20-06": ("They weren’t showing their grade.", "I asked about the grade. They changed the subject."),
    "20-08": ("There was a notice they hadn’t noticed.",),
    "28-01": ("The place was a nuisance. I’ve been called worse.",),
    "28-05": ("The label said one thing. I wasn’t so sure.",),
    "28-06": ("Nobody had called the exterminator.", "I asked who handled the bugs. Nobody handled the bugs.")}

# how a night starts. It really was that day. These go under the picture, so they're short
STARTS = ("It was a {day}.", "{day}. It was late.", "{day}. It figured.", "It had to be {day}.", "{day}. Of course.", "I hate {day}s.", "{day}. Bad coffee.")

CLEAN = (("I looked everywhere.", "I found nothing. Nothing at all."), ("Too clean, I thought.", "It was just clean."), ("I ran a finger along the shelf.", "Not a speck. I almost cried."),
         ("The kitchen was spotless.", "In this town? I checked twice."))
REST = ("That was all I had on them.", "The rest was small talk.", "I closed my notebook.", "I’d seen enough.", "I put the cap back on my pen.")
UNSAID = ("It’s all in the report.", "I wrote it down. I write everything down.")

# and how it ends, before the card. By the grade: X is closed, and a dash is still pending
ENDS = {
    "A": ("I ordered the soup.", "I took off my hat. I stayed for pie.", "Clean living. It still happens.", "I left a tip. Two bits.", "For once, I went home early.", "The coffee was good. I had two."),
    "B": ("I’d seen worse. I’d eaten worse.", "Not the best joint. Not the worst.", "Close. But this town’s full of close.", "I had the toast. Just the toast.", "It could go either way. Like everything here."),
    "C": ("I kept my hat on.", "I said I’d already eaten.", "I’ve known places like this. I’ve got the scars.", "I drank my coffee black. I didn’t drink much of it."),
    "-": ("The case was still open.", "The jury was out. So was I, in the rain.", "I’d be back. They knew I’d be back.", "Nobody was saying how it would end.", "Come back later, they said. They always say that."),
    "X": ("The lights went out at closing time. Early.", "I turned the sign around myself.", "It was curtains for the kitchen.", "The chairs were up. The party was over.")}

# what he makes of the place when he walks in, by the city's name for the cuisine. About the food, not the people, and true enough for an A
TASTES = {
    "Diner": ("The eggs weren’t the only thing scrambled.", "The coffee was bottomless. So was the night.", "The pie had been going around in circles. So had I.", "She called me hon. She called everybody hon."),
    "American": ("Meat loaf. Like Mother used to burn.", "American as apple pie. I asked what was in the pie.", "I ordered the blue plate. So was I.", "The special was hash. Nobody asks about hash.", "Ketchup. It covers up a lot of things.",
                 "Home cooking. I left home for a reason."),
    "New American": ("New American. I hardly knew the old one.", "Three peas on a big white plate. Somebody was hiding something.", "The menu used the word foam. I reached for my hat.", "Small plates. Big secrets."),
    "Californian": ("Californian. Too much sunshine for my line of work.", "Everything had an avocado on it. Everybody had an angle.", "Sprouts. I came three thousand miles from sprouts."),
    "Chinese": ("The duck was hanging in the window. It knew the score.", "My fortune cookie said, ask fewer questions.", "Hot and sour. Like every dame I ever knew.", "The dumplings were sealed. So were their lips.",
                "I ordered number 42. The number came up.", "The noodles were long. The night was longer.", "The dumplings came in a basket, steamed. So was I."),
    "Japanese": ("The fish was raw. So were my nerves.", "Everything was under wraps. Mostly seaweed.", "The wasabi hit me like a left hook.", "Sushi. A cold case.", "The noodles were in deep. So was I.", "The chef had a long knife and a short temper."),
    "Korean": ("The cabbage had been underground. It came up angry.", "Everybody at the table got grilled.", "Kimchi. It had been keeping quiet for months.", "It was served in a stone bowl. It crackled like a tip."),
    "Thai": ("One star, two stars, three. I said three. I was a fool.", "The curry was green. So was I.", "Sweet, sour, salty. I’d had clients like that.", "The basil was holy. Nothing else was."),
    "Southeast Asian": ("The soup had been up all night. It showed.", "There was lime. There was mint. There was trouble.", "The broth was clear. Nothing else was.", "The sandwich was pickled. So was the piano player."),
    "Asian/Asian Fusion": ("The menu covered a whole continent. So did my beat.", "Noodles. They get tangled. So do people.", "It was sweet and it was sour. It couldn’t make up its mind."),
    "Fusion": ("Fusion. Two cuisines walk in. One walks out.", "It was a taco. It was a dumpling. It had an alias.", "The menu was mixed up. So was I."),
    "Filipino": ("The pork was crisp. My shirt used to be.", "The vinegar had a bite. I had one too.", "The dessert was purple. I asked no questions."),
    "Indonesian": ("The peanut sauce was smooth. Too smooth.", "The rice table had twelve dishes. I had a dozen suspects."),
    "Indian": ("I asked for mild. They laughed.", "The lentils kept a low profile.", "The bread came out of the fire. I knew how it felt.", "A dozen spices. All of them had motives.", "The mango was sweet. It was a setup for the pickle."),
    "Pakistani": ("The kebab was on a skewer. I’d been in that spot.", "The stew had been simmering since the night before. Me too."),
    "Bangladeshi": ("The mustard went straight to my head.", "The fish had a lot of bones. Every story does."),
    "Afghan": ("The dumplings were under a blanket of yogurt. Sleeping, I hoped.", "The rice was hiding raisins. I had to dig."),
    "Italian": ("Italian. All mobbed up and no place to go.", "The meatballs sleep with the linguine.", "The sauce was red. I hoped it was sauce.", "The candle was stuck in a bottle. I knew the feeling.", "The spaghetti had an angle. Angel hair.",
                "They made me an offer. It came with a salad.", "The garlic hit me before I got through the door."),
    "Pizza": ("One slice. That’s how it starts.", "The pie was hot. Hot like stolen goods.", "Somebody wanted a piece of the action. Somebody wanted a slice.", "It came in a plain box. They always do.", "Extra cheese. There’s always something extra.",
              "I folded. In this town you always fold."),
    "French": ("The snails were slow to talk.", "The sauce had more alibis than I did.", "They said it was champagne. I said it was ginger ale.", "The soufflé was up. It couldn’t last.", "The onions made me cry. I blamed the onions.",
               "We’ll always have parsley."),
    "Spanish": ("The rice was yellow. I’d met braver rice.", "The ham was hanging from the ceiling. It wasn’t talking.", "The soup was cold. They said it was on purpose."),
    "Tapas": ("Small plates. They added up. So did the clues.", "A little here, a little there. That’s how they get you.", "The olives had been stuffed. By a professional."),
    "Portuguese": ("The cod had been salted away for years.", "The sardines were packed in tight. Like the uptown local."),
    "Greek": ("The cheese was on fire. Nobody called it in.", "The menu was twelve pages. The truth was on page nine.", "It was all Greek to me. The waiter translated.", "I came for the lamb. The lamb had other plans."),
    "Mediterranean": ("Olive oil. The smoothest talker in the room.", "The chickpeas had been crushed. I knew the feeling.", "It was all sunshine and lemons. I kept my coat on."),
    "Middle Eastern": ("The falafel was round, brown, and hard to crack.", "Something was turning on a spit. I let it talk.", "The eggplant went up in smoke. They called it a dip.", "The coffee was small, dark, and it could hurt you."),
    "Turkish": ("The coffee left grounds. Grounds for suspicion.", "The candy was a delight. That’s what worried me."),
    "Iranian": ("The rice had a crust. So did the waiter.", "Saffron. It’s worth more than my car."),
    "Armenian": ("The bread was flat. So was my wallet.", "The grape leaves were wrapped up tight."),
    "Moroccan": ("Of all the couscous joints, in all the towns.", "They lifted the lid. The steam told me plenty.", "Round up the usual spices."),
    "Egyptian": ("The beans had been buried a long time.", "I had questions. The place was a sphinx."),
    "African": ("The stew had peanuts in it, and no regrets.", "The rice was red. It had nothing to be ashamed of.", "The pepper came at me from behind."),
    "Ethiopian": ("No forks. No witnesses.", "The plate was made of bread. I ate the evidence."),
    "Mexican": ("The salsa had a temper.", "The beans had been fried once already. They did it again.", "The mole had been working undercover.", "There was a worm in the bottle. He’d seen better days.", "The guacamole was extra. The truth usually is.",
                "The taco spilled everything."),
    "Tex-Mex": ("The plate came out sizzling. It wanted attention.", "The chips were free. Nothing’s free.", "Yellow cheese. It covered the whole story."),
    "Latin American": ("The rice was in with the beans. They’d been together for years.", "The plantains had been around. They were sweeter for it.", "The empanada was hiding something. It was cheese.", "The pork had been roasted all night. I’ve had nights like that."),
    "Peruvian": ("The chicken was going around and around. Like the case.", "The fish never saw a stove. The lime did the job."),
    "Brazilian": ("They kept coming with the meat. They had swords.", "I turned my card to red. They kept coming."),
    "Chilean": ("The sea bass was going by another name.", "The empanada was sealed tight. I got it to open up."),
    "Caribbean": ("The chicken was a jerk. I’ve known a few.", "The pepper wore a little bonnet. It fooled nobody.", "Oxtail. The end of the road for somebody.", "The ginger beer hit back."),
    "Creole": ("The gumbo was dark and murky. My kind of soup.", "The rice was dirty. They put it on the menu."),
    "Soul Food": ("The greens had been stewing over something.", "The chicken was smothered. I had my first clue.", "The peas had a black eye. I didn’t ask who did it."),
    "Barbecue": ("Where there’s smoke, there’s brisket.", "The ribs were going to stick to me. They stuck to my tie.", "Slow and low. That’s how I work, too."),
    "Southwestern": ("The chili was a slow burn.", "The corn was blue. It was that kind of night."),
    "Hawaiian": ("There was pineapple on it. I’d seen a lot, but not that.", "The pig had been underground. He had it coming.", "The drink had an umbrella. I should have had one too."),
    "Australian": ("No more shrimp on the barbie.", "Everything was upside down. They said that was normal.", "Avocado on toast. I’d come to the end of the world.", "The coffee was flat and white. So was the alibi."),
    "Coffee/Tea": ("Black. Like my mood.", "The coffee was strong. It could have carried me home.", "There’s nothing like joe at midnight. Joe never asks questions.", "The tea leaves said, look behind the counter.", "Everybody here was wide awake. I found that suspicious.",
                   "Somebody spilled the beans."),
    "Bakery Products/Desserts": ("The rolls were hot. I had to ask where they got them.", "The cake had layers. So did her story.", "Sweet. Too sweet.", "A dozen, they said. I counted thirteen.", "The dough was missing. No, it was only rising.",
                                 "The icing was thick. What was it covering?"),
    "Donuts": ("Their stories had more holes than the donuts.", "There was a hole in it. Like every story in this town.", "A dozen glazed. I’ve seen eyes like that.", "The jelly was on the inside. It was an inside job.", "I found three cops there. It wasn’t about the case."),
    "Bagels/Pretzels": ("Everything on it. I wanted everything out of it.", "It was twisted. It was salty. It was a pretzel.", "The lox had been picked. An old trick.", "I got the hole story."),
    "Frozen Desserts": ("Rocky road. Tell me about it.", "It was a cold case. Thirty-one flavors.", "Two scoops. One for me. One for the newspapers.", "The vanilla looked innocent. It always does.", "It was melting. We didn’t have much time."),
    "Juice, Smoothies, Fruit Salads": ("I put the squeeze on an orange.", "The banana was yellow. It split.", "The kale was green. I felt worse.", "Somebody had been put through the blender."),
    "Pancakes/Waffles": ("The pancakes were stacked. So was the deck.", "I asked the waffle a straight question. You know how that goes.", "The syrup moved slow. I had all night."),
    "Hamburgers": ("The patty was between two buns. It was in a tight spot.", "I asked for it rare. A straight answer’s rarer.", "They held the pickles. For ransom, I figured.", "The fries were cut from the same old potato."),
    "Hotdogs": ("Don’t ask what’s in it. I asked.", "He was a real wiener. He had mustard on his tie.", "The dog was hot. It was a dog-day kind of town."),
    "Chicken": ("The chicken had crossed the wrong road.", "Wings. It hadn’t gotten far.", "Somebody’d played chicken. Somebody’d lost.", "Eleven herbs and spices. Not one would talk."),
    "Sandwiches": ("The club had three layers and no members.", "Ham on rye. I’ve worked with worse actors.", "It was a hero. This town could use one.", "The pickle was on the side. It didn’t want to get involved."),
    "Soups": ("There was something in the soup. I was in it, too.", "The soup of the day was yesterday’s news."),
    "Salads": ("The lettuce was a plant.", "The dressing was on the side. I like a side.", "The tomatoes were seeing red. Something had been tossed."),
    "Seafood": ("Something was fishy. It was the fish.", "The lobster was in hot water.", "The oysters weren’t opening up.", "The clams wanted a lawyer.", "It was the catch of the day. There’s always a catch."),
    "Steakhouse": ("The steak was rare. So is the truth.", "The martini was dry. The rain wasn’t.", "The knives were out. It was a steakhouse.", "High stakes. Two inches thick."),
    "Continental": ("Continental. The waiter had more class than the clientele.", "It was under glass. You could look, but you couldn’t touch."),
    "English": ("The peas were mushy. The motive was mushier.", "The kippers were smoked. So was the whole room.", "They were having tea. I was having doubts."),
    "Irish": ("The stew was thick. So was the plot.", "The stout was dark. I couldn’t see the bottom of it.", "The potatoes had eyes. They’d seen everything.", "Last call. It’s always last call for somebody."),
    "German": ("The sausage was worse than its bite.", "The cabbage was sour. We had that in common.", "The pretzel was in knots. So was my stomach.", "The beer came in a boot. I’ve drunk from worse."),
    "Scandinavian": ("The herring was red. I knew it.", "The sandwich had no top. It had nothing to hide."),
    "Eastern European": ("The dumplings were stuffed. They weren’t the only ones.", "The borscht was red. It didn’t mean anything.", "The cabbage was rolled. So was I, once.", "The soup had seen some winters."),
    "Russian": ("The vodka was cold. The trail was colder.", "The caviar was black. The books might have been red.", "The dressing was on the side. Whose side?"),
    "Jewish/Kosher": ("The pastrami was piled high. So were my questions.", "The pickle had been in a barrel. I’d been over one.", "The chicken soup said it could help. I told it everything.", "The mustard was strong. The waiter was stronger.",
                      "I asked how the fish was. He said, compared to what?"),
    "Vegetarian": ("No meat. The case had no bones.", "Everything was a vegetable. By morning, so was I.", "The tofu took on the flavor of whoever it was with.", "The burger was an impostor."),
    "Bottled Beverages": ("Everything had been bottled up.", "I hit the bottle. It was seltzer."),
    "Nuts/Confectionary": ("Nuts. That’s what I said, too.", "A sucker’s born every minute. They sold them for a nickel."),
    "Fruits/Vegetables": ("One bad apple. That’s all it takes.", "The grapes had heard something. On the vine."),
    "Haute Cuisine": ("The bill came on a silver tray. I came by subway.", "The menu had no prices. That was the first clue."),
    "Polynesian": ("The drinks were on fire. The night was young.", "It came in a coconut. Everything’s a coconut in the dark."),
    "Basque": ("The cheesecake was burnt. They said it was on purpose.", "The peppers were mild. One in ten was a killer."),
    "Other": ("They wouldn’t say what kind of food it was.", "The menu was a mystery. I like a mystery.", "I couldn’t place the food. It couldn’t place me.")}
# the same place under another name
ALIASES = {"New French": "French", "Vegan": "Vegetarian", "Lebanese": "Middle Eastern", "Polish": "Eastern European", "Czech": "Eastern European", "Creole/Cajun": "Creole", "Cajun": "Creole", "Chinese/Japanese": "Chinese", "Chinese/Cuban": "Chinese",
           "Hotdogs/Pretzels": "Hotdogs", "Sandwiches/Salads/Mixed Buffet": "Sandwiches", "Soups/Salads/Sandwiches": "Soups", "Chimichurri": "Latin American", "Not Listed/Not Applicable": "Other"}

# a last word for some of them, when it wasn't an A. Chinatown only where it is
GOODBYES = {
    "Chinatown": ("Let it go. It’s Chinatown.", "Forget it, Jake. It’s Chinatown.", "I walked home down Mott Street. Nobody said a word."), "Japanese": ("Sayonara.", "I bowed out."), "Italian": ("Arrivederci, meatball.", "Leave the gun. Leave the cannoli, too."),
    "French": ("Au revoir, soufflé.", "Here’s looking at you, quiche."), "Mexican": ("Adios. I took the back door.", "Hasta la vista, enchilada."), "Spanish": ("Adios, paella.",), "Australian": ("I said g’day. I meant goodbye.", "No worries, they said. I had a few."),
    "Pizza": ("I took my slice and got out.",), "Coffee/Tea": ("I took it to go. I had to go.",), "Donuts": ("I left with nothing. Just the hole.",), "German": ("Auf Wiedersehen, schnitzel.",), "Hawaiian": ("Aloha. It also means goodbye.",),
    "Seafood": ("The case sleeps with the fishes.",), "Steakhouse": ("Stick a fork in it. It was done.",), "Chicken": ("I flew the coop.",), "Frozen Desserts": ("I gave them the cold shoulder.",), "Bakery Products/Desserts": ("That’s the way it crumbles.",),
    "Diner": ("I left a dime and my regards.",), "Moroccan": ("It was the end of a beautiful friendship.",), "Jewish/Kosher": ("So sue me, he said. I wrote it down.",), "Russian": ("Do svidaniya. I turned up my collar.",), "Hamburgers": ("Where’s the beef? It’s in the report.",),
    "Irish": ("I raised a glass, and I left it there.",)}


def kind(case):
    """Which of these a place is."""
    if re.search(r"\bdiner\b|\bluncheonette\b", case["name"], re.I):
        return "Diner"
    what = ALIASES.get(case.get("cuisine"), case.get("cuisine"))
    return what if what in TASTES else "Other"


def goodbyes(case):
    what = kind(case)
    return GOODBYES.get("Chinatown" if what == "Chinese" and case.get("zip") in ("10002", "10013") else what, ())
