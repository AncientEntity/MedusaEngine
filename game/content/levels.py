"""The nights. Maps are 30 x 15 characters:

    #  wall            .  floor           (space) outside
    D  closed door     d  open door       W  serving hatch
    S  stove           C  counter         B  chopping board
    X  box to hide in  F  fan switch      v  fan intake     ^  fan outlet
    1-7 crates: fish cornmeal tomato garlic cheese steak mushroom
    H shelf  P plant  T table  Q sofa  L lamp  b dog bed
    @  where the cat gets in (default: by the hatch)

rooms: (x, y, floor) flood fills a floor style from that tile.
dogs: (breed, sleeper, [route tiles])
hints: (id, text). The game decides when each is shown.
"""

CRATES = {"1": "fish", "2": "corn", "3": "tomato", "4": "garlic", "5": "cheese", "6": "steak", "7": "shroom"}


class Level:
    def __init__(self, name, tag, new, rows, rooms, dogs, orders, clock, par, atOnce=2, lives=3, endless=False):
        self.name = name
        self.tag = tag          # One line under the title.
        self.new = new          # (sprite, text) lines on the intro card.
        self.rows = [row.ljust(30) for row in rows.strip("\n").split("\n")]
        self.rooms = rooms
        self.dogs = dogs
        self.orders = orders
        self.clock = clock      # Seconds until dawn.
        self.par = par          # Finish faster than this for a paw.
        self.atOnce = atOnce    # Tickets on the rail at once.
        self.lives = lives
        self.endless = endless


NIGHTS = [
    Level("Cat Burglar", "Break in. Cook up. Get out.",
          [("dish_sardine", "Fish + stove = dinner."),
           ("dog_guard_nap0", "Smell and noise wake dogs."),
           ("ui_lid", "A lid traps smell, but cooks slowly.")],
          """

##########W###################
#H..H.#............#P.......P#
#.....#............#.........#
#.....#......CSC...#.........#
#.....#............d..b......#
#..T..D............#.........#
#.....#...CCCC.....#..QQ.....#
#.....#............#.........#
#1..X.#P..@.......P#L..H..H.L#
##############################
""", [(1, 2, "wood"), (8, 2, "tile"), (20, 2, "rug")],
          [("guard", True, [(22, 4)])],
          ["sardine", "sardine", "sardine"], 170, 65),

    Level("Hush, Puppy", "He walks. He sniffs. He never says no to a snack.",
          [("dish_hushpuppy", "Dogs that eat, sleep."),
           ("food_corn", "Cornmeal makes hush puppies: throw one!")],
          """
##############W###############
#1.H..#....C.....C..#H.....H2#
#.....#.............#........#
#.....#......S......#........#
#.....d.............d....T...#
#.....#...CC...CC...#........#
#..P..#.............#...X....#
#.....#......@......#........#
###d########...###########d###
#............................#
#.X..........................#
#.......QQ........QQ.......L.#
##############################
""", [(1, 2, "wood"), (8, 2, "tile"), (22, 2, "wood"), (5, 9, "rug")],
          [("guard", False, [(24, 10), (4, 10), (4, 7), (4, 4), (13, 4), (23, 4), (26, 7), (26, 9)])],
          ["sardine", "sardine", "sardine"], 200, 65),

    Level("Chop Shop", "Every chop carries. Pick your moment.",
          [("ui_board", "Some food must be chopped first."),
           ("food_tomato", "Chopping is loud. Hold, then hide."),
           ("box", "Cats fit in boxes. Dogs forget that.")],
          """
####W#########################
#......#...........#...C.S.B.#
#.@....#.H..HH..H..#.........#
#......d...........d.........#
#..CC..#...........#...CC....#
#......#....X......#.........#
#......#...........#.........#
#......###d#####d###......X..#
#......#...........d.........#
###d####...........###########
#......#P.........P#2..H..H.1#
#..T...d.....TT....#.........#
#......#...........d.........#
#3....L#P...X.....P#....b....#
##############################
""", [(1, 1, "tile"), (8, 1, "wood"), (20, 1, "tile"), (1, 10, "wood"), (8, 8, "rug"), (20, 10, "stone")],
          [("guard", False, [(9, 3), (17, 3), (16, 6), (16, 8), (10, 8), (10, 6)]),
           ("guard", True, [(24, 13)])],
          ["soup", "sardine", "soup"], 240, 120),

    Level("Say Cheese", "Small dog. Large opinions.",
          [("dog_yapper_walk0", "Yappers bark, and every dog comes."),
           ("dish_melt", "Two ingredients, one pan.")],
          """
######################W#######
#H.H.H#.......#.....C...C....#
#.....#.......#..............#
#.....d.......#......S.......#
#..5..#...P...d............@.#
#.....#.......#....CCCC......#
#.X...#.......#..............#
###d###.......#######d####d###
#.............d.......#......#
#.....TT......#.......#..X...#
#.....TT......#..QQ...#......#
#.............#.......d......#
#..L......X...#.......#.....1#
#2............#P.....P#H..H..#
##############################
""", [(1, 1, "stone"), (8, 1, "rug"), (15, 1, "tile"), (15, 8, "wood"), (23, 8, "stone")],
          [("yapper", False, [(9, 2), (12, 5), (12, 12), (2, 12), (2, 8), (9, 8)]),
           ("guard", False, [(18, 8), (18, 12), (24, 11), (26, 8), (26, 6), (21, 6)])],
          ["melt", "sardine", "melt", "melt"], 240, 115),

    Level("Blowing Smoke", "Make it somebody else's problem.",
          [("ui_fan", "The fan sends smell next door, for a while."),
           ("dog_hound_walk0", "Hounds see badly and smell everything."),
           ("dish_fondue", "Fondue. It is worse than it sounds.")],
          """
#######W######################
#..............#P...........P#
#.CBC....CSC...#.............#
#.........v....#....QQQQ.....#
#..............d.............#
#..CC..........#......^......#
#...........F..#.............#
#..............#....X....L...#
###d######d#########d#####d###
#....................#......2#
#.X..................d..T....#
#................X...#.......#
#######d#######d####d####....#
#4.......H#5.....H......##..1#
##############################
""", [(1, 1, "tile"), (16, 1, "rug"), (1, 9, "wood"), (22, 9, "stone"), (1, 13, "stone"), (11, 13, "stone")],
          [("hound", False, [(4, 10), (13, 9), (19, 10), (12, 11)]),
           ("guard", False, [(25, 10), (26, 7), (18, 6), (18, 2), (26, 2)])],
          ["melt", "fondue", "sardine", "fondue"], 280, 155),

    Level("Surf and Turf", "Two pans. One nose too many.",
          [("dish_steak", "Two stoves: cook here, distract there."),
           ("food_shroom", "Mushrooms want chopping too.")],
          """
###############W##############
#6..H#.....................#7#
#....#..CSC.........CSC....#.#
#....d.....................d.#
#.X..#.........CC..........#.#
#....#.....B...CC..........#.#
#....#.....................#.#
###d####d##############d####d#
#.......#..X......P#.........#
#.......#..........d.........#
#..TT...d..........#....TT...#
#..TT...#...QQQ....#....TT...#
#.......#..........#.X.......#
#2.....H#L........L#........1#
##############################
""", [(1, 1, "stone"), (6, 1, "tile"), (28, 1, "stone"), (1, 8, "wood"), (9, 8, "rug"), (20, 8, "wood")],
          [("guard", False, [(6, 9), (2, 9), (3, 6), (3, 3), (12, 3), (12, 6), (8, 6)]),
           ("yapper", False, [(12, 9), (17, 10), (22, 9), (26, 9), (22, 12)]),
           ("hound", True, [(14, 12)])],
          ["steak", "sardine", "steak"], 280, 105),

    Level("Something Fishy", "Everybody's awake, and everybody's hungry.",
          [("dish_stew", "Three ingredients. Long cook. Plan it."),
           ("ui_fan", "The fan is loud to start. Time it.")],
          """
#W############################
#......#......B......#1.H..H4#
#......d.............d.......#
#..C...#....CSC......#...X...#
#..C...#.....v.......#.......#
#......#..........F..#.......#
#.X....#.............#####d###
#......####d#####d####.......#
###d####.............#.......#
#......#..X..........d...^...#
#......d......TT.....#.......#
#..QQ..#......TT.....#..P.P..#
#......#.............#########
#5..L.3#2...........P#       #
##############################
""", [(1, 1, "wood"), (8, 1, "tile"), (22, 1, "stone"), (1, 9, "rug"), (8, 8, "wood"), (22, 7, "grass"), (22, 13, "stone")],
          [("hound", False, [(9, 9), (19, 9), (19, 12), (10, 12)]),
           ("guard", False, [(3, 7), (5, 2), (9, 2), (9, 6), (11, 9), (5, 10)]),
           ("yapper", False, [(23, 5), (24, 2), (27, 5), (26, 8)])],
          ["stew", "melt", "fondue", "stew"], 320, 190),

    Level("Midnight Feast", "The big house. The whole pack. One perfect menu.",
          [("dish_feast", "The last supper. Cook it twice."),
           ("dog_yapper_walk0", "Every kind of dog. Good luck, chef.")],
          """
###############W##############
#5.1.#......C.....C.....#H..6#
#....#..................#....#
#....d...S.....@.....S..d....#
#....#...v..............#....#
#.X..#......CCB.CC......#..X.#
#....#.......F..........#....#
##d#####d###########d######d##
#......#.............#.......#
#..TT..d....X....Q...d...^...#
#..TT..#.........Q...#..P.P..#
#......#.........Q...#.......#
###d####.............####d####
#7.....d..2..........d.b....H#
##############################
""", [(1, 1, "stone"), (6, 1, "tile"), (25, 1, "stone"), (1, 8, "wood"), (8, 8, "rug"), (22, 8, "grass"), (1, 13, "stone"), (22, 13, "stone")],
          [("guard", False, [(2, 11), (5, 8), (2, 6), (4, 3), (7, 5), (8, 8)]),
           ("hound", False, [(10, 9), (15, 9), (15, 12), (10, 12)]),
           ("yapper", False, [(19, 9), (24, 11), (27, 8), (27, 6), (26, 3), (22, 5), (20, 8)]),
           ("guard", True, [(23, 13)])],
          ["feast", "steak", "melt", "feast"], 330, 185),
]

ENDLESS = Level("The All-Nighter", "Nine lives. No bedtime. Orders until dawn.",
          [("ui_clock", "Each dish served pushes dawn back."),
           ("ui_life", "Nine lives. More dogs as you go.")],
          """
##############W###############
#1...5#....C......C....#6...7#
#.....#................#.....#
#..X..d...S........S...d..X..#
#.....#...v............#.....#
#.....#......CBBC......#.....#
#2....#..........F.....#....2#
###d######d########d#######d##
#......#..............#......#
#..TT..d..X........X..d...^..#
#..TT..#......@.......#..P.P.#
#......#....QQQQ......#......#
#...####d###########d####....#
#3..........................4#
##############################
""",
          [(1, 1, "stone"), (7, 1, "tile"), (24, 1, "stone"), (1, 8, "wood"), (8, 8, "rug"), (23, 8, "grass")],
          [("guard", False, [(4, 11), (2, 8), (3, 5), (8, 4), (10, 6), (10, 8)]),
           ("hound", False, [(12, 9), (20, 10), (12, 10), (9, 11)]),
           ("yapper", False, [(25, 8), (27, 5), (22, 5), (20, 6), (19, 8), (23, 9)]),
           ("guard", False, [(5, 13), (24, 13), (26, 11), (24, 8), (20, 8)]),
           ("hound", False, [(26, 13), (14, 13), (2, 13)])],
          [], 150, 0, atOnce=3, lives=9, endless=True)

# What the all-nighter orders, by how many dishes have been served: (from, dishes).
ENDLESS_MENU = [
    (0, ["sardine", "sardine", "melt"]),
    (2, ["sardine", "melt", "soup", "soup"]),
    (5, ["melt", "soup", "fondue", "steak"]),
    (9, ["melt", "fondue", "steak", "stew"]),
    (14, ["fondue", "steak", "stew", "feast"]),
]
# How many dogs are awake after this many dishes.
ENDLESS_DOGS = [(0, 1), (2, 2), (5, 3), (9, 4), (14, 5)]
