"""What the detective says. By the city's code for what was wrong, how a night starts, and how it ends.

These are real restaurants: a line can be as moody as it likes, but it can't accuse anybody of more than the code does."""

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
