"""What the Genki folder teaches: beginner's Japanese, about as far as the first part of a first textbook goes. The words here are ours.

Japanese is written with spaces between words, as for beginners. A particle has a - before it, since three of them aren't
said the way they're spelled (は wa, へ e, を o); = is the same, but it belongs to its word, as in こんにち=は."""

_ROWS = {"": "あいうえお", "k": "かきくけこ", "s": "さしすせそ", "t": "たちつてと", "n": "なにぬねの", "h": "はひふへほ", "m": "まみむめも",
         "y": "や\0ゆ\0よ", "r": "らりるれろ", "w": "わ\0\0\0を", "g": "がぎぐげご", "z": "ざじずぜぞ", "d": "だぢづでど", "b": "ばびぶべぼ", "p": "ぱぴぷぺぽ"}
ROMAJI = {c: k + v for k, row in _ROWS.items() for c, v in zip(row, "aiueo") if c != "\0"}
ROMAJI.update({"し": "shi", "ち": "chi", "つ": "tsu", "ふ": "fu", "じ": "ji", "ぢ": "ji", "づ": "zu", "を": "o", "ん": "n"})
_SAID = {"は": "wa", "へ": "e", "を": "o"}


def _spell(word):
    word = "".join(chr(ord(c) - 0x60) if "ァ" <= c <= "ヶ" else c for c in word)          # katakana as hiragana
    out, double = "", False
    for k, c in enumerate(word):
        if c == "っ":
            double = True
            continue
        if c in "ゃゅょ" and out.endswith("i"):
            out = out[:-1] + ("" if out.endswith(("shi", "chi", "ji")) else "y") + dict(zip("ゃゅょ", "auo"))[c]
            continue
        new = out[-1:] if c == "ー" else ROMAJI.get(c, {"、": ",", "。": ".", "？": "?", "！": "!"}.get(c, c))
        if c == "ん" and word[k + 1:k + 2] and word[k + 1] in "あいうえおやゆよ":
            new = "n'"
        if double:
            new, double = ("t" if new[0] == "c" else new[0]) + new, False
        out += new
    return out


def romaji(text):
    """How it's said, in our letters."""
    out = []
    for word in text.split():
        head, *tails = word.replace("=", "-=").split("-")
        said = _spell(head)
        for t in tails:
            joined, t = t[:1] == "=", t.lstrip("=")
            said += ("" if joined else " ") + _SAID.get(t[:1], _spell(t[:1])) + _spell(t[1:]) if t[1:].strip("、。？！") == "" else \
                    ("" if joined else " ") + _spell(t)
        out.append(said)
    return " ".join(out)


def written(text):
    """Without the marks."""
    return text.replace("-", "").replace("=", "")


# -- hiragana -----------------------------------------------------------------

CHART = ["あいうえお", "かきくけこ", "さしすせそ", "たちつてと", "なにぬねの", "はひふへほ", "まみむめも", "や ゆ よ", "らりるれろ", "わ   を", "ん"]
VOICED = {"か": ["がぎぐげご"], "さ": ["ざじずぜぞ"], "た": ["だぢづでど"], "は": ["ばびぶべぼ", "ぱぴぷぺぽ"]}

# kana: (a word with it, what it means, a picture from Cairo, what the letter looks like)
KANA = {
    "あ": ("あひる", "duck", "~", "An apple, with a stem and a knife through it. A is for apple."),
    "い": ("いぬ", "dog", "z", "Two eels, side by side."),
    "う": ("うみ", "sea", "I", "An ear, turned to hear somebody say \u201cooh\u201d."),
    "え": ("えんぴつ", "pencil", "a", "An energetic person, running, with a hat on."),
    "お": ("おんがく", "music", "&", "A golf ball about to roll over the green: \u201coh!\u201d"),
    "か": ("かぎ", "key", "f", "A kite, with a bit of string flying loose."),
    "き": ("き", "tree", "^", "A key, with its teeth at the top."),
    "く": ("てぶくろ", "gloves", "v", "A cuckoo\u2019s open beak."),
    "け": ("とけい", "watch", "<", "A keg, standing on its end next to a post."),
    "こ": ("こども", "child", "m", "Two koi, swimming around in a pond."),
    "さ": ("さかな", "fish", '"', "A sad face with its chin stuck out."),
    "し": ("しま", "island", "1", "A fish hook. She caught a fish."),
    "す": ("いす", "chair", "3", "A swing, with a loop in the rope: \u201cswoosh!\u201d"),
    "せ": ("せかい", "world", "g", "Someone on somebody\u2019s knee, about to say something."),
    "そ": ("そら", "sky", "@", "One long zigzag of thread, so you can sew."),
    "た": ("たまご", "egg", "`", "It nearly spells ta: a t, and a small a next to it."),
    "ち": ("いちご", "strawberry", "B", "A cheerleader with her chest out. Or a 5, wearing a hat."),
    "つ": ("つき", "moon", "7", "A big wave: a tsunami."),
    "て": ("てがみ", "letter", "S", "A telephone pole, leaning in the wind."),
    "と": ("とり", "bird", "U", "A toe with a thorn in it."),
    "な": ("なし", "pear", "$", "A nun, kneeling in front of a cross."),
    "に": ("かに", "crab", "K", "A needle, and the thread that goes with it."),
    "ぬ": ("いぬ", "dog", "z", "Noodles, and the chopsticks in them. The loop at the end is one that got away."),
    "ね": ("めがね", "glasses", "b", "A cat, next to a post, with its tail curled up. Neko is a cat."),
    "の": ("のみもの", "something to drink", "6", "A sign that says no: a circle with a line through it."),
    "は": ("はな", "flower", "Z", "A post, and somebody next to it with a loop for a foot: \u201cha!\u201d"),
    "ひ": ("ひと", "person", "n", "A wide grin: \u201chee hee!\u201d"),
    "ふ": ("ふね", "ship", "t", "Mount Fuji, more or less, with clouds on both sides."),
    "へ": ("へや", "room", "", "A hill. Heaven\u2019s above it."),
    "ほ": ("ほし", "star", "8", "Ha with one more line on top: ho ho ho, a hat."),
    "ま": ("まち", "town", "E", "Mama, with two pairs of arms and a bow."),
    "み": ("みぎ", "right", "-", "A musical note that\u2019s fallen over: do, re, mi."),
    "む": ("むし", "insect", "c", "A cow, with a curly tail and one ear off to the side: \u201cmoo\u201d."),
    "め": ("め", "eye", "2", "Noodles again, but tidy: no loop at the end. Me is an eye, and it looks a bit like one."),
    "も": ("もり", "forest", "#", "A fish hook with two worms on it, to catch more."),
    "や": ("やね", "roof", "%", "A yak, with one horn."),
    "ゆ": ("ふゆ", "winter", "L", "A fish on its side, going the other way: a U-turn."),
    "よ": ("よる", "night", "7", "A yo-yo, on its string."),
    "ら": ("さくら", "cherry blossom", "(", "A rabbit sitting up, with one ear."),
    "り": ("ひだり", "left", "=", "Two reeds by a river."),
    "る": ("かえる", "frog", "kermit", "A route with a loop at the end of it. Ro is the one without."),
    "れ": ("これ", "this", "p", "Somebody next to a post, ready to run off: the foot points away."),
    "ろ": ("ろうそく", "candle", "u", "A road, winding down a hill. No loop at the end."),
    "わ": ("わし", "eagle", "U", "Ne without the tail: the cat has turned around. \u201cWow!\u201d"),
    "を": ("みず-を のむ", "to drink water", "6", "Somebody stepping into cold water: \u201coh!\u201d It\u2019s only ever the particle o."),
    "ん": ("でんき", "light", "?", "An n, written in a hurry. No word starts with it."),
}

# -- numbers ------------------------------------------------------------------

DIGITS = ["", "いち", "に", "さん", "よん", "ご", "ろく", "なな", "はち", "きゅう"]
_ODD = {300: "さんびゃく", 600: "ろっぴゃく", 800: "はっぴゃく", 1000: "せん", 3000: "さんぜん", 8000: "はっせん"}
ALSO = {0: "or れい", 4: "or し", 7: "or しち", 9: "or く"}


def parts(n):
    """[(how much, how it's said, how it's written)], biggest first."""
    if n == 0:
        return [(0, "ゼロ", "〇")]
    out = []
    if n >= 10000:
        q = n // 10000
        out.append((q * 10000, "".join(p[1] for p in parts(q)) + "まん", "".join(p[2] for p in parts(q)) + "万"))
    for unit, said, sign in ((1000, "せん", "千"), (100, "ひゃく", "百"), (10, "じゅう", "十"), (1, "", "")):
        d = n // unit % 10
        if d:
            first = d == 1 and unit > 1
            out.append((d * unit, _ODD.get(d * unit) or ("" if first else DIGITS[d]) + said, ("" if first else "一二三四五六七八九"[d - 1]) + sign))
    return out


NUMBERS = [(n, "") for n in range(1, 11)] + [
    (0, "Ze-ro came from English. Rei is what the weather forecast says."), (11, "Ten, one. That\u2019s all there is to it."), (12, "Months in a year, and hours on a clock"),
    (17, "The syllables in a haiku"), (20, "Two, ten"), (36, "Views of Mount Fuji, by Hokusai. He did ten more."), (47, "Prefectures in Japan"), (55, "\u201cGo go!\u201d"),
    (88, "Temples on the pilgrimage around Shikoku. Also keys on a piano."), (99, "Luftballons"), (100, "One hundred is only hyaku, with no one in front"), (128, "Kilobytes in the first Macintosh"),
    (300, "Byaku, not hyaku. It\u2019s easier to say."), (342, "Dots down this screen"), (365, "Days in a year"), (512, "Dots across this screen"),
    (600, "Roku and hyaku run together"), (800, "So do hachi and hyaku"), (1000, "Cranes to fold, for a wish"), (1984, "The Macintosh comes out"), (3000, "Zen, not sen"),
    (3776, "Meters up Mount Fuji"), (8000, "Hachi and sen run together"), (10000, "Japanese counts in ten thousands. The biggest bill is one of these, in yen."),
    (100000, "Ten ten-thousands"), (1000000, "A hundred ten-thousands. In yen, it\u2019s a small car.")]

COUNTERS = [
    ("Things", "ひとつ ふたつ みっつ よっつ いつつ むっつ ななつ やっつ ここのつ とお"),
    ("People", "ひとり ふたり さんにん よにん ごにん ろくにん しちにん はちにん きゅうにん じゅうにん"),
    ("O\u2019clock", "いちじ にじ さんじ よじ ごじ ろくじ しちじ はちじ くじ じゅうじ"),
    ("Minutes", "いっぷん にふん さんぷん よんぷん ごふん ろっぷん ななふん はっぷん きゅうふん じゅっぷん"),
    ("Years old", "いっさい にさい さんさい よんさい ごさい ろくさい ななさい はっさい きゅうさい じゅっさい")]

# -- vocabulary ---------------------------------------------------------------

# (Cairo's picture, the word, in kanji if it usually is, in English, a sentence with it, what that means)
WORDS = [
    ("z", "いぬ", "犬", "dog", "いぬ-が います。", "There\u2019s a dog."),
    ('"', "さかな", "魚", "fish", "さかな-を たべます。", "I eat fish."),
    ("\\", "コーヒー", "", "coffee", "コーヒー-を のみます。", "I drink coffee."),
    ("%", "いえ", "家", "house", "あれ-は わたし-の いえ です。", "That\u2019s my house over there."),
    ("D", "テレビ", "", "television", "よる、 テレビ-を みます。", "I watch television at night."),
    ("<", "とけい", "時計", "watch, clock", "この とけい-は いくら です-か。", "How much is this watch?"),
    ("S", "てがみ", "手紙", "letter", "ともだち-に てがみ-を かきます。", "I write a letter to a friend."),
    ("b", "めがね", "", "glasses", "わたし-の めがね-は どこ です-か。", "Where are my glasses?"),
    ("f", "かぎ", "", "key", "かぎ-が ありません。", "The key isn\u2019t here."),
    ("_", "かばん", "", "bag", "かばん-は つくえ-の した です。", "The bag is under the desk."),
    ("H", "でんしゃ", "電車", "train", "でんしゃ-で いきます。", "I go by train."),
    ("@", "てんき", "天気", "weather", "きょう-は いい てんき です-ね。", "Nice weather today, isn\u2019t it?"),
    ("7", "つき", "月", "moon", "つき-が きれい です。", "The moon is beautiful."),
    ("8", "ほし", "星", "star", "そら-に ほし-が あります。", "There are stars in the sky."),
    ("^", "き", "木", "tree", "おおきい き です-ね。", "That\u2019s a big tree, isn\u2019t it?"),
    ("Z", "はな", "花", "flower", "はは-に はな-を あげます。", "I give flowers to my mother."),
    ("U", "とり", "鳥", "bird", "き-の うえ-に とり-が います。", "There\u2019s a bird at the top of the tree."),
    ("e", "かめ", "", "turtle", "かめ-は はやくない です。", "Turtles aren\u2019t fast."),
    ("K", "かに", "", "crab", "かに-は たかい です。", "Crab is expensive."),
    ("`", "たまご", "卵", "egg", "あさ、 たまご-を たべます。", "I eat eggs in the morning."),
    ("5", "ケーキ", "", "cake", "ケーキ-を ふたつ ください。", "Two cakes, please."),
    ("!", "アイスクリーム", "", "ice cream", "アイスクリーム-が すき です。", "I like ice cream."),
    ("B", "いちご", "", "strawberry", "この いちご-は おいしい です。", "These strawberries are delicious."),
    ("C", "ぶどう", "", "grapes", "ぶどう-は あまい です。", "Grapes are sweet."),
    ("$", "なし", "", "pear", "なし-を みっつ かいました。", "I bought three pears."),
    ("6", "ワイン", "", "wine", "ワイン-は のみません。", "I don\u2019t drink wine."),
    ("4", "おさけ", "お酒", "alcohol, sake", "おさけ-は はたち-から です。", "Alcohol is from the age of twenty."),
    ("3", "いす", "", "chair", "いす-の した-に ねこ-が います。", "There\u2019s a cat under the chair."),
    ("a", "えんぴつ", "", "pencil", "それ-は だれ-の えんぴつ です-か。", "Whose pencil is that?"),
    ("&", "おんがく", "音楽", "music", "まいにち おんがく-を ききます。", "I listen to music every day."),
    ("A", "うた", "歌", "song", "この うた-が だいすき です。", "I love this song."),
    ("2", "め", "目", "eye", "いぬ-の め-は おおきい です。", "The dog\u2019s eyes are big."),
    ("p", "て", "手", "hand", "て-を あらいます。", "I wash my hands."),
    ("n", "おとこ-の ひと", "男の人", "man", "あの おとこ-の ひと-は せんせい です。", "That man is a teacher."),
    ("o", "おんな-の ひと", "女の人", "woman", "おんな-の ひと-が ふたり います。", "There are two women."),
    ("m", "こども", "子供", "child", "こども-が こうえん-で あそびます。", "Children play in the park."),
    ("I", "うみ", "海", "sea", "なつ、 うみ-で およぎます。", "In summer, I swim in the sea."),
    ("1", "しま", "島", "island", "にほん-は しま-が おおい です。", "Japan has a lot of islands."),
    ("E", "かいしゃ", "会社", "company, office", "ちち-は かいしゃ-に いきます。", "My father goes to the office."),
    ("x", "びょういん", "病院", "hospital", "びょういん-は えき-の まえ です。", "The hospital is in front of the station."),
    ("?", "でんき", "電気", "light, electricity", "でんき-を つけて ください。", "Please turn on the light."),
    ("J", "きしゃ", "汽車", "steam train", "きしゃ-は とても ふるい です。", "The steam train is very old."),
    ("v", "てぶくろ", "手袋", "gloves", "ふゆ-は てぶくろ-が いります。", "You need gloves in winter."),
    ("u", "ろうそく", "", "candle", "ケーキ-に ろうそく-が じゅっぽん あります。", "There are ten candles on the cake."),
    ("L", "クリスマス", "", "Christmas", "クリスマス-は らいしゅう です。", "Christmas is next week."),
    ("(", "さくら", "桜", "cherry blossom", "はる-は さくら-が きれい です。", "In spring the cherry blossoms are beautiful."),
    ("~", "あひる", "", "duck", "あひる-が いけ-に います。", "There\u2019s a duck in the pond."),
    ("c", "むし", "虫", "insect", "むし-は すき-じゃない です。", "I don\u2019t like insects."),
    ("l", "トラック", "", "truck", "おおきい トラック-が きました。", "A big truck came."),
    ("P", "ナイフ", "", "knife", "ナイフ-で パン-を きります。", "I cut bread with a knife."),
    (":", "くだもの", "果物", "fruit", "くだもの-を たくさん たべました。", "I ate a lot of fruit."),
    ("-", "みぎ", "右", "right", "ぎんこう-は みぎ です。", "The bank is on the right."),
    ("=", "ひだり", "左", "left", "ひだり-に まがって ください。", "Please turn left."),
    ("+", "うえ", "上", "up, on top", "ほん-は テレビ-の うえ です。", "The book is on top of the television."),
    ("[", "した", "下", "down, under", "いぬ-は いす-の した です。", "The dog is under the chair."),
    ("kermit", "かえる", "", "frog", "かえる-が ニュース-を よみます。", "The frog reads the news."),
]

# -- phrases ------------------------------------------------------------------

# (one says, that is, the other answers, that is, when)
PHRASES = [
    ("おはよう ございます。", "Good morning.", "おはよう。", "Morning.", "Until about eleven. Leave off gozaimasu with friends and family, not with your boss."),
    ("こんにち=は。", "Hello.", "こんにち=は。", "Hello.", "In the daytime. The last letter is the particle, so it\u2019s written ha and said wa: it used to be the start of \u201cAs for today\u2026\u201d"),
    ("こんばん=は。", "Good evening.", "こんばん=は。", "Good evening.", "After dark, when you meet. When you part for the night, it\u2019s oyasumi nasai."),
    ("おやすみなさい。", "Good night.", "おやすみ。", "Night.", "To someone who\u2019s about to go to bed, or when you are. The short one is for family and friends."),
    ("はじめまして。 マリア です。", "How do you do? I\u2019m Maria.", "どうぞ よろしく。", "Nice to meet you.", "The first time you meet somebody, and only then. Hajimemashite is \u201cfor the first time\u201d."),
    ("おなまえ-は？", "What\u2019s your name?", "たなか です。", "I\u2019m Tanaka.", "The o in front is for being polite about someone else\u2019s name. Your own is just namae."),
    ("ありがとう ございます。", "Thank you very much.", "いいえ、 いいえ。", "Not at all.", "Arigatou alone is for friends. For something that\u2019s over and done with, it\u2019s arigatou gozaimashita."),
    ("すみません。", "Excuse me.", "はい？", "Yes?", "To get past, to get a waiter, to say sorry for something small, and even to say thanks. If you learn only one, learn this."),
    ("ごめんなさい。", "I\u2019m sorry.", "だいじょうぶ です-よ。", "It\u2019s all right.", "To friends and family, when it\u2019s your fault."),
    ("いって きます。", "I\u2019m off!", "いってらっしゃい。", "See you when you\u2019re back.", "Whoever leaves the house says the first, and whoever stays says the second. Every time."),
    ("ただいま。", "I\u2019m home!", "おかえりなさい。", "Welcome back.", "The other half: whoever comes home, and whoever was there already."),
    ("いただきます。", "(before eating)", "どうぞ。", "Go ahead.", "Before the first bite, even alone. It thanks everyone who had a part in it, the fish included."),
    ("ごちそうさま でした。", "(after eating)", "いいえ。", "You\u2019re welcome.", "When you\u2019ve finished. In a small restaurant, say it to the cook on your way out."),
    ("これ-は いくら です-か。", "How much is this?", "さんびゃくえん です。", "It\u2019s 300 yen.", "Kore is this one here, sore is that one near you, and are is that one over there."),
    ("これ-を ください。", "I\u2019ll have this one, please.", "はい、 どうぞ。", "Here you are.", "In a shop, or pointing at a menu. Put what you want in place of kore."),
    ("トイレ-は どこ です-か。", "Where\u2019s the toilet?", "あそこ です。", "Over there.", "Works for anything you\u2019re looking for: eki-wa doko desu ka, where\u2019s the station?"),
    ("いま なんじ です-か。", "What time is it?", "よじ はん です。", "Half past four.", "Four o\u2019clock is yoji, not yonji. Han is half."),
    ("わかります-か。", "Do you understand?", "いいえ、 わかりません。", "No, I don\u2019t.", "Masen in place of masu makes it a no. That\u2019s true of every verb."),
    ("もう いちど おねがいします。", "Once more, please.", "いい です-よ。", "Sure.", "When it went by too fast. Yukkuri onegaishimasu asks for it slowly."),
    ("えいご-が わかります-か。", "Do you understand English?", "すこし わかります。", "A little.", "Everybody says a little. It can mean anything from hello to Shakespeare."),
    ("にほんご-で なん です-か。", "What is it in Japanese?", "\u201cねこ\u201d です。", "It\u2019s \u201cneko\u201d.", "Point at a cat while you say it."),
    ("おしごと-は なん です-か。", "What do you do?", "がくせい です。", "I\u2019m a student.", "Everybody asks. Shigoto is work, and o makes it polite."),
    ("おげんき です-か。", "How are you?", "はい、 げんき です。", "Yes, I\u2019m fine.", "Only when you haven\u2019t seen someone for a while. Genki is being well and full of energy, and also what this folder\u2019s called."),
    ("いっしょに ひるごはん-を たべません-か。", "Won\u2019t you have lunch with me?", "いい です-ね。", "That sounds good.", "Asking with masen ka is a polite way to invite. It leaves room for a no."),
    ("コーヒー、 のむ？", "Want some coffee?", "うん、 のむ！", "Yeah!", "Between friends. The short form of the verb, and your voice goes up."),
    ("きょう-は さむい です-ね。", "It\u2019s cold today, isn\u2019t it?", "そう です-ね。", "It is, isn\u2019t it?", "Ne asks for agreement, and you\u2019ll get it. It\u2019s how talk about the weather works everywhere."),
    ("にほん-は はじめて です-か。", "Is this your first time in Japan?", "はい、 そう です。", "Yes, it is.", "Taxi drivers want to know."),
    ("じゃ、 また あした。", "See you tomorrow, then.", "また-ね。", "See you.", "For people you\u2019ll see again soon. Sayounara is rather final."),
    ("かんぱい！", "Cheers!", "かんぱい！", "Cheers!", "Literally \u201cdry glass\u201d. Wait for it before you take a sip."),
    ("メリー クリスマス！", "Merry Christmas!", "よい おとし-を。", "Have a good new year.", "Yoi otoshi-o is only for the last days of December. From January 1, it\u2019s akemashite omedetou gozaimasu."),
]
