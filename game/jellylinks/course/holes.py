"""Every hole in the game. See coursemap.py for how the maps are written.

"par" is checked by game/jellylinks/tools/solve_holes.py, which plays each hole with the real physics.
"patrol" makes the enemy on tile "x,y" walk by (dx, dy) tiles and back, in the given number of seconds.
"""

COURSES = [
    {
        "name": "Coral Gardens", "theme": "coral", "music": "coral",
        "blurb": "Warm water, soft sand and short putts.",
        "holes": [
            {
                "name": "First Drift", "par": 2,
                "tip": "Aim with LEFT and RIGHT. Press {shoot} to start the power bar, and again to putt.",
                "map": """
                    1.. 1.. 1.. 1.. 1.. 1.. 1.. 1..
                    1.. 1.@ 1.. 1.o 1.C 1.. 1.C 1..
                    1.. 1.. 1.. 1.. 1.. 1.. 1.. 1..
                """,
            },
            {
                "name": "Dogleg Reef", "par": 3,
                "tip": "Bump into every critter. The last one left turns into the hole!",
                "map": """
                    1.. 1.. 1.. 1.. 1.. 1..
                    1.@ 1.. 1.. 1.C 1.. 1.o
                    1.. 1.. 1.. 1.. 1.. 1..
                    ... ... ... 1.. 1.. 1..
                    ... ... ... 1.. 1.C 1..
                    ... ... ... 1.. 1.. 1..
                    ... ... ... 1.o 1.C 1..
                    ... ... ... 1.. 1.. 1..
                """,
            },
            {
                "name": "High Tide Steps", "par": 3,
                "tip": "UP and DOWN change the shot: Roll, Chip or Lob. Chips fly over walls.",
                "map": """
                    1.. 1.. 1.. 1>. 2.. 2.. 2.. 2..
                    1.. 1.@ 1.. 1>. 2.. 2.. 2.C 2..
                    1.. 1.. 1.. 2.. 2.. 2.o 2.. 2..
                    1.. 1.C 1.. 2.. 2.. 2.. 2.. 2..
                    1.. 1.. 1.. 2.. 2.. 2.C 2.. 2..
                """,
            },
            {
                "name": "Sandbar Shuffle", "par": 4,
                "tip": "Sand stops you fast. Water costs a bubble of energy and sends you back.",
                "map": """
                    1.. 1.. 1.. 1.. 1.. ... ... ...
                    1.@ 1.. 1.s 1.s 1.C ... ... ...
                    1.. 1.. 1.s 1.s 1.. ... ... ...
                    1.. 1.w 1.w 1.w 1.. 1.. 1.. 1..
                    1.. 1.w 1.o 1.w 1.. 1.s 1.. 1.C
                    1.. 1.w 1.w 1.w 1.. 1.. 1.s 1..
                    1.. 1.. 1.K 1.. 1.. 1.. 1.. 1..
                """,
                "patrol": {"2,6": (2, 0, 4)},
            },
            {
                "name": "Anemone Alley", "par": 3,
                "tip": "Anemones bounce you away at speed. Tap {shoot} just as you land for a perfect bounce.",
                "map": """
                    1.. 1.. 1.. 1.. 1.. 1.. 1..
                    1.. 1.B 1.. 1.o 1.. 1.B 1..
                    1.. 1.. 1.C 1.. 1.C 1.. 1..
                    1.. 1.. 1.. 1.B 1.. 1.. 1..
                    1.B 1.. 1.o 1.. 1.o 1.. 1.B
                    1.. 1.. 1.. 1.X 1.. 1.. 1..
                    ... ... 1.. 1.. 1.. ... ...
                    ... ... 1.. 1.@ 1.. ... ...
                    ... ... 1.. 1.. 1.. ... ...
                """,
            },
            {
                "name": "Crab King's Hill", "par": 4,
                "tip": "Bop the urchin to copy its spikes, then press {power} while moving to stop dead. Once per shot!",
                "map": """
                    1.. 1.. 1.. 1.. 1.. 1.. 1.. 1..
                    1.. 1.o 1.. 1.. 1.. 1.. 1.C 1..
                    1.. 1.. 13. 1v. 1v. 14. 1.. 1..
                    1.. 1.. 1>. 2.. 2.. 1<. 1.. 1..
                    1.. 1.. 1>. 2.K 2.. 1<. 1.. 1..
                    1.. 1.. 12. 1^. 1^. 11. 1.. 1..
                    1.X 1.. 1.. 1.. 1.. 1.. 1.o 1..
                    1.. 1.. 1.. 1.@ 1.. 1.. 1.. 1..
                """,
                "patrol": {"3,4": (1, -1, 5)},
            },
        ],
    },
    {
        "name": "Glacier Shelf", "theme": "glacier", "music": "glacier",
        "blurb": "Slick ice, strong currents and strange portals.",
        "holes": [
            {
                "name": "Slip and Slide", "par": 4,
                "tip": "Ice barely slows you down. A gentle putt goes a long way.",
                "map": """
                    1.. 1.. 1.i 1.i 1.i 1.. 1..
                    1.@ 1.. 1.i 1.i 1.i 1.C 1..
                    1.. 1.. 1.i 1.o 1.i 1.. 1..
                    ... ... 1.i 1.i 1.i ... ...
                    ... ... 1.i 1.i 1.i ... ...
                    1.. 1.. 1.i 1.o 1.i 1.. 1..
                    1.. 1.C 1.i 1.i 1.i 1.P 1..
                    1.. 1.. 1.. 1.. 1.. 1.. 1..
                """,
            },
            {
                "name": "Riptide Run", "par": 3,
                "tip": "Currents push you along. Work with them, not against them.",
                "map": """
                    1.. 1.r 1.r 1.r 1.r 1.d 1..
                    1.. 1.. 1.. 1.. 1.. 1.d 1..
                    1.@ 1.. 1.N 1.. 1.. 1.d 1..
                    1.. 1.. 1.. 1.. 1.. 1.d 1..
                    ... ... ... ... 1.. 1.. 1..
                    1.. 1.. 1.. 1.. 1.. 1.C 1..
                    1.C 1.. 1.l 1.l 1.l 1.o 1..
                    1.. 1.. 1.. 1.. 1.. 1.. 1..
                """,
            },
            {
                "name": "Spring Fever", "par": 4,
                "tip": "Springs throw you high into the air, and you keep your speed.",
                "map": """
                    1.. 1.. 1.. 1.. 3.. 3.. 3.. 3..
                    1.. 1.@ 1.. 1.b 3.. 3.C 3.. 3..
                    1.. 1.. 1.. 1.. 3.. 3.. 3.o 3..
                    1.. 1.. 1.. 1.. 3.. 3.. 3.. 3..
                    1.. 1.P 1.. 1.b 3.. 3.. 3.C 3..
                    1.. 1.. 1.. 1.. 3.. 3.. 3.. 3..
                """,
            },
            {
                "name": "Twin Whirlpools", "par": 4,
                "tip": "Portals of the same colour are linked. You come out just as fast as you went in.",
                "map": """
                    1.. 1.. 1.. 1.. ... 2.. 2.. 2..
                    1.. 1.@ 1.. 1.1 ... 2.. 2.C 2..
                    1.. 1.. 1.. 1.. ... 2.. 2.. 2..
                    1.. 1.C 1.. 1.. ... 2.. 2.o 2..
                    1.. 1.. 1.. 1.2 ... 2.1 2.. 2..
                    ... ... ... ... ... ... ... ...
                    3.. 3.. 3.. 3.. 3.. ... ... ...
                    3.2 3.. 3.o 3.E 3.. ... ... ...
                    3.. 3.. 3.. 3.. 3.. ... ... ...
                """,
            },
            {
                "name": "Knife Edge", "par": 4,
                "tip": "No rails here! Fall off and you lose a bubble. LEFT and RIGHT during the power bar add spin.",
                "map": """
                    1.. 1.. 1.. ... ... ... 1.. 1.. 1..
                    1.. 1.@ 1.. 1.. 1.. 1.. 1.. 1.A 1..
                    1.. 1.. 1.. ... ... ... 1.. 1.. 1..
                    ... 1.. ... ... ... ... ... 1.. ...
                    ... 1.o ... ... ... ... ... 1.o ...
                    ... 1.. ... ... ... ... ... 1.. ...
                    1.. 1.. 1.. ... ... ... 1.. 1.. 1..
                    1.. 1.C 1.. 1.. 1.o 1.. 1.. 1.C 1..
                    1.. 1.. 1.. ... ... ... 1.. 1.. 1..
                """,
                "rails": False,
            },
            {
                "name": "Frostbite Summit", "par": 4,
                "tip": "Slopes roll you back down unless you make it over the top.",
                "map": """
                    1.. 1.. 1.. 1.. 1>. 2.. 2.. 2.. 2..
                    1.. 1.@ 1.. 1.. 1>. 2.i 2.i 2.C 2..
                    1.. 1.. 1.. 1.. 1>. 2.. 2.. 2.. 2..
                    1.. 1.. 1.w 1.w 1.w 2v. 2v. 2v. 2v.
                    1.. 1.P 1.w 1.o 1.w 3.. 3.. 3.. 3..
                    1.. 1.. 1.w 1.w 1.w 3.i 3.i 3.i 3..
                    1.. 1.. 1.. 1.. 1.. 3.. 3.K 3.. 3.o
                """,
                "patrol": {"6,6": (1, 0, 4)},
            },
        ],
    },
    {
        "name": "Ember Trench", "theme": "ember", "music": "ember",
        "blurb": "Lava, launchers and locked gates.",
        "holes": [
            {
                "name": "Hot Start", "par": 4,
                "tip": "Boosters fire you along the arrows at full speed.",
                "map": """
                    1.. 1.. 1.. 1.w 1.w 1.w 1.. 1.. 1..
                    1.@ 1.. 1.R 1.R 1.. 1.. 1.. 1.C 1..
                    1.. 1.. 1.. 1.w 1.w 1.w 1.. 1.. 1..
                    ... ... ... ... ... ... 1.. 1.D 1..
                    1.. 1.. 1.. 1.w 1.w 1.w 1.. 1.. 1..
                    1.. 1.C 1.. 1.. 1.o 1.. 1.. 1.E 1..
                    1.. 1.. 1.. 1.w 1.w 1.w 1.. 1.. 1..
                """,
            },
            {
                "name": "Gatekeeper", "par": 4,
                "tip": "Roll over the switch to lower every gate.",
                "map": """
                    1.. 1.. 1.. 1.. 1.G 1.. 1.. 1..
                    1.@ 1.. 1.C 1.. 1.G 1.. 1.C 1..
                    1.. 1.. 1.. 1.. 1.G 1.. 1.. 1..
                    1.. 1.. 2.. 2.. 2.. 1.. 1.o 1..
                    1.. 1.. 2.. ... 2.. 1.. 1.. 1..
                    1.. 1.. 1.. 1.. 2.. 1.. 1.X 1..
                    1.o 1.. 1.. 1.S 2.. 1.. 1.. 1..
                """,
            },
            {
                "name": "Stepping Stones", "par": 4,
                "tip": "Back spin (DOWN during the power bar) makes a chip stop where it lands.",
                "map": """
                    1.. 1.. 1.. ... ... 1.. 1.. 1..
                    1.. 1.@ 1.. ... ... 1.. 1.C 1..
                    1.. 1.. 1.. ... ... 1.. 1.. 1..
                    ... ... ... ... ... ... ... ...
                    ... ... ... ... ... ... ... ...
                    2.. 2.. 2.. ... ... 2.. 2.. 2..
                    2.. 2.C 2.. ... ... 2.. 2.A 2..
                    2.o 2.. 2.. ... ... 2.. 2.. 2.o
                """,
            },
            {
                "name": "Magma Slalom", "par": 4,
                "tip": "Spin bends a rolling shot. Set it with LEFT and RIGHT while the bar is moving.",
                "map": """
                    1.. 1.. 1.. 1.. 1.w 1.. 1.. 1.. 1..
                    1.@ 1.. 1.w 1.. 1.. 1.. 1.w 1.. 1.N
                    1.. 1.. 1.w 1.. 1.o 1.. 1.w 1.. 1..
                    1.w 1.w 1.w 1.C 1.w 1.. 1.w 1.w 1.w
                    1.. 1.. 1.w 1.. 1.w 1.. 1.w 1.. 1..
                    1.C 1.. 1.. 1.. 1.w 1.. 1.. 1.. 1.K
                    1.. 1.. 1.o 1.. 1.w 1.. 1.o 1.. 1..
                """,
                "patrol": {"8,5": (-1, 0, 4)},
            },
            {
                "name": "Corkscrew", "par": 4,
                "tip": "Take the ramps all the way around, or look for a braver way up.",
                "map": """
                    2.. 2>. 3.. 3.. 3.. 3..
                    2.. 2>. 3.. 3.C 3.. 3..
                    1^. 1^. 4.. 4.. 3v. 3v.
                    1.. 1.. 4.E 4.. 4.. 4..
                    1.@ 1.. 4.. 4.. 4.. 4.o
                    1.. 1.. 1.. 1.b 1.. 1.X
                    1.. 1.o 1.. 1.. 1.. 1..
                """,
            },
            {
                "name": "Heart of the Trench", "par": 5,
                "tip": "The last hole. Take everything you've learned and make it count!",
                "map": """
                    1.. 1.. 1.. 1.. 1.w 2.. 2.. 2.. 2..
                    1.@ 1.. 1.. 1.R 1.. 2.1 2.. 2.C 2..
                    1.. 1.. 1.. 1.. 1.w 2.. 2.o 2.. 2..
                    1.w 1.. 1.w 1.w 1.w 2.G 2.G 2.G 2.G
                    1.. 1.. 1.. 1.. 1.w 2v. 2v. 2v. 2v.
                    1.. 1.B 1.. 1.P 1.w 3.. 3.. 3.. 3..
                    1.. 1.. 1.. 1.. 1.w 3.. 3.E 3.. 3.o
                    1.1 1.. 1.. 1.S 1.w 3.. 3.. 3.K 3..
                """,
                "patrol": {"7,7": (-2, 0, 5)},
            },
        ],
    },
]

HOLES_PER_COURSE = 6


def GetHole(courseIndex, holeIndex):
    return COURSES[courseIndex]["holes"][holeIndex]


def CoursePar(courseIndex):
    return sum(hole["par"] for hole in COURSES[courseIndex]["holes"])
