"""Everyone who might come to the counter.

(tier, kind, name, hat, what they say, the line with a blank, the true word, two other words)
Tiers decide the nights they appear on. The three words of a guest must start with different letters.
"""
from dataclasses import dataclass

PLAIN, HASTY, POLTER, NOBLE, CHILD, NELL = "plain", "hasty", "polter", "noble", "child", "nell"


@dataclass(frozen=True)
class Guest:
    id: int
    tier: int
    kind: str
    name: str
    hat: str
    says: str
    line: str
    true: str
    others: tuple


_ROWS = [
    # Tier 1: short words
    (1, PLAIN, "Marge Dolan", "bonnet", "Sorry! Sorry. Was it tonight? I lost track of the time again.",
     "HERE LIES MARGE, ____ AS EVER", "LATE", "KIND", "PUNCTUAL"),
    (1, PLAIN, "Old Tam", "sailor", "Forty years at the nets. Never did learn to swim, mind.",
     "GONE BACK TO THE ____", "SEA", "HILLS", "OFFICE"),
    (1, CHILD, "Pip", "bow", "I had a dog. He was the best one.",
     "SHE IS WITH HER ____ NOW", "DOG", "TEACHER", "AUNT"),
    (1, PLAIN, "Cook Bramble", "chef", "They walked from three villages for my crust.",
     "SHE MADE THE BEST ____", "PIES", "HATS", "RULES"),
    (1, PLAIN, "Widow Ash", "veil", "He went first. I still set out his tea every night.",
     "TWO ____, ONE TABLE", "CUPS", "SPOONS", "ENEMIES"),
    (1, PLAIN, "Ned Cole", "miner", "No sun down the pit. I used to dream about it.",
     "GIVE HIM ____ AT LAST", "LIGHT", "COAL", "WAGES"),
    (1, CHILD, "Dot", "bow", "I was never scared of the dark. Not once. Well. Once.",
     "MOSTLY ____", "BRAVE", "ASLEEP", "MUDDY"),
    (1, PLAIN, "Farmer Hobb", "straw", "I talked to the herd more than my wife. She preferred it.",
     "HE KNEW HIS ____", "COWS", "WIFE", "LETTERS"),
    (1, PLAIN, "Baker Lund", "chef", "Up at three, every morning. I should like a lie-in now.",
     "PLEASE DO NOT ____ HIM", "WAKE", "FEED", "PRAISE"),
    (1, PLAIN, "Gus Tarry", "cap", "The roof was wet. The ladder was old. I told them not to fuss.",
     "HE SAID IT WAS ____", "FINE", "WET", "HAUNTED"),
    (1, CHILD, "Little Wren", "bow", "Mama tucked me in. She said goodnight twice.",
     "____ TIGHT, LITTLE WREN", "SLEEP", "HOLD", "RUN"),
    (1, PLAIN, "Mrs. Oakes", "straw", "It's the garden, dear. Who will water it?",
     "SHE MADE THINGS ____", "GROW", "SHINE", "WORSE"),
    (1, PLAIN, "Mr. Amble", "straw", "Forty hives, and stung only once. Well. Once was enough.",
     "UNDONE BY A ____", "BEE", "GOOSE", "RUMOR"),
    (1, PLAIN, "Tailor Nim", "none", "One got left in every hem. You'd find it when you sat down.",
     "HE ALWAYS FORGOT A ____", "PIN", "BIRTHDAY", "SLEEVE"),
    (1, PLAIN, "Mr. Kepp", "wizard", "I named one for her. She said it was a very small one. Far off, too.",
     "HE GAVE HER A ____", "STAR", "FRIGHT", "HORSE"),
    (1, PLAIN, "Viktor", "none", "We never finished the game. I am still waiting for Henrik.",
     "YOUR ____, HENRIK", "MOVE", "FAULT", "TROUSERS"),

    # Tier 2: medium words, and the difficult guests
    (2, PLAIN, "Postman Ives", "cap", "Rain. Snow. Dogs. Mostly dogs. Every letter got there.",
     "HE ALWAYS ____", "DELIVERED", "NAPPED", "BARKED"),
    (2, PLAIN, "Mr. Finch", "none", "Shh. I liked it best when nobody talked.",
     "AT LAST, SOME ____", "QUIET", "APPLAUSE", "WIND"),
    (2, PLAIN, "Madame Zora", "turban", "Ah. I knew you would be standing exactly there.",
     "SHE SAW IT ____", "COMING", "THROUGH", "BACKWARDS"),
    (2, HASTY, "Bertie Flint", "cap", "Quick, quick! They're starting my funeral without me!",
     "ALWAYS IN A ____", "HURRY", "TEMPER", "CUPBOARD"),
    (2, NOBLE, "Sir Loxley", "crown", "It was a goat. A big goat. But the song says otherwise. Print the song.",
     "HE SLEW THE ____", "DRAGON", "GOAT", "BISHOP"),
    (2, POLTER, "Rattling Jack", "none", "KNOCK KNOCK! All night I knock! And nobody ever comes to the door!",
     "WILL SOMEBODY PLEASE ____", "ANSWER", "LEAVE", "KNOCK"),
    (2, PLAIN, "Professor Quill", "wizard", "I was completely certain about everything. And mistaken about most of it.",
     "OFTEN WRONG, NEVER ____", "UNSURE", "INVITED", "HUNGRY"),
    (2, PLAIN, "Nurse Adair", "bonnet", "Some of them had nobody. So I sat by the bed until morning.",
     "SHE ____ WITH THEM", "STAYED", "ARGUED", "DANCED"),
    (2, PLAIN, "Ida and Ivy", "bow", "We never did a thing apart. Not one thing. Not even this.",
     "____, THEN AND NOW", "TOGETHER", "FAMOUS", "SEPARATE"),
    (2, PLAIN, "Mr. Voss", "tophat", "I mended every tick and tock in this town except my own.",
     "HIS OWN ____ STOPPED", "CLOCK", "HORSE", "GOSSIP"),
    (2, NOBLE, "Lady Vane", "veil", "I buried four husbands. The roses have been magnificent.",
     "A DEVOTED ____", "GARDENER", "WIDOW", "LIAR"),
    (2, PLAIN, "Stagehand Moss", "cap", "If you never saw me up there in the ropes, I was doing it right.",
     "YOU NEVER ____ HIM", "NOTICED", "PAID", "FORGAVE"),
    (2, PLAIN, "Captain Brandt", "sailor", "I did my duty and stayed aboard. It was a very small pond.",
     "HE WENT DOWN WITH HIS ____", "ROWBOAT", "FLEET", "MEASLES"),
    (2, HASTY, "Hen Tucker", "straw", "The bull is slow, I told them. Hurry up, I can still hear it!",
     "HE COULD NOT ____ IT", "OUTRUN", "MILK", "SPELL"),
    (2, PLAIN, "Fiddler Joss", "feather", "The strings snapped. The roof leaked. The band did not stop.",
     "HE ____ ON", "PLAYED", "SNORED", "MOVED"),
    (2, POLTER, "Plate Maud", "bonnet", "He said SORRY! Forty years he said it! And I threw another PLATE!",
     "SHE NEVER ____", "FORGAVE", "COOKED", "MARRIED"),
    (2, PLAIN, "Miss Thorne", "bonnet", "Eleven years he's had it. It was a two-week loan.",
     "THE BOOK IS ____", "OVERDUE", "CLOSED", "EXCELLENT"),
    (2, NOBLE, "Mayor Blunt", "tophat", "So people could cross the river. There were some... delays.",
     "HE PROMISED A ____", "BRIDGE", "PARADE", "STATUE"),
    (2, NOBLE, "La Bellini", "feather", "I hit the top C. The chandelier came down. What an exit!",
     "SHE LEFT ON A HIGH ____", "NOTE", "LADDER", "HORSE"),
    (2, POLTER, "Rowdy Jem", "cap", "I BREAK things! It's the only time they look at me!",
     "HE ONLY WANTED TO BE ____", "SEEN", "LOUD", "WEALTHY"),
    (2, HASTY, "Diver Kaye", "miner", "I am holding it in! Hurry! Cannot do this much longer!",
     "SHE COULD HOLD HER ____", "BREATH", "TONGUE", "HORSES"),
    (2, POLTER, "Bess Next Door", "bonnet", "BANG on the wall and I BANG right back! It's called being friendly!",
     "SHE MADE A LOT OF ____", "NOISE", "SOUP", "MONEY"),
    (2, CHILD, "Otto", "cap", "I found the best spot in the whole house. Nobody has found me yet.",
     "READY OR NOT, STILL ____", "HIDING", "COUNTING", "LOST"),

    # Tier 3: long words
    (3, PLAIN, "Finn the Far", "straw", "I was never lost. I just hadn't discovered where I was yet.",
     "NOT LOST, ONLY ____", "EXPLORING", "HIDING", "MISTAKEN"),
    (3, PLAIN, "The Great Zaldo", "tophat", "For my last trick... well. Look for me. Go on. Try.",
     "THE GREAT ZALDO HAS ____", "VANISHED", "RETIRED", "EXPLODED"),
    (3, NOBLE, "Judge Harrow", "tophat", "I sent so many down. I should like to be let off, just this once.",
     "HE ASKS FOR ____", "MERCY", "PAYMENT", "SILENCE"),
    (3, PLAIN, "Elwin the Poet", "feather", "I never completed a thing. Not the book. Not the tea. Not the",
     "HIS WORK IS ____", "UNFINISHED", "BRILLIANT", "DAMP"),
    (3, PLAIN, "Rolf the Innkeep", "none", "One more round, I'd shout. Then out you all go!",
     "HE HAS CALLED LAST ____", "ORDERS", "WITNESS", "MONDAY"),
    (3, PLAIN, "Mrs. Abel", "veil", "I sewed my name inside every coat in town. Do look in yours.",
     "SHE IS IN THE ____", "LINING", "ATTIC", "KITCHEN"),
    (3, PLAIN, "Obe", "cap", "One by one, down the whole street, every evening. So nobody walked home in the dark.",
     "HE LEFT THE ____ BURNING", "LAMPS", "TOAST", "BRIDGES"),
    (3, NOBLE, "General Stroud", "crown", "I never fell back. I advanced, in other directions.",
     "HE NEVER ____", "RETREATED", "ADVANCED", "BATHED"),
    (3, PLAIN, "Violet Crane", "feather", "I wrote to him every week. They are all still in my drawer.",
     "HER LETTERS WERE NEVER ____", "POSTED", "BORING", "SIGNED"),
    (3, PLAIN, "Jib the Ratcatcher", "cap", "You should have seen the funeral. They came out of every drain. So respectful.",
     "MOURNED BY ____", "HUNDREDS", "NOBODY", "BANKERS"),
    (3, PLAIN, "Mr. Cloudsley", "tophat", "Not a cloud all day, I announced. From the hill. Holding the umbrella.",
     "HE FORECAST ____", "SUNSHINE", "LIGHTNING", "DOOM"),
    (3, HASTY, "Twix", "feather", "Nine knives, easy! Nine is easy! So I thought, add one more!",
     "NEVER JUGGLE ____", "TEN", "BUTTER", "ALONE"),
    (3, PLAIN, "Dr. Umber", "wizard", "Why? And why not? And who says? And is it Tuesday?",
     "HE DIED WITH ONE MORE ____", "QUESTION", "PENCIL", "BISCUIT"),
    (3, NOBLE, "Duchess of Wick", "crown", "The portrait has my nose exactly right. It is a tragic nose.",
     "HER PORTRAIT WAS ____", "ACCURATE", "STOLEN", "FLATTERING"),
    (3, PLAIN, "Jaz", "none", "I was always going home. Not today. The day after.",
     "HOME ____", "TOMORROW", "NEVER", "YESTERDAY"),
    (3, PLAIN, "Mudge the Digger", "miner", "I dug all of these. Somebody else had to dig mine. Look at the angle on it.",
     "THIS ONE IS ____", "CROOKED", "VACANT", "HAUNTED"),
    (2, HASTY, "Miss Sprat", "straw", "Last one in is a rotten egg, I said! And off the pier I went! Was it low tide?",
     "FIRST ONE IN THE ____", "WATER", "OVEN", "CHOIR"),
    (3, HASTY, "Uncle Moth", "wizard", "Don't touch the fuse, they said! Well come on, come on, it's lit!",
     "HE WENT OUT WITH A ____", "BANG", "WHIMPER", "DUCHESS"),
    (3, HASTY, "Courier Pell", "cap", "No time! Sign here! And here! Was I meant to stop for the train?",
     "HE DID NOT ____ FOR TRAINS", "STOP", "CARE", "DRESS"),
    (3, POLTER, "Slam", "none", "I SLAM every door in the house! They never let me go out through one!",
     "HE NEVER GOT ____", "OUTSIDE", "MARRIED", "CAUGHT"),
    (3, POLTER, "Aunt Crockett", "veil", "WHO moved my chair? I had it JUST so! I put it back every night!",
     "LEAVE HER ____ ALONE", "FURNITURE", "HUSBAND", "CATS"),
    (3, CHILD, "Mina", "bow", "I made a wish and blew them all out. I was seven and a bit.",
     "SHE GOT HER ____", "WISH", "CAKE", "PONY"),
    (3, PLAIN, "Ferryman Coyle", "sailor", "I took everyone else across. Who takes me?",
     "NOW HE IS THE ____", "PASSENGER", "CAPTAIN", "ANCHOR"),
]

GUESTS = [Guest(i, *row[:7], tuple(row[7:])) for i, row in enumerate(_ROWS)]

# The last job. Uses all 26 letters at least once.
NELL_LINE = "JUST WALK ME HOME BY QUIET FOXGLOVE UNDER A CRISP ZINC MOON".split(" ")
NELL = Guest(-1, 9, NELL, "Nell Quoin", "nell", "", "", "", ())
