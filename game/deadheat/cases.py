"""Every mystery in the game, as data, plus the generator that writes endless new ones for the Night Shift.

A case is solved twice over: the clues leave one suspect standing, and only that suspect's alibi can be beaten by car."""
import math
import random

from game.deadheat.citymap import *
from game.deadheat.components.car import CAR_KINDS
from game.deadheat.portraits import RandomFace


class Suspect:
    def __init__(self, name, role, face, car, colour, habit, hand, alibi, window, line, height=None, driven=None, confession=""):
        self.name, self.role, self.face = name, role, face
        self.car, self.colour = car, colour          # What they own
        self.driven = driven or (car, colour)        # What they drove that night
        self.habit, self.hand, self.height = habit, hand, height
        self.alibi = alibi                           # Node they were seen at
        self.window = window                         # Seconds between being seen and the death
        self.line = line
        self.confession = confession


class Clue:
    """icon picks the pin and card art. allows lists the suspects (by index) this clue fits."""
    def __init__(self, icon, title, text, pos, allows, planted=False, moving=False, shortcuts=()):
        self.icon, self.title, self.text = icon, title, text
        self.pos = pos
        self.allows = set(allows)
        self.planted = planted
        self.moving = moving          # The witness is in a taxi. Drive alongside.
        self.shortcuts = shortcuts    # Marks these on the map


class Case:
    def __init__(self, key, title, victim, brief, scene, suspects, clues, killer, leadTime, via=None, viaText="",
                 rain=False, bridgeUp=False, cleaner=0.0, taunt="", plant=False, reveal=(), chase=False, stamp="", file=()):
        self.key, self.title, self.victim, self.brief = key, title, victim, brief
        self.scene, self.via, self.viaText = scene, via, viaText
        self.suspects, self.clues, self.killer = suspects, clues, killer
        self.leadTime = leadTime
        self.rain, self.bridgeUp = rain, bridgeUp
        self.cleaner = cleaner  # 0 for none, otherwise how fast they drive compared with a normal car
        self.plant = plant
        self.reveal = reveal    # Lines shown after the case is won
        self.chase = chase
        self.stamp = stamp      # Written in the Cleaner file once solved
        self.file = file        # Clues already known at the start

        for suspect in suspects:
            if suspect.window < 3:  # Written as a fraction of a tidy driver's best possible time.
                nodes, length = Route(self.Stops(suspect), tuple(SHORTCUTS), ["Swan Bridge"] if bridgeUp else [])
                suspect.window = round(EstimateTime(nodes, length, suspect.driven[0], rain) * suspect.window * 2) / 2

        for clue in clues:
            if clue.shortcuts:  # Fits anyone whose best way to the body goes over the same ground.
                clue.allows = {i for i, s in enumerate(suspects) if set(clue.shortcuts) <= self.CutsUsed(s)}

    def Solvable(self, clues):
        """Whether these clues alone still point at one person. With a plant about, that means the fewest contradictions."""
        misses = [sum(1 for clue in clues if i not in clue.allows) for i in range(len(self.suspects))]
        return misses[self.killer] == min(misses) and misses.count(min(misses)) == 1

    def CutsUsed(self, suspect):
        nodes, _ = Route(self.Stops(suspect), tuple(SHORTCUTS), ["Swan Bridge"] if self.bridgeUp else [])
        return {GRAPH[a][b][1] for a, b in zip(nodes, nodes[1:])}

    def Stops(self, suspect):
        return [suspect.alibi] + ([self.via] if self.via else []) + [self.scene]


def Along(a, b, t):
    return (NODES[a][0] + (NODES[b][0] - NODES[a][0]) * t, NODES[a][1] + (NODES[b][1] - NODES[a][1]) * t)


def Route(stops, shortcuts=(), closed=()):
    nodes, total = [stops[0]], 0
    for a, b in zip(stops, stops[1:]):
        part, length = FindRoute(a, b, shortcuts, closed)
        if part is None:
            return None, float("inf")
        nodes += part[1:]
        total += length
    return nodes, total


def EstimateTime(nodes, length, kind, rain=False):
    """Close to what a tidy driver manages. Checked against simulated laps."""
    turns = 0.0
    for a, b, c in zip(nodes, nodes[1:], nodes[2:]):
        ax, ay = NODES[b][0] - NODES[a][0], NODES[b][1] - NODES[a][1]
        bx, by = NODES[c][0] - NODES[b][0], NODES[c][1] - NODES[b][1]
        angle = abs(math.atan2(ax * by - ay * bx, ax * bx + ay * by))
        turns += 0.30 if angle > 0.6 else 0
        turns += 1.1 if angle > 2.6 else 0
    return (0.9 + length / (CAR_KINDS[kind]["top"] * 0.99) + turns) * (1.07 if rain else 1.0)


S, C = Suspect, Clue
P = SHORTCUTS


def _Campaign():
    cases = []
    cases.append(Case(
        "c1", "A GRAVE HOUR", "Tom Harrow, gravedigger",
        "Tom Harrow dug graves for thirty years. Tonight somebody ran him down beside one. Three people wanted him gone, "
        "and all three were seen across town just before he died.",
        "F1", [
            S("PROF. ADA QUILL", "Astronomer", {"skin": 0, "hair": "grey", "woman": True, "style": "bun", "glasses": True, "coat": "navy"},
              "SALOON", "CREAM", "CLOVES", "RIGHT", "A1", 1.4, "I was charting Saturn. Forty students saw me leave the dome.",
              confession="Harrow kept finding telescope lenses in fresh graves. My lenses, and my late husband."),
            S("LUCKY MOE BARLOW", "Gambler", {"skin": 1, "hair": "black", "style": "slick", "hat": "fedora", "tache": True, "coat": "plum"},
              "ROADSTER", "RED", "CIGARS", "LEFT", "B6", 0.76, "I was running for the last train. I lost that too."),
            S("SISTER AGNES", "Chapel warden", {"skin": 3, "hair": "white", "woman": True, "style": "bob", "wide": 1, "coat": "white"},
              "VAN", "CREAM", "CLOVES", "RIGHT", "D3", 0.7, "Evensong, child. The whole choir was there."),
        ], [
            C("tyre", "TYRE TRACKS", "Narrow tracks beside the grave. No van made these.", Along("F1", "F2", 0.55), {0, 1}),
            C("paint", "PAINT SCRAPE", "CREAM paint on the cemetery gate, still wet.", Along("D1", "E1", 0.62), {0, 2}),
            C("dirt", "MUD ON THE ROAD", "Clods of brown MUD, dropped by a car. Only the PARK TRACK has mud like that, and it is no road on any map.",
              (640, 905), {0}, shortcuts=("PARK",)),
        ], 0, 75,
        reveal=("Nobody drives through Astor Park. That was the whole alibi.", "RADIO, MABEL: Lovely work, dear. Have a violet drop, I left you a tin in the car.")))

    cases.append(Case(
        "c2", "OFF THE RAILS", "Dolly Vane, night nurse",
        "Dolly Vane was found behind Mercy Hospital, hit with a crowbar from THE FOUNDRY. The killer stopped there first. "
        "And be quick tonight: a BLACK CAR has been seen scrubbing evidence off the streets.",
        "F4", [
            S("SILAS CRANE", "Railwayman", {"skin": 0, "hair": "brown", "style": "short", "hat": "cap", "tache": True, "coat": "navy"},
              "SALOON", "GREEN", "GIN", "LEFT", "B6", 1.3, "On the platform till the 11:40 left. The guard waved to me.",
              confession="She stitched up the man I pushed under the 9:15. She was going to say so."),
            S("VIVIAN BELL", "Actress", {"skin": 3, "hair": "blonde", "woman": True, "style": "curls", "coat": "red"},
              "ROADSTER", "GREEN", "PERFUME", "LEFT", "A3", 0.78, "Curtain call, darling. Two thousand witnesses."),
            S("DR. OTTO KEMP", "Surgeon", {"skin": 1, "hair": "grey", "style": "bald", "glasses": True, "beard": True, "coat": "white"},
              "SALOON", "CREAM", "CIGARS", "RIGHT", "A1", 0.74, "Watching Mars through the big lens. It was overdue."),
            S("BRUNO FALK", "Foundry boss", {"skin": 2, "hair": "black", "style": "short", "hat": "bowler", "wide": 1, "coat": "olive"},
              "VAN", "GREEN", "GIN", "RIGHT", "C6", 0.7, "Pouring iron. You don't walk out on hot iron."),
        ], [
            C("habit", "BROKEN BOTTLE", "GIN, cheap and recent. The killer needed courage.", Along("F4", "F5", 0.6), {0, 3}),
            C("witness", "TAXI WITNESS", "\"I saw the driver wave me past with the LEFT hand. Cigarette in it and everything.\"", Along("E4", "E5", 0.4), {0, 1}, moving=True),
            C("paint", "PAINT SCRAPE", "GREEN paint on a mailbox. Somebody cut the corner.", Along("D5", "E5", 0.3), {0, 1, 3}),
            C("tyre", "TYRE TRACKS", "Ordinary SALOON tyres. Not a sports car, not a van.", Along("C4", "C5", 0.5), {0, 2}),
            C("dirt", "CINDERS", "Hot CINDERS shaken from a chassis. The gates of the RAIL YARD are only boards. Somebody drove straight through.",
              Along("C5", "C6", 0.62), {0}, shortcuts=("YARD",)),
        ], 0, 60, via="C6", viaText="CROWBAR: THE FOUNDRY", cleaner=0.84, stamp="LEFT",
        reveal=("Boards over the yard gates, cinders in the wheels. The timetable was never wrong.",
                "The black car left a glove behind. A LEFT glove, worn through at the fingers.",
                "RADIO, MABEL: Black car? Never heard of one, dear. You do find trouble.")))

    cases.append(Case(
        "c3", "THE BORROWED CAR", "Emil Strand, astronomer",
        "The new man at the Observatory lasted a month. It is raining, the evidence is washing away, and I hear two of tonight's suspects "
        "SWAPPED CARS. So who drove what?",
        "A1", [
            S("ROSA LINDT", "Torch singer", {"skin": 2, "hair": "black", "woman": True, "style": "long", "coat": "red"},
              "ROADSTER", "RED", "PERFUME", "LEFT", "E3", 1.22, "I sang till late. The club was packed, sugar.", driven=("VAN", "BLUE"),
              confession="Emil named a star after me, then named another after her. I left by the kitchen and never touched the brakes."),
            S("FELIX MARR", "Saxophonist", {"skin": 1, "hair": "brown", "style": "slick", "tache": True, "coat": "navy"},
              "VAN", "BLUE", "GIN", "RIGHT", "F5", 0.76, "Tasting wine. It took all evening.", driven=("ROADSTER", "RED")),
            S("COUNTESS ILSE", "Collector", {"skin": 3, "hair": "white", "woman": True, "style": "bun", "coat": "plum"},
              "LIMO", "CREAM", "PERFUME", "RIGHT", "E6", 0.78, "My yacht had just docked. One does not rush a yacht."),
            S("DUTCH HALE", "Boxer", {"skin": 0, "hair": "red", "style": "short", "wide": 1, "coat": "grey"},
              "VAN", "GREEN", "CIGARS", "LEFT", "D4", 0.66, "At the bank. Paying in. Honest."),
        ], [
            C("tyre", "WIDE TRACKS", "Deep, WIDE tracks in the verge. Only a VAN sits this heavy.", Along("A1", "A2", 0.5), {0, 3}),
            C("log", "THE SWAP", "Garage ticket: ROSA took FELIX'S VAN. FELIX took ROSA'S ROADSTER. Read every car clue with that in mind.", Along("B2", "B3", 0.5), {0, 1, 2, 3}),
            C("paint", "PAINT SCRAPE", "BLUE paint on the hotel railings.", Along("B1", "B2", 0.35), {0}),
            C("habit", "A SCENT", "PERFUME in the air, even in this rain. Expensive.", Along("A2", "B2", 0.5), {0, 2}),
            C("dirt", "FISH SCALES", "FISH SCALES, then MUD on top. The FISH MARKET cuts under the viaduct, and we both know the PARK TRACK.",
              Along("C2", "D2", 0.12), {0}, shortcuts=("MARKET", "PARK")),
            C("witness", "TAXI WITNESS", "\"Driver signalled with the LEFT hand. Nice rings.\"", Along("A2", "A3", 0.5), {0, 3}, moving=True),
        ], 0, 60, rain=True, cleaner=0.90, stamp="SHORT",
        reveal=("Fish on the tyres under the mud. She sang her last note and cut the city in half.",
                "I got a look at the black car's seat. Pushed RIGHT FORWARD. Our Cleaner is SHORT.",
                "RADIO, MABEL: You do sound tired, dear. I will send you somewhere nice tomorrow.")))

    cases.append(Case(
        "c4", "A BRIDGE TOO FAR", "Victor Sand, bank manager",
        "Shot outside his own bank. The gun came from the CASINO cloakroom, so the killer stopped there first. And watch yourself: "
        "the Cleaner has PLANTED one false clue. One of them fits nothing else.",
        "D4", [
            S("NINA HOLT", "Ambulance driver", {"skin": 0, "hair": "red", "woman": True, "style": "bob", "coat": "white"},
              "SALOON", "BLUE", "CIGARS", "LEFT", "F4", 1.2, "Handing over a patient at Mercy. They signed for him.",
              confession="Sand foreclosed on the ambulance station. I have jumped that bridge every night for six years."),
            S("HUGO BRIGHT", "Banker", {"skin": 1, "hair": "grey", "style": "slick", "hat": "bowler", "tache": True, "coat": "grey"},
              "LIMO", "BLUE", "CIGARS", "RIGHT", "F1", 0.76, "Visiting Mother. She has the plot by the wall."),
            S("PEARL ADAIR", "Croupier", {"skin": 2, "hair": "brown", "woman": True, "style": "curls", "glasses": True, "coat": "olive"},
              "ROADSTER", "RED", "PERFUME", "LEFT", "A5", 0.72, "I missed my plane. Look, the ticket."),
            S("STAN KOVAC", "Trucker", {"skin": 0, "hair": "black", "style": "short", "hat": "flat", "beard": True, "wide": 1, "coat": "olive"},
              "VAN", "BLUE", "GIN", "LEFT", "F5", 0.74, "Loading barrels at the winery."),
            S("MR. LAMB", "Actuary", {"skin": 3, "hair": "brown", "style": "bald", "glasses": True, "coat": "navy"},
              "SALOON", "CREAM", "CIGARS", "RIGHT", "D1", 0.76, "I counted herring. It relaxes me."),
        ], [
            C("paint", "PAINT SCRAPE", "BLUE paint on the bank steps.", Along("D4", "D5", 0.35), {0, 1, 3}),
            C("habit", "A GLOVE", "A PERFUMED glove, dry and neatly folded, on a wet street. How convenient.", Along("D3", "D4", 0.45), {2}, planted=True),
            C("ash", "CIGAR ASH", "CIGAR ash by the cloakroom door.", Along("B4", "C4", 0.4), {0, 1, 4}),
            C("witness", "TAXI WITNESS", "\"LEFT-handed. Tipped me with it. Then drove at the river.\"", Along("C3", "C4", 0.4), {0, 2, 3}, moving=True),
            C("tyre", "TYRE TRACKS", "SALOON tyres. Plain as bread.", Along("D4", "E4", 0.6), {0, 4}),
            C("dirt", "BENT AXLE PIN", "An axle pin, snapped by a hard landing. Nobody jumps the BROKEN BRIDGE. Somebody did. Twice. Hit the ramp fast.",
              (2120, 1220), {0}, shortcuts=("JUMP",)),
        ], 0, 62, via="B4", viaText="GUN: THE CASINO", cleaner=0.94, plant=True, stamp="AHEAD",
        reveal=("Over the broken bridge, there and back. I would have been impressed if it were not for the body.",
                "The Cleaner beat me to half of these. ALWAYS AHEAD of me, as if they knew where I was being sent.",
                "RADIO, MABEL: Go home and sleep, dear. There will not be any calls tomorrow.")))

    left = Clue("witness", "FILE: THE GLOVE", "The Cleaner is LEFT-handed.", None, {0, 1, 2, 3})
    short = Clue("tyre", "FILE: THE SEAT", "The Cleaner is SHORT.", None, {2, 3, 4})
    cases.append(Case(
        "c5", "THE CLEANER", "Commissioner Vance",
        "Vance was going to name the Cleaner at dawn. Shot on Pier Nine. The gun was in a locker at GRAND STATION. "
        "Five people have keys to the black car, and I work with all of them. The radio is quiet tonight.",
        "E6", [
            S("CAPT. BRANDT", "Your captain", {"skin": 0, "hair": "grey", "style": "short", "hat": "fedora", "tache": True, "wide": 1, "coat": "grey"},
              "CLEANER", "BLACK", "VIOLETS", "LEFT", "B4", 0.74, "Poker night. You were invited.", height="TALL"),
            S("DR. IVOR GAUNT", "Coroner", {"skin": 3, "hair": "white", "style": "bald", "glasses": True, "coat": "white"},
              "CLEANER", "BLACK", "GIN", "LEFT", "F1", 0.74, "At the cemetery, returning a client.", height="TALL"),
            S("GUS MALLOY", "Police mechanic", {"skin": 2, "hair": "black", "style": "short", "hat": "flat", "beard": True, "coat": "navy"},
              "CLEANER", "BLACK", "CIGARS", "LEFT", "C1", 0.74, "Fixing the harbour launch. It took all night.", height="SHORT"),
            S("MABEL PRICE", "Radio dispatcher", {"skin": 0, "hair": "white", "woman": True, "style": "curls", "headset": True, "coat": "plum"},
              "CLEANER", "BLACK", "VIOLETS", "LEFT", "D6", 1.12, "At my switchboard, dear. Where else would I be?", height="SHORT",
              confession="Eleven years I sent you all to the right address. I only ever had to get there first."),
            S("JACK FINCH", "Reporter", {"skin": 1, "hair": "brown", "style": "slick", "hat": "flat", "coat": "olive"},
              "CLEANER", "BLACK", "VIOLETS", "RIGHT", "A4", 0.74, "On air at KPM. Check the tapes.", height="SHORT"),
        ], [
            C("habit", "SWEET WRAPPER", "A VIOLET drop wrapper, folded into a tiny boat.", Along("D6", "D5", 0.55), {0, 3, 4}),
            C("log", "THE CALL LOG", "Every lead you ever chased went out over POLICE RADIO first. Gaunt and Gus don't have a set. The Cleaner does.",
              Along("B5", "C5", 0.5), {0, 3, 4}),
            C("dirt", "GREEN SLIME", "GREEN SLIME and hot CINDERS. The STORM DRAIN runs from Precinct Road to the pier. The RAIL YARD you know.",
              Along("F5", "F6", 0.7), {3}, shortcuts=("DRAIN", "YARD")),
            C("witness", "TAXI WITNESS", "\"Little thing. Could barely see over the wheel. Called me DEAR.\"", Along("C4", "C5", 0.3), {3}, moving=True),
            C("ash", "LOCKER 40", "The gun locker was opened by somebody SHORT: the high shelf has not been touched.", Along("A5", "A6", 0.7), {2, 3, 4}),
        ], 3, 66, via="B6", viaText="GUN: GRAND STATION", rain=True, cleaner=0.98, chase=True, file=(left, short), stamp="CAUGHT",
        reveal=("RADIO, MABEL: Oh dear. You had better come and catch me, then.",)))
    return cases


CAMPAIGN = _Campaign()

# ------------------------------------------------------------------------------------------------------------------
# Night Shift: cases written on the spot
# ------------------------------------------------------------------------------------------------------------------
_FIRST = {True: ["IRMA", "OLIVE", "GRETA", "LOTTIE", "MAUDE", "INEZ", "CORA", "DELIA", "WANDA", "EDITH"],
          False: ["OSCAR", "RUFUS", "LEON", "VICTOR", "AMOS", "CLIVE", "HECTOR", "NED", "PIERRE", "WALT"]}
_LAST = ["PIKE", "SLATER", "MOSS", "VOSS", "TRENT", "BLOOM", "GRIMES", "HART", "KEANE", "LOCKE", "MARSH", "NASH", "ODELL", "QUIRK", "RUSK", "STOKES"]
_ROLES = ["Pawnbroker", "Tailor", "Jockey", "Chemist", "Florist", "Butcher", "Forger", "Sailor", "Barber", "Dentist", "Lawyer", "Magician", "Printer", "Piano tuner", "Bookmaker", "Baker"]
_VICTIMS = ["a rival", "a landlord", "a blackmailer", "a business partner", "a cousin", "an old flame", "a critic", "a loan shark", "a safecracker", "a witness"]
_TITLES = ["THE COLD ENGINE", "LAST ORDERS", "A SPARE KEY", "ONE WAY STREET", "THE LONG CORNER", "FLAT TYRE BLUES", "A QUIET MILE", "THE WRONG LIGHTS",
           "DEAD SLOW AHEAD", "NO PARKING", "THE SECOND GEAR", "AMBER MEANS GO", "A HARD SHOULDER", "THE EMPTY SEAT", "LATE FOR DINNER", "TWO BLOCKS DOWN"]
_LINES = ["I was seen there. Ask around.", "Forty people can vouch for me.", "I signed the guest book.", "I was making a scene, actually.",
          "The doorman held my coat.", "I was stuck there half the night.", "I bought everyone a drink.", "I was asleep in the lobby."]
_CONFESS = ["I was so sure nobody would drive it.", "You must have wrecked the car to prove that.", "I timed it a dozen times. You were faster.",
            "It was the short cut, wasn't it? I should have washed the car."]
_HABITS = {"CIGARS": "CIGAR ash, still warm.", "GIN": "An empty GIN flask in the gutter.", "PERFUME": "PERFUME on the night air.", "CLOVES": "A CLOVE cigarette, half smoked.", "VIOLETS": "A VIOLET drop wrapper."}
_KINDS = {"ROADSTER": "Light, sharp tracks. A ROADSTER, and in a hurry.", "SALOON": "Ordinary SALOON tyres.", "VAN": "WIDE, heavy tracks. A VAN.", "LIMO": "A very long wheelbase. A LIMO turned here."}


def GenerateCase(seed, level):
    """level 0 upwards. Tries until one suspect, and only one, fits every clue and can be beaten by car."""
    rng = random.Random(seed)
    for _ in range(8000):
        case = _Attempt(rng, level)
        if case:
            return case
    raise RuntimeError("no case found")


def _Traits(rng, count):
    """(car, colour, habit, hand) per suspect. The first is guilty. Every trait is shared, but no two people share all of them."""
    kinds, colours = rng.sample(["ROADSTER", "SALOON", "VAN", "LIMO"], 3), rng.sample(["RED", "BLUE", "GREEN", "CREAM"], 3)
    habits = rng.sample(list(_HABITS), 3)
    while True:
        traits = [(rng.choice(kinds), rng.choice(colours), rng.choice(habits), rng.choice(("LEFT", "RIGHT"))) for _ in range(count)]
        shared = [{i for i in range(count) if traits[i][t] == traits[0][t]} for t in range(4)]
        if set.intersection(*shared) == {0} and all(len(s) > 1 for s in shared) and sum(len(s) < count for s in shared) >= 3:
            return traits


def _Attempt(rng, level):
    rain = level >= 1 and rng.random() < 0.4
    places = list(PLACES)
    rng.shuffle(places)
    scene, start = places[0], places[1]
    via = rng.choice(places[2:]) if level >= 2 and rng.random() < 0.45 else None
    stops = [start] + ([via] if via else []) + [scene]
    bridgeUp = level >= 1 and rng.random() < 0.25
    closed = ["Swan Bridge"] if bridgeUp else []
    road, roadLength = Route(stops, (), closed)
    quick, quickLength = Route(stops, tuple(SHORTCUTS), closed)
    if not (3000 < quickLength < 6200) or roadLength < quickLength * 1.32:
        return None
    used = {GRAPH[a][b][1] for a, b in zip(quick, quick[1:])} - {None}
    if len(used) > 2:
        return None

    count = min(5, 3 + (level + 1) // 2)
    traits = _Traits(rng, count)
    names, roles = rng.sample(_LAST, count), rng.sample(_ROLES, count)
    lines = rng.sample(_LINES, count)
    slack = max(1.08, 1.30 - level * 0.03)
    suspects = []
    alibis = [p for p in places[2:] if p != via]
    # The furthest go last and are used first, so the guilty alibi isn't simply the longest one on the page.
    alibis.sort(key=lambda p: Route([p] + stops[1:], tuple(SHORTCUTS), closed)[1] * rng.uniform(0.75, 1.1))
    for i in range(count):
        woman = rng.random() < 0.5
        kind, colour, habit, hand = traits[i]
        if i == 0:
            alibi, window = start, EstimateTime(quick, quickLength, kind, rain) * slack
        else:
            while alibis:
                alibi = alibis.pop()
                nodes, length = Route([alibi] + stops[1:], tuple(SHORTCUTS), closed)
                if length > 2300:
                    break
            else:
                return None
            window = EstimateTime(nodes, length, kind, rain) * rng.uniform(0.66, 0.78)
        suspects.append(Suspect(f"{rng.choice(_FIRST[woman])} {names[i]}", roles[i], RandomFace(rng, woman), kind, colour,
                                habit, hand, alibi, round(window * 2) / 2, lines[i], confession=rng.choice(_CONFESS)))
    guilty = suspects[0]
    if max(s.window for s in suspects[1:]) < guilty.window * 0.9:
        return None
    order = list(range(count))
    rng.shuffle(order)
    suspects = [suspects[i] for i in order]
    killer = suspects.index(guilty)

    def Fits(attribute):
        return {i for i, s in enumerate(suspects) if getattr(s, attribute) == getattr(guilty, attribute)}

    dirt = " and ".join(SHORTCUTS[k]["dirt"] for k in used)
    spots = [r for r in ROADS if r[3] not in ("Swan Bridge",)]
    rng.shuffle(spots)
    positions = []
    sceneX, sceneY = NODES[scene]
    for a, b, _, _ in spots:
        p = Along(a, b, rng.uniform(0.35, 0.65))
        if 350 < math.dist(p, (sceneX, sceneY)) < 1900 and all(math.dist(p, q) > 420 for q in positions):
            positions.append(p)
    raw = [
        ("tyre", "TYRE TRACKS", _KINDS[guilty.car], Fits("car"), False),
        ("paint", "PAINT SCRAPE", f"{guilty.colour} paint on a lamp post.", Fits("colour"), False),
        ("habit", "LEFT BEHIND", _HABITS[guilty.habit], Fits("habit"), False),
        ("witness", "TAXI WITNESS", f"\"Waved at me with the {guilty.hand} hand. Then nearly killed me.\"", Fits("hand"), True),
        ("dirt", "DIRT", f"{dirt} on the road. That means the {' and the '.join(SHORTCUTS[k]['name'] for k in used)}.", {killer}, False),
    ]
    if len(positions) < len(raw):
        return None
    clues = [Clue(icon, title, text, positions[i], allows, moving=moving, shortcuts=tuple(used) if icon == "dirt" else ())
             for i, (icon, title, text, allows, moving) in enumerate(raw)]
    victim = rng.choice(_VICTIMS)
    where = PLACES[scene][0]
    extra = " Swan Bridge is RAISED." if bridgeUp else ""
    stop = f" The weapon came from {PLACES[via][0]}, so the killer went there on the way." if via else ""
    return Case(f"n{level}", rng.choice(_TITLES), victim, f"The body of {victim}, outside {where}. {count} suspects, {count} alibis.{stop}{extra}",
                scene, suspects, clues, killer, max(42, 62 - level * 2), via=via, viaText=f"VIA: {PLACES[via][0]}" if via else "",
                rain=rain, bridgeUp=bridgeUp, cleaner=min(0.98, 0.76 + level * 0.03) if level >= 1 else 0.0)


def CheckCase(case):
    """Problems a player would hit, as text. Used by the tests."""
    problems = [f"{s.alibi} is not a place" for s in case.suspects if s.alibi not in PLACES]
    left = set(range(len(case.suspects)))
    planted = [c for c in case.clues if c.planted]
    for clue in case.clues:
        if not clue.planted:
            left &= clue.allows
    if left != {case.killer}:
        problems.append(f"{case.title}: clues leave {left}")
    if planted:
        misses = [sum(1 for c in case.clues if i not in c.allows) for i in range(len(case.suspects))]
        if misses.count(1) != 1 or misses[case.killer] != 1 or min(misses) < 1:
            problems.append(f"{case.title}: plant is ambiguous {misses}")
    return problems
