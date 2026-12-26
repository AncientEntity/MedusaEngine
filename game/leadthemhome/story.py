"""What each night is called, what the keeper writes before it, and what turns up during it."""

NIGHTS = {
    1: {
        "title": "The First Night",
        "log": "November 3rd.\n\nThey told me no ship has used this channel in forty years.\n\n"
               "Tonight there is a lantern out past the reef. Then another.\n\nSomebody has to light the lamp.",
        "duration": 62, "reefs": 4,
        "ships": {"skiff": 7}, "monsters": {"husk": (3, 27)},
    },
    2: {
        "title": "Wings",
        "log": "November 4th.\n\nThe crews would not give me their names. They thanked me, and walked up the path behind the house.\n\n"
               "There is no path behind the house.\n\nSomething is beating against the glass. It wants the light.",
        "hint": "Moths chase the light. Burn them, or look away.",
        "duration": 66, "reefs": 5,
        "ships": {"skiff": 7, "steamer": 2}, "monsters": {"moth": (5, 5), "husk": (4, 20)},
    },
    3: {
        "title": "The False Light",
        "log": "November 5th.\n\nThere is another lamp on the water, and somebody singing beside it.\n\n"
               "I have known that voice all my life. So have the boats. They turn towards it as if it were home.\n\nIt is not home.",
        "hint": "Sirens call ships to a false light. Burn them out.",
        "duration": 70, "reefs": 5,
        "ships": {"skiff": 7, "steamer": 2, "clipper": 1}, "monsters": {"siren": (3, 6), "husk": (5, 18), "moth": (3, 28)},
    },
    4: {
        "title": "Black Sails",
        "log": "November 6th.\n\nA storm, and in it a boat with rotten sails and a green lantern.\n\n"
               "The logbook from 1911 has one line about it: what docks, stays.\n\nIt follows the lamp like any other boat. Let the reef have it.",
        "hint": "Never let a green lantern dock. Burn it, or lead it onto the rocks.",
        "duration": 74, "reefs": 6, "storm": True,
        "ships": {"skiff": 7, "steamer": 2, "clipper": 2}, "monsters": {"plague": (3, 8), "husk": (4, 16), "moth": (4, 24), "siren": (1, 40)},
    },
    5: {
        "title": "Every One of Them",
        "log": "November 7th.\n\nI read the 1911 log again. It is in my handwriting.\n\n"
               "The last entry says: lamp out. All boats lost. God forgive me.\n\nTonight every one of them is coming in.",
        "hint": "Bring them all home.",
        "duration": 82, "reefs": 6,
        "ships": {"skiff": 9, "steamer": 3, "clipper": 3},
        "monsters": {"husk": (7, 8), "moth": (6, 12), "siren": (2, 20), "plague": (3, 26)},
    },
    6: {
        "title": "What Put Out the Lamp",
        "log": "November 8th.\n\nI remember what came up out of the water that night.\n\n"
               "It has come back for the lamp.\n\nIt can have me. It cannot have the light.",
        "hint": "Burn out its eyes.",
        "duration": None, "reefs": 3, "storm": True,  # Lasts until the leviathan is dead
        "ships": {}, "monsters": {},
    },
}

LONG_NIGHT = {
    "title": "The Long Night",
    "log": "No date.\n\nThe clock has stopped, and it is still dark.\n\nThe lanterns keep coming. So does everything else.\n\n"
           "I will keep the lamp for as long as I can.",
    "hint": "Dawn is not coming. Hold on.",
    "duration": None, "reefs": 5, "ships": {}, "monsters": {},
}

WON = "The channel is empty, and the water is flat as glass.\n\n" \
      "One last boat is waiting at the jetty, with one seat left in it. They are calling my name.\n\n" \
      "I put out the lamp, and go home."

LOST = "The lamp is out.\n\nOut past the reef the lanterns go dark, one after another, the way they did before.\n\n" \
       "Tomorrow a new keeper will find this book, and the handwriting will be their own."

LOST_LONG_NIGHT = "The lamp is out.\n\nIt was a good light, for as long as it lasted."
